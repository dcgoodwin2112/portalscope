# Search order on the local DKAN fixture

For a publisher, the important check is whether a user can page
through one unchanged search without seeing a dataset twice. On
21 December 2026, the 28 matches for `procurement` failed this
check. The same page repeated reliably at one size, which alone
would have missed the problem.

| Search order | First five preserved at eight | Duplicate IDs across pages at five / eight |
|---|---|---|
| DKAN default | No | 2 / 2 |
| Local Search API, relevance then nid | Yes | 0 / 0 |
| DKAN nid alone | Yes | 0 / 0 |
| CKAN default | Yes | 0 / 0 |

The local Search API database gave the top ten results the same
score, 2. Sorting on relevance alone left their relative order
unspecified. Public results matched the backend at both limits.
With the secondary sort the first sixteen scores were ten 2s and
six 1s. A field-only sort can interleave lower-scoring results.
The API's explicit `sort=nid` replaces the default relevance sort.

## How to reproduce

1. On an unchanged authorized staging copy, record ordered dataset
   identifiers and totals from pages one and two at five, then
   eight results. Reverse the order of sizes for the repeat.
   For DKAN use `/api/1/search` with `fulltext`, `page-size`,
   one-based `page` and `facets=false`. For CKAN use
   `package_search` with `q`, `rows` and zero-based `start`.
2. Check page lengths against totals, unique identities per page
   and equal totals across repeats. Pass each size as
   `[[first, second], [repeat_first, repeat_second]]` to
   `tools.search_order.compare(short, wide)` from the checkout.
   Each page is an ordered list of ID strings. Require repeat,
   prefix and first-ten agreement and zero overlap at each size.
3. On this fixture compare the backend with the same terms,
   offsets, limits and access controls. In the default branch
   of `QueryBuilderTrait::setSort`, test the equivalent of the
   following. This is illustrative and has not been installed.

```php
if (empty($sorts)) {
  $query->sort('search_api_relevance', Query::SORT_DESC);
  if (in_array('nid', $fields, TRUE)) {
    $query->sort('nid', Query::SORT_ASC);
  }
}
```

Use a sortable, unique, stable field for the indexed item on the
actual site. Check translations, revisions and multiple data
sources before assuming a node ID is unique. Keep explicit client
sorts intact. Verify nonincreasing relevance as well as uniqueness.
Rerun for payments, contracts, amendments and inspections. All
four controls passed here under both defaults. Compare actual API
paging on staging after any proposed change and repeat against the
unchanged index. Dynamic updates can still move offset boundaries.

The diagnostic used 120 API and 120 backend page reads. No scored
search used the secondary sort. Keep a single fixed page size
until the deployed endpoint passes the checks.

## Follow-up HTTP verification

The [tested patch](dkan-relevance-order.patch) is relative to the
DKAN module root. On the disposable local fixture an isolated
loopback server used temporary copies of the query builder and
search service, with an identical score recorder on each arm.
Anonymous requests were routed through Drupal with request-local
page cache denial. Both arms used the same index configuration
and deployed files remained unchanged. The patch was separately
applied and reversed on a disposable source copy.

We followed all pages for both sizes in both orders. Each traversal
of procurement had 28 slots. Under the original relevance order
nine repeated IDs displaced nine other datasets at both sizes.
With the secondary sort, all 28 were distinct in identical order,
scores were nonincreasing and the set equaled the explicit nid
inventory. All four shorter terms also passed. Explicit sorting
was unchanged. All 40 subsequent deployed endpoint responses
matched the unmodified server's order and totals.

See the [complete traversal evidence](../phases/query-paging.csv).
`tools.paging_evidence.traversal` takes a mapping from (pass 0 or 1,
size 5 or 8) to (total, ordered pages of ID-score pairs). It checks
page lengths, score drift and repeated IDs. Require both duplicate
counts to be zero and compare the ID set to an independent full
inventory even when the reported total and order look stable.
This checkout helper is bounded to the 53-entry fixture. The patch
is a review artifact and assumes a unique nid on that index.
There is no general recommendation to change a deployed site.
