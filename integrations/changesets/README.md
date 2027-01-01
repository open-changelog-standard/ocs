# Changesets integration

Keep Changesets' existing versioning and publishing workflow. In the successful publishing job, capture the `published` and `publishedPackages` (v1), or `published-packages` (v2 publish subaction), outputs into a local JSON file. The adapter selects exactly one package matching `--product`. Supply a curated JSON array of full Conventional Commit messages for that package. Do not rely on every monorepo commit being part of each package release. Obtain the date from the published package/release metadata.

```json
{"published":"true","publishedPackages":[{"name":"@example/parcel-client","version":"1.2.0"}]}
```

```sh
python ocs/release_adapter.py --tool changesets --metadata release.json \
  --product @example/parcel-client --ecosystem npm \
  --date "$PUBLISHED_DATE" --commits-file package-commits.json --output-dir ocs-review
```

Changesets may contain curated changes that were not recorded as Conventional Commits. Review package-specific input and add those changes explicitly, rather than automatically dropping them. No publication or changes to the existing Changesets workflow are performed by the adapter. See https://github.com/changesets/action for current outputs.

## Use native release fragments (reference preview)

The `ocs-fragments` command (from this development branch, not yet in the
published Python package) consumes the publisher's actual package-specific
Changesets plan rather than Git commit messages.

Before `changeset version`, run `npx changeset status --output plan.json`.
Keep the plan as a private build artifact until successful publication. Save
the Changesets Action publication output in `published.json`:

```json
{"published": true, "publishedPackages": [{"name": "@example/web", "version": "1.2.0"}]}
```

Actual publication date must come from the publisher. For each selected
fragment, use a recognized category prefix such as `Fixed: Correct pagination.`
or supply a reviewed map of Changesets IDs to OCS categories. SemVer bump
types alone are insufficient. For example, `types.json` can contain
`{"gentle-blue-bird":"added"}` if that exact ID appears in the plan.

```sh
ocs-fragments --tool changesets --plan plan.json --metadata published.json \
  --product @example/web --ecosystem npm --date 2027-01-01 \
  --type-map types.json --output-dir ocs-review
ocs-validator ocs-review/changelog.json
```

Omit the type map if all fragments have explicit recognized prefixes. Use
`--history path/to/existing/changelog.json` to retain earlier versions. A new
directory is required; no file is automatically published or overwritten.
Dependency-only releases, prereleases and ambiguous fragment attribution
require separate review. Existing Changesets Markdown generation remains intact.

The dependency-free [Node exporter](../../npm/release-tools/) produces a
single-release JSON file for npm projects. It is not yet a published npm package.
