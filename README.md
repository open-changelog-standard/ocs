# Open Changelog Standard (OCS)

**OCS 1.0 is a free, open, platform-independent specification for human-readable and machine-readable software changelogs. Changelogs.org is its founding initiative and a reference implementation.**

OCS complements established human-readable release-note conventions. It specifies a canonical JSON profile for automated exchange and a Markdown / plain-text profile for people. Use either profile or publish both. No Changelogs.org account, API key, WordPress installation, hosting service or subscription is required. The specification and schema are dedicated to the public domain under [CC0 1.0](https://github.com/open-changelog-standard/ocs/blob/main/LICENSE).

The standard is a young initiative, not an ISO, IETF or broadly adopted industry standard. Its applicability is independent of its initial WordPress catalog. The reference implementation is one possible consumer, not a normative dependency.

**Start here:** this repository is the public source of truth for OCS. [Changelogs.org](https://www.changelogs.org/) is the founding initiative and a catalog/reference consumer, not a required service.

## Quick start

1. Keep your existing human-readable changelog if you have one. Create `changelog.json` using one of the [examples](https://github.com/open-changelog-standard/ocs/tree/main/examples/).
2. Use the actual version, publication date, stable ecosystem/package identifier and factual English descriptions. Categorize each change.
3. Validate locally. Publish from your repository or your own HTTPS website. Keep older history accessible.

```json
{
  "spec_version": "1.0",
  "product": "@example/parcel-client",
  "ecosystem": "npm",
  "releases": [
    {
      "version": "1.2.0",
      "date": "2026-12-24",
      "changes": [
        {"type": "added", "description": "Added paginated parcel queries."},
        {"type": "fixed", "description": "Fixed duplicate emails."}
      ]
    }
  ]
}
```

- [Specification](https://github.com/open-changelog-standard/ocs/blob/main/spec.md)
- [JSON Schema, Draft 2020-12](https://github.com/open-changelog-standard/ocs/blob/main/v1.json)
- [Examples for JavaScript, Python, PHP and APIs](https://github.com/open-changelog-standard/ocs/tree/main/examples/)
- [Local validator and CI](#validate-locally)
- [Add OCS to your repository](https://github.com/open-changelog-standard/ocs/blob/main/STARTER.md)
- [Packaging and publication](https://github.com/open-changelog-standard/ocs/blob/main/PUBLISHING.md)
- [Adoption and pilot implementations](https://github.com/open-changelog-standard/ocs/blob/main/ADOPTION.md)
- [Contributing and RFC discussions](https://github.com/open-changelog-standard/ocs/blob/main/CONTRIBUTING.md)
- [Governance and specification stability](https://github.com/open-changelog-standard/ocs/blob/main/GOVERNANCE.md)

## Validate locally

Install the published [OCS Validator](https://pypi.org/project/ocs-validator/) with Python 3.10+ in a virtual environment:

```sh
python -m pip install ocs-validator
ocs-validator changelog.json
```

For an isolated CLI installation, use `pipx install ocs-validator`. No clone, Changelogs.org account or API key is required. The same package provides all four commands:

```sh
ocs-validator changelog.json CHANGELOG.md CHANGELOG.txt
ocs-convert CHANGELOG.md --product example --ecosystem npm --output-dir ocs-review
ocs-from-commits --help
ocs-release --help
```

The converter accepts dated OCS or simple Keep a Changelog Markdown, preserves explicit types and requires review. The [starter guide](https://github.com/open-changelog-standard/ocs/blob/main/STARTER.md) includes a release workflow for Markdown and Conventional Commits. The first public distribution is [v1.0.2](https://pypi.org/project/ocs-validator/1.0.2/), published via GitHub Actions Trusted Publishing.

Contributors can install from a reviewed local checkout with `python -m pip install .`. For reproducible CI, pin the CLI version (for example `ocs-validator==1.0.2`) or use a reviewed Git commit. See [Publishing](https://github.com/open-changelog-standard/ocs/blob/main/PUBLISHING.md).

Pass only the files you publish; one or several files are accepted. Once dependencies are installed, the validator works offline. It uses the bundled schema, never an instance-supplied schema URL, and never uploads release data. For JSON it checks schema, duplicate keys, date validity and order, unique versions and fixed/affected version overlap. For Markdown/TXT it checks the OCS marker, heading grammar, categories, release dates, ordering and uniqueness, entry limits and description syntax. It cannot certify language, release completeness, publisher identity, vulnerability claims or ecosystem-specific range ordering. Review those separately.

## GitHub Actions

The included `action.yml` is a reusable composite action in this public repository. The repository’s own workflow runs conformance tests and the local action. Copy [`examples/ci/validate-ocs.yml`](https://github.com/open-changelog-standard/ocs/blob/main/examples/ci/validate-ocs.yml) into your project; it has a pinned, tested reference. The first [official tagged release (v1.0.2)](https://github.com/open-changelog-standard/ocs/releases/tag/v1.0.2) is available. The action can be used directly from the repository even without a Marketplace listing.

Alternatively, copy the `ocs/` tooling directory, schema and requirements into your project and run locally in any CI system. Use read-only credentials, pin the action to a reviewed commit, avoid `pull_request_target` for untrusted changes and review dependency pins. No external service credentials are required.

## Generate from existing release workflows

The [Conventional Commits converter](https://github.com/open-changelog-standard/ocs/blob/main/CONVENTIONAL-COMMITS.md) creates a local review bundle from a selected Git range or JSON commit-message list. The [integration directory](https://github.com/open-changelog-standard/ocs/tree/main/integrations/) contains adapters for semantic-release, Release Please, Changesets, Changie (development preview), Standard Version and GitHub release events, plus a reusable [generation action](https://github.com/open-changelog-standard/ocs/blob/main/generate/action.yml). All generate or prepare local files only. Confirm actual release dates, follow publisher permissions and review content before public distribution. Existing publishing pipelines remain responsible for releases. The development branch also contains an offline native Changesets plan / Changie YAML fragment exporter and a dependency-free Node Changesets exporter. These additions are not yet in a tagged release or the public package registries.

The optional Changed writing hints in the browser and CLI are non-normative. The [SchemaStore submission (#7170)](https://github.com/SchemaStore/schemastore/pull/7170) is open; catalog registration is not yet confirmed. [Opt-in editor configuration](https://github.com/open-changelog-standard/ocs/tree/main/integrations/vscode/) works independently of any catalog approval.

## Relationship to other conventions

Keep a Changelog is an established convention for human-readable release notes; OCS adds an explicitly structured exchange profile. Continue to keep an existing Markdown changelog and publish OCS JSON beside it. Conventional Commits and release generators can provide input, while OCS represents published changes, not commits. Neither automatic conversion nor native third-party support is implied.

## Governance

Changelogs.org is the founding initiative and current maintainer. Issues, proposals and review are public in this repository. Changes affecting format compatibility require a new version; editorial clarifications must preserve the OCS 1.0 contract. No claim is made that any external project endorses OCS. See [governance](https://github.com/open-changelog-standard/ocs/blob/main/GOVERNANCE.md) and [contribution guidance](https://github.com/open-changelog-standard/ocs/blob/main/CONTRIBUTING.md). The hosted documentation at https://www.changelogs.org/standard/ is a reference; the local specification and schema are sufficient for implementation.

## Source distribution history

This source distribution uses its own OCS files: [changelog.json](https://github.com/open-changelog-standard/ocs/blob/main/changelog.json), [CHANGELOG.md](https://github.com/open-changelog-standard/ocs/blob/main/CHANGELOG.md) and [CHANGELOG.txt](https://github.com/open-changelog-standard/ocs/blob/main/CHANGELOG.txt). The release identifiers in these files record reference-tooling distribution revisions, not versions of the specification. OCS itself remains 1.0. The dates do not claim to be the first publication date of the specification.

## License

The specification, schema, examples and validator in this repository are offered under CC0 1.0. Third-party dependencies and referenced projects retain their licenses. See [LICENSE](https://github.com/open-changelog-standard/ocs/blob/main/LICENSE).
