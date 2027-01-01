# Changie (reference preview)

Keep using [Changie](https://changie.dev/) for publisher-written YAML changes
and Markdown changelogs. The optional OCS fragment exporter reads explicitly
selected YAML files from the exact published batch (capture them before
`changie batch` consumes/moves them). It uses the declared `kind` and `body`,
not the fragment's creation timestamp or Git commits.

Install the development checkout locally with `python -m pip install '.[changie]'`.
The published package does not yet include this command. Example fragment:

```yaml
kind: Fixed
body: Correct pagination.
time: 2026-12-31T12:00:00Z
```

After successful publication, save publisher-confirmed metadata as
`published.json` (example only, substitute the actual identity, version and date):

```json
{"published": true, "product": "example", "ecosystem": "go", "version": "1.2.0", "date": "2027-01-01"}
```

```sh
ocs-fragments --tool changie --metadata published.json --product example \
  --ecosystem go --date 2027-01-01 --fragment selected/fix.yaml \
  --output-dir ocs-review
ocs-validator ocs-review/changelog.json
```

Repeat `--fragment` for each included change in order. Supply `--history`
for earlier releases. The converter handles the canonical OCS categories and
common explicit aliases. Unknown custom kinds, unsupported complex summaries,
duplicate YAML keys, aliases and custom tags are rejected. The exporter cannot
certify that the selected fragments really belong to the publication.

Review English descriptions and categories, keep any existing Dutch or other
human-language changelog alongside OCS, and do not infer advisories from text.
No new release is published by this command.
