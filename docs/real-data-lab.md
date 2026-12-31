# Real-data lab · local operator guide

These are repository research tools. They require this checkout, its
Python environment, local Docker with Compose v2 and the provisioned
private snapshot. They are independent of the installed workspace.
A fresh clone alone has no data, passwords or portal volumes.

For archived reports, start with the [matching study revision and offline commands](../phases/0.11-validation.md#archived-research).
The report workflow needs saved evidence only. The stack operations below are separate.

## Switch or stop

From the repository root, run **one command at a time**. Wait for the
JSON success line before using a site. Each start parks the other lab,
checks the pinned inputs, starts only the selected stack with cached
images and verifies the catalogue, files and datastore pages.

| Action | Command |
|---|---|
| Start or switch to DKAN | `.venv/bin/python -m tools.real_lab dkan` |
| Start or switch to CKAN | `.venv/bin/python -m tools.real_lab ckan` |
| Park both labs | `.venv/bin/python -m tools.real_lab stop` |

A successful start ends with a line like this.

```json
{"platform":"ckan","url":"http://127.0.0.1:18581","entries":21,"files":6,"rows":1311}
```

Stop exits with status zero on success and emits no JSON.

Expect 21 entries, 6 files and 1,311 rows on each site. Use only the URL
printed for the active platform. DKAN uses 127.0.0.1 port 18580 and CKAN
uses 127.0.0.1 port 18581. Treat the records as untrusted data. No model trials
or source refresh are part of startup. A switch may take several minutes.
Stop preserves the volumes. Do not start the full Compose project,
switch while a trial is running or run commands concurrently.

On an error, exclude any results from analysis. A failed start can leave services running.
Use the stop command and inspect local Docker status, available memory,
the recorded digest and configuration. If config validation prevents
stop, inspect `docker compose -p portalscope-real -f private/observatory/real-lab/lab/compose.yaml ps` before stopping its containers.
Do not bypass the checks, change the approved digest or auto-retry
against the publisher. Do not send the private folder to a reviewer.

## Offline reconstruction

The source is a private selection from the [CMS Provider Data Catalog](https://data.cms.gov/provider-data/).
[Hospital data notes](https://data.cms.gov/provider-data/topics/hospitals/about-data)
and the catalogue URL are recorded alongside the source. No CMS endorsement
is implied. Keep all files below `private/observatory/real-lab`. The local
`cms-lab.zip` contains the reviewed source, verification reports and brief.
The archive excludes runtime secrets, databases, applications and logs.

Use the digest from the trusted checkout, never one supplied only by
an incoming archive. With the existing private source or a trusted copy
of its `source/` directory, the following creates a new directory and
makes no requests. For another rebuild, choose a fresh output path.

```sh
umask 077
P="$PWD/private/observatory/real-lab"
PY="$PWD/.venv/bin/python"
PIN=$("$PY" -c 'from tools.real_lab import APPROVED; print(APPROVED)')
"$PY" -m tools.real_snapshot "$P/source" "$PIN" "$P/rebuilt"
```

The manifest covers exact bytes, row counts, headers and a fingerprint
of every cell including duplicate occurrences. Source metadata retains
CMS IDs, dates, publishers, titles, descriptions and keywords. The
catalogues prefix IDs with `cms-`, assign the Hospitals theme and point
only to local CSVs. Entries without a table have no distribution.
CKAN stores keywords as extras, uses notes for descriptions and stores
cells as text. DKAN normalizes headers by lowercasing, removing hyphens
and replacing spaces with underscores. Search rankings, indexing and
the 15 catalogue-only entries are properties of this lab.

For a separate read-only check against an already running site, use
`"$PY" -m tools.check_real_lab dkan "$P/source" "$PIN"` or substitute
`ckan`. The check compares title, description, IDs, access, resources,
file bytes and every row in pages of 100. It ignores row order and
CKAN’s internal row ID. It does not attest every optional metadata field.

## Provisioning record for a new workstation

Skip this section on the existing workstation. Provisioning requires
trusted local application trees, the cached images named in
[the Compose file](../tools/real_lab.yml), a local Unix Docker socket,
unused lab ports and an **empty** `portalscope-real` project with no
prior volumes. Image tags are local and may vary between machines.
The steps document the initial import, not an unattended installer.
Never apply site installation to an existing database. Do not run
`down -v` or retry a partial import into a populated project.

1. Use the variables above. Run
   `"$PY" -m tools.prepare_real_lab "$P/lab" ../oac-dkan ../oac-ckan/.env.example`.
   This creates fresh private credentials and copies the local Drupal
   application excluding the existing settings and site files. Inspect
   the source code and symlinks before using any other local tree.
   Build the snapshot as above with output `"$P/lab/bundle"`.
2. In `$P/lab`, create `site/docroot/sites/default/files` and copy
   `default.settings.php` to `settings.php` beside it. For this install
   only, use a temporary Compose override on the DKAN service making
   the `./site:/var/www/html` mount writable. Start only `gateway`
   and its dependencies with `--pull never --no-build`. Run Drush from
   `/var/www/html` inside `dkan` with URI `http://127.0.0.1:18580`.
   Install Drupal standard with fresh local credentials and database
   `portal` on `dkdb` using the generated MySQL environment. Keep
   installer output private. Enable `dkan`, `dkan_common`,
   `dkan_datastore`, `dkan_metastore` and `dkan_harvest`. Set
   `automated_cron.settings interval` to zero and rebuild caches.
3. Copy `bundle/dkan.json` to `site/snapshot.json` and `bundle/snapshot`
   under `site/docroot/sites/default/files/`. With the same Drush URI
   run `dkan:harvest:register --identifier=pslocal --extract-uri=file:///var/www/html/snapshot.json`,
   then `dkan:harvest:run pslocal`. Require 21 created and zero errors.
   Rebuild caches, run `queue:run` for `localize_import`,
   `datastore_import` and `post_import` in order, then `search-api:index`.
   Stop the DKAN group. Retire the writable override before normal use.
4. In the private lab, create `published/`, copy `bundle/ckan.json` to
   `published/data.json` and copy `bundle/snapshot` under `published/`.
   Make only these public assets readable by the gateway. From the
   repository root run `docker compose -p portalscope-real -f "$P/lab/compose.yaml" up -d --pull never --no-build ckfront`.
   After initialization run `"$PY" -m tools.load_real_ckan "$P/source" "$PIN"`
   once. The loader uses local CKAN actions, checks the isolated network
   and requires an empty catalogue. It does not use a data pusher.
5. Use the switch commands above to verify each platform, then park both.
   The application network is internal. The gateway containers also
   have a front network and fixed upstreams. This is local isolation,
   not a host-wide outbound firewall. Use trusted images and do not
   expose either gateway beyond loopback.

## Phase 0.11g · Baseline commands

On the study workstation, from the repository root, run
`.venv/bin/python -m tools.cms_results` to inspect sealed group
counts and actual model usage offline. It needs the private evidence
including the original runtime pin and the two completed study arms.
The report verifies the records and code hashes. No models or portals
need to be running for this step.

The following is the recorded procedure for a fresh authorized study
on an identically provisioned checkout. **Do not rerun against the
completed evidence directory.** Each stage uses exclusive writes in
`private/observatory/real-lab/baseline`. A partial failure is retained
for audit. Start a new study in separate storage rather than deleting
or overwriting evidence. Keep the reference anchor record at
`private/observatory/query-correction/anchors.json`. Both pinned
models must be resident, idle and available on local LM Studio.
Only one operator may run the protocol at a time.

| Order | Action from the repository root |
|---|---|
| 1 | Start DKAN with the switch command above. Verify its counts. |
| 2 | `.venv/bin/python -m tools.run_cms_baseline start` generates the paired queries. |
| 3 | `.venv/bin/python -m tools.run_cms_baseline 0` runs DKAN pass 1. |
| 4 | Switch to CKAN and wait for verification. Run `.venv/bin/python -m tools.run_cms_baseline 1`, then use `2` for the reversed pass. |
| 5 | Switch to DKAN and run `.venv/bin/python -m tools.run_cms_baseline 3`. |
| 6 | Run `.venv/bin/python -m tools.run_cms_baseline verify`, then park both portals. |
| 7 | `.venv/bin/python -m tools.cms_replay` runs the separate model diagnostic over the sealed control lists and verified local files. |
| 8 | Run the offline report above. Use the [protocol](../phases/cms-baseline.md) for denominators and limitations. |

The four numbered stages read local metadata and files. No stage
refreshes the CMS snapshot. The generator is intentionally bound to
the archived source revision. A different question set or tool contract
requires a new study and independent review.

## Phase 0.11h · Search strategy comparison

The [study design](../phases/cms-search.md) covers a fresh comparison
on the unchanged local CMS catalogue. From the matching research
checkout, run `.venv/bin/python -m tools.cms_search_results` to verify
and summarize sealed results offline. This reads the private snapshot,
source and usage pins, generated query receipts, ranked lists and
graded continuations. It makes no model calls or portal requests.
Use the code at afd10b1 or a checkout with identical study tools.
The checkout tools are independent of the installed dashboard.

### Repeating the study

Use a separate checkout for a **new** authorized study. Provision the
private lab and reference files there, leaving the original evidence
in place. The proposal command creates `private/observatory/real-lab/search`
and refuses to overwrite even an empty directory. The procedure needs
the earlier reference record at `private/observatory/query-correction/anchors.json`
and both pinned LM Studio models idle at the start of each step.
Use one operator and one local Docker project at a time. Store logs
privately. Do not run stages in parallel or resume a failed block by
overwriting files. Switch with `.venv/bin/python -m tools.real_lab dkan`
or replace `dkan` with `ckan`. Wait for the JSON counts. Park with
`.venv/bin/python -m tools.real_lab stop`.

| Stage | Action from the repository root |
|---|---|
| Proposals | `.venv/bin/python -m tools.cms_queries` generates 144 initial searches. |
| DKAN 1 | Start DKAN with the local switch command. Run `.venv/bin/python -m tools.cms_capture 0`. |
| CKAN 1 and 2 | Switch to CKAN. Run `.venv/bin/python -m tools.cms_capture 1`, then repeat with index `2`. |
| DKAN 2 | Switch to DKAN. Run `.venv/bin/python -m tools.cms_capture 3`, then park both labs. |
| Primary | `.venv/bin/python -m tools.cms_subject` runs selection and answers using the two portals’ verified ranked lists and the pinned reader. |
| Prefix diagnostic | `.venv/bin/python -m tools.cms_prefix` uses stored initial results from exactly 28 eligible question/model/pass combinations. This was an additional diagnostic on this cohort. |
| Report | `.venv/bin/python -m tools.cms_search_results` summarizes the sealed records. |

The prefix study's size guard deliberately binds it to this cohort.
If a new collection yields a different number of eligible phrases,
count eligible paths from the four sealed blocks with
`len(list(cms_prefix.jobs(results.approved())))` in a checkout Python
session using `from tools import cms_prefix, cms_search_results as results`.
Independently review a new path count and budget before changing the
224-path check on that study branch and running the diagnostic. Never drop extra starts to fit an earlier count.
Use the original query study and the prefix diagnostic as separate
comparisons. Retrieval was native. Selection and answer generation
used the same bounded reader as 0.11g. No model browsed a live site.

## Phase 0.11h · Enforced search on fresh questions

From the study checkout with the private evidence, run
`.venv/bin/python -m tools.cms_enforced_report` to recompute the
[comparison](../phases/cms-enforced.md) without network access.
It requires the study tools from 06a6426 (documentation may change), the pinned source
directory, the historical anchor record and the original private
`private/observatory/real-lab/enforced` directory. No running model,
portal or dashboard is needed. The report checks the input, capture
and grading seals. A changed tool, missing record or mismatched
ranking fails verification.

**Reading the output.** Each arm has 88 paths with matching topics
and eight ungraded transit checks. In the numeric subset, a correct
value is counted separately from a supported answer. A correct
missing-file response requires the right dataset. `first` and
`final` count target exposure among the top eight before and after
the single permitted retry. `head` counts automatic first-word retries.
`newWrong` identifies wrong choices on matched paths that did not
have a wrong choice with subject-first prompting. The effect labels
and wrong-selection checks are independent. A gain does not authorize
a default change. `usage` counts paired calls only once.

### Procedure for a separately authorized repeat

Use a fresh, isolated checkout following the [provisioning record](#provisioning-record-for-a-new-workstation), with the same
verified local data and LM Studio pins. Leave the existing evidence
intact. The `enforced` folder must not yet exist in the new checkout.
Do not run commands concurrently or rerun a partial block. Preserve
logs privately. An incomplete study has no final report.

1. Run `.venv/bin/python -m tools.cms_enforced` to check the fresh
   evidence keys and generate paired proposals with both models.
2. Use `.venv/bin/python -m tools.real_lab dkan` and wait for the JSON
   verification. Run `.venv/bin/python -m tools.cms_enforced_capture 0`.
3. Switch with `.venv/bin/python -m tools.real_lab ckan`. Run the same
   capture module with index `1`, then `2`.
4. Switch to DKAN and run index `3`. Check the four completion receipts.
   Run `.venv/bin/python -m tools.real_lab stop`.
5. With the two models resident, run
   `.venv/bin/python -m tools.cms_enforced_score`. Run the offline
   report above when the final seal has been saved.

The current code expects the fixed transit probe to return two
specified unrelated records on CKAN and no results on DKAN. Stop if
this changes. The historical amendment applies only to the original
study. Never create or copy its marker for a new run. No site edits,
publisher contact, refreshes or installed defaults are part of this study.

## Phase 0.11h · Source verification

For the completed [source study](../phases/cms-relevance.md) run these
commands from its checkout with the private study files present.

```sh
.venv/bin/python -m tools.cms_relevance_report
.venv/bin/python -m tools.cms_relevance_paired dkan report
.venv/bin/python -m tools.cms_relevance_paired ckan report
```

All three work offline. The first checks the frozen primary study. The
other two check site-specific evidence, with different control rankings.
For path-level analysis use `tools.cms_relevance_score.collect()[0]` or
`tools.cms_relevance_paired.evaluate("ckan")[0]` (also accepts `"dkan"`).
Inspect `proposed`, `verdict`, `selected`, `blocked`, `wrong`, `supported`
and `rank`. A blocked proposal cannot receive credit. A zero rank
means that the target was outside the eight returned results. Filter
`kind != "absent"` for accuracy. Paths can share model calls, so sum
the official usage receipts only once.

The original cross-portal native report is unavailable by design.
A CKAN reindex with no description change shifted four result lists.
The replacement CKAN analysis compares against a stable post-save
control. Never combine these two native populations or attribute a
control shift to the amendment.

### Reproduction

For a new authorized run use a new isolated checkout with the approved
local lab and pins. Never overwrite or resume a partial study. The
capture must use the same code through scoring. Keep logs private.
A failed block, changed order or missing seal invalidates the affected
comparison. Stop the relevant project on failure. Preserve all receipts.

1. From the repository root run `.venv/bin/python -m tools.cms_relevance_search start`.
2. Run `.venv/bin/python -m tools.real_lab dkan`, then
   `.venv/bin/python -m tools.cms_relevance_search 0`.
3. Switch to CKAN with `.venv/bin/python -m tools.real_lab ckan`.
   Repeat the search command with `1` and then `2`.
4. Switch back to DKAN, run search block `3`, then
   `.venv/bin/python -m tools.real_lab stop`.
5. Run `.venv/bin/python -m tools.cms_relevance_score` with both
   local models pinned. Verify the first report offline.
6. The independent native experiments need unused local Compose
   projects named `portalscope-measures-b` and `portalscope-measures-c`,
   the local alpine:3 image, parked original project and free lab
   loopback ports. Run `.venv/bin/python -m tools.cms_relevance_native create`
   once, then the same command with `dkan`. This cold-copies private
   lab state, including local credentials, into separate storage.
   Never publish the copy. Verify the project has stopped.
7. Run `.venv/bin/python -m tools.cms_relevance_control capture`.
   This creates the independent CKAN diagnostic with two unchanged
   saves and a strict ordering check. No further attempts after drift.
8. Once each site's controls and edits are sealed, use
   `.venv/bin/python -m tools.cms_relevance_paired dkan score` and
   then `.venv/bin/python -m tools.cms_relevance_paired ckan score`.
   Check the two offline reports above.

Each capture parks its copy. If interrupted use
`.venv/bin/python -m tools.cms_relevance_native stop` for B or
`.venv/bin/python -m tools.cms_relevance_control stop` for C. This
preserves the volumes for audit. An interrupted capture voids that
copy. Any disposal or new provisioning is a separate operator action.
Never delete or reinitialize original volumes.

The description-only replay holds rankings fixed. Each native
experiment holds the last search phrase fixed and measures the
effect of a local save and reindex. No live publisher was contacted.

## Phase 0.11h · Verification confirmation

The [32-question protocol](../phases/cms-confirmation.md) grades the
verification decision and answer separately. For completed evidence
use the matching checkout and private snapshot. From the repository
root, with no need to run the portals or LM Studio, use

```sh
.venv/bin/python -m tools.cms_confirm_score verify
.venv/bin/python -m tools.cms_confirm_report
.venv/bin/python -m tools.cms_confirm_report --paths
```

The last command includes individual private queries, IDs and decisions.
Keep any redirected output in private storage. The report checks the
source, capture, grade and usage receipts before computing counts.
Changed or incomplete inputs cannot generate an accepted comparison.

### Reading the report

- `control` uses the second unchanged save. `edited` runs the same
  first and final queries with the full list of measure names appended
  to the six descriptions. The edited final query is fixed even when
  the first query would now find a candidate.
- `open` reads the original selection. `prior` and `repair` compare the
  earlier checker with and without one retry on a malformed call.
  `scope` checks relevance separately from file status. `combined`
  adds the same repair policy to that check.
- Read `correctChecks` over `checks` for decision accuracy. Exact
  matches on a right source and explicit mismatches on a wrong one
  count. Uncertainty and malformed responses receive no credit.
  `blockedWrong` includes all blocked unrelated sources. A verifier
  sees no rows, file flags, ranks, target hints or other cards.
- `repaired` counts schema-valid repairs, including uncertainty.
  `repairedCorrect` requires a correct decision. `numberMatches` is a
  value-only diagnostic. `matchedOnRightSource` also requires the
  correct dataset. Use `numericSupported` to require citations too.
- `supported` requires the right source, correct value or status and
  citations. The model must use the no-file response with no cited rows
  on the right fileless entry. An unavailable cell requires a row and
  field. Zero must be an ordinary number. Absent topics have no grade.
  The bounded reader supplies rows filtered to the specified state.
- `attemptedFix` is per path. Actual model calls are
  counted once in `usage`, including unused answers for a blocked
  path that were needed by its open control. The repeated-effect labels
  are per model, site and outcome. Compare before and after on the
  same population. Neither pass is an independent sample.

### Operating an authorized repeat

Use fresh private evidence storage, the frozen source, reviewed lab
configuration and local runtime pins. The original local project must
be stopped, both study ports free, and `portalscope-confirm` unused.
The clone uses local images only. It contains private copies of the
lab files and credentials. Keep them local. One operator runs the
following sequentially from the checkout. Do not reuse or remove an
existing study directory.

```sh
.venv/bin/python -m tools.cms_confirm
.venv/bin/python -m tools.cms_confirm_capture create
.venv/bin/python -m tools.cms_confirm_capture dkan
.venv/bin/python -m tools.cms_confirm_capture ckan
.venv/bin/python -m tools.cms_confirm_score score
```

Wait for each command to succeed. Each capture stops the replica in
a finally block. After interruption use
`.venv/bin/python -m tools.cms_confirm_capture stop`. Preserve receipts.
Never run scoring on a partial capture. A mismatch between unchanged
saves invalidates the matched comparison. Never edit a source portal
to bring it into alignment. Use the offline commands above after closure.

## Phase 0.11h · Verified first search

This checkout experiment uses the [indexed confirmation](../phases/cms-confirmation.md)
and its exact matching private files. It compares four ways of using the
same first and final search terms. See the [study protocol and results](../phases/cms-first-search.md).

### Inspect a completed study

Run from the matching checkout. These commands use the sealed receipts
and frozen files. They do not contact portals or models.

```sh
.venv/bin/python -m tools.cms_first_capture verify
.venv/bin/python -m tools.cms_first_score verify
.venv/bin/python -m tools.cms_first_report
```

For the full private evidence add `--paths` to the last command.
Keep redirected output private. A failed check, incomplete receipt or
changed study code invalidates the comparison.

- `fixed` selects from the terminal search with the previous scope
  check. `specific` adds the stricter instructions and the separate
  topic and level safeguards. `first` keeps the first choice accepted
  by the previous check. `both` keeps the first choice accepted by
  the stricter check. All four permit one malformed-verdict repair.
- Read `site → model → arms` for each comparison. Use `supported`
  over all graded paths and `correctChecks` over `checks` on the
  fixed and specific arms for verification on the same proposals.
  An explicit mismatch earns decision credit only on a wrong source.
  A correct fileless source can support a no-file answer.
- `distinct` includes a missing term on either side. `early` counts
  accepted first choices on distinct paths. `validFinalSkipped` counts
  the subset with a valid alternative. `fallback` counts second
  attempts. `firstRejectedRight` records fallback from a correct
  proposal. `checks`, `repairs` and `blockedRight` concern the chosen
  attempt. `allChecks` and `allRepairs` include preceding attempts.
- `firstOnly` counts target visibility on the first search only.
  `retained` and `recovered` count right selections and supported
  answers there. `replaced` and `invalidTerminal` split these cases
  by whether the frozen final term was valid.
- `effects` compares paired question IDs by pass. `panel` holds
  separate direct checks on deliberately confusable sources, with no
  search or answer grade. `usage` includes the panel and counts actual
  model calls once. It excludes term generation from the earlier study.

### Run a separately authorized study

Requires the sealed prior confirmation, its parked indexed replica,
the same local runtime pins and fresh private first-search storage.
Do not remove a previous run. No original lab may be running. Use one
operator. Start at the repository root and wait for each step.

```sh
.venv/bin/python -m tools.cms_first_capture capture
.venv/bin/python -m tools.cms_first_score score
.venv/bin/python -m tools.cms_first_report
```

Capture starts and stops each study replica in turn. It performs
read-only native requests and compares rankings exactly. On interruption
use `.venv/bin/python -m tools.cms_first_capture stop` for the designated
study project. Preserve partial receipts on failure. The score command
issues fresh local calls and cannot resume. Use verify after closure.
No installed CLI or workspace policy changes.

## Phase 0.11h · Fresh source safeguards and outcome matching

This [research comparison](../phases/cms-outcomes.md) holds the
original model verifier and verified first-choice routing constant.
It uses fresh subject terms on the indexed local hospital snapshot.

### Inspect completed trials

From the matching repository checkout with the local pins and
private study receipts, run the following offline commands.

```sh
.venv/bin/python -m tools.cms_outcome_capture verify
.venv/bin/python -m tools.cms_outcome_score verify
.venv/bin/python -m tools.cms_outcome_report
```

The last command accepts `--paths` to include private query, ranking,
proposal, decision and evidence-grade details. Keep those files
private. No replay command needs the containers or model server.
Missing or changed evidence stops reporting.

- `scope` uses the original scope check and malformed-only repair.
  `simple` adds the previous topic and level checks unchanged.
  `outcome` rejects an explicit conflicting measurement family.
  `both` applies simple checks first and then outcome matching if
  still eligible. Neither rule can promote a rejected source.
- Within each portal and model, compare `arms`, `passes` and
  `effects.scope-both`. Read `supported` over all graded `paths`.
  `wrong` counts sources actually used. Check `lostRight` and
  `newWrong` before interpreting a net improvement.
- `initialVisible` counts the target among the initial top eight.
  `firstChecks` and `correctFirst` use the first attempted query,
  including the alternate when the initial term failed validation.
  `alternateOnly` separates those cases. A correct check accepts
  the right source or explicitly rejects a wrong source. Uncertainty
  blocks use and earns no decision credit.
- `fallback` counts an actual second attempt. In a paired contrast,
  `newFallback`, `fallbackSupport` and `fallbackWrong` describe
  newly triggered second attempts. `vetoedRight` and `vetoedWrong`
  include both attempts. The two checks can stop the same candidate.
  Reasons describe the first veto that applied.
- The `panel` uses synthetic matched cards and fresh questions outside
  native discovery. It measures source decisions alone. `usage`
  counts actual local model calls including this panel, shared term
  generation and speculative fallback keywords, even when unused.

### Run an authorized fresh comparison

Requires the parked, indexed confirmation replica, original local
pins, both resident anchor models and a new private outcome-check
directory created by the first command. Preserve earlier receipts.
Run one operator from the matching checkout and wait for each step.

```sh
.venv/bin/python -m tools.cms_outcomes
.venv/bin/python -m tools.cms_outcome_capture capture
.venv/bin/python -m tools.cms_outcome_score score
.venv/bin/python -m tools.cms_outcome_report
```

The proposal and scoring stages use local inference. Capture performs
read-only searches on one isolated copy at a time, verifies the index
and files, and stops each copy. After interruption use
`.venv/bin/python -m tools.cms_outcome_capture stop` for the designated
copy. Do not resume, overwrite or grade partial runs. No installed
operator defaults or public portal changes are part of this study.

## Explicit matches and targeted retries

The [targeted study](../phases/cms-targeted.md) keeps both portal
copies and the installed operator unchanged. Use the study checkout
at `1713229` or a matching version of the pinned tools. Run from
the project root with the research environment and private receipts.

### Inspect the saved comparison offline

```sh
.venv/bin/python -m tools.cms_targeted_capture verify
.venv/bin/python -m tools.cms_targeted_score verify
.venv/bin/python -m tools.cms_targeted_report
```

The first check validates saved terms and orders. The second reconstructs
the decisions and grades and checks the closing digests. The JSON report
performs that replay again and checks matching across strategies. Keep
`--paths` output private. Missing or inconsistent receipts invalidate the
comparison. Digests detect drift within this trusted checkout and archive.
They cannot authenticate a replacement of the entire archive.

- Read `dkan` and `ckan` separately. Each model has 60 graded starts per
  strategy, including failed searches. `all` pools both models. `zero`
  is a subset of `numeric`. `absent` has no accuracy grade.
- `outcome` is the previous conflict rule. `level` adds geography.
  `full` also requires topic overlap. `refined` waives weak overlap
  only for one explicitly shared outcome and preserves model refusals
  and geography checks. `targeted` changes only the fallback policy.
- Inspect `effects.refined-targeted` by model for the main paired
  comparison. `firstChecks` requires a valid initial term and a proposal.
  `alternateOnly` counts a usable alternate without an initial term.
  `verifiedCorrect` and `firstAttemptProposalFlips` refer to the first
  attempted query, including alternate-only starts. `fallback` requires
  two attempts. The history shows which searches actually occurred.
- Under `retry`, `replace` substitutes a new term, `missing` supplies a
  missing alternate, `duplicate` would repeat the initial term and
  `same` already has the desired alternate. Unobserved events may be
  omitted. The broad and targeted breakdown covers changed cases only.
  `alreadyRejected` counts proposals the model did not accept even after
  any eligible repair. `vetoed` counts proposals blocked by policy.
- `actions` counts selection, verification, malformed repair and
  answering steps before sharing. `usage` counts actual calls including
  query generation, speculative alternates and the separate synthetic
  card diagnostic. The diagnostic has no native search or answer step.

### Run a separately authorized fresh study

Use a fresh private lab with the indexed confirmation replica parked,
both pinned models resident and no existing `targeted-recovery` directory.
Run sequentially with one operator. Preserve earlier archives.

```sh
.venv/bin/python -m tools.cms_targeted
.venv/bin/python -m tools.cms_targeted_capture capture
.venv/bin/python -m tools.cms_targeted_score score
.venv/bin/python -m tools.cms_targeted_report
```

The first and third commands use local models. Capture reads each
isolated portal in turn, checks its contents before and after, repeats
each search in reverse order and stops the copy. After interruption use
`.venv/bin/python -m tools.cms_targeted_capture stop` for this replica.
Retain partial runs separately. Never fill gaps with selective reruns.

## File status and procedure checks

The [local comparison](../phases/cms-file-procedure.md) runs from
this checkout. Use the pinned generation, capture and inference code
at `04b8944` or the matching revision, with its private lab inputs.
The experiment does not install a new operator default.

### Inspect a completed run offline

```sh
.venv/bin/python -m tools.cms_file_capture verify
.venv/bin/python -m tools.cms_file_score verify
.venv/bin/python -m tools.cms_file_report
```

Capture checks the proposal seal and saved rankings. Score rebuilds
the decisions and checks the closing digests. The JSON report repeats
the checks and pairs the same question, model, pass and portal. Keep
the optional `--paths` details private. Replays require the original
private evidence. Digests check consistency, not archive authenticity.

- Choose `dkan` or `ckan`, then `gemma` or `oss`. Under `totals`,
  keys join a search strategy and an answer prompt. Each strategy
  stops at the first accepted result, with at most one retry.
  `broad` checks measurement and geography. `targeted` substitutes an
  outcome keyword after conflict. `guard` adds procedure checks.
  `rescue` also changes the retry for eligible procedure questions
  after a conflicting or unproductive first attempt.
- Compare `targeted-original` with `targeted-explicit`. Both prompts
  receive the same record and evidence. The explicit prompt includes
  examples of a value, an unavailable cell and a missing local file.
  Neither policy supplies a completed answer to the model.
- In `contrasts.targeted.no_file.supported`, a gain requires the
  correct record, missing-file status, empty value, empty field and
  empty list of rows in a valid reply. `correctStatus` omits the
  field, row and schema checks. `fileMissing` describes the selected
  record. `falseNoFile` counts any missing-file label on a record
  with a file, including malformed answers.
- Read `contrasts.targeted-guard.all.wrong` for the primary source
  comparison. A gain here means one fewer wrong use. Check lost
  correct sources and support alongside it. Search comparisons hold
  the prompt at original. `combined` compares broad/original with
  rescue/explicit. `outside` excludes all colonoscopy questions.
  `zero` is part of numeric and `absent` has no accuracy grade.
- `panel` summarizes one synthetic description at a time. `withFile`
  applies the file-present guard to those same decisions. The panel
  does not measure native ranking or generate answers. A family-only
  description can support a missing-file report but cannot establish
  that a procedure appears in the data. `usage` counts actual model
  calls, including repairs, term generation and synthetic checks.

### Run a fresh authorized study

Use a new private lab with the indexed confirmation replica parked,
both local anchor models ready and no existing `file-procedure`
directory. Retain completed or interrupted runs separately. Use one
operator and wait for each command to finish.

```sh
.venv/bin/python -m tools.cms_file_tasks
.venv/bin/python -m tools.cms_file_capture capture
.venv/bin/python -m tools.cms_file_score score
.venv/bin/python -m tools.cms_file_report
```

The first and third commands run local inference. Capture reads the
two isolated replicas sequentially, checks contents and rankings,
and stops each one. If interrupted, use
`.venv/bin/python -m tools.cms_file_capture stop` for this replica.
Discard partial results from analysis. Never overwrite or selectively
retry inference to complete a matrix.

## Conditional file status and scope transfer

The [status and scope study](../phases/cms-status-scope.md) consumes
the completed file-procedure run, the same indexed catalogue and the
original private snapshot. It never restarts a portal. Use the checkout
at `51c6c3c` or matching study modules. No installed default changes.

### Review the closed results offline

```sh
.venv/bin/python -m tools.cms_status_score verify
.venv/bin/python -m tools.cms_status_report
```

The JSON report repeats the offline verification. `--paths` adds
private normalized outcomes. The reader checks the prior closure,
current module pins, every required call, exact receipt directory
membership and reconstructed results. Keep notes and derived reports
outside `status-scope/receipts`. A trusted archive is required.
Digests detect changes but do not authenticate a replaced checkout.

- Under each site and model inspect `no_file` for the 28 graded
  missing-file starts. `schema` compares `full` with `compact` under
  identical instructions. Only the latter removes value, field and
  row arguments. It still requires the model to choose a status.
  A wrong source cannot earn credit. `conditional` compares the
  ordinary reader with the conditional format over all 60 starts.
- `observedMissing` counts selections without a local file, including
  wrong sources. `autoRight` is the number with a correct fileless
  selection. `fieldOnly` counts full-format replies that could be
  corrected by removing an extraneous field name. Neither diagnostic
  is added to model credit. `originalStatus` and `fullStatus` count
  labels on correctly selected fileless records before checking format.
- Present files keep the original answer. `shadow` counts separate
  status-only probes on those records and `falseMissing` counts
  any false no-file label, including malformed responses. Check
  `numeric`, its `zero` subset and `unavailable`. Absent controls
  have their own denominator and are excluded from accuracy.
- `wrongBlocked`, `rightLost` and `compactLost` describe a second
  verification call on accepted sources. A rejection cannot trigger
  another search in this study. Under `probes`, compare `guard` with
  `final` for synthetic descriptions. Check correct acceptances lost
  alongside conflicts blocked. The panel has no native rankings.
  The reported panel safety gate applies only to the synthetic cases.

### Run a fresh authorized comparison

Use an isolated copy of the prerequisite private archive and the
same pinned local models. The first command below runs fresh inference.
The new `status-scope` directory must not exist at startup.

```sh
.venv/bin/python -m tools.cms_status_score score
.venv/bin/python -m tools.cms_status_score verify
.venv/bin/python -m tools.cms_status_report
```

Preserve any interrupted run separately. Do not fill missing calls
from another pass or compare an incomplete archive.

## Reader availability and source warnings

The [availability study](../phases/cms-notices.md) uses the sealed
file-procedure routing data and status-scope answer archive with the
same local CMS snapshot. Work in the checkout root. Neither local
portal needs to be running. To check an existing closed run offline
and print aggregate results, use

```sh
.venv/bin/python -m tools.cms_notice_score verify
.venv/bin/python -m tools.cms_notice_report
```

Add `--paths` to the report command only for private analysis. It
includes individual keys and choices. File availability describes the
selected record in the local snapshot. Preserve the unassisted grade
even if a field correction or reader observation resolves the case.
A decline can avoid a wrong record without finding the right one.
The synthetic challenges have assigned initial choices. They do not
measure native discovery or final answer accuracy.

For an authorized fresh trial only, start the pinned local model
service and run `.venv/bin/python -m tools.cms_notice_score score`
once before verification. This issues up to 1,184 model calls. The
reader uses saved answers. The new calls reconsider saved source
lists and synthetic selections. The private directory
`private/observatory/real-lab/availability-warnings` must be absent
before starting. Preserve interrupted archives separately. A missing
receipt or changed input invalidates the comparison. Never mix runs.

### Trace a missed selection offline

This optional retrospective check uses the verified archives to join
each final candidate list to its own verification outcome. Run in the
checkout root. It prints only counts. A visible target means the
record was present in the final list. A right proposal means the
agent suggested that exact record before verification stopped it.
No decision or receipt is changed.

```sh
.venv/bin/python - <<'PY'
from collections import Counter
from tools import cms_notice_score as study

_, decisions, _, _ = study.collect()
prior, _, _ = study.prior.collect()
def key(row):
    return row["site"], row["model"], row["repeat"], row["key"]

last = {(key(r), r["arm"]): r["history"][-1] for r in prior
        if r["prompt"] == "original" and r["kind"] != study.b.ABSENT}
for route in ("rescue", "broad"):
    lists, proposals = Counter(), Counter()
    for r in decisions:
        pair = key(r), route
        if r["route"] != route or r["current"] is not None or pair not in last:
            continue
        end = last[pair]
        ids = end["ids"]
        target = study.q.TASKS[r["key"]].key
        assert r["target"] == (ids.index(target) + 1 if target in ids else None)
        lists["empty" if not ids else "visible" if target in ids else "absent"] += 1
        if end["proposed"]:
            correct = end["proposed"] == target
            proposals[end["verdict"], "right" if correct else "wrong"] += 1
    print(route, lists, proposals)
PY
```

The 39 graded Rescue starts without a choice include eight empty
lists, 19 nonempty lists without the target and 12 with the target.
The 72 Broad starts split into 20, 39 and 13. Count the two routes
separately because they share some searches. Keep the other 16
absent controls out of each denominator.

## Rechecking source evidence and one additional search

Use the [recheck protocol](../phases/cms-recheck.md) from the checkout
root with the sealed CMS files, file-procedure rankings and decisions,
status-scope results and availability-warnings receipts. The process
reads archived ordered searches on both local platforms. It requires
no running portal, catalogue changes or public requests.

### Replay offline

```sh
.venv/bin/python -m tools.cms_recheck_score verify
.venv/bin/python -m tools.cms_recheck_report
```

Use `--paths` on the report for private diagnosis. The report requires
a complete matching archive. Keep task identifiers, terminal verdicts,
keyword history and per-case results private. The digests establish
consistency within trusted local storage, not third-party authenticity.

- Choose `dkan` or `ckan`, then `gemma` or `oss` and `rescue` or
  `broad`. Each route has 60 graded starts and four controls per group.
  Compare routes separately. They may use identical source lists and
  downstream calls. Each question appears twice.
- In `arms`, `original` keeps the saved selection with a fresh answer.
  `admit` accepts every terminal uncertain proposal. `screen` accepts
  those with matching geography and no detected conflict. `repeat` and
  `evidence` also require a fresh positive verification with the
  original instruction or one emphasizing specific evidence. Both
  see the same description. No grader labels enter the prompts.
- `hold` prevents use of an accepted record with an explicit conflict.
  `search` also tries one unused keyword from the question on its
  archived index. Missing or duplicate keywords produce a hold.
  A missing required ranking invalidates the run. A retried proposal
  must pass its route's verification and the screen. Previously
  proposed records cannot be reused. Names ending in `_search` also
  apply the named recheck to uncertain proposals.
- Read `right` and `wrong` alongside `none`. A hold earns no source
  credit. `supported` uses only model answers. `reader` includes the
  local file observation on the correct source. `invalid` in an arm
  counts answer contract failures. The separate `uncertain` and
  `searches` sections track verifier decisions and search outcomes.
  `drift` compares the previous and fresh baseline responses.
- `effects` compares matched task IDs to original. `promptEffect`
  compares repeat with evidence and `searchEffect` compares holding
  with searching. The `challenge` section contains synthetic cases
  only. A held negative there means no wrong admission, including an
  uncertain response. Review invalid replies separately.

### Run a separately authorized fresh comparison

On a fresh copy with pinned local models and no existing
`private/observatory/real-lab/evidence-recheck` directory, run
`.venv/bin/python -m tools.cms_recheck_score score` once, then verify.
The upper bound is 650 unique model requests including repairs. Do
not splice, overwrite or selectively resume receipts. Preserve failed
runs for diagnosis. The commands do not change installed policies.

## Transfer to unfamiliar records

The [transfer study](../phases/unfamiliar-recovery.md) is a
checkout-only benchmark on two isolated local copies. Sixteen
fictional records and their local CSV resources share each index
with the 21 older records. All answerable targets and assigned
competitors are fictional. The series must never be presented as
health statistics. An empty catalogue match for an absent question
is different from a verified zero on the requested record.

### Review an existing run without starting a service

From the repository root, use the pinned revision and the private
local snapshot and archives. No model or portal is needed for replay.

```sh
.venv/bin/python -m tools.unfamiliar_queries verify
.venv/bin/python -m tools.unfamiliar_capture verify
.venv/bin/python -m tools.unfamiliar_score verify
.venv/bin/python -m tools.unfamiliar_report
```

Keep the optional `--paths` output private. It includes validated
subject terms, decisions, assignment keys and selected source IDs.
Results are under `dkan` and `ckan`, then `gemma` and `oss`.
Each group has eight answerable and two absent questions over two
passes. Trials on the two portals share proposed subject terms.
The two passes are repeated observations of the same questions.

- `arms` covers answerable starts. `absent` covers the negative
  questions separately. `strict` excludes invalid verifications.
  `repair` replaces only a malformed verification with one joint
  decision. The `hold` and `search` arms check an accepted proposal
  for an explicit conflict. Search can try one unused term. A
  `repair_` prefix applies the same repair to each verification.
  Only a right source and an exact cited answer earn support.
- `invalidChecks` counts malformed subject-path checks by resulting
  status. A repaired route can stop earlier or take a different
  path. Read the matched outcomes in `effects` before interpreting
  a change in check counts. `search` lists the extra-search statuses.
- `compatible` and `competing` are separate controlled diagnostics.
  Each card is treated as accepted for testing the search trigger.
  `paired` compares targeted word and ordinary fallback on flagged
  examples, including how often the two terms were identical.
  Unflagged proposals stay in place without another answer attempt.
  `recovered` counts new correct sources on flagged starts.
- Independently, each assigned card gets one forced repair under a
  simulated malformed verdict. `repaired` counts model verdicts.
  `admittedRight` and `admittedWrong` measure true and false
  admissions before applying an optional deterministic screen.
  These calls do not repair the trial data or count as naturally
  observed verification errors.

### Provision a new run only with local inference and lab authorization

Never run provisioning to inspect existing results. Require a parked,
verified original lab, its offline images and source snapshot, the
pinned local models, a free project name `portalscope-unfamiliar`,
and no existing `private/observatory/real-lab/unfamiliar` directory.
Keep the existing evidence and volumes intact. Use one command at a
time. No live catalogue refresh is part of the procedure.

```sh
.venv/bin/python -m tools.unfamiliar_lab
.venv/bin/python -m tools.unfamiliar_queries generate
.venv/bin/python -m tools.unfamiliar_capture prepare
.venv/bin/python -m tools.unfamiliar_capture dkan
.venv/bin/python -m tools.unfamiliar_capture ckan
.venv/bin/python -m tools.unfamiliar_capture seal
.venv/bin/python -m tools.unfamiliar_score score
```

The first step copies stopped local volumes through read-only source
mounts. The two captures load new metadata on those copies, compare
the full inventory and new resource bytes and repeat each native
search in reverse order. They park each stack in a cleanup step.
This experiment reads local CSV resources, not datastore queries.
The generation step uses 80 calls. The scoring cap is 1,500 further
requests. Only normalized decisions are persisted. Closure detects
unexpected archive changes within trusted local storage. It does
not provide authenticity against a malicious archive replacement.

A failure invalidates the run. Preserve the files and diagnostic
history. Do not rerun one platform until it agrees. Use
`.venv/bin/python -m tools.unfamiliar_capture stop` to park an
interrupted copied stack. A diagnostic recapture with `--read-only`
does not qualify for this matched study. Never remove the original
lab or point the loader at an existing publisher site.

## Coverage and competing titles on isolated copies

Use [the coverage protocol](../phases/coverage-transfer.md) to examine
how a repair changes the decision to read a dataset. For an existing
private archive, leave Docker and the models off. Run these offline
commands from this checkout.

```sh
.venv/bin/python -m tools.coverage_queries verify
.venv/bin/python -m tools.coverage_lab verify
.venv/bin/python -m tools.coverage_score verify
.venv/bin/python -m tools.coverage_report
```

The last command prints JSON after replay. This protocol was frozen
at `80562dc`. For a private copy, use a new filename in the archive
and refuse to overwrite existing results.

```sh
(
  umask 077
  set -C
  .venv/bin/python -m tools.coverage_report > private/observatory/real-lab/coverage/replay-summary.json
)
```

Keep `--paths` private. It adds search terms, record
keys and per-step decisions. These commands read
`private/observatory/real-lab/coverage` and require the original
verified inputs and matching research code. Verify checks archive
consistency within trusted storage. It cannot authenticate a replacement
archive or confirm current portal contents.

Under each portal and model, use `arms` for the eight answerable
questions (16 starts) and `absent` for the six missing targets (12
starts). An abstention earns no support. A wrong use means a different
record reached the reader, regardless of the reader's answer. Use
`passes`, `effects` and `absentEffects` to inspect repeated changes
against `original`. Task keys in JSON start at zero. Two passes share
questions. The portals share search terms within a pass.

| Arm | Behavior |
|---|---|
| strict | Leave malformed verification unresolved. |
| original | Give a malformed verification one single-decision repair. |
| prompt | Change the repair instructions to check population, event and exclusions. |
| rule | Add the scope rule after acceptance with the original repair. |
| combined | Use the new repair instructions and the scope rule. |
| search | Add one unused outcome keyword after a rule block if both regular opportunities fail. |

`malformed` and `unresolved` count starts with at least one such
verification. `blockedRight` and `blockedWrong` include interim blocks.
A later search can still succeed. `extra` counts statuses across both
types of question. In a path, the rank is relative to the returned
list of up to eight records. Zero or null means outside that list.
The first executed search can be the fallback if no initial query
was valid.

Keep `compatible`, `competing` and `order` separate. The first two
measure the effect of assigning a malformed verdict to one specified
candidate. A hold reason is a diagnostic on the card even if the
model never admitted it. The last offers just two cards, once in
each order. These controls cannot earn native answers.

### Provision only for an authorized fresh local study

Start from the verified, parked original lab with offline images,
the two pinned local models and no existing coverage project or
archive. All earlier copies must be parked. Run one process at a
time. The loader temporarily redirects the copy helpers within
that process. Never redirect a publisher site or delete a previous
trial to repeat this sequence.

```sh
.venv/bin/python -m tools.coverage_lab create
.venv/bin/python -m tools.coverage_queries generate
.venv/bin/python -m tools.coverage_lab prepare
.venv/bin/python -m tools.coverage_lab dkan
.venv/bin/python -m tools.coverage_lab ckan
.venv/bin/python -m tools.coverage_lab seal
.venv/bin/python -m tools.coverage_score score
```

The project is `portalscope-coverage`. Search capture uses the
internal network and loopback. It validates the inventory, new
metadata and CSVs and repeats the ordered searches. Scoring uses
the sealed rankings and verified local files. Budget 112 local
query calls and at most 1,800 additional calls. Leave a failed
run intact, park the isolated project with
`.venv/bin/python -m tools.coverage_lab stop` and investigate.
Do not selectively resume. No live snapshot refresh is needed.

## Semantic checks and subject-only recovery

Read [the matched protocol](../phases/semantic-recovery.md). From
the frozen checkout at c852b34 or branch `codex/semantic-recovery`,
replay the local semantic archive offline. The private inputs from
the earlier coverage study are required. The following commands do
not start the containers or contact models.

```sh
.venv/bin/python -m tools.semantic_queries verify
.venv/bin/python -m tools.semantic_capture verify
.venv/bin/python -m tools.semantic_score verify
.venv/bin/python -m tools.semantic_report
```

Stop if any verification fails. Reporting also verifies the archive.
The report prints JSON. To save a copy, use a new private file.

```sh
(
  umask 077
  set -C
  .venv/bin/python -m tools.semantic_report > private/observatory/real-lab/semantic/replay.json
)
```

Treat `.venv/bin/python -m tools.semantic_report --paths` as private. It adds the question indices, generated
terms, record IDs, ranks, verification steps and individual outcomes.
Read `repeat` and `fresh` separately, then portal and model. Both
panels search 16 fictional records alongside 21 distractors. In each group `arms` has 16
answerable starts and `absent` has 12 negative controls over two
passes. The original arm always keeps the existing repair for
malformed checks. The blanket comparator uses the older coverage
rule with the original repair. `semantic` changes verification, `subject` changes the fallback,
and `combined` applies both changes.

- `effects` and `absentEffects` compare the named left and right
  arms on question keys shared across passes. For `original-combined`
  a gain means the combined arm did better. Read `absentEffects`
  for wrong uses when no source exists. JSON indices start
  at zero. A reduction in wrong uses is favorable.
- `first` describes the first executed search, possibly a fallback.
  In the detailed steps, slot zero is the initial proposal and slot
  one is the fallback. A null proposal consumes no native search.
  A zero target rank means the record was outside the returned list.
  `changedFallback` counts actual second-slot terms differing from
  the model proposal, including a replacement of a missing term.
  A change in capitalization can count. `lostFirst` counts original
  correct initial selections lost by the end of the route.
- `compatible` and `competing` are assigned proposals after a
  simulated malformed verification. Compare admissions and losses
  under each screen on the identical repair. Keep these controls
  out of normal answer and source accuracy.

For an authorized new experiment only, require the verified coverage
archive and its parked copies, their original container identities,
the original private snapshot, the two pinned local models and no
existing semantic directory. Run one command at a time.

```sh
.venv/bin/python -m tools.semantic_queries generate
.venv/bin/python -m tools.semantic_capture dkan
.venv/bin/python -m tools.semantic_capture ckan
.venv/bin/python -m tools.semantic_capture seal
.venv/bin/python -m tools.semantic_score score
```

The lab serves its existing local catalogue for read-only searches.
Do not provision new records or refresh any public data. Budget
224 local query calls and up to 2,300 scoring calls. A failed run
is invalid. Preserve the private receipts and park interrupted
copies with `.venv/bin/python -m tools.coverage_lab stop`. Never
resume a subset. Archive consistency checks assume trusted storage.

## Transfer to unfamiliar series

[Protocol and results](../phases/unseen-transfer.md) · branch
`codex/unseen-transfer`. These research commands use the frozen
snapshot, the matching code and a private `real-lab/unseen`
archive. Start with the following offline checks from the checkout.
Stop if any fails. They need neither running containers nor models.

```sh
.venv/bin/python -m tools.unseen_queries verify
.venv/bin/python -m tools.unseen_lab verify
.venv/bin/python -m tools.unseen_score verify
.venv/bin/python -m tools.unseen_report
```

The report verifies the archive again and prints JSON. Keep
`--paths` private. It includes model queries, record IDs, ranks,
verification outcomes and citation flags. Save to a new file only.

```sh
(
  umask 077
  set -C
  .venv/bin/python -m tools.unseen_report --paths > private/observatory/real-lab/unseen/replay.json
)
```

Discard the output of any failed report command. Partial JSON is invalid.

Read `oblique` (indirect titles) and `direct` (titles naming the
topic) separately, then portal and model. They use the same 16
fictional records and 21 distractors. Each group has eight answerable
and six absent questions, repeated twice. Compare `arms` and
`absent` separately. All routes keep the original one-time repair
for malformed verification. In each row the right column adds
the previous study's unchanged semantic check.

| Fallback | Original verification | Semantic verification |
|---|---|---|
| Model | original | semantic |
| Prior extractor | previous | priorBoth |
| Revised extractor | subject | combined |

The extra `explicit` diagnostic adds a literal subject requirement to
`combined` when one word can be isolated. A positive effect in
`original-semantic` favors semantic checking. In `priorBoth-combined`
it favors revised extraction. Check `effects` for matched gains and
losses and `absentEffects` for reductions in wrong uses. JSON question
IDs start at zero. `first` is visibility on the first executed query.
`originalFirstAccepted` is a fixed reference. `lostFirst` counts
previously correct initial selections lost by the end. Slot 0 is
initial and slot 1 is fallback. `changedFallback` counts executed
replacements of the model term, including missing model terms. A
rank of zero means the target was outside the returned list.

`fallback` independently assigns a first miss on the 16 positive
starts and measures one fallback slot under the same semantic
check. Missing terms remain in the denominator. `compatible` and
`competing` test a single forced malformed check on each card.
Neither diagnostic contributes to natural support.

### Authorized clean run only

Keep the verified source lab and all earlier copies parked. Require
the original snapshot, cached images, local model pair, unused
project `portalscope-unseen`, available Docker subnets and no
existing unseen archive. Use one command at a time.

```sh
.venv/bin/python -m tools.unseen_lab create
.venv/bin/python -m tools.unseen_queries generate
.venv/bin/python -m tools.unseen_lab prepare
.venv/bin/python -m tools.unseen_lab dkan
.venv/bin/python -m tools.unseen_lab ckan
.venv/bin/python -m tools.unseen_lab seal
.venv/bin/python -m tools.unseen_score score
```

The loader registers new records only on dedicated copies and parks
each stack after capture. No public refresh. Allow 224 local proposal
calls and up to 3,900 additional calls. Keep any interrupted archive
intact and investigate. Park an interrupted provisioned stack with
`.venv/bin/python -m tools.unseen_lab stop`. Never selectively resume
trials. Archive digests check consistency within trusted storage.

### Exploratory subject-word comparison

The [separate diagnostic](../phases/unseen-subject.md) asks the
model to copy a main topic word directly from the question.
It depends on a complete verified unfamiliar-series archive. For
existing results use only these offline commands.

```sh
.venv/bin/python -m tools.unseen_subject verify
.venv/bin/python -m tools.unseen_subject_score verify
.venv/bin/python -m tools.unseen_subject_score report
```

The report groups by panel, portal and model. `original` here is
the **semantic** route with the ordinary model fallback. `chosen`
uses the same verification and a model-selected topic when valid
and different. Read `native` and `assigned` separately. A proposal
can differ without ever being executed. `enough` requires two or more
question IDs with changed searches in both passes. Check the actual
outcomes and contrasts even when this minimum is met. Keep
`report --paths` private.

Only after an authorized, successful primary study, use the following
sequence once in a clean follow-up archive. It makes 112 model calls
for proposals and up to 896 additional scoring calls. It reopens the
same isolated stacks for read-only searches, checks exact rank
agreement, stops each stack and reuses identical recorded requests.
In case of a failure preserve the evidence and stop. Use the same
parking command as for the primary study if needed.

```sh
.venv/bin/python -m tools.unseen_subject generate
.venv/bin/python -m tools.unseen_subject dkan
.venv/bin/python -m tools.unseen_subject ckan
.venv/bin/python -m tools.unseen_subject seal
.venv/bin/python -m tools.unseen_subject_score score
```

## Check grouping evidence and procedure holds

[Study and acceptance criteria](../phases/grouping-evidence.md).
This checkout-only study uses the verified local copies from the
unfamiliar-series study. It never provisions, publishes or changes the
original portals. Preserve the pinned revision and private archives.
The first read-only commands for an existing run are

```sh
.venv/bin/python -m tools.grouping_capture verify
.venv/bin/python -m tools.grouping_score verify
.venv/bin/python -m tools.grouping_score report
```

The last command replays before printing JSON. Keep optional
`report --paths` private. It includes subjects, proposed record keys,
verdicts, grouping checks and normalized reader statuses. A failed
command yields no usable results. See `cohorts` for each portal,
model and pass. Use the two passes as repeated observations. Compare
four arms against the same proposals, reader and one ordinary fallback.

| Arm | Checks after the model |
|---|---|
| semantic | Prior semantic verification |
| grouping | Prior verification plus evidence for requested grouping |
| verifier | Revised age, timing and procedure checks |
| combined | Revised checks plus grouping evidence |

Each cohort contains 16 available and 12 absent targets. On available
targets `firstRight` counts accepted first-slot correct choices.
`veto` counts starts with any model-approved correct proposal blocked
by PortalScope. `vetoLoss` restricts these to final source misses.
`supported` requires a cited value with the expected rows and field.
`positive_wrong` and `positive_unsupported` count wrong selections
and unsupported numbers on available targets. On absent targets
`wrong` counts a wrong source even if the reader abstains, while
`unsupported` counts actual numerical responses. These overlap.
`changes` uses zero-based question indices across both sets. An added
wrong use is a regression. A removal of a supported answer is also a
regression. Repair counts refer to reached steps per route and share
underlying calls. They are not independent model draws.

Grouping checks assume one annual long-form score series, a measure
name matching the selected card, calendar-year dates and a recognized
dimension. Mentioning a dimension does not establish data availability.
A verified grouping indicates structural evidence, not a complete
enumeration of categories. Positive cases use offline verifier controls.
The model reader still answers a single value. All live grouped questions
here have absent targets. Do not infer live grouped answer accuracy.

### Fresh comparison only

Requires explicit local lab and inference authorization, the matching
sealed `unseen` archive, parked isolated copies, the original frozen
snapshot, the pinned model pair and an unused private
`real-lab/grouping` directory. Start from the repository root with a
private umask. Run one command at a time, stop on failure and preserve
any partial output without treating it as a completed trial. Do not
regenerate to inspect earlier results.

```sh
umask 077
.venv/bin/python -m tools.unseen_score verify
.venv/bin/python -m tools.grouping_capture generate
.venv/bin/python -m tools.grouping_capture dkan
.venv/bin/python -m tools.grouping_capture ckan
.venv/bin/python -m tools.grouping_capture seal
.venv/bin/python -m tools.grouping_score score
.venv/bin/python -m tools.grouping_score verify
.venv/bin/python -m tools.grouping_score report
```

Each capture starts only its isolated local stack, checks inventory
and resources, repeats the native searches in reverse order and parks
the copies. Scoring runs against these captured rankings and the
verified local resources. Use the offline commands above for later
analysis. No public requests or installed policy changes are required.

## Answerable pairs and unfamiliar outcomes

[Protocol and results](../phases/group-transfer.md). The research
commands below operate on a checkout. Replay requires the matching
code, frozen source snapshot and private `real-lab/group-transfer`
archive. To inspect the archived two-stage study without running services, use

```sh
.venv/bin/python -m tools.transfer_queries verify
.venv/bin/python -m tools.transfer_score verify
.venv/bin/python -m tools.transfer_flat verify
.venv/bin/python -m tools.transfer_flat report
```

The archived study has `trials/` and `flat/` receipts. It has no
`direct/` archive. Use `transfer_direct` only with the separate
single-stage protocol for fresh studies below. A missing direct
archive does not invalidate the two-stage replay.

Use the flat report for grouped performance. The initial nested
format is incompatible with the source-choice adapter. Its strict
argument validation rejects nested objects. The initial report
preserves diagnostic data only. The flat reader uses aligned arrays
of group labels, values and row numbers with a common field. The
adapter still checks for duplicate keys and rejects argument JSON
over 256 characters. Invalid responses can include transport loss.
A valid pair must have two distinct labels, string decimals and
in-bounds integer references. Wrong in-range citations lose support.

Each command checks its inputs. Stop on failure and discard partial
output. Keep optional `report --paths` local. It includes queries,
selected records and normalized results. The report contains four
cohorts for each combination of model, portal and pass. Separate
grouped and scalar questions, then answerable and missing targets.
The `semantic` arm uses the earlier semantic vetoes. `previous`
adds the former grouping and procedure checks. `paired` uses the
new named-pair and outcome rules. All use the same reader and calls
when the input matches. Independent terms are shared across sites.

- `visible` means that a correct target appeared on an executed
  search, `firstRight` means accepted on slot one, `right` means
  selected on either slot. `vetoLoss` counts a model-approved
  correct source stopped by PortalScope and never recovered.
- `factual` tests values. Grouped factual matches require the two
  expected labels and decimals on the correct file. `supported`
  also needs the exact response contract, field and cited row for
  each. Row numbers start at one after state filtering. A partial
  answer cannot earn pair support. `correctGroups` and `citedGroups`
  count individual matches. `assigned` scores the grouped reader on
  the correct file separately. Never add these to natural starts.
- `wrong` counts rejected-by-key sources that were actually used.
  `noRead` denotes no selected source. `abstained` counts valid
  unavailable replies. `invalid` counts malformed reader answers.
  `unsupported` counts replies containing at least one parseable
  number without complete support. Malformed replies can contain
  usable numbers. The categories can overlap.
- `numericClaims` counts parsed numerical items in grouped responses.
  `unmatchedClaims` subtracts unique correct label/value pairs. It
  includes duplicates, wrong files and all numeric items on missing
  targets. These are not necessarily invented or individually false.
  The missing cases have no complete pair in the reference key.
- `changes` lists zero-based question IDs added or removed compared
  with each older arm. `comparisons` checks both passes on both
  portals per model and question type. Require gains in every cell
  with no harm. Changes against different references can disagree.
  No evidence of gain does not imply equivalent behavior.

### Provision only for an authorized new study

Require the original parked lab, cached images, a verified local
Docker socket, free project `portalscope-group-transfer`, unallocated
Docker ranges 10.254.211.32/28 and 10.254.211.48/28, a fresh archive
directory name and the two pinned local models. Keep earlier studies
parked. Do not refresh the live catalogue. From the checkout, run
one step at a time. Each site step publishes only synthetic additions
in its own private copy, checks all 16 files, repeats the searches
in reverse order and parks the copy. Preserve incomplete evidence
and stop on failure.

```sh
umask 077
.venv/bin/python -m tools.transfer_lab
.venv/bin/python -m tools.transfer_queries generate
.venv/bin/python -m tools.transfer_queries dkan
.venv/bin/python -m tools.transfer_queries ckan
.venv/bin/python -m tools.transfer_queries seal
.venv/bin/python -m unittest tests.test_transfer_flat tests.test_transfer_direct
.venv/bin/python -m tools.transfer_direct score
.venv/bin/python -m tools.transfer_direct verify
.venv/bin/python -m tools.transfer_direct report
```

Use the direct command for new runs. It uses the flat format from the
first reader call and has its own sealed archive. It refuses a checkout
archive where nested scoring already started. A new experiment can
produce a different number of calls.

The archived study used the initial scorer followed by a matched
correction. The latter reused the original non-grouped calls and
required the same 96 distinct grouped requests. For that archive,
`transfer_flat report` counts the contributing calls, including
shared query proposals and reused scoring calls. Only
`freshReaderCalls` and `freshTokens` are incremental.

## Field selection and evidence recovery

See the [local citation study](../phases/citation-recovery.md).
The reader is a checkout tool. For an **existing** private archive
at `private/observatory/real-lab/citation-pairs`, start with these
offline commands from the matching source revision.

```sh
.venv/bin/python -m tools.citation_lab verify
.venv/bin/python -m tools.citation_score verify
.venv/bin/python -m tools.citation_score report
```

Verification reconstructs the tasks and inputs, checks pinned evidence
and replays saved model observations. It does not contact LM Studio or
the portals. Stop on failure. `report` prints JSON to standard output.
`report --paths` includes normalized citations and diagnostics. Keep
that output private and avoid overwriting an existing report.

Each model/site/pass has eight `repeat` questions, four `challenge`
questions with multiple numeric columns and four `missing` controls.
The correct candidate file is supplied. A negative control lacks a
complete answer. This study measures the reader independently of
discovery. The prior end-to-end comparison includes discovery.

- Compare `free_first` with `enum_first` for field selection.
  Only the latter's tool schema enumerates the actual headers and
  an empty field for abstention. All columns are eligible, including
  nonnumeric columns. No correction is applied on the agent's behalf.
- Within each mode compare `first` to `targeted` for net recovery,
  then `neutral` to `targeted` for the incremental effect of diagnostic
  feedback. Neutral and targeted each start with the same normalized
  first reply. They are alternative single retries. Unflagged starts
  keep the same first answer in each column. The `retries` count
  measures additional calls. A wrong column can escape feedback if
  the values and rows agree with it. A valid abstention is final.
- `field` means the required metric header was named exactly.
  `unknownField` counts missing, invalid and out-of-list field names
  in both modes, including free text. An empty string is a permitted
  sentinel, never a correct metric. `bothRows` checks both group-to-row references
  independently of number and field accuracy. Rows are one-based after
  filtering by state. `factual` requires both label/value pairs,
  preserving decimal equivalence. `supported` also requires the exact
  header, both referenced rows and the complete answer format.
- `correct`, `rows` and `linked` count distinct expected groups with
  correct values, row references, and all three citation components
  together. `unsupported` counts numerical replies without complete
  support, including partial or malformed ones. `numeric` counts
  starts containing any parseable value. Treat a number on a missing
  target separately from a valid refusal or a malformed reply.
- `effects` contains one-based case numbers added or lost under each
  comparison. `variation` counts grade changes between passes across
  the 64 model, portal and question combinations. The comparison gate
  flags any lost support, lost factual pair, newly unsupported reply
  or new number on a missing control. A recurring gain on the repeat
  panel requires increased support in all four site/pass cells for
  that model and no harm. Ceiling cells cannot demonstrate further
  gains. The challenge panel is descriptive and has no pass verdict.

The focused tests are offline. Run them separately with
`.venv/bin/python -m unittest tests.test_citation_recovery`.

### Fresh local study only

Require explicit local lab and inference authorization, the original
parked snapshot and cached images, both pinned local models, the
current local Unix Docker socket, an unused `portalscope-citation-pairs`
project, free 10.254.211.96/28 and 10.254.211.112/28 Docker subnets,
and no existing citation-pairs archive. Do not delete receipts to
restart a study. Preserve incomplete evidence and stop on any error.
Earlier lab projects stay parked. Use a private umask and run each
command individually. No public refresh is involved.

```sh
umask 077
.venv/bin/python -m tools.citation_lab create
.venv/bin/python -m tools.citation_lab dkan
.venv/bin/python -m tools.citation_lab ckan
.venv/bin/python -m tools.citation_lab verify
.venv/bin/python -m tools.citation_score score
.venv/bin/python -m tools.citation_score verify
.venv/bin/python -m tools.citation_score report
```

The portal steps publish only in the separate copies, verify all 16
fictional CSVs twice and park the services. Scoring uses the identical
checked bytes from the frozen tables. No attempt can search, change
its assigned file or fetch another row. Maximum 256 first calls and
512 additional calls. The tool does not resume interrupted studies.

## Matched column and recovery study

The [column study](../phases/column-study.md) runs from a checkout.
For an existing private archive at `private/observatory/real-lab/column-study`,
use the following from the matching checkout. These commands work
offline and leave the services stopped.

```sh
.venv/bin/python -m unittest tests.test_columns
.venv/bin/python -m tools.column_lab verify
.venv/bin/python -m tools.column_score verify
.venv/bin/python -m tools.column_score report
```

The report prints JSON to standard output. Keep `report --paths`
private. It adds normalized responses, flags and hashes. Stop on
verification failure. Do not overwrite previous reports.

Read each cohort by model, portal, pass and panel. Each one covers
eight answerable or four incomplete questions. Use all starts in
each comparison. Only flagged first answers generate replacement
calls. A well-formed refusal is final even when the file has an answer.

| Prefix | Metric header | Column types supplied by the reader |
|---|---|---|
| generic | Score | Unspecified |
| typed | Score | Inferred |
| named | Measure name followed by rate | Unspecified |
| both | Measure name followed by rate | Inferred |

Both maps contain all headers. Types are inferred from the CSV in
the local reader. The model must cite a free-text header. The
suffix identifies the recovery policy.

| Suffix | Response format | Block numbers after a nonnumeric first answer |
|---|---|---|
| first | Original first response | No |
| neutral | Standard recheck | No |
| guarded | Standard recheck | Yes |
| short | Recheck accepting status-only refusal | No |
| safe | Recheck accepting status-only refusal | Yes |

The two prompts branch from the same normalized prior. Guarded
results reuse their respective unguarded calls. A veto keeps the
original reply, including any error. The guard considers parseable
entries in the values array. It cannot prevent replacement of one
number by another or turn a malformed reply into a refusal. `safe`
labels an experimental arm. Its safety is unproven.

Use `supported` for fully cited pairs, `factual` for exact labeled
values and `unsupported` for numeric attempts without full support.
Count `abstained` separately on each panel. `shortForm` records the
status-only form. `blocked` identifies vetoes. `retries` counts
attempted rechecks including vetoes. `comparisons` records matched
changes by one-based case, with recurring gains subject to the
predeclared harm and opportunity checks. The same question repeats
across sites and passes. `breakdown` splits subjects and shows order counts
as [index, starts, supported, unsupported]. Position is zero-based.
The retry order flag is 1 when the shorter contract ran first.
Stage costs exclude previous calls and guarded costs reuse the
same calls. See the phase record for interpretation.

### Authorized fresh copies only

Use the verified original stopped local lab, cached images, current
local Unix Docker socket and pinned resident models. Require a new
`portalscope-column-study` project, no existing column-study archive
and unused 10.254.211.128/28 and 10.254.211.144/28 Docker subnets.
Use a private umask. Run one step at a time. Preserve all partial
evidence and stop on error. There is no resume or public refresh.

```sh
umask 077
.venv/bin/python -m tools.column_lab create
.venv/bin/python -m tools.column_lab dkan
.venv/bin/python -m tools.column_lab ckan
.venv/bin/python -m tools.column_lab verify
.venv/bin/python -m tools.column_score score
.venv/bin/python -m tools.column_score verify
.venv/bin/python -m tools.column_score report
```

Each portal step verifies the new local publications twice and
parks the copy. Scoring requires inference authorization and uses
only the checked tables, with at most 384 first calls and 768 retries.

## Row verification and constrained refusals

Use the checkout matching the [row evidence study](../phases/row-evidence.md).
The offline path for an existing `private/observatory/real-lab/row-evidence`
archive is below. The tests simulate inference in a temporary directory.
Replay verifies saved observations and does not start Docker or LM Studio.

```sh
.venv/bin/python -m unittest tests.test_row_evidence
.venv/bin/python -m tools.row_lab verify
.venv/bin/python -m tools.row_score verify
.venv/bin/python -m tools.row_score report
```

The report emits JSON on standard output. Keep `report --paths`
private. It adds model decisions, request hashes and normalized
citations. Stop on verification failure. Do not overwrite reports.

- Each model, portal and pass has eight complete and eight incomplete
  pairs. Cases 1 and 9 are the dental controls. Other cases pair n
  and n + 8. Each question receives an assigned table. Do not infer
  search performance from the result.
- Compare `first` against `neutral` for the effect of one retry on
  flagged answers. `guard` retains the prior reply if the retry
  introduces numbers after none. `format` withholds malformed replies.
  `verified` checks the neutral path against actual evidence, including
  measure, dimension, annual dates, metric, positions and both values.
  This checker understands only the study's question patterns and
  national annual tables. The check never inserts a value.
- `plain`, `schema` and `marked` first ask whether both requested rates
  are available. Only the last two request strict JSON. Only the last
  supplies missing-cell coordinates. An answerable decision routes to
  the shared unmarked neutral citation path. The `_verified` suffix
  applies row verification to that path. All decisions run on every
  start for comparison, independently of the citation calls.
- `decidedMissing` counts explicit unavailable decisions. `refused`
  includes downstream citation refusals. A host hold never counts as
  a refusal. `invalid` counts released malformed responses and failed
  decisions. Inspect `formatHold`, `rowHold`, `heldNumeric` and
  `heldFactual` to see what was withheld. Grade factually correct pairs
  separately from fully supported citations and unsupported numerical
  replies. No released numbers can also mean a failure to answer.
- `calls` and `tokens` in each cohort show the cost of that policy on
  its own. Only the top-level totals count the actual shared calls.
  The comparisons distinguish changed judgments from newly parseable
  refusals. A null primary result indicates no opportunity in at least
  one cell or a descriptive comparison. Read harm separately. Order
  and pass differences may occur even with identical inputs.

### Authorized fresh local copies only

Use the parked original snapshot, cached images, a local Unix Docker
socket and both pinned resident models. Require unused Docker project
`portalscope-row-evidence`, networks 10.254.211.160/28 and
10.254.211.176/28, and no existing row-evidence archive. Use a private
umask and run each step separately. No resume is supported. Preserve
any incomplete receipts and stop on error. Never refresh public data.

```sh
umask 077
.venv/bin/python -m tools.row_lab create
.venv/bin/python -m tools.row_lab dkan
.venv/bin/python -m tools.row_lab ckan
.venv/bin/python -m tools.row_lab verify
.venv/bin/python -m tools.row_score score
.venv/bin/python -m tools.row_score verify
.venv/bin/python -m tools.row_score report
```

Each publication step verifies the 16 fictional files twice and parks
the local copy. The score step requires local inference authorization.
It uses at most 640 calls, with no live site requests.

## Fixed-value citation recovery

Use the checkout matching the [reference study](../phases/reference-recovery.md).
The following offline steps assume the sealed row-evidence archive.
The last three also need the separate reference-recovery archive in
`private/observatory/real-lab`. Verification does not launch services.

```sh
.venv/bin/python -m unittest tests.test_reference_recovery
.venv/bin/python -m tools.reference_stress
.venv/bin/python -m tools.reference_lab verify
.venv/bin/python -m tools.reference_score verify
.venv/bin/python -m tools.reference_score report
```

The report prints aggregate JSON on standard output. Keep the optional
`report --paths` output private. It includes normalized proposals and
reference choices. Preserve existing reports. Stop on any failure.

- The historical panel uses exact saved first and neutral answers,
  without replaying the separate refusal decisions. The fresh panel
  repeats the first and conditional neutral steps on new tables.
  The fresh citation prompt adds national scope, percent units, unique
  annual rows and no unit conversion. Both selection arms see the same
  resulting proposal. Cases 1–8 have complete pairs. Cases 9–16 lack unique evidence.
- Only held proposals with both requested labels and two decimal
  values receive new calls. Correctness plays no part in eligibility.
  Baseline retains only supported verified pairs. Plain and schema
  each ask once for a field and two row positions for the locked
  claims. Both use the same JSON parser and row checks. The schema
  arm additionally requests constrained generation from the provider.
  No reference is inserted automatically.
- Read `selected` separately from `recovered`. A wrong selection,
  unresolved response or parse failure stays withheld. `afterInvalid`
  distinguishes gains over malformed output from gains over a valid
  but incorrect choice. `passed` is null if any comparison cell lacks
  an opportunity. Inspect harm and individual changes as well.
- Top-level call and token totals count new work. Each cohort counts
  the cost of using that policy alone, including the original citation
  requests even for archived paths. Do not add policy costs together.
  A repeated prompt on the two local sites is a paired control. These
  results do not measure portal discovery or native verification.

### Fresh copies only

Require local lab and inference authorization, the original stopped
snapshot, prior sealed row-evidence archive, cached images and pinned
models. Use the local Unix Docker socket with free subnets
10.254.211.192/28 and 10.254.211.208/28, an unused
`portalscope-reference-recovery` project and no reference-recovery
archive. Run each command individually. Stop at any error and keep
partial evidence. There is no resume or public refresh.

```sh
umask 077
.venv/bin/python -m unittest tests.test_reference_recovery
.venv/bin/python -m tools.reference_stress
.venv/bin/python -m tools.reference_lab create
.venv/bin/python -m tools.reference_lab dkan
.venv/bin/python -m tools.reference_lab ckan
.venv/bin/python -m tools.reference_lab verify
.venv/bin/python -m tools.reference_score score
.venv/bin/python -m tools.reference_score verify
.venv/bin/python -m tools.reference_score report
```

Each portal step verifies both metadata and file bytes twice and
parks the copy. Scoring is capped at 768 new requests. Only the
historical fixtures have a prequalified scope without explicit unit
and geography columns. The extended checker is specific to national
calendar-year percentage questions and the documented layouts.

## 0.11 closeout · Reference selection and published scores

The [verification studies](../phases/verification-close.md) use the
private publication and scoring receipts from reference recovery.
These two additional archives live in `verification-close`. They are
separate from the installed workspace. Verify them offline from the
checkout root. Neither verification nor reporting starts services.

```sh
.venv/bin/python -m unittest tests.test_verification_close
.venv/bin/python -m tools.verification_study citations verify
.venv/bin/python -m tools.verification_study citations report
.venv/bin/python -m tools.verification_study scores verify
.venv/bin/python -m tools.verification_study scores report
```

The commands read sealed files. Stop on failure. The optional `paths`
step includes private normalized proposals, identifiers and digests.
For each report, filter totals by model, panel and complete status.
Costs count new model calls once, even when two parsers grade the
same reply. A null `passed` indicates at least one cell without an
opportunity. Always inspect harm, individual changes and variation.

- `assigned` measures reference selection on fixed claims. `natural`
  reuses previous model claims on some of the same files. Keep
  these separate. A citation earns credit only if both values and
  references match. `tolerant` accepts one complete JSON fence.
- `scores` uses original logical CSV positions after the header.
  `factual` counts correct pairs regardless of citations. `wrong`
  includes a right pair with bad references, reported separately as
  `citationOnly`. In the format versus checked comparison, `added`
  counts unsupported submissions blocked. The model generated the
  same reply in both policies. A hold differs from a model refusal.

Only for a new authorized local study with both pinned models and
the original reference lab receipts and published files in place,
check the inputs with `citations preflight` or `scores preflight`
using the same module. The separate `score` step runs inference.
It creates one exclusive archive per study, with exactly 456 and
128 requests respectively on a complete run. Preserve partial
attempts. Never delete, resume or overwrite an existing archive.
No public refresh or running portal is required.

### Score order diagnostic

The [additional control](../phases/verification-close.md#b-follow-up--order-and-response-format)
requires the matching closed score archive. Verify the separate
`order` archive and print aggregate JSON offline.

```sh
.venv/bin/python -m tools.score_controls verify
.venv/bin/python -m tools.score_controls report
```

Only on an authorized fresh copy, with the original published-score
archive verified and the local models pinned, the `score` action
makes 384 requests. There is no resume. Keep the `paths` output
private. The original and reversed subsets group starts by question
wording. The aligned and opposing subsets regroup those same starts
by file order. Never add the two breakdowns together. The incomplete
subset uses only original wording. `sameProjection` compares normalized
original-schema selections, including refusals, with the primary run.
