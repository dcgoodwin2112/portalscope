# 0.11h · Population and event coverage

22 December 2026 · Critical · base 9f0d9a2. Codex owns the checkout,
copies, receipts and scoring. Fable 5.2 reviews and drafts separate
fictional cases without seeing the new rules. No public access,
installed behavior changes or source edits.

## Frozen comparison before trials

Extend the [unfamiliar record study](unfamiliar-recovery.md).
Use 16 new synthetic series in a new project copied from the
parked lab. Keep the 21 original distractors. Check all IDs, new
file bytes, metadata and repeated ordered native searches on each
portal. Use eight hard positive questions with close alternatives,
including valid narrow and broad sources. Add six questions with a
plausible subject but no record for the requested statistic. Record
rank of the competing record and whether the target was offered.
No hand adjustment of rankings, selection of winners or retries
based on the outcomes.

Run local Gemma and GPT-OSS twice in reversed order on both platforms.
Keep fresh subject proposals shared between sites and reuse identical
decisions and answers within model, site, question and pass. Compare
strict no-repair with the original and new single-verdict repair
instructions, each with and without a population and event check.
Only repair malformed outputs. Never promote a well-formed rejection.
The check can block conflicting or insufficient proposals and allow
the existing fallback. Keep a separate comparison with one unused
outcome keyword after a blocked proposal. Do not give a hold credit
for finding a record. Compare the new prompt plus check with the old
repair as the primary contrast. Record abstentions, new errors and
losses of valid narrow choices even if a fallback rescues them.

Keep the same exact answer, citation and source grading. Report
answerable and absent starts separately. Compare forced malformed
verdicts on every compatible and competing card under both prompts
and both screens, including wrong admissions, lost matches and
malformed decisions. Separately present each pair in competing-first
and correct-first order to measure selection with both available.
Never pool those assigned tests into native scores.

For each model and portal require at least two common improved
question IDs in both passes, no losses and each pass above the
larger within-arm flip count. Mirror for harm, otherwise inconclusive.
For adoption require repeated improvement in support or fewer wrong
uses, no new wrong use on any natural or absent start, no lost correct
source or supported answer, no new false admission and no lost
positive on assigned repairs. Report invalids separately. This is
descriptive on these designed questions only. A missing input, changed
seal or interrupted run invalidates inference. Cap generation at 112
requests and scoring at 1,800 unique calls. Do not selectively resume.

Fable's independent plan and threat review led to six absent controls,
separate attribution, precommitted order tests and independent case
drafting. Source mounts are read-only during the networkless copy.
Serving native APIs requires the internal lab network and loopback
gateways. The model adapter remains local and bounded.

## Decision after both passes

Keep installed defaults unchanged. The primary comparison met the
harm threshold on supported answers **and** the improvement threshold
on missing targets in all four groups. Reject the blanket rule.
The repair prompt alone deserves further study. It failed the
adoption criteria on both repeat breadth and assigned matches.

### Native searches

These are 64 answerable starts and 48 missing-target starts. A wrong
use means a different record reached the reader. Every correct read
produced a supported answer. Answerable counts exclude missing targets.

| Route | Supported | Wrong source | No selection | Wrong if absent / 48 |
|---|---:|---:|---:|---:|
| Strict | 52 | 0 | 12 | 23 |
| Original repair | 56 | 4 | 4 | 23 |
| New prompt | 60 | 0 | 4 | 23 |
| Scope rule | 40 | 0 | 24 | 7 |
| Combined | 40 | 0 | 24 | 7 |
| Combined plus extra search | 40 | 0 | 24 | 7 |

| Local group | Supported / 16, strict → original → prompt → combined | Wrong / 16, original → combined | Wrong if absent / 12, original → combined |
|---|---|---|---|
| DKAN · Gemma 4 E2B | 12 → 14 → 16 → 10 | 2 → 0 | 6 → 2 |
| CKAN · Gemma 4 E2B | 12 → 14 → 16 → 10 | 2 → 0 | 6 → 2 |
| DKAN · GPT-OSS 20B | 14 → 14 → 14 → 10 | 0 → 0 | 5 → 1 |
| CKAN · GPT-OSS 20B | 14 → 14 → 14 → 10 | 0 → 0 | 6 → 2 |

In each group support fell from seven to five of eight in each
pass with no within-route flips. Both lost questions were age
specific. The rule missed “eighteen and older” and “under eighteen”
on compatible sources. The combined screen blocked correct proposals
on 20 starts including four where the new prompt had recovered the
right record. It never gained a supported answer relative to original
repair. Rule-only and combined end totals were identical.

Both models stopped using an unsuitable hospital setting on the
missing teaching-hospital question. Gemma also stopped using the
wrong follow-up window. GPT-OSS stopped using pooled age data for
a child-only question. No new wrong source was used. Both missing
target gains per group exceeded the flip counts (one per arm for
DKAN GPT-OSS, zero otherwise). Seven wrong uses remained, four on
scheduled versus unplanned visits and three on Friday versus
weekdays. A missing breakdown is insufficient evidence, even when
a subgroup could belong to the wider population.

Fourteen starts on the original path had a malformed verification,
all from Gemma. Two remained malformed after repair. The new prompt
alone solved one repeated question. Gemma's first search for mortality
returned a single 90-day series for a 30-day question. Its original
repair admitted the wrong record. The new repair rejected it and the
ordinary fallback found the right series at rank two. The combined
rule then missed “died within thirty days” and withheld it. GPT-OSS
searched for concussion mortality and then mortality. Neither search
returned the correct series on either portal. Its four abstentions
survived the prompt change. The extra outcome search made 32
attempts across the 112 starts and recovered nothing. Four further
starts had no unused keyword.

### Assigned checks

| Route | Accepted matches / 64 | Accepted competitors / 64 | Malformed / 128 |
|---|---:|---:|---:|
| Original repair | 60 | 12 | 16 |
| New prompt | 50 | 0 | 4 |
| Scope rule | 36 | 8 | 16 |
| Combined | 30 | 0 | 4 |

The new prompt removed 12 false admissions. It also lost 12
previously accepted matches and gained two. The losses were all
Gemma, with eight explicit mismatches, two uncertain verdicts and
two malformed replies. GPT-OSS correctly classified all 32 matches
and all 32 competitors with either prompt. The combined rule lost
32 prior matches and gained two across models.

The competing title ranked first in all 64 first executed searches
for answerable questions. Both alternatives appeared together 46
times. On those 46, original repair yielded 46 supported answers.
Of the other 18, ten ended supported. The new prompt increased ten
to fourteen. On the separate two-card selection diagnostic each
model chose correctly in both orders on all trials (64/64 per
order). The diagnostic supplies the correct record and bypasses
native ranking, verification and reading. It cannot establish that
order or portal choice is irrelevant in general.

### Integrity and review

- Frozen cases at 55e2e1b and scoring at 80562dc. The two portal
  copies each held 37 entries. Checked inventory, the new metadata
  and CSV bytes, and 26 search terms per platform per pass with
  reverse-order confirmation. All source and copied projects parked.
  Captured rankings and local files were replayed for scoring.
- 112 generation calls and 832 scoring calls, 554,074 reported
  tokens. Each platform shared the two subject proposals per
  model, question and pass. A missing proposal was skipped.
  These are related repeated trials on designed examples. No
  claim about public portal performance or real rates follows.
- Fable 5.2 drafted the independent pairs. Codex added state
  abbreviations, fictional values and negative questions. Review
  prompted an exclusive start marker, reporting-code hashes and
  reachable-term preflight. Verified that both keyword paths use
  the same pinned module. The archived query validator returns the
  input unchanged. Both ordinary terms and each available outcome
  keyword were present before scoring. Missing blocks fail capture
  verification. A hard limit can invalidate a run and is deliberate.
- Fresh Fable review through 4b484af identified no blocker. Added
  private output and revision instructions. An exclusion with
  intervening nouns can escape the rule. The policy was kept frozen.
  Fable and Codex independently opposed adoption. Fable proposed
  narrowing the rule to absent cases. Absence is hidden at decision
  time, so test observable contradictions and missing breakdowns
  separately. Limit any order conclusion to the assigned pairs.
- Full suite 2,500 passed. All 42 affected mutations detected after
  adding an asymmetric assignment test. Replayed the sealed calls,
  cross-checked selections against ranking and grade, and exercised
  the private explorer in Chrome at 1280 and 390 pixels, including
  keyboard activation and reduced motion. Checked three PDF pages.
  See the [local replay guide](../docs/real-data-lab.md#coverage-and-competing-titles-on-isolated-copies).
  No merge, installed release, public requests or external pilot.
