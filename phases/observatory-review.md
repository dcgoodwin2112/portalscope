# Observatory workflow review

22 December 2026 · Publisher experience after [0.11 validation](0.11-validation.md).
Codex exercised the installed wheel with disposable stores and two
fixture portals. Claude Fable 5.2 separately reviewed navigation,
run setup and report excerpts. These are observed interface behavior
and design hypotheses. No external user research is implied.

## What we exercised

Using keyboard login and reduced motion, run portal checks, open
the first failure, generate questions from the scan, start a
scripted two-method agent test, rerun it with the original selected
as baseline, compare, save and reopen the rendered comparison.
The scripted path tests workflow only. It made no further real-model
requests. Both DKAN and CKAN completed the flow.

- At 1360 × 930 the setup page placed the trial launch action about
  1,371 pixels from the top. At 390 × 844 it appeared around 3,061
  pixels on DKAN and 3,126 on CKAN. Operators must get past a long
  list of questions even when they only want the first one.
- DKAN generated 14 questions and CKAN 15. Both screens read
  “1 of 15 selected.” The denominator described a cap instead of
  the available questions. The trial estimate read “1 questions”
  and “1 attempts.”
- Rerunning the agent test already preselected the correct baseline
  on both fixtures. Keep this useful shortcut. Portal readiness
  retests have separate sample and selection choices.
- The results distinguish scripted tests from real models and show
  incomplete coverage. The findings inspector opens a failure with
  evidence. Keep those distinctions visible throughout the workflow.
- Run history emphasizes state and coverage. Saved reports use UTC
  timestamps and short IDs. The rendered report has a meaningful
  heading, but the list makes it hard to identify without opening it.
  Do not expose private portal addresses or run labels in exports.

## Recommended sequence

1. **Make trial setup easier to reach.** Show the actual selected
   and available counts separately from the cap. Provide keyboard
   navigation from question choices to model and budget settings.
   Keep model consent and request limits in the operator's path.
2. **Give publishers a clear retest path.** Start from a completed
   check, confirm which resources and questions can be compared,
   show the budget, then rerun. Distinguish a readiness scan, a
   scripted exercise and a model trial before launch. A completed
   scan can have failed checks or partial coverage. Surface the
   failure count in history and link to the evidence.
3. **Show what changed even when totals match.** On the published
   scores, 16 Gemma pairs improved and 16 regressed after reversing
   the question. Show gained, lost, unchanged and excluded cases.
   Keep malformed submissions, explicit refusals, withheld answers
   and unsupported claims distinct. Expose the same comparison in
   CLI JSON and reports. Make this the acceptance example for 0.12.
4. **Make reports recognizable.** Show type, comparison date and
   a safe description, with a route from Reports to a finished run.
   Test two reports generated in the same minute. Keep private
   information in the workspace.

Fable ranked repeatability first, then failure counts and report
identification. The observed baseline shortcut works for agent tests,
so preserve it and focus retest design on readiness and comparison
clarity. Test these priorities with a fresh operator before reorganizing
the full navigation. No new model installation or publisher request
is needed.

## First response to the review

The setup form now shows the number selected out of the actual
question count. For larger sets it also displays the 15-question
limit. Singular and plural counts in the launch estimate match
the selected questions, methods and attempts.

“Review trial settings” and “Back to questions” move keyboard focus
to the relevant section. They leave the form, model, question choices
and baseline intact. The shortcut skips the long question list. It
does not skip configuration or move the launch button above cost
and consent information.

Verified the new wheel on both scripted fixtures at desktop and
mobile widths with reduced motion. Used Enter to move both ways,
toggled the method and question counts, checked the disabled empty
state, launched and reran the scripted test, confirmed the baseline,
then saved and reopened the comparison. All 32 targeted workspace
and package checks passed. No model calls or grading changes.
Next, prototype a retest that shows wins, losses and incomparable
cases together. Preserve CLI parity before changing shared behavior.

## Implementation

The [publisher retest increment](publisher-retests.md) covers this
sequence with disposable fixtures. Named evaluations and configurable
thresholds remain in 0.12. The general table-answer grader has no
independent evidence-support verdict. Keep that distinction visible
when comparing it with the source-choice experiments.
