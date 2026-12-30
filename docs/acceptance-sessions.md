# Publisher sessions · Observer desk

Keep this sheet private. Use disposable offline homes, no real sites or
model accounts. Assign anonymous session numbers before starting. Never
record codes, URLs, participant names or raw answers. All results are pending.

## Round 1 · Five first-time publishers

Recruit five people who maintain or publish data and have never tried
PortalScope. Offer each the CLI or Observatory. Allow 25 minutes including
setup and discussion. Send only the frozen 0.12.0 wheel, SHA256SUMS and
[publisher-task.md](publisher-task.md) at the session. Card SHA-256
`c0cf7ade0f77bd38cc4e857c79cc598e1dcfd7ea65f7dc73a2f0f38a107d8850`.

Use [first-use.md](first-use.md) and a private copy of the
[observation sheet](publisher-observations.csv). Start the three clocks
separately. Require the same four of five to pass installation, completion
and explanation within eight minutes after setup, and offline reopen in
20 seconds. Count attributing better model answers to the example link
as a causal misreading. Two such errors require revision. Investigate
any step that blocks two people. Keep interruptions and missing checks.

## Round 2 · Planning and upgrade

Use [0.13.0](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.13.0)
and [the observer script](publisher-development.md) in a separate session.
Allow 45 minutes for logistics, with no timed pass threshold. Cover both
local fixtures across sessions. Offer either client. Keep separate
[records](publisher-development-observations.csv) per build and client.
Use release commit 9f66f2c. The 0.13.0 wheel SHA-256 is
`703191a2cf632773c859fea030a48775446bdf8bad23629f5b8bbefb8cd6167d`.

Before hosting, verify checksums, install each wheel in a separate virtual
environment with pip --no-index and rehearse from the project root.

```sh
python3 tools/wheel_publisher_check.py /absolute/013/bin --previous-bin /absolute/012/bin
```

This disposable automated rehearsal ends by discarding its fixtures.
For each actual session use the following observer-only command from
the checkout. Alternate dkan and ckan. Use only the verified published
installations. Keep the task script on a separate screen.

```sh
python3 tools/publisher_session.py dkan /absolute/013/bin /absolute/012/bin
```

The helper prepares a temporary participant workspace, two selected
questions and a scripted trial, then a separate older workspace copy.
Read the quoted tasks in the observer script. Provide the workspace
launch command, trial and questions. Keep the observer terminal open.
Only press Return when the task calls for the change or restoration.
Each change is verified against the same sample in an observer store.
Have the participant save reports outside the temporary store and stop
their app before moving to the upgrade or ending the session.
The helper discards each temporary copy. Rehearsal cannot score a person.

Use only the relevant platform's C and D reports for the interpretation
task. A and B are observer references. Stop the processes after each
session and retain only the anonymized sheets outside the repository.
Report observed difficulties, changes proposed and retest status by round.
Never pool results or count the rehearsal as a participant.
