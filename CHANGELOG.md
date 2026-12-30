# Changelog

## Unreleased

* [Trace grant answers](phases/evidence-journey.md) from each completed
  model write to a submission and correction. Review new and repeated
  rows, missing evidence, lost passes, exclusions and costs in Discovery,
  the CLI and offline reports. Rehearse both portal types without a model.

* See [what followed each search](phases/search-followup.md) in
  grant Discovery. The CLI, Observatory and reports group shared
  results, show the immediate reply and distinguish earlier table
  lookups from calls proposed together.

* Inspect [search results in model requests](phases/search-delivery.md).
  Grant Discovery identifies the first completed client write containing
  each result and distinguishes local stops, uncertainty and missing
  tracking. The CLI, Observatory and offline reports share the evidence.

* Inspect [Discovery search attempts](phases/search-receipts.md) by
  call number. Use `workspace show`, the Observatory or a report to
  distinguish a rejected request from a response and see later recovery.
  An older trial without detail keeps its unknowns.

* Check whether a dataset stays in the first eight search results for
  two public phrases with `workspace search-check`. Use an authorized
  loopback DKAN or CKAN fixture. Review saved passes in the Observatory
  or download an offline HTML brief. The publisher controls all edits.

* Review a publisher decision in the Observatory or with
  `workspace metadata-plan` and `workspace summary-plan`. Use `--compact`
  for the next check or `--brief --out decision.html` for an offline
  summary. A saved draft can remain on hold.

* Review a search phrase against a targeted scan in the Observatory
  or with `workspace metadata-plan`. Export a private worksheet to test
  one description edit manually. Search observations are publisher supplied.

## 0.13.0 · Pre-release preview

* Planned comparisons now lead with progress and explain missing steps.
  Decision reports label the regression result as baseline versus edited
  only. The readiness comparison now uses the singular for one API link.

* After upgrading, review the original question selection and run one
  new test in either client. Keep old reports separate and save a fresh
  baseline explicitly. Preview warnings explain missing MCP identity.
* Record a comparison plan before starting named repeats. Check planned roles, missing runs and extras in the Observatory and CLI.

## [0.12.0](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.12.0) · GitHub pre-release · 27 December 2026

* Read generated questions with real table and field names, inspect the
  original prompt, and follow links between checks, evaluations and reports.
  When a subset changes the numbering, see the original question number
  beside the run number in the evaluation, trial matrix and Journey.
  Name repeats, choose the edited run from its result and review control
  order before creating a decision report.

* Fixed intermittent missing scripts when the Observatory first opens on a busy computer.
* Named evaluations now check the recorded PortalScope version before
  saving a baseline or launching a repeat. Even a patch version change
  requires a fresh baseline. Older matched pairs and saved reports remain
  available. The installed guide covers upgrades and the steps from a
  readiness finding to a decision report.

* Create a decision report in Evaluations or with `workspace decision`.
  Read the regression check alongside the available control evidence,
  including unmatched answers and excluded methods. Save HTML or Markdown.
* Compare a declared portal change with one to three saved controls using
  Evaluations or `workspace intervention`. Inspect the run order, gains,
  losses and largest observed control change for each method.
* Compare up to four saved named repeats against one fixed baseline in
  Evaluations or with `workspace variation`. Inspect changes in correctness,
  coverage and exclusions by method and save a portable aggregate report.
* Try a synthetic DKAN publisher change from the installed Observatory or
  `portalscope workspace starter`. Inspect an API discovery link, repeat a
  scripted grant count and download the same standalone report from either
  client. The example works without a checkout, external portal or model.
* Empty workspaces now offer the example, a new check and existing work.
  Workspaces with previous runs continue to open on run history.

## [0.11.0](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.11.0) · GitHub pre-release

### For publishers

* Check an authorized DKAN or CKAN installation from the local Observatory
  or CLI. Review coverage and HTTP evidence, compare a repeated sample
  and export reports.
* Build question sets, import questions, verify answers and track where
  grades come from. Save a named evaluation to compare a change against
  fixed settings and inspect losses and exclusions.
* Compare direct access, guidance and registered MCP tools. Inspect
  which fields and target rows reached a model during measured attempts.
* Save dataset requirements, compare suitability across scans and
  relate each resource to measured answers. A profile match alone
  cannot establish that an agent retrieved or used the right evidence.

### For operators

* Use versioned studies, preview execution and attach the CLI to a
  trusted local owner. Review the target, budget and model recipients
  before launch. The dashboard remains optional.
* Use the [operator guide](src/opendata_agent_check/workspace/guide.md)
  and [agent quick start](docs/agent-operations.md) to get started.
  Read the [publication checklist](docs/publication.md) before sharing.

### Upgrading

Install from a checkout in a fresh Python 3.11+ environment. The
distribution and main command are now `portalscope`. The legacy
`opendata-agent-check` entry point and Python module remain available.
Back up private workspace data before testing a new version. Older
recordings may lack the evidence required by newer comparisons.
This checkpoint includes synthetic examples and summarized study
results. Private portal copies and live model sessions are excluded.
