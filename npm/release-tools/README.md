# OCS release tools (reference preview)

Dependency-free local Node.js exporter for a **single published npm package release** from a captured Changesets release plan. It does not publish to any registry or upload data. OCS 1.0 is unchanged. This package is not yet published on npm.

Before versioning, capture the plan with `npx changeset status --output plan.json`. After successful publishing, save Changesets Action publication output as `published.json` (the `published` and `publishedPackages` fields). Use a factual English explicit category prefix (e.g. `Fixed: Correct pagination`) or a reviewed file mapping change IDs to OCS category keys. Major/minor/patch alone is not a change category.

```sh
node bin.cjs --plan plan.json --metadata published.json --product @example/web --date 2027-01-01 --type-map types.json --out changelog.json
ocs-validator changelog.json
```

Use trusted, locally captured JSON inputs. The exporter only checks its generated subset of the standard, not arbitrary OCS documents. It refuses to overwrite output, rejects prerelease and indirect dependency-only plans, and never invents descriptions or advisories. Review language, package scope and permission before publication. For retaining earlier history and producing JSON/Markdown/TXT together, use the Python `ocs-fragments` command.
