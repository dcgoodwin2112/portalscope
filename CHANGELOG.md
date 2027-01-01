# Changelog

## Unreleased

* Follow active agent attempts in Journey. Pause the display while the
  trial continues. CLI `show` and `watch` expose the same snapshot counts.
  For agent tests, progress `recorded` counts recorded results or is null
  when unavailable.
* Use `planned-decision EVALUATION --finding json` or `--finding html`
  to export the same finding as the Observatory. The all-run verdict and
  the pairwise regression gate answer different questions.

* **Breaking change.** Removed [five file commands and eleven workspace
  operations](docs/reference.md#changes-to-supported-commands), including the
  synthetic starter and specialized discovery studies. Both command names
  use the smaller interface. Discovery-only repeat options are gone.
* Check `workspace capabilities` before reusing automation. The workspace
  and study envelopes remain at version 1. Their operation lists changed.
  Plans with retired steps fail before launch. Saved discovery and procurement
  results remain available for inspection, comparison and reporting.
* Use `workspace example` for an offline installation check. It prints a
  study template. It makes no requests and does not simulate an evaluation.

* **Breaking change.** Retired [eight trial options and seven offline viewer
  options](docs/reference.md#changes-to-supported-commands). Historical trials
  remain available for inspection and comparison. Start new tests independently.
* In the Observatory, open **Journey** for a recorded attempt. Open a run or
  comparison to generate a report, or **Runs → Saved reports** to read one.
* Generated calculations use the first eligible fields in table order on every
  site. This can change the default grouping on former study tables. Saved
  questions retain the fields they used.
* CKAN checks now distinguish an unverified API description from a missing
  document. Existing grades, recorded checks and requests are unchanged.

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
