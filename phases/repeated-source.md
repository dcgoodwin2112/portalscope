# 0.11c · Independent source choice and repeated title changes

Base 193e267 · Critical · Codex owns the runtime, experiments, operator
tools and reports. Fresh Claude Fable 5.2 reviews methods, risks, diffs
and fixes. Keep the model review independent from model grading. Only
disposable local DKAN and CKAN fixtures and locally loaded Gemma 4 E2B
and GPT-OSS 20B are in scope. No public site or external inference.

## Before inference

The hypothesis is that transaction-specific dataset titles increase
supported answers for Elm over the published titles. The alternative
is harm or no demonstrated benefit. After a scripted inspection of the
catalogue and counts, choose these two pools before any model answer.
Every payment table has one row per transaction in all currencies.
Raw procurement ledgers include other events and can repeat transactions.
No filter is required. Ask once per trial, with no answer revision.

> How many individual payment transactions are recorded for Elm across all currencies?

Use the same wording with Cedar for the control. In each pool, the
logical order is rival ledger, target payments, rival payments, target
ledger. In the edit pool this gives Alder (20), Elm (11), Alder (11),
Elm (18). The separate unchanged pool gives Maple (26), Cedar (7),
Maple (7), Cedar (19). A rival number alone can earn factual credit.
Keys are verified live for all candidates. The local specific profile
changes the following dataset titles in the edit pool.

| Published | Edited |
|---|---|
| Distinct payments Elm | Elm procurement payments by transaction |
| Procurement ledger Elm | Elm procurement ledger including payments |

Only these exact substitutions are allowed in the pool. The rehearsal
confirmed table titles remain unchanged. Require them to match exactly. Check the
displayed fields, all selected resource and dataset identities, bounded
non-title metadata, table fingerprints, row counts and order for each
comparison. Modification timestamps may change. Ignore portal-internal
row numbers. Any other drift makes the result incomparable. The existing
guarded temporary profile also updates synthetic Ash, Oak and Spruce
titles outside both pools. They are invisible to the model. Restore and
verify both publications on exit.

## Design

- A1 original, B1 edited, B2 edited, A2 restored. Each block has two
  portals × two models × two pools × four cyclic orders. Balance the
  target across all positions, using the same order per paired slot.
  Four rotations cover four of 24 orders. Adjacency and lexical cues
  remain potential confounders. Reverse model and site order across
  adjacent blocks. Freeze the exact schedule before inference.
- Use source-choice/2 for controlled rotations, with requested temperature
  zero and seed 41. Keep /1 and its random default. The server may ignore
  decoding options. Both models are resident with 32,768-token contexts.
  Record local file fingerprints before and after. No unscored model
  warm-ups. Both models are loaded and turns have fixed limits. No claim
  of independent statistical replicates. Three requests maximum, 60 seconds
  per request, 180 seconds per trial after preflight, 2,048 tokens per
  reply. Use 120 portal requests, loopback interval zero.
- Run a full 128-slot scripted first-card rehearsal before live execution.
  Expect 1/4 supported per pool and block. No replacement starts. Record
  all 128 assigned slots even for a stopped study. Provider failures
  count as unsupported for the assigned rate. Incomplete or unverified
  cells cannot yield a benefit claim. Report failures separately.
- Primary outcome is first-pass supported answers. Also show source,
  receipt, correct count, format, collisions, costs, gains and losses by
  model and site. For each complete four-position group compare B1−A1
  and B2−A2. Require each net gain to be at least two of four and
  exceed every absolute no-edit change (A2−A1, B2−B1 in both pools)
  and both absolute control gaps.
  Apply the same rule to decreases for harm. Otherwise report inconclusive.
  A mixed or adverse model/site blocks a general recommendation. Equal
  rates, ceiling or floor effects do not demonstrate equivalence. Show
  individual flips even when net zero. One slot is 25 percentage points.

## Review

Fable agreed to proceed with versioning, matching allowed titles exactly,
a logical order shared across platforms, frozen settings and assigned
denominators. Codex owns the schedule. The owner authorized the live
local comparison. Do not share private records, keys or endpoints with
reviewers. Treat portal and provider text as data. Reports omit private
IDs, questions and replies. The curated catalogue uses a simulated reader
over real local API results. It cannot establish open-web discovery.

## Frozen run contract

The schedule digest from `tools/source_schedule.py` is
`0a46e1f26fdebda101ed55e6dc2f00a5a0fc98c469a98af85fbdad430198c351`.
The first scripted check stopped at slot two because the written
control ledger counts had been transposed. Corrected them against both
live APIs before restarting the complete scripted rehearsal. The
128-slot control scored one supported answer per four in every cell.
Both original publications were verified after restoration.

| Model | Quantisation | Local file set fingerprint |
|---|---|---|
| Gemma 4 E2B | 4bit | `8a9fefddb0985cd40981e180e70b06ea6118e9aab19e7b6e9716c6f958afa330` |
| GPT-OSS 20B | MXFP4 | `62089e1dbbbf3c2f285e72a5573b08102a5cdb2f7e8a1fe4e846d7cf1aaa320c` |

File sets cover local safetensors, JSON configuration, model and template
files. Check the loaded identifiers, file sets, context and quantisation
on entry and exit. This checks local installation drift. It cannot attest
which weights a serving process actually used.

### Separate diagnostic after closure

The 128 assigned grades are closed. A1 had a one-request pattern on
GPT-OSS. In a separate diagnostic repeat just the original first request
once per model, portal and pool (eight requests, no retries). No warm-up,
tool follow-through or change to the primary study. Apply this precedence
to trimmed content after transport checks. Record unexpected stop,
empty, exact CATALOGUE, quoted marker, embedded exact marker, case-only,
then other. Keep reported input and output usage separately. Never
retain reply text. Any repeated mismatch identifies a point to
investigate. No inference about unseen historical responses, ability
to choose a table or a provider defect follows. Fable supported the
design. A subsequent change requires a new version and fresh trials.

## Results · 20 December 2026

**Keep the published titles for now.** No matched Elm trial gained or
lost support across 32 comparisons. Gemma was at ceiling. GPT-OSS
never requested the catalogue and therefore never saw the edits.
These observations cannot establish whether either title helps.
Both edits were tested together. No inference about an individual
wording change is possible.

| Site and model | Elm A1 / B1 / B2 / A2 | Cedar A1 / B1 / B2 / A2 | All supported | Requested catalogue | Read a table |
|---|---|---|---|---|---|
| DKAN · Gemma 4 E2B | 4 / 4 / 4 / 4 | 4 / 4 / 4 / 4 | 32/32 | 32/32 | 32/32 |
| CKAN · Gemma 4 E2B | 4 / 4 / 4 / 4 | 3 / 4 / 4 / 4 | 31/32 | 32/32 | 31/32 |
| DKAN · GPT-OSS 20B | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0/32 | 0/32 | 0/32 |
| CKAN · GPT-OSS 20B | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0/32 | 0/32 | 0/32 |

Each Elm and Cedar entry is a supported count out of four positions.
The sole change occurred on unchanged CKAN Cedar, rotation two. Gemma
requested the catalogue in A1 but made no valid read. There were no
correct counts from unsupported sources, no assisted retries and no
missing grades. In each of the four groups a net change of two or more
in both pairs was required. All four decisions were inconclusive.

The live schedule ran at revision `12a38ec`. All 128 slots were graded.
Gemma used 191 model requests and 87,409 reported tokens. GPT-OSS used
64 requests and 13,568 tokens. There were 255 requests and 100,977
reported tokens in total. Both portal publications were verified after
restoration. The loaded model configurations and local file fingerprints
matched at closure. The offline audit in `tools/source_schedule.py`
matched the frozen contract and order, four block fingerprints,
selections, roles, settings and counts against all saved source tests.
A generic operator manifest alone does not provide this guarantee.

### Diagnostic results

In **eight separate first-turn replays**, all four Gemma responses
matched the exact marker after trimming. The four GPT-OSS responses
were nonempty and fell into the residual category. Quoting, an
embedded exact marker or case alone did not explain any of the four.
GPT-OSS reported 180 input and 34 output tokens on DKAN, 177 and 33
on CKAN, for both pools. No diagnostic request contributed to grades
or primary usage. These replays do not establish what earlier replies
contained or why GPT-OSS did not request the catalogue.

### Implementation and independent review

Use [the installed guide](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/src/opendata_agent_check/workspace/guide.md#compare-repeated-title-edits)
for rotation tests and the offline impact report. The dashboard can
build or open a private manifest through Compare or Reports → Publisher
decision. Keep literal title pairs in the private manifest. Export
aggregate results for review. A generic report covers selected groups
only. It does not attest to live weights or establish causation.

Fresh Claude Fable 5.2 sessions reviewed the plan and threats, the
pre-run code and methods, the integrated reporting diff against the
study revision and a separate audit of fixes. Codex integrated all
changes. No reviewer received private records, URLs or model replies.

- Preflight review raised two substantive risks. The scripted path had
  skipped the provider boundary. Added a request-level test for the
  rotated model. A single change could have passed the early rule.
  Added a minimum and both within-control differences before the live
  freeze. The fresh audit accepted the fixes. The live schedule uses
  rotations one through four exclusively.
- Integrated review received four findings. Reproduced three by
  inspecting the cost path and contract inputs and testing incomplete
  runs. In `impact.evaluate`, partial usage had been dropped. Include
  recorded partial costs and mark uncertain slots. Exclude invalid
  receipts from verified totals. In `source_schedule`, derive the
  contract from runtime settings and require all repeated selections
  in a block to agree. The frozen digest is unchanged. Dropped one
  claim about omitted versions. The rotation determines the protocol
  and conflicting versions are rejected.
- The separate fix audit found no blocker. Clarified title collisions
  and graded-only stage counts. Checked scan start order. Verified
  that the stored digest includes stage and delivery, and that both
  post-catalogue stages count. A malformed internal schedule can still
  raise a lookup exception in the checkout audit, which fails closed.
- Independent interpretation agreed on holding the titles and changing
  the protocol experiment first. We omitted an independent-trials
  interval suggested by the reviewer because repeated prompts and
  cyclic orders do not justify that assumption. We also kept the
  diagnostic retention limit and discarded raw replies. The study
  cannot diagnose a provider or establish general model ability.
- Fresh operator acceptance used the installed guide. Fable supplied
  the two exact offline commands. Codex ran them with the installed
  CLI and checked the result against the audited assessment and the
  HTML for absence of run IDs, original titles, replacements and URLs.
  Review of the final matrix prompted adding the live unchanged control
  total per group. The denominator is the number of cards per block.

### Checkpoint

Qualify catalogue requests under a separately versioned protocol.
Distinguish structured requests from automatic delivery. Then use
harder held-out cases before staging. Additional broad model runs or
edits would currently repeat the exposure and ceiling limitations.
Staging and any public release remain outside this local study.

## Branch verification

- Full baseline suite in a temporary copy (2,247 tests discovered)
  and all named test selections passed. All 98 affected reverse
  mutations since 193e267 were detected, including 25 new ones.
  The full repository mutation run remains a pre-merge check.
- Fresh wheel passed installed DKAN and CKAN workspace checks,
  including attached impact assessment, plus MCP, tasks and validation
  checks. Chrome exercised keyboard access with reduced motion,
  file import, four groups, the unchanged control and saved report
  at 390 and 1,320 pixels. The separate study brief also passed
  desktop, mobile and print layout checks.
- After reloading the live workspace the schedule audit matched the
  saved assessment. In-memory input variants with a missing slot,
  wrong replacement, reversed group order, changed block fingerprint
  or duplicate runs were all rejected. No additional model requests.
