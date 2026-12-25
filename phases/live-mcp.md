# 0.14b · Live local MCP trials

23 December 2026 · Base 5eb9446 · Critical. Codex owns the workspace
registration, runner integration, clients, tests and docs. Fable 5.2
reviews scoped source, with no private records or credentials.

## Acceptance and limits

Use the existing read-only task broker and shipped profiles for local
DKAN HTTP and CKAN stdio. An owner grants access to a registered
loopback portal at process startup. A user explicitly selects MCP on
saved generated questions. Preview operations, limits and disclosure
before launch. Test denial, shutdown, restart, matched results and
reports in the CLI and dashboard. Use the deterministic first-page
script against both local installations. No new model inference,
external portal, installation, portal change or hybrid method.

## Before work

Fable's independent threat review emphasized the separate CKAN child,
origin pins, launch-time checks, command identity, cancellation and
secret handling. Restrict Node to an owner-specified trusted installed
package, check its version and entry, use fixed environment keys and
bind the destination through the broker. Never accept a command from
a client or study. Keep grants out of saved plans. Retain explicit
profile and runtime limits in previews and recheck before launch.
The child is trusted local software and governs its own HTTP traffic.
PortalScope counts its protocol calls separately. No claim of isolation
for code outside the PortalScope process.

## Shared workflow

Use a registered origin and a saved generated question set. Select MCP
in the dashboard or preview `workspace trials SET --with-mcp --dry-run`
and pass the matching approval. The owner supplies the endpoint or
installed program. Plans carry method choices. Private previews and
settings include a binding for the approved installation. The published
report omits that binding. Keep model disclosure separate. The existing
task runner, grading, access comparison and recorded MCP profile are
shared with the file CLI. See the [operator steps](../src/opendata_agent_check/workspace/guide.md#run-local-mcp-trials).

## Review and fixes

Codex integrated the changes. Claude Fable 5.2 reviewed scoped material
in fresh read-only sessions against the 5eb9446 base. No private artifacts
were supplied. The operator session received installed help and a guide
excerpt. Codex executed the proposed workflow.

| Assignment | Reproduction or risk | Decision and evidence |
|---|---|---|
| Integrated security review | A changed program or stale browser selection could run with the wrong limits. The CKAN entry alone does not identify its dependencies. | Pin Node and the installed npm tree. Check the reviewed profile and limits at launch. Reject changed package contents and changed attempts in `LocalMCP.test_registration` and `test_stop`. |
| Cancellation | A stop while waiting for a tool could block session cleanup. | Preserve the bounded HTTP session DELETE. Confirm it in `test_stop`. Stop a running fixture process in `test_stdio_stop`, verify child exit and reuse. |
| Local integration | The first CKAN exercise masked the literal localhost in native requests because it was treated as an environment secret. The saved target could disagree with its workspace. | Derive the two host policy keys from the public origin. Retain redaction of the CA path. Check target equality before accepting grades. Reopen fresh installed runs on both sites. |
| Fresh fix audit | Three conditional concerns about bypassing the guard, cancellation cleanup and stale approval. | All three cleared. The client calls channel post and end directly. Stdio starts inside post. Study approval hashes the complete preview including MCP bounds. CLI tests rejected mismatched approvals and missing registration. |
| Operator | Four usability points covering shared launch flags, run ID, report steps and interruption. | Verified the commands, clarified all four in help or the installed guide and reopened both saved reports. |

The audit also raised four residual considerations. Node and the npm
installation require trusted parent directories. Keep those directories
under operator control. Rechecking the bounded tree can delay other
workspace actions during preview. The private installation fingerprint
is visible to authorized clients. DKAN accepts a development hostname
pinned to loopback for local TLS. CKAN requires localhost or 127.0.0.1.
These are intentional limits of the single-owner workflow.

## Validation

- Both local sites completed two row-count questions through Direct,
  Guided and MCP. Each method answered both correctly on each portal.
  DKAN used two tool calls and four protocol requests. CKAN used two
  tool calls and six protocol requests. This verifies a scripted path
  only. A loopback provider exercised model tool calls in `test_model`.
- Headless Chrome exercised keyboard selection, reduced motion, study
  preview, live launch, matched cells, Journey and saving reports at
  1360 and 390 pixels. The installed CLI attached to a worker, stopped
  a run and launched a new one on each site. Restarting without grants
  preserved inspection and blocked new MCP trials.
- Named evaluations repeated successfully on both portals. DKAN matched
  all three methods across runs. CKAN matched Direct and Guided across
  runs. Private stdio arguments prevent confirming identical programs
  from the portable recording. Within each run all three matched.
- `Terminal.test_live_mcp` covers the paired CLI scenario including
  rejected launches without portal traffic, usage, redaction and restart.
  The full suite passed 2,606 tests. All 92 named baseline groups passed
  and all 386 affected mutations were caught, including 18 new cases.
  An early reversal was also rejected by a downstream check. The test
  now checks the specific diagnostic. The final help edits passed 44
  targeted tests and the rebuilt wheel passed both portal fixtures.
  Full mutation sweep and release CI remain separate gates.

Next, link a changed answer to the evidence each method delivered.
Keep hybrid trials separate until the two routes can share a verified
origin, dataset and explicit limits.
