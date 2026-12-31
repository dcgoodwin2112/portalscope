# What helped agents use open data?

**PortalScope · AI Agent Observatory | Local research review | 23 December 2026**

Start with the question an agent missed. When the right source never appeared, adding searchable measure names helped on both portals. When the source was available but the arithmetic was difficult, pairing written rules with a verified calculation gained 88 answers and lost two on the original ledgers, then gained 107 and lost none on new ledgers. When agents already had the evidence, many still failed to cite it accurately.

These are recommendations for a **matched local retest**. The studies cover two development installations, frozen copies of public data and synthetic fixtures. They do not estimate success rates for other publishers or rank DKAN against CKAN. [Study methods](historical-methods.md) · [Aggregate counts](historical-counts.csv)

| What a publisher sees | First change to test | What the evidence supports |
|---|---|---|
| The intended table is absent from search results | Include actual measure names in indexed descriptions. Check the rebuilt index with identical queries. | Repeated gains on fresh questions in one CMS collection, on both local search engines |
| Agents choose contracts when asked for payments | Say what each record represents in the title. Test the reporting period as a separate optional cue. | Consistent improvement over generic titles in a controlled catalogue. Native title search still needs its own test. |
| Agents confuse new awards with active contracts | Offer a verified operation that names the population, date rule and unit. | Strong transfer to unfamiliar synthetic ledgers. Requires an execution service. |
| Retrieval stops short or responses time out | Compare a verified summary with paginated retrieval under the same limits. | Promising screening result, sensitive to response budgets |
| The number is plausible but the source or IDs are wrong | Verify source and citation independently. Retest each model with order reversed. | Repeated counterexamples to number-only grading and blanket format constraints |

## 1. Where the metadata gains came from

In the [CMS confirmation](cms-confirmation.md), six descriptions gained exact measure labels. The questions targeted different cells and fileless entries from the earlier study. Both unchanged saves reproduced the control rankings. The comparison held final search terms, the eight-result limit and source-checking policy fixed. The policy separated relevance from availability and allowed a malformed verdict to be repaired. Each portal had 30 graded questions × two models × two passes per index. “Supported” requires the right source and evidence for the value or the missing-data outcome.

| Native search | Target visible /120 | Right source used /120 | Supported /120 | Numeric subset /88 | Supported among newly visible |
|---|---:|---:|---:|---:|---:|
| DKAN | 43 → 87 | 42 → 86 | 32 → 75 | 22 → 63 | 43/44 |
| CKAN | 47 → 72 | 47 → 72 | 36 → 60 | 26 → 50 | 24/25 |

Every additional supported answer came from a previously hidden source. No previously supported answer was lost. The gains were **35.8 percentage points on DKAN** and **20.0 on CKAN**. Gemma 4 E2B gained 17 and 12 answers respectively, GPT-OSS 20B gained 26 and 12. With the earlier checker held fixed, the changes were still positive at 21 → 50 and 25 → 49 per 120.

**Did the same questions improve?** Match each model and question across both passes and portals. Of 60 pairs, 11 gained support on both passes on both portals, 10 met that test on DKAN alone, one on CKAN alone and 38 on neither. Five of the shared gains came from Gemma and six from GPT-OSS. The 38 include cases that already passed and cases with inconsistent movement. The edit helped both portals, but the coverage of the benefit differed. The between-portal gap in gains narrowed from 19 answers with the combined checker to five with the earlier one.

There were still 33 DKAN and 48 CKAN paths without the right table in view. Four CKAN paths used a wrong source after editing. None of these four received supported credit. The [verifier comparison](cms-confirmation.md) separately found four new wrong Gemma acceptances when changing the **checker** on edited records. Keep the checker fixed when evaluating metadata. Retain wrong-source controls.

**How far this travels.** In a smaller [payment description crossover](description-discovery.md), each model on DKAN supported 4/8 answers under neutral wording and 8/8 under topical wording in each comparison. Synchronized CKAN was already at 8/8. Index synchronization was necessary for the exploratory CKAN comparison. The payment result does not establish a general CKAN effect. A [targeted search retry](cms-targeted.md) on different CMS questions (60 graded paths per model per portal) improved right-source use by five on DKAN and two on CKAN for Gemma, with no supported gains. GPT-OSS gained eight and four supported answers, all on fileless entries. Numeric support stayed 34/40 and 28/40 on DKAN and CKAN respectively, combining the two models within each portal. These studies do not directly compare the return on a retry with that of an edit.

## 2. The source matters even when the number matches

The [title study](catalogue-cues.md) varied all eight payment catalogue titles while holding facts and descriptions constant. Source selection, receipts, factual correctness and required format were checked. This was a controlled reader, with 256 matched slots per condition across the two sites and two anchor models.

| Title information | Right source | Correct number | Correct number without right source | Supported | Gained / lost vs generic |
|---|---:|---:|---:|---:|---:|
| Generic | 113 | 141 | 28 | 113 | — |
| Record type | 166 | 195 | 29 | 166 | 56 / 3 |
| Dates | 136 | 142 | 9 | 133 | 34 / 14 |
| Record type and dates | 177 | 196 | 20 | 176 | 68 / 5 |

Record type and the combined title each cleared the original improvement rule against generic titles in all four model–portal groups. The head-to-head comparison of individual cues was inconclusive. Only three of 128 unchanged repeats switched support. An [earlier explicit-title comparison](catalogue-scope.md) on the same fixtures went from 108 to 177 of 256. A [period wording test](catalogue-period.md) yielded 176, 189 and 169 of 256 for neutral, duration and ISO wording. Avoid mandating one universal date format.

**Test paraphrases.** In the cue study, combining record type and dates moved Gemma from 19 to 50 supported direct answers out of 64, while paraphrases went from 20 to 19 out of 64. A publisher who checks only questions that repeat the title could overestimate the benefit.

**Why count both gains and losses?** In the [shortlist challenge](catalogue-shortlist.md), a two-item lexical list moved Gemma from 61 to 84 supported answers out of 128, while GPT-OSS fell from 118 to 112. With four items, they scored 56 and 112. Changing what the model sees can discard a useful choice.

## 3. When calculation tools transferred

[Original ledgers](procurement-scopes.md) and [unfamiliar ledgers](procurement-transfer.md) each had 312 scheduled business slots per arm and 24 separate physical-row controls. The table uses only slots graded in all four arms, excluding five and fourteen respectively. The endpoint here is a correct business answer. It is less demanding than the multi-part grant task.

| Synthetic procurement | Fetch | Rules only | Original operation | Clarified operation | Rules only → clarified, gains / losses |
|---|---:|---:|---:|---:|---:|
| Cedar and Maple, 307 common | 235 | 219 | 296 | 305 | 88 / 2 |
| Birch and Willow, 298 common | 198 | 191 | 283 | 298 | 107 / 0 |

Both models gained on both sites when the rules were paired with execution. Rules alone lost ground overall in both studies. In the original study, Gemma selected the right year-end scope first in 35/46 trials with the original operation and 45/46 after clarification. GPT-OSS was already at 48/48. The calculator came from PortalScope. The experiment did not establish native portal support or unaided discovery.

- **Isolate the wording.** Both operation arms had all 312 business slots graded. Clarifying an existing operation moved 301 → 310 correct on the first ledgers (11 gains, two losses) and 293 → 312 on the unfamiliar ledgers (19 gains, zero losses).
- **Check delivery.** Within the common sample, when a verified result for the requested operation and scope reached the agent, the clarified operation yielded 305/306 and 298/298 correct. The original yielded 296/296 and 282/282. Delivery depends on tool choice. Conditioning on it cannot establish a causal effect or a guarantee.

## 4. Where discovery stopped

The [API discovery screen](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md#independent-api-discovery) began with a dataset identifier and portal software. Agents still needed to find the table. Each route had 60 starts, one per table, model and site. Guided added route help. Optimized also offered a verified scope summary. Evidence meant all required rows or a verified summary. A submission had to follow delivery.

| Route | Table found | Evidence reached model | Finished with evidence | First pass | Final pass |
|---|---:|---:|---:|---:|---:|
| Native | 18 | 1 | 0 | 0 | 0 |
| Guided | 59 | 27 | 17 | 8 | 9 |
| Optimized | 60 | 44 | 44 | 22 | 25 |

**Only one additional table was found, yet 16 more trials passed.** Optimized retained all nine Guided passes and gained seven on DKAN and nine on CKAN. Qwen accounted for ten gains, GPT-OSS 120B for five and Gemma 31B for one. Matching the same 60 slots locates those gains.

| What changed from Guided to Optimized | Slots | Guided passes | Optimized passes |
|---|---:|---:|---:|
| Both completed after full evidence | 17 | 9 | 10 |
| Both received full evidence, Guided timed out | 10 | 0 | 10 |
| Only Optimized received full evidence | 17 | 0 | 5 |
| Neither received full evidence | 16 | 0 | 0 |

Thus **15 of 16 additional passes** were in slots where only Optimized finished with evidence. All ten Guided timeouts after delivery involved Qwen. The split describes observed paths. It cannot isolate a change in reasoning. Of 44 Optimized submissions after delivery, 19 still missed at least one requirement.

The native DKAN tool rejected all 240 proposed calls before sending them. Nineteen Guided trials stopped at 200 of 202 rows. The single Native trial with all rows timed out. The original per-request limit was 120 seconds. [Later Qwen trials](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md#discovery-response-limits) at 240 seconds passed 5/12 Guided at 4,096 tokens and 8/12 at 8,192. Optimized passed 12/12 at both budgets. Keep these follow-ups separate because scheduling and response budgets changed.

## 5. What agents missed after receiving the evidence

In the [assigned grant benchmark](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md#six-table-grant-benchmark) agents had access to the relevant table and could request a scope-aware summary. The [field note](../src/opendata_agent_check/discovery/grant_benchmark.py) explicitly directed agents to request that summary first and explained which fields to use. Only the note was automatically supplied in Auto. Agents had to call the summary tool in both arms. The summary supplied evidence for the answer. Receiving the note alone did not satisfy the evidence requirement. The original 288 trials and three additional configurations comprise 720 scheduled starts.

**669** ended in a submission after the summary. The other 51 include three malformed provider responses. Among those 669, **263 (39.3%)** failed at least one requirement. Count each miss once at its first unmet check, even if later checks also failed.

| Nested test | Still passing | First misses |
|---|---:|---:|
| Submission after delivery | 669 | — |
| Correct award count and distinct amount count | 611 | 58 |
| Also cite every award ID for one repeated amount, or correctly report no repeat | 458 | 153 |
| Also specify and correctly predict an executable distinct award-ID count | 406 | 52 |

**153 of 263 misses (58%)** had the right counts but lacked a valid example or absence claim. Missing or unusable fields can fail a check. These are grading outcomes, with no inference about intent. Prose quality and exact formatting were separate. First submissions passed 356/720, rising to 406/720 with up to one review. There was no separate randomized no-review comparison.

### Does sending the field note automatically help?

| Configuration | Available on request /72 | Sent initially /72 | Gained | Lost |
|---|---:|---:|---:|---:|
| Gemma 4 E2B | 1 | 8 | 8 | 1 |
| Gemma 4 31B | 59 | 50 | 0 | 9 |
| GPT-OSS 20B | 29 | 37 | 18 | 10 |
| GPT-OSS 120B | 38 | 40 | 8 | 6 |
| Qwen3.8 27B | 72 | 72 | 0 | 0 |
| All /360 | 199 | 207 | 34 | 26 |

Finished submissions after full evidence rose from 309 to 360. Of the 51 newly completed with evidence, 11 passed. Among the 309 that finished with evidence in both conditions, passes fell from 199 to 196 (23 gains and 26 losses). First passes were 178/360 in each condition. Scoring just the proposed operation, field and prediction, regardless of delivery or citation, gave 244/360 in each. Gemma 31B's losses split three on DKAN and six on CKAN, despite full delivery throughout.

The portal and treatment totals use different groupings. For Gemma 31B the on-request → automatic split was 31 → 28 on DKAN and 28 → 22 on CKAN, each out of 36. For GPT-OSS 20B it was 18 → 19 and 11 → 18. Test automatic delivery separately for each model.

## 6. When larger configurations helped

| Configuration | Assigned DKAN /72 | Assigned CKAN /72 | First /144 | Final /144 | Discovery Guided /12 | Discovery Optimized /12 |
|---|---:|---:|---:|---:|---:|---:|
| Gemma 4 E2B | 3 | 6 | 6 | 9 | 0 | 0 |
| Gemma 4 31B | 59 | 50 | 101 | 109 | 7 | 8 |
| GPT-OSS 20B | 37 | 29 | 47 | 66 | 0 | 0 |
| GPT-OSS 120B | 39 | 39 | 59 | 78 | 0 | 5 |
| Qwen3.8 27B | 72 | 72 | 143 | 144 | 2 | 12 |

All five scored zero Native discovery passes. Assigned and discovery columns represent separate protocols. On matched assigned slots, the larger Gemma gained 100 and lost none. The larger GPT-OSS gained 28 and lost 16. The larger model scored higher on copied IDs (16 → 24 of 24) but lower on a triple repetition (12 → 5) and mixed scope (4 → 2). Configuration, scheduling and provider behavior may differ. These historical comparisons cannot isolate the effect of parameter count.

**Choose hard cases before selecting a model.** Across all five configurations, 95/120 assigned copied-ID trials passed, compared with 40/120 for multiple duplicate groups and 35/120 for mixed years and currencies. Gemma 31B scored 24/24 on copied IDs and 5/24 on mixed scope. Qwen's perfect assigned result did not carry over to Guided discovery at the original budget.

### Why enforce evidence independently of format?

In the [citation and order challenges](verification-close.md), agents received assigned claims to verify. The following comparison uses strict parsing throughout and is descriptive. Requiring a schema with all fields moved supported responses on complete evidence from 0 to 16 of 32 for Gemma E2B and from 12 to zero for GPT-OSS 20B. Gemma also made wrong selections on all 32 defective schema inputs. Verification prevented their release. Restricting the schema to numeric fields gave the same supported totals for both models. In a separate order challenge Gemma scored 16/32 under either question order. Reversing it fixed 16 and broke the other 16. When requested order agreed with file order, support was 32/32, otherwise 0/32. This is evidence of sensitivity on the tested inputs, with no basis for requiring publishers to reorder their files.

## Implications for the Observatory

For [0.14c](../PLAN.md), let a publisher open a gained or lost answer and see the first stage that differed. Show the intended source and search rank, evidence delivered before submission, any timeout or truncation, the values and IDs cited, and the calculation used. Mark missing historical trace data as unknown. Keep first attempts and assisted outcomes visible. A single pass total would hide both the ten Guided timeouts and the 32 changed answers under order reversal.

For the next local evaluation, lock questions, model versions, budgets and verifier. Repeat an unchanged control before the edit. Include a near-match source, a missing file, a true zero, multiple duplicate groups and mixed scope. Change one thing, reverse the order, and inspect losses on each portal and model before promoting a default. Keep the external pilot deferred. No historical panel here establishes MCP or hybrid performance.
