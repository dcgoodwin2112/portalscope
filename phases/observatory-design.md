# 0.15b · Publisher experience

Make the latest result actionable, show readiness by layer and shorten
the path from a question set to an informed run decision. Keep the
report's next step easy to find. Preserve recorded evidence, scope,
deep links, consent and CLI behavior. No new studies or external sites.

Codex owns implementation. On the plan, Fable 5.2 flagged polling focus,
unknown results and hidden options on rerun. Opus 5.6 independently
prioritized actionable results, legible labels and keyboard navigation.
Check both regular and read-only workspaces at projector and phone widths.

## Implementation and review

24 December 2026 · Base faf8428 · Major. Codex authored the workspace
HTML, CSS, app, trial setup, evaluation library, browser checks and docs.
Fable 5.2 and Opus 5.6 independently reviewed the plan, integrated code
and fixes in fresh tool-free sessions. Codex screened public code and
synthetic cases. Both model identities were confirmed despite an Opus
CLI warning. Neither reviewer accessed recordings or ran the browser.

| Review | Issue | Resolution and evidence |
|---|---|---|
| Fable · integrated code | Live updates could displace focus. Partial runs needed clearer outcomes. | Keep layer buttons mounted. A stopped scan with failures shows its count and partial coverage. Incomplete scans with zero failures show unknown. Exercised both with synthetic cases. |
| Opus · integrated code | Full coverage could look like a passing grade. Opening a prompt could unstick a panel. Filters needed accessible counts. | Put recorded failures first. Keep the chooser in place, scroll its questions, announce visible and hidden counts and name the selection limit. |
| Fable · setup audit | Could typing submit, discard selections or leave stale consent? | The form handles input. Search preserves selections and consent. Enter is suppressed in search. Selection, model, access method and limit changes clear consent. Rechecked in Chrome. |
| Opus · static operator walkthrough | Find a failing layer, select questions, review the plan, name an evaluation and jump to the report recommendation. | Confirmed the path. Show incomplete baseline warnings on both evaluation layouts. Reports without a next test omit the shortcut. |
| Both · final audits | History table captured the Runs anchor. Partial failures required a consistent count. | Renamed the table and checked the overview opens at the top. Screen and run changes, including browser Back and Forward, start at the top. Changing only a baseline retains position. Both reviewers found no remaining blockers. |

## Verification

- Regular workspace from an installed wheel. Used an empty workspace
  and temporary copies of saved synthetic runs. Checked keyboard
  navigation, reduced motion and page overflow across widths of 320,
  390, 1024, 1280 and 1440 CSS pixels. Verified a missing MCP profile
  prevented a repeat. With matching registration the saved evaluation
  reopened with consent required. No start action was submitted.
- Updated the private demo installation and rehearsal notes. Replayed
  all five shortcuts at 1280, 1024, 390 and 320 pixels. Checked selected
  evidence, keyboard return, the report and five rejected write or run
  actions at every width. The 390-pixel recorded question page fell from
  4,057 to 3,095 CSS pixels with a separately scrollable list. This
  measures page height only. The snapshot and handouts are unchanged.
- Run `node tests/observatory-smoke.mjs /path/to/chrome` to exercise
  invented states offline. The test passed with both requested window
  sizes. The separate browser walkthrough used exact viewport overrides.
- 92 focused Python tests passed across workspace, terminal, agent,
  consistency, pagination, retention and fixed pages. Installed wheel
  checks passed DKAN and CKAN fixtures, including both report formats.
  Execution, disclosure, grading, CLI actions and stored records retain
  the existing Python contracts. No Python behavior changed. No studies,
  public portal access, release or merge. Full pre-merge validation and
  the independent operator rehearsal remain separate checkpoints.
