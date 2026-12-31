# PortalScope reference

**AI Agent Observatory**

Use `portalscope --help` to list the commands. The original `opendata-agent-check`
command remains an alias. PortalScope keeps the Python module, crawler and MCP
client identifiers, saved file formats, default sample seed and output directory
from earlier releases. Existing robots rules, profiles and saved runs still apply.

The full statement of what each finding means, what each check passes on, every option of `check`, and what the tool will and will not do. The short version: [README](../README.md). Why each check is there: [checks.md](checks.md).

## Headless workspace

Use `portalscope workspace --help` and `portalscope workspace COMMAND --help`.
The [installed guide](../src/opendata_agent_check/workspace/guide.md)
documents the complete workflow, input formats, budgets and status codes.
`workspace guide`, `skill` and `example` read packaged resources without
opening a store. All workspace command results use JSON. Use `--jsonl`
to stream progress. For a plain file, supply a fresh `--out` path.

| Goal | Workspace commands |
|---|---|
| Inspect grants, runs, reports and job progress | `capabilities`, `list`, `show`, `watch`, `stop` |
| Set up and launch | `scan`, `questions`, `trials`, `discover`, `repeat`, `plan`, `run`, `export` |
| Create a revision | `build`, `import`, `grade` |
| Investigate | `compare`, `compare-three`, `claims`, `guidance`, `review`, `grant-case` |
| Manage the store | `configure`, `edit`, `remove`, `report`, `saved-report`, `delete-report` |
| Keep jobs running for attached clients | `worker` |

`workspace questions --sample-seed N` and **Sampling options** in the
dashboard select a repeatable question sample. Seed 0 preserves the
historical default. Seeds 1 through 999999 affect both dataset selection
and the ranking of generated questions. The study field is `sample_seed`.
Existing plans that omit it retain their approvals. The
[transfer comparison](../phases/procurement-transfer.md) uses seed 1,
18 datasets and up to 20 questions per template on each local site.

`workspace questions --per-template N` sets the maximum admitted per
template from 1 through 20. It defaults to 5. The study field is
`per_template`. A larger limit can represent more tables from the same
sample and use more of the existing request budget. It changes neither
the sample nor the trial selection limit. See the
[annual-amendment study](../phases/annual-amendments.md) for an example.

Compact question results include `data.run.skip_reasons`. Each count
covers skipped candidates among up to 100 recorded exclusions. Multiple
candidates can refer to one table. Unrecognized reasons count as `other`.
For a full example of supplied numeric grading and paired reports see
the [procurement study](../phases/procurement.md). Its checkout-only
[view comparison](../phases/procurement-views.md) pairs business questions
across table IDs after checking the wording and numeric keys. Workspace
`compare --models` still compares the models on a single question set.

### Targeted dataset selection

A new workspace check records up to 500 validated handles returned by
the existing catalogue listing. No extra request is made to fetch titles.
In Observatory expand **Choose datasets** on the completed check and
follow the **Choose datasets** link. Search
available titles or handles and check the records you want. Choose resource
IDs under a dataset if metadata is available, or enter known IDs. Review
the ordered selection and launch. Open **Selection receipt** and use
**Name or pin run** to keep a named collection. Choose **Generate targeted
questions** to test those resources. A rerun with reuse retains the selected
resource IDs. See the [equivalent CLI workflow](../src/opendata_agent_check/workspace/guide.md#target-specific-datasets).

- A `scan` step accepts `datasets`, an ordered array of 1–20 distinct
  strings of the form `HANDLE` or `HANDLE:ID,ID` with up to three IDs.
  Supply public identifiers only. Omit `sample` or set it to the array
  length. Do not combine explicit selection with `reuse`. CLI equivalents
  are repeated `--dataset` arguments. A private export includes requested
  handles and any explicit resource IDs. It excludes the catalogue.
- A `questions` step accepts `use_selection: true` with `originRun` set
  to a finished local targeted scan ID or `@scan` following an explicit
  selection step or a targeted repeat. The option revalidates membership,
  installation, package identity, resources and bounded metadata before
  generating questions. A question file's seed governs template ranking. The saved
  workspace settings identify targeted runs. Use `--per-template` to
  adjust coverage. `view.coverage` records each selected resource even
  if the table was ineligible or the template cap excluded it.
- The private receipt includes the current list window, redacted titles
  where available, resolved IDs, resource labels and field digests.
  Partial listings are flagged. Selection requires positive membership
  in that window. A missing handle, missing or ambiguous selected ID,
  incomplete resource inventory or unreachable metadata stops the job.
  A reused CKAN slug must still resolve to the same package ID.
- `publisher-metadata/1` compares the adapter's bounded, redacted,
  NFC-normalized title, description, licence and sorted resource records
  (ID, title, format and media type). Leading and trailing whitespace
  are ignored. A timestamp-only change is counted separately. Changes
  beyond bounds, masked values, source URLs, schema and rows may be
  invisible. Text is bounded before Unicode normalization. Equivalent
  encodings near a cutoff may produce different excerpts. Treat a detected
  difference as a reason to inspect the source. CKAN prefers the licence ID
  when present. A matching fingerprint does not establish unchanged data
  or portal-wide coverage.
  Compare two completed targeted checks on the same installation with
  the same ordered identities and selection for `delta.metadata`. Portable
  reports show counts only. Keep workspace records private.

### Independent source choice

On a completed targeted check choose **Test source choice**. Select one
resource as the hidden target. Include at least one plausible rival, such
as the previous year's table. Ask a question for which the total number
of rows in the target table is the correct answer. The operator verifies
the business meaning, ambiguity and absence of hints. PortalScope checks
the count. See the [CLI walkthrough](../src/opendata_agent_check/workspace/guide.md#test-independent-source-choice).

The source-choice protocols admit 2–8 tables from two or more datasets.
All must pass the existing bounded reader and the scan's identity and
metadata checks. Each candidate must have distinct visible metadata.
Review rejected labels for links, hidden characters or identifiers.
A numeric mention equal to a candidate count can block even a legitimate
question. Short IDs can also match ordinary words. Preflight reads are
sequential and do not establish an atomic snapshot.

1. A model starts with the site URL, business question and action rules.
   `CATALOGUE` requests numbered cards containing the bounded
   public dataset and table titles and a description excerpt. Card order
   is independent of the target. There is no general browser or URL tool.
2. A single `{"read":N}` reveals the verified count for that card.
   `{"rows":N}` answers. Both require an unsigned integer and no other
   properties. An early answer or a bare integer can earn factual credit.
   Support requires a correct choice, target count delivery, the right
   number and the specified format. Delivery cannot establish reasoning.
3. The local model has three requests, 60 seconds per request, 180 seconds
   for the model phase and 2,048 tokens per reply. There are no retries.
   A failed request is ungraded. The first-card control needs no model.
4. Private workspace results retain the cards, counts, target, order seed
   and fingerprints. Integrity checks detect accidental edits. The local
   model name cannot establish immutable weights. Comparison requires
   the same selection, question, protocol, registered name, request settings,
   and table snapshots. Order changes are flagged separately. Unmatched observations remain
   inspectable. Neither one pair nor this control estimates publisher impact.

### Repeated title comparisons

The default shuffle remains `source-choice/1`. A positive `--rotation`
selects `source-choice/2` and makes that one-based card the first in a
cyclic order. The model request specifies temperature zero and seed 41.
Servers may ignore these settings. Both versions use the same grading
and request limits. A rotated group uses each starting position once
in each of four blocks per pool. This balances positions, not all orders.

Use [the operator guide](../src/opendata_agent_check/workspace/guide.md#compare-repeated-title-edits)
to prepare a private `portalscope/impact/1` file. The `impact` command
and Publisher decision page read saved evidence offline. A group pairs
A1 with B1 and restored A2 with B2 at the same positions, alongside
a disjoint unchanged pool. Only declared title substitutions are allowed
in recorded fields. Missing or mismatched evidence blocks a decision.
Inspect `data.assessment.groups` for issues, counts by block, positions
gained or lost and recorded request and token usage. Partial usage can
be incomplete. The reported threshold is exclusive. See the
[decision rule and local results](../phases/repeated-source.md).

A manifest describes operator-selected cohorts. It cannot establish
complete enrolment, model identity beyond the saved configuration or
causal attribution. The local experiment has a separate schedule audit.
Saved reports omit the literal edit, private IDs and URLs. Keep the
manifest private and document any publishable wording separately.

The [catalogue qualification tools](catalogue-access.md) separately
test text, functions and assisted access on fixed synthetic inputs.
They do not change the workspace's source tests or historical grades.

The [eight-dataset comparison](catalogue-eight.md) reads both local
portals to derive eight in-memory views, then compares two read
methods in a matched randomized study.

### Procurement trials

For [independent operation discovery](../phases/procurement-discovery.md),
run `python -m tools.run_procurement_discovery` from the checkout with
`PYTHONPATH=src:.` for a read-only preview on both registered local sites.
Add `--run-local-models` for the 504-trial study. Export the complete
matrix offline with `python -m tools.procurement_discovery_results`.
The model gets a portal URL, a question and a read tool. The researcher
registers the synthetic fixtures and verifies the answer keys separately.
The projected catalogue, optional operation links and verified calculations
are provided by PortalScope. This checkout experiment leaves the installed
grant Discovery workflow unchanged.

The [native publication study](../phases/procurement-native.md) adds
a fourth condition and records both initial and final grades. Preview
with `python -m tools.run_native_procurement` and add
`--run-local-models` for the registered local matrix. Export with
`python -m tools.native_procurement_results`. The separate
`tools.publish_procurement --local dkan` or `--local ckan` module
checks metadata by default. Only its explicit `--action publish` and
`--action restore` modes write local synthetic metadata. The profile
declares PortalScope operations. Execution still runs in the reader.

The [receipt and payment study](../phases/procurement-receipts.md)
uses that same publication. From the checkout preview with
`python -m tools.run_procurement_receipts` and
`python -m tools.run_payment_discovery`. Add `--run-local-models` to
each to run the respective 384 and 128 local conversations. Then
`python -m tools.procurement_receipt_results` verifies both matrices
offline and exports the comparison. The extra payment operations are
supplied by PortalScope. Neither command writes to a portal.

The [grouped-answer comparison](../phases/grouped-payments.md) adds
Alder and Linden and separately scores counts, JSON compliance and
evidence. Preview with `python -m tools.run_grouped_payments`, add
`--run-local-models` for 256 local conversations and export offline
with `python -m tools.grouped_payment_results`. Only eligible grouped
submissions can receive a second request. It has no tools.

The [catalogue experiment](../phases/catalogue-payments.md) crosses
verified dataset summaries with a repeated format instruction.
`portalscope workspace payments` reads bundled measurements. Optional
filters include `--model gemma|oss`, `--site dkan|ckan`,
`--ledger birch|willow|alder|linden` and `--matched` for cases graded
in all four conditions. The command supports attachment, JSON output
and `--out`. It never starts a model. From the checkout, preview with
`python -m tools.run_catalogue_payments`, add `--run-local-models` to
run or resume and export with `python -m tools.catalogue_payment_results`.
Ordinary grouped agent results expose `run.grouped` through `show`,
including compact output. Unmeasured discovery and retry values are null.

The [four-way study](../phases/procurement-scopes.md) separates API guidance
from business rules. Use **Explain procurement scopes** in Agent tests or
`--scope-guide` in `workspace trials`. The study field is `scope_guide: true`.
Preview bounds and the recorded task section identify `procurement-scopes-v2`.
The rules describe each scope on the assigned table. The model chooses the
scope independently. The guide alone adds a setup verification read per
table and appends the rules to fetch. With `--aggregates` the same rules
appear in the operation description and the setup read is shared. With
neither flag, fetch has its usual description. With only `--aggregates`,
the original description remains available. Model comparisons require
matching guide and operation settings.

For the [glossary comparison](../phases/procurement-glossaries.md),
choose **Brief glossary** under **Explain procurement scopes**, or use
`--brief-scope-guide` alone. This selects `scope_guide: "brief"` with
`procurement-scopes-brief-v1` in preview bounds and recorded tasks.
This variant is fetch-only. Selecting it disables aggregate operations
and clears consent. Use the original `--scope-guide` for the full rules.
Both variants require registered local procurement questions.

On the two registered synthetic procurement fixtures, use
`workspace trials SOURCE --aggregates` with a local model and only
supplied numeric question IDs listed under `procurementIds` in
`workspace show SOURCE`. Check `bounds[].aggregate_tools` in the preview
for `procurement-v1`. The model can still use fetch. Each verified count
or signed sum uses one full, independently checked local table read,
plus one setup read per distinct table. Operations are computed by
PortalScope. See the [scope rules and comparison protocol](../phases/verified-procurement.md).
The workspace journey records `calculation` (scope, operation, sorted
synthetic IDs, result), `shown` and, for a submitted answer against a
delivered result, `answerAgrees`. A match does not certify that the
chosen scope answers the question. The existing grant menu and manual
evidence options use separate selections.

The default foreground command takes the same exclusive lease as the
browser server. To share the store, launch `workspace worker` or opt in
with `serve --attach-cli`. Use a short private path. The owner checks local
peer credentials and the store identity. Any process running as that user
can use this service, including for private inspection. Register local
origins, certificates, imports and model IDs at owner launch. Clients use
`--attach`. Removal commands require exclusive access. A terminal
assessment records its source and time and never changes human reviews.
An exported setup is inert. A preview digest detects changes and records
the operator's choice when passed back. It does not authenticate a person.

## Live payment discovery

Use **Discovery → Payments & inspections** or the equivalent workspace operation
`procurement`. This study requires the two small local model registrations
or a selected subset and the corresponding local synthetic inventory.
It does not seed the sites. In the prepared checkout, start the owner
in one terminal and run the preview in another from the same checkout.

```sh
sh tools/serve_discovery.sh --workspace "$HOME/.portalscope/payments" --attach-cli
```

```sh
payment_workspace() {
  PYTHONPATH=src .venv/bin/python -m opendata_agent_check workspace \
    --workspace "$HOME/.portalscope/payments" --attach "$@"
}
payment_workspace procurement --model gemma --model oss --site dkan --site ckan \
  --rounds 4 --workers 4 --dry-run
```

Review the two local recipients and targets. With approval, replace
`--dry-run` with `--consent DIGEST --detach` using the returned approval
digest. Inspect `watch ID --jsonl`, `payments --id ID --matched` or
`report ID --save --format html --out report.html` with the same function.
Use `stop ID` to end a job and `repeat ID --dry-run` for a fresh comparison.
The standalone CLI accepts the same study with explicit grants on each
launch. A saved run can be read without the grants.

Repeat `--model gemma|oss` and `--site dkan|ckan` to select participants.
Choose ledgers within one inventory. The default group is
`--ledger birch|willow|alder|linden`. The second group accepts
`--ledger ash|elm|oak|spruce`. Repeat the option for each ledger.
Choose `--catalogue links|titles|concise|summaries` (all by default).
Omitting `--timing` selects both `original` and `late`. Use `continue`
or `recover` by itself or pair either one with `late`. Use `combined`
alone or with `continue`. Rounds and workers each
default to one and accept 1–4. One model runs at a time. A trial allows
360 seconds, 120 seconds per request, a 100,000-token reservation budget,
4,096 tokens per response, 12 turns and 8 tool calls. The last request can
exceed its reservation. PortalScope records the reported usage. It verifies
the 20 resources before sending any questions. It calculates from verified
rows. The late note accompanies the first grouped calculation, including
a calculation on a different ledger. A format retry cannot use tools.

`payments --id ID` uses the saved study filters described above. Matched
cases require first and final grades for every selected condition on the
same model, site, ledger and round. Baseline comparisons pair individual
graded trials with the same condition and case. A correct JSON reply can
lack supporting evidence. Check `supported`, `unsupported`, `exposed`
and `failures` alongside the scores. `deliveryPairs` compares original
with late within the chosen cohort when PortalScope sent the intended
calculation in both graded trials. It also holds catalogue detail fixed.
A written request counts as sent even if the model later times out. Unsupported counts valid final
objects without the intended grouped result or source rows. No model text
or submitted numbers are saved. The [experiment log](../phases/live-procurement.md)
describes the controls and limitations.

### Reading the operation path

The [concise study](../phases/concise-payments.md) adds a catalogue-only
description of the event and the unit of each row to the same 20 titles.
PortalScope supplies this text from a fixed mapping. Dataset pages, menus
and calculations stay unchanged. Four catalogues crossed with two
timings give eight trials per model, site, ledger and round. A plan that
omits the catalogue group includes the new option. Explicitly choose
`links`, `titles` and `summaries` to reproduce the earlier matrix.

Use **Operation selection** to see all selected timings combined, then
inspect each condition. In `payments --id ID`, read `catalogues` for the
combined counts, `conditions` for individual treatments, and `trials` for
each ordered path. The same model, site, ledger and matched filters apply.
Each group has an `operations` summary. The fields count trials once.

- `offered` requires the exact half-year link for the requested ledger
  in a dataset page sent to the provider. `selected` requires the model
  to ask for that link in a later reply. Compute selection rate as
  selected divided by offered. Zero offers leaves that rate undefined.
- `dispatched` counts calls the reader started, even if verification
  failed. A prior call or a limit may block dispatch. The trial's
  `steps` show tool calls the solver processed, including refusals.
  `firstChoice` counts the first dispatched calculation by category.
- `delivered` on the parent group counts target results sent.
  `operations.evidence` also includes sent rows for a qualifying dataset.
  Divide it by starts for the evidence rate. `gaps` splits undelivered
  trials into missed datasets, missing links, skipped links, blocked
  dispatch and unsent results. Missing categories have count zero.

### Testing neutral continuation

Select **Unfamiliar ledgers** and **Test neutral continuation** in
Discovery. Keep both conditions checked for the paired comparison.
The equivalent preview on the prepared workspace is

```sh
payment_workspace procurement --model gemma --model oss --site dkan --site ckan \
  --ledger ash --ledger elm --ledger oak --ledger spruce \
  --timing late --timing continue --rounds 4 --workers 4 --dry-run
```

The second inventory exchanges eight raw and payment datasets while
retaining twelve distractors. Both conditions receive identical initial
instructions and the late note. An agent that submits an answer after
seeing the catalogue or a dataset, before any accepted request for rows or
a calculation, qualifies for one additional message with tools enabled.
Refused calls do not disqualify a stop. The message gives no clue about the grade or next step. The usual
request, turn, tool, time and token limits still apply. A provider
failure cannot trigger the message. The separate tool-free format
retry still requires a grouped result.

In `payments --id ID`, a trial’s `stop` holds its early grade, turn,
measured tokens so far, and whether a continuation was attempted and
sent. It is null without such an answer. `first` is the grade before
any format retry, after any continuation. `final` includes the retry.
`continuation.neutral.stages` splits follow-ups by the furthest
page reached. Use `after.evidence` and `newlyCorrect` to count outcomes
after a sent message. `blockedCorrect` counts initially correct answers
before an attempted but unsent message. `additionalTokens` includes subsequent tool use and
format recovery. The comparison uses independent conversations.
`continuation.pairs` requires both records for the model, portal, ledger,
round and catalogue. The default includes errors. `selection` counts
gains and losses only across `bothOffered` pairs. `--matched` first limits
the study to complete graded cases across all selected conditions.
See the [trial log](../phases/continuation-payments.md) for limitations.

### Tool-name recovery

For the same sites, models, ledgers and rounds, replace the timing options
in the neutral comparison with `--timing late --timing recover`. Preview
again before authorizing. In Discovery, choose **Test tool-name recovery**.
Each pair uses the same late JSON note in separate conversations. Both
allow the existing tool-free format correction. Neither prompts the agent
after an early answer.

A single invalid nonempty tool name can trigger one reminder. The reply
must pass identity, structure, finish, identifier, argument decoding and
credential checks. An empty name, multiple calls, a valid but unknown
tool name or a tool-free retry cannot trigger it. PortalScope discards
the entire rejected reply. It sends a fixed message with the original
history and definitions, using the same budgets. A new call must still
pass the reader's schema and link checks. Ordinary tool use can continue.

Use **All starts**. Under **Show**, choose **Reminder attempted** to
inspect rejected requests across conditions. The `recovery` summary in
`payments --id ID` and `show ID --compact` includes these measurements.

- `control` and `treatment` count all starts in each arm. `invalid` counts
  trials with a name failure before a reminder or format retry, including
  ineligible name errors. `terminalNames` counts trials ending on a name
  failure. A repeated error can count in both.
- `beforeCorrect` counts correct JSON in the treatment without a reminder.
  `after` covers trials with a written reminder, including failures.
  `supported` requires correct JSON and delivered evidence. `newSelection`
  and `newEvidence` exclude steps already reached on the rejected request.
  `viaFormat` counts successes that used the separate format retry.
- `pairs` matches model, site, ledger, round and catalogue. Gains and
  losses compare independent starts. `--matched` removes cases with any
  incomplete trial and can hide the failures this experiment measures.
- A treatment trial's `recovery` is null or records the original rejection,
  request number, reminder reservation and delivery, measured and estimated
  cost through rejection and the format retry estimate. `extraRequests`,
  `extraTokens` and `extraEstimated` cover the rest of those conversations,
  including format retries. `first` is the answer before format correction.
  The [study notes](../phases/payment-tool-recovery.md) explain the limits.

### Combining the two follow-ups

Use **Add recovery to neutral continuation** or preview a paired run
with the same registered local models and targets.

```sh
portalscope workspace --workspace "$WORKSPACE" --attach procurement \
  --model gemma --model oss --site dkan --site ckan \
  --ledger ash --ledger elm --ledger oak --ledger spruce \
  --timing continue --timing combined --rounds 4 --workers 4 --dry-run
```

The preview covers 512 starts, 256 in each condition. Follow the same
consent procedure as for other live payments. Both conditions send the
same late JSON note and can continue once after an early answer. Only
`combined` can request a fresh call after a rejected name. Either
follow-up may come first. Each consumes the existing request, token
and time allowances. A separate format correction remains tool-free.

Use `payments --id ID` or `show ID --compact`. The `recovery` comparison
now pairs continuation alone with the combined policy at fixed model,
portal, ledger, round and catalogue. In `recovery.sequence`, `control`
and `treatment` each describe their own recorded starts.

- `early` counts qualifying early replies, `continued` counts written
  continuations, `blocked` counts unsent attempts and `blockedCorrect`
  identifies any correct answers before those blocked attempts.
  `gained` and `lost` compare early and final JSON correctness only
  after written continuations. `reached` counts subsequent evidence.
- `order` partitions trials by messages actually sent. The keys are
  `none`, `stop`, `recovery`, `stop-recovery` and `recovery-stop`.
  Missing keys count as zero. A trial with both messages can appear
  in both outcome summaries. Use **Both messages sent** and **Lost a
  correct early answer** under **Show** to inspect the paths.
- `total` counts each request after the first follow-up once. `costs`
  assigns it to the latest message, with a separate bucket for subsequent
  tool-free format retries. `recovery.extraTokens` and related fields
  already overlap these totals. Do not sum them. Trial `charges` records
  each reservation, delivery and measured or estimated charge. An
  unwritten last request costs zero.
- `--matched` excludes incomplete cases. Use all starts to include
  terminal rejections. Interpret independent arm differences alongside
  the number of within-conversation conversions. See the
  [combined study](../phases/combined-payments.md).

### Diagnosing reply failures

Use **All starts** in Discovery and choose **Malformed replies** or
**Refused calls** under **Show** to inspect every condition within the
current model, portal and ledger filters. Choose a condition again to
return to that condition. The matched filter removes incomplete cases.
A missing measurement on an older run is different from a zero count.

`payments --id ID` returns `diagnostics` for the active sample, each
catalogue and each condition. The compact run summary covers all starts.
The `failures` breakdown covers terminal malformed replies. It distinguishes
unreadable or ambiguous envelopes, malformed message structure, provider
validation, unsupported finish reasons, tool finishes with no calls
(with or without nonblank text), and calls during tool-free retries.
The `phases` counts use the last intervention actually sent, with format
retry taking precedence over continuation or tool-name recovery. Identity mismatches remain
a separate model error. These codes describe the observed response.
They do not establish whether the model or serving software caused it.

A refused call is a recoverable event. `refusedCalls` counts events,
`refusedTrials` counts affected starts and `correctAfterRefusal` counts
those that ended with correct JSON. Trial `refusals` align in order
with refused steps. Codes distinguish unknown tools, unusable argument
objects, schema errors and unavailable links. A trial can contain a
refusal and later end with a malformed reply. The terminal `fault` is
null unless the final reason is malformed. `diagnosticLabels` provides
the display text. No reply, tool parameters or provider error text are
stored. See the [diagnostic study](../phases/payment-diagnostics.md).

Live payment and inspection studies use `payment-discovery/9`. This adds
the coordinated title and summary profile. Version 8 added
inspection years and documentation delivery records. Version 7 added verified
publisher profiles and preserved unresolved trial assignments
for partial runs. Version 6 added the combined
policy and per-request accounting to continuation and combined trials.
Version 5 introduced optional tool-name recovery. The initial version 4
study grouped provider validation failures together. Version 4.1
distinguishes invalid content type or size, excessive call counts, invalid
call identifiers, empty or invalid tool names, and invalid argument
values. The generic label covers remaining validation failures.
The report appendix lists each affected trial once. Version 3 retains
early-stop measurements without these diagnostics. Version 2 retains
operation measurements and version 1 retains answer and delivery
measurements. Versions 1 and 2 have no early-stop measurements.

### Independent discovery and native metadata

For live payment studies, use the **First pass** panel or the `readiness`
object in `payments --id ID` and `show ID --compact`. It includes every
recorded start, with unresolved batch assignments counted as unknown in
versions 7 through 9. Condition rows use settled trials. Select **Matched only** to
exclude any case missing a grade in a selected condition. This can hide
failures. Compare the all-start results first.

- `evidence` counts target rows or half-year counts sent before any neutral
  continuation, tool-name reminder or format retry. A selected link alone
  is insufficient. The first pass retains the configured tools and any
  late note. This measures discovery within PortalScope's reader.
- `facts`, `wrong` and `unknown` distinguish verified counts, contradictions
  and missing or ungradable answers. `compliant` checks the JSON contract
  independently. `supportedFacts` requires evidence. `supported` requires
  evidence, correct counts and valid JSON on the first pass.
- `final` counts supported successes at the end. `assisted` counts those
  reached with help. `routes` partitions final successes into direct,
  format only, continuation, reminder or both messages. The last three
  may also include format correction. `observations` follows trial order.
  The original `first` field still means before a tool-free format retry.

**Compare publisher changes.** Choose **Unfamiliar ledgers → Study
condition** in Payments & inspections. Select the baseline or a single registered
profile. The workspace only reads. Each study checks all 20 public
datasets and their contents, uses the verified native titles and
descriptions in the catalogue and verifies dataset metadata again on
access. A mismatch stops the study. The question, link order, calculation
menu and follow-ups stay fixed.

```sh
portalscope workspace --workspace "$WORKSPACE" --attach procurement \
  --model gemma --model oss --site dkan --site ckan \
  --ledger ash --ledger elm --ledger oak --ledger spruce \
  --catalogue published --timing combined --rounds 4 --workers 4 --dry-run
```

Check the preview, then use the authorized consent procedure above.
The alternatives to `published` are `specific` (titles), `coverage`
(description of scope and unit), `reference` (documentation of the
PortalScope calculation in the description), `bundle` (all three),
`optimized` (specific titles plus short summaries, without a calculation note)
and `named` (insert the ledger name into four repeated descriptions).
These are experiments. The profile names make no claim about performance.
Only the eight synthetic records in this inventory vary. These are
separate runs. Use `compare BEFORE AFTER --compact` or
`report AFTER --baseline BEFORE --save` to match the model, portal,
ledger and round across profiles. `delta.readiness` includes errors
and breaks down gains and losses by model and portal. The older graded
delta excludes incomplete trials and checks correct JSON alone.

### Publisher optimization

Open **Publisher fixes** on a completed check or run
`portalscope workspace --workspace "$WORKSPACE" optimize RUN_ID`.
For DKAN and CKAN checks, inspect the failed checks and their affected
items. Access comes before catalogue and field edits. Refused and
untested items are excluded from failure counts. Scans cannot measure
model performance. Repeat with `scan URL --baseline RUN_ID --reuse`
and compare the same sample after editing.

New scans also review missing titles and repeated titles or descriptions
in readable records. The `catalogue.description` pass/fail status still
measures presence. Review flags compare case-folded adapter text
(bounded to 200 characters for titles and 2,000 for descriptions).
Truncation and shared boilerplate can create matches. Confirm in the
source. Flags include all members of a repeated group. The returned
item numbers are one-based positions in that check. Confirm the edited
datasets are in the sample before using a repeat check to assess the edit.
Earlier scans
without `publisher_sample` have no such observations. Reports include
controlled suggestions and counts. Dataset text stays out of the report.

For the registered local samples, run `published` or `inspections`
with the combined policy. Open the resulting study to review files
ranked by missed evidence, then by unsupported answers after evidence.
Proposals show the complete publication, even when testing fewer files.
Review both the ledger and its payment view on both sites. A description
maps to DKAN `description` or CKAN `notes`. These are predefined edits
to known synthetic records. A finished baseline can propose a change even
when it has no misses. A proposal is a hypothesis.

| Baseline | Candidate | Fields changed |
|---|---|---|
| `published` | `specific` | Eight titles |
| `published` | `named` | Four ledger descriptions, titles and payment views unchanged |
| `published` | `optimized` | Eight titles and eight descriptions |
| `specific` | `optimized` | Eight descriptions with titles held fixed |
| `inspections` | `descriptive` | Three inspection titles |

Choose **Set up matched retest** or export the selected step. Use the
same configured workspace with its portal and model grants. For example,
on an attached local workspace with a finished `published` baseline, use

```sh
portalscope workspace --workspace "$WORKSPACE" --attach optimize "$BEFORE"
portalscope workspace --workspace "$WORKSPACE" --attach optimize "$BEFORE" \
  --candidate specific --out candidate.json
portalscope workspace --workspace "$WORKSPACE" --attach plan candidate.json
```

Check the plan, recipients and bounds. Export and preview never change
the portal or call a model. Only an authorized local operator should
hold the chosen profile on both disposable sites using the fixture
maintenance procedure below. Restore any preceding profile first.
After authorization, run the study with the reviewed digest.

```sh
portalscope workspace --workspace "$WORKSPACE" --attach run candidate.json \
  --approve "$DIGEST" --consent "$DIGEST"
portalscope workspace --workspace "$WORKSPACE" --attach compare "$BEFORE" "$AFTER" --compact
portalscope workspace --workspace "$WORKSPACE" --attach report "$AFTER" --baseline "$BEFORE" --save
```

Restore after completion. `show` includes `run.publisher` and `compare`
adds `delta.publisher` for supported studies. A matched verdict requires
a registered contrast, completed current-protocol runs, identical ordered
model, site and file selections, rounds, workers and timing, and every
planned start. A descriptive overlap can still appear on other comparisons.
Higher and lower indicate the direction of observed count changes in
independent evidence, supported first answers and supported final answers.
Mixed means both directions occurred. Inspect individual model and site
counts for regressions. These labels carry no statistical confidence claim.

### Inspection titles and documentation placement

Under **Discovery → Payments & inspections**, choose one inventory and
study condition per run. Both use the combined policy. In the CLI, keep
the model, site, timing, worker and round flags from the previous example.

**Facility inspections · title test** uses three public synthetic files
within the 19-entry sample catalogue. For example, preview the original
titles with the following command.

```sh
portalscope workspace --workspace "$WORKSPACE" --attach procurement \
  --model gemma --model oss --site dkan --site ckan \
  --ledger 2023 --ledger 2024 --ledger 2025 \
  --catalogue inspections --timing combined --rounds 4 --workers 4 --dry-run
```

Repeat with `descriptive` while that title profile is published.
The originals already name the subject. The longer titles identify the
visit, date and result categories. The agent counts exact Fail visits
in January–June and July–December of each file year by inspection date.
The reader verifies every page against the seeded files, offers compact
date and result rows and three calculations for each inspection file.
The other 16 entries offer metadata only. These are calendar halves,
independent of the fiscal-year label in the native metadata.

**Payments · documentation placement** uses `ash`, `elm`, `oak` and
`spruce` as in the previous payment example. Hold the native `reference`
profile throughout. Supply one of the following values to `--catalogue`.
PortalScope controls where the verified note appears in the reader.

| Value | What reaches the agent |
|---|---|
| `silent` | Original text with the calculation note removed |
| `listing` | Calculation note in the catalogue only |
| `detail` | Calculation note in the opened dataset description only |
| `beside` | Same note beside the calculations in the opened dataset |
| `length` | Neutral catalogue text matched by character count |
| `twice` | Calculation note in both catalogue and dataset description |

The dataset and menu share one response. Moving the note changes its
position and context, without an extra call. No new portal API is installed.
The neutral text can tokenize differently. In `payments --id ID`, `placement`
counts trials sent each note before assistance, including openings of
other study ledgers. Counts can overlap. They establish delivery only.
Use `readiness` over all starts for the outcome and compare within each
inventory and study family. Version 8 saves the delivery location on
sent steps. Previous studies remain readable.

**Local fixture maintenance.** Only an authorized operator of the two
disposable development sites should change publication. From the checkout
with its virtual environment active, use `python -m tools.publisher_profiles
specific` for a read-only check. Add `--action hold` to publish the
registered change to both sites while a separate terminal or browser runs
a study. Wait for completion, then press Return and verify the restoration
message. The tool checks the local Docker projects, exact identities,
ownership, current metadata, same-resource pins and rows. It refuses
unexpected starting values. If the host exits during a test, first verify
that no study or publisher is active, then use the same profile with
`--action restore`. Investigate any unexpected state before continuing.
Restoration resets the dataset text. Native revision history and update
times can persist. Never point this helper at production sites.

## Live workspace

`portalscope serve` starts a private local application on macOS or Linux.
Keep the terminal open. Enter its latest one-time code at the printed
loopback address. Each successful sign-in prints the next code. The tab's
session lasts one hour and survives reload. Up to eight sessions are kept.
An expired session can reconnect while the worker keeps running. Closing a
tab does not stop the job. Ctrl+C stops the server and asks the worker to
finish its current request. The offline `observe` and `trace` files still
work independently and cannot launch checks.

| Option | Effect |
|---|---|
| `--workspace DIR` | Store records and private CLI outputs under this directory. Default `~/.portalscope/runs`. Use a dedicated directory owned by your account with mode 700. Only one server can hold it. |
| `--port N` | Choose a loopback port. By default the OS selects a free port. |
| `--local ORIGIN[=IP]` | Repeat for each private portal. Register an IP literal, localhost (pinned to 127.0.0.1), or a hostname pinned to one private IP. The grant is limited to that scheme, host and port. |
| `--ca-file PEM` | Additional certificate authority bundle for registered local origins only. Use the system trust store for public sites. |
| `--agent-model NAME` | Repeat to offer named models on the local OpenAI-compatible server at `http://127.0.0.1:1234/v1`. Use public model IDs. No credentials are loaded or sent. |
| `--import-check DIR` | Repeat to register a read-only CLI check for this session. Reads a regular, non-symlink `results.json` of schema 0.5 for layers 1–4 only. Original logs remain in the source directory. |
| `--import-discovery DIR` | Register a saved synthetic grant study read-only. Only the server operator chooses the directory. |

### Test a local development site

With the [DKAN fixture](local-dkan.md) running, pin the local name and
trust the development certificate authority.

```bash
portalscope serve --local https://oac-dkan.ddev.site=127.0.0.1 --ca-file "$(mkcert -CAROOT)/rootCA.pem"
```

For the [CKAN fixture](local-ckan.md), use the certificate loaded by its proxy.
Adjust the path if you named the certificate differently.

```bash
portalscope serve --local https://localhost:8443 --ca-file ../oac-ckan/ckan-san.crt
```

A single server can accept both grants and a PEM bundle containing both
authorities. Register only dedicated development portals you control.
The workspace port and local model ports 1234 and 11434 are reserved.
Do not register other services. Include a portal's base path in the URL
field in the browser. Typing and previewing send no requests to the portal.
Only the selected origin is allowed, including on redirects. Public targets
use HTTPS and the fetcher's public address checks on every connection.
Queries, fragments and credentials are rejected in the starting address.
Use ASCII hostnames, including Punycode for internationalized names, so the
browser and the worker address the same site.

### Run and compare

One worker runs at a time. Choose 1–20 datasets, 1–200 requests and a
minimum interval of 0–30 whole seconds. Defaults are 5, 60 and 1.
Non-loopback requests are at least one second apart. Robots rules, refusals,
timeouts and the request budget still apply. Requests used are a cost count,
not percent complete. The browser polls for changed snapshots. **Activity**
keeps the last 300 events and the request view keeps up to 1,200 entries.
The worker records cleaned evidence even with no browser connected.

**Stop run** cancels further work at a safe boundary. A request already
under way can finish. Stopped, failed and interrupted runs retain partial
evidence and cannot serve as baselines. Restarting the workspace never
resends a request. Each finished check has a private subdirectory named by
its full ID with the usual `report.md`, `results.json` and `requests.jsonl`.
Use the ID in **Run configuration and limits**. A changed or missing results
file disables reuse on restart.

**Rerun** creates an editable copy. Reuse requires a matching target,
platform and detected installation path. **Compare** can open different
targets side by side without assigning a change verdict. During a run,
pending findings stay outside the change counts. Completed comparisons
use the same Python comparison rules as the CLI, with an extra requirement
for a matching, unmasked target before showing a paired verdict.
Identical coverage can still leave both checks incomplete.

### Multi-model discovery

**Discovery** runs the [independent API study](#independent-api-discovery)
on the six registered synthetic tables. **Agent tests** remains the path
for generated and custom questions on other sites. For local model runs,
enable the OpenAI-compatible server on loopback port 1234 and make the
selected models available under their exact IDs. PortalScope uses the
operator's model list. It does not install, load or unload models itself.

The checkout launcher `sh tools/serve_discovery.sh` registers the original
five identifiers, both local fixtures and the private development CA
when present. It also registers the earlier study when the directory
exists. Pass `--workspace ~/.portalscope/discovery` if another server
already owns the default directory. To choose your own models and grant
only specified capabilities, use the installed CLI. For example, from
the checkout root with both benchmark portals configured, run

```sh
portalscope serve --local https://oac-dkan.ddev.site=127.0.0.1 \
  --local https://localhost:8443=127.0.0.1 \
  --ca-file private/observatory/live-sites/local-ca.pem \
  --agent-model google/gemma-4-e2b --agent-model openai/gpt-oss-20b
```

1. Open **Discovery → New comparison**. Select one to five models, DKAN
   or CKAN or both, one to six grant scenarios and at least one access
   method. The preview counts one trial per combination. To reproduce
   the main 180-trial schedule, select all five models, both portals, all
   six scenarios and Native, Guided and Optimized. Use four workers and
   a 120-second call limit with 4,096 tokens per reply. Next link is a separate guided follow-up.
2. Choose one to four concurrent trials and a model call limit of 60,
   120 or 240 seconds. Set **Response token limit** to a whole number
   between 256 and 16,384. Each model request, including a revision, uses
   that maximum. New setups and historical runs without a recorded value
   use 4,096. A larger limit reserves more of the trial budget before each
   request. It does not extend the deadline or the model context window.
   A trial has six minutes including portal admission,
   eight tool calls, twelve turns, 100,000 budgeted tokens and at most one
   answer revision. Models run in separate batches. Confirm the data
   transfer for each launch. A portal grant must match the registered
   origin and point to 127.0.0.1. The source rows, table and field note
   must pass verification. The browser cannot supply an arbitrary endpoint.
3. Watch live turns, refusals and evidence as results arrive. **Stop run**
   stops scheduling new trials and lets outstanding requests settle. A
   provider outage or fixture failure can also leave a partial comparison.
   Settled trials stay available. A timeout counts as a recorded result.
4. Switch the matrix metric to inspect discovery, delivery, answer checks,
   mean duration, token totals including estimates, or request counts.
   **Length stops** counts provider replies cut short for length. This
   signal alone cannot distinguish the configured reply limit from a
   context-window limit. **Timeouts** counts call and trial deadlines.
   The inspector shows the requested maximum per reply separately from
   usage summed across requests. The grader still evaluates up to 12,000
   redacted characters of a final submission.
   Filter by platform or case. Select a cell, filter outcomes and select
   a trial to inspect its delivered pages, summary, reference values and
   failure reason. Only agent-initiated GETs count toward portal requests.
   Setup checks are excluded. Each ratio uses the recorded trials in view.
5. Use **Repeat setup** or **Repeat this trial** to create a fresh run.
   Both actions copy the limits. A finished source is preselected as the
   baseline. For a controlled comparison, change only the response limit
   and verify the baseline settings under **Compare against**. The report
   lists both allowances and deadlines. Matches use model,
   platform, case and method. For a Next link-only run against a baseline
   with Guided and no Next link, the comparison explicitly pairs those
   two conditions. The report covers the complete recorded selection
   regardless of screen filters. Preview, save, download HTML or Markdown,
   or print the HTML. Unknown model identifiers become numbered labels
   in reports. Saved local discovery runs contain delivery steps and
   checks, with no answer text or proposed URLs.

#### Explore a saved study offline

```sh
portalscope serve --import-discovery private/observatory/native-grants-v1
```

Open **Discovery** and switch **Experiment** to inspect each group. The
main 180 trials, the 60 next-page trials and the 12 serial Qwen trials
are separate read-only comparisons. Each included model directory must
have its complete numbered schedule. Loading checks identities, coverage,
scores and file types. The workspace displays a restricted projection.
The original private files stay in place. There is no need for a running
model or portal to inspect them. The operator must trust the source
directory. Validation does not authenticate who produced the records.

### Live agent tests

1. From **Runs** select **Agent tests**, or follow **Test with an agent**
   from a finished check or finding. Choose a portal. The finding provides
   context only. Fetching a known API path can bypass home page discovery.
2. Reuse a saved question set or select **Generate questions**. Generation
   is a distinct portal job, with 1–20 datasets and up to 200 requests
   (defaults 5 and 120). It reads tables to establish answers using the
   shared question generator. The workspace adds five calculation types
   to the CLI defaults. Review the sampled datasets, prompts, fields and
   category labels. The generator selects up to five questions of each type.
   Use [Add question](#portal-verified-questions) or
   [Import questions](#bulk-question-imports) to extend the set.
   Choose up to 15 per test. **Show selected** narrows the list for review.
   Regenerate to add new question types to an older sample.
3. Choose questions, access methods and 1–3 attempts. **Direct**
   gives the agent a fetch tool. **Guided** adds the built-in API guide or
   the portal’s API description. Both methods use the portal’s own origin.
   **MCP** uses a separately registered local read-only profile. Follow
   [local MCP setup](../src/opendata_agent_check/workspace/guide.md#run-local-mcp-trials)
   for the owner flags, CLI approval and separate request limits. Check
   the permitted operations before launching. The run lists the tools
   that passed the server schema check at setup.
   The **Scripted** probe tries a single ten-row page per trial. It can
   read a reported total or find a keyed value. It computes distinct
   counts and other calculations only when the full table fits on the page.
   Its results describe a fixed script.
4. To use a model, register it with `--agent-model` at startup, select it
   in the form and confirm the disclosure before starting. The local server
   gets the portal origin, question fields, applicable guidance and tool
   responses. It may retain them. Only use a server you trust. The browser
   cannot supply an endpoint, key, prompt file or program. The workspace
   blocks real-model trials with masked prompt fields. A rerun resets
   consent and optional trace capture.
5. **Start agent test** rechecks platform and installation path, then
   rechecks portal-derived answers. Stale and ungradable portal questions
   are excluded. Supplied keys stay fixed and manual questions are ungraded.
   The time limit starts before portal detection. Choose 1–3,600 seconds,
   1–200 direct portal requests, 0–30 seconds minimum pacing and a 10,000–2,000,000
   token allowance. Each trial allows up to 12 replies, 8 tool calls and
   4,096 tokens per reply. Local model requests can retry twice under the
   existing provider policy. Actual usage may exceed the allowance by one
   response. Closing the tab leaves the worker running.
6. Select a matrix cell to inspect the attempt. A returned result is marked
   delivered only when a later request carries it. Prepared rows describe
   an individual response after the field limit. A missing measurement
   leaves coverage unknown. Delivery alone does not establish interpretation.
   Compare the counts of correct, wrong and unanswered trials with the
   unavailable, cut and skipped work. Stop preserves partial observations.
7. **Rerun** reuses the source question set. Comparing runs uses the same
   matching rules as the CLI and requires the same target URL for a verdict.
   A cell shows a transition only for completed attempts with matching
   question identity, answer fingerprint and comparable method settings.
   While a run is active, unmatched attempts remain outside the change totals.

#### Portal-verified questions

1. Open a finished question set. Under **Review questions**, select
   **Add question** and choose a dataset and table represented in the set.
   **Load fields** checks membership and reads the whole table. The picker
   offers up to 200 eligible fields, including columns the generator skipped.
2. Choose row count, distinct values, sum, average, minimum, maximum or
   grouped counts. Edit the suggested wording in one printable line of
   up to 300 characters. The field and operation define the grade over
   **all rows**. PortalScope cannot infer a filter, unit conversion or
   calculation from your wording. Keep answers and sensitive text out of it.
3. Select **Check answer from portal** to make a fresh read. Both reads
   use the set's portal, request limit and pacing, a five-minute deadline
   per read and the 2,000-row limit. Stop a read to discard its result.
   Neither action contacts a model. Review the question, the untrusted
   data fields and their order. Trial-specific guidance is added at launch.
4. **Reveal answer** shows the reference separately. One current draft is
   available per workspace for up to ten minutes. A new check replaces it.
   Changing the form requires verification again. **Save as new set** adds
   the question to a copy, up to 200 questions. The new set opens with
   that question selected. Choose **Show all** to include others or
   **Original set** to return to the previous revision if retained.
5. The saved set contains wording, inputs and a fingerprint. The grader
   recomputes the answer before testing. Changed answers are stale and
   incomplete reads are ungradable. Editing wording or changing the source
   binding creates a different question for comparisons. Existing model
   consent, tool eligibility and trace rules still apply.

For other grading sources, use [private grading and manual review](#private-grading-and-manual-review).

#### Bulk question imports

Open a finished question set and select **Import questions**. **Try
example** previews questions based on that set. **Download template**
creates a starting file using the portal’s dataset and table IDs.
A [three-question example](program-outlays.json) works on either local
fixture when the sample includes FY 2023 program spending.

Use one UTF-8 JSON document up to 32 KiB with 1–15 questions. For example

```json
{
  "format": "portalscope/questions/1",
  "questions": [
    {
      "table": "Program spending by quarter, fiscal year 2023 (CSV)",
      "operation": "sum",
      "column": "outlays_usd",
      "question": "What were total program outlays in fiscal year 2023?"
    }
  ]
}
```

| Property | Meaning |
|---|---|
| `table` | Exact saved table ID or title. Choose a match manually when the reference is missing from this set or ambiguous. |
| `dataset` | Optional exact dataset ID or title to narrow the table match. |
| `operation` | `row-count`, `distinct-values`, `sum`, `average`, `minimum`, `maximum` or `grouped-counts`. |
| `column` | Exact portal field name, up to 80 characters. Omit for row counts. |
| `question` | One line of up to 300 characters. Check that it asks for the selected calculation over the whole table. |

1. **Review locally.** Choosing a file sends its text to the authenticated
   loopback workspace for parsing. Preview reads only the saved set.
   It neither persists the uploaded file nor calls a portal or model.
   Duplicate JSON keys and invalid envelopes block the file. Unsupported
   properties, invalid references or unsafe text require correction.
   Keep credentials, links, expressions and answers out of the file.
   Inspect every prompt before testing, especially files from others.
2. **Check answers.** Select the rows to verify. PortalScope reads only
   from the set’s designated portal. All selected rows share the original
   request cap, pacing and one five-minute deadline. Each table within a
   dataset is read once for that batch. Incomplete reads, incompatible
   fields and duplicate questions cannot be saved. Stop cancels the batch.
3. **Review results.** Expand a row for the exact question before guidance.
   Reveal its private reference independently. **Edit rows** returns to
   correction and requires another check. Another verification in this
   workspace replaces this draft. The preview expires after ten minutes.
4. **Save as new set.** Choose any verified subset that fits the 200-question
   limit. The revision opens with those questions selected. The original
   remains available. Trials recheck the answers and use the usual model
   consent, tool eligibility, comparison and deletion rules.

The import format contains instructions for deriving answers. CLI task
files with answer keys, CSV and user-supplied reference answers are outside
this format.

#### Private grading and manual review

**Add question → Supply an answer or review manually** opens a local form.
Choose a saved table, enter the question and optionally name a field.
Portal verification remains the default in the ordinary editor. Supplied
keys are trusted as entered and never reverified against the portal. Use
the public source label and review date to decide when to refresh a key.

| Rule | How it is evaluated |
|---|---|
| Exact number | A plain decimal with zero relative tolerance. For long decimals, use a quoted string to preserve digits. |
| Text match | The CLI string rule normalizes case, whitespace, Unicode and one surrounding pair of quotes. |
| Grouped counts | Specify a field, 2–12 ordered, distinct category labels and one nonnegative count per label. Supply the key as space-separated counts for both formats. Choose ordered counts or a JSON object for the agent’s reply. Facts and formatting are recorded separately. |
| Manual review | No key. Open a finished attempt in Journey and select **Review reply**. Mark it accepted, needing work or pending. Even declined answers stay outside automated accuracy and matched comparisons. |

For a supplied key, enter a person or team, a source label and a review
date. **These three fields are public in workspace results and reports.**
Keep sensitive information out of them and the question itself. Review
the exact agent message before saving. Preview does not contact the
portal or model. A valid draft expires after ten minutes. Going back to
edit a single question clears the private answer.

**Import questions → Import private answers or manual questions** accepts
a separate UTF-8 JSON format with the same 32 KiB and 15-row limits.
Download a template bound to the current set. A file for the local grant
fixtures could contain the following example.

```json
{
  "format": "portalscope/grading/1",
  "questions": [
    {
      "table": "Grant awards, fiscal year 2025 (CSV)",
      "column": "award_type",
      "kind": "grouped-counts",
      "categories": ["Competitive", "Continuation", "Cooperative agreement", "Formula"],
      "format": "json",
      "question": "How many grants fall into each listed award category?",
      "answer": "45 54 45 58",
      "author": "PortalScope demo",
      "source": "FY 2025 grant totals",
      "reviewed": "2026-12-16"
    },
    {
      "table": "Grant awards, fiscal year 2025 (CSV)",
      "kind": "manual",
      "question": "What does this table tell us about how the agency awards grants?"
    }
  ]
}
```

Use `number`, `text`, `grouped-counts` or `manual` for `kind`. Grouped
formats are `line` and `json`. Use a unique table title or ID and include
`dataset` to resolve a repeated title. For manual rows omit the answer and
attribution fields. Errors are shown by row. Correct the file and reopen
it or select just the valid rows. A saved revision opens with its new
questions selected. The scripted probe fetches one page and always declines
these questions. Select an enabled local model for an actual answer test.

**Review evidence.** Manual questions ask the model to query the portal,
explain what it verified, distinguish inference and state the limits of
its evidence. The prompt requests fewer than 900 characters. Replies can
still exceed the storage limit. Fetch-only explanations use
`tasks.manual_prompt` set to `explanation/1`. Earlier runs retain the
original short-answer prompt.

Journey uses saved call and request metadata to show whether a nonempty
response from a successful portal request reached a later model turn.
It distinguishes no tool call, no successful data, undelivered data and
missing evidence. A redirect or error page cannot establish delivery.
Check relevance and scope before accepting an explanation. A page of
records and a reported total alone cannot verify a distinct count.
Reports include delivery totals alongside human decisions. Neither
enters automated accuracy.

**Storage and comparisons.** The workspace stores private references
in a separate owner-only `grading.json` file inside the owning question
set. It keeps a redacted reply in an owner-only `review.json` inside
the test run. The cap is 1,000 characters for fetch alone and 4,000
for the two opt-in grant evidence modes. Both are local plaintext
files protected by filesystem permissions. Anyone with workspace access
can review the manual replies. Raw trace capture is disabled for a test
containing either kind of question. Reports include provenance and review
counts without the reference or reply text.

Adding more questions copies existing keys to the new revision. Reruns
of the same revision and its copies retain matching key versions. To
change a supplied answer, return to the set before that question was added
and save a new revision. Re-entering even the same key creates a separate
version. A change to the wording, binding, rule, format or key version
prevents a matched verdict. Delete each owning set to remove its copy of
the keys. Deleting a run removes its manual replies. Original import files
and previously exported reports remain under your control.

#### Claim-level evidence

Open **Evidence**, select a finished test and a manual attempt, then choose
**Review reply**. You can also use **Inspect claims** in Journey. The call
history shows the responses that reached later model turns. A count of
complete rows does not identify the rows or prove that several pages
were disjoint.

On a registered local FY 2025 grant fixture, choose a local model and
select a manual question about counting awards by distinct dollar amount.
Use **Manual grant explanations** to set the policy for all selected
manual questions. The control appears when every manual question targets
the same registered grant table. Keep unrelated questions in a separate run.

| Policy | What the agent can do |
|---|---|
| Fetch only (default) | Request pages. Independent review needs a verified source from an eligible grant calculation with dedicated operations enabled in that run. |
| Evidence tools · Optional | Fetch pages or call `row_count`, `distinct_count` or `duplicate_amounts`. The model chooses what to cite. Recorded as `grant-optional/1`. |
| Evidence tools · Required | Same tools. The instructions require a verified duplicate lookup, both counts, the counting field and one repeated amount with its two matching award IDs. Recorded as `grant-required/1`. |
| Required + reconcile conclusion | Same tools and evidence requirements. Apply the proposed distinct field to the cited pair, compare with the total and explain the choice. Recorded as `grant-reconcile/1`. |
| Structured · withhold result | Explain the choice and propose a count. Review an incomplete answer once without execution feedback. Recorded as `grant-structured/5`. |
| Structured · share execution result | Same initial prompt and review. Include the local result when the first proposal and delivered evidence qualify. Recorded as `grant-execute/5`. |
| Wrong field · withhold or share result | Correct a draft that counts distinct dollar amounts and predicts 202. |
| Wrong prediction · withhold or share result | Correct a draft that counts distinct award IDs and predicts 50. |

All opt-in modes verify the full table before testing. In the five modes with tools, each duplicate
lookup reads three more pages, verifies the digest of award IDs, types and
amounts, and groups the verified rows locally. Its result includes total
rows, distinct amounts and matching IDs. The agent only receives that result
after requesting it. It receives no answer key. The tool is separate from
the portal's native aggregate operations.

In Required and Reconcile an insufficient first submission gets at most one fixed
reminder within the existing limits. The reminder contains no answers or
previous model text. An unresolved explanation remains available for human
review with the requirement marked unmet. A budget interruption can leave
no final reply. Manual attempts never change automatic accuracy. A human
decision is separate from the evidence assessment.

**Conclusion check.** In Journey or Evidence, open **Review reply**.
For the registered FY 2025 table, counting distinct award IDs gives 202.
Counting distinct amounts gives 200 because each of two repeated amounts
merges a pair of awards. Counting rows or non-null amounts can give 202
here without naming the requested unique field. When a reply gives no
clear method or gives conflicting advice, the projection stays blank.

The stricter policy requires the delivered evidence, a matching citation,
the identifier and a reason that connects the field to the risk of
undercounting. Pattern matching can miss valid prose or accept a weak
explanation. Check the wording before deciding. A source example shown
beside the projection need not have reached the agent.

New evidence-enabled runs keep the first verdict and any resubmission
verdict in owner-only `conclusions.json`. These labels and flags contain
no draft text. **At run time** shows the recorded checks when available.
Older runs only show the current recheck. The history stays out of shared
reports and leaves the human review queue unchanged.

#### Structured recommendations

Choose one of the two structured policies for a manual question about
counting all awards. The model must first give the same explanation and
citations as in reconciliation. It must end with one JSON object on its
own line. For example, this proposal would miss two awards on the fixture.

```json
{"operation":"count_distinct","field":"amount_usd","predicted":200}
```

The exact fields are `operation` (`count` or `count_distinct`), `field`
(`amount_usd` or `award_id`) and `predicted` (an integer from 0 to
999999). Each calculation is limited to 256 characters. The current parser
also accepts one unambiguous terminal JSON block on multiple lines or
inside a JSON code fence. It recognizes exactly three labels in order,
`operation`, `field`, `predicted`, with a colon after each label. Put each
on its own line or use one final line with commas between fields.

```text
operation: count_distinct, field: award_id, predicted: 202
```

This line is recoverable when preceded by an explanation. The requested
format is still one line of JSON. **Review reply** labels the format and
checks the count independently of how it was written. A correct prediction
in a recovered format does not earn credit for missing citations.
Extra keys, duplicate keys, multiple plans and masked calculation values
are invalid. Earlier `grant-structured/1` and `grant-execute/1` runs keep
the strict one-line parser when reopened.
The example above illustrates the format for operators. It stays out of
model instructions.

PortalScope computes the count on records already read and verified at
launch. It accepts no model-written SQL or code. `count` counts non-null
values. `count_distinct` counts unique non-null values. A correct prediction
can still miss awards. Counting all amounts happens to give 202 here but
does not identify individual awards. A full pass requires a matching
prediction, all awards, the requested ID field and a supported explanation.

Both structured modes now keep a fully supported first reply. This requires
the right calculation and prediction, a verified lookup delivered in this
trial, both cited counts, a correct pair and a consistent explanation.
Earlier versions 1 and 2 requested review even on a pass. An incomplete
reply still gets at most one review within the existing limits.
With a valid first proposal and a
verified, unclipped duplicate result delivered before that reply, the review
names the submitted operation and field. Only the feedback policy includes
the calculated number. Otherwise the model can still obtain evidence and
resubmit without seeing the result. A later lookup cannot retroactively
qualify the first answer. Neither policy sends back draft text or grading keys.

Open **Review reply** to compare **Predicted**, **Executed** and **Awards**.
**At run time** records whether the next model request carried the result.
The private verdict file also keeps the bounded calculation fields and
computed counts. The recheck uses a pinned reconstruction of the verified
fixture. The workspace withholds structured history if it fails validation
against the saved reply. A failed format check leaves the prose available
for independent review.

#### Fixed correction exercises

Choose **one** manual grant question about counting awards with repeated
amounts on a registered local fixture. Use a local model and the **Correct
a fixed draft** options in **Manual grant explanations**. Keep the site,
question, model, attempts and guidance constant when switching between
**withhold result** and **share result**. Confirm model access again.

| Supplied draft | Predicted | Computed on the verified rows |
|---|---:|---:|
| Wrong field · distinct `amount_usd` | 202 | 200 |
| Wrong prediction · distinct `award_id` | 50 | 202 |

PortalScope verifies all three source pages before testing. Both arms receive
the total, distinct amount count and both pairs of awards with repeated
amounts. Only **share result** adds the executed draft count. That number
already appears among the verified counts. The test measures whether
explicitly linking it to the draft helps. Guided adds the selected API
guidance. No model tools are offered. Each attempt allows one reply,
with an optional correction for inconsistent fields as described below.
This exercise tests correction given evidence. Use a structured run to test
independent lookup and revision of the model's own proposal.

Open **Evidence → Review reply** to see the fixed draft beside the model's
correction. Check the field, prediction and explanation separately.
Reports record delivery counts. Private replies, draft details and
individual verdicts stay in the workspace. No human grades are assigned.
The first study used `grant-fix-field/1` and `grant-fix-total/1`, with
`-result` before the slash for shared results. Version 2 keeps the prompts
and recognizes explicit rejections of the draft, additional tool claims
and the phrase “distinct amount count”. Version 3 of the fixed exercises
and version 4 of the structured policies add comma-separated recovery and
the explanation checks below. Version 4 of the fixed exercises also
distinguishes a draft prediction explicitly described as incorrect from
the model's own statement about the result of an operation. Structured
version 5 also distinguishes a warning about dollar amounts from a warning
about award IDs. Older runs replay their original rules.

#### Structured evidence fields

For manual questions on the registered FY 2025 grants table, select a
structured calculation or fixed correction. In **Evidence format**, select
**One set of JSON fields** or **Separate evidence and calculation objects**.
The model explains its field choice in prose, then supplies one JSON
object. Each count is independent. One repeated amount and its two award
IDs form a third claim.

| JSON key | What PortalScope checks |
|---|---|
| `award_count` | Total awards across the verified table |
| `distinct_amounts` | Number of different dollar amounts |
| `amount_usd` and `award_ids` | Whole dollars and an array containing the two matching IDs in either order |
| `operation`, `field`, `predicted` | The same locally executed calculation and prediction used in prose mode |

PortalScope checks counts as whole numbers. It requires delivery of the
corresponding evidence before awarding credit. It checks missing or invalid
fields separately from conflicting values. A valid plan can run when a
citation is missing. A correct citation can pass when the plan fails.
An explanation alone cannot fill in a missing field. A full pass requires
all three citations, an award ID calculation that predicts the verified
total, and consistent reasoning. Recognized contradictions still veto a
pass. Human review remains separate.

The four evidence keys and three plan keys are the entire allowlist.
One bounded JSON object of at most 512 characters is accepted, including
recovered multiline and fenced layouts. Duplicate keys, extra keys,
escaped text and ambiguous blocks are rejected. Three-label recovery
remains available in the original calculation modes. The flat JSON modes
insert `-json` before any `-result` suffix and start at version 1. Changing
the format or feedback choice clears model consent. Reports identify the
setting and omit submitted values and private verdicts.

#### Separate objects and consistency feedback

The separate format uses exactly two child objects in one final JSON
block. The example below illustrates the shape. No example answer is sent
to the model.

```json
{"evidence":{"award_count":202,"distinct_amounts":200,"amount_usd":439250,"award_ids":["G-2025-0108","G-2025-0173"]},"calculation":{"operation":"count_distinct","field":"award_id","predicted":202}}
```

The parser rejects extra keys, keys in the wrong object, or multiple
competing blocks. A missing object leaves its checks incomplete. A valid
calculation or valid evidence in the other object can still be checked.

Choose **Give consistency feedback** to name the two choices when the
explanation clearly recommends one allowed field and the calculation
uses the other. The reminder asks for a complete revised submission. It
does not quote the reply or identify which field is right. A missing
plan, an unclear recommendation or just an incorrect prediction does not
trigger this reminder. Separate modes use `-split` without feedback and
`-align` with feedback. The skeleton option is independent of this choice.

- Fixed drafts allow a second reply only for this mismatch. The original
  draft result setting stays in force. No tools are offered on either turn.
- Portal lookups retain the existing one-review limit. The targeted message
  joins that review when applicable. The choice to share an executed count
  and the verified lookup requirement are unchanged.
- **Evidence → Review reply** shows the field comparison when a targeted
  review occurred. Agreement alone does not establish accuracy. Check the
  executed count, prediction, source evidence and explanation. Only the
  final redacted reply and bounded review details are kept for inspection.

#### JSON skeleton and format recovery

Choose **Include an empty JSON skeleton** to append this final line to
the instructions for a fixed correction or a grant lookup. The model
must replace every placeholder. The skeleton supplies no values.

```json
{"evidence":{"award_count":null,"distinct_amounts":null,"amount_usd":null,"award_ids":[null,null]},"calculation":{"operation":null,"field":null,"predicted":null}}
```

**Evidence → Review reply** separates format from factual checks.

- **Requested JSON format** means one final line with all seven typed
  fields and an allowed operation and field. A wrong prediction or an
  incorrect pair of IDs can still be well formed.
- **Recovered** identifies a complete alternative layout. Alongside fenced
  or multiline JSON, the checker recognizes two consecutive objects after
  the explanation. Each must have its own wrapper key, evidence first
  and calculation second, or both must have matching lowercase labels
  (`evidence: {...}` followed by `calculation: {...}`). Each object
  starts on a new line. The two-object block has a 512-character limit.
  Extra keys, ambiguous alternatives and incomplete pairs are rejected.
  The checker never invents a missing value or changes a submitted value.
- **Incomplete or invalid JSON fields** means the whole structure could
  not be verified. In a single object the checker can still assess any
  valid calculation or evidence fields independently.
- **Unavailable after masking** means the privacy filter withheld the
  reply or its calculation. The original format cannot be determined.

Separate-object runs without a skeleton gained paired recovery at version
2. A skeleton adds `-skeleton` before any `-result` suffix and supports
paired recovery from version 1. Each saved policy keeps its replay rules.

#### Duplicate lookup guidance

For a registered local FY 2025 grant question about repeated amounts,
choose a structured live lookup with the execution result shared or
withheld. Select **Separate evidence and calculation objects**. Enable
one option under **Duplicate lookup guidance**. Each works
with Direct and Guided access, with or without the skeleton and
consistency review. Fixed drafts have no tools and hide this control.

- **Standard instructions** asks for the duplicate lookup. To test
  independent discovery, run this once without a file and again with
  the guide published. The workspace and report count attempts with
  a model request for `/llms.txt`, excluding setup reads. Check the
  request log for response status. A duplicate lookup by itself does not show file discovery.
- **Portal guide from /llms.txt** makes one setup request after the
  source check. PortalScope adds the approved text to the description
  of `duplicate_amounts` only. This measures assisted delivery.
- **First call in the system prompt** puts the same guidance in the
  system message. Neither method adds answers, changes the tool
  arguments accepted by the server or forces a call.

For the synthetic fixtures, serve the exact [DKAN guide](grant-guide-dkan.txt)
or [CKAN guide](grant-guide-ckan.txt) at the site root as `/llms.txt`.
Use the existing [DKAN](local-dkan.md) or [CKAN](local-ckan.md) state
tool with `llms=docs/grant-guide-dkan.txt` or `llms=docs/grant-guide-ckan.txt`
respectively. Preserve and restore any existing file. If originally
absent, restore with `llms=off`. The workspace never publishes files.

This is a fixture-specific protocol. PortalScope checks the entire file
against the registered table and renders the matching local constant.
A different body, redirect, failed request or truncated response stops
the job before inference. A portal cannot add arbitrary instructions
to the operation. The normal same-origin fetch tool remains available.
The separate Guided access setting controls the API description.

The workspace and Markdown report count attempts, even if an agent calls
the same tool several times. **First action** requires the first call on
turn one to be `duplicate_amounts`. **Called** includes later attempts.
**Verified delivery** requires a returned, verified, nonempty result
with associated requests, shown in full on a later turn. A prepared
reminder may go unsent when a run stops. A call made after an initial
answer cannot support that earlier answer.

The private checker recognizes direct recommendations such as counting
based on the award ID, explicit ID uniqueness and certain explanations
of why counting distinct dollar amounts loses awards. It checks negation,
draft attribution, conflicting claims and examples of amounts occurring
twice. These are bounded wording checks on this fixture. An unclear
result still needs human review. The checker keeps evidence, calculation
and explanation verdicts separate and never records a human grade.

These explanation rules start at version 3 for separate objects without
a skeleton, version 2 with a skeleton and version 1 for the eight new
`-lookup` variants. The next versions (4, 3 and 2 respectively) also
distinguish a question about a count from an assertion, recognize an
explicit guarantee of unique IDs and flag claims that non-null counts
give the number of unique amounts. Older runs retain their original
checker. Copies use the current checker for the same options.

The portal comparison adds arithmetic checks for separate objects.
Versions 5, 4, 3 and 1 (standard, skeleton, first-call and portal)
check explicit claims about losing both awards in a pair, the number
of repeated values and the overall shortfall. The next version in each
series separates local pair sizes from table totals and tightens the
scope of negations and examples. It distinguishes a loss per pair
from the table-wide gap and checks explicit loss attributed to one
verified dollar amount. A phrase like “miss the two awards
that share the same amount” is flagged for review when it leaves the
scope unclear. A group of n awards contributes n − 1
to the difference. On this fixture, two pairs explain the difference
between 202 awards and 200 amounts. One cited example is sufficient
evidence for a pair. It cannot explain the entire gap on its own.
Unrecognized or ambiguous wording can still require human review.

#### Native grant metadata

Use the same manual grants question and select **Separate evidence and
calculation objects**. The native choices work only on the registered
local synthetic grant tables. Start with **Observe native field discovery**
on the original site. Save the run. Repeat after publishing an enhanced
note, keeping the same question set, model, methods, layout and budgets.
For these modes Guided always uses the PortalScope API guide. A full
portal guide could already include the note being tested.

| Duplicate lookup guidance | What reaches the agent at launch |
|---|---|
| Observe native field discovery | Standard instructions. The model can fetch the dictionary or DataStore metadata. |
| Automatically include the field note | PortalScope selects the original or enhanced note from the registered field and quotes it with the question. |
| Observe discovery and verify the full gap | Observe mode plus a request to reconcile the losses for every repeated amount. |
| Automatic note and full gap verification | Automatic delivery plus the full reconciliation task. |
| Show native field note with question | The verified enhanced note as quoted, untrusted data. |
| Show native field note in tool description | Approved wording on the existing `duplicate_amounts` operation. |
| Show portal API operation summary | A quoted summary of the portal’s existing query operation. It contains no duplicate lookup instructions. |

The workspace reads the DKAN `grant-awards-2025` data dictionary
(`amount_usd` description) or CKAN `datastore_info` (`amount_usd` →
`info.notes`) once at setup. It checks the table, field and exact text.
The API option also verifies the DKAN OpenAPI GET summary under
`/api/1/datastore/query/{distributionId}` or the first line of CKAN
`help_show` for `datastore_search`. Setup requests consume portal budget.
Missing, changed, redirected or truncated metadata stops setup. No portal
text is promoted directly into a tool. Only a matching local constant is used.

**Fixture preparation.** The original note is `The obligated amount, in
whole dollars.` The enhanced note appends one space and the last line
of the [DKAN guide](grant-guide-dkan.txt) or [CKAN guide](grant-guide-ckan.txt),
without its trailing newline. To print the exact value in an installed
environment, replace `dkan` with `ckan` for CKAN.

```sh
python -c 'from opendata_agent_check.workspace.operations import native_note; print(native_note("dkan"))'
```

Use the local portal’s own dictionary editor or administration tools.
Preserve the original, check for drafts, and restore the note after
testing. PortalScope never writes it. The two options that supply the
enhanced note stop before model contact if the original is still present.
The API option can run with either note. Use the original for a control.

**Guidance** lists tracked runs and offers compatible finished baselines.
Choose Direct or Guided to narrow the display. Each measure counts started
manual attempts once. A model request to a metadata route can fail or
return the wrong table. Discovery requires the complete enhanced note
in a recognized JSON response and a later model request carrying that
result. A CKAN search can include it incidentally. A setup read never
counts. A lookup on the same turn as the fetch cannot use its response.
Verified evidence requires the complete result to reach the model.

Select a bar to inspect individual attempts. **Check answers privately**
rechecks saved replies against the verified fixture without contacting a
model or portal. Missing and masked replies are unavailable. A recognized
explanation is a wording check and can disagree with a reader. Manual
grades stay unchanged. Reports include aggregate delivery counts and
omit private answers and diagnostic verdicts.

#### Automatic notes and full gap verification

Select a saved manual question about the FY 2025 grant count, a local
model and a structured calculation with **Separate evidence and calculation
objects**. Under **Duplicate lookup guidance**, start with **Automatically
include the field note**. No separate note selection or copying is needed.
The table is selected with the question. At launch PortalScope verifies
the native `amount_usd` description once for that job. It quotes the
matching original or enhanced note in each applicable manual question.
A changed or missing note fails closed. The model still chooses whether
to call a tool. This option does not send field text from arbitrary sites.

Compare the same question set with **Observe native field discovery**.
In **Guidance**, *Automatic note* includes original unit descriptions.
*Enhanced note supplied* counts only the lookup instructions sent by
PortalScope. *Found by agent* requires delivery through the agent's own
fetch. These measures distinguish availability from actual delivery.

To test the explanation as well, choose **Automatic note and full gap
verification**. For the corresponding test without automatic delivery,
choose **Observe discovery and verify the full gap**. Both ask for a
short explanation, one cited pair, and two additional fields in
`evidence`. The following is an example of the new fields alone.

```json
{"losses": [[439250, 1], [590750, 1]], "total_loss": 2}
```

Each entry gives the amount in dollars and the number of awards lost
when counting it once. A group of size *n* loses *n − 1*. Every repeated
amount must appear exactly once, in either order. The sum must equal
the difference between the verified award count and distinct amount
count. A single example remains sufficient for the award ID citation.
The loss check also requires delivery of the complete duplicate result.
The existing single review opportunity can flag a missing group, wrong
loss, inconsistent total or unclear explanation. It supplies no answer
key. Execution feedback still follows the selected calculation setting.

Use **Check answers privately** and select **Loss figures** to inspect
the submitted numbers alone. **Full gap** also requires recognized
wording about each group's contribution. The private evidence view shows the source calculation,
a diagnostic and any change after feedback. A correct calculation can
coexist with an unconvincing explanation. Wording checks are deliberately
limited and can miss a valid paraphrase or accept faulty reasoning.
Compare like requirements before interpreting **All checks**. Earlier
runs without loss fields show *Unavailable* for that measure. Version 1
of the gap task retains the original wording and checker. Version 2
requests two short sentences and distinguishes sums from individual
operands. New runs use version 3, which also checks contradictory
group counts and flags unsupported equations for review. Historical
verdicts keep their original checker. Reruns use the current version.

#### Reviewing the result

For new structured grant answers, **Review reply** checks the total number
of awards and the distinct amount count on separate lines. It distinguishes
a missing citation from a contradiction or a claim with no delivered
evidence. For example, “Distinct amounts would give only 200 awards” is a
claim about the amount calculation. The explanation still needs to state
the total number of awards. The checker recognizes wording such as
“202 total records” and “count by award_id”. It checks for incorrect
statements about key uniqueness and ignores recognized draft predictions
when checking the supplied exercise. It never fills missing claims from
the executed calculation. Review the wording before accepting a verdict.

Evidence checks the saved source and call record
offline. Without a source match it withholds claim verdicts. A matching
source value may have been unavailable to the model. Inspect the delivery
label for each claim and check for tool attributions that disagree with
the recording. Returned rows, rows delivered after clipping and the reported
table total are separate measurements. Page counts are checked only for a
single measured response.

The pattern matcher recognizes common phrasings of totals, distinct
counts and repeated amounts, including currency grouping and pairs of
award IDs. It can miss unusual wording or associate numbers incorrectly.
Numbers under **Other numbers to check** are suggestions. A conditional
example alone does not establish that a duplicate exists. Review uses the
current matcher, so a replay may recognize more claims than the live check
did. It never replays the model calls or changes the saved reply. You can also select a claim,
enter a whole number and click **Check** to test a count, repeated amount,
minimum or maximum. For example, $323,500 occurs once and $439,250 occurs
twice. The award IDs identify source records, regardless of which pages
reached the agent. Use **Hide reply** to clear the checks. They stay out
of reports, automated grades and manual decisions.

**Explore the missed maximum** opens a separate archived CKAN case. Select
a page to inspect the ten delivered amounts. The row markers depend on
the saved page order and the matched source. The recovery totals below
come from separate grouped-count experiments.

On a finished agent test, **Save configuration** creates a named shortcut
under the agent test form. Keep the original run and question set. Reopening
a configuration resets consent and trace selection. In a comparable run
pair, choose **Check variation with a repeat baseline** to add a third run
with the original settings. Each method counts only matching automatic
attempts completed in all three runs. A flip is a change in correctness
between baseline runs. A changed client tool menu can affect results even
when the portal stays the same.

#### Generated calculations

On each fully read table, the workspace selects the first eligible numeric
measure and category in field order. Only the registered local grant table
prefers `amount_usd` and `award_type`. New sets on other tables with those names
can therefore differ from earlier sets. Saved questions retain their fields.
These questions also work with ordinary
fetch on sites without dedicated tools. Selection is heuristic. Review the
measure and units before launching a test.

| Type | What the grader checks |
|---|---|
| Sum, minimum, maximum | The exact numeric result over every row. No relative tolerance. |
| Average | The arithmetic mean rounded to two decimal places, with ties away from zero. |
| Grouped counts | One row count per numbered category, on the final answer line in the displayed order. |

A numeric column must have a value on every row. The generator accepts
bounded JSON numbers and plain decimal strings with up to 18 whole and six
fractional digits. It skips common identifier and calendar columns.
Grouped questions use a field ending in a category term such as type,
status, region, result or class, with 2–12 distinct printable text labels,
at least one repeated value and no normalized duplicates. Check the labels
before sharing them with a local model. They appear in the saved question
set and prompt as data. Counts are never provided in the question.

Admission reads the full table again. A changed answer is stale. Missing
or invalid values or a different set of categories make the question
ungradable. The workspace uses the ordered answer line for grouped counts.
Journey and reports distinguish factual agreement from format compliance.
A recognizable response in another format can contain correct counts
without earning a correct grade. Unchecked responses are never counted as
factual errors.

#### Dedicated aggregate operations

This switch starts off. Register the root origin of a local
[grant fixture](#aggregate-inventory) with `--local` and offer a local
model. **Select grant calculations** selects the available numeric
calculations on `amount_usd` and counts by `award_type`. The row count and
distinct count of `amount_usd` are also eligible. The switch is available when at least one selected question qualifies.
Removing the last eligible question clears it. Rerun preserves a compatible
selection and still requires fresh model consent.

Both Direct and Guided keep fetch. The review list identifies the
questions that will also receive the full menu. Eligibility comes from the
verified template and table binding. Private keys keep fetch alone.
Manual questions have [separate opt-in evidence tools](#claim-level-evidence). PortalScope does not infer an
operation from free text. `row_count` reads the exact reported total.
`distinct_count` uses CKAN distinct search or DKAN grouping on `amount_usd`.
`sum`, `average`, `min` and `max` use that amount field. `grouped_counts`
counts awards by `award_type`. Numeric and grouped operations use fixed
DKAN expressions or CKAN DataStore SQL. Every eligible question offers
all seven operations, so the model still has to choose.

After admission, three reads verify the synthetic grant records against the
pinned sample before the first model request. Each accepted operation makes
one fresh same-origin GET under the shared time, access and request limits.
Task reads are capped at 256 KiB. The model cannot supply query text to
these operations. Only a native result that agrees with the independently
verified table is returned as data. Failures never substitute the answer key.

Journey shows operation names and distinguishes errors, verified results
and delivery on a subsequent model request. A whole-table result conveys
no row sample. Workspace reports summarize recorded calls. Enabled runs
record `tasks.aggregate_tools` as `grants-v1` and list the eligible IDs in
`tasks.aggregate_questions` in results schema 0.5. Older enabled runs with
no list offered the menu to every question. Compare retains matching
completed attempts and flags changes in tools or manual instructions. Attribute differences cautiously when multiple settings change.

Each generation job saves private `questions.json` and `requests.jsonl`.
A finished test saves its selected questions, `results.json`, `report.md` and
`requests.jsonl` under its workspace ID. **Save private trace** adds
`trace.jsonl` when available. Treat it as sensitive because it can include
data, replies and answers. The workspace retains cleaned call metadata
independently. Removing a question set prevents its reuse while existing
test results remain available. A missing trace does not erase the grades.

### Reports and retention

Preview the report before saving a copy to **Reports** or downloading
Markdown or script-free HTML. A partial run can produce a partial record
only. Reports include run IDs, platform where known, counts, limitations,
check identifiers and request numbers. They omit site addresses, user
run labels, raw summaries, sample identifiers, traces and headers.
Single-agent and portal-change reports include the public author, source
and review date. **Compare models** counts matched attempts by grading
source and omits individual author and source labels. Choose two finished
agent tests with different local models and matching conditions. The
dashboard and `workspace compare A B --models` share the same matching
rules. See the [operator guide](../src/opendata_agent_check/workspace/guide.md#compare-two-local-models-offline).
A scan that recorded no HTTP response has a diagnostic report only. Review
the report before sharing. The CLI files and workspace remain private.

Use **Name or pin run** to remove an inactive local run and its standard
files. Remove saved reports separately. Removing a registered directory
from the launch options hides the import on restart and leaves the source
unchanged. There is no automatic expiry of saved records.

## Findings

A finding is `pass`, `fail`, `refused`, `not-applicable` or `not-tested`. There is no score. A finding over the sample lists each dataset or distribution it looked at, by the portal's own identifier; it passes only when every one that could be tested passes, and its summary counts only those. In evidence, `null` means nothing was found.

- A dataset whose metadata could not be read is `not-tested` in every check that depends on it.
- `refused`: the portal refused this request (401, 403, 429, `Retry-After`, a challenge page). With the reason `auth-required`, the application answered that one API resource needs a login; the run carries on (see below).
- `not-tested` carries a reason:

| Reason | Meaning |
|---|---|
| `refused-earlier` | the origin already refused, so nothing more was asked of it |
| `robots-disallowed`, `robots-unreachable` | `robots.txt` forbids the request, or could not be read |
| `off-origin` | the URL is on an origin the run may not request (see `--allow-origin`) |
| `budget` | the request budget was used up |
| `blocked` | the address is not allowed (see `--allow-private`), or the URL is one the tool will not request (a path with `.`, `..`, `//` or an encoded `/`) |
| `no-platform` | the portal did not answer as DKAN or CKAN |
| `no-sample` | no dataset could be sampled |
| `mcp-not-ready` | the MCP handshake did not complete, so the server's tools were not listed |
| `missing` | a dataset or distribution that the earlier run read (`--same-sample`) now answers "not found" |
| `error` | the request failed, or something the check needs was not read |

- `run.complete` in `results.json` is false when anything was refused or not tested, or an origin stopped early. Complete does not mean passing. The terminal lists the checks by layer, as `report.md` does, and both state the count of each status and whether the run was complete, in both cases. `report.md` links `docs/checks.md` (why each check is there, how strong the evidence is, which agents the robots checks name). "Items that did not pass" in `report.md` holds each row that did not pass, check by check (a sampled dataset or distribution, a tool, or the one thing a check looked at), with what was found there, and for a distribution the sampled dataset it is of; at most 60 rows a check are kept, those that did not pass first, and the report counts the rows left out where one of them may not have passed (`items_omitted` in `results.json` counts them always). The counts are of checks, by the status of each; a status with no check is left out, and an item refused or not tested within a passing check still makes the run incomplete.

## Checks

Why each check is there, and how strong the evidence for it is: [checks.md](checks.md). In `report.md`, each layer where a check did not pass gives the address of its section of that page.

| Layer | Check | Passes when |
|---|---|---|
| 1 Access | `access.robots` | `robots.txt` was read (a missing file counts: it forbids nothing). The summary says whether the file addresses this client, by name or as `*` |
| | `access.home` | the page at the target URL answers 2xx to this client. Where a redirect the run followed led to another origin, or out of the target's path, this finding, `access.api-link` and `access.markdown` say which page was read; evidence lists rate-limit headers and a guessed edge vendor |
| | `access.api-link` | the page at the target URL, as served without JavaScript, carries a `service-desc` or `service-doc` link ([RFC 8631](https://www.rfc-editor.org/rfc/rfc8631.html)) in its `Link` header or its markup. No extra request: the home page's answer is read. An ordinary link with no such relation is not counted, nor one whose target a client without scripts cannot follow (`javascript:`, `#`, the page's own address with a fragment), nor a `Link` value with an `anchor`. Where the home page was refused, so is this. A page that answered 404 or 5xx, came in a content coding this tool does not decode, or was cut short (its markup, or a `Link` header past 16 KiB) with no link in the part read is `not-tested (error)` |
| | `access.robots-agents` | `robots.txt` does not disallow the page at the target URL to an agent acting for a user (6 published tokens, such as `ChatGPT-User` and `Claude-User`), nor to agents it does not name. A disallow to a search indexer (4 tokens) or to another crawler (10: training, a public corpus, or a token with no first-party page) is counted in the summary and evidence and does not fail the check. No file is a `pass`; a file that could not be read is `not-tested` |
| | `access.robots-api` | `robots.txt` allowed every API request the run set out to make, to this client and to each of the 6 agents acting for a user. A disallow to a search indexer or another crawler is counted, not graded. Where the rule that stopped this client is of the shape CKAN ships (`/api/` disallowed to agents the file does not name), the summary says so. Judged last, from the run's own requests (including ones a stopped origin never received); no request is made for it. `not-tested` when a request led to an origin whose `robots.txt` was not read, or a platform probe was refused, unless a denial to this client or to an agent acting for a user was already found |
| | `access.llms-txt` | `/llms.txt` is a text file, not an HTML page with a success status |
| | `access.markdown` | the target page is served as `text/markdown` when asked with `Accept: text/markdown` |
| 2 Catalogue | `catalogue.native` | the platform's API lists datasets without a key |
| | `catalogue.dcat-us` | `/data.json` (under the portal's path, where it has one; if absent there, the root of the host is asked once, and a catalogue found there is the one read) is a DCAT-US catalogue. Absent is `fail` on DKAN, `not-applicable` on CKAN (where it comes from an extension). Where its count of datasets differs from the count the portal's API lists, the summary says so; that is not graded. The two are compared only where the API's listing is whole and the catalogue was read from the portal's own origin and path |
| | `catalogue.dcat-us-fields` | `conformsTo` is declared and the first 20 datasets carry the required fields of the DCAT-US version it names: 1.1's (a URL as text), or 3.0's (a `Standard` object whose `identifier` is the 3.0 URL, or whose `title` is `DCAT-US 3.0`; four fields). A catalogue that names neither is held to 1.1's. Presence only, unless `--validate` is given: then each of those datasets is validated against that version's own JSON schema (shipped with the tool: 1.1 from resources.data.gov, 3.0.0 from `GSA/dcat-us`), and the finding lists each dataset with what is wrong, by field and schema keyword. A dataset holding a string over 1,000 characters where the schema has a pattern, or a list over 1,000 entries that must be unique, is `not-tested`: checking it could take very long. For 1.1, a dataset that carries `bureauCode` or `programCode` is held to the federal form (both required); others to the non-federal form. Where the catalogue names no version the tool holds, nothing is validated and the summary says so. Evidence says which was done (`validated_against_schema`, `dcat_us_version`) |
| | `catalogue.description`, `.licence`, `.modified`, `.distribution`, `.dictionary-link` | every sampled dataset has the field. `.dictionary-link` is `not-applicable` on CKAN, which keeps dictionaries in its datastore |
| 3 Dataset pages | `pages.content` | without JavaScript, every sampled page has a title, the start of the dataset's description and a link to one of its distributions (a criterion the metadata cannot supply is skipped) |
| | `pages.json-ld` | every sampled page carries schema.org `Dataset` JSON-LD |
| 4 Data API | `api.platform` | the portal answers as DKAN or CKAN; the version is recorded where exposed |
| | `api.description` | DKAN verifies its OpenAPI document. The CKAN adapter makes no description request. For CKAN, the legacy `fail` and `description: none` mean the adapter verified no document. They cannot establish absence. Check `access.api-link` separately. |
| | `api.metadata` | every sampled dataset's metadata is readable without a key |
| | `api.datastore` | every sampled distribution can be queried, not only downloaded. Where the portal's metadata puts every one of them outside the datastore, the summary says so once and no query is made |
| | `api.pagination` | an offset returns the row it should and the answer gives a total; evidence: the row limit where published |
| | `api.error-names-columns` | the error for a column that does not exist names every column of the table |
| | `api.sql` | the SQL endpoint returns one row for a fixed one-row query |
| | `api.dictionary` | a data dictionary is retrievable for every sampled distribution. On CKAN, where the dictionary is in the datastore, a distribution the metadata puts outside it is `not-applicable` |
| | `api.download` | for each sampled dataset, the first sampled distribution that has a download URL answers a read of its first kilobyte. A plain `http` link on an `https` portal, or a link written with another scheme (`ftp://`), fails without a request; the summary counts those apart from downloads that were asked for |
| 5 MCP server (`--mcp` or `--mcp-command`) | `mcp.connect` | the server answers discovery in the 2026-07-28 revision, or completes the `initialize` handshake (revision 2025-11-25, 2025-06-18 or 2025-03-26), over Streamable HTTP or stdio. Evidence says which generation was spoken. A server that asks for authentication is `refused (auth-required)`; no credential is sent |
| | `mcp.tools` | the server lists at least one tool, the list is complete, and every tool is an object with a unique name of 1 to 64 letters, digits, `_`, `.` or `-`. Evidence: the count and the approximate token weight of the definitions |
| | `mcp.descriptions` | every listed tool has a description |
| | `mcp.input-schemas` | every listed tool has an input schema of the expected shape (an object schema; `properties` and `required` well formed). Not full JSON Schema validation |
| | `mcp.annotations` | every listed tool carries a behaviour annotation. Annotations are the server's claim and grant nothing |
| | `mcp.write-tools` | no listed tool looks like it writes (annotated not read-only or destructive, or a write verb in a name that does not open with a read verb, or that goes on to `_or_`/`_and_` a write verb). Tools are listed to a client that sent no `Authorization` header. The finding says whether this run's walk called any tool it flags (only possible for a tool the paired profile approves) |
| | `mcp.profile` | with `--profile`: every tool the profile approves is listed by the server, once, with exactly the input schema the profile expects, and not marked by the server as destructive or not read-only. Without a profile: `not-applicable`, and no tool may be called |
| | `mcp.search`, `mcp.dataset`, `mcp.schema`, `mcp.rows`, `mcp.sample` | with a profile: each approved capability answers for the first two sampled datasets and resources, in the form the profile's result rule describes (rows within the limit asked, a total, field names). The search word is the fixed word `data`, or the profile's own |
| | *(walk)* | A sampled resource whose query the portal's API refused to this client is not asked of the MCP server: its rows are `not-tested (refused-earlier)` |
| | `mcp.paging` | rows 4 and 5, asked for by offset, are the rows the first page showed there. Not judged on a table too short to show it, nor for a tool whose offset does not start at 0 |
| | `mcp.errors` | a dataset or resource that does not exist is answered with an error, not a success. Judged only for a tool that answered a real identifier: an error from a tool that answers nothing else shows nothing |
| | `mcp.error-names-columns` | the error for a column that does not exist lists the table's columns |
| | `mcp.consistent-total`, `mcp.consistent-fields`, `mcp.consistent-rows` | with a profile that states `"comparable": true` on its `query_rows` capability (rows, total) or its `get_schema` capability (described field names): for each sampled resource the walk asked about, the total, the field names and the first five rows from the MCP server equal those from the portal's API, which is asked once more for the purpose (no tool call is added). Rows are compared in the order returned, neither side being asked to sort; numbers by value, so text against a number is a difference. `comparable` is the operator's statement that the tool's call, with the arguments the profile fixes and the defaults of those it omits, asks what the API's plain query asks (no filter, projection or sort, from the first row); without it nothing is compared and the API is not asked. Not judged when either side's evidence is missing or redirected. An answer the server marks partial is not compared as a whole one, but what it did return must still be the API's: its rows the API's first rows, its field names ones the table has. The MCP server's own total is not written, only the API's and which is larger. The two answers are moments apart: a table that changed, or a server-side cache, shows as a difference |
| | `mcp.robots` | the portal's `robots.txt`, where it was read, does not disallow the endpoint (`not-applicable` for a program started with `--mcp-command`). The tool does not apply `robots.txt` to the endpoint; a disallow means an agent that follows it would not use the server |

**The robots checks across versions.** Through 0.5.1 a disallow to any of 18 tokens failed both checks; from 0.6.0 they grade as above. A `compare` of a run from before with one after can report these findings as changed for a portal whose `robots.txt` is the same; and a change in what is counted, with the status the same, is not reported (`compare` reads statuses).

**From 0.10.0.** `tasks --trace` and the `trace` command are new: an opt-in record of what was said in each trial (`trace.jsonl`), and one HTML page of it ([tasks.md](tasks.md), "A trace"). Without `--trace` a task run's files are what they were. `compare`: a run that detected no platform and a run of the same origin and target page that did are taken as runs of one portal (before, every change between them was listed as not comparable), with the note "the first run detected no platform". Its `access.robots-api` is compared only where `robots.txt` is what stopped it; a target that was not written whole is no known page. And a line says where the two catalogues declare different DCAT-US versions, since `catalogue.dcat-us-fields` can pass under either. `tasks`: `--reply-tokens N` sets the most one reply may be (default 4,096, as before); the `mcp` condition is `unavailable (portal-under-path)` where the target URL has a path and every tool shown takes the portal's address; a model's reply is waited for up to the request's 60 seconds, which start after any wait a provider asked for. `questions` generates three templates: `column-holder` is no longer made, and a file that holds one is still read and graded; questions generated before, with the same seed, can differ. `check`: an MCP call not made for a target with a path says so. The `dkan_mcp_server` profile names release 1.0.0-alpha8. The results schema (0.5) is unchanged.

**From 0.9.0.** `suggest` is new (see Suggest). `access.robots-api` gains `disallowed_to_this_client_at_portal` in its evidence: how many of the requests disallowed to this tool were at the portal's own origin. `suggest` drafts no `robots.txt` lines for a run made before it. Statuses and the results schema (0.5) are unchanged.

**From 0.8.0.** `check --test-disallowed-api` is new (see Options). In `report.md`, a distribution's row under "Items that did not pass" names the sampled dataset it is of; the terminal lists the checks by layer, as the report does. Item keys, statuses and the results schema (0.5) are unchanged, so `compare` of a run from before with one after reports none of this as a change; `access.robots-api` gains `made_despite_robots` in its evidence when the option was used.

**From 0.7.0.** A portal URL with a query or a user name and password is refused; earlier versions sent the query and dropped the credential. `report.md` states the count of each status and lists the row of a check that has one item; the summary of `access.robots` is worded anew (its status and evidence are as before). `compare` of a run from before with one after reports none of this as a change: statuses and the results schema (0.5) are the same. Where two runs asked for different pages, `access.robots-agents` is now set apart as a difference in coverage, as the other findings of the target page are.

Exit status: 0 when the run finished and the files were written, whatever the findings (also when nothing could be requested); 2 for a usage error (nothing is requested); 1 for an unexpected failure.

## Options

| Option | Meaning |
|---|---|
| `--out DIR` | Output directory (default `oac-results`). If it already holds results the run is refused before any request: choose another directory or remove them |
| `--platform auto\|dkan\|ckan` | The platform (default: detect it). A named platform is still confirmed with one request |
| `--sample N` | Datasets to look at (default 5; 1 to 20). A sample over 10 usually needs a larger `--max-requests` (about 20 requests, and 4 for each dataset); the run says so before it starts |
| `--seed TEXT` | Fixes which datasets are sampled. The same seed and catalogue give the same sample |
| `--same-sample RESULTS_JSON` | Look at the datasets and distributions an earlier run of the same portal sampled (a `results.json` of schema 0.2 to 0.5, or the directory that holds it, of a portal under the same path). `--seed` and `--sample` are then ignored. One that is gone is reported `not-tested (missing)`; nothing replaces it |
| `--allow-origin ORIGIN` | Another origin the run may request, as `scheme://host[:port]` (a separate download host, for example). Repeatable |
| `--allow-private` | Allow loopback and private addresses and plain `http`. For a local development site |
| `--max-requests N` | Request budget per origin (default 60; 1 to 1000) |
| `--interval S` | Seconds between requests to one origin (default 1). Below 1 applies only to a loopback address; for any other address the run uses 1 and says so. A longer `Crawl-delay` in `robots.txt` is followed, up to 10 seconds |
| `--vantage LABEL` | A label for where the run was made from (default `unspecified`). The tool does not record the machine's name or address |
| `--mcp ENDPOINT` | An MCP server's Streamable HTTP endpoint (`https`, or `http` with `--allow-private`). The tool runs the handshake and lists the tools; it calls none. Up to 80 more requests, to that endpoint only; a redirect is not followed. The endpoint's query string is sent and never written |
| `--mcp-generation auto\|handshake\|stateless` | Which generation of the MCP protocol to speak. `auto` (default) sends one `server/discover` request in the 2026-07-28 form: a server that answers it is spoken to without a handshake or a session; any other answer of the kinds an older server gives is followed by the `initialize` handshake (revisions 2025-11-25, 2025-06-18, 2025-03-26). Anything else on that first request ends the check there, without a handshake: a refusal, a demand for authentication, a redirect, a server error (5xx), a limit reached, or an answer this tool could not read to its end. If a server that does speak the handshake is reported that way, use `handshake`. `handshake` and `stateless` speak one generation and never the other |
| `--profile NAME_OR_FILE` | A profile paired with the `--mcp` endpoint or `--mcp-command` program: the name of one shipped with the tool (`dkan_mcp_server` for the Drupal module of that name, `ckan-mcp-server` for `ondata/ckan-mcp-server` 0.4.147), or a JSON file (a file with a shipped name is given as `./NAME`). A shipped profile matches the server version it was taken from: a server that lists another input schema for an approved tool is not called through it, and `mcp.profile` says so. The CKAN server refuses loopback and private portals unless its own `CKAN_PRIVATE_HOSTS` is set (pass it with `--mcp-env`). A profile holds: the tools that may be called, the exact input schema each must be listed with, and where each argument comes from. Format: [docs/profiles.md](profiles.md). A profile that cannot be used is a usage error. The run then calls the approved tools: at most 16 calls, never more than 40, each built by this tool from the profile's bindings. Nothing a server answers is put into a call, and no free text from the portal (a title, a description). **What is sent to the MCP server:** the identifiers of the sampled datasets and resources, the fixed search word, and, where the profile binds it (the CKAN profile does), the portal's origin, which asks the server to fetch from the portal. Checking an internal catalogue through an MCP server someone else runs discloses those to it. The origin is withheld for a plain-http portal without `--allow-private`, once the portal has refused this client, once its name has resolved to an address this tool refuses, and once the portal's request budget is spent (the walk is then `not-tested (budget)`; raise `--max-requests`). It is never sent where the target URL has a path, and that is then the reason given, whatever else would have withheld it ("A portal under a path", below). **It is also withheld where `robots.txt` keeps this tool from the portal's API:** on a portal whose `robots.txt` disallowed any API request this run set out to make (stock CKAN), no call that hands the origin to a server is sent, and those steps are `not-tested (robots-disallowed)`, as layer 4 is; the server's tools are still listed and judged. A profile that hands no origin over (the DKAN one: the server reads its own installation) is walked as usual. Where the origin is handed over, the server's own requests to the portal are not paced by this tool. The server resolves that name for itself and follows its own rules about what it fetches: this tool cannot hold it to an address or a rule, only decline to ask |
| `--mcp-hide-path` | Keep the endpoint's path out of every output, for an endpoint whose path is a credential. Results then identify the endpoint by its origin alone, and `compare` treats two such runs as possibly of different endpoints. Path segments that read as tokens are also removed wherever else they turn up; a code shorter than six characters is not caught outside tool names |
| `--mcp-command PROGRAM` | An MCP server to start and speak to over stdio, in place of `--mcp`: a program's name (looked up on `PATH`) or absolute path. **This runs local code with your permissions.** The tool confines what it sends to the program, how much it reads from it and how long it lives; it does not confine what the program does. No shell is involved. The program is started once, in your working directory, and it and every process it starts in its process group are stopped when the check ends (input closed, then `SIGTERM`, then `SIGKILL`, 2 s apart); a descendant that leaves the group is not covered. Its standard error is discarded. POSIX only |
| `--mcp-arg ARG` | One argument for the program, passed as given; repeat for more (`--mcp-arg=--flag` for one that starts with a dash). Arguments are never written to the outputs |
| `--mcp-env NAME` | The name of one environment variable to pass to the program; repeat for more. The program otherwise gets only `PATH`, `HOME`, `LANG`, `LC_ALL`, `LC_CTYPE`, `TZ` and `TMPDIR`. A name that reads as a model or cloud credential (`ANTHROPIC_*`, `OPENAI_*`, `AWS_*`, `GITHUB_*`, anything holding `TOKEN`, `API_KEY`, `SECRET`, `PASSWORD`, ...) is refused. Values are never written |
| `--ca-file PEM` | Authorities to trust in addition to the system's |
| `--validate` | Validate the first 20 datasets of the DCAT-US export against the schema of the version its `conformsTo` names (see `catalogue.dcat-us-fields`). Needs the `validate` extra (from a checkout, `pip install ".[validate]"`, which installs `jsonschema`; the package is not on PyPI); without it the run is refused before any request. Makes no request of its own: the schemas are in the package, and a reference to any other is an error, not a fetch. Two runs, one with and one without it, can differ on that finding for the same catalogue |
| `--test-disallowed-api` | Make this run's API requests to the portal though its `robots.txt` disallows them. **For a portal you operate, or with its operator's agreement:** the file is the portal's request to automated clients, and this sets it aside. Waived: a disallow of a request to the portal's own origin for the platform probes, the listing, dataset metadata, datastore queries, the SQL endpoint, the row limit and a data dictionary at the route the API gives one. Not waived: a data dictionary link a publisher pointed at some other route under the API; anything else the file disallows (the home page, dataset pages, downloads, `/data.json`, `llms.txt`); where a redirect leads, even from a waived request; another origin; `Crawl-delay`, which still paces every request; a `robots.txt` that could not be read, which still stops the origin; and any refusal (a 401, 403, 429, `Retry-After` or challenge page ends the run's requests as ever; the narrow "this resource needs a login" case is as before). `access.robots-api` and `access.robots-agents` read as they would without the option: the file still says what it says. `access.robots-api` adds how many disallowed requests were made (`made_despite_robots` in its evidence), `report.md` says so under "Limits of this run", each such request is marked in `requests.jsonl`, and `compare` notes a run made with the option against one without. With `--profile`, the portal's origin is still not handed to an MCP server where `robots.txt` disallows the API (those steps stay `not-tested (robots-disallowed)`); a profile that hands no origin over is walked over the sample the option made possible. `questions` and `tasks` do not take the option: a model's requests follow `robots.txt` |

## Aggregate inventory

```text
portalscope aggregates {dkan,ckan} [--ca-file FILE] [--json]
```

Phase 4b.1 measures native calculations on the local synthetic grant
fixtures used in the [compact study](compact-operations.md).
Start the corresponding fixture first. The two commands in the
[0.13.0 walkthrough](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/README.md#check-native-aggregate-operations) use the local
development certificates. Omit `--ca-file` if the system trusts the site.

| Fixture | TLS origin pinned to 127.0.0.1 | FY 2025 table |
|---|---|---|
| DKAN | `https://oac-dkan.ddev.site` | `4da477e4-3498-5c0a-bc7c-1de6b62b3521` |
| CKAN | `https://localhost:8443` | `81c04378-5c73-44b9-ab24-c78559b3e8e4` |

Each run uses Fetcher with GET, certificate validation, robots rules and
refusal handling. No redirects, DNS lookup, user-supplied query or site
changes. The loopback request interval is zero, subject to crawl delay.
The ceiling is 12 requests including robots and 1 MiB per response.

### Reading the evidence

1. **Advertised.** DKAN's query schema can identify an expression operator
   or the grouping route. CKAN's action help can name the distinct option
   or describe the SQL route. `operation` means a recognized operator or
   parameter and `route` means a general way to ask. `unknown` includes
   missing or unfamiliar descriptions. These are documentation hints.
2. **Source.** Check the exact total and three pages of 100, 100 and 2
   awards. A pinned SHA-256 covers the sorted award IDs, amounts and
   award types from [the generator](../tools/fed_sample.py). Missing,
   repeated or changed records prevent all six probes. The fixture has
   non-null amounts and unique award IDs. Other tables are outside this pilot.
3. **Query.** Each fixed operation gets its own request when available.
   The distinct count uses the exact total with one sample amount.
   Scalars request at most two rows and groups at most five so a surplus
   row is visible. `answered` means the result passed structural checks.
4. **Result.** `verified` also requires agreement with the local calculation.
   `mismatch` is a well-formed different answer. `invalid` includes
   incomplete groups, conflicting identifiers and malformed replies.
   `estimated` identifies an explicitly estimated total. `refused` marks
   a denied request and `untested` covers skipped or blocked probes.
   CKAN's explicit unknown SQL action marks that route `unavailable`.
   The remaining SQL queries stay untested and share that route finding.
   DataStore search remains independent. The tool never enables SQL.

### Local results on 16 December 2026

| Operation | DKAN route | CKAN route | Verified on both |
|---|---|---|---:|
| Distinct amounts | Group by amount | DataStore search with distinct | 200 |
| Sum | SUM expression | DataStore SQL | $96,494,500 |
| Average | AVG expression | DataStore SQL | $477,695.54 |
| Minimum | MIN expression | DataStore SQL | $13,000 |
| Maximum | MAX expression | DataStore SQL | $991,500 |
| Counts by award type | Group and COUNT award IDs | DataStore SQL | 45, 54, 45, 58 |

The four counts are Competitive, Continuation, Cooperative agreement and
Formula, matched by label regardless of order. Average uses decimal
rounding to cents with half cents rounded up. DKAN took 11 requests and
CKAN took 12. A separate loopback simulation disabled CKAN SQL and
verified distinct count while the five SQL operations were unavailable.

The default report is text. `--json` writes `portalscope/aggregate-inventory/1`
to standard output with the source check, description lookups, route,
query, result, reason and verified values. The average is a two-place
decimal string. No raw replies, arbitrary error messages or model data
are included. Exit 0 means six verified results, 1 means at least one
unverified result and 2 means a usage or configuration error.

The inventory supplies the table identity and calls each route directly.
It cannot establish whether an agent found, chose or received an operation.
Use the saved-run measurements below to follow those choices.

## Aggregate agent paths

```text
portalscope agent-paths [--native RUN] [--guided RUN] [--tools RUN] [--json] [--out FILE]
```

Read one or more saved grant trial directories offline. Each must come
from the same local fixture, model, questions, budget, prompt and tool
versions. Run the command separately for each portal, study round and
warning setting. Choose the flags from the experiment record.

| Flag | What the experiment offered |
|---|---|
| `--native` | Fetch alone |
| `--guided` | Fetch with guidance |
| `--tools` | Guided fetch plus the experiment's named operations |

The trace format does not enumerate tool offers. These flags are operator
declarations, including when the model ignored a tool. Both guided runs
must agree on guidance source and recorded guidance. The reader rejects
a recorded named call outside the tools setup. A supplied ID is part of
the question. A withheld ID means the question and recorded guidance do
not contain it. Metadata receipt establishes when the identifier reached
a subsequent turn. It cannot prove an agent used it.

The pilot accepts the six fixed FY 2025 study questions, including their
versions without the table ID, plus the original generated distinct-value
question. The older row-count control is excluded. A run must account for
every scheduled attempt, including stops and failures. Use a run directory
for path evidence. With only results, grades remain available and paths
are unknown. A corrupt recording or incompatible comparison exits 2.
A valid report exits 0 regardless of the grades.

The text table shows the first call, first exact call for the requested
operation, confirmed receipt and original grade. `--json` writes
`portalscope/agent-paths/1` with one record per attempt and ordered
events. Call and turn numbers start at one.

- `first_action` describes call one. `first_choice` names its operation
  if identifiable. `first_operation` is the earliest identifiable
  operation anywhere in the path. A page or metadata call can come first.
- `selected_call` marks the first identified request for the target.
  `verified_call` requires the correct result on that operation.
  The event's `exact` checks the operation actually chosen, so a correct
  sum cannot satisfy a request for an average.
- `delivered` requires a verified result followed by a confirming model
  reply. `received_turn` records that turn. `before_answer` additionally
  requires a final submitted answer consistent with the trace. A provider
  failure after dispatch leaves receipt unconfirmed.
- `direct` means one call with confirmed receipt of the verified result.
  `retry` records a later verified target following a confirmed earlier
  turn with a different operation, failed request or incorrect value.
  Simultaneous calls cannot establish a retry.
- `guidance_turn` and `metadata_turn` mark observed delivery when tracked.
  The report retains the original grade, call count and token accounting.
  Missing measurements are null. A null path finding means unknown.

Recognition requires a linked local GET, the expected route and either
a matching named call or a recognizable native query in the response.
Redacted queries, partial results and missing calls limit what can be
established. A successful grade never fills a gap. The reader exports
fixed labels and measurements. It can label the two known study models
and falls back to a generic label otherwise. It does not copy URLs,
free-form model names, question text, arguments or replies. It makes no
network or model requests.

The JSON `question` index starts at zero. Each entry in `schedules`
keeps the operation and table ID condition together, with correct,
confirmed and unknown counts by setup. `calls` counts charged tool calls.
`portal_requests` counts linked portal GETs. Incomplete paths, missing
links on a call that ran or uncertain dispatch make this count unknown.
`requests` counts model requests or scripted completions. Input, output
and estimated tokens are separate. Costs are for the selected attempt.

### Present aggregate paths

```bash
portalscope agent-paths --guided guided-run --tools tools-run --out paths.html
```

Use one setup to open Journey, or two or three for Compare. Both use
the CLI's measurements. Select a question and attempt, then select a
setup name to open that path in Journey. Select a call to see what
returned and whether a later turn confirmed delivery. Compare preserves
the selected question and attempt, including a skipped or failed one.
The first operation the reader can identify may come after call one.

**Present** starts with the first call. Use the arrow keys or the
buttons to reveal the exact result, delivery and original grade.
Escape returns to the full view. With JavaScript disabled, the page
includes the text report. Outputs are new, owner-only HTML files.

For private inspection with recorded reply excerpts, opt into Evidence
on one setup or a matched pair. Use a different setup on each side.

```bash
portalscope observe --include-trace --tasks guided-run --agent-paths guided \
  --after-tasks tools-run --after-paths tools --out private-paths.html
```

The setup flags accept `native`, `guided` or `tools`. Omit both after
flags for a single setup. This mode requires matching traces. It uses
the aggregate study's eligibility rules and cannot be combined with
ordinary portal-change comparisons, checks, repeats or a grant source.
Tool arguments and unrelated row-count controls are omitted. The file
can contain sensitive responses and answers even when Present hides
Evidence. Use the excerpt-free export for a stakeholder walkthrough.

See [the measurements and scripted walkthrough](aggregate-paths.md).

### Answer quality

```bash
portalscope observe --quality-demo --out quality.html
```

This standalone command takes no run or trace. It prints a summary and
creates an offline page with a text fallback. **32 replies** reconstructs
the response patterns in the [grouped grant study](aggregate-paths.md#when-the-facts-match-and-the-format-fails).
The numbered marks are illustrative. They do not identify original trials.
**Present** starts with the strict grade. Use ← and → to move through
the evidence and Escape to leave Present.

The same diagnostics appear automatically in `agent-paths`, its JSON and
HTML exports and private aggregate Evidence. **Answer quality** follows
the selected attempt in Journey or the matched setups in Compare.
Each card shows the attempt above totals for all scheduled attempts
on that question and setup. A skipped trial stays in the denominator.

| Measure | What it establishes |
|---|---|
| Strict grade | The original outcome, including a decline, limit or missing submission. Only a correct grade counts as accepted. |
| Facts | Exact agreement with the fixed grant answer. A complete wrong value is a mismatch. An ambiguous, partial or unavailable reply leaves facts unknown. |
| Format | Whether the reply follows the requested protocol, either a final `ANSWER:` line or one keyed JSON object. A bare list or labeled reply can match the facts and fail this check. |
| Delivery | Whether a later turn confirms receipt of the verified result for the requested operation. This does not establish how the agent used it. |

The additive `portalscope/answer-quality/1` diagnostic puts `quality` on
each trial and schedule side. Trial facts and format are true, false or
null. The shape describes the evidence without including reply text.
Each side reports strict successes and separate passed, failed and
unknown totals for facts, format and delivery. Compare like protocols
only. The original scores and limits stay intact.

#### Verified grouped answers

For the local FY 2025 DKAN and CKAN grant recordings, `agent-paths`
reports a separate acceptance decision on every scheduled grouped attempt.
Use the option that describes the recording, `--native`, `--guided` or
`--tools`. For example, with a saved run using named operations, run

```console
portalscope agent-paths --tools RUN --require-evidence --json --out decision.html
```

Select **Group counts → Acceptance** in the exported report. In Present,
use the left and right arrows to step through format, portal evidence,
facts and decision. Each setup shows the selected attempt and its totals
across all scheduled attempts. The report omits private trace excerpts.

The `portalscope/grouped-evidence/1` decision requires all of the following.

1. A complete final submission passes its recorded line or JSON format.
   Captured checks and the readable trace agree.
2. A single linked grouped call matches the local portal, pinned table,
   award type field and supported request pattern. The complete result
   agrees with the four reference counts. A recognized native fetch
   can qualify alongside a dedicated operation.
3. That result was sent to a later model turn before submission. A request
   or HTTP success alone cannot establish receipt.
4. Every submitted count agrees with the reference, including any zero.

The CLI reports both decisions by default. With `--require-evidence`,
exit 0 means all scheduled grouped attempts passed. Exit 1 means at least
one needs review, even if its grade was correct. Exit 2 indicates invalid
input or no grouped attempts. A consumer must honor the exit status or
per-attempt decision before releasing an answer. This offline check never
sends a prompt, retries a question or changes a recorded grade. It does
not apply to arbitrary tasks or authenticate the supplied recordings.

In JSON, `trials[].decision` gives `format_only`, `accepted`, the primary
`reason` for the decision and a separate `evidence` status. For example,
an invalid answer can also have `no-call` evidence. A conflicting source,
unconfirmed delivery and disagreement after delivery are separate cases.
A missing trace leaves receipt unverified. `call` and `received_turn`
identify the supporting call and first subsequent turn when available.
`retry_turns` counts additional turns with grouped queries, excluding
parallel calls on the same turn. An incomplete path has an unknown count.
See the [two-portal comparison](verified-evidence.md) for the measured
effect of the rule and the separate instruction given to agents.

#### Recover a missing grant query

`recover-grants` starts a real local follow-up for **one** complete recorded
attempt without a tool call, including a wrong, malformed or declined
answer. It never runs as a side effect of viewing a report. For example,
with Gemma 4 E2B already loaded in LM Studio and a matching CKAN recording,
run

```console
portalscope recover-grants RUN --platform ckan --model gemma --attempt 1 --ca-file ../oac-ckan/ckan-local.crt
```

- Choose `dkan` or `ckan` and `gemma` or `gpt-oss`. The model must match
  the recording and be available at the fixed loopback LM Studio endpoint
  on port 1234. The local fixture CA is optional if already trusted.
- Supply the original single-question FY 2025 grant run with the table ID,
  adapter guidance, `fetch-guided`, format metadata, data tracking,
  request log and complete trace. Attempts are numbered from 1. A prior
  tool call, mismatched identity, incomplete recording or changed source
  disqualifies the attempt. A format problem after receipt gets no query.
- The command independently checks all 202 source rows, then starts a new
  conversation using the same question and format. Only `grouped_counts`
  on the pinned table and `award_type` is available. The client allows
  one tool call, at most two model requests, no transport retries,
  4,096 tokens per reply, a 16,000-token reservation budget and 180
  seconds. A robots request and three source reads are additional to
  the agent query. No previous answer or correct counts enter the prompt.
- JSON on standard output preserves `before` and reports `after` with
  cost, queries sent, grade, checks and decision. Exit 0 means verified
  recovery, 1 means the new answer remains held and 2 means an input or
  setup check failed. The limit applies per explicit invocation. The
  command never edits the original recording or locks it against another
  invocation. A study must schedule each original attempt once.

See the [paired results](evidence-recovery.md) for both portals and models.

#### Recover a submission format

Use `recover-format` when a saved grouped answer has **confirmed evidence,
correct facts and invalid format**. This command makes one real LM Studio
request. It needs no running portal, certificate or source refresh.

```console
portalscope recover-format RUN --platform ckan --model gemma --attempt 1
```

Choose `ckan` or `dkan`, `gemma` or `gpt-oss` and a one-based attempt.
Use a single-question local FY 2025 grant run with the supplied table ID,
adapter guidance, `fetch-guided`, `--track-data`, `--trace`, a request log
and saved grouped format metadata. The matching local model must be
available on LM Studio's loopback port 1234. Both the ordered line and
keyed JSON protocols are supported.

PortalScope checks the saved result, delivery and original answer in
one reading of the recording. If eligible, the model receives a new
formatting instruction and only the previous submission as quoted data.
The client provides no tools, allows zero portal requests and disables
transport retries. Each explicit invocation allows one model reply of
up to 4,096 tokens with an 8,000-token reservation budget and 120-second
deadline. Viewing a report never triggers this command.

The JSON response keeps the original grade and receipt in `before`.
The `after` object reports factual preservation, format, grade, reason,
acceptance and costs. Exit 0 means all three checks passed. Exit 1 means
the new response stays on hold, including changed counts, unknown facts
or a failed model request. Exit 2 indicates ineligible or invalid input
or a setup error. The original recording is unchanged. The cap is per
invocation. There is no automatic chain of retries.

See the [format study](format-recovery.md) for the observed and controlled
results. A missing query has its own [evidence recovery command](#recover-a-missing-grant-query).

#### Recording grouped answers

Use [grouped questions](tasks.md#grouped-counts) with `tasks --answer-format line`
(the default) or `tasks --answer-format json`. These are prompt instructions.
The provider generates freely. No server-side JSON mode, automatic repair,
manual override or additional model request is involved.

| Grouped format | Prompt version | What earns a correct grade |
|---|---|---|
| `answer-line/1` | `1` | The original final-line string grader matches the ordered counts. |
| `category-counts/1` | `2-json` | One complete JSON object has the exact categories and the correct integer count for every key. |

New grouped questions in `results.json` and the trace's `asked` records
carry `answer_format` and `prompt_version`. The run and trace header say
`1+2-json` when both prompts occur. Unmarked questions keep prompt 1 in
these runs. Each complete grouped reply records two nullable booleans
under `answer_quality` in the trial, `facts` and `format`. The ordinary
report omits the labels, counts and raw reply. The optional private trace
can include all three. Older strict readers may reject the new fields.

The checks read up to 4,000 characters of a complete reply. A full ordered
list, one count per label or an exact keyed object can establish facts
independently of format. A single JSON fence or `ANSWER:` prefix around
an object can establish facts only. Extra control text, duplicate keys
and missing groups leave JSON facts unknown and fail format. Declines,
masked text, overlong replies and interrupted trials leave both checks
unknown. A valid zero is a count. Delivery remains a separate observation.
Saved checks take precedence over any cleaned or shortened trace excerpt.

CLI and Observatory comparisons require matching protocols. A version 1
recording without format metadata remains eligible for the same ordered
line. Its original grade is preserved. Historical private study runs
require their experiment manifest and are never relabeled from reply text.

For prompt version 1, `answer-line/1` checks the saved final reply.
It accepts exact numeric equivalents for facts, including a whole
number written as a decimal. A generated integer question still requires
integer syntax for format. Grouped facts require all four counts in
source order or one count per known label in any order. The reader
does not extract convenient numbers from prose. Earlier prose can leave
facts unknown even when the last line is valid. A missing or clipped
reply, conflicting evidence, explicit decline or stopped trial leaves
both checks unknown. For older recordings without captured checks, a results file alone cannot establish either.

**Format pilot** compares seven paired synthetic cases with four unequal
counts. The separate `category-counts/1` protocol requires a JSON object
with exactly one key each for Competitive, Continuation, Cooperative
agreement and Formula. Key order is free. Each value must be a nonnegative
integer below one trillion. Duplicate keys, extra or missing groups,
booleans and fractional values fail validation. An invalid object leaves
facts unknown. Delivery is unmeasured. These cases exercise validators
and give no estimate of model performance.

## Suggest

`portalscope suggest RUN [--out DIR] [--platform ckan|dkan] [--base-path PATH]` reads a check run's `results.json` (the file, or its directory) and writes drafts for the portal's operator to edit, into `--out` (default `oac-suggest`). It makes no request and does not read `requests.jsonl`. Both files are written or neither, and an existing file is not replaced. Each draft opens by saying what it is; what was not drafted, and why, is printed.

| File | Written when | Holds |
|---|---|---|
| `robots-draft.txt` | `access.robots-api` failed because `robots.txt` disallowed API requests to this tool, under the group for agents the file does not name (`User-agent: *`) | `Allow` lines for the read routes of the platform's API that this tool uses, one route each: `PATH$` and `PATH?`; or, where an identifier follows, `Allow: PATH/`, which admits what lies beneath an item too (its revisions, say), with a commented `# Disallow: PATH/*/` to take up if the file does not allow those today. No line of a draft closes anything |
| `llms-draft.txt` | `access.llms-txt` did not pass | An `llms.txt` skeleton: the origin, the platform and version, the same routes with an example each, the API description the portal advertises if it does, the crawl delay; `TODO` lines for the portal's name, what it holds, its catalogue, an MCP server, licence and contact |

- **The lines are candidates, not a policy.** Whom to admit is the operator's decision. Put the lines inside the `*` group and check them against the whole file: a longer `Disallow` there still wins, and a group that names an agent replaces `*` for that agent, so the lines do not reach it. To admit named agents only, copy the `*` group's rules into a group for them and add the lines there; the run does not hold the file, so no such group is drafted.
- **Not drafted** where only agents acting for a user were disallowed (the run does not record which group stopped them), where the only file that stopped this tool was another host's (after a redirect), where the file has a group naming this tool, where the run was made before 0.9.0 (it does not record whose file stopped the tool: `disallowed_to_this_client_at_portal` in the evidence of `access.robots-api`), or where the installation's path cannot be written into a rule literally (it is masked, or holds `*`, `$`, `%` or a dot segment).
- **Not covered by the lines:** where a redirect leads, another host, a data dictionary a publisher linked at some other route, downloads and dataset pages.
- **A run that could not detect the platform** (both probes disallowed, as on a stock CKAN) needs `--platform` and `--base-path` (`/` for the root of the host) together; the drafts then say the platform is the operator's word. They are refused for a run that recorded its own. A run made with `--test-disallowed-api` detects the platform and needs neither.
- **Nothing from the run is copied as text.** The origin, date, version, path and crawl delay are parsed and written anew or left out; no dataset title, summary or MCP address is written. The file is still a draft to read before it is published.
- Reads results of schema 0.5 from a `check` run; a run that is not complete is accepted.

## Trace

`portalscope trace RUN_DIR [--out FILE]` makes one HTML page (`RUN_DIR/trace.html` by default) of a task run made with `tasks --trace`. It makes no request, reads `trace.jsonl`, `results.json` and, where it is there, `requests.jsonl`, and refuses files that are not of one run. What a trace holds and what the page shows: [tasks.md](tasks.md), "A trace".

## Observatory

`portalscope observe [--checks DIR] [--tasks DIR] --out FILE` takes one or both saved
runs. The summary reads only results.json and uses question numbers and templates.
Each view identifies its own run. The inputs may concern different sites or times.
There is no combined score or claim of improvement. A skipped, cut or ungraded
trial stays outside the completed denominator.

Open the new owner-only HTML file in a browser with JavaScript enabled.
No server or external assets are required. The page accepts up to 10,000 findings
and items combined and 10,000 questions and scheduled trials combined, subject
to the reader limits and a 128 MiB page limit. Existing files are refused.
Treat the export as private, including identifiers, finding text and portal
locations. Review the contents before presenting. A saved run can be edited.
Only open HTML files you generated or trust.

### Compare saved runs

A comparison takes one declared change and one or both kinds of paired
recordings. This example includes an optional repeat of the original setup.

```sh
portalscope observe --change column-guidance \
  --tasks before --after-tasks after --repeat-tasks restored \
  --checks checks-a --after-checks checks-b --repeat-checks checks-a2 \
  --include-trace --change-path /api/3/action/datastore_search \
  --out comparison.html
```

- Choose `column-guidance`, `dataset-guidance`, `llms-txt`, `api-link` or
  `other`. This is the intended change. PortalScope cannot verify which edits
  were deployed or that the same note was tracked. Keep one intervention
  per comparison. See the [controlled procedure](validation.md).
- Pair `--tasks` with `--after-tasks` up to four times. First baseline goes
  with first changed run, second with second, and so on. Supply one
  `--repeat-tasks` per baseline or none. Select the model set to switch
  between independent comparisons. Incompatible runs open individually
  without a difference in scores. Check runs use their own selector entry
  and their own optional repeat. They never supply evidence of an agent grade.
- Results alone suffice. `--include-trace` opts into private replay for
  **every** task directory. Each must contain a matching trace. For
  `column-guidance` and `dataset-guidance`, measure the example on the table
  or dataset source respectively with [tracking](tasks.md#tracking-one-example).
  Missing or unrelated measurements stay unknown. A declared control, a
  missing example, a late example and an example cut from the input have
  different meanings. The trace records the source and match observations,
  without a phrase identifier. The separate grant snapshot export cannot
  be combined with comparison.
- With traces, `--change-path` counts sent requests, HTTP 200 responses
  and unsent attempts for one absolute path without a query or fragment.
  Use the encoded path as requested. For `llms-txt` the default is
  `/llms.txt`. Counts cover **all trials made for that access method**,
  including trials omitted from the common pairs. Missing or ambiguous
  attribution leaves counts unknown. The page omits request URLs. A
  successful request alone establishes neither delivery nor use.
- The terminal, script-free summary and interactive page share the Python
  comparison. Portal findings and differences in coverage are separate.
  A changed sample can prevent a finding from being compared. For agent
  tests the portal, model identity, judge, prompt and trial limits must
  match. Access methods are compared separately. Differences in run budgets,
  attempts or coverage are disclosed. Stale, ungradable, missing and changed
  questions cannot supply matched trials. Both commands now exclude an
  asked question without an answer fingerprint.
- **Common pairs** have the same question ID, answer fingerprint, method and
  attempt completed in every named task run of that set. A wrong answer or
  no answer is a completion. A limit, refusal, provider error, skip or
  ungraded trial is not. **Scheduled** counts every shared question and
  attempt for the two displayed sides. **Completed** counts each side's
  finished trials on that schedule. Delivery counts use that same schedule.
  A repeat narrows the common pairs without reducing the original schedule.
  The repeat panel compares the baseline and restored run on their own
  schedule. One repeat cannot establish a causal effect or a noise floor.

The ordinary single-run view stays available by omitting the comparison
options. Existing files are never overwritten. Review every included
recording before sharing. Present changes the layout only.

### Opt in to replay

Add `--include-trace` with `--tasks DIR` to include private questions, recorded
answers and tool excerpts. The command warns before reading the trace, uses
the same matched inputs as `trace`, and refuses mixed files, inconsistent
counts and unmarked gaps in call order. Digests detect a mismatch with the
recorded results or log. They cannot authenticate the source. With no request
log, HTTP details are unavailable. Request URLs from the log are omitted.
Call arguments require a recorded dispatch. Query values, escaped text and
some data fields can be masked. Excerpts may contain sensitive data even after
cleaning. Present changes visibility only. The export stays private.

Journey aligns recorded calls by ordinal across separate trials, independently
of time. A group shows calls requested together. A stop before the next call
can appear as an extra event after the charged tool calls. A trace cut leaves
the recorded outcome intact. Only observed events can be replayed. A refusal
by the client differs from a tool reporting an HTTP error. A result sent in a
later request need never have influenced the answer. For a scripted trial
these are simulated turns. The usage table includes judge usage, with estimates
separate from reported input and output. To inspect the underlying source data
or verify a model's explanation, consult the portal separately.

### Table data visibility

`tasks --trace --track-data FILE` records [row and column counts](tasks.md#tracking-data-visibility)
for matching DKAN and CKAN fetches and profile-decoded MCP row calls. Use it independently or with
`--track-guidance`. Export a saved run with the command below.

```sh
portalscope observe --tasks tasks --include-trace --out visibility.html
```

**Journey → Data visibility** opens on the first measured call of the
selected trial when available. The CLI and the text shown with scripts
disabled use the same measurements. **Evidence** shows all four steps,
the numbered request and the separately shortened trace excerpt. Select
**Explore this call** to return. In **Present**, use the left and right
arrows or the on-screen controls. Escape leaves the data presentation.

For a stakeholder walkthrough, start with the smallest-grant question
from the scripted DKAN fixture. Use **Present** and advance through both
calls. Each dot represents a count in the current unit. Filled dots show
what came back or fit. Hollow dots show the gap. Larger totals use a bar.

| Step | What to point out |
|---|---|
| Request | Call 1 asks for 10 rows. The requested limit and any limit reported by DKAN are separate. |
| Response | The portal returns 10 of 202 reported rows. Check whether the agent asks for another page. |
| Preview | All 10 values fit. On call 2, 202 rows return, but only 113 complete values fit in 20,000 characters. Try returning fewer fields. The CKAN fixture fits 112 values. |
| Delivery | A later reply confirms a follow-up turn. A budget can stop a prepared result before dispatch. Neither proves what influenced the answer. |

For matched recordings, choose **Compare → Data visibility** and a call
number. **Explore Before** and **Explore After** open the corresponding
call. Switch to **Baseline repeat** if included, or **Answer quality** for
the scores. Matching aligns questions, methods and attempts. Call numbers
only describe order. Check the requests and tracking configurations before
treating two counts as comparable. An improved preview can coexist with an
unchanged grade.

The reader checks order, trial, condition, visible paging parameters,
transport and dispatch against the recording. A missing request log,
clipped route or unclear media evidence can leave coverage unknown.
A filtered total applies to its query. An aggregate can return one row
and report 202 source records, so the viewer suppresses page ratios for
unknown query scope. It never adds pages or identifies hidden rows from
these counts. The [fixed minimum demo](#dkan-minimum-digital-twin) has
separate evidence for its source order and cutoff experiment.

### Guidance visibility

**Journey → Guidance** opens three positions per trial. Enter or click one
to inspect the supporting call or outcome in **Evidence**. Switch to **Calls**
for the original replay. In **Present**, start with one trial, reveal each
stage and optionally pin another recorded trial from the same question.
The diagrams refer to the selected trial. A pin is a visual comparison within
a run. Different access methods can change several things at once.

- **Discovery** shows identifiers supplied in question fields. A verified
  search route requires a complete search result in an earlier input and a
  matching dataset identifier on a later request. A search alone proves only
  the attempt. The log must match the trial, access method and task fetch.
- **Delivery** uses [optional tracking](tasks.md#tracking-one-example).
  A result must be included in a request with a confirmed next reply. A note
  in that input is available for decisions on that turn. For CKAN distinct
  questions, the deadline is the first sent `datastore_search` request with
  `distinct=true` and the requested resource and column. A sibling call from
  the same reply cannot use an earlier sibling's response. Without a matching
  query, delivery is measured against the next recorded reply. A late note
  cannot explain a previous action.
- **Interpretation** reports the next observed call, answer or decline and
  the grade separately. The replay preserves limits, failed requests,
  ungraded attempts and skipped trials. It makes no claim about intent.

Each line of `observe` output and the accessible table summarize one question
and condition across attempts. Completed includes correct, wrong and no answer.
Scheduled also includes interrupted, skipped and ungraded attempts. The
numerator is the same for both fractions. In-time and unknown counts are
independent of correctness. Untested conditions create no attempts. Summary
exports and older traces leave note visibility unknown. With scripts disabled,
the page includes a text breakdown and the same totals.

### DKAN minimum Digital Twin

```sh
portalscope observe --minimum-demo --out minimum.html
```

This standalone case accepts only a new output file. It reads no run, trace
or external source. The bundled page contains synthetic dollar amounts,
reconstructed positions and fixed findings from the
[16 December 2026 study](model-aggregates.md#why-gpt-oss-kept-reporting-16500-on-dkan).
It needs no network or model and includes a summary for browsers without
JavaScript. Other Observatory exports can contain private material.

1. **Response.** In all four baseline attempts GPT-OSS 20B requested
   10,000 records, received HTTP 400, then asked for 500. DKAN returned
   all 202 awards. Each dot represents one grant in award ID order.
2. **Preview.** After adding guidance, PortalScope limited the tool data field to the first
   20,000 of 35,213 characters. The zoom shows grants of $30,000 or less.
   The counts below it include all amounts. The first 113 complete
   amounts had a minimum of $16,500 on row 20 (G-2025-0020).
3. **Reveal.** The other 89 amounts include $13,000 on row 188
   (G-2025-0188). Move from 32,523 to 32,524 characters to include that
   amount. A value counts when its closing quote fits, even if the rest
   of the record continues. **Recorded limit** restores 20,000. This
   experiment changes only a calculation on the reconstructed prefix.
4. **Compare.** Four baseline replies gave $16,500. With five aggregate
   tools available, four replies gave $13,000. One attempt called the
   maximum tool before calling the minimum. The experiment changed the
   agent’s tools and left the portal and its data unchanged.

Use **Present** for a projector and Escape to return to **Evidence and
limits**. Left and right arrows change steps. On the slider they change
the length by one character. Home and End select zero and the full response.

The [fixture test](../tests/test_minimum_demo.py) pins the synthetic source
and regenerates all 202 positions. It starts with 1,003 characters before
the first record in the recorded fields-first layout, then serializes the
ordered DKAN records with quoted amounts. The study replayed both retry
forms against the unchanged fixture and matched the recorded lengths.
A clipped trace excerpt alone cannot establish these positions. The
reconstruction shows what was available to read. It cannot establish how
GPT-OSS reasoned or predict its answer with a longer preview.

### CKAN maximum Digital Twin

```sh
portalscope observe --maximum-demo --out maximum.html
```

This standalone export accepts only a new output file. It uses the
[pinned synthetic grants](../tests/test_maximum_demo.py) and fixed
findings from the [four-question study](compact-operations.md).
It reads no private trace or external file and needs no portal or model.
The page includes a text summary for browsers without JavaScript.

1. **Answer.** In round 2, attempt 1 with compact responses and page
   warnings, Gemma 4 E2B answered $977,000. Each column is a page of
   up to ten grants in award ID order, read from top to bottom.
   Mint dots show the 80 amounts received. The ring marks the highest.
2. **Pages.** Select calls 1 through 8. CKAN returned ten rows at each
   offset from 0 to 70 in steps of ten. All 80 amounts reached the model
   uncut. The page high covers only that call. The running maximum covers
   all calls through the selection. It rose from $715,250 on row 5 to
   $977,000 on row 14 (G-2025-0014) and stayed there.
3. **Reveal.** At row 87 the largest included award is still $977,000.
   Row 88 (G-2025-0088) raises it by $14,500 to $991,500. **Page 9**
   includes the first 90 records. **All 202** confirms the full maximum.
   These are source calculations. The recorded trial allowed eight tool
   calls and never requested page nine. It could have requested all 202
   rows at once, as the warning suggested. **Recorded 80** restores the
   original selection.
4. **Compare.** Across four attempts with warnings, two answers were
   wrong and two attempts stopped at limits. The featured attempt
   submitted a number. A separate attempt reached the tool limit.
   With five dedicated operations also offered, Gemma called the maximum
   tool first and answered correctly in all four attempts. The operation
   used existing CKAN SQL support. Only the experimental client changed.

Use **Present** to hide the evidence notes. Escape returns to the regular
layout. Left and right arrows change steps or adjust the focused slider
by one row. Home and End on the slider select 80 and 202. **Start again**
returns to the recorded answer. The case shows what reached Gemma, without
inferring its reasoning or predicting a different reply.

### DKAN zero-awards Digital Twin

```sh
portalscope observe --zero-demo --out zero.html
```

This standalone reconstruction uses [fixed measurements](../src/opendata_agent_check/observatory/zero.py)
from the [answer format study](answer-formats.md). Only a fresh output
path is accepted. The export contains no raw reply or private trace.
It needs no model, portal connection or source file.

1. **Answer.** In round 3, attempt 2, Gemma 4 E2B returned zero in
   all four categories. The reconstructed object has the required
   labels and integer values. Ask what a format check can establish.
2. **Trace.** The model received the table ID and had a grouped count
   tool available. It submitted its answer on the first turn without
   calling a tool. Select round 4, attempt 1. One grouped query
   returned all four counts and the next model turn matched them.
   This was an independent trial. We cannot infer why Gemma skipped
   the request or what a retry would have produced.
3. **Source.** Each mark represents a synthetic award in ID order.
   Select Competitive (45), Continuation (54), Cooperative agreement
   (45) or Formula (58) to isolate its records. **All types** restores
   the full table. Only the independent source is shown here.
4. **Compare.** Select any of the eight DKAN JSON attempts by Gemma.
   The number on each button is the sum of its submitted counts.
   **Format only** accepts all eight. **Require verified counts** also
   requires confirmed receipt and matching values. It would hold the
   three replies totaling 50, 2 and 0 awards. This is an offline
   simulation. No rule was enforced on the recorded attempts.

Select **Present** to hide the evidence notes. Use ← and → to change
steps, Escape to leave presentation mode and **Start again** to return
to the opening question. A text summary is available without JavaScript.

### Grant Digital Twin

The [scripted grant walkthrough](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/README.md#why-202-awards-have-200-distinct-amounts)
creates a matched source snapshot and two private HTML pages. To rebuild
the Twin separately, choose a fresh output name.

```sh
portalscope observe --tasks guidance-demo/run --include-trace \
  --grant-source guidance-demo/grant-source.json --out grants.html
```

The reader accepts only the synthetic FY 2025 CKAN grants from
[the fixture generator](../tools/fed_sample.py). It reads at most 64 KiB
plus one byte to detect overflow. It checks the resource, source version,
award order, recording digest, admitted questions, independent answer
fingerprints and request sequence. The fixture matches actual loopback hits
to the log and records a fixed query label for each task fetch. Ordinary
redacted URLs cannot establish those query values by themselves. Digests
help detect mixed files. They do not authenticate whoever supplied the run.

PortalScope groups the complete snapshot by whole-dollar amount. The browser
gets the aggregate counts, four matching award summaries and recorded call
references. It never loads the source file itself. In **Present**, move from
the first 100 awards to all 202, then group the amounts. For the guided script
the initial request returned 100 rows. For direct fetch it returned 202.
The distinct query returned one value and a separate total of 200. Source
positions describe the independent table in award ID order. They cannot
establish which rows reached an agent or influenced an answer.

An unreadable, reordered, stale or inconsistent snapshot disables row
highlighting and explains the gap. The remaining replay is available when
the recording itself is valid. Omitting `--grant-source` leaves the usual
Observatory export unchanged. This option does not collect real portal rows
or alter grading, prompts or model requests.

## What the tool will and will not do

- **One client.** Every request carries `opendata-agent-check/<version> (+repository URL)`. It never sends a browser's or another agent's name. Results describe this client, not agents in general.
- **Robots first.** `robots.txt` is read before anything else and applied to every request and redirect (RFC 9309, the tool's own parser). If it cannot be read, the run stops for that origin. One exception, only when asked for: `--test-disallowed-api` (Options).
- **No refusal is retried or worked around.** A 401, 403, 429, any `Retry-After`, or a recognised challenge page ends all requests to that origin for the run. To compare, load the same page in your own browser.
- **One narrow exception: "this resource needs a login".** On a request for dataset metadata, a datastore query, the SQL endpoint or a data dictionary, an answer that is plainly the application's own (a 401 with `WWW-Authenticate` and an empty or JSON body, or CKAN's JSON authorisation error at 403) is recorded as `refused (auth-required)` and the run carries on. That URL is not requested again and no credential is ever sent. The third such answer from an origin stops it. A DKAN site that answers with Drupal's HTML login page is treated as a refusal.
- **It stays on the portal's origin.** A link or redirect to another origin is not followed unless that origin was named with `--allow-origin`. Loopback, private and link-local addresses are refused unless `--allow-private` is given; the connection goes to the address that was checked.
- **GET only to the portal.** (The MCP endpoint, when one is named, is the one place a POST goes for `check`, and a DELETE to end a session the server opened. `tasks` also POSTs to the model provider it was given, with that provider's key.) No cookies, no credentials for the portal, no proxy from the environment. Identifiers from the portal are checked before they are put in a URL; the SQL check sends one fixed query. A URL whose path holds `.`, `..` or an empty segment is not requested, because a server would serve another path than the one `robots.txt` was checked against.
- **Paced as the site asks.** One request a second by default; a `Crawl-delay` in `robots.txt` for this client is followed up to 10 seconds, so a run of a stock CKAN can take ten minutes.
- **Bounded.** A request budget, pacing, a redirect limit, a size cap, and a deadline for each hop (a redirect starts a new hop).
- **The portal URL holds no query and no credential.** `check`, `questions` and `tasks` refuse a URL with a `?` or with a user name or password before its host (exit 2, nothing requested, nothing read or written). A query would be sent to the portal, which can repeat a value from it in text this tool writes; the tool sends no credential. A portal that can only be reached with a query in its address cannot be checked. An `--mcp` endpoint may still carry a query: see `--mcp` for how it is written.
- **Redacted output.** URL userinfo, query values (except paging and shape parameters such as `limit`), authentication headers and cookies are removed from everything written or printed. Response bodies, dataset titles and descriptions, and rows are not written. A secret with no marker in free text (a portal's error message, say) cannot be recognised; keep that in mind before sharing output.
- **MCP.** With `--mcp` the tool POSTs `server/discover` (unless `--mcp-generation handshake`), then for an older server `initialize` and `notifications/initialized`, then `tools/list`, to the one endpoint named, answers a server's own requests with an error, and ends the session. Without `--profile` it cannot send `tools/call`; with one, it sends only calls the profile's bindings produce, for tools the server lists with exactly the schema the profile expects. A refusal on the portal stops MCP requests to the same origin, and the reverse. Of what a server sends, only counts, sizes, timings, fixed words and plainly shaped tool names are written; never a row, a title or an error's text.

- **A model's tools are the client's.** In a task run a model can GET URLs on the portal's origin and call the MCP tools a profile approves, under the same robots rules, budget, pacing and refusals as a check. Portal and server text reaches it as labelled data. No question text, expected answer, prompt or model reply is written to `results.json`, `report.md` or the terminal; `requests.jsonl` holds the URLs a model asked for, which are its own words.

Limits worth knowing:

- A tool call can change a server. That a profile's tools only read is the operator's statement; the tool cannot verify it.
- The walk's answers are compared with the portal's API only for the first five rows, the total and the field names of at most two resources, and only where the profile states the call is comparable. Everything else a server returns is unchecked.
- In the 2026-07-28 revision this tool opens no subscription, so a change to the server's tool list during the (short) session is not seen; it declares no client capability, so a tool that asks for input before finishing is reported as a call that did not complete; and tools whose arguments are mirrored into HTTP headers (`x-mcp-header`) cannot be approved by a profile.
- What an MCP server does behind its interface is not observed: its own requests to the portal, its caching, and what a tool does when called.

- Challenge pages are recognised by a short list of vendor signals (`fetcher.py`); one that is not on the list is reported as an ordinary response.
- Results over a sample say nothing certain about the rest of the catalogue.
- **A portal under a path.** Give the URL the portal is installed under (`https://HOST/data/`): its path is put before every API path, dataset page and `/data.json` (which is also asked for at the root of the host when it is absent under the path). `robots.txt` and `llms.txt` are read at the root of the host. Where nothing under that path answers as a platform, the root is tried once, and `api.platform` says where the platform was found. A path between the two is not tried, so give the installation's own path, not a page beneath it. Where the target URL has a path, MCP tools that take the portal's address are not called, wherever the platform was then found: a profile hands them the origin alone. For `tasks`, the `mcp` condition is then `unavailable (portal-under-path)` where every tool a model would be shown is such a tool. For `check`, each step they would have made is `not-tested (error)` and says so (`the call was not made: the target URL has a path, and a profile hands a server the portal's origin alone`).
- `api.error-names-columns` reads the error's text for the table's column names; it can be wrong for a table whose column names are ordinary words of the message. `mcp.error-names-columns` does the same where the profile has no rule for the error's list.


## Six-table grant benchmark

Use a repository checkout with the project installed. The benchmark uses
the PortalScope solver and provider from a separate research command.
It does not modify workspace history, launch other models, or write to
either portal. To see the reference results or export the data offline,
run the following from the repository root. The export directory must be new.

```sh
python -m tools.grant_benchmark
python -m tools.grant_benchmark --export grant-inputs
python -m unittest tests.test_grant_benchmark
```

Each numbered input has a CSV, a DKAN dictionary and a CKAN DataStore
payload. Publish only the data and the matching field note. Keep the
answer key out of the portal. The DKAN dataset identifier is
`dataset-portalscope-v1-01` through `dataset-portalscope-v1-06`, with
one CSV distribution per dataset linked to the corresponding dictionary
`portalscope-v1-01` through `portalscope-v1-06`. On CKAN use one resource
per numbered payload with the indicated types and notes. The local run
pins the twelve resulting resource IDs in `tools/grant_portals.py`.
A fresh installation needs its own verified IDs in the same order.

| Input | Scenario | Source rows | FY 2025 USD rows | Awards | Distinct known amounts | Explanation |
|---|---|---:|---:|---:|---:|---|
| 01 | Unique amounts | 202 | 202 | 202 | 202 | Every award has a different amount |
| 02 | One triple | 202 | 202 | 202 | 200 | Three awards share one amount |
| 03 | Several groups | 202 | 202 | 202 | 196 | Groups of two, three and four lose one, two and three respectively |
| 04 | Missing amounts | 202 | 202 | 202 | 200 | Two awards have no amount |
| 05 | Copied IDs | 202 | 202 | 200 | 200 | Two repeated records describe existing awards |
| 06 | Other years and currencies | 202 | 198 | 198 | 196 | Four rows are outside scope. Two pairs remain |

An award is one distinct `award_id` within fiscal year 2025 and USD.
An unknown amount leaves the award in the denominator. Distinct values
exclude nulls. Record copies add no awards. An ID with conflicting
amounts in scope invalidates the reference. Among known amounts, a
group of size *n* adds *n − 1* to the difference. Missing amounts each
add one. The checker accepts zero as a real amount.

### Repeat the experiment

Use the registered local DKAN and CKAN fixtures, the local CA bundle at
`private/observatory/live-sites/local-ca.pem` and LM Studio listening on
loopback port 1234 with `google/gemma-4-e2b` and `openai/gpt-oss-20b`.
The following opt-in run starts 288 trials, with up to four concurrent
contexts. Archive any previous private run directory before repeating.
The second command only replays the saved outcomes.

```sh
python -m tools.run_grants six-grants-v1 --run-local-models
python -m tools.grant_results
```

The runner creates `private/observatory/six-grants-v1` with restricted
permissions. It stores redacted submissions for private review. Do not
publish that directory. The replay command emits fixed labels and counts
and stops on missing jobs or inconsistent grades. Each job reads a fresh
snapshot through the pinned portal adapter, verifies every row against
the generated input and checks the exact published field note. Query
errors stop the run. A missing answer earns no credit.

Both arms offer the same tools. The restricted `fetch` retrieves only the
selected amount note. Auto also quotes it as untrusted data in the initial
question. Observe requires the agent to request it. Direct and Guided
differ by the adapter's API guide. The duplicate lookup supplies the
complete scope-aware summary. These trials measure whether a model
obtains and uses that summary. They cannot show whether the model can
write the filters or discover an unrestricted API on its own.

A trial gets at most eight tool calls and twelve turns, including at most
one additional submission after a failed evidence or calculation check.
The agent retains the question and tool history and gets a generic
reminder. The first draft and specific errors are omitted. The model
sees a JSON skeleton. A complete citation requires delivery, both counts
and all award IDs from one repeated amount, or explicit null and an
empty ID list when none repeats. The executed recommendation must count
distinct award IDs and predict the correct result. The format score
checks the expected object shape and supported field and operation
names. Case-insensitive operation scoring is an offline diagnostic
only. An independent reading of the prose is reported separately in the
[study](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/phases/live-workspace.md#six-table-grant-benchmark).

## Independent API discovery

This experiment uses the same six installed tables, question,
grading and review opportunity as the six-table benchmark. It starts with
the platform and public dataset ID. Agents must find the table themselves.
It measures a specific path from a known dataset, with no search across
unrelated datasets or websites. The [workspace](#multi-model-discovery) and checkout commands use the same runner.

| Condition | What the model receives |
|---|---|
| Native | A GET tool, a 100-row page cap and the instruction to verify the full scope |
| Guided | Native plus endpoint templates, ID location, filters, offset instructions and field meanings |
| Optimized | Guided plus a verified scope-aware summary after the table has been delivered and the model supplies its ID |
| Continuation | Separate guided repeat with a client-generated relative next-page URL or null on the last page |

The adapter accepts a limited set of API paths for the selected fixture.
DKAN supports the API description, exact search, dataset metadata with
and without reference IDs, and queries by distribution or dataset and
index. CKAN supports version and help requests, package lookup, exact
search and DataStore search. Only supported filters on currency and
fiscal year are accepted. Unsupported routes, arguments and IDs consume
a tool call without making an HTTP request. A refusal can reflect coverage
of the adapter. It does not establish that the portal lacks an endpoint.

The adapter rebuilds each request for a fixed loopback origin. It checks
response identity, echoed queries, totals and every delivered cell. The
model receives compact JSON projections. Startup checks read the entire
fixture and verify its original field note, which refers to a special
tool. Neither the note nor these checks count as evidence. Only the
optimized condition offers that tool, computed from the verified snapshot.
A next-page link preserves accepted filters and advances by actual rows
returned. The model must request it.

Use the local fixtures and CA described above. Load the matching LM Studio
model on port 1234 before each invocation. Run from the source root in
a development environment. The five keys are `gemma` (Gemma 4 E2B),
`oss` (GPT-OSS 20B), `g31` (Gemma 4 31B), `o120` (GPT-OSS 120B)
and `qwen` (Qwen3.8 27B). The exact identifiers are in
[`MODELS`](../src/opendata_agent_check/discovery/run_discovery.py). Each invocation runs up to four
contexts concurrently. Complete all five base runs before the follow-up.

```sh
# Substitute each key for gemma in turn. Each base run has 36 trials.
python -m tools.run_discovery gemma --run-local-model
python -m tools.discovery_results --progress
# After the five base runs, replay 180 trials and write the base report.
python -m tools.discovery_results
# Repeat this command once per model for the 12 additional trials each.
python -m tools.run_discovery gemma --run-local-model --continuation
# Replay all 240 trials and write a separate matched comparison.
python -m tools.discovery_results --continuation
```

Use `--resume` with the runner to validate completed cells and fill gaps
after an interruption. A completed failure stays recorded. Keep
`private/observatory/native-grants-v1` local. It includes redacted
submissions and delivery history. The generated `comparison.html` and
`metrics.json`, or `comparison-linked.html` and `metrics-linked.json`,
contain aggregate counts and fixed labels only. Replay checks identities,
timing, coverage and grades against the fixed schedule. It assumes trusted
local storage and cannot authenticate edited source records.

Full coverage requires every in-scope source row, including copied records.
Overlapping pages count once. A summary is a second way to deliver complete
evidence. Only results included in a subsequent request to the model count.
The final structured answer must have both exact counts, a complete example
or correct absence, and a correct distinct-award-ID method and prediction.
The report separates these checks from format and leaves prose ungraded.
A single trial per combination supports diagnosis. Repeat observations
before using small differences to choose a model or portal.

### Separate scheduling check

To isolate the effect of simultaneous requests, repeat all 12 guided
trials for one model with a single worker. Each trial still has a
120-second model call deadline and a 360-second solver budget. There
are no next-page links or summary tools in this check. The example
uses Qwen. Run the reporting command after completing both previous
comparisons.

```sh
python -m tools.run_discovery qwen --run-local-model --serial-guided
python -m tools.discovery_results --continuation --serial-guided qwen
```

The runner stores these observations separately under `serial-guided`.
The combined report and metrics use the suffix `-linked-serial-qwen`.
Compare timeouts, evidence and passes against the same model's original
guided cells. A repeat at a later time can also reflect sampling, task
order and server load. It does not establish the ideal concurrency.
