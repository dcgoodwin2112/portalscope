# 0.11d · Catalogue qualification

20 December 2026 · Base 014fe0e · Critical · Codex owns the local
research CLI, synthetic cases, tests, execution and interpretation.
Claude Fable 5.2 independently reviews design, threats, changes,
fixes and outcomes. No new workspace protocol or change to prior grades.
The owner authorized continuation on the two local anchor models.

## Frozen question and method

Can each model request the catalogue and use its contents when the first
action changes? Use four cyclic positions for each of Elm and Cedar per
model and site. Reconstruct the original synthetic cards, questions,
URLs and counts from constants and check them against all A1 receipts
before execution. The two portals have identical cards in each pool.
Only the URL differs between sites. This is a fixed replay with live
inference and no portal traffic. Neither native API access nor a
publisher effect can be inferred.

Compare three protocols on each matched input.

- Text uses the exact source-choice/2 prompt and JSON messages. Only
  trimmed CATALOGUE unlocks the cards.
- Tool offers one optional function, catalogue, on the first turn only.
  Require a tool stop, one named call with an empty JSON object and no
  prose. Reject missing, null or malformed arguments. Return the cards
  as the result tied to that call. No other function can run.
- Direct supplies the catalogue with the question. Count this as assisted
  even if every subsequent step succeeds.

All use one numbered JSON read, the chosen table's row count and a
strict JSON answer. Use the existing source scorer. A bare number can
be factual. One rival per case has the same count. A blind first-card
reader supports two of eight answers per group, the same as chance
selection in expectation. No retries, warming or replacements. Both
models are resident. Rotate method order across all six permutations
and reverse model and site order between rotations.

## Decision before results

Assign 96 trials, eight per model/site/method. An independent method
must obtain at least seven successful catalogue deliveries, six valid
reads and six supported answers per eight on **each** site for **each**
model. These are engineering criteria. Apply the same thresholds to
direct as a diagnostic only. If it fails, investigate downstream use
before attributing failure solely to requests. Report requests,
exposures, reads, source correctness, factual and supported counts,
position changes, stop categories and usage separately. Any adapter
failure makes its cell inconclusive and blocks qualification. Incomplete
runs have fixed denominators and no decision. Repeated inputs cannot
support independent-sample claims.

The local endpoint is fixed to IPv4 loopback. Use the existing Fetcher
and provider with no credentials, no retries, at most 256 model posts
overall (three per text or tool trial, two per direct trial), 60 seconds
per post, 180 seconds per trial and 2,048 tokens per response. Request
temperature zero and seed 41. Honouring these settings is unverified.
Only synthetic question, URL, prompts, visible cards, validated history
and selected count may reach the provider. No stored replies or call IDs.
Use new exclusive output files. No site access, credentials or publication.

Fable's preflight prompted explicit malformed-call categories, adapter
exclusions and the per-site rule. The fixed model already requests seed
and temperature. Keep both models resident instead of adding warm-ups.
Pin the installed application version and model file fingerprints before
and after. This cannot certify the exact loaded weights or inference engine.
Keep any new calibration cases separate from future held-out title tests.

## Preflight record

All 32 original A1 case, model, site and rotation projections matched
the frozen synthetic inputs. The projection digest is
`69d35b97fcd8169aa7ab451657b95842c58661b29efd000b9c0f69afe9dcddf8`.
There are 96 distinct model, method and prepared input combinations.
Each method visits each execution position two or three times per
model/site and ten or eleven times overall. Method order need not
be independent of card position. Do not claim causal isolation.

The study digest is
`7a338e483c56e8dfa0a1e5c217f30c076a1fac6855888883b2fb793607d40a9a`.
LM Studio 0.4.26+4, selected MLX 1.16.0, engine file digest
`2407ce00dc400dbe68be65033ed8d47b84467d6c5faf9b9c07a1c8537dcc1534`.
Model files match the [original study](repeated-source.md).
All three methods share the scorer. The first provider fault stops
the schedule and leaves all subsequent slots unfilled.

Fable raised four issues during integrated review. Three led to
changes. Verify the synthetic projection at preview, rebuild the
accepted tool call with a local ID and include imported code in the
consent digest. Dropped the claim that empty arguments crash the
adapter. Empty and malformed JSON arguments both failed closed as
invalid arguments in the wire test. The separate audit led to four
more checks covering engine drift, method order, distinct prepared
inputs and an explicit exclusion record for changed installations.

Only a final summary after a successful installation check and all
96 completed slots can support a decision. A failed installation
probe, process interruption or absent footer invalidates the run
even when the explicit mismatch marker could not be written.

## Qualification results and predeclared follow-up

The original comparison closed at 96/96, using 173 model requests
and 71,596 reported tokens with no missing usage or adapter errors.
Both installation checks passed. No method qualified for both models.

| Anchor and site | Text | Catalogue tool | Direct |
|---|---|---|---|
| Gemma · DKAN | 8 / 8 | 8 / 5 | 8 / 2 |
| Gemma · CKAN | 8 / 8 | 8 / 4 | 8 / 0 |
| GPT-OSS · DKAN | 0 / 0 | 8 / 0 | 8 / 1 |
| GPT-OSS · CKAN | 0 / 0 | 8 / 0 | 8 / 1 |

Each cell shows catalogue exposures and supported answers per eight
assigned trials. Every valid read selected the target and led to a
supported answer. The text misses all occurred before exposure and
all other misses were invalid numbered reads. GPT-OSS gained 16
exposures with the tool and zero supported answers. Gemma lost seven
supported answers relative to text. Direct also failed the diagnostic
thresholds for both models. Across rotations Gemma's tool successes
were 4, 4, 1, 0 of four. Rotation was confounded with trial sequence.
No underlying cause can be inferred from an invalid read.

Codex and Fable independently localized a failure to the read step.
Run one exploratory diagnostic under `catalogue-functions/1` with its
own budget of 32 trials and 96 posts. Preserve all grades above.
Use the same projected A1 inputs and models. Shift rotation by model,
site and case to include every position twice per eight-trial round.
Offer only catalogue first, then only read, with no forced tool choice
and no tool offered for the final JSON answer. Validate the exact
ordinal type and object, rejecting duplicates, mixed text and multiple
calls. Rebuild both calls locally. The model decides whether to act
within this staged interface. This tests a bundle of instructions and
tools against an earlier run, without concurrent controls.

Apply the same decision rule and abort policy. Only a complete pass
across all four cells advances to harder calibration. If it fails,
stop and review the operating protocol. A pass would justify one
exploratory calibration with the two new four-card pools. Count all
eight assignments per cell. Require six valid reads and three to six
target selections per cell as a practical screen for room to improve.
Keep the other two pools withheld from models. No changes or automatic
retries on calibration outcomes.

### Follow-up preflight

The two-call study digest is
`3268da694e573f0eb7af0b8e6bbddcb395789d1a52be5d60050fd16c13ff2c3b`.
Tests covered the initial payload, both function schemas, canonical
call reconstruction, strict duplicate and type checks, no final tools,
all positions twice per cell and per round, failure exclusions and
the wrong-table same-count trap. Fable raised four verification
questions, all covered by the wire and schedule tests. Provider
errors cannot establish exposure without a response.

The deterministic calibration and withheld fixture digest is
`fe851f65cbbf1d0aa016fe2081f81ba73d41d87539da1a9d34a73b5eba16553d`.
Each question has one matching card and an equal-count rival.
Fable's fixture review prompted varying which dimension the rival
shares and replacing ordinal labels. Each dimension is balanced.
Any two labels suffice. Wording overlap, template and name effects
remain possible. Counts come from generated local events with fixed
cardinalities. No portal rows or new published datasets are involved.

## Two-call result and calibration gate

All 32 trials passed the entire path, eight per model/site. The
diagnostic used 96 requests and 36,159 reported tokens. Relative to
the earlier catalogue-only tool, supported outcomes improved on seven
matched Gemma inputs and all 16 GPT-OSS inputs. No losses. The variants
were run sequentially. This supports the staged interface as a bundle.
It does not establish why an earlier method failed or how well the
models use an unassisted portal. The original decision is unchanged.

Both reviewers agreed to one separate 32-slot calibration with no
retries. Use the same three-post budget per slot. Freeze the contract
`9c010d915fe3cace8bea647dea0254f0c2227c90b535a3bf68e85c51f1102d87`
on the two calibration cases only. Never send the other cases. Report
case details alongside the screening band. Seven or eight correct
choices mean little room for improvement. Stop at that checkpoint.

## Calibration and decision · 20 December 2026

All 32 calibration trials reached a valid request, correct table read,
correct number and required answer format. The two models each scored
4/4 on contracts and 4/4 on service requests under **each** site label.
Every group exceeded the 3–6 selection band. The rule sets
`advance=false`. Stop here. Neither inspections nor permits was sent
to a model. The run consumed 96 requests and 36,950 reported tokens.

| Local replay | Inputs | Trials | Posts | Reported tokens |
|---|---|---:|---:|---:|
| Primary · 766e517 | Three methods on Elm and Cedar | 96 | 173 | 71,596 |
| Follow-up · 9839c8c | Staged functions on Elm and Cedar | 32 | 96 | 36,159 |
| Calibration · 8e39211 | Staged functions on contracts and requests | 32 | 96 | 36,950 |
| Total | All local model calls in these three schedules | 160 | 365 | 144,705 |

All three installations matched at closure, all slots were graded
and usage was present throughout. A separate check recomputed each
summary from its ordered rows, reconciled valid reads and post counts
and matched the follow-up to all 32 earlier catalogue-function inputs.
All 46 added reverse mutations were detected. The scripted first-card
rehearsal of the calibration scored two of eight in each group and
checked all 96 request bodies for withheld case names. No scripted
trial entered the table above.

Fresh Fable 5.2 reviews used scoped source and synthetic aggregates.
The independent interpretation agreed that the structured read
diagnostic was justified and that all four cells passed. A later
review confirmed the calibration stopping rule. No change to the
workspace protocols, old report or grading thresholds followed.
Fable's review of the calibration wrapper raised a missing success
path in the tests. Codex added the complete mocked rehearsal before
execution. For operator acceptance, Fable derived the three preview
commands and budgets from [the checkout guide](../docs/catalogue-access.md).
Codex ran them without inference and reproduced all three frozen plans
byte for byte.

### Next decision

Keep the two-function approach as a candidate for confirmation.
The first experiment showed a failure to request the catalogue
or issue a valid read. The data do not distinguish among prompt
wording, tool availability, model conventions and order effects.
An invalid read provides no evidence about which table the model
intended to choose. High scores on these synthetic questions do not
establish unrestricted discovery or justify publishing a title edit.

Design the next cases so the correct match has rivals differing in
just one dimension. A full two-by-two-by-two pool would require all
three dimensions and balance the labels. Paraphrase the questions,
audit uniqueness independently and vary which rival has the matching
count. Specify a new decision band appropriate to the larger pool
before running anything. Keep calibration separate from confirmation.
Compare the two protocols in one randomized, position-balanced study
before changing defaults. Only then consider workspace integration
and an explicitly authorized publisher staging exercise.

### Branch verification

The isolated baseline suite passed with 2,263 tests discovered.
All named selections and 47 affected reverse mutations since 014fe0e
passed, including the 46 new mutations. The one-page local brief passed
desktop, mobile and print layout checks. The aggregate CSV reconciles
40 case groups to the 160 assigned slots. No installed workspace files
changed. The repository-wide mutation sweep remains a pre-merge check.
