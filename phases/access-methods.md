# 0.14a · Compare access methods in a saved run

23 December 2026 · Base cebe444 · Critical for disclosure and interpretation.
Codex owns the shared access projection, file CLI, offline Observatory,
workspace adapters, tests and docs. Fable 5.2 reviews scoped source and
anonymous examples. The driver screens material before sharing it.

## Acceptance

Compare Direct, Guided and MCP on both portal fixtures with one set
of completed graded question and attempt pairs. Keep all requested
methods, even unavailable ones. Exclude the no-tool control and manual
workspace questions. Reconcile planned slots and show missing coverage.
Verify the same calculation on saved local workspace runs through show,
the dashboard and reports. Check missing and partial traces, mismatched
files, duplicate attempts, tied totals with churn and zero overlap.

No new network capability, model calls, hybrid condition, portal changes,
grading, retest decision or migration. This is software acceptance using
fixtures and existing recordings. No study verdict or protocol ranking.

## Before work

Fable's independent plan and threat review identified changing pairwise
denominators, overwritten duplicates, misleading zeroes and disclosure
through trace fields. Use one validated run, terminal workspace records,
fixed labels and counts. Require a recorded later turn and successful
nonempty data to count delivery. A preview can be partial. Do not infer
completeness from a short trace or claim that a model used a result.
Show counts for small samples because individual test cases matter in
debugging. Withhold scores when there is no common attempt. Separate
scripted demonstrations from model tests.

## Implementation and review

One shared projection in `access.py` matches (question, attempt) across
every requested access condition within one run. Same-run results hold
model and grading setup fixed. The no-tool control stays separate.
A tie is unchanged correctness, even when a wrong answer becomes a
no-answer. Starting guidance, errors and empty responses do not count
as tool previews. No claim about payload completeness or agent reasoning.

The file CLI reads results by default. Opting into `access DIR --trace`
reuses the existing replay validator including results and log bindings.
The offline page shows the same counts. Workspace show, compact output,
the run view and new single-run reports use stored journey counters.
Workspace manual questions require the original private grading labels.
Missing and cut histories stay unknown. No saved report is rewritten.

Four independent Claude Fable 5.2 sessions reviewed excerpts or patches
against cebe444 without tool access. No private recordings were shared.
The driver executed the fresh operator commands. No parallel implementation.

| Review | Finding | Decision and retest |
|---|---|---|
| Plan and threats | Pairwise intersections drift, partial evidence can look complete. | Show planned and matched counts. Require successful data and a later recorded turn. Keep descriptive counts even for one matched attempt. |
| Code and security | A stale question blocked replay. Missing calls could break summaries. Fixed exercises have no access contrast. | Reproduced stale and missing-call cases. Withhold incompatible summaries, preserve replay, and explicitly exclude fixed exercises. The task runner caps the full input, so retain that bound. |
| Independent audit | No high-impact findings. Check optional replay keys and skipped rows. | The validated projection includes skipped rows. The trace reader requires turn and error on executed calls. Tests cover missing and incomplete histories. |
| Operator | A standalone guide excerpt omitted the store shortcut definition and preview behavior. | Show explicit workspace arguments and clarify report preview. Verified both forms of inspection on the installed wheel. |

## Acceptance evidence

- `tests.test_access` exercises the common intersection, unavailable MCP,
  movement, stale and duplicate slots, delivery, missing journeys,
  scripted DKAN and CKAN portal fixtures, and mismatched traces.
  `tests.test_terminal.Terminal.test_access_summary` checks both forms
  of show against the report, with no new portal hits.
- The installed command read 16 local task recordings. A separate
  recount from raw trial outcomes agreed on coverage, grades and
  movement. All 13 recordings with traces kept the same scores.
  One CKAN recording shared 12 Direct/MCP and 9 Guided/MCP completions
  but only 7 of 18 across all three methods. This illustrates the
  denominator change. These recordings were selected for software
  checks and cannot support a recommendation to change protocols.
- A private copy of six prior scripted local workspace runs across
  DKAN and CKAN retained its index through show and report previews.
  The installed wheel workflow passed on both portal fixtures.
- Headless Chrome covered 1360 and 390 pixel widths, reduced motion,
  keyboard disclosure controls, scripted and model recordings,
  unavailable MCP and zero overlap. No horizontal page overflow or
  browser errors in the exercised views.

## Local checkpoint

The full suite passed 2,601 tests. The first run exposed the stale
Digital Twin regression. The first mutation pass exposed an obsolete
source anchor and five shortened test names. After correction,
all 73 named test groups passed without modification and all 207
affected reversals failed as expected, including 12 new ones.
The rerun used the project's changed-file selector, isolated copies,
named baselines and mutation checker with the full suite run separately.
The complete mutation sweep and release CI remain separate gates.

Next, design explicit local MCP registration and launch permissions.
The workspace currently runs Direct and Guided. The separate file CLI
can already record MCP. Hybrid execution remains a later phase.
