#!/usr/bin/env python3
"""Offline export of selected Changesets release-plan entries or Changie YAML fragments."""
import argparse
import re
import sys
from pathlib import Path

if __package__:
    from . import from_commits as converter
    from . import validate_ocs as validator
    from .release_adapter import metadata
else:
    import from_commits as converter
    import validate_ocs as validator
    from release_adapter import metadata

KINDS = set(validator.load_schema()["properties"]["releases"]["items"]["properties"]["changes"]["items"]["properties"]["type"]["enum"])
ALIASES = {**converter.MAP, "feature":"added", "bugfix":"fixed", "fixes":"fixed", "enhancement":"improved", "improvement":"improved", "dependencies":"dependency"}
PREFIX = re.compile(r"^(?:\[([a-zA-Z-]+)\]\s*|([a-zA-Z-]+):\s+)(.+)$", re.S)
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,199}\Z",re.ASCII)


def fail(message):
    converter.fail(message)


def kind(value):
    if not isinstance(value,str):
        fail("A reviewed change type is required.")
    value=value.strip().lower()
    value=ALIASES.get(value,value)
    if value not in KINDS:
        fail("Unknown change type; use an explicit OCS category.")
    return value


def description(value):
    if not isinstance(value,str):
        fail("Expected a text summary.")
    # Do not silently flatten separate Markdown items or headings into one change.
    if re.search(r"(?m)^\s*(?:#{1,6}\s|[-*+]\s|\d+[.)]\s|\x60{3}|~{3})", value):
        fail("Complex Markdown summary; split and review it first.")
    if converter.BAD_TEXT.search(value.replace("\n","").replace("\r","").replace("\t","")):
        fail("Unsupported control characters.")
    value=" ".join(value.split())
    return converter.clean_text(value)


def changeset_change(summary, override=None):
    if not isinstance(summary,str):
        fail("Expected a Changesets summary.")
    match=PREFIX.match(summary.strip())
    explicit=None
    if match:
        candidate=(match[1] or match[2]).lower()
        if candidate in KINDS or candidate in ALIASES:
            explicit=kind(candidate)
            summary=match[3]
    if override is not None:
        declared=kind(override)
        if explicit and explicit!=declared:
            fail("Reviewed type conflicts with the explicit summary prefix.")
    elif explicit:
        declared=explicit
    else:
        fail("Changeset has no explicit OCS type; provide a reviewed type map.")
    return {"type":declared,"description":description(summary)}


def changesets(plan, product, version, types):
    if not isinstance(plan,dict) or not isinstance(plan.get("changesets"),list) or not isinstance(plan.get("releases"),list):
        fail("Expected changeset status --output release-plan JSON.")
    if not isinstance(version,str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:\+[0-9A-Za-z.-]+)?",version) or plan.get("preState") is not None:
        fail("Prerelease plans need a manually reviewed release bundle.")
    rows=[row for row in plan["releases"] if isinstance(row,dict) and row.get("name")==product]
    if len(rows)!=1 or rows[0].get("newVersion")!=version:
        fail("Release plan product/version does not match the confirmed publication.")
    if rows[0].get("type") not in ("major","minor","patch"):
        fail("Expected an actual planned release.")
    ids=rows[0].get("changesets")
    if not isinstance(ids,list) or not ids or len(ids)>250 or any(not isinstance(i,str) or not ID.fullmatch(i) for i in ids) or len(set(ids))!=len(ids):
        fail("No direct, unique change IDs. Review dependency-only releases separately.")
    by_id={}
    for entry in plan["changesets"]:
        if not isinstance(entry,dict) or not isinstance(entry.get("id"),str) or not ID.fullmatch(entry["id"]) or entry["id"] in by_id:
            fail("Malformed or duplicate changeset ID.")
        by_id[entry["id"]]=entry
    if not isinstance(types,dict) or set(types)-set(ids):
        fail("Type map contains an unrelated changeset ID.")
    out=[]
    for cid in ids:
        entry=by_id.get(cid)
        if not entry or not isinstance(entry.get("releases"),list):
            fail("Missing change fragment in captured plan.")
        matches=[row for row in entry["releases"] if isinstance(row,dict) and row.get("name")==product and row.get("type") in ("major","minor","patch")]
        if len(matches)!=1:
            fail("Indirect or ambiguous package change; review dependency update separately.")
        out.append(changeset_change(entry.get("summary"),types.get(cid)))
    return out


def yaml_fragment(path):
    try:
        import yaml
    except ImportError:
        fail("Changie YAML support requires the optional PyYAML dependency.")
    class StrictLoader(yaml.SafeLoader):
        def construct_mapping(self,node,deep=False):
            mapping={}
            for key_node,value_node in node.value:
                key=self.construct_object(key_node,deep=deep)
                if not isinstance(key,str) or key in mapping:
                    fail("Invalid or duplicate YAML key.")
                mapping[key]=self.construct_object(value_node,deep=deep)
            return mapping
    raw=validator.read_utf8(path)
    try:
        # No aliases/anchors, directives or custom tags. Only exactly one
        # document with scalar fields is used; arbitrary objects never execute.
        if any(isinstance(t,(yaml.tokens.AnchorToken,yaml.tokens.AliasToken,yaml.tokens.TagToken,yaml.tokens.DirectiveToken)) for t in yaml.scan(raw)):
            fail("YAML anchors, aliases, directives and tags are not supported.")
        value=yaml.load(raw,Loader=StrictLoader)
    except (yaml.YAMLError,RecursionError):
        fail("Invalid Changie YAML.")
    if not isinstance(value,dict):
        fail("Expected one Changie change fragment.")
    return {"type":kind(value.get("kind")),"description":description(value.get("body"))}


def changie(paths):
    if not 1<=len(paths)<=250 or len({p.resolve() for p in paths})!=len(paths):
        fail("Supply one to 250 distinct, selected YAML files.")
    if any(not p.is_file() or p.suffix.lower() not in (".yaml",".yml") for p in paths):
        fail("Expected explicit regular YAML fragment files.")
    if sum(p.stat().st_size for p in paths)>validator.MAX_BYTES:
        fail("Selected fragments exceed 512 KiB.")
    # Input order is explicit and retained; fragment timestamps are not release dates.
    return [yaml_fragment(p) for p in paths]


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool",choices=["changesets","changie"],required=True)
    parser.add_argument("--metadata",type=Path,required=True,help="Confirmed publication metadata")
    parser.add_argument("--product",required=True)
    parser.add_argument("--ecosystem",required=True)
    parser.add_argument("--date",required=True,help="Actual publication date, YYYY-MM-DD")
    parser.add_argument("--plan",type=Path)
    parser.add_argument("--type-map",type=Path)
    parser.add_argument("--fragment",type=Path,action="append",default=[])
    parser.add_argument("--history",type=Path)
    parser.add_argument("--output-dir",type=Path,required=True)
    args=parser.parse_args(argv)
    try:
        raw=validator.parse_json(validator.read_utf8(args.metadata))
        if not isinstance(raw,dict):fail("Publication metadata must be an object.")
        if args.tool=="changesets":
            if args.ecosystem!="npm" or not args.plan or args.fragment:
                fail("Changesets needs exactly one captured plan, not YAML fragments.")
            version,date,url=metadata("changesets",raw,args.product,args.date)
            plan=validator.parse_json(validator.read_utf8(args.plan))
            types=validator.parse_json(validator.read_utf8(args.type_map)) if args.type_map else {}
            changes=changesets(plan,args.product,version,types)
        else:
            if args.plan or args.type_map:
                fail("Changie needs explicit selected YAML fragments, not a Changesets plan.")
            if raw.get("published") is not True or raw.get("product")!=args.product or raw.get("ecosystem")!=args.ecosystem or raw.get("date")!=args.date:
                fail("Confirmed Changie publication must match product, ecosystem and date.")
            version,date,url=metadata("semantic-release",raw,args.product,args.date)
            changes=changie(args.fragment)
        warnings=["Review English, package scope and actual publication. No security advisory is inferred."]
        files,_=converter.make_typed_bundle(changes,args.product,args.ecosystem,version,date,validator.load_schema(),warnings,args.history,url)
        converter.write_bundle(args.output_dir,files)
        print("Generated locally validated OCS review bundle. No publication performed.")
        return 0
    except validator.InvalidOCS as error:
        print(str(error),file=sys.stderr);return 1
    except (OSError,ValueError,TypeError,RecursionError) as error:
        print("Fragment export failed:",type(error).__name__,file=sys.stderr);return 1

if __name__=="__main__":
    sys.exit(main())
