# 0.15c · Publisher handoff

24 December 2026 · Base 96d0365 · Standard. Codex owns the offline
brief, rehearsal, roadmap and handoff. No server, UI or grading changes.
Keep the initial recordings, access code, launch kit and all private
paths out of Git. No live sites, benchmark runs, release or distribution.

## Before rehearsal

Fable 5.2 recommended checking the installed CLI against a verified copy
with networking disabled. Opus 5.6 recommended switching away from the UI
mid-demo and testing the extracted handouts without the server. Both
distinguished automation from human presentation. Codex screens public
copy, synthetic scenarios and control labels for tool-free reviews.

Use a clean Chrome profile on the demo Mac. Require a fresh operator to
choose the controls from their labels. Record any intervention and check
the results locally. Verify the standalone fallback without a session,
including the case where the original preview details are absent from
the reports. The human acceptance target is eight minutes, no coaching,
with the fallback available in 20 seconds on the event equipment.

## Evidence and handoff

- Codex ran the installed 0.10.0 demo build based on 96d0365 with
  fresh temporary restores. The installed CLI read the recordings
  without the browser. A second lookup pass blocked socket and child
  process creation inside each installed CLI invocation and checked
  every input digest afterward. The only new file was the workspace
  lock. No use of the editable install for these lookups.
- Opus 5.6 chose controls from a screened menu without seeing the
  source, workspace, credentials or browser. Codex replayed the choices
  by label in Chrome with an automated driver that handled focus,
  scrolling and waiting. The first sequence stopped on action 3. The
  **Data API** layer excluded **API discovery link**. After adding the
  **Access** cue, another fresh Opus session chose a complete 13-action
  sequence. It ran without intervention at 1024 × 576. This measures
  control selection and playback, not human timing or visual navigation.
- The CKAN maximum was identical in the source set (Q11) and the
  two-question run (Q2). The recorded row position comes from the
  0.14g order study. Matched by method, question, trial and confirmed
  call, the three previews retained 111, 111 and 100 rows. Direct and
  Guided included the row and value. Only Guided was correct. The
  separate DKAN Guided comparison had two gains, two losses and two
  wrong both times. The scan had one sampled dataset, 26 checks and
  a successful DataStore query despite the failed homepage link check.
- Fable 5.2 reviewed the integrated copy. Rechecked the one-hour
  session, code rotation, scope and query outcome against the source
  and records. Clarified the selected preview, query and hint wording.
  Opus 5.6 independently read the final path and fallback instructions.
  Disambiguated handout 02 from shortcut 05 and added a warning against
  relaunching while sharing. Both returned model identities matched.
- The three extracted reports opened in Chrome offline. After inserting
  the recorded-demo label, all three installed CLI exports matched the
  handouts byte for byte. The reports omit individual preview details,
  so the [standalone briefing](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/publisher-demo.html) carries
  that example. It fit without horizontal overflow at 320, 390, 1024
  and 1280 pixels and each example fit the two projector viewports.
  In a separate drill Codex stopped the server during CKAN inspection
  and switched to the preloaded offline tab from the extracted kit.
  The example and comparison remained available.
- The private handoff manifest covers 23 files including the wheel,
  demo launcher, replay script, snapshot manifest, served UI assets,
  presenter notes and archives. Publisher ZIP SHA-256
  `69efe7c191b48ee58c9afc82552f08026b983dcda7019f5253db14e5eb34ed41`.
  No private workspace files are in the four-file audience archive.
  The original three-report ZIP remains available separately.

## Operator checks on the demo Mac

From the private demo directory, run the following before sharing.
The checker restores into a temporary folder and reads the scan,
question set, individual attempt, comparison and all three reports.
Never point a workspace command directly at the snapshot.

```sh
shasum -a 256 -c Handoff.sha256
./install/bin/python -IB c/check.py
```

The [presenter card](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/demo-presenter.md) is the operator path.
Allow a human to drive once without coaching on the event equipment.
Measure from the opening sentence to the closing question. In a separate
drill, time the switch to the briefing from a stalled example. If a
number differs, access details appear or a file fails verification,
stop using the affected artifact. Use the verified standalone briefing.
The presenter decides whether to proceed. Freeze two days before the
confirmed event. Only address blockers after that point, then recheck
the manifest and repeat the affected path. The date is unconfirmed.

No software release or change to runtime behavior. The separate
pre-merge suite and mutation checks remain outstanding.
