# First use · Independent publisher exercise

Use the installed development wheel in a fresh Python 3.11+ environment
outside the source tree. Use an empty private workspace. The publisher
should have the installed command and the quick start. Keep this scoring
sheet with the observer. Record version, device, viewport, elapsed times,
any help, interpretation and blockers. Keep codes and personal data out
of the notes.

## Publisher task

Find one change you could make on a sample portal, check it again and
take away a report. Explain what changed and what you would test next on
your own portal. Do not start a check on a real site.

## Observer checks

- Start timing at the first command. Allow eight minutes. Record the
  actual time and any assistance. Do not count an automated rehearsal
  as human acceptance.
- Verify the publisher identified the missing homepage link, simulated
  the change and reopened the downloaded HTML. Ask which data changed,
  why the count was stable and whether anything proves that a model
  improved. The same three grants were queried via a known address.
  Only link visibility changed.
- Stop the server and disconnect external networking. Separately time
  opening the previously downloaded report from the device. Allow
  twenty seconds. Check the synthetic label and both results.
- Check that **Check my portal** leads to setup without launching any
  checks. Ask what the publisher would do next in their CMS and which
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
- If given an older workspace, can they read a saved report, identify
  the need for a fresh baseline and avoid calling an already edited
  state the original?

For an automated cross-check from the repository, run
`python tools/wheel_publisher_check.py /path/to/installed/venv/bin`.
Add `--previous-bin /path/to/previous/venv/bin` for the upgrade case.
Use clean installations of the current build and 0.11.0. This command
creates its own temporary sites and workspaces. It does not time people.
