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

## Separate record types from reporting periods

Use the [frozen four-condition protocol](../phases/catalogue-cues.md)
to measure what a title adds when the description already explains
both the unit and the dates. The same lab prerequisites apply. Both
local models must be resident and idle for the preview. Keep both
loaded throughout the run. The pinned CA and both datasets
must match the prior snapshot. From the checkout run the preview.

```sh
export PYTHONPATH=src:.
.venv/bin/python -m tools.catalogue_cues
```

This command reads both local APIs and checks the models. It makes
no model requests. Check the 16 questions, four arms, endpoints,
bounds, model IDs and snapshot. For a separately authorized new
study use the `consent` value from that pre-run preview and an unused
path in a private directory. The digest binds this run to the reviewed
code, portal snapshot, model installation, prompts and schedule.

```sh
.venv/bin/python -m tools.catalogue_cues --consent "$DIGEST" --out "$NEW_FILE"
```

Expect 1,152 trials and at most 3,456 local model requests. Preserve
any interrupted file. No partial schedule or replacement trial counts.
Require exit status zero, the approved header, all trial rows and a
result footer identical to the command's JSON summary and the
recomputed `tools.catalogue_cues.assess` result on the trial rows.
There is no resume mode.

Each model and portal sees all four title variants per matched
question and position. Compare `generic`, `unit`, `dates` and `both`
in that order. Look at `source`, `factual`, `unsupportedCorrect` and
`supported`. Every group has 64 primary observations per condition
and eight repeats per condition. The repeat controls are separate
from primary scores and included in overall usage.

In `effects`, divide each main effect by 64 for the average change
in rate when that cue is added, averaging across presence and absence
of the other cue. Interaction is the change in one cue's benefit when
the other cue is present. In `comparisons`, positive numbers favor
the added cue, or the unit in `unitVsDates`. Check `byOrder` (reference
first, then alternative first), `byTarget`, `paraphraseNet` and `floor`.
An unresolved winner can coexist with a useful combined effect.
The study changes in-memory titles only. The workspace's staged
selection tool stays available for testing actual tables.

## Catalogue entry and reporting periods

Both checkout experiments use the same pinned synthetic data and
model installation as the record-type study. From the checkout,
with the portals running and both anchor models resident and idle,
inspect each preview before starting a new approved run.

```sh
export PYTHONPATH=src:.
.venv/bin/python -m tools.catalogue_period access
.venv/bin/python -m tools.catalogue_period period
```

These previews recheck both APIs, the CA and the local installation
without making inference requests. Check the eight access questions
or 16 period questions, the selected recipients, limits and snapshot.
Read the [decision criteria](../phases/catalogue-period.md) first.
For a newly authorized study set STUDY to `access` or `period`, DIGEST
to that preview's `consent` and NEW_FILE to an unused JSONL path in a
private directory. Use a different file and approval for each.

```sh
.venv/bin/python -m tools.catalogue_period "$STUDY" --consent "$DIGEST" --out "$NEW_FILE"
```

- **Access** uses a single model request for each of 256 probes.
  Only the initial URL and question are provided. The model must
  ask for the catalogue. Inspect `valid`, `first`, `repeats`, the
  failure categories and `vsOriginal`. No table is delivered and
  there is no answer grade.
- **Period** uses 768 primary trials and 192 no-edit repeats, at
  most 2,880 model requests. All titles name the record type.
  Compare a neutral field with ISO dates and a duration ending on
  the same date. Inspect `changes`, `byStyle`, `lateChange` and
  `controls`. A positive late change favors positions 5–8. A positive
  title change favors the first named condition in each comparison.
  All assigned primary attempts count, including failed access.
- Each log needs a zero exit, the approved plan header, all rows,
  and a footer equal to the printed JSON and to the return value of
  `tools.catalogue_period.assess(STUDY, rows)`. Exclude the whole
  affected study on drift or interruption, including an unexplained
  mismatch with the closing preview. Preserve the file.
  No resume, replacements or automatic retries. The two experiments
  answer separate questions. No live titles are modified.

## Measure shortlist retention and source choice

Run from the checkout with the same local anchors, pinned payment
fixtures and environment as above. Preview reads the local inputs
and lists which targets each candidate policy retains. Review the
[protocol](../phases/catalogue-shortlist.md) and the disclosure.
Only the middle command calls the models and needs approval for
that digest and a fresh private log path.

```sh
.venv/bin/python -m tools.catalogue_shortlist
.venv/bin/python -m tools.catalogue_shortlist --consent "$DIGEST" --out "$NEW_FILE"
.venv/bin/python -m tools.catalogue_shortlist --verify "$NEW_FILE"
```

The verification command rereads the local fixtures and model
installation. Use the same frozen revision. Require exit zero
for both execution and verification, identical previews before
and after, and matching printed summaries. Exclude the entire
study on drift or interruption. Do not resume or replace rows.

Compare `groups[].arms` across 64 primary slots per policy, model
and site. Divide supported by `assigned` for end-to-end results.
`n` counts retained targets only. A filtered target gets no model
call and contributes no supported answer. Inspect `changes`,
`byHalf` (original positions 1–4 then 5–8), `controls` and `eligible`.
Controlled four uses the target key and is diagnostic only.
The lexical filters are local simulations of search. Nothing is
published. These research receipts are separate from workspace runs.

Set DIGEST to the preview's `consent` field. Rehearse without
inference with `.venv/bin/python -m unittest tests.test_catalogue_shortlist`.
Treat `eligible` as a raw screen. Check gains against the changes in
`firstCard` and `uniform` too. A blind policy can pass the raw screen.

## Compare ranking and competing tables

Use the same pinned synthetic payments, local portals, CA and resident
models as the shortlist study. This checkout-only command never edits
a portal. Read the [ranking protocol](../phases/catalogue-ranking.md).
Rehearse offline with `.venv/bin/python -m unittest tests.test_catalogue_ranking`.

```sh
.venv/bin/python -m tools.catalogue_ranking rank
.venv/bin/python -m tools.catalogue_ranking competition
```

Review each read-only preview separately. Check the recipients,
snapshot, trial count, disclosure and question list. For each approved
study, set STUDY to its name, DIGEST to its own preview's `consent`
and LOG to an unused path in a private directory. Keep the hidden
per-consent attempt marker there. Changing directories to restart
a failed experiment would invalidate the study. Only the first
command below calls models. Verify at the exact frozen revision.

```sh
.venv/bin/python -m tools.catalogue_ranking "$STUDY" --consent "$DIGEST" --out "$LOG"
.venv/bin/python -m tools.catalogue_ranking "$STUDY" --verify "$LOG"
```

Require exit zero, unchanged preview and a complete log with identical
printed and verified results. On drift, provider error or interruption,
keep the partial file, exclude that whole experiment and do not retry.
The other experiment is separate. No raw model replies are logged.

- Rank uses 960 attempts at most 2,880 requests. All eight cards remain
  available. Preview `retrieval` reports unique top scores per 16
  wordings and first positions in 64 balanced slots. Unit and period
  alone are offline scores. The combined parser uses known vocabulary.
- Competition uses 320 attempts at most 960 requests. It holds the
  target at the same position in two deliberately constructed sets.
  These sets use the private key and cannot be deployed as ranking.
- Inspect `groups[].changes` for paired support, order, wording, repeat
  floor and identical displays. Positive net favors the first named
  arm in each contrast. Compare with `arms[].first` (always choose the
  first card) and `uniform` (expected correct choices at random).

## Check native payment search

Use the checkout and its pinned synthetic local sites. No model or
publication access is needed. See the [protocol](../phases/catalogue-native.md).
Run `.venv/bin/python -m unittest tests.test_catalogue_native` offline.

```sh
.venv/bin/python -m tools.catalogue_native "$SITE"
.venv/bin/python -m tools.catalogue_native "$SITE" --consent "$DIGEST" --out "$LOG"
.venv/bin/python -m tools.catalogue_native "$SITE" --verify "$LOG"
```

Set SITE to `dkan` or `ckan`. The preview and verification read the
whole unfiltered local listing, metadata and pinned data. The middle
command makes 64 fixed searches and repeats the input checks. Use the
preview's consent as DIGEST and a fresh private LOG. Keep the attempt
marker under `private/observatory/native-search-attempts`. Run once
per site and digest, preserve failed logs, and never use partial data.
Verify at the same revision. Check for a zero exit, identical preview
on closure and identical printed and verified summaries.

Compare `first.top8` and `repeat.top8` for each query form with
office alone. Smaller cutoffs are descriptive. Inspect `gainRoom`
and `declineRoom` before interpreting a decision. Fewer than two
slots in either pass makes a change in that direction impossible
under this rule. Check `titleOverlap` in the preview. It counts
target titles containing every literal term. No saved identifier,
free text or answer is needed to interpret the aggregate counts.

## Check singulars, plurals and an office-only fallback

The [follow-up](../phases/catalogue-vocabulary.md) has its own
versioned marker per site. Rehearse with
`.venv/bin/python -m unittest tests.test_catalogue_vocabulary`.
Use the same pinned checkout and local resources as native search.
For SITE use `ckan` or `dkan`. The first and last commands check
live snapshots and unfiltered inventory. No model service is used.

```sh
.venv/bin/python -m tools.catalogue_vocabulary "$SITE"
.venv/bin/python -m tools.catalogue_vocabulary "$SITE" --consent "$DIGEST" --out "$LOG"
.venv/bin/python -m tools.catalogue_vocabulary "$SITE" --verify "$LOG"
```

Set DIGEST from the reviewed preview and LOG to a new private JSON
file. The middle command performs 198 fixed searches. Retain the
versioned attempt marker and exclude interrupted or failed runs.
Verification requires unchanged local inputs. Require exit zero,
matching previews and identical printed and verified summaries.
Inspect `first`, `repeat`, `changes` and `overlap` in the preview
or result as appropriate. The assisted counts reuse same-pass
office results when a query is empty. They are simulated, with
`extra` showing how many additional queries that policy would cost.
No fallback is attempted on a portal error, wrong hit or low rank.

## Replay independent payment discovery

The [description experiment](../phases/description-discovery.md) is a
checkout study. Rehearse with
`.venv/bin/python -m unittest tests.test_description_discovery`.
Recompute the four support decisions offline from the repository root.
This checks the paired comparisons on saved binary outcomes. It cannot
regrade individual answers or verify private captures.

```sh
.venv/bin/python - <<'PY'
import csv
from collections import defaultdict
from tools import description_discovery as study

groups = defaultdict(dict)
with open("phases/description-support.csv", newline="") as stream:
    for row in csv.DictReader(stream):
        group = groups[row["site"], row["model"]]
        key = int(row["office"]), int(row["wording"])
        assert key not in group and all(row[b] in {"0", "1"} for b in study.BLOCKS)
        group[key] = {b: row[b] == "1" for b in study.BLOCKS}
assert set(groups) == {(s, m) for s in ("ckan", "dkan") for m in ("gemma", "oss")}
for (site, model), group in sorted(groups.items()):
    assert len(group) == 16
    verdict = study.assessment(group, "T" if site == "ckan" else "N")
    print(site, model, verdict)
PY
```

Office indices 1, 3, 6 and 7 received the changes. Wording 0 asks
about individual payment transactions, wording 1 about separate
payments. A one requires a correct table read, count and JSON.
A1 is the original, S1 an unchanged save, N neutral and T topical.
S2 restores the text and A2 repeats it. Column order groups the
comparisons. DKAN ran T1 N1 N2 T2 and CKAN ran N1 T1 T2 N2.
`paired` compares T against N in each half on edited offices only.
`floor` is the larger repeat discrepancy. `gainRoom` counts offices
with an outstanding neutral miss in each half.

For authorized synthetic studies the checkout module separates the
initial model call (`starts`, `begin`) from native result validation
(`candidates`) and counterbalanced continuations (`schedule`, `complete`).
Capture one real native response per frozen query per block. Supply
a verified ID-to-(title, description, count or None) mapping and
check the snapshot before and after. Keep the expected count separate
from the displayed cards. Use `description` to compute the allowed
text for each block. The module has no portal editor, indexing job
or provisioning command. Those operations stayed on private copies.
Never supply production records to this checkout fixture.

For each continuation, pass the task from `schedule` as the first
argument to `complete`. Look up the corresponding `begin` record by
site, model, office and wording, then supply its query separately.
Keep the initial record for the truncation flag. The private driver
checks the complete schedule, exact keys and capture digests before
use. Only pass validated captures with the original card fields.

## Replay recovery and result windows

The [matched study](../phases/recovery-window.md) is a checkout
experiment. From the repository root run
`.venv/bin/python -m unittest tests.test_recovery_window tests.test_search_reformulation`.
The command below replays selected support contrasts on the saved
synthetic flags without a portal, model or dashboard.

```sh
.venv/bin/python - <<'PY'
import csv
from tools import recovery_window as lab

with open("phases/recovery-support.csv", newline="") as f:
    records = list(csv.DictReader(f))
scores = {(r["site"], r["model"], int(r["office"]), int(r["wording"]),
           r["run"], r["policy"]): r["supported"] == "1" for r in records}
assert len(scores) == len(records) == 704
assert all(r["supported"] in ("0", "1") for r in records)
for site, offices, a, b in [
    ("dkan", lab.d.EDITED, "first", "rule"),
    ("dkan", lab.d.EDITED, "first", "metadata"),
    ("dkan", lab.d.EDITED, "rule", "combined"),
    ("ckan", range(8), "own5", "own8"),
    ("ckan", range(8), "broad5", "broad8"),
]:
    for model in ("gemma", "oss"):
        pairs = {(i, w): [[scores[site, model, i, w, j, k] for k in (a, b)]
                          for j in ("1", "2")] for i in offices for w in (0, 1)}
        print(site, model, a, b, lab.contrast(pairs, offices))
PY
```

Expect gains for both DKAN first-search comparisons and CKAN broad
searches, and inconclusive results for independent CKAN searches
and the edited-office combined comparison. Check untouched offices
separately before interpreting the edit. `gainRoom` counts offices,
`gains` and `losses` count questions. The replay cannot independently
regrade private captures. The CSV uses office indices from the earlier
study, wording 0 for transactions and 1 for the new disbursement
question. `wrong` indicates a read of the wrong table.

For approved local payment experiments use `tools.recovery_window`
with the original module. Pass `questions=lab.QUESTIONS` to `begin`.
Use `retry_query` only on the validated original DKAN capture.
Pass the original response and actual second results separately to
`evaluate`. For CKAN, supply the full native first eight to both
windows, and keep fixed broad queries separate from model queries.
A returned None means record the scheduled task with `reuse=True`.
Resolve all records in schedule order using `resolve` after both
passes. Require snapshot, input and receipt verification independently.
`tools.search_reformulation.reformulate` requests one new search after
an empty result. Validate it before dispatch. Never retry model or
portal errors as if they were empty results. These modules neither
modify sites nor change installed defaults.

## Replay verified recovery

[Verified recovery](../phases/verified-recovery.md) is a checkout study
of local synthetic ledgers. For the offline verifier, run
`.venv/bin/python -m unittest tests.test_verified_recovery`.
The following replay needs no model or portal. It checks support
and wrong-read contrasts from the repository root.

```sh
.venv/bin/python - <<'PY'
import csv
from tools.verified_recovery import contrast

with open("phases/verified-recovery.csv", newline="") as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 288
for site, model, group in sorted({(x["site"], x["model"], x["group"]) for x in rows}):
    cases = {(int(x["office"]), int(x["run"])): x for x in rows
             if (x["site"], x["model"], x["group"]) == (site, model, group)}
    assert len(cases) == 16
    comparisons = [("plain8", "checked8", "W"), ("checked5", "progressive", "S")]
    if group.startswith("q"):
        comparisons.append(("singular", "plain8", "S"))
    for a, b, label in comparisons:
        pairs = {i: [[cases[i, j][k] == label for k in (a, b)] for j in (1, 2)]
                 for i in range(8)}
        print(site, model, group, a, b, label, contrast(pairs))
PY
```

For W a loss means fewer wrong reads. For S a gain means more
supported answers. One CSV row represents one pass for an office,
question group, model and portal. q0 asks about transactions, q1
disbursements and q2 outgoing transfers. Other groups are fixed
queries. Initial and singular show the first result and rule-only
policies at eight. Plain and checked use combined recovery on
independent searches. The suffix sets the result limit. SafeRule
checks the singular-only policy. Progressive checks five and
expands to eight once when there is no match and more results exist.
Rank is the final native rank (0 if absent). Method and reason
describe the attempted retry. A is withheld by verification,
E empty, I invalid query, M other miss, and a dash is inapplicable.
The replay does not reconstruct original answers.

For an authorized fixture run, use `verified_recovery.starts()`
and pass `questions=verified_recovery.QUESTIONS` to the initial
search. `recover(task, query, first, provider)` returns the method,
optional second query and rewrite record. Dispatch a second search
only for a non-null `q2`. `progressive(task, query, fetch)` takes a
trusted callback returning validated candidate responses for the
requested query and size. Check `window_evidence` before
constructing `windows` from a validated native capture. Compare
complete positions for each repeated query. Bind the chosen
window to the same task and set `checked=True` for all filtered
continuations. Only the independent scorer may use the target
identity and count. The conflict flag is a diagnostic after the
fact. Never present it to the model. Verification checks the
fixture's public metadata claims. It cannot authenticate a
publisher or guarantee coverage on unfamiliar records.

## Source transfer and recovery across subjects

The [study](../phases/source-transfer.md) uses a checkout with the
project installed. Run these offline from the repository root.

```sh
python -m tools.source_challenge
python -m unittest tests.test_source_transfer
```

To reproduce the grouped recovery decisions from the published flags
without the portals or models, use the following.

```sh
python - <<'PY'
import csv
from collections import Counter, defaultdict
from tools.source_transfer import starts, verdict

with open("phases/source-transfer.csv", newline="") as f:
    rows = list(csv.DictReader(f))
fields = tuple(starts()[0])
expected = {tuple(str(t[k]) for k in fields)+(str(j),)
            for t in starts() for j in (1, 2)}
assert len(rows) == len(expected)
assert {tuple(row[k] for k in (*fields, "run")) for row in rows} == expected
groups = defaultdict(lambda: defaultdict(dict))
for row in rows:
    key = tuple(row[k] for k in ("cohort","site","model","kind","wording"))
    pair = tuple(row[k] == "S" for k in ("previous_plain","constrained_plain"))
    groups[key][row["scope"]][row["run"]] = pair
counts = Counter()
for key, group in sorted(groups.items()):
    result = verdict({scope:[r["1"], r["2"]] for scope,r in group.items()})
    counts[key[0], result["verdict"]] += 1
    print(key, result)
print(counts)
PY
```

Wording 0 is direct, 1 is a paraphrase. The prior cohort uses only
1. Rank is one-based in the unfiltered response or zero if absent.
Each row holds both policies on the same initial query. Retry shows
the previous policy action. E is empty, I invalid, S supported, W
wrong selection, B withheld, A no model selection and M another
miss. A checked column uses only the single eligible result, if any.
The control CSV uses the same outcome codes. It records whether the
target was included and whether the right count came from a wrong
source. It cannot measure independent retrieval.

For authorized local fixture runs, use `tools.source_transfer.starts`
and the existing local provider. Keep one `ask` result per start.
Use the portal adapter to capture and validate the first eight cards
with `description_discovery.candidates`, including verified counts.
Use `retry` after the first search. Its output is absent on an
invalid query or nonempty result. The previous query lives under
`previous.query`, and `constrained` is the templated alternative.
Only score the two active policies. The `placebo` query checks
retrieval separately. Compare `views` on the same response. Pass
the full response, original task, final query, pinned count and
local provider to `score` with `verify=False` or `True`. Never send
the target ID to the model. Reject changed captures and unverified
target counts. Use [the order diagnostic](dkan-search-order.md)
before considering progressive retrieval.
