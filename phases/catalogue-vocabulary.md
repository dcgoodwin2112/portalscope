# Vocabulary and empty-result recovery

21 December 2026 · Exploratory native follow-up after 2b27433.
Critical. Codex implements and tests the checkout command. Fable
5.2 reviews design, threats, diff, fixes and aggregate evidence.

Use the same fixed native search endpoints, cap, indexed targets and
local inputs. No model calls or site changes. Preserve the prior
native study and its decisions. DKAN returned empty results for
office plus “payment transactions”, and both sites for “transfers”.
The test asks which vocabulary preserves top-one retrieval and
whether a single office-only fallback can recover empty results.

Two passes per site. Test the literals payment/payments,
transaction/transactions, transfer/transfers, and the four
payment(s) × transaction(s) phrases. Use each alone (totals only)
and with each of the eight offices (target position and total).
Add each office alone and one fixed no-match sentinel per pass.
99 queries per pass, 198 per site. Rotate query order between
offices, reverse the entire sequence for repeat stability.
Collect each query once per pass. No replacement requests.
Use the first eight results in wire order. For both passes retain
server totals and compare single-term counts and hit ranks.
Test all eight targets, first and top eight. Compare each plural
against singular and the four two-word forms along both axes.
Report gains and losses and title/description overlap. This is
diagnostic. Matching behavior cannot identify indexing settings.

Model a single backoff on the same pass only for the two previously
observed problem forms (“payment transactions” and “transfers”).
If and only if the search returned a valid empty response, use the
already measured office-only result. This policy knows the office
but does not inspect the desired ID. Never recover an API error,
nonempty miss or low-ranked target. Charge one extra request per
simulated fallback. Compare top-one primary with original, top-eight
secondary. Require at least two gains without loss on both passes
to flag a promising direction at each cutoff. Check whether the
office fallback loses specificity by measuring additional results.
Keep original and assisted rates separate. No live automatic fallback.

Require before/after snapshots, same memberships, bounded requests,
valid shapes and no raw IDs, text, URLs or provider data in results.
A failed request, nonempty sentinel, off-schedule observation, drift
or incomplete log excludes that site. Separate preview, fixed attempt
marker, private exclusive output, exit zero and reproducible summary.
Use 16-search batches bounded by 120 seconds each. Rehearse failures,
nonempty misses and an empty fallback. Exploratory evidence only.

### Review

Use title-cased office names, lowercase terms and single ASCII
spaces, no quotes or search operators. Never combine gains across
problem forms. Score each on distinct offices per pass. Since an
empty result cannot be successful, losses are impossible by design
in this simulation. The threshold reduces to two gains on each
pass per form and cutoff. Report the extra queries and the broader
result counts separately. This cannot demonstrate real agent
recovery, search internals or publisher effects. Hold server-side
publication for a separate authorized test.

Fable 5.2's implementation review prompted a marker keyed by
version and site, restricted word grammar and explicit digest
checks. The nested preview binds the core transport and metadata
validation. The fresh audit found no blocker. Native parsing checks
the count against the exact returned list size. A marker and empty
log indicate an unusable attempt. Changed ranks and totals are
reported independently. All 21 affected reversals were caught.
The choices preceded execution in d837c6b.

- DKAN · `784bddeaaf3a915fc198db3c0ea6a09204351f148b4801692a37105c6a50d543`
- CKAN · `38cf9f4ff14709af9bf870027e3cd42b72538ddb6a4d8beb717a04d4ddcca4a7`

### Secondary offline analysis frozen after reviewing live results

Fable proposed using the existing verified vocabulary log rather than
further queries. We saw the marginal counts before choosing this
comparison. This is a retrospective diagnostic, with no qualification
or claim that a model chose a rewrite.

For the exact same office and pass, compare three policies for each of
five plural endings. Use the unchanged query, replace the final word
by its singular (one original request), or fall back to office alone
when the original had zero results (one extra request per empty).
Include payments, transactions, transfers, payment transactions and
payments transactions. Do not rewrite the first word in a two-word
query. Do not mix sites, offices or passes. Show top-one, top-eight,
empty, total hits over the eight offices, request cost, gains and losses.
For targets in the first eight, count the other results in that window.
A valid nonempty response without a target is a miss even if a result
could answer a different question. Do not give the fallback access to
the expected dataset ID. If both passes differ, report both.
No new searches, data edits or model calls for this calculation.

## Results · 21 December 2026

All 396 scheduled searches completed across both portals with matching
closing checks and verified summaries. Each site indexed 53 records.
The second pass reproduced ranks and totals. These are eight targets
per site with one repeat, not sixteen independent observations.

| Office plus | DKAN first / top eight | CKAN first / top eight | DKAN / CKAN hits without office |
| --- | ---: | ---: | ---: |
| payment | 8 / 8 | 8 / 8 | 10 / 14 |
| payments | 8 / 8 | 8 / 8 | 10 / 14 |
| transaction | 6 / 8 | 2 / 8 | 14 / 24 |
| transactions | 0 / 0 | 2 / 8 | 10 / 24 |
| transfer | 0 / 0 | 0 / 0 | 0 / 0 |
| transfers | 0 / 0 | 0 / 0 | 0 / 0 |
| payment transaction | 8 / 8 | 8 / 8 | 10 / 12 |
| payment transactions | 0 / 0 | 8 / 8 | 0 / 12 |
| payments transaction | 8 / 8 | 8 / 8 | 10 / 12 |
| payments transactions | 0 / 0 | 8 / 8 | 0 / 12 |

All eight titles contained “payments”. Each description contained
“payment” and “transaction”. None contained “transactions”, “transfer”
or “transfers” in either field. DKAN returned an empty list for both
two-word forms ending in “transactions”. Crucially, office plus
“transactions” returned exactly one **wrong** result for every office.
It never triggered an empty-result retry. CKAN put the target first
in every two-word search despite 13–14 matches per query. These
observations cannot identify either site's indexing configuration.

The planned office-only retry met the descriptive threshold for
“payment transactions” on DKAN and “transfers” on both sites.
Each required eight additional queries, returning 20 hits over
eight offices. All targets appeared in the window. DKAN ranked
six first and CKAN eight. CKAN already had eight first for “payment
transactions”, so no retry was triggered there.

### Retrospective comparison

Each triple shows unchanged / last word singular / office if empty.
Hits sum server totals over eight office searches. Other visible
counts non-targets within the first eight. Requests are simulated
per policy on one pass. No additional searches were performed.

| Site | Office plus | First | Top 8 | Empty | Hits | Other visible | Requests |
|---|---|---:|---:|---:|---:|---:|---:|
| DKAN | payments | 8 / 8 / 8 | 8 / 8 / 8 | 0 / 0 / 0 | 8 / 8 / 8 | 0 / 0 / 0 | 8 / 8 / 8 |
| DKAN | transactions | 0 / 6 / 0 | 0 / 8 / 0 | 0 / 0 / 0 | 8 / 10 / 8 | 8 / 2 / 8 | 8 / 8 / 8 |
| DKAN | transfers | 0 / 0 / 6 | 0 / 0 / 8 | 8 / 8 / 0 | 0 / 0 / 20 | 0 / 0 / 12 | 8 / 8 / 16 |
| DKAN | payment transactions | 0 / 8 / 6 | 0 / 8 / 8 | 8 / 0 / 0 | 0 / 8 / 20 | 0 / 0 / 12 | 8 / 8 / 16 |
| DKAN | payments transactions | 0 / 8 / 6 | 0 / 8 / 8 | 8 / 0 / 0 | 0 / 8 / 20 | 0 / 0 / 12 | 8 / 8 / 16 |
| CKAN | payments | 8 / 8 / 8 | 8 / 8 / 8 | 0 / 0 / 0 | 12 / 12 / 12 | 4 / 4 / 4 | 8 / 8 / 8 |
| CKAN | transactions | 2 / 2 / 2 | 8 / 8 / 8 | 0 / 0 / 0 | 18 / 18 / 18 | 10 / 10 / 10 | 8 / 8 / 8 |
| CKAN | transfers | 0 / 0 / 8 | 0 / 0 / 8 | 8 / 8 / 0 | 0 / 0 / 20 | 0 / 0 / 12 | 8 / 8 / 16 |
| CKAN | payment transactions | 8 / 8 / 8 | 8 / 8 / 8 | 0 / 0 / 0 | 106 / 106 / 106 | 56 / 56 / 56 | 8 / 8 / 8 |
| CKAN | payments transactions | 8 / 8 / 8 | 8 / 8 / 8 | 0 / 0 / 0 | 106 / 106 / 106 | 56 / 56 / 56 | 8 / 8 / 8 |

Both passes gave the same paired results. All net increases were gains
without losses. The singular rewrite improved the DKAN “transactions”
query from zero to eight visible targets while increasing total hits
from eight to ten. Other visible hits fell from eight to two. For
“payment transactions”, it put all eight first in eight searches.
Dropping the topic after an empty result took sixteen searches and
put six first. Singularizing “transfers” recovered nothing.

Fable 5.2 independently highlighted the nonempty miss and proposed the
offline comparison, frozen in ac12aaf. The recount qualifies its initial
suggestion that singular rewriting never increases breadth. We also
treat literal or stemmed matching as hypotheses. No model issued these
queries. Test one semantically accurate change at a time under a
[separate staging protocol](catalogue-staging.md).
