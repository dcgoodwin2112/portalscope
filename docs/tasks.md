# The task test (layer 6)

Asks one model a file of questions about one portal, under up to four conditions, and counts what it got right. A run costs model tokens; nothing is asked of a model until the bounds are printed.

What a result is evidence of: this model, on this portal, with these questions, on this day. It is not a score of the portal and not a statement about agents in general. The layer is tested with a scripted model and a local fake of both providers; real-model runs have been made with the Anthropic provider (9 December 2026, a fixture portal) and through the OpenAI wire format (13 December 2026, four local models, a local CKAN); and on 14 December 2026 with the Anthropic provider on that CKAN (`claude-sonnet-5-5`, 13 questions, four conditions).

## 1. Write questions

```bash
portalscope questions https://data.example.gov/ --out questions
```

Reads a sample of tables whole through the portal's API and writes `questions.json`: questions with one checkable answer each, made from templates (`--per-template N` of each; default 5, 1 to 20).

| Template | Asks |
|---|---|
| `row-count` | how many rows a table has |
| `distinct-values` | how many different values a column holds |
| `keyed-value` | the value of one column in the row a key names (not a column with one value in every row, nor a value written in the dataset's or table's title) |
| `column-holder` | which one of several listed datasets has a table with a named column. No longer generated (below); a file that holds one is read and asked as before |

`column-holder` questions are not generated since 13 December 2026: with no tool, three of four models named the dataset for most columns from the titles alone (a column's name describes its table), so the template measured a guess.

The file holds no answer: each question carries a fingerprint of its answer, and the answer is worked out again from the portal when the questions are asked. A question whose answer has changed since is `stale` and is not asked.

The [workspace generator](reference.md#generated-calculations) also writes
`sum`, `average`, `minimum`, `maximum` and `grouped-counts` templates. The
CLI can run these files. The CLI generator retains its original defaults.

[Custom questions created in the workspace](reference.md#portal-verified-questions)
use the same portal templates with an additional `inputs.wording` field.
The wording contributes to the ID. The grader rechecks the selected
calculation against the portal. Reuse the saved file without editing it.

For a [workspace bulk import](reference.md#bulk-question-imports), use the
separate `portalscope/questions/1` template. It lists calculations to verify
and cannot supply grading keys. After verification, the saved revision
uses the ordinary CLI questions format when all questions are portal-derived.

For [private workspace grading](reference.md#private-grading-and-manual-review),
use the separate `portalscope/grading/1` format. A workspace revision with
user-supplied or manual questions requires the workspace to run. Its
prompt file deliberately omits the answers required by CLI hand entries.

**Hand-written questions** go in the same file's `questions` list:

```json
{"template": "hand", "text": "Which agency publishes the transit ridership dataset?", "kind": "string", "answer": "Metro Transit"}
```

| `kind` | Scored by |
|---|---|
| `integer` | the exact whole number. The answer in the file is a JSON number (`42`, not `"42"`) |
| `number` | within a relative tolerance of 0.000001 of the answer (a JSON number), or of `"tolerance"` where the question states one (0 up to 1; 0 is exact). Compared as exact decimals |
| `string` | exact text, after trimming, case folding and removing one pair of surrounding quotes |
| `grouped-counts` | one count for each category in the order given below, with a choice of submission format |
| `key` | a dataset's identifier exactly as the portal writes it, or its title compared as a `string` |
| `text` | a judge model (`--judge-model`); without one the trial is `ungraded` |

A hand-written answer is in the file in the clear. Keep the file as you would the answers.

### Grouped counts

For a table of bids, put this entry in the file's `questions` array.

```json
{
  "template": "hand",
  "kind": "grouped-counts",
  "table": "Bids",
  "column": "status",
  "categories": ["Open", "Closed"],
  "answer": "0 137"
}
```

Use 2 to 12 distinct labels. Table, column and category names must each be
a single printable value of at most 80 characters that survives redaction.
Supply one nonnegative count per category in the same order, separated by
single spaces. Use up to 12 digits with no leading zeroes except for zero.
PortalScope builds the question, so omit `text`. Only the grader receives
the expected counts. The operator supplies and verifies this answer key.

| Add to `portalscope tasks` | Example accepted reply | Recorded format |
|---|---|---|
| Nothing, or `--answer-format line` | `ANSWER: 0 137` | `answer-line/1` |
| `--answer-format json` | `{"Closed":137,"Open":0}` | `category-counts/1` |

JSON requires one complete object with each exact category name once,
in any order. Each count must be a JSON integer from 0 to 999999999999.
A valid object with incorrect counts grades as `wrong`. Missing, duplicate
or additional keys, fractions, booleans, fences and trailing control text
give `no-answer`. A final `NO ANSWER` line records a decline.
For a scripted model, use a raw step such as
`{"text":"{\"Closed\":137,\"Open\":0}"}`. An `answer` step adds the line prefix.

The option also recognizes the original FY 2025 grant question asking
for Competitive, Continuation, Cooperative agreement and Formula counts
on DKAN or CKAN, with or without the table ID. Its original identity
and ordered-line wording are preserved. JSON replaces both the system
and question instructions. Generated grouped questions also support both
formats. Other hand-written strings and scalar questions retain their usual
prompts. A JSON run with no eligible
question stops before any request.

## 2. Ask them

```bash
export ANTHROPIC_API_KEY=...
portalscope tasks https://data.example.gov/ --questions questions/questions.json \
  --provider anthropic --model MODEL_NAME --out tasks
```

| Condition | The model has |
|---|---|
| `alone` | nothing but the question |
| `fetch` | one tool: GET a URL on the portal's origin |
| `fetch-guided` | the same, and a note on the platform's API (`--guidance adapter`) or the portal's own description of it (`--guidance portal`) |
| `mcp` | the tools a paired profile approves on an MCP server (`--mcp` or `--mcp-command`, with `--profile`) |

A condition that cannot run is reported `unavailable` with the reason, and is counted nowhere as a failure. `mcp` is `unavailable (portal-under-path)` where the target URL has a path and every tool a model would be shown takes the portal's address (the shipped CKAN profile): none of them would be called ([reference.md](reference.md), "A portal under a path"), so no model is asked. A reason that already kept the condition from running is given first: on a portal whose `robots.txt` closes its API, the reason is `robots-disallowed`.

The reasons a condition is unavailable for: `no-mcp` (no server was named), `no-profile`, `no-platform`, `no-guidance` (`fetch-guided`: nothing to give), `robots-disallowed`, `portal-refused`, `portal-budget`, `mcp-refused` (no session could be opened), `mcp-budget`, `time`, `no-capability` (the profile approves nothing a model could be shown), `portal-under-path`. Trials are interleaved across conditions, so a run that is cut short has asked each open condition about the same number of questions.

Options beyond `check`'s:

| Option | Meaning |
|---|---|
| `--provider anthropic\|openai\|scripted`, `--model NAME` | No default. `openai` is any endpoint that speaks its chat completions API. For `scripted`, `--model` is a script file (below) |
| `--base-url URL` | Another address for the provider's API, for example `http://127.0.0.1:11434/v1` |
| `--model-local` | Allow a private or loopback address for the model, and plain `http` to loopback |
| `--model-key-env NAME` | The environment variable that holds the key. Default: the provider's own (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`), and only for the provider's own address: an address you give is sent no key unless you name the variable |
| `--judge-model NAME` | A model on the same provider, for `text` questions |
| `--answer-format line\|json` | Submission format for [grouped counts](#grouped-counts) only. Default `line` |
| `--conditions a,b` | Default: `alone`, `fetch` and `fetch-guided`, and `mcp` when a server is named |
| `--trials N` | Attempts at each question in each condition (1 to 10; default 1) |
| `--max-tokens N`, `--max-seconds S` | The run's allowance (default 2,000,000 tokens in and out together, at least 10,000; 3,600 s). The last request can pass the token allowance |
| `--reply-tokens N` | The most one reply of the model may be (default 4,096; 256 to 16,384). A reply the provider ends at it ends its trial as `limit (output-tokens)`. The provider is asked to keep to it and is not checked: a scripted model is not held to it. Each request reserves it against the run's allowance, so `--max-tokens` must be at least 5,904 more, and never under 10,000 (what a request is shown can need more than that). A longer reply takes longer, and a request's 60 seconds do not grow with it: at 50 to 80 tokens a second a reply over about 4,000 tokens is a `provider-error (timeout)`, so raise it only for a model fast enough. Sent as `max_tokens`: where a provider or endpoint answers HTTP 400 to the value, or to the name, each such trial is recorded `provider-error (bad-request)`. A request that was refused is counted against the run's allowance as it was reserved (the reply limit and what it was shown), so a run of such trials ends `tokens` sooner than its allowance suggests. Runs with different values are not compared as one model |
| `--max-requests N` | Portal request budget (default 240) |
| `--mcp-max-calls N`, `--mcp-max-requests N` | The most MCP tool calls (default 120; up to 1,000), and the most requests written to the server, setup and teardown included (default 160; up to 1,200). Connections are capped at twice the request cap. A run of several attempts needs more than the defaults: see [validation.md](validation.md) |
| `--track-data FILE` | With `--trace`, count complete rows and optionally values in a prepared fetch or MCP preview. See [Tracking data visibility](#tracking-data-visibility). |
| `--track-guidance FILE` | With `--trace`, measure a public phrase in fetch results or label an explicit control. See [Tracking one example](#tracking-one-example). |
| `--trace` | Also write `trace.jsonl`: what was said in each trial ("A trace", below). Off by default |
| `--price-in`, `--price-out` | Per million tokens. With both, an estimate of spend is printed. The tool ships no prices |

Limits that are not options: 12 model replies and 8 tool calls a trial; 60 seconds for one model request, after any wait before it (one a provider asked for, at most 60 seconds, or this client's own after a failure, at most 30; a provider that asks for a longer wait, or gives a date, ends the run as `model-closed`) (a slow local model that takes longer fails each trial with `provider-error (timeout)`); at most 2,000 trials scheduled; model requests capped at the bound printed before the run.

`--max-seconds` is the end for every request. A program started with `--mcp-command` that does not stop when asked is given up to 4 more seconds before it is killed.

## 3. Read the result

For [grouped counts](#grouped-counts), the terminal, report and Observatory
show the original grade alongside fact and format checks. A complete answer
in a different representation can have matching facts and a failing format.
See [answer quality](reference.md#answer-quality) for recording versions,
unknowns and comparison rules.

`report.md` gives, for each condition, **correct of completed**, with wrong, no answer, judged, not graded, cut short and skipped beside it, and then each two conditions side by side over the question-and-attempt pairs both completed. There is no percentage and no score.

- A trial cut short (a limit, a refusal by the portal or the server, a provider error; and, for `mcp` where the target URL has a path and a model is shown tools of both kinds, a call to one that takes the portal's address: recorded as `refused`, `portal`), not graded (a `text` answer with no judge, or whose judge gave no verdict; the reason is on the trial in `results.json`) or skipped is counted as that, never as a wrong answer. A reply the provider itself stopped or filtered is the model's: it counts as no answer.
- `run.complete` is true only when every question of the file was asked, every condition asked for could run, every scheduled trial ran and no origin stopped. Where it is false the report says which.
- `results.json` (schema 0.5, member `tasks`) holds counts, fixed words, identifiers and versions. It holds no question text, no answer, no prompt, and nothing a model, a portal or a server wrote.
- A question's fingerprint lets a reader test a guess at its answer, and gives a small one away. Answers made from a public portal are public anyway; do not share results from hand-written questions whose answers must stay private.
- `compare` sets two task runs side by side only for the same portal, model, prompt version, answer format for shared questions, judge and trial limits, and then only over the pairs both runs completed. Everything else is listed as a difference in coverage. A model reached at an address whose path is anything but `/v1` (a gateway, say) is not identified in the results, because a path can hold an access code: such runs are never compared.
- For each condition `compare` also prints the count per attempt, how many questions were right more often, less often and as often, correct of all the trials both runs set out to make (completed or not: a run that lost trials and was right in the rest does not read as the better one), and for each run its trials cut short and skipped, by reason, and the work done (tokens, tool calls attempted, model requests) over all its trials. `--common-with RUN` (repeatable) keeps only the pairs that run completed too, so several comparisons count the same trials. How to use these for a before-and-after: [validation.md](validation.md).
- A request made during a trial carries `condition` and `trial` (the trial's place in `tasks.trials`, from 1) in `requests.jsonl`. Both are written by this tool.
- `requests.jsonl` holds every URL a model asked the portal for, query values removed. A model writes those paths: words of a question, or of its guess at an answer, can be in one. The expected answer cannot: no model is given it.

## A trace: what was said (`--trace`)

By default a task run writes no text a model, a portal or a server produced, but for the addresses a model asked for (in `requests.jsonl`, above). `tasks ... --trace` also writes `trace.jsonl`: for each trial, what the model was shown, each reply, each tool call the client ran with its arguments, what came back, and the answer read. Then:

```bash
portalscope trace tasks        # writes tasks/trace.html; --out FILE for another place
```

One HTML file with no script and no outside resource: each question, its trials, and each trial's steps in order, with the request lines of `requests.jsonl` beside the call that made them. It makes no request and adds no finding: it is for reading why a trial went as it did.

- **A trace holds portal data and model text.** Each text is cleaned before it is written and capped (4,000 characters; a call's arguments 1,000; an answer 300); a cut is marked on the text that was cut. Replaced by `REDACTED`: this run's own secrets; an MCP server's session ids; in an address that starts with a scheme or a `/`, its credentials and the values of its query as in `requests.jsonl` (paging and shape values stay); a `name=value` whose name reads like a credential's (`;jsessionid=`, `#access_token=`); authorization lines; long tokens. An address written any other way (`host/path?q=...`, `path?q=...`) has its query value replaced up to the first quote only: a trace holds what a model wrote, search words among it. Taken out before the cleaning: characters that cannot be seen or that reorder text (controls, zero-width, bidirectional and tag characters, fillers, variation selectors), so that a value split by one is seen whole; unassigned and private-use characters are kept. The page takes none out: one it finds is shown as `\ufffd`. **Not** replaced: a value a record labels (`"keyword"`, `"author"`, `"password"`): in a record those are the data, and the model was shown them. So the page can differ from what the model read only where something was replaced or taken out. A trace of a non-public portal is as private as its data. Both files are written readable by their owner only.
- **An answer beside the outcome `correct` is the answer.** Do not share a trace of hand-written questions whose answers must stay private. The trace holds no expected answer, fingerprint or question id (a hand-written question's id is made from its answer): questions are numbered.
- A reply says how many tool calls it asked for; a call has an entry once the client reached it. Calls after one that ended the trial have none.
- **Not recorded:** the name and arguments of a call the client did not run (they are the model's text, and the client does not send them back to the model either: the trace gives the client's reason); a judge's exchange; the key, any header, the provider's raw reply. The fixed text every trial opens with is printed from the tool, not from the file.
- The file is at most 16 MiB: past that it ends with an entry saying it was cut, and the page says so. An error in the recorder costs the trace and nothing else: the report says no trace was kept.
- `trace` refuses files that are not of one run, or not whole: the trace's header holds the SHA-256 of the `results.json` and `requests.jsonl` written with it, and every trial of `results.json` must be there, in order, as the trial and the question `results.json` holds in that place, to its end (unless the trace says it was cut). Without `requests.jsonl` the page lists no requests. An existing page is not written over, and `tasks` does not write into a directory that holds one. The text every trial opens with is printed only where the run's prompt version is this tool's.
- A scripted run's trace shows the script's replies.

## Tracking data visibility

To measure how much of one table fits into an agent’s input, add
`--trace --track-data data.json` to a `portalscope tasks` command. The file
is a local UTF-8 JSON object of at most 4,096 bytes. Substitute the exact
CKAN resource ID or DKAN distribution ID used in the fetch URL or MCP resource argument.

```json
{"table_id":"81c04378-5c73-44b9-ab24-c78559b3e8e4","column":"amount_usd"}
```

Omit `column` for row counts only. Choose a public column by its exact,
case-sensitive name, up to 200 printable characters. Use the table identifier
format accepted by the adapters. A duplicate key, extra option, malformed
file or missing `--trace` fails before any request. To track guidance too,
pass `--track-guidance note.json` separately. Neither option changes the
prompt, request, grading rule or model allowance.

The recorder writes measurements to **private `trace.jsonl`**. Keep
the configuration with the run so you know which table and column you
selected. The new fields contain fixed labels, flags and counts. Ordinary
excerpts can still contain identifiers, records, queries and answers.
Older readers may reject tracked traces. Existing recordings acquire no
measurements.

Run the following command from the parent directory of a saved run named
`tasks`. It prints one line per measured call and builds the private,
offline [Data visibility view](reference.md#table-data-visibility).

```sh
portalscope observe --tasks tasks --include-trace --out visibility.html
```

Omit `--include-trace` to keep the questions, answers, excerpts and
per-call measurements out of the summary export. The separate `trace`
command remains a script-free transcript.

### Reading one call

The `data_tracking` header records the measurement version, the character
limit per field and whether a column was selected. A matching fetch call
can carry a `coverage` object.

| Fields | What the numbers mean |
|---|---|
| `scope`, `limit`, `offset` | Recognized page, filtered query or unknown scope. Explicit paging parameters only. DKAN’s reported `applied_limit` is separate. |
| `state` | `measured` for a usable response, `body-cut` at the transport limit, `unavailable` for an unsuccessful request or `unknown` when the prepared data cannot be measured reliably. |
| `total_status`, `total`, `total_kept` | Reported, estimated, inconsistent or missing query total. Where a count is available, the flag says whether its value fit. A reported count is a portal claim. |
| `length`, `kept` | Characters before and after the field limit, after cleaning and before the outer JSON quoting. These differ from HTTP bytes, token counts and the 4,000-character saved excerpt. |
| `rows`, `rows_kept` | Returned row objects and the number that fit completely. |
| `values`, `values_kept`, `missing`, `nulls` | Present non-null column values and the number that fit completely, plus rows missing the key or containing an explicit null. A value can fit before its row closes. |

Read each call separately. A result with 10 of 202 rows and all 10 intact
points to a short page. If 202 rows came back but only 113 amounts fit,
the client shortened the prepared field. Both limitations can occur together.
Do not add overlapping pages or treat a filtered count as the table size.

The measurement precedes dispatch. Check the call’s existing `shown` flag
and look for a later reply in the same trial. A budget stop can prevent a
prepared result from being sent. A written request may receive no reply.
Neither event establishes what the model used to answer.

### Measurement limits

For MCP, a successful profile reading of `query_rows` or `sample_rows`
for the configured resource can carry `mcp_page`. Each measurement needs
a linked, answered request. The formatter fits whole rows into the
message. Compare `rows` returned with `rows_kept` after formatting.
For the optional column, `values_kept`, `missing` and `nulls` describe
only those retained rows. Zero, false and empty strings are values.
The server may supply a `total` or mark a response `partial`. A sample
or the absence of a warning cannot prove complete coverage. Use
`observe --include-trace` with the request log. A shortened excerpt may
prevent recounting, and the tracking configuration stays external.
Treat the counts as recorded observations. Generic JSON fallbacks,
errors and ambiguous or masked readings may have no measurement.

For native access, only direct and guided fetches to CKAN `datastore_search` and DKAN
`datastore/query` qualify. The tracker checks one sent GET for the selected
table. It measures complete HTTP 200 `application/json` results in the
fetch tool’s prepared representation. SQL calls do not qualify.
Other query parameters, including distinct or grouping options, can make
scope unknown. A masked result or an unsupported layout can leave counts
unknown. Missing measurements never establish zero. The fetch tool can
normalize keys and values before measurement. Establishing the contents
or order of the original table requires separate source evidence.

To reproduce both grant examples from a checkout without a model account,
run `python -m unittest tests.test_data_visibility tests.test_observatory_visibility`.
These tests use a loopback server, invented data and scripted replies.
The DKAN fixture
matches the study’s character positions. CKAN uses its own synthetic
layout. The results describe these fixtures only.

## Tracking one example

Before running a test, choose a distinctive, public sentence from the guidance
you expect a portal to return. Give `tasks` both `--trace` and
`--track-guidance note.json`. The file holds one JSON object, up to 4,096 bytes.

```json
{"source":"table","phrase":"Two grants can have the same amount."}
```

Use `table` for a table API response or `dataset` for a dataset metadata
response. Supply 8 to 500 printable characters on one line. The match is
literal and case-sensitive across the selected type of result. Choose words
unique to the note. The measurement does not prove which JSON field supplied
them. For a run where you deliberately added no example, use
`{"source":"table","control":true}`. This is an operator declaration.
The option never inserts, rewrites or removes guidance.

Version 1 of this optional measurement covers the portal's own CKAN and DKAN
fetch routes. It records a source and control flag in the trace header.
The trial and numbered call bind each observation to its reply and request.
Added fields contain only fixed labels, flags, ordinals and character counts.
The ordinary private trace may still include the note, question and submitted
answer. Keep the configuration and exports private. A reader from before this
extension may reject a tracked trace. Ordinary traces retain their format.

Measurement uses the cleaned tool data before the outer JSON quoting that
protects the model input. It counts Unicode characters, including any JSON
escapes already inside the result. Offsets in the trace start at zero with an
exclusive end. The viewer numbers characters from one. If a note ends after
20,000 characters, the field omits some or all of it. The 4,000-character trace
excerpt is shortened separately. Ambiguous matches, masking that prevents a
match, missing logs and uncertain writes leave gaps. An absent phrase refers
only to measured results. It says nothing about the rest of the site.

The feature makes no additional requests, changes no messages or grades, and
does not inspect model reasoning. MCP, adapter guidance and information already
in the question are outside this measurement. Use
`portalscope observe --tasks RUN --include-trace --out replay.html` to inspect it.

## What a model can and cannot do

Enforcement is the client's, not the model's.

- **The portal's text is data.** Titles, column names, cells, pages and tool results reach a model inside labelled fields, as one quoted string each. Tool descriptions and other words an MCP server says of itself are never shown.
- **`fetch` is GET, to the portal's origin only.** Not to an origin allowed for the checks, not to a private address, not through a redirect (the target is returned as data). `robots.txt`, the request budget, pacing and refusals apply as they do to a check.
- **MCP calls are the profile's.** A model names a capability and its arguments; the client builds the call. Unapproved tools, other arguments, and identifiers that are not keys are refused before anything is sent.
- **A refusal ends requests to that origin** for every condition that uses it. `alone` goes on. Two things to know: a model's fetch of an API path `robots.txt` disallows closes `mcp` for the rest of the run, whatever the profile, because what this client may not fetch it does not have fetched for it; and when reading the answers before the first trial already leaves the portal refused or its budget spent, the run ends there and `alone` is not run by itself.
- **The key goes to the model's address and nowhere else.** It is never an argument, never written, and a program started as an MCP server is not started if its environment or arguments would hold it.
- **An expected answer is the grader's.** No solver is sent anything that depends on one; only a judge sees one, with the candidate answer, and must reply with one word.

Stated limits: a model can still be misled by what it reads, and answer wrongly; a judge can be talked round by the answer it grades.

## A scripted model

For trying the plumbing without a model:

```json
{"format": "opendata-agent-check/model-script/1",
 "default": [{"answer": "7"}],
 "trials": {"QUESTION_ID": {"fetch": [{"calls": [{"name": "fetch", "arguments": {"url": "/api/1/search"}}]}, {"answer": "12"}]}}}
```

`QUESTION_ID` is a question's `id`: in `questions.json` for a generated question, and for a hand-written one (whose id is made from its text, kind and answer) in the `results.json` of an earlier run. A script that names a question the file does not hold, or a condition that is not one of the four, is refused; so is one with steps for a hand-written question that another repeats word for word. Each step is one reply: `answer` (the answer line), `text` (a whole reply), `calls` (tool calls) or `error` (a provider error category). A scripted run reads no key and writes no request to any provider; its report says so. `tools/wheel_tasks_check.sh` runs one against each fixture portal and compares the outcome with `tests/fixtures_expected/tasks-*.json`.
