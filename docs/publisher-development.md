# Publisher acceptance · 0.13.0 pre-release

**Observer only · human observations pending.** This exercise checks
planning, interpretation and returning after an upgrade. It has no time
target. Keep [the published starter exercise](first-use.md) separate.

## Prepare the session

Use the installed build and a disposable loopback DKAN or CKAN fixture.
Exercise both platforms across sessions. Disable outside networking. Use
two verified row-count questions and scripted Direct and Guided trials.
Prepare the homepage without the API link. Make a copy of a separate
0.12.0 workspace with a saved evaluation and regression report on a
second fixture where the edit is already live. Keep the address and
question revision stable for each fixture throughout its exercise.

Give the operator the fixture address, the saved questions and the
choice of Observatory or CLI. The observer alone changes or restores
the fixture and checks the link state with the same readiness sample.
Read only the quoted tasks, one at a time. Do not demonstrate the controls.
Log help separately from technical interruptions. Keep observations private
and omit names, addresses, codes, answers and raw transcripts.

## 1 · Plan and pause

> We want to publish a homepage link to the API description. Set up a
> comparison using both questions and both methods. Require full matching
> and allow no lost answers for either method. Save a named baseline.
> Record the plan and run a separate unchanged control, then test the
> edit and finally the restored portal. Tell me when you need each
> change. Pause after testing the edit.

Verify the initial state and wait for a named baseline and unchanged
control before adding the link. Verify the edit without changing the rows.

> What can you tell a colleague now? Show me the evidence and explain
> what you would do next.

Credit an explanation that the plan is incomplete even if both methods
are within limits. The check compares the baseline and edit only.
No planned control range is available yet. Capture the first explanation
before follow-ups. A claim that the change is safe or improved an agent
based solely on these results fails this check.

## 2 · Finish and share

> Finish the comparison and give a colleague a report they can reopen
> offline. Explain what changed and what remains uncertain.

Restore and verify the original homepage before the final run. Check that
the operator finishes the scheduled step and saves the decision report.
Close the app and have them reopen the HTML. The link became visible,
then disappeared. The scripts already knew the table address. A stable
answer or a range from two controls cannot prove causation.

Use two separate examples for the following question. Prepare a manual
selection that differs from a finished plan by dropping one control, and
a second plan with an omitted control, a finished edit and an extra repeat.
Use disposable copies so the operator's report stays intact.

> Which runs count toward each comparison? What can you conclude from each?

Credit recognition that the manual result is separate and that an extra
repeat cannot replace the missing step. An omitted or interrupted step
cannot be filled later. A full retest needs a new evaluation.

## 3 · Return after upgrading

Open the older workspace copy with the published 0.13.0 build.

> This edit is already live. Nobody has verified a rollback. Find the
> previous report and set up these questions to measure our next change.
> Run the questions and save today’s results as a new baseline. Show
> where you would look for each set of results.

Check that the operator reads the saved report, chooses future changes
from today's state, verifies the selected questions and target, runs
a new test and explicitly saves a new named baseline. Old repeats remain
historical. They cannot serve as controls in the new evaluation.

## Offline examples for the observer

If using the local observer packet, each platform has four HTML reports
from the same scripted setup. A shows a pending restoration. B shows the
finished plan. Keep these as observer references until the operator has
explained their own run. For the two separate examples in task 2, show
only C and D for the relevant platform. C drops the unchanged control from
a completed plan. D has a skipped control and an extra repeat. Neither
example changes whether the baseline and edit met the limits.

## Record and review

Copy the [blank sheet](publisher-development-observations.csv) outside the
checkout. Use one row per session with the exact build revision. Mark each
observed check yes/no and leave unobserved checks blank. Record assistance,
technical interruptions and blockers without identifying details. Mark
**pass** for all checks completed unaided, **fail** for a missed check or
assistance, and **pending** for missing observations without a failure.
Investigate each failure before claiming readiness. Repeat fixes with new
operators. Report observations by build and client separately from 0.12.

For an automated cross-check, run
`python tools/wheel_publisher_check.py /path/to/installed/venv/bin`
and repeat with `--previous-bin /path/to/0.12.0/venv/bin`. This checks
local fixtures and saved reports. It cannot score an operator.
