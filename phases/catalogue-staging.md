# Staging proposal · Can descriptions prevent wrong-table matches?

21 December 2026 · [Local copies completed](description-clones.md).
This proposal was approved for isolated copies of the local synthetic
portals only. No external staging site or original portal edit was
authorized. The original design follows.

## Question

For a payment catalogue where records really are payment transactions,
does one approved mention of “transactions” in the description bring
the right table to the top of an office search? In the local synthetic
[vocabulary study](catalogue-vocabulary.md), every DKAN search for
office plus “transactions” returned one wrong table. CKAN put the
right table first only twice. Neither site had this plural in the
target titles or descriptions. An empty-result retry misses this case.

## Before collecting outcomes

- Identify the nonproduction copy, publisher, owner who can restore
  metadata, approved reads and change window. Obtain permission for
  the exact field, records, proposed wording, verification and rollback.
  Keep credentials out of prompts, reports and logs. Require a backup
  and a safe editor. Confirm in writing that the clone cannot sync,
  syndicate, notify subscribers or feed harvesters. Use public,
  unauthenticated search only. The owner must accept any persistent
  history and timestamp changes. Leave search settings unchanged.
- Use the same eight synthetic offices on an isolated staging clone
  where possible. For a publisher catalogue agree on eight comparable
  offices and a verified source per office before inspecting results.
  Check office uniqueness, meaning, existing terminology and dataset
  identity. If fewer are eligible or the mapping is ambiguous, stop
  and predeclare a different design. Treat each site separately.
- Form four pairs by sorting on the number of other indexed datasets
  for each office, then stable anonymous office code. Within each
  pair assign one edit by a recorded random draw and leave the other
  unchanged. Freeze IDs, public fields, content digests, index membership,
  query strings, ordering, language, anonymous access and client limits
  before baseline. Record the query order randomly once. Do not change
  assignment after seeing a rank.
- Approve one literal sentence such as “These records describe payment
  transactions.” Append it only to the four assigned descriptions
  (DKAN description or CKAN notes). Leave title, keywords, resource,
  URLs and data unchanged. This tests the whole sentence including any
  effect of length and recency. Record any timestamp tie break from
  the deployed configuration. A2 restores content, but the edit history
  can persist. Do not use “transfers” without separate
  evidence of meaning and a new protocol.

## Four observation blocks

1. **A1.** Capture unchanged native results. Measure each office alone
   and with “transactions”, “payment transactions”, “transaction”,
   “payment transaction” and “payments”. Use the native default order,
   first eight results, no retries, no model and no query substitution.
2. **B1.** Have the authorized editor apply the approved change once.
   Confirm exact public text and independently confirm the index update
   using the site's administrative status or indexing receipt. Do not
   wait for a favorable query result. Repeat in reverse order.
3. **B2.** Repeat the edited state in the initial order after the
   fixed observation interval. No further edits.
4. **A2.** Restore the original descriptions, confirm indexing and
   compare snapshots. Repeat in reverse order. Confirm the owner has
   verified restoration. Report any residual ranking differences.

Freeze a site-specific index deadline, evidence source, equal minimum
interval, rate and read budget with the owner before A1. Each block
needs 48 searches, 192 per site, plus separately budgeted inventory,
verification and index checks. Use a reviewed bounded reader with
approved hosts and private storage. Save anonymized top-eight ordered
identities, position, total and valid-empty status. Check for drift
before and after each block. Allow only the approved text and recorded
automatic revision fields. If content changed unexpectedly, halt, alert
the owner and coordinate restoration without overwriting intervening
work. On any other failure after editing, prioritize restoration even
when the experiment must be excluded.

## Decision

Primary measure is first place on office plus “transactions”.
For each of A1→B1 and A2→B2, count paired gains and losses among
the four edited targets and separately among controls. Show both
unchanged-state comparisons (A1 vs A2 and B1 vs B2). Require the
same two or more edited targets to gain on both comparisons, no
edited losses and stable first-place status within each state and
across controls. Apply the mirror rule for harm. With fewer than two
possible gains, explicitly report the ceiling. Otherwise report
inconclusive when neither direction qualifies.

Compare against the singular query too. Within each B block, pair
each edited record's plural result with that office's singular result
in the same block and separately with its singular result in the
corresponding A block. Report both paired gains and losses. The prior
on DKAN is more room to recover missing tables than to beat singular
queries. On CKAN expect little change in coverage and test for rank
losses. Keep these as hypotheses. Only prefer an edit over a query
rewrite if it qualifies for gain above, strictly improves first place
over the no-edit singular result in both comparisons without losses,
and no regression appears on a previously successful query. A tie
leaves the less invasive query approach available. A same-block
comparison by itself cannot establish an advantage over no edit.

Also show first-eight coverage, nonempty wrong lists, empties, totals,
top-eight displacement and every rank-one regression on every query.
Flag any new loss on a previously successful query before recommending
an edit. Any failed check, missing block, unconfirmed index or failed
restoration makes a comparison unusable. Four pairs support a local
diagnostic only. A separate approved study would be needed to test
whether agents actually issue these queries or give better answers.

### Independent methods review

Fable 5.2 recommended an active control edit, a singular comparison,
clone isolation and a check of the wrong result IDs. Keep untreated
controls for the practical effect of the full edit versus leaving the
catalogue alone. A claim specifically about the plural word would
require a separate, approved equal-length comparison with both groups
edited. The earlier data retain positions and counts, so cannot identify
why the wrong dataset matched. Preserve that limitation. Use the
read-only comparator, isolate the clone and report residual changes.
Both reviewers would stop further searches on the unchanged fixture.
