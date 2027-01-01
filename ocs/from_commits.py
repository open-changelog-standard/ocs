#!/usr/bin/env python3
"""Generate a reviewable OCS 1.0 release bundle from explicit local commit history."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

if __package__:
    from . import validate_ocs as validator
    from .quality import changed_hint
else:
    import validate_ocs as validator
    from quality import changed_hint

MAX_COMMITS = 250
MAX_INPUT = 512 * 1024
HEADER = re.compile(r"([a-z][a-z0-9-]*)(?:\(([^()\r\n]{1,120})\))?(!)?: (.+)", re.IGNORECASE | re.ASCII)
BREAKING = re.compile(r"^BREAKING(?: CHANGE|-CHANGE):[ \t]+(.+)$")
TRAILER = re.compile(r"^(?:BREAKING CHANGE|[A-Za-z0-9][A-Za-z0-9-]*)(?::[ \t]+| #)")
BAD_TEXT = re.compile(r"[\x00-\x1f\x7f-\x9f\u202a-\u202e\u2066-\u2069\u200b\u200e\u200f\ufeff\ud800-\udfff]")
SAFE_REF = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,255}", re.ASCII)
SHA = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
MAP = {"feat":"added","fix":"fixed","perf":"performance","docs":"documentation","refactor":"refactoring","test":"testing","build":"build","ci":"build","chore":"maintenance","style":"maintenance","revert":"reverted","security":"security","sec":"security","change":"changed","changed":"changed","improve":"improved","remove":"removed","deprecate":"deprecated","hardening":"hardening","deps":"dependency","breaking":"breaking","migration":"migration"}


def fail(message):
    raise validator.InvalidOCS(message)


def clean_text(text):
    if not validator.description_ok(text) or BAD_TEXT.search(text) or validator.HTML_TAG.search(text):
        fail("Commit description has unsupported characters, HTML or length. Review the message.")
    return text


def breaking_footer(lines):
    # A trailer starts a separate paragraph. Continue a breaking trailer until
    # the next trailer. Never infer breaking from ordinary prose keywords.
    for i, line in enumerate(lines):
        match = BREAKING.match(line)
        if not match:
            continue
        # The footer block must be separated from the header/body.
        if i and lines[i-1].strip() and not any(not x.strip() for x in lines[:i]):
            continue
        chunks = [match[1].strip()]
        for following in lines[i+1:]:
            if TRAILER.match(following) or not following.strip():
                break
            chunks.append(following.strip())
        return " ".join(chunks)
    return ""


def convert_message(message, allow_unmapped=False):
    if not isinstance(message, str) or len(message.encode("utf-8", errors="surrogatepass")) > 65536:
        fail("Invalid or oversized commit message.")
    lines = message.replace("\r\n","\n").replace("\r","\n").strip().split("\n")
    if not lines or not lines[0].strip():
        fail("Empty commit message.")
    header = HEADER.fullmatch(lines[0])
    footer = breaking_footer(lines[1:])
    warnings = []
    if not header:
        if not allow_unmapped:
            fail("Non-conventional commit. Review it or explicitly allow unmapped commits.")
        category = "breaking" if footer else "other"
        subject = lines[0].strip()
        warnings.append("Review unmapped commit.")
    else:
        type_, scope, bang, subject = header.groups()
        type_ = type_.lower()
        category = MAP.get(type_)
        if category is None:
            if not allow_unmapped:
                fail("Unknown Conventional Commit type. Review or explicitly allow unmapped commits.")
            category = "other"
            warnings.append("Review unmapped commit type.")
        breaking = bool(bang or footer or category == "breaking")
        if breaking and category != "security":
            category = "breaking"
        if scope:
            subject = f"{scope}: {subject}"
        if breaking and category == "security" and not footer:
            subject += " Breaking change declared."
        if category == "security":
            warnings.append("Publisher-declared security category. Verify the claim; no advisory is inferred.")
    if footer and footer != subject:
        subject += " Breaking change: " + footer
    subject = clean_text(subject)
    hint = changed_hint(category, subject)
    if hint:
        warnings.append(hint)
    return {"type":category,"description":subject}, warnings


def git(repo, args, limit=MAX_INPUT):
    # Arguments are passed as argv, never a shell. No network operations.
    # Limit read size before storing untrusted commit messages in memory.
    cmd = ["git","--no-pager","-C",str(repo),*args]
    p = subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    try:
        data = p.stdout.read(limit+1)
        if len(data)>limit:
            fail("Git output exceeds input limit; split the release manually.")
        if p.wait(timeout=15)!=0:
            fail("Git command failed. Check local refs and history.")
        return data
    finally:
        if p.poll() is None:
            p.kill()
            p.wait()
        p.stdout.close()


def resolve(repo, ref):
    if not isinstance(ref,str) or not SAFE_REF.fullmatch(ref) or ".." in ref or "//" in ref:
        fail("Use a simple local tag, branch or commit ID.")
    result=git(repo,["rev-parse","--verify","--end-of-options",ref+"^{commit}"],1024).decode("ascii").strip()
    if not SHA.fullmatch(result):
        fail("Could not resolve a commit.")
    return result


def git_messages(repo, from_ref, to_ref, from_root=False):
    if git(repo,["rev-parse","--is-shallow-repository"],1024).strip()!=b"false":
        fail("A complete local Git history is required; shallow histories are not supported.")
    tip = resolve(repo,to_ref)
    if from_root:
        range_ = tip
    else:
        base=resolve(repo,from_ref)
        git(repo,["merge-base","--is-ancestor",base,tip],1024)
        range_=base+".."+tip
    raw=git(repo,["log","--no-notes","--no-show-signature","--no-merges","--max-count=251","--reverse","--format=tformat:%B","-z",range_,"--"])
    if not raw:
        fail("Selected range has no non-merge commits.")
    try:
        messages=raw.decode("utf-8").rstrip("\0").split("\0")
    except UnicodeError:
        fail("Git history must be UTF-8.")
    return messages


def load_messages(path):
    doc=validator.parse_json(validator.read_utf8(path))
    if not isinstance(doc,list) or not all(isinstance(msg,str) for msg in doc):
        fail("Commit input must be a JSON array of full commit-message strings.")
    return doc


def human(doc):
    parts=["# Changelog","<!-- OCS:1.0 -->",""]
    for release in doc["releases"]:
        parts += [f"## {release['version']} - {release['date']}",""]
        last=None
        for change in release["changes"]:
            if last!=change["type"]:
                group=change["type"].upper() if change["type"] in ("ui","api") else change["type"].capitalize()
                if last is not None: parts.append("")
                parts += [f"### {group}"]
                last=change["type"]
            parts.append("- "+change["description"])
        parts.append("")
    return "\n".join(parts)+"\n"


def make_bundle(messages, product, ecosystem, version, date, schema, allow_unmapped=False, history=None, release_url=None):
    if not messages or len(messages)>MAX_COMMITS:
        fail("Use 1 to 250 commits for one release. Curate larger ranges before conversion.")
    changes=[]; warnings=[]
    for i,message in enumerate(messages,1):
        try:
            change, notes=convert_message(message,allow_unmapped)
        except validator.InvalidOCS as error:
            fail(f"Commit {i}: {error}")
        changes.append(change)
        warnings += [f"Commit {i}: {note}" for note in notes]
    return make_typed_bundle(changes, product, ecosystem, version, date, schema, warnings, history, release_url)


def make_typed_bundle(changes, product, ecosystem, version, date, schema, warnings=None, history=None, release_url=None):
    """Render, validate and preserve a reviewed set of publisher-declared typed changes."""
    warnings = list(warnings or [])
    if not isinstance(changes,list) or not 1<=len(changes)<=MAX_COMMITS:
        fail("Use 1 to 250 typed changes per release.")
    release={"version":version,"date":date,"changes":changes}
    if release_url: release["url"]=release_url
    doc={"spec_version":"1.0","product":product,"ecosystem":ecosystem,"releases":[release]}
    if history is not None:
        original=validator.read_utf8(history)
        validator.validate_json(original,schema)
        old=validator.parse_json(original)
        if (old["product"],old["ecosystem"])!=(product,ecosystem):
            fail("Existing history has a different product or ecosystem.")
        if any(r["version"]==version for r in old["releases"]):
            fail("Release version already exists in history.")
        if date < old["releases"][0]["date"]:
            fail("New release date precedes existing history.")
        doc["releases"]+=old["releases"]
        if "$schema" in old:doc["$schema"]=old["$schema"]
    json_text=json.dumps(doc,ensure_ascii=False,indent=2)+"\n"
    md=human(doc)
    for content,func in ((json_text,validator.validate_json),(md,validator.validate_markdown)):
        if len(content.encode("utf-8"))>validator.MAX_BYTES:
            fail("Output exceeds 512 KiB. Archive old releases explicitly.")
        func(content,schema)
    review=("Review required before publication.\n"
            "Source text may contain internal details, incomplete English descriptions or misleading categories.\n"
            "Confirm actual publication date/version and semantic/compatibility/security claims.\n"
            "JSON retains structured advisory metadata; the human profiles retain descriptions only.\n")
    if warnings: review+="\n"+ "\n".join(warnings)+"\n"
    return {"changelog.json":json_text,"CHANGELOG.md":md,"CHANGELOG.txt":md,"REVIEW.txt":review}, warnings


def write_bundle(path, files):
    # Never overwrite existing output or source history. The caller chooses a
    # new directory; failed writes remove only the directory we just created.
    path.mkdir(parents=False,exist_ok=False)
    try:
        for name,content in files.items():
            with (path/name).open("x",encoding="utf-8",newline="\n") as out:
                out.write(content)
    except Exception:
        shutil.rmtree(path)
        raise


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    source=p.add_mutually_exclusive_group(required=True)
    source.add_argument("--commits-file",type=Path,help="Local JSON array of full commit messages")
    source.add_argument("--from-ref",help="Previous release tag or exact local commit")
    source.add_argument("--from-root",action="store_true",help="Explicit first release from complete local history")
    p.add_argument("--to-ref");p.add_argument("--repo",type=Path,default=Path("."))
    p.add_argument("--product",required=True);p.add_argument("--ecosystem",required=True)
    p.add_argument("--version",required=True);p.add_argument("--date",required=True,help="Actual publication date, YYYY-MM-DD")
    p.add_argument("--release-url");p.add_argument("--history",type=Path)
    p.add_argument("--allow-unmapped",action="store_true");p.add_argument("--output-dir",type=Path,required=True)
    args=p.parse_args(argv)
    try:
        if args.commits_file and args.to_ref:
            fail("Do not combine a commit file and Git range.")
        if not args.commits_file and not args.to_ref:
            fail("Specify an explicit release end ref.")
        messages=load_messages(args.commits_file) if args.commits_file else git_messages(args.repo,args.from_ref,args.to_ref,args.from_root)
        files,warnings=make_bundle(messages,args.product,args.ecosystem,args.version,args.date,validator.load_schema(),args.allow_unmapped,args.history,args.release_url)
        write_bundle(args.output_dir,files)
        print(f"Generated 3 structurally valid OCS files and review checklist ({len(warnings)} editorial warning(s)). Review before publication.")
        return 0
    except validator.InvalidOCS as error:
        print(str(error),file=sys.stderr)
        return 1
    except (OSError,ValueError,UnicodeError,subprocess.TimeoutExpired) as error:
        print("Conversion failed:",type(error).__name__,file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main())
