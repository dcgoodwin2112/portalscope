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
  the change and saved the HTML. Keep interpretation prompts until after
  both timers stop.
- Keep external networking disabled. Close the report and stop any local
  server. Say “Open your saved report now” and start the offline timer.
  Stop when the participant can see the report. Allow twenty seconds.
  Check the synthetic label and both results.
- After both timers, ask why the count was stable and whether anything
  proves a model improved. The same three grants were queried via a
  known address. Only link visibility changed. Record prompted answers
  separately from the initial explanation. Then check that **Check my portal** leads to setup
  without launching any checks. For CLI participants, use
  `portalscope workspace scan --help` instead. Ask what the publisher would do next in their CMS and which
  agent questions they would repeat.
- Mark each exercise pass, fail or pending independently. Investigate
  assistance, an overrun or a mistaken interpretation before claiming
  publisher acceptance. Repeat on the intended event device.

## Operator cross-check

Run `portalscope workspace guide` or read the [same instructions in the checkout](https://github.com/dcgoodwin2112/portalscope/blob/aa0da11a60f5dba8ae223f03d2a2c2936f1223f3/src/opendata_agent_check/workspace/guide.md#try-a-publisher-change-offline)
and export the CLI report to a different filename. Compare the files
byte for byte. If the workspace already contains runs, the example is
available under **Runs → Getting started**. No model approval, portal
credentials or imported recordings are needed.

## Recording the released exercise

Use yes/no for observations and leave unobserved checks blank. Record
elapsed seconds, even for overruns. Record help and technical interruptions
in separate columns using brief anonymous descriptions. Count a navigation
hint as assistance. A technical interruption that prevents observation
leaves that task pending. Keep the original row and note the cause. Do
not restart the clock to discard an overrun.

- Mark retest and saving the HTML separately. Confirm that the file opens
  with both results after shutdown. A preview alone is insufficient.
- For the initial explanation, require a supported finding and a limit
  on what the example establishes. Record whether the stable count was
  explained spontaneously and again after prompting. The card does not
  specifically request the reason for the count, so keep this diagnostic
  separate. Never credit a prompted answer as unaided.
- Score three independent checks. Require an unaided installation, then
  an unaided retest, HTML save and correct explanation within 480 seconds,
  then an unaided offline reopen within 20 seconds. The 480 seconds end
  before shutdown. Mark **pass** only for all three with no causal
  misreading. Mark observed failures **fail**. Otherwise leave missing
  observations **pending**.

## Separate development exercise

Use the [0.13 observer guide](publisher-development.md) after both timers
stop or in a separate session. Keep the development sheet and prompts
out of the released participant packet. Never combine the two rounds.
