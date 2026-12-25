# Run the paired eight-dataset research comparison

This checkout experiment uses real local portal reads and local model
calls. It is separate from the installed workspace. For other sites or
models use the [workspace operator guide](../src/opendata_agent_check/workspace/guide.md).
See the [frozen protocol and results](../phases/eight-source-comparison.md)
and the [Mac lab prerequisites](catalogue-access.md).

## Read-only preview

From the project root with the approved **local** DKAN and CKAN
fixtures running, the pinned synthetic Ash and Alder payments present,
the local CA in place and the two resident LM Studio models idle, run

```sh
export PYTHONPATH=src:.
.venv/bin/python -m tools.catalogue_eight
```

This contacts both local portals and checks the MLX runtime and model
files. It performs no inference. Check the portal snapshot fingerprint,
model installation, schedule, endpoint, disclosures, caps and consent
digest. The catalogue contains eight virtual payment and contract
views calculated in memory from two verified source datasets per
site. It never writes to either portal. It does not open arbitrary
URLs or accept user-supplied cards.

## Execution after preview

For an authorized new run only, set DIGEST to the current preview's
`consent` value and NEW_FILE to a fresh private JSONL name in an
existing trusted directory. Then run

```sh
.venv/bin/python -m tools.catalogue_eight --consent "$DIGEST" --out "$NEW_FILE"
```

The command checks inputs again before starting. It assigns 256
trials, with up to 768 loopback model posts. The two methods use
identical cards and questions per matched pair. The model chooses
whether to request the catalogue and which numbered table to read.
For `tool`, it types a JSON read. For `functions`, it calls a
second function. Both return the same strict final JSON format.
Sampling settings are requested and may be ignored. No retries.

## Interpreting the file

Require a successful exit, all 256 rows in the planned order, matching
entry and exit checks and a final summary. Keep interrupted runs for
accounting only. Never fill gaps from a different run.

- The first line contains the plan. Subsequent trial rows record
  categories, counts and order. Question and order entries are
  zero-based. Position is one-based. No raw replies are retained.
- The final line contains four groups. Each has 32 pairs. `gain`
  and `loss` count switches in supported answers when moving to the
  read function. `byOrder` lists net changes for JSON-first and
  function-first pairs. `byQuestion` lists the eight net changes
  in the order in the study record.
- `read` counts valid table requests. `source` counts correct
  selections. `receipt` also requires delivery of the target count.
  `factual` is numerical correctness. `supported` additionally
  requires the target receipt and correct format. A tied count can
  earn factual credit from the wrong source.
- `misses` describes wrong selections by office, period and unit.
  Invalid reads provide no evidence of an intended table. `missing`
  counts posts missing token usage. `truncated` counts trials ending
  at the response limit.

Compare local interface performance only. These trials cannot establish
how an unconstrained agent would navigate the live portal, which
platform is superior or whether a metadata change helped.

## Selection diagnostics and title comparison

The [follow-up study](../phases/catalogue-scope.md) uses the same pinned
installation, local portal fixtures and preview procedure. Inspect the
plans separately. Each command rechecks the installation and both APIs.

```sh
export PYTHONPATH=src:.
.venv/bin/python -m tools.catalogue_scope diagnostic
.venv/bin/python -m tools.catalogue_scope titles
```

For an authorized new run, set STUDY to `diagnostic` or `titles`.
Use the matching current consent value and a new private output file.
Do not reuse historical approvals or combine partial schedules.

```sh
.venv/bin/python -m tools.catalogue_scope "$STUDY" --consent "$DIGEST" --out "$NEW_FILE"
```

- **Diagnostic** runs 64 trials, at most 192 model requests. The catalogue
  function is followed by a typed read. The schema condition requests
  constrained JSON for that read only. Check `categories`, `qualified`
  and correct selections per accepted read. Both arms keep the same
  final reply format. Lack of provider support invalidates the study.
- **Titles** runs 576 trials, at most 1,728 requests. Hold both functions
  fixed. Compare generic and explicit dataset titles. Each model and
  site has 64 matched pairs and 16 unchanged repeats. The card order
  and evidence are identical within pairs. Repeats retain the block
  number of the original input. Read the log in file order.
- Check for successful exit, a complete log, unchanged inputs and a
  matching summary. Each group reports gains, losses, net effects by
  question and by order (reference first, then alternative first),
  and per-condition totals excluding repeats. Repeats are included in
  overall request and token costs. Never replace a failed trial.
- **Installed workspace** exposes the two-function choice for a single
  live question with `find-source --method structured`. The installed
  default remains text. See the [operator procedure](../src/opendata_agent_check/workspace/guide.md#test-independent-source-choice).
  The schema diagnostic and synthetic title schedule remain research
  commands. Publisher decision uses separately recorded rotation
  blocks on actual selections and a separate control pool.
