# Does the frozen field parser handle new wording?

21 December 2026 · Supplement to [ranking](catalogue-ranking.md).
Codex conducts an offline diagnostic after the live runs. Fable
5.2 proposed fresh wording and supplies examples in a new session
without the parser, cards, initial prompts, outputs or prior discussion.
Another fresh session reviews the protocol and aggregate results.
No new trial, catalogue access, software or model under evaluation.
The work uses the unchanged ee9ddb4 retrieval rules. Reserve permits
and inspections. This is a stress test on familiar concepts.

Use the first set of sixteen questions, in the existing Q1–8 order.
A resident and an analyst wording for each. Check for exact repeats
of the sixteen original questions and ambiguous intent before scoring.
Do not filter, fix or replace a weak prompt. Report ambiguity separately.
Use one copy of the eight cards from the offline test fixture (same
fixed public text in both site projections). Reproduce the original
retrieval profile before evaluating new language. For each wording
show whether unit and period were recognized, abstained or misread.
Count unique correct first, tied for first and outside the top tie.
Calculate expected first under uniform tie resolution by summing 1/k
for a k-way tie containing the target. Check by cycling every top tie.
Reverse the card input as an order control and require identical scores.
Compare words against words plus both fields in the same new prompts.

Keep the original and fresh counts separate. No pass threshold,
population inference, or policy change. A miss on any new wording
refutes perfect transfer. No difference means only that this sample
did not distinguish the methods. Exclude the diagnostic on malformed
input, order-dependent scores or failed reference reproduction.
Add two synthetic conflict probes, competing units and competing
periods joined with “or”. Check parser abstention separately from
the sixteen scored prompts. Use no model responses or private data.

### Review before scoring

A fresh Fable review flagged the keyword guard on “or” and “without”.
Add both probes with “and” replacing “or”. Require abstention on the
conflicting field and retention of the unambiguous field. Count
guard-triggered prompts separately. Lead with field recognition,
report full matched counts including abstentions, and separately
compare any recognized subset. A field match cannot overturn a
stronger word score. The fresh [question file](catalogue-language.json)
has no apparent ambiguity, edits or substitutions. All sixteen spell
out the dates. This shared style limits independence.

## Observations

The frozen rules abstained on both fields in all sixteen questions.
“Absent” in the export means abstention. Neither field was misread.
The recognized subset was empty. Six prompts contained guard words
such as “or” in “one or more”. The ten unguarded questions also
produced no fields. As a follow-up, removing those guard words in
memory did not recover any fields either.

| Wording | Questions | Unique right first | Tied for first | Outside top | Expected first |
| --- | ---: | ---: | ---: | ---: | ---: |
| Resident | 8 | 2 | 5 | 1 | 4 |
| Analyst | 8 | 4 | 4 | 0 | 5.5 |
| Combined | 16 | 6 | 9 | 1 | 9.5 |

Both rules gave this same table. Q3's resident asked for payouts “in
any currency”. The annual Ash contracts card matched seven tokens
versus six for the correct payments card. The extra word was “any”
in “any disbursement”. Field tie breaking cannot reverse such an
outright word-score deficit. Four conflict probes passed. With
“or” both fields were omitted. With “and” the conflicting field was
omitted while the other survived. All reversed lists preserved the
top sets and fractional scores. The original wording reproduced
the published reference profile before scoring new wording.

Fable 5.2 independently confirmed these counts. The source of the
questions and uniform date style limit the evidence. A parser that
abstains everywhere gives no comparison of field quality when
recognized. This rules out generalizing the live field scores to
these questions. The original sixteen examples and the new sixteen
are now development data. They cannot establish future transfer.

### Additional date controls specified after the new wording check

Fable recommended isolating date style. Hold the already recognized
word “transfers” and office Ash fixed, with no guard terms. Use
each period once per form. Compare the original duration and calendar
phrases with full inclusive dates written with day first, ISO dates,
abbreviated months, US numeric dates and month-first prose with days.
Count correct, absent and conflicting or incorrect extractions. Check
the unit separately. This is a parser diagnostic, with no search
or model evaluation. Do not tune the parser or reuse these examples
as independent validation.

The duration and calendar forms returned the right period in 4/4
cases. Day first, ISO, abbreviated months, US numeric and month-first
dates with days returned no period in 10/10 cases. The unit was
correct in all fourteen. Neither wrong periods nor conflicts occurred.
Date normalization and vocabulary coverage both need separate tests
before considering a deployable rule.

### Reproduce the central counts offline

From the checkout root with the project environment active, use
the Python below. Expected first assumes a uniform choice among
the best matches. It is not a model accuracy estimate.

```python
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path
from tests.test_catalogue_eight import snapshots
from tools import catalogue_ranking as study

pool = study.period.cards(snapshots(), "neutral")
cards = [row["card"] for row in pool["dkan"]["records"]]
pairs = json.loads(Path("phases/catalogue-language.json").read_text())
for mode in ("words", "fields"):
    shares = []
    for target, pair in enumerate(pairs):
        for prompt in pair:
            assert study.query_fields(prompt) == {}
            order, ties = study.ranked(prompt, cards, mode, 0)
            best = order[:ties[0]]
            shares.append(Fraction(int(target in best), len(best)))
    print(mode, Counter(shares), sum(shares))
```
