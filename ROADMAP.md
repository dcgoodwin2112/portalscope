# PortalScope · AI Agent Observatory

*See how AI agents use your open data. Understand where they struggle. Verify what makes a difference.*

[Intent](INTENT.md) · [Current checkpoint](PLAN.md#current-checkpoint) · [Cleanup inventory](docs/cleanup.md) · [Review roles](REVIEWERS.md)

## The next useful outcome

A publisher asks **“Did our change help this agent answer this question?”** An operator can reproduce the check from the CLI, a developer can inspect the journey in the Observatory, and a colleague can act on a one-page finding. All three should be able to tell when the evidence is inconclusive.

Start with a **known table** on DKAN and CKAN. State who chose it. Finding a table independently is a different test. Label scripted checks and real model attempts separately. The first product milestone after cleanup is a repeatable verification workflow. A general claim that an edit improves AI performance requires stronger evidence.

## Sequence and accountable leads

The owner accepted the cleanup scope at `c826ed4`. [2A](phases/verify-replay.md) and [2B](phases/follow-journey.md) are implemented locally. [2C](phases/discovery-feasibility.md) ended with a decision to stop tuning on the same examples. Track progress by verified removals, preserved evidence and safe upgrades. No calendar deadline grants a pass or authorizes a release. Reuse phase records, fixtures and existing test tools.

| Phase | Lead | First review | Deliverable |
|---|---|---|---|
| 1A · Freeze | Astra | Fable | Separate the published base, draft and current candidate. Identify ordinary fixes worth retaining and the unresolved acceptance work. Obtain the owner's scope decision before integration. |
| 1B · Inventory | Fable | Astra | Account for each entry point, its callers and its evidence role. Mark what can go now, which readers survive and which findings survive. Read-only. |
| 1C · Safeguards | Fable | Opus | Pin old records, machine outputs and a small set of neutral checks before cutting affected code. Astra reproduces them. |
| 1D · Trim | Astra | Fable | Prepare a smaller candidate from the public base. Exclude unshipped specialist additions. Keep only independently verified general fixes. |
| 1E · Remove | Astra | Fable | Cut obsolete code and assets in reversible groups. Give published interfaces an explicit migration path. Record actual removals separately from hidden controls. |
| 1F · Verify | Astra | Opus | Demonstrate the retained workflow on fresh installs and upgrades. Bring blockers, exceptions and a recommendation to the owner. |

The [five deletion groups](docs/cleanup.md#deletion-batches) describe related changes. Work in dependency order. During early development remove obsolete commands directly, document the break and keep old evidence accessible. The [operator reference](docs/reference.md#changes-to-supported-commands) lists the 16 commands and 20 options removed. The [current review](phases/verified-core.md#scope-review) covers the installed CLI, archived results and the optional Runs, Journey and Compare views. Journey follows a recorded attempt. Live inspection stays in 2B.

### The readiness decision

- **Proceed** only after the [1F checks](docs/cleanup.md#exit-checks) pass and the owner accepts the retained scope. An operator using a short quickstart must be able to run and repeat an ordinary test on both platforms without a dashboard or dataset-specific instructions. Reopen retained records with the existing inspection and offline views.
- **Narrow** if work is unfinished or a cut is risky. Record the remaining cuts, owners, reasons and evidence needed to resume. Keep 1F open until the work is finished or the owner explicitly retains an item for a documented general task. Safety and compatibility failures always block.
- **Stop** for a safety regression, misleading evidence, loss of access to supported records, an unclassified public interface or unintended changes to retained automation. These checks cannot be waived.

The development build reached 9 root commands and 43 workspace operations. Counts alone do not decide readiness. Check the [retained tasks](docs/cleanup.md#exit-checks) and separate remaining experiment internals from the everyday workflow. A passing checkpoint never authorizes publishing.

## Explore the experience during cleanup

Astra leads a low-fidelity design exercise once assigned. Fable checks task wording and Opus checks attribution. Use the same sanitized recording in all three layouts. No production code, real-time feed, new model runs or portal requests. Sketches inform the work. Selecting a redesign is optional for both 1F and 2A.

| Concept | What to try |
|---|---|
| Agent Inspector | Select a step and inspect the call, response, retained evidence and limits. |
| Live Observatory | Replay recorded events in order. Label playback clearly and leave unobserved steps blank. |
| Verification Workspace | Put the before/after evidence, retest action and forwardable finding together. |

Start with Inspector plus a compact retest panel as a hypothesis. Use the first-page script as a control. The portal reported 137 rows and returned 10. Can a reader explain why a total was possible and a distinct count was declined, without inventing an access failure? Also try an incomplete recording and a positive control. Never fill gaps for an animation.

Once separately authorized, alternate the order for unfamiliar publishers and CLI operators. Compare with the existing summary. Ask what happened, what is unknown, who should act, what they would retest and what they would forward. Record correctness and unsupported conclusions before preference or speed. Keep the existing frozen acceptance exercises separate.

Prefer the simplest layout that improves correct diagnosis and next steps without increasing false attribution. If readers mistake a script for a model or a write for comprehension, fix the evidence labels first. If the short finding works as well, keep it prominent and make the timeline available on demand. Without reader evidence, the design choice remains provisional.

## Verification and discovery

The three items below reached their local checkpoints. The next useful evidence is a publisher or independent operator interpreting the finding, including when the correct action is to wait. Human observation and fresh model runs require separate authorization. Keep the experience CLI-first and let publishers control deployment.

| Priority | Lead / review | Evidence to move on |
|---|---|---|
| [2A · Verify and replay](phases/verify-replay.md) | Astra / Fable | Complete the known-table workflow below on both platforms. Opus independently checks the comparison and disclosure boundaries. |
| [2B · Follow live](phases/follow-journey.md) | Astra / Opus | Add live observation only if it helps diagnose an in-progress task. CLI and Observatory agree on events. Pausing the display leaves execution unchanged. Reopening the run reproduces the verified history. |
| [2C · Test discovery feasibility](phases/discovery-feasibility.md) | Fable / Astra | After an independent operator completes 2A and uses the finding to choose a next action, test a URL and question on unfamiliar catalogues with competing sources. Keep shortlists, supplied identifiers and connected access separate. |

### 2A acceptance example

Use the existing inspector and replay where possible. Require a scripted demonstration on each platform. It tests the workflow only. Add model attempts only with separate authorization and limit any claim to that model, configuration, task and data.

1. Choose a known table and task. Before looking at results, specify the primary outcome, attempts per condition, comparison rule, limits and treatment of missing attempts. Include unchanged controls. A single repeat gap is descriptive.
2. Reopen an attempt without sending requests. Show what the portal returned, any confirmed write to a later model request and what remains unknown. For scripts, mark model delivery and model cost inapplicable.
3. Have the authorized operator change one thing on a disposable local fixture. Repeat under matched conditions. Verify restoration before reuse or document disposal. Keep failed and missing attempts visible.
4. Demonstrate a known positive control, an unchanged case with no gain and an inconclusive case. Compare answer support, source, coverage and cost. If evidence cannot sustain the declared comparison, **inconclusive is the correct result**. No improvement is required to pass.
5. Produce consistent machine-readable output and a **one-page finding** from the same record. Include scope, evidence, verdict, limitations, next action or reason to wait, responsible party if known and safe reproduction instructions. Check the finding offline without exposing private text, paths or credentials.

Keep basic comparison and the finding in 2A. No separate report center or comparison project. Preserve unattended regression checks. Defer advanced visualization, scheduling, ranked advice, new platforms and new studies until a recurring user task warrants them. Live observation of external sites and staging each require separate permission. Staging still requires replicated benefit, a willing publisher, request limits and rehearsed rollback.
