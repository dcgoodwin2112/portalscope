# 0.11a · Dataset selection and targeted evaluations

20 December 2026 · Major · Codex integrates and implements. Claude Fable 5.2
reviews independently and proposes adversarial tests. No model benchmarks
or production portal changes.

## Scope and acceptance

Start with a publisher question and choose datasets before seeing scores.
Preserve ordinary seeded sampling. Support the same selection in the local
workspace, attached CLI, preview/export and installed application.

1. Record up to 500 safe catalogue handles already enumerated on each new
   workspace scan. Browse and filter in Observatory and inspect via CLI.
   Label CKAN package names and DKAN identifiers. Do not fetch every title.
   Indicate incomplete inventories. Keep old and imported scans readable.
2. Scan 1–20 distinct handles in operator order, optionally selecting up
   to three distribution IDs per dataset. Otherwise use the existing first
   three. Require current listing membership and verify resolved identity,
   including CKAN name to package ID. Missing, ambiguous or invalid selections
   must never fall back to random sampling. Preserve origin, installation,
   request budget, robots, cancellation, disclosure and safe key constraints.
3. Save the ordered selection with the run. Reuse naming, pinning and export.
   Report coverage, IDs, a versioned metadata fingerprint and differences on
   reuse. Fingerprint bounded adapter metadata by stable identity, title,
   description, licence and resource presentation. Treat modification time
   separately. Never imply row, schema, source URL or whole-portal equivalence.
   Keep raw descriptions, links and credentials out of the extra records.
4. Explicitly generate questions against a finished scan's exact datasets
   and selected distribution IDs. Recheck site, path, platform and identity.
   Explain exclusions. Keep default generation and older recipes compatible.
   This tests known tables. Blind source discovery belongs to 0.11b.
5. Exercise both loopback adapters, saved records, invalid input, missing
   resources, changed content, CLI and UI, export, repeat and installed wheel.
   Record evidence and remaining limits before treating this phase as complete.

## Review and research

Fable reviews the plan, supplies adversarial fingerprint cases before code
lands and reviews the integrated diff in a fresh session. Codex reproduces
findings and owns implementation. No experimental outcome verdicts in 0.11a.

## Implementation and review record

Base `199fa9e` · plan `e7875dc` · branch `codex/publisher-pilot-011a`.
Codex owns the adapter, sample handling, workspace, documentation and tests.
Claude Fable 5.2 worked in fresh sessions on scoped code, public guidance
and synthetic cases. Codex checked the excerpts and ran all commands.
No reviewer received access to shared services or private run records.

- **Plan.** Five challenges informed the design. Bind CKAN names to their
  package IDs, verify membership before reading selected metadata, exclude
  the inventory from portable plans and retain the source receipt in the
  workspace for question generation. Keep positively listed handles usable
  in partial catalogues. The proposed adapter expansion was unnecessary.
  The adapter already reads up to 500 distributions. The default sample
  uses three. A targeted check can choose the fourth by ID.
- **Adversarial examples.** Fable proposed 26 cases. Codex used them to
  design `tests.test_selection.Selection` and
  `tests.test_terminal.Terminal.test_targets`. These include reordered
  resources, decomposed accents, timestamp-only edits, missing records,
  CKAN name reassignment and a changed saved receipt. A missing selected
  dataset stops the job. The original run remains available for inspection.
- **Integrated review.** Tree `aa503f736982`, five received, three
  reproduced, two dropped. The follow-up reviewed changes to the picker,
  selection, study preview and terminal tests. Four received, two
  reproduced, two dropped. One additional limitation in the initial review
  led to support for `@scan` after a targeted repeat.

| Observation | Evidence and disposition |
|---|---|
| URL in a saved resource label | `test_targets` failed on both adapters with an HTTPS resource title. Filter display labels before storing them. |
| A faithful repeat looked like a selection change | `repeat ID --dry-run` reported changed transport fields. Compare the resolved selection semantics. The test now requires an empty change list and checks a repeat followed by targeted generation. |
| Equivalent Unicode near the limit | `Selection.test_bound` demonstrates the existing adapter cut before normalization. Keep the limit, document the possible mismatch and require a fresh scan if it occurs. |
| Search or failed detection could show misleading success | Existing global CSS hides filtered rows. Chrome confirmed one visible match. `Job.prepare` already rejects missing platforms. |
| More label edge cases | `Selection.test_labels` covers upper-case WWW, bare host paths, mail links and the title “Who pays?”. Retain a valid listing title if a detail label is rejected. |
| A previous scan size could leak into a second scan, or reuse could hide a new selection | `studies.validate` rejects duplicate scans. `selection.configure` rejects explicit handles with reuse. A repeat reads the pinned identifiers and rechecks them on the portal. |

The review changed production behavior and tests twice. There were no
parallel file edits or merge conflicts. This phase provides no measure
of time saved on parallel implementation. Reassess costs and any missed
defects after 0.11b.

## Operator acceptance

Verified the installed wheel with disposable DKAN and CKAN fixtures.
A fresh Fable session read only the installed guide excerpt and returned
five argument lists for a CKAN task. Codex reviewed and executed them
through a restricted harness, then substituted the DKAN handle. Both
runs selected only the fourth transit resource, generated five questions
from that resource, repeated the scan, found zero changed datasets in a
compact comparison and rendered the HTML comparison. No model was asked
to answer the generated questions.

Chrome covered catalogue filtering, keyboard selection, the fourth
resource, the receipt and question coverage on both platforms at desktop
and 390 px with reduced motion. The installed worker checks also exercised
attached operation. See [the operator steps](../src/opendata_agent_check/workspace/guide.md#target-specific-datasets)
and [limits](../docs/reference.md#targeted-dataset-selection).

This increment tests known resources. It does not establish blind
discovery, a publisher benefit or row-level equivalence. Run the full
repository mutation set before merge.

## Checks on the phase branch

- The changed-mutation runner passed the full baseline suite in a clean
  copy (2,225 discovered tests), checked the named tests independently
  and caught all 188 affected mutations against `199fa9e`, including
  32 new ones. The final implementation and tests are in tree `b4e3b8f60198`.
- A clean wheel passed `wheel_workspace_check.py`, `wheel_mcp_check.sh`,
  `wheel_tasks_check.sh` and `validation_check.sh`. Both loopback
  fixtures passed the browser and five-command acceptance runs.
