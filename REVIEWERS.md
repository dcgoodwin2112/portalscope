# Independent review and collaboration

20 December 2026 · [AGENTS.md](AGENTS.md) defines the single development
workflow and when each review applies. CLAUDE.md imports it.

## Assignments

Codex coordinates the approved pilot, integrates changes, reproduces
findings and decides engineering tradeoffs. Claude Fable 5.2 is the
independent partner. Record the actual model, scope and revision.
Do not represent a fallback as the requested model. If a reviewer is
unavailable, continue independent work and record the outstanding review.
Use an authorized independent alternative only when permitted.

| Assignment | Brief |
|---|---|
| Plan | Fresh Fable session challenges scope, sequencing, reuse, privacy and acceptance. Include threats and controls for Critical work. |
| Adversarial cases | Before implementation settles, provide concrete inputs and expected results. The implementer verifies the tests. |
| Integrated review | Fresh independent session reads the diff and contracts. Try to break claims. Include policy, trust boundaries and disclosure for Critical work. |
| Fix audit | A separate fresh reviewer checks security fixes and the relevant residual risks. |
| Operator acceptance | Fresh session gets installed tools, documentation and an end-user task. Capture errors, blocked work and misleading success. |
| Research | Before trials, critique the study design. After trials, analyze the same approved evidence separately before exchanging interpretations. Preserve material differences in the record and report. Refer unresolved research conclusions to the owner. |
| Roadmap | At major milestones independently rank options before exchanging proposals. |

Reviewers do not share the author's conversation. A fresh session of the
authoring model does not independently audit that model's own component.
Codex reviews Fable implementations and Fable reviews Codex implementations.
Keep analysis and grading authors independent from validation of their
methods. Do not give local models under evaluation a reviewer role.
Time-box feedback to one exchange for routine issues, two for substantive
disagreements. A reproducible safety defect still needs resolution.

## Information boundary

The coordinator checks the exact input before hosted review. Share the
minimum necessary tracked source, public docs, synthetic examples or
approved aggregate counts. Exclude private workspace files, portal URLs
identifying publishers, transcripts, raw replies, credentials, grants,
private keys and customer records. Review aggregate breakdowns for
identifying details. Use read-only sessions without tools when excerpts
suffice. Never give reviewers implicit access to shared services.

## Pilot

For 0.11a Codex owns production and test integration. Fable reviews the
plan, supplies adversarial cases and reviews the integrated work. For
0.11b consider one isolated implementation after agreeing a small
interface, examples and ownership. Use separate worktrees and disjoint
files for concurrent writes. Pause parallel work when contracts move.
Codex integrates and runs combined checks. Coordinate expensive suites.

After two phases, assess material changes to behavior, grades, privacy
and research validity, defects missed, operator outcomes, turnaround,
usage and integration rework. Retain parallel implementation only when
time saved exceeds coordination and rework. Revisit assignments before
adding orchestration tools.

### Assessment after 0.11a and 0.11b

Keep the risk-based reviews. The 0.11a label filtering and repeat preview
and the 0.11b order comparison and protocol failure handling all changed
after review. Claims about missing guards sometimes came from excerpts
that omitted caller checks. Include those checks in future briefs and
require executable counterexamples before changing behavior.

In 0.11b Fable drafted one pure scoring module. Codex wrote independent
tests, corrected signed zero handling and integrated the module. No
concurrent writes, merge conflicts or orchestrator were needed. There
was no controlled time comparison or reliable cost total. Keep isolated
assignments optional. Do not expand parallel production edits on this
evidence. Use an independent methods critique before any live study.
