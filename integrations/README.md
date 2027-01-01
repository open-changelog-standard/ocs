# OCS in existing release workflows

These independent, locally runnable adapters use the unchanged OCS 1.0 specification. They are original integrations, not endorsed upstream plug-ins and not marketplace offerings. They never publish or change the project's release version. A generated review bundle contains three OCS files and REVIEW.txt; confirm the release facts, English descriptions, actual security/compatibility impact and disclosure rights before publishing. Raw commit input may contain internal data.

- [Conventional Commits mapping and CLI](../CONVENTIONAL-COMMITS.md): convert a selected local Git range or JSON commit-message list.
- [GitHub Actions](github-actions/published-release.yml): a workflow template for real published release events and a [reusable local generation action](../generate/action.yml). Supply an explicit previous release ref and actual release data.
- [semantic-release](semantic-release/): local success-hook capture, then convert using actual publication date.
- [Release Please](release-please/): post-release workflow step based on actual release outputs.
- [Changesets](changesets/): select one published package; native release-plan exporter (development preview) or reviewed commits.
- [Changie](changie/): development preview for explicit publisher-selected YAML fragments.
- [Standard Version](standard-version/): post-publish adapter after a verified downstream publication.
- [SchemaStore registration](schemastore/): catalog-entry proposal and tests; [PR #7170](https://github.com/SchemaStore/schemastore/pull/7170) is awaiting acceptance.
- [VS Code opt-in](vscode/): direct editor support while the SchemaStore submission awaits acceptance.

Reference conformance workflow execution has succeeded on GitHub. Hosted integration workflows still need testing in projects that use the relevant release tools. There is no need to change existing release tooling, and no Changelogs.org account, API key or service is required.
