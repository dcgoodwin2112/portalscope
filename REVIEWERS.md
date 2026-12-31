# Independent review and collaboration

31 December 2026 · [AGENTS.md](AGENTS.md) defines required checks.
The [roadmap](ROADMAP.md#sequence-and-accountable-leads) assigns each
phase. Check [current status](PLAN.md#current-checkpoint) before starting.

## Standing team

| Role | Accountable work | Review responsibility |
|---|---|---|
| Astra (Codex) | Release readiness, integration, execution, compatibility and operational boundaries. Coordinates the repository and owner communication. | Review Fable-led components and reproduce results independently before integration. |
| Claude Fable 5.2 | Cleanup inventory, evidence checks, blind review preparation and research preservation. | Challenge Astra-led work against agreed contracts and operator examples. |
| Claude Opus 5.6 | Independent methods and assurance review. Lead review of preserved evidence and final deletion checks. | Test assumptions, denominators and failure modes. Check combined behavior and independently audit fixes where eligible. |

The driver owns the plan, implementation, tests, documentation, fixes and
handoff. The named reviewer is the first independent reviewer. For work
outside the roadmap record a driver and eligible reviewer before starting.
For a bounded contribution by a reviewer, reassign review of that component.

Use the exact models and verify the returned identities. Never count an
unavailable or substituted reviewer as having reviewed the work. Record
the gap and proceed with independent tasks. Preserve the required
review level before declaring a phase complete.

## Assignment by risk

| Scope | Review allocation |
|---|---|
| Small | Driver checks focused changes. Batch routine copy and styling with the next review. |
| Standard | The named independent reviewer checks the integrated change. The other non-author samples the highest-risk behavior at the checkpoint. |
| Major | Both non-authors independently review the plan and integrated component. Cover contracts, regression risks and fresh operator acceptance. |
| Critical | Add threat review before code, security review of the diff and a separate fresh non-author audit of fixes. Keep one reviewer independent of implementation. |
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

## Shared interfaces

Fable maps callers and existing evidence semantics before any destructive
change. Astra authors cleanup batches and owns integration. Opus checks
methods, consent, disclosure, historical compatibility and installed
artifacts. No author labels their own blind sample or approves their own
fix. When one person writes a control, assign a different reviewer to
verify it against the original version. Keep the final critical audit fresh.

The [cleanup plan](docs/cleanup.md) governs removals. Use the existing
phase record to document before and after counts, compatibility checks,
retained findings, risks and rollback. Low-fidelity sketches using existing
sanitized evidence may inform cleanup. Production feature work waits
for the owner to accept [1F readiness](docs/cleanup.md#exit-checks).
Astra tracks published retirements separately. Apply the same safety and
compatibility checks to each release. Opus independently checks the
evidence and disclosure claims of the first verification workflow.

## Working in parallel

1. Name the owner, allowed files, frozen interface, examples, exclusions
   and acceptance checks. Prefer a source-only draft or patch for small
   modules. Use separate worktrees for concurrent edits. Pause overlapping
   edits when a shared contract changes.
2. Collect independent findings before discussion. Require a concrete
   example or test for a defect. The assigned reviewer checks the proposed code and selects
   independent tests. Astra coordinates integration and records tradeoffs.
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
was no controlled time comparison or reliable cost total. The [rotation checkpoint](PLAN.md#rotation-checkpoint) evaluates the new
assignment pattern separately. Keep concurrent edits disjoint and use
an independent methods critique before any live study.
