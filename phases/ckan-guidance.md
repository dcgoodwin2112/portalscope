# Can an agent find a CKAN example in time?

15 December 2026 · Offline experiment · PortalScope AI Agent Observatory

**Try the amount field first.** In this simulation, the field note reached
both paths that read 100 rows. A change confined to the dataset description
missed the path that went directly to the DataStore. Page size also mattered.

## Where the example appeared

The cutoff for this comparison is the moment just before the script asks for
distinct amounts. Each column represents a separate change to the fixture.

| Request path | Dataset description | Notes on the amount field |
|---|---|---|
| Read the dataset, then request 100 rows | At the dataset | On the first page |
| Request 100 rows directly | Never | On the first page |
| Request up to 1,000 rows directly | Never | Only in the response to the distinct query, too late to inform it |

The large request returned all 202 awards. This fixture puts the records
before the field notes. PortalScope showed the first 20,000 characters of
the result, which ended partway through the records. A portal that returns
fields earlier, or a client with another limit, could give a different result.

The trace preview has its own 4,000-character limit. It omitted the note even
in a 100-row response that delivered it. The experiment checks what the
script actually received on the next turn. It keeps only fixed labels,
delivery flags and counts in the summary. A grader's metadata read never
counts as delivery to the script.

## The proposed text

> Two grants can have the same amount. For the number of different amounts,
> add `fields=amount_usd&distinct=true&include_total=true` to
> `datastore_search` and read `result.total`. Use an exact total only.
> The number of records on one page can be smaller.

The ordinary request returned 100 records and an exact total of **202 grants**.
The distinct request asked for a single record and returned an exact total of
**200 different amounts**. Both totals agree with PortalScope's independent
reading of the full table. The scripts end with `NO ANSWER` by design.
The offline pilot used no model. The [real-model follow-up](../docs/ckan-guidance-results.md) tests accuracy separately.

## Reproduce it

From the repository root, choose a fresh output directory and run

```sh
python -m tests.ckan_guidance --out results-grant-guidance
python -m unittest tests.test_ckan_guidance
```

The [pilot](../tests/ckan_guidance.py) uses a loopback CKAN fixture and the
existing scripted task runner. The only argument is the output directory.
It needs no credentials, prior run files, local CKAN installation or paid service.

Each of four versions runs the same three scripts against the same two
questions, giving 24 trials. First use the original text, then change only
the dataset description, then only the field note, then restore the original.
In each version the scripts keep their request paths, 60-request allowance,
adapter guidance and question file. The generated FY 2025 data has a pinned
digest. The question IDs and answer fingerprints match the recorded grant
questions. This is a small simulation of the relevant CKAN responses.

Read `summary.json` for the first delivery point per trial. In the
`distinct-values` question, `available_after_first_page` distinguishes a
hint already present from one delivered only after the distinct query.
The files under each version and path contain the standard task report,
request log, results and redacted trace. The output is local. A new run
starts a new server and writes a new question file bound to that server.

## Follow-up for a site owner

For a replication, repeat both questions on a test portal with
the original notes, the revised amount note and the original notes restored.
Use the same model, prompt, tools, data and budgets throughout. Report how
often the hint arrived before a distinct query, correct answers, unanswered
questions and requests per trial. Keep the row-count question as a check
for regressions. Count every scheduled trial and show missing evidence.
Do not infer that a model used a hint just because it received it.

## Verification

| Acceptance | Test in [GrantGuidance](../tests/test_ckan_guidance.py) |
|---|---|
| Timing, both counts, fixed settings, trace truncation and restoration | `test_guidance_available_before_the_distinct_query` |
| A query missing the distinct parameter fails | `test_missing_distinct_parameter_cannot_pass_as_a_success` |
| A single changed amount stops the run | `test_drift_in_even_one_grant_stops_the_pilot` |
| Reruns cannot replace an existing directory | `test_existing_directory_is_untouched` |

| Stage | Suite | Affected mutations | Review |
|---|---|---|---|
| 15 December · Local pilot | 1,661 passed | 7 of 7 caught, including six new mutations | Test-only, no stage review |

Verified that both generated questions exactly matched the saved grant
questions and that all 12 run directories recorded only the loopback origin.
The optional results panel in the private grant demo opened and closed by
keyboard at 1280 × 720, 1024 × 650 and 360 × 700 without horizontal overflow.
The pilot stays on a local branch. The integrated phase review and full
mutation sweep remain open before publication.

| Follow-up | Evidence | Checks |
|---|---|---|
| 15 December · [Local models](../docs/ckan-guidance-results.md) | 64 comparison trials and four baseline timeouts. Verified all 34 results files against the schema, question fingerprints, request origins, limits and trace outcomes. | Suite 1,661 passed. Pilot and package tests 11 passed after documentation edits. No affected mutations. Documentation only, no stage review. |
