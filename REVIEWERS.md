# Independent review and collaboration

24 December 2026 · [AGENTS.md](AGENTS.md) defines risk and required checks.
This file assigns work. CLAUDE.md imports the same workflow.

## Standing team

| Role | Default work | When writing code |
|---|---|---|
| Codex · driver | Own scope, user communication, integration, verification, release readiness and the final recommendation. | Give shared contracts and integration changes to Fable for review. |
| Claude Fable 5.2 · primary reviewer | Challenge the plan and implementation. Trace failure cases across the CLI, server and UI. | Take a bounded feature, test, analysis or repair. Codex integrates and tests. Opus reviews the authored component. |
| Claude Opus 5.6 · tertiary reviewer | Independently challenge the most important assumption, test the operator experience, and audit fixes. | Take an isolated component or alternative design. Codex integrates and tests. Fable reviews that component. |

Use the exact models and verify the returned identities. Never count an
unavailable or substituted reviewer as having reviewed the work. Record
the gap and proceed with independent tasks. Preserve the required
review level before declaring a phase complete.

## Assignment by risk

| Scope | Review allocation |
|---|---|
| Small | Driver checks focused changes. Batch routine copy and styling with the next review. |
| Standard | Fable reviews the integrated change. Opus samples the highest-risk behavior or user path at the phase checkpoint. |
| Major | Ask both independently before implementation. Fable covers contracts and regression risk. Opus covers scope and a fresh operator task. Recheck the integrated change with the non-author reviewers. |
| Critical | Add a threat review before code, a security review of the diff and an independent fix audit. Assign a non-author to each, normally Fable for security and Opus for the final audit. Keep one reviewer free of implementation in the affected boundary. |
| Research and roadmap | At major decisions collect both independent rankings or interpretations before sharing conclusions. Validate controls, denominators and evidence separately. Report unresolved research conclusions to the owner. |

These are responsibilities within the checks in AGENTS.md. Combine
compatible assignments in a single brief. For Major and Critical changes,
ask for concrete adversarial inputs before implementation settles.
Use fresh sessions for integrated review,
operator acceptance and audits. Label a static walkthrough as such.
Only claim an exercised task when someone actually ran it. A new
session of an authoring model cannot independently approve that work.
If both partners contribute, keep ownership disjoint and name a
non-author for integration and each boundary. Use a reviewer outside
the boundary for grading and analysis validation. Never ask an evaluated
model to validate its own performance. Keep local models under evaluation
out of reviewer roles.

## Working in parallel

1. Name the owner, allowed files, frozen interface, examples, exclusions
   and acceptance checks. Prefer a source-only draft or patch for small
   modules. Use separate worktrees for concurrent edits. Pause overlapping
   edits when a shared contract changes.
2. Collect independent findings before discussion. Require a concrete
   example or test for a defect. Codex checks the proposed code, writes
   or selects independent tests, resolves tradeoffs and integrates.
3. Record model identity, authorship, evidence, decisions, retests and
   unresolved risks in the phase record. Keep routine reviews to one
   exchange and significant disputes to two. Resolve reproducible safety
   defects regardless of review count. Escalate changes of direction
   and authorization gaps to the owner.

## Information boundary

Confirm that the owner has authorized the reviewer, scope and
materials. Keep private permissions and checkout access separate
from review instructions. Review access alone never authorizes
inference on a benchmark, publication or access to connected services.

### Disclosure check

1. Select the smallest useful excerpt or diff. Name the revision, assigned
   role and relevant caller checks. Inspect the exact outgoing text,
   including comments, test fixtures, deleted lines and surrounding context.
2. Exclude credentials, secrets, private datasets, raw model transcripts,
   personally identifiable information and customer data, even when
   embedded in a permitted file. Also omit raw replies, sensitive paths
   and publisher-identifying URLs. Replace sensitive literals with inert
   placeholders or use synthetic examples. Check any previously authorized
   aggregate counts for identifying details. If material cannot be separated
   safely, keep it local and record the gap.
3. Use fresh, tool-free sessions for static review with no implicit access
   to project files or services. Verify the returned model identifiers.
   Record the scope, omissions, findings and local verification in the
   phase record without including raw transcripts.

## Historical assessment after 0.11a and 0.11b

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
