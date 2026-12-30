# PortalScope

**AI Agent Observatory** · [Project intent](INTENT.md)

[Source code](https://github.com/dcgoodwin2112/portalscope) · [Report an issue](https://github.com/dcgoodwin2112/portalscope/issues)

PortalScope shows how AI agents find, read and use open data on DKAN and CKAN portals.
Run checks against a portal, test whether an agent can answer questions from its data,
and [replay a saved run](#present-a-saved-run-offline) to show stakeholders where an
agent succeeded or got stuck. Each finding includes evidence you can use to decide
what to fix and test again. See the [roadmap](ROADMAP.md) and [current plan](PLAN.md).

Use **New check** to scan a portal. **Questions** opens saved sets
and trial setup. **Runs** shows live work, **Evaluations** connects
repeats to a baseline, and **Reports** lets you find decision reports
or filter standalone regression checks by outcome. **Tools** groups specialist studies and
evidence review. The [CLI equivalents](src/opendata_agent_check/workspace/guide.md#find-work-in-the-publisher-workspace)
use the same workspace.

On a targeted check, use **Review wording** for a
[description test](src/opendata_agent_check/workspace/guide.md#plan-a-description-test)
or **Review counts** for an [annual count proposal](src/opendata_agent_check/workspace/guide.md#review-an-annual-count-proposal).
Both work offline with evidence you supply. The CLI equivalents are
`workspace metadata-plan` and `workspace summary-plan`. Only publishers
may choose to apply, deploy or restore changes.

Use the [publisher decision checklist](docs/publisher-handoff.md) for a
complete handoff, including what can be verified offline and which
decisions still belong to the publisher.

To repeat a fixed set of questions, open **Evaluations** in Observatory
or use [named evaluations](src/opendata_agent_check/workspace/guide.md#named-evaluations)
in the CLI. Review the question selection, portal access and limits,
then compare each repeat with the same baseline. Use a
[regression check](src/opendata_agent_check/workspace/guide.md#check-a-named-repeat-for-regressions)
to set limits on coverage and lost answers for each method. The check
runs offline and can save a separate regression report.

Before testing an edit, [measure repeat variation](src/opendata_agent_check/workspace/guide.md#measure-variation-without-a-portal-edit)
in Evaluations or with `portalscope workspace variation REPEAT_ID`.
Choose up to four saved repeats that you believe were unchanged. Compare
shared attempts and see whether equal totals hide gains and losses. This
offline view does not alter your regression gate.

After an edit, [compare a portal change](src/opendata_agent_check/workspace/guide.md#compare-a-portal-change)
in Evaluations or use `portalscope workspace intervention EDIT_ID --change title --control CONTROL_ID`.
Add a second unchanged or restored run to see whether the edited score
moved farther from baseline than either control.

To explain the results, [create a decision report](src/opendata_agent_check/workspace/guide.md#create-a-decision-report)
in Evaluations or use `portalscope workspace decision EDIT_ID --change title --min-coverage 100 --max-losses 0`.
Include controls when available. The report shows whether the edited run
meets the limits and how much evidence supports a comparison with controls.

To test a dataset title change, [compare repeated source choices](src/opendata_agent_check/workspace/guide.md#compare-repeated-title-edits)
against unchanged data in the CLI or open **Review title tests** from
Tools or Reports. Save a standalone report with the matched results,
control variation and gaps in the evidence.

**0.13.0 preview** · [GitHub releases](https://github.com/dcgoodwin2112/portalscope/releases) · [Changelog](CHANGELOG.md) · [Tested installations](docs/evidence.md)

Verify findings against your own portal before making changes.

## From a finding to a decision

The [publisher workflow](src/opendata_agent_check/workspace/guide.md#from-a-readiness-finding-to-a-decision-report)
is also in `portalscope workspace guide`. Start with a readiness scan.
**Before making an edit**, use **Test with an agent** on the finished
check, verify the questions and save a finished test as an evaluation.
Repeat unchanged, make one change in your CMS, then repeat again. Use
**Evaluations → Review → Create decision report** to see what changed
and how much evidence you have. The synthetic starter stays separate.

In 0.13.0, [plan a comparison](src/opendata_agent_check/workspace/guide.md#plan-a-comparison)
before repeating an evaluation. Save an order and limits, review each step
and see missed steps alongside the decision. The built-in example runs
independently of this feature.

### Upgrading an existing workspace

Finish a series before upgrading. Stop the server and back up the whole
workspace directory, including hidden files. Keep the original backup
private and use a copy to rehearse an upgrade. Do not open an upgraded
workspace with an older version.

A named repeat requires the same
PortalScope version as its baseline. Historical pairs and saved reports
remain readable. In 0.13.0, [start a new series](src/opendata_agent_check/workspace/guide.md#continue-after-a-portalscope-upgrade)
from the prior evaluation in **Evaluations → Review** or preview
`portalscope workspace rebaseline ID --purpose future --dry-run`.
Review the new test before saving a fresh baseline. If the change was already made, restore
and verify the original state first or limit the new evaluation to
future changes.

## Try the Observatory

For the 0.13.0 preview, put `portalscope-0.13.0-py3-none-any.whl`
and its matching `SHA256SUMS` from [GitHub releases](https://github.com/dcgoodwin2112/portalscope/releases)
in an empty directory. If you are testing from source before the preview
is published, install the checkout with `python -m pip install .` in
a fresh Python 3.11+ virtual environment and skip the wheel commands.

From the wheel directory on macOS or Linux, use Python 3.11 or later.
On Linux substitute `sha256sum -c SHA256SUMS` for the first command.
Back up an existing workspace before upgrading.

```sh
shasum -a 256 -c SHA256SUMS &&
python3 -m venv .venv &&
. .venv/bin/activate &&
python -m pip install --no-index ./portalscope-0.13.0-py3-none-any.whl &&
portalscope --version
```

Run `portalscope serve`. Open the loopback address and enter the private
one-time code from the terminal. Select **Try the example**. In a workspace
with prior results, start from **Runs → Getting started**. Inspect the
missing API link, choose **Simulate change and retest**, then download the
example report. Press Control-C to stop the workspace.

For the same exercise without a browser, run

```sh
portalscope workspace starter --stage before
portalscope workspace starter
portalscope workspace starter --format html --out synthetic.html
```

Open the new HTML file offline. The API link finding changes and the
scripted count stays the same. No real site or model is used. Example
results never enter the history of real assessments. See the
[acceptance exercise](docs/first-use.md) to check your installation.

## Try a full scan from a checkout

Use a disposable local portal to explore the workflow without a model
or a public site. From the checkout, create a virtual environment and
start the fixture in your first terminal.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/python tools/fixture_portal.py dkan 8765
```

In a second terminal at the same checkout, start the Observatory.

```sh
.venv/bin/portalscope serve --local http://127.0.0.1:8765
```

Open the printed loopback URL, enter the one-time code from that terminal,
choose **New check**, the registered site and **Start portal checks**. The sample
includes intentional gaps. Select one failed check to see the supporting
evidence. Stop both processes with Control-C when finished.

![PortalScope showing coverage, catalogue checks and a missing API link on the DKAN fixture](docs/images/readiness.png)

[View the setup screen](docs/images/setup.png) · [Use the CLI](#run-from-a-terminal-or-an-agent-session) · [Check dataset suitability](src/opendata_agent_check/workspace/guide.md#check-dataset-suitability) · [Compare suitability and answers](src/opendata_agent_check/workspace/guide.md#compare-suitability-and-answers)

## Install

Python 3.11 or later. The core uses only the standard library.

If you installed the former `opendata-agent-check` distribution in this environment,
uninstall it before installing PortalScope. Both distributions use the same Python
module. The new installation provides `portalscope` and the original
`opendata-agent-check` command for existing scripts. Saved runs still work.

```bash
pip install .
```

From a source checkout, without installing: `PYTHONPATH=src python3 -m opendata_agent_check check ...`.

One optional extra: `pip install ".[validate]"` adds `jsonschema`, for `--validate` (below). Nothing else needs it.

## Run from a terminal or an agent session

On macOS and Linux, the terminal and Observatory share the same private
workspace, run IDs, evidence and reports. Start with an approved public
HTTPS home page in SITE. Read the scan's `data.id` into RUN_ID.

```sh
portalscope workspace capabilities
portalscope workspace scan "$SITE" --sample 5 --budget 60 --compact --jsonl
portalscope workspace report "$RUN_ID" --format html --save --out readiness.html
```

Check the final JSON envelope before continuing. A scan that records
no HTTP response returns `blocked` and stops the study. Compare finished
local model tests with `portalscope workspace compare A B --models --compact`.
In Observatory, select the two tests in **Compare** and choose **Compare models**.

Use `portalscope workspace guide` for the installed
[operator guide](src/opendata_agent_check/workspace/guide.md). It covers
local grants, question imports, private grading, multi-model trials,
Discovery, comparisons and reports. The [agent quick start](docs/agent-operations.md)
includes optional skill setup for Codex and Claude Code and the standalone
file-based commands. The dashboard can open the same store later. For
simultaneous use, start `portalscope serve --attach-cli` and pass
`--attach` to the workspace commands. Only enable attachment on a trusted
account. Other processes running as that user can operate the workspace.

The [local procurement study](phases/procurement.md) uses the same
workspace commands to compare direct and guided access on DKAN and CKAN.
It includes synthetic amendments, cancellations and repeated payments,
an offline answer check and portable reports. The [view comparison](phases/procurement-views.md)
repeats the business questions on contract snapshots and deduplicated
payments with fresh raw controls. The [annual-amendment study](phases/annual-amendments.md)
repeats the guided calculations three times and tests a dedicated table
of signed changes. The [verified procurement study](phases/verified-procurement.md)
pairs fresh fetch-only trials with optional PortalScope counts and signed
sums over verified records. The workspace records the scope, selected IDs,
calculation and final answer agreement. The [four-way scope study](phases/procurement-scopes.md)
adds **Explain procurement scopes** (`--scope-guide`). Enable it alone
to give models the business rules or combine it with `--aggregates` to
offer verified execution with those same definitions. The
[transfer study](phases/procurement-transfer.md) repeats all four
conditions on Birch and Willow with the same wording and limits. Use
**Sampling options** or `workspace questions --sample-seed 1` to select
a repeatable alternative to the default sample. The
[glossary comparison](phases/procurement-glossaries.md) tests
`--brief-scope-guide` against the full glossary with fetch alone.
The [operation discovery study](phases/procurement-discovery.md) starts
with a portal URL and a business question. The model chooses its source
and can follow PortalScope calculation links when available.
The [native publication follow-up](phases/procurement-native.md) reads
the same operations from DKAN dictionaries and CKAN resource descriptions.
It compares first answers with one targeted opportunity to continue.
The [receipt and payment study](phases/procurement-receipts.md) compares
signed net totals, generic and targeted retries, distinct contract counts
and grouped payment counts.
The [grouped payment follow-up](phases/grouped-payments.md) separates
correct counts from JSON compliance and tests one tool-free retry on
four ledgers.
The [catalogue experiment](phases/catalogue-payments.md) compares
dataset summaries and an extra JSON instruction. Open **Tools →
Saved study** or run `portalscope workspace payments` to explore
the same saved trials without a model or portal connection.

**Targeted evaluations** let you browse a completed check's catalogue,
select specific datasets and resources and reuse them for questions.
Expand **Choose datasets** and follow its link, or run a [targeted scan](docs/reference.md#targeted-dataset-selection)
with `workspace scan "$SITE" --dataset HANDLE`. Review the selection
receipt and compare bounded metadata on a repeat.

**Independent source choice** tests whether an agent picks the right
table before answering a row-count question. Open **Test source choice**
on a targeted scan or run [workspace find-source](docs/reference.md#independent-source-choice).
A scripted first-card control is available without a model.

On a new completed scan, choose **Check suitability** to check a user's
requirements against individual resources. Inspect format, API and file
access, update frequency, freshness, status and scope. Save a summary
without contacting the portal again. The [same CLI workflow](src/opendata_agent_check/workspace/guide.md#check-dataset-suitability)
starts with `portalscope workspace suitability RUN --format csv --access api`.
After a publisher edit, choose **Review retest settings** to reuse the sample.
[Compare saved scans](src/opendata_agent_check/workspace/guide.md#verify-a-publisher-change)
by adding `--baseline EARLIER` to the later scan's suitability command.
Select **Save as profile** to reuse a set of requirements across portals.
The [profile guide](src/opendata_agent_check/workspace/guide.md#save-and-reuse-requirements)
covers the matching commands, private storage and report contents.
For targeted scans, [compare suitability and answers](src/opendata_agent_check/workspace/guide.md#compare-suitability-and-answers)
from a named evaluation. See which resources met the profile, which
questions agents answered correctly and where attempts went missing.

On completed portal checks, expand **Publisher fixes** to inspect the
finding behind a suggestion, then rerun the same sample after
editing. In a registered native payment or inspection study, review
the exact metadata changes and choose **Set up matched retest**. Agents
can run `portalscope workspace optimize RUN_ID` and export a proposed
study from the [CLI](docs/reference.md#publisher-optimization).
The [benchmark](phases/publisher-optimization.md) measures each change
against the original publication.

For a [live payment comparison](phases/live-procurement.md), choose
**Discovery → Payments & inspections** or use `portalscope workspace procurement`.
With the registered synthetic DKAN and CKAN sites, compare links, titles,
[concise descriptions](phases/concise-payments.md) and full summaries.
Track when the agent is offered a calculation, selects it and gets sent
a result. Filter by model, site and ledger, inspect retries and save a
report. Choose **Unfamiliar ledgers** and **Test neutral continuation**
to measure whether a single follow-up helps an agent resume work after
an early answer. Choose **Test tool-name recovery** to compare stopping
on an invalid name with allowing one fresh call. Inspect the original
failure, subsequent evidence and final grade in the
[recovery study](phases/payment-tool-recovery.md). To test both options
together, choose **Add recovery to neutral continuation**. Compare the
[combined policy](phases/combined-payments.md) with continuation alone,
including early answers, the order of messages and the extra requests.
The **First pass** panel separates evidence discovery, factual accuracy
and formatting from final answers reached with help. Select **Unfamiliar
ledgers → Study condition** to [compare native portal changes](docs/reference.md#independent-discovery-and-native-metadata)
using the same agent policy. See the [publisher experiment](phases/publisher-discovery.md).
Choose **Facility inspections · title test** to compare published titles
across three annual files. Choose **Payments · documentation placement**
to move one verified calculation note between the catalogue, dataset
description and operation menu. The [study guide](docs/reference.md#inspection-titles-and-documentation-placement)
covers the controls and local setup. See the [experiment](phases/inspection-placement.md).

**Reply diagnostics**
separates terminal malformed replies from refused calls. See
the [CLI setup](docs/reference.md#live-payment-discovery) and the
[diagnostic study](phases/payment-diagnostics.md).

## Run checks in your browser

On macOS or Linux, start the local workspace once.

```bash
portalscope serve
```

Open the loopback address printed in the terminal and paste the one-time
code. Enter a public HTTPS portal URL, choose the request limit and sample,
then select **Start portal checks**. To try a local site from the source
checkout, run these commands in separate terminals.

```bash
python3 tools/fixture_portal.py dkan 8765
portalscope serve --local http://127.0.0.1:8765
```

**Runs** opens the latest portal check from the overview. Pinned records
stay at the top of the history. Complete coverage can include failures.
Select a layer to see its findings, then use **Failed** to narrow the list.
A stopped scan can show observed failures. A stopped scan with no observed
failures leaves readiness unknown.

1. Select a finding while the check runs. Open a request to see its status,
   timing and related checks. **Follow live** returns to new results.
2. Open the finished run, choose **Name or pin run**, then **Rerun**.
   Reuse the sample when checking a site change. **Changed** shows matched
   changes. **Coverage** shows what could not be checked or compared.
3. Choose **Generate report** to preview and save a summary or download
   Markdown or printable HTML. **Jump to next test** goes directly to the
   recommendation when the report includes one. Open the HTML in a browser
   to print to PDF.

A finished run may have incomplete coverage. Review each side's limitations
before interpreting the difference.

### Compare models in Discovery

From a checkout with the local benchmark installed, run

```bash
sh tools/serve_discovery.sh
```

Open the printed loopback address, enter the one-time workspace code
and choose **Discovery**. The launcher registers the five study models,
the two local grant portals and the saved study when available. It does
not start a model run. If a workspace is already open, pass
`--workspace ~/.portalscope/discovery` to use a separate private store.

Choose **New comparison**, select models and scenarios, and review the trial
count before starting. **Response token limit** sets the allowance for
each model reply (256–16,384, default 4,096). The call deadline still
applies. Choose a matrix cell to inspect pages, refusals, length stops,
timeouts and verified calculations. **Repeat this trial** lets you change
a limit without overwriting the original. See the
[setup requirements and comparison rules](docs/reference.md#multi-model-discovery).

### Test an agent in the workspace

Choose **New agent test** from Runs or **Test with an agent** on a finished
check. Generate questions in a separate portal read, review the prompts,
then try **Direct** and **Guided** with the built-in scripted probe. The
probe fetches one page per trial and uses only the data it receives.
Use it to verify the workflow before measuring a model.

Search by question number, topic or prompt. Filtering preserves your
selection. Use **Clear filters** and **Show selected** to check it.
**Review plan** shows the question numbers and the trial estimate.
Changing questions, methods or limits clears model consent. To reuse a
finished test, open **Evaluations**, choose a baseline, review the
preview and save a private name. Saving leaves the repeat unstarted.

To offer a local model, give `serve` its exact model ID at startup. For example,
with an OpenAI-compatible server on loopback port 1234 and the local fixture
above, use

```bash
portalscope serve --local http://127.0.0.1:8765 --agent-model google/gemma-4-e2b --agent-model openai/gpt-oss-20b
```

Select a model, review the limits and confirm what data it may receive.
Pin any trial to inspect its calls, delivery evidence and grade while the
test continues. Rerun a saved set to compare matched attempts and export a
report. The [workspace reference](docs/reference.md#live-agent-tests) covers
privacy, eligibility and limits. Hosted providers remain file CLI options.

For [live local MCP trials](src/opendata_agent_check/workspace/guide.md#run-local-mcp-trials),
register the local DKAN endpoint or trusted CKAN program on the workspace
owner. Select **MCP** alongside **Direct** and **Guided** on a saved
generated question set. The CLI equivalent is `trials SET --with-mcp`.
Review the permitted operations and budgets before launch.

Generate a fresh set to try sum, average, minimum, maximum and grouped
counts on eligible tables. Choose up to 15 questions and use **Show
selected** to review the exact prompts and fields. Older sets stay unchanged.

To [write a custom question](docs/reference.md#portal-verified-questions),
open **Review questions → Add question**. Choose a table, load its fields
and select a calculation. For example, choose **Sum** on `outlays_usd`
and ask “How much did we pay out across all programs?” Select **Check
answer from portal**, review the prompt and optionally reveal the private
answer. **Save as new set** keeps the original intact and selects your
question for testing. No model runs during editing.

To [import a batch](docs/reference.md#bulk-question-imports), choose
**Review questions → Import questions**. Try the built-in example or
download the JSON template for your portal. Review up to 15 questions,
correct table matches and choose **Check answers**. Save the verified
selection as one new set. The [program outlays example](docs/program-outlays.json)
works with the local DKAN and CKAN samples that include FY 2023 spending.

If you already have a trusted answer, choose **Add question → Supply an
answer or review manually**. Enter an exact number, text or grouped counts
with an author, source and review date. For multiple questions, choose
**Import questions → Import private answers or manual questions**.
[Private grading and manual review](docs/reference.md#private-grading-and-manual-review)
explains storage, disclosure and how to review replies. The scripted probe
always declines these questions. Select a local model to measure answers.
Manual questions request a short explanation with evidence and limitations.
In Journey, check whether portal data reached the agent before you review
the private reply. A delivered response can still be incomplete or irrelevant.

Open **Tools → Review replies → Review reply** to [check individual claims](docs/reference.md#claim-level-evidence)
on verified local FY 2025 grants. See which amounts actually repeat and
which award IDs match. A reply can get the total right and cite the wrong
examples. Checks stay private and leave grades and review decisions alone.

On the two registered local FY 2025 grant fixtures, **Select grant
calculations** picks the new questions together. Choose a local model.
Run once with fetch, then rerun with **Dedicated aggregate operations**
enabled. In a mixed selection, both Direct and Guided get the seven
additional tools for eligible grant calculations. Supplied-key questions
keep ordinary fetch. For manual questions about duplicate amounts, choose
**Manual grant explanations**. Compare **Optional** with **Required** using
the same tools. Required mode asks for both counts and a specific pair of
awards, then allows one correction within the trial limits. Choose
**Required + reconcile conclusion** to ask whether the recommended field
keeps both awards separate. Under **Evidence → Review reply**, compare
the projected count with the verified total and see what changed after
a reminder. [See the paired test](phases/live-workspace.md#conclusion-verification).

To test a model's proposed calculation, compare **Structured · withhold
result** and **Structured · share execution result**. Both ask for a
field, a count operation and a prediction. PortalScope runs the count
locally on the verified table and keeps a first answer that passes both the
calculation and explanation checks. An incomplete answer gets at most one
review. Open **Review reply** to see the prediction, executed count and
whether the model received feedback. The workspace labels recovered
formats, including a single comma-separated line of calculation fields.
It checks the award total and distinct amount count separately, so you
can see which citation is missing or conflicts with the table.

Under **Evidence format**, choose prose citations, one set of JSON fields
or **Separate evidence and calculation objects**. Both JSON formats
request the two counts, one repeated amount and its matching award IDs.
With separate objects, enable **Give consistency feedback** to point out
a conflict between the field recommended in prose and the one selected
for calculation. **Include an empty JSON skeleton** shows the model
where to put each value. You can use either option independently.
Open **Tools → Review replies → Review reply** to compare format, calculation and
evidence checks. A recovered answer can pass the factual checks while
missing the requested format.
[See the comparison](phases/live-workspace.md#json-skeleton-and-format-recovery).

For a live grant question with separate objects, **Duplicate lookup
guidance** lets you compare standard instructions, a verified portal
guide in the tool description and first-call guidance in the system
prompt. PortalScope reads the portal guide from `/llms.txt` on the
registered local fixtures. The model still chooses its tools.
Compare the first action, any lookup and verified delivery in the run
summary. Open a reply privately to check the cited IDs and explanation.
[How the evidence checks work](docs/reference.md#duplicate-lookup-guidance).

For the two local grants fixtures, open **Tools → Guidance visibility** to compare the
original field with a published note in the DKAN dictionary or CKAN
DataStore. See which requests exposed the note, when PortalScope supplied
it, and whether a verified result reached the model. Filter by access
method and check explanations privately.
[Run the native metadata comparison](docs/reference.md#native-grant-metadata).

**Automatically include the field note** reads the current verified note
for the selected grant table and delivers it with the question. To test
whether the model can explain the entire difference between 202 awards
and 200 distinct amounts, choose **Automatic note and full gap verification**.
[Review each repeated amount’s contribution](docs/reference.md#automatic-notes-and-full-gap-verification).

The [six-table benchmark](docs/reference.md#six-table-grant-benchmark)
tests whether those gains hold when the same gap has a different cause.
Export deterministic grant fixtures, check their reference counts offline,
or run the paired local experiment from a checkout. The original workspace
demo keeps its own data and scoring rules.
[See the study](phases/live-workspace.md#six-table-grant-benchmark).

The [independent API experiment](docs/reference.md#independent-api-discovery)
starts with a public dataset ID. Five models must locate the table and
retrieve evidence before answering. Compare native requests, endpoint
guidance, a verified summary and a separate next-page link trial.
[See the results](phases/live-workspace.md#independent-api-discovery).

To test correction in isolation, select just the manual grant question
about repeated amounts. Under **Correct a fixed draft**, choose **Wrong
field** or **Wrong prediction**. Run once with the result withheld and
again with it shared. Both tests supply the same verified evidence.
A fixed draft allows one reply plus one correction only when consistency
feedback is enabled and the two fields disagree. [How to compare corrections](docs/reference.md#fixed-correction-exercises).

Inspect each attempt to see which operation the model chose, whether the
result reached it and, for grouped answers, how the counts and format
scored separately. See [the workspace study](phases/live-workspace.md#five-more-grant-questions).

## Use

```bash
portalscope check https://data.example.gov/ --out results
```

For a site on your own machine or network, add `--allow-private` (without it, loopback and private addresses and plain `http` are blocked and nothing is requested). For a portal installed under a path, give that URL (`https://HOST/data/`). A URL with a query (`?...`) or a user name and password is refused.

A run:

1. reads `robots.txt`, then the page at the URL you gave;
2. detects the platform and lists up to 500 datasets through its API;
3. picks a sample of datasets (5 by default, 3 distributions each), fixed by `--seed`;
4. runs the checks against the portal and the sample;
5. prints each finding, then the count of each status and whether the run was complete, and writes three files to `--out`.

It first prints a ceiling on the requests the run can make. A default run sends about 30 to 60, one a second.

| File | Holds |
|---|---|
| `report.md` | The findings to read, with the limits of the run first |
| `results.json` | The same as data: the client, the limits, the platform, the sample and each finding. Schema: `src/opendata_agent_check/schema/results-0.5.schema.json` |
| `requests.jsonl` | One line per request, sent or blocked: time, redacted URL, status, bytes, outcome |

Exit status: 0 when the run finished, whatever the findings; 2 for a usage error (nothing is requested); 1 for an unexpected failure.

## What is checked

| Layer | Checks | Asks |
|---|---|---|
| 1 Access | `access.robots`, `.home`, `.api-link`, `.robots-agents`, `.robots-api`, `.llms-txt`, `.markdown` | Can an automated client read the home page and the API, is it told where the API is described, and what does `robots.txt` say to AI agents? |
| 2 Catalogue | `catalogue.native`, `.dcat-us`, `.dcat-us-fields`, `.description`, `.licence`, `.modified`, `.distribution`, `.dictionary-link` | Is there a machine-readable catalogue, and do sampled datasets carry the fields an agent needs? |
| 3 Dataset pages | `pages.content`, `pages.json-ld` | Do dataset pages show their content without JavaScript, and carry schema.org metadata? |
| 4 Data API | `api.platform`, `.description`, `.metadata`, `.datastore`, `.pagination`, `.error-names-columns`, `.sql`, `.dictionary`, `.download` | Can sampled data be queried, paged and downloaded, and do errors say what would have worked? |
| 5 MCP server (optional) | `mcp.connect`, `.tools`, `.descriptions`, `.input-schemas`, `.annotations`, `.write-tools`, `.profile`, and with a profile `.search`, `.dataset`, `.schema`, `.rows`, `.sample`, `.paging`, `.errors`, `.error-names-columns`, `.consistent-total`, `.consistent-fields`, `.consistent-rows`, `.robots` | Does the server list well-formed read tools, and do its answers agree with the portal's own API? |
| 6 Task test (separate commands) | | Can a model answer questions about the portal's data? See below |

What each check passes on: [docs/reference.md](docs/reference.md#checks). Why it is there and how strong the evidence is: [docs/checks.md](docs/checks.md).

## Reading the findings

A finding is `pass`, `fail`, `refused`, `not-applicable` or `not-tested`.

- A finding over the sample lists each dataset or distribution it looked at, and passes only when every one that could be tested passes.
- `refused`: the portal refused the request (401, 403, 429, `Retry-After`, a challenge page). The tool does not retry or work around it.
- `not-tested` carries a reason, such as `robots-disallowed`, `off-origin` or `budget`.
- **A `robots.txt` that disallows the API.** The `robots.txt` CKAN ships disallows `/api/` to every agent. The tool follows it: `access.robots-api` fails and the data API checks are `not-tested (robots-disallowed)`. On a portal you operate, `--test-disallowed-api` makes those requests anyway: the finding about `robots.txt` stands, the API is tested, and the report says the file was not followed for them. Nothing else in `robots.txt` is waived, and a refusal (403, 429, a challenge page) still ends the run's requests.
- `run.complete` is false when anything was refused or not tested. Complete does not mean passing. The report says which, with the count of each status, above the findings.
- "Items that did not pass" in the report holds each row that did not pass, check by check (a sampled dataset or distribution, a tool, or the one thing a check looked at), with what was found there; at most 60 rows a check, and the report says so where a row that did not pass may have been left out. A status with no check is left out of the counts.

Every reason and its meaning: [docs/reference.md](docs/reference.md#findings).

## Options

| Option | Meaning |
|---|---|
| `--out DIR` | Output directory (default `oac-results`). A directory that already holds results is refused |
| `--sample N`, `--seed TEXT` | How many datasets to look at (default 5; 1 to 20), and which |
| `--same-sample RESULTS_JSON` | Look at the datasets an earlier run sampled (its `results.json`, or the directory holding it) |
| `--allow-origin ORIGIN` | Another origin the run may request (a separate download host, for example). Repeatable |
| `--allow-private` | Allow loopback and private addresses and plain `http` |
| `--max-requests N`, `--interval S` | Request budget per origin (default 60) and seconds between requests (default 1) |
| `--vantage LABEL` | A label for where the run was made from; the tool records nothing about the machine |
| `--ca-file PEM` | Authorities to trust in addition to the system's: a development site's local authority, for example |
| `--validate` | Validate the datasets of `/data.json` against the schema of the DCAT-US version it declares (1.1 or 3.0). Needs the `validate` extra |
| `--test-disallowed-api` | Test the data API though `robots.txt` disallows it (stock CKAN does). For a portal you operate, or with its operator's agreement |
| `--mcp ENDPOINT` or `--mcp-command PROGRAM` | An MCP server to list the tools of, over Streamable HTTP or stdio. `--mcp-command` runs local code with your permissions |
| `--profile NAME_OR_FILE` | Which of the server's tools may be called, and how. Without one, no tool is called |

All options, with their limits: [docs/reference.md](docs/reference.md#options).

## An MCP server

```bash
portalscope check https://data.example.gov/ --mcp https://data.example.gov/mcp --profile dkan_mcp_server --out results
```

With `--mcp` or `--mcp-command` alone, the server's tools are listed and judged and none is called. With `--profile`, the tools the profile approves, and only those, are called in a short walk (up to 16 calls) over the run's sample, and the first rows, totals and field names they return are compared with the portal's own API. Two profiles ship, given by name: `dkan_mcp_server` (the Drupal module of that name) and `ckan-mcp-server` (`ondata/ckan-mcp-server` 0.4.147). Writing one: [docs/profiles.md](docs/profiles.md).

A server run as a local program takes its arguments one `--mcp-arg` each, and gets a short default environment plus the variables named with `--mcp-env` ([which](docs/reference.md#options)):

```bash
portalscope check https://data.example.gov/ --mcp-command node --mcp-arg /path/to/ckan-mcp-server/dist/index.js \
  --mcp-env NODE_EXTRA_CA_CERTS --profile ckan-mcp-server --out results
```

## See what was said in a task run

```bash
portalscope tasks https://data.example.gov/ ... --trace --out tasks
portalscope trace tasks
```

`--trace` keeps what the model was shown, what it replied and what its tool calls returned; `trace` makes one static HTML page of it. The files hold portal data and model text: [docs/tasks.md](docs/tasks.md), "A trace".

## Compare how agents accessed the same portal

```sh
portalscope access tasks
portalscope access tasks --trace --json
```

Use a single saved task run with at least two of Direct, Guided and MCP.
The first command reads only results. The second also checks the matching
private trace to count attempts where tool data reached a later turn.
Both commands work offline. They report scores only on attempts completed
under every requested access method. Check how many attempts matched and
which successes fell outside the comparison.

In the workspace, open a finished test with multiple methods or use
`portalscope workspace show RUN --compact`. See the
[operator guide](src/opendata_agent_check/workspace/guide.md#compare-access-methods-in-one-saved-run)
for delivery states and exclusions.

## Present a saved run offline

For an eight-minute introduction, open the [publisher briefing](docs/publisher-demo.html)
in a browser from a local checkout. It works without a server. The
[presenter card](docs/demo-presenter.md) also covers the private recorded
walkthrough. The examples use synthetic grants on local portals.

```sh
portalscope observe --checks checks --tasks tasks --out observatory.html
```

Use either directory or both. Open the new file locally. In **Portal checks**,
choose a layer, then a finding to inspect affected items. In **Agent tests**,
choose a question and attempt, then a condition. The totals show correct answers
out of completed trials across the run. Choose **Present** to hide the tables
while keeping the selection. Scripted results demonstrate the test setup.

For a run recorded with `tasks --trace`, opt in to replay and sensitive text.

```sh
portalscope observe --checks checks --tasks tasks --include-trace --out replay.html
```

1. In **Agent tests**, choose a question. Expand **Recorded wording and fields**
   to see the original question behind the readable title.
2. In **Journey**, compare the number of calls for two correct results. Select
   a numbered circle, then **Evidence** to see what that call returned and
   whether the client sent the result on. Each group belongs to one reply.
3. For a wrong result, select its row, then use **Previous call** or a numbered
   circle to inspect the request number and status. The arrow keys move the
   replay slider. **Outcome** returns to the recorded result.

Choose **Journey → Guidance** to follow **Discovery**, **Delivery** and
**Interpretation** for the same attempt. Select a stage to inspect its evidence.
In **Present**, reveal one stage at a time and pin a second attempt or access
method for the same question. Older recordings can show the route and grade
while a specific note's delivery remains unknown.

To measure one public note on a new run, add `--trace --track-guidance note.json`
to the task command. See [what the measurement covers](docs/tasks.md#tracking-one-example).
The CLI and viewer report in-time deliveries, unknowns and correct answers
among both completed and scheduled trials.

To distinguish short pages from results clipped before dispatch, add
`--trace --track-data data.json` to a new task run. Choose one table and
optionally one public column. Export the recording with `--include-trace`
as above. **Journey → Data visibility** opens the selected call. Use
**Present** and the arrow keys to reveal the request, response, preview
and delivery. **Evidence** keeps all four together. In **Compare**, switch
between data visibility and answer quality on matched trials.
[Configure tracking](docs/tasks.md#tracking-data-visibility) or
[walk through the grant example](docs/reference.md#table-data-visibility).

The [AI Agent Observatory](docs/reference.md#observatory) uses embedded JavaScript.
Keep the file private. Present leaves the underlying data in the file.

### Try the scripted examples

From a checkout with the tool installed in `.venv`, run the fixture check
with a new output directory. This uses only loopback servers and invented data.

```sh
bash tools/wheel_tasks_check.sh "$PWD/.venv/bin" observatory-demo
```

Open `ckan.html` or `dkan.html` and start with question 1. Compare Direct fetch
and MCP, then inspect Guided fetch's wrong answer. In `limited.html`, select
the first MCP call. It returned data, but the next call exhausted the allowance
before the script received that result.

For a self-contained guidance walkthrough, run this from the checkout.

```sh
.venv/bin/python -m tests.guidance_demo --out guidance-demo
```

Open `guidance-demo/guidance.html`. Start with the row count. Both scripts
answer 202, even though the long response cuts off the example. Switch to
question 2, choose **Present**, pin Guided fetch and reveal Delivery, then
Interpretation. The long response puts the example past character 20,000.
A later response delivers it after the distinct query. The scripts submit
202 and 200 respectively. These deliberately different scripts illustrate
timing and grading. They cannot measure an effect on model accuracy.

### Why 202 awards have 200 distinct amounts

Open `guidance-demo/twin.html` from the same command. **Present** starts at
the first 100 awards. Each has a different amount. Choose **Reveal all awards**
to see the two arcs beyond row 100. Select either amount to inspect its awards.

| Repeated amount | Rows in award ID order | Award IDs |
|---|---|---|
| $439,250 | 108 and 173 | G-2025-0108 and G-2025-0173 |
| $590,750 | 119 and 153 | G-2025-0119 and G-2025-0153 |

Choose **Group by amount**. The 198 amounts used once and two shared amounts
give 200 distinct values. All 202 grants still count as awards. Switch to
question 1 to see that calculation. The recorded request links open the
corresponding calls in **Evidence**. Use **Digital Twin** to return.

This example uses invented data. The [source checks](docs/reference.md#grant-digital-twin)
apply only to this scripted walkthrough. Existing recordings stay usable
without a source file.

### Why GPT-OSS missed the smallest grant on DKAN

Build this standalone Digital Twin without a portal, model or saved run.

```sh
portalscope observe --minimum-demo --out minimum.html
```

Open the file and select **Present**. DKAN returned all 202 awards. Why did
GPT-OSS answer $16,500 four times? Advance to **Preview**, then **Reveal**.
Choose **Before row 188’s amount** and **Include it**. One more character
completes the $13,000 amount. **Compare** shows what happened in separate
trials with aggregate tools. Use the arrow keys to navigate and Escape to
exit presentation mode.

This [offline case](docs/reference.md#dkan-minimum-digital-twin) uses synthetic
awards and published results. Moving the cutoff explores data visibility.
It leaves every recorded answer unchanged.

### Why Gemma missed the largest grant on CKAN

```sh
portalscope observe --maximum-demo --out maximum.html
```

Open the file and select **Present**. Gemma reported $977,000 after eight
pages of ten awards each. In **Pages**, select call 2 and then call 8.
The running maximum stayed on row 14. In **Reveal**, switch from **Row 87**
to **Row 88** to find the $991,500 award. **Compare** shows what happened
when Gemma could ask CKAN to calculate the maximum directly.

This [offline Digital Twin](docs/reference.md#ckan-maximum-digital-twin)
reconstructs a recorded attempt on synthetic data. All 80 amounts fit.
The missing grant was on a page the agent never requested. Exploring the
other rows runs no model and leaves the recorded results intact.

### Why Gemma reported zero awards on DKAN

```sh
portalscope observe --zero-demo --out zero.html
```

Select **Present**. The reply is valid JSON. Would you accept it?
In **Trace**, switch between the immediate answer and a separate attempt
that asked DKAN for counts. In **Source**, highlight one category in
the 202 awards. In **Compare**, choose **Require verified counts**.
Five of eight replies would pass. The other three had wrong counts
and no tool call.

The [offline Digital Twin](docs/reference.md#dkan-zero-awards-digital-twin)
contains no private recording. Use the arrow keys to advance and Escape
to leave presentation mode.

### Show a portal change to stakeholders

Use the same questions, portal, model, access method and settings. Make one
change, then restore the baseline for a repeat if possible. Keep the inputs
and the new page private. This command reads saved results offline.

```sh
portalscope observe --tasks before --after-tasks after --repeat-tasks repeat \
  --change column-guidance --out comparison.html
```

Open **Compare** and choose **Present**. Start with the correct answers on
trials that finished in every run. Check how many were scheduled and how
many finished. Choose **Baseline repeat** to see how much the original setup
varied. Select a question and open either answer to inspect that recording.
With `--include-trace`, the same buttons lead to the recorded calls and the
delivery evidence. See the [comparison reference](docs/reference.md#compare-saved-runs)
for portal checks, multiple models and exact path counts.

Try the synthetic grant example from a source checkout.

```sh
python -m tests.comparison_demo --out comparison-demo
```

Open `comparison-demo/comparison.html`. The two questions cover 202 awards
and 200 different amounts. **Guided fetch** goes from one correct answer
to two. Open **After** beside the distinct-values question and inspect
the note in turn two. Return to **Compare** and select **Direct fetch**.
Both trials requested the same API path, but a large page cut the note from
the input. This fixture uses a fixed rule to demonstrate what a change
can look like. It measures no AI model. See the [real-model experiment](docs/ckan-guidance-results.md)
and the [tracked CKAN study](docs/ckan-guidance-tracked.md). The
[DKAN replication](docs/dkan-guidance-tracked.md) compares delivery, correct
answers and unfinished attempts on the same grant data. The [Gemma page-size
study](docs/gemma-page-size.md) separates the API default from the limit in
the example URL. The [distinct-count experiment](docs/gemma-distinct-count.md)
then tests whether Gemma can choose a dedicated operation on either site
while retaining the same 10-row example and field guidance. The
[aggregate comparison](docs/model-aggregates.md) tests Gemma and GPT-OSS
on sums, averages, minimums, maximums and counts by award type.
The [compact-response study](docs/compact-responses.md) follows the
smallest grant from the portal response into each model's preview.
It separates choosing another page from reading a complete set of amounts.
The [pagination and aggregate study](docs/compact-pagination.md) tests
whether a page warning or a dedicated minimum operation helps both
models answer the same question on DKAN and CKAN.
The [four-question follow-up](docs/compact-operations.md) compares sums,
averages, maximums and counts by award type. It separates correct counts
from replies that meet the required submission format.
The [ordered line and JSON experiment](docs/answer-formats.md) follows
64 fresh attempts. JSON improved format compliance, but three valid
objects contained wrong counts after the model skipped the portal.

### Choose how agents submit grouped counts

`portalscope tasks` keeps the ordered `ANSWER:` line by default.
Add `--answer-format json` to request a single object keyed by category.
The same questions file works for both runs. Other questions in the file
keep their usual prompts. See [grouped questions](docs/tasks.md#grouped-counts)
for a two-category example and the existing DKAN and CKAN grant prompts.

Read **Facts** and **Format** alongside the grade in Evidence or Compare.
An object can be valid and still report the wrong counts. Compare runs
within one format to isolate the effect of a portal change.

### Check the evidence behind a grouped answer

For a saved local grant run with aggregate tools, try

```console
portalscope agent-paths --tools RUN --require-evidence --out decision.html
```

Open **Group counts → Acceptance**. Step from format to receipt to facts
and ask whether to release the answer. The CLI returns 1 if any grouped
attempt needs review. The [evidence rule](docs/reference.md#verified-grouped-answers)
keeps recorded grades intact. In [64 new local attempts](docs/verified-evidence.md),
the rule caught two well-formed wrong answers on DKAN and retained every
well-formed correct answer across DKAN and CKAN.

### Give an agent one more chance to query the portal

For a matching local grant recording with no tool call, use
[`portalscope recover-grants`](docs/reference.md#recover-a-missing-grant-query).
This explicitly starts a new LM Studio conversation. The original reply
stays on record. In the [paired study](docs/evidence-recovery.md), Gemma
recovered four of eight missed queries. GPT-OSS had no natural misses,
so we also tested both models with initial tool access withheld.

### Correct the format without another portal request

If the agent received verified counts and reported them correctly in
the wrong format, use [`portalscope recover-format`](docs/reference.md#recover-a-submission-format).
It sends the previous submission to the same local model once with no
tools. The [format recovery study](docs/format-recovery.md) corrected
23 eligible recorded failures and checked 32 deliberately malformed examples.

## Check native aggregate operations

On the local FY 2025 grant fixtures, check whether the portal can calculate
an answer across all 202 awards before testing how an agent finds it.

```bash
portalscope aggregates dkan --ca-file "$HOME/Library/Application Support/mkcert/rootCA.pem"
portalscope aggregates ckan --ca-file ../oac-ckan/ckan-local.crt --json
```

The [operation inventory](docs/reference.md#aggregate-inventory) compares
distinct count, sum, average, minimum, maximum and counts by award type
with independent calculations. It separates what the API documents from
what actually worked. Both local portals verified all six operations
on 16 December 2026. CKAN's distinct count also worked in a loopback test
with SQL disabled. This pilot accepts only the two local study fixtures.
It runs no model and leaves normal `check` reports unchanged.

## Follow an agent's aggregate choices

```bash
portalscope agent-paths --guided guided-run --tools tools-run --out paths.html
```

Compare saved FY 2025 grant trials from one local portal at a time.
Add `--native RUN` for unguided fetch or `--json` for the ordered calls.
The [offline reader](docs/reference.md#aggregate-agent-paths) separates
the first choice, exact result, confirmed receipt and original grade.

Open [Journey and Compare](docs/reference.md#present-aggregate-paths)
in the exported page. Choose **Present** and use the arrow keys to
reveal one step at a time. Select a setup to inspect the individual
calls. The page works offline and omits recorded excerpts.

In [320 recorded attempts](docs/aggregate-paths.md), agents selected
the requested operation first in 156 of the 160 attempts with named
tools. All had the table ID. Try the [scripted walkthrough](docs/aggregate-paths.md#reproduce-the-scripted-walkthrough)
to see what changes when the ID is withheld.

## Did the agent get the facts right?

```bash
portalscope observe --quality-demo --out quality.html
```

Open **Present** and ask why only 16 of 32 grouped grant answers
passed. Press → to reveal that all 32 matched the source. Press →
again to see the 15 labeled replies and one bare list that missed
the required answer line. Select any mark to inspect its diagnosis.
This offline reconstruction contains no recorded replies.

Try **Format pilot → Swapped values** to see a well-formed answer
with the wrong counts. For saved grant trials, open **Answer quality**
from Journey or Compare. The [four measures](docs/reference.md#answer-quality)
keep the original grade, facts, format and delivery separate.

## Compare two runs

```bash
portalscope compare results-march results-june
```

Each argument is a `results.json` or the directory holding it. The output separates:

- **findings that changed**: same portal, platform and sample, and both runs could test the check;
- **not comparable**: another sample, an incomplete or refused run, another target page, another platform or results version, or resources that have no identifier to match by.

A run that stopped before it detected a platform (a `robots.txt` that closes the API, for example) compares with a later run of the same page: the checks both made are compared, and a check only the later run could make is listed as not comparable. Where the two catalogues declare different DCAT-US versions, one line says so.

To compare like with like, make the second run with `--same-sample` pointing at the first run's `results.json` or its directory.

Two task runs (below) are set side by side only for the same portal, model, prompt version, judge and trial limits, and only over the question-and-attempt pairs both completed: the conditions with their spread between attempts. `--common-with RUN` holds several comparisons to the same trials. Testing whether a change to a portal moved anything: [docs/validation.md](docs/validation.md).

## Draft a `robots.txt` change and an `llms.txt`

```bash
portalscope suggest results-march --out drafts
```

From a check run, for the portal's operator to edit: `llms-draft.txt`, a skeleton with what the run measured filled in, and, where `robots.txt` stopped the tool at the API, `robots-draft.txt`, candidate `Allow` lines for the API's read routes. No request is made. They are drafts, not advice on whom to admit: [docs/reference.md](docs/reference.md#suggest).

## Ask a model questions about the portal (layer 6)

```bash
portalscope questions https://data.example.gov/ --out questions
portalscope tasks https://data.example.gov/ --questions questions/questions.json --provider anthropic --model MODEL_NAME --out tasks
```

`questions` writes questions with one checkable answer each, from the portal's own tables. `tasks` asks a model each of them under up to four conditions (the fourth when an MCP server is named) (`alone`; `fetch`, one GET tool on the portal's origin; `fetch-guided`, the same with a note on the API; `mcp`, the tools a paired profile approves) and reports, for each condition, correct of completed. It spends model tokens: the bounds are printed first, and there is no default provider or model. The key is read from the provider's environment variable and sent only to the model's address.

A result describes one model on one portal with one set of questions. It is not a score. Everything else: [docs/tasks.md](docs/tasks.md).

## How it behaves

- **One client.** PortalScope keeps the `opendata-agent-check/<version>` User-Agent so existing `robots.txt` rules still apply. It never sends a browser's or another agent's name: results describe this client, not agents in general.
- **Robots first.** `robots.txt` is read before anything else and applied to every request and redirect. What it disallows is not requested.
- **No refusal is retried or worked around.** A 401, 403, 429, `Retry-After` or a recognised challenge page ends requests to that origin for the run.
- **It stays on the portal's origin,** unless another is named with `--allow-origin`.
- **GET only to the portal.** No cookies, no credentials. An MCP endpoint, when named, is the one place a POST goes.
- **Paced and bounded.** One request a second by default, a `Crawl-delay` followed up to 10 seconds, a request budget, a size cap and a deadline.
- **Redacted output.** Credentials and query values are removed from everything written. Response bodies, titles, descriptions and rows are not written.

**Stock CKAN closes its API to agents.** CKAN's shipped `robots.txt` disallows `/api/`. On a portal that keeps it, the tool reports `access.robots-api: fail` and leaves every check that needs the API `not-tested (robots-disallowed)`. An operator who wants the full report can add a `User-agent: opendata-agent-check` group that allows the API.

The full statement, with the limits worth knowing: [docs/reference.md](docs/reference.md#what-the-tool-will-and-will-not-do).

## Documentation

| | |
|---|---|
| [docs/reference.md](docs/reference.md) | Findings, every check, every option, what the tool will and will not do |
| [docs/checks.md](docs/checks.md) | Why each check is there, and the evidence for it |
| [docs/profiles.md](docs/profiles.md) | MCP profiles |
| [docs/tasks.md](docs/tasks.md) | The task test (layer 6) |
| [docs/validation.md](docs/validation.md), [docs/validation-fixture.md](docs/validation-fixture.md) | Testing whether a change to a portal moved anything, and one such experiment |
| [docs/evidence.md](docs/evidence.md) | Where the tool has been run |
| [docs/local-dkan.md](docs/local-dkan.md), [docs/local-ckan.md](docs/local-ckan.md) | A local DKAN and a local CKAN to run the tool against |
| [docs/test-plan.md](docs/test-plan.md) | What to run against the two local sites, and what each run should find |
| [DECISIONS.md](DECISIONS.md) | Choices made while building, with the reason and how to reverse each |

## Develop

```bash
python -m unittest discover -s tests -t .
python tools/mutation_check.py
python tools/fixture_portal.py dkan 8765   # a stand-in portal on loopback to try the tool against
```

Tests use a loopback server and need `openssl` to make a throwaway certificate. No test makes an outside request, and the test package refuses to resolve or connect past this machine. How work is done here: [AGENTS.md](AGENTS.md).

## Licence

GPL-2.0-or-later. See [LICENSE](LICENSE).
