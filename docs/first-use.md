# First use · Independent publisher exercise

**Observer only · pending human observation.** Use [the participant card](publisher-task.md)
and record each session with the [blank sheet](publisher-observations.csv).
Use five new publisher-side operators and the same card for this round.
Record its revision. Keep the worked example in the README and these
observer notes out of the participant materials.
Test the published 0.12.0 wheel in a fresh environment outside the
checkout. Check the wheel SHA-256 against the release and
`76e42335e399a8499692c43ba6f6875e9b46f8b06c35bb6bfb8987d473463d4c`.
Stage the wheel and checksums first. Use a fresh OS account or disposable
home, with an empty workspace, loopback available and external networking
disabled. Provide Python 3.11+, a browser and the offline task card.
Never collect codes, portal addresses, personal data or screenshots of private work.

Time setup from the start of checksum verification until
the version prints. Time the exercise separately from the first PortalScope
command after setup. Keep the observer script hidden. Give no navigation
hints. Record any help, timeout, abandonment or incorrect interpretation as
a failure of the affected unaided task. Record technical interruptions
separately. Do not replace participants for slow results.

## Decision rule before observation

Aim for at least four of the same five people to install unaided, complete
the exercise within eight minutes, explain the evidence correctly and
open the saved report within twenty seconds. Require both a supported
finding and a limit on interpretation. Record all three timings and each
check separately. Two or more causal misreadings require revision.
Leave the round pending until five sessions are recorded. This is a small
usability check, not a population estimate. Keep filled sheets private.
After a failure, record the obstacle and retest any fix with new operators.
The published exercise does not assess development-only planning.

## Prepare a participant packet

Keep the wheel, `SHA256SUMS` and a copy of `publisher-task.md` together.
Give each participant just those three files in an empty directory.
Use the first 12 characters of the task card SHA-256 as its revision.
Use a fresh copy of the observation sheet outside the checkout.

## Observer checks

- Start the exercise timer at the first PortalScope command after setup.
  Stop when the participant explains the result and has the HTML file.
  Allow eight minutes. Record actual time and help. Ask follow-up
  questions after timing and record any prompted answers separately.
- Verify the publisher identified the missing homepage link, simulated
  the change and reopened the downloaded HTML. Ask what the exercise cannot prove, which data changed,
  why the count was stable and whether anything proves that a model
  improved. The same three grants were queried via a known address.
  Only link visibility changed.
- Keep external networking disabled. Close the report and stop any local
  server. Say “Open your saved report now” and start the offline timer.
  Stop when the participant can see the report. Allow twenty seconds.
  Check the synthetic label and both results.
- After the timed exercise, check that **Check my portal** leads to setup
  without launching any checks. For CLI participants, use
  `portalscope workspace scan --help` instead. Ask what the publisher would do next in their CMS and which
  agent questions they would repeat.
- Mark each exercise pass, fail or pending independently. Investigate
  assistance, an overrun or a mistaken interpretation before claiming
  publisher acceptance. Repeat on the intended event device.

## Operator cross-check

Run `portalscope workspace guide` or read the [same instructions in the checkout](../src/opendata_agent_check/workspace/guide.md#try-a-publisher-change-offline)
and export the CLI report to a different filename. Compare the files
byte for byte. If the workspace already contains runs, the example is
available under **Runs → Getting started**. No model approval, portal
credentials or imported recordings are needed.

## Optional follow-up after both timers stop

Use a separate disposable workspace with a prepared, reversible local
fixture. Keep it separate from the timed task. Give the publisher a
verified question set and the fixture address. Agree on limits, unchanged
controls and the change before inspecting scores. The observer manages the
fixture and confirms each state. PortalScope never edits the portal.

Ask the publisher to create a named baseline, repeat it without a change,
test a homepage link edit and repeat after verified restoration. Ask for a
decision report that someone else can open offline. Let the publisher
choose the CLI or Observatory. Record where they sought help.

- Can they distinguish a readiness improvement from a change in correct
  answers? Direct and Guided use a known address in the scripted exercise.
- Can they explain why the baseline and edited run determine regression
  while controls help assess variation? Remove the controls in a preview.
  The same limits apply and the report loses its observed range.
- Can they distinguish the saved regression check from the decision
  report, reopen the latter and explain why it cannot prove cause?
- For a separate development-build check, give them a copy of a 0.12.0
  workspace on a disposable fixture. State that an edit is already live
  and no restoration has been verified. Can they read the old report,
  choose future changes, confirm the selection and save a new evaluation?
  Ask them to find both histories and explain which controls are eligible.
  Keep these observations outside the timed release exercise.

For an automated cross-check from the repository, run
`python tools/wheel_publisher_check.py /path/to/installed/venv/bin`.
Add `--previous-bin /path/to/previous/venv/bin` for the upgrade case.
Use clean installations of the development build and published 0.12.0. This command
creates its own temporary sites and workspaces. It does not time people.
