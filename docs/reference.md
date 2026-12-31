# PortalScope reference

**AI Agent Observatory**

Use `portalscope --help` to list the commands. The original `opendata-agent-check`
command remains an alias. PortalScope keeps the Python module, crawler and MCP
client identifiers, saved file formats, default sample seed and output directory
from earlier releases. Existing robots rules, profiles and saved runs still apply.

Start with the [README](../README.md). See [checks.md](checks.md)
for the reasoning behind individual checks.

## Changes to supported commands

This checkout removes 16 operations available in [0.13.0](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md).
The change affects both command names, `portalscope` and `opendata-agent-check`.
Check your scripts, saved plans and worker integrations before upgrading.

| Removed entry points | What remains available |
|---|---|
| File commands `recover-format`, `recover-grants`, `agent-paths`, `aggregates` and `suggest` | Inspect existing task results with `observe` or `trace`. Run `check` for a new authorized scan. No automatic recovery or crawler drafts are provided. |
| Workspace `discover`, `procurement` and `payments` | Inspect saved runs using `list` and `show`. These historical studies cannot be launched or repeated. |
| Workspace `claims`, `guidance`, `grant-case` and `compare-three` | Use authorized private `review` for a manual reply and `compare` for two compatible runs. |
| Workspace `impact`, `optimize` and `performance` | Inspect scan findings, assess requirements using `suitability` and compare agent results separately. |
| Workspace `starter` | Check the installation offline using `example`. It returns a template without simulating a portal change. |

The following options have also been removed.

| Command | Removed options |
|---|---|
| `workspace trials` | `--aggregates`, `--evidence`, `--brief-scope-guide`, `--scope-guide`, `--retain-extrema`, `--fixed-pages`, `--fixed-pages-retain`, `--minimal-count` |
| `observe` | `--agent-paths`, `--after-paths`, `--grant-source`, `--quality-demo`, `--zero-demo`, `--minimum-demo`, `--maximum-demo` |

Back up the workspace and work on a copy. Trials with retired settings
are available for inspection only. Check `readOnlyStudy` in
`workspace show RUN` or `workspace evaluations` output. Preserve the
original plans. Prepare a separate test with current settings and fresh
approval. For eligible local questions, use
[`--page-guidance`](../src/opendata_agent_check/workspace/guide.md#test-next-page-guidance)
or [`--count-guidance`](../src/opendata_agent_check/workspace/guide.md#test-mcp-count-guidance).
New calculations use the first eligible measure and category in table
order, including on former study tables. Check the chosen columns before
comparing newly generated questions. Saved sets retain their original fields.

The workspace `repeat` command no longer accepts a cell, worker count,
timeout, reply limit or trial deadline override.

Use `workspace list --kind report` and `workspace saved-report ID` for
existing snapshots. For private file-based inspection, [open saved
checks and tasks](#observatory). The [experiment findings](experiment-findings.md)
link to the historical procedures and their limits.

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
| Set up and launch | `scan`, `questions`, `trials`, `find-source`, `repeat`, `plan`, `run`, `export` |
| Create a revision | `build`, `import`, `grade` |
| Investigate | `compare`, `review` |
| Check requirements | `suitability`, `profiles`, `save-profile`, `delete-profile` |
| Manage named tests | `save-evaluation`, `evaluations`, `evaluate`, `rebaseline`, `retire-evaluation` |
| Plan and interpret a change | `plan-comparison`, `planned-decision`, `variation`, `intervention`, `decision`, `regression` |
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

### Source order

The default shuffle remains `source-choice/1`. A positive `--rotation`
selects `source-choice/2` and makes that one-based card the first in a
cyclic order. The model request specifies temperature zero and seed 41.
Servers may ignore these settings. Both versions use the same grading
and request limits. Use the same protocol for each matched comparison.
See the [historical title experiment](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#repeated-title-comparisons)
for the separate rotation schedule and its limitations.

The [catalogue qualification tools](catalogue-access.md) separately
test text, functions and assisted access on fixed synthetic inputs.
They do not change the workspace's source tests or historical grades.

The [eight-dataset comparison](catalogue-eight.md) reads both local
portals to derive eight in-memory views, then compares two read
methods in a matched randomized study.

### Procurement trials

The [historical trials](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#procurement-trials) studied
[scope rules](../phases/procurement-scopes.md),
[glossaries](../phases/procurement-glossaries.md) and
[verified operations](../phases/verified-procurement.md). In a saved
journey, `calculation` identifies the operation, scope, selected IDs and
result. Where recorded, `answerAgrees` compares the submitted number with
that result. A match alone cannot establish that the scope was correct.
For ordinary grouped answers, `workspace show RUN` still exposes
`data.run.grouped`. Unmeasured discovery and retries remain unknown.

### Share a workspace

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

## Live workspace

`portalscope serve` starts a private local application on macOS or Linux.
Keep the terminal open. Enter its latest one-time code at the printed
loopback address. Each successful sign-in prints the next code. The tab's
session lasts one hour and survives reload. Up to eight sessions are kept.
An expired session can reconnect while the worker keeps running. Closing a
tab does not stop the job. Ctrl+C stops the server and asks the worker to
finish its current request. The offline `observe` and `trace` files still
work independently and cannot launch checks.

- **Runs** opens the history, question sets, new agent tests, saved
  reports and study plan preview. A targeted scan offers **Test source
  choice**. Completed manual tests offer **Review replies**.
- **Journey** opens a recorded attempt. Inspect the question and each
  recorded call. **Result** appears when the trial has an outcome.
  Open the full run for skipped work, request logs and live updates.
- **Compare** opens a pair of runs. **Evaluations** holds saved baselines,
  comparison plans and repeat history.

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

### Inspect a saved study offline

Register only a trusted synthetic grant directory with
`--import-discovery DIR`. Loading checks identities, coverage, scores
and file types. Keep the original private files in place. Validation
does not authenticate the records. In the CLI, inspect stored studies
with `workspace list --kind discovery --compact` or
`workspace list --kind procurement --compact`, then `workspace show ID`.
Use the same workspace and any required import registration each time.

### Live agent tests

1. From **Runs** select **New agent test**, or follow **Test with an agent**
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
6. Select a matrix cell and choose **Follow this journey**. Distinguish
   a reported total, returned rows and the rows kept for a later request.
   A request write cannot establish receipt, understanding or use. Check
   the recorded grade separately. Open the full run to count unanswered,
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
| Manual review | No key. In **Journey** open a finished manual attempt and select **Result → Review reply**. Mark it accepted, needing work or pending. Even declined answers stay outside automated accuracy and matched comparisons. |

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
response from a successful portal request was included in a later request.
It distinguishes no tool call, no successful data, undelivered data and
missing evidence. A redirect or error page cannot establish delivery.
Check relevance and scope before accepting an explanation. A page of
records and a reported total alone cannot verify a distinct count.
Reports include delivery totals alongside human decisions. Neither
enters automated accuracy.

**Storage and comparisons.** The workspace stores private references
in a separate owner-only `grading.json` file inside the owning question
set. It keeps a redacted reply in an owner-only `review.json` inside
the test run. The cap is 1,000 characters. Historical grant
evidence trials could retain up to 4,000. Both are local plaintext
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

For an authorized private review of a manual reply, run
`workspace review RUN TRIAL --private`. Trial numbers start at one.
Use `--out` with a fresh private file to keep replies off stdout.
Inspect the recorded calls separately. A count of complete rows cannot
identify those rows or establish that several pages were disjoint.

The [historical grant protocols](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#claim-level-evidence)
recorded separate checks for counts, supporting examples, calculations
and corrections. Keep the first reply distinct from any assisted retry.
For archived evidence, inspect the original trial and report. Starting
a new manual test does not reproduce those protocols.

#### Reuse a configuration

On a supported test, **Save configuration** creates a named shortcut
under the agent test form. Keep the original run and question set.
Reopening a configuration resets consent and trace selection. Use
[named evaluations](../src/opendata_agent_check/workspace/guide.md#named-evaluations)
for a fixed baseline and measured repeats. A changed client tool menu
can affect results even when the portal stays the same.

#### Generated calculations

On each fully read table, the workspace selects the first eligible numeric
measure and category in field order. Saved questions retain their fields.
Review the measure and units before launching a test.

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

In [earlier grant trials](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#dedicated-aggregate-operations),
`tasks.aggregate_tools` identifies the tool menu and
`tasks.aggregate_questions` lists eligible question IDs when recorded.
Inspect the recorded calls to distinguish a verified whole-table result
from a sample. New tests can still use generated calculation questions
with ordinary access methods.

#### Private run files

Each generation job saves private `questions.json` and `requests.jsonl`.
A finished test saves its selected questions, `results.json`, `report.md` and
`requests.jsonl` under its workspace ID. **Save private trace** adds
`trace.jsonl` when available. Treat it as sensitive because it can include
data, replies and answers. The workspace retains cleaned call metadata
independently. Removing a question set prevents its reuse while existing
test results remain available. A missing trace does not erase the grades.

### Reports and retention

On a portal check, agent test or comparison, select **Generate report**.
Source tests use **Report**. In the preview, choose **Save report**, **Markdown** or **Printable HTML**.
Reopen saved copies under **Runs → Saved reports**. A partial run can
produce a partial record only. Reports include run IDs, platform where known, counts, limitations,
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

**From 0.9.0.** `access.robots-api` gains `disallowed_to_this_client_at_portal` in its evidence: how many of the requests disallowed to this tool were at the portal's own origin. Statuses and the results schema (0.5) are unchanged.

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

The [historical inventory](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#aggregate-inventory)
measured native calculations on the local synthetic grant fixtures used
in the [compact study](compact-operations.md). The table identities below describe
the [retired trial tools](#dedicated-aggregate-operations).

| Fixture | TLS origin pinned to 127.0.0.1 | FY 2025 table |
|---|---|---|
| DKAN | `https://oac-dkan.ddev.site` | `4da477e4-3498-5c0a-bc7c-1de6b62b3521` |
| CKAN | `https://localhost:8443` | `81c04378-5c73-44b9-ab24-c78559b3e8e4` |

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

The inventory supplies the table identity and calls each route directly.
It cannot establish whether an agent found, chose or received an operation.

### Present aggregate paths

The [historical presentation](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#present-aggregate-paths)
used [recorded setup comparisons](aggregate-paths.md). For current
runs, [inspect saved traces](#opt-in-to-replay) privately. A comparison
between client tool menus differs from a portal change.

### Answer quality

The [historical demonstration](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#answer-quality)
illustrated [grouped replies](aggregate-paths.md#when-the-facts-match-and-the-format-fails).
For a recorded test, inspect the original grade, factual agreement
and format separately. Keep unchecked facts unknown and count skipped
trials in the schedule. See [Recording grouped answers](#recording-grouped-answers)
for the current output fields.

#### Verified grouped answers

For the FY 2025 DKAN and CKAN recordings, consult the
[historical decision protocol](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#verified-grouped-answers).
The recorded checks distinguish whether a submission followed the required
format, whether evidence reached the model and whether its facts agreed.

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

A missing trace leaves receipt unverified. See the
[two-portal comparison](verified-evidence.md) for the measured effect
and the separate instruction given to agents.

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
  without a phrase identifier.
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
these counts. The [historical minimum study](#dkan-minimum-digital-twin)
used separate evidence for its source order and cutoff.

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

The [archived minimum walkthrough](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#dkan-minimum-digital-twin)
reconstructed a [preview cutoff](model-aggregates.md#why-gpt-oss-kept-reporting-16500-on-dkan).
Returning an entire table can still leave the minimum outside the preview.

### CKAN maximum Digital Twin

The [archived maximum walkthrough](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#ckan-maximum-digital-twin)
used a [recorded page sequence](compact-operations.md). The largest
value on eight pages was below the maximum in the full table.

### DKAN zero-awards Digital Twin

The [archived zero-count walkthrough](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#dkan-zero-awards-digital-twin)
illustrates the [format study](answer-formats.md). Valid JSON can contain
unsupported zeros. Check the data calls independently.

### Grant Digital Twin

The [archived grant walkthrough](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/docs/reference.md#grant-digital-twin)
used a separate synthetic source file to distinguish rows from distinct
values. Ordinary exports show what the run recorded.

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
unrelated datasets or websites. The following research procedures use checkout tools.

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
