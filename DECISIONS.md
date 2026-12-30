# Decisions

Choices made without the owner, newest last. Each: date, choice, reason, how to reverse. Owner decisions are in `PLAN.md`.

## Log

- **2026-12-06. Build backend: setuptools (>=77).** Needed to produce a wheel; build-time only, not a runtime dependency. PSF-style licence. Reverse: change `[build-system]` in `pyproject.toml`.
- **2026-12-06. Tests use `unittest`; no linter or formatter yet.** Keeps the project free of development dependencies. Reverse: add one to CI.
- **2026-12-06. CI uses `actions/checkout` and `actions/setup-python`, Python 3.11 to 3.14.** 3.11 is the floor the plan names. Reverse: edit `.github/workflows/ci.yml`.
- **2026-12-06. NAT64, 6to4 and Teredo addresses are refused outright,** instead of judged by the IPv4 address inside them as the phase plan first said. Python versions disagree on whether these prefixes are global, and a portal reachable only that way is unlikely. Reverse: remove the prefixes from `_NON_PUBLIC` in `netpolicy.py`.
- **2026-12-06. Query values for `id`, `resource_id` and `q` are redacted by default.** They are free-form, so a portal-supplied URL could carry a credential in them. Code that builds a URL itself passes them as `extra_safe`. Reverse: add them to `SAFE_QUERY` in `redact.py`.
- **2026-12-06. The fetcher sends GET and HEAD only.** Every read the plan needs has a GET form on DKAN and CKAN, and it keeps "no write operations" true by construction. Reverse: widen the check in `Fetcher.fetch`.
- **2026-12-06. The vantage point is an operator label (`--vantage`), default "unspecified".** The tool does not record the host name or address of the machine, because results may be published. Reverse: collect it in `cli.py`.
- **2026-12-06. `--interval` below one second needs `--allow-private`.** A faster pace is for a local development site only. Reverse: the check in `cli.main`.
- **2026-12-06. A robots.txt that redirects off the allowed origins is treated as unreachable,** which stops the origin. RFC 9309 lets a crawler follow such a redirect; this tool does not leave the origins the operator named. Reverse: `--allow-origin` the other origin.
- **2026-12-06. Other 4xx answers for robots.txt (not 401, 403, 429) mean "no rules",** as RFC 9309 says; the plan named only 404 and 410.
- **2026-12-06. An existing `results.json` is never overwritten;** the run stops before any request. Reverse: the check in `cli.main`.
- **2026-12-06. `--ca-file` adds to the system's authorities** rather than replacing them.
- **2026-12-06. The preflight reports two findings, `access.robots` and `access.home`.** The CLI skeleton needs one path through the fetcher to produce the three files; the rest of layer 1 is Phase 1.
- **2026-12-06. `--out` defaults to `oac-results`; `--max-requests` is capped at 1000 and `--interval` at 3600 s.** Bounds on operator input the plan did not give. Reverse: `cli.py`.
- **2026-12-06. `deflate` is decoded as well as `gzip`;** any other content coding is returned undecoded and flagged, and stops the origin when it is on robots.txt.
- **2026-12-06. `Fetcher.fetch(extra_safe=...)`** lets an adapter keep query values it built itself (`resource_id`, `q`) visible in the log for the first hop only.
- **2026-12-06. A response whose headers cannot be parsed stops the origin,** like a refusal: a `Retry-After` in headers that were never read cannot be ruled out.
- **2026-12-06. The RFC 9309 reserved-character example is honoured for disallow rules only.** A disallow also matches when both sides agree after decoding encoded reserved characters; an allow never gains that way. The cautious reading of two RFC statements that pull against each other.
- **2026-12-06. Untrusted text in `report.md` is written inside code spans,** the one place Markdown renders nothing, including automatic links.
- **2026-12-06. `http.client` error messages are replaced by the error's kind,** because they quote what the server sent.
- **2026-12-06. Interim responses (1xx other than 101) are skipped, at most five;** a response with a malformed header line stops the origin, because headers after that line were never seen.
- **2026-12-06. `tools/mutation_check.py` mutates temporary copies in parallel** and never touches the working tree.
- **2026-12-06. Any failure to read the headers after a status line stops the origin,** including a reset or the deadline, not only malformed headers. A `Retry-After` among headers that were lost cannot be ruled out. This replaces the narrower rule above.
- **2026-12-06. A URL with a backslash and an `@` is shown as `[url-with-backslash]`.** Readers disagree on where its userinfo ends, so no part of it is shown.
- **2026-12-06. Not changed: repeated `100 Continue` responses are not counted against the five-interim limit.** `http.client` consumes them itself; they are bounded by the read limit and the hop deadline.

- **2026-12-06. A request to a URL that already asked for authentication is answered from memory,** for marked and unmarked callers alike: the plan says that URL is not retried.
- **2026-12-06. A DKAN 401 with an HTML body stays a refusal.** Drupal's own "authentication required" page is HTML, which cannot be told from a gateway's login page, so the narrow case does not cover it. On a DKAN site that closes its API to anonymous users, the first API request therefore stops the run. Reverse: recognise Drupal's page in the DKAN adapter.
- **2026-12-06. The 401 form of the narrow case needs an empty body or a JSON object,** narrower than the plan's "a body that is not HTML": text of any declared type can be a gateway's page (a reviewer showed UTF-16 HTML served as `text/plain`).
- **2026-12-06. Pacing is measured from the end of the previous request,** so a slow connection does not use up the interval.
- **2026-12-06. Tests cannot reach past this machine.** `tests/__init__.py` replaces the default resolver and dial with guards. Added after a test of mine, during this change, let two runs resolve and possibly request a public host.
- **2026-12-06. A download or dictionary on an origin named with `--allow-origin` is requested.** The plan says "same-origin only" in layer 4 and, in the fetcher section, that operator-named origins may be requested; the second is the operator's explicit choice. Reverse: a per-request restriction in `Fetcher.fetch`.
- **2026-12-06. CKAN's sample is chosen by package name; the saved sample holds package ids.** `package_list` gives names in one request; listing ids needs full search pages. A rename can change a fresh sample but not a `--same-sample` rerun.
- **2026-12-06. Phase 1 is gated on loopback fixture portals written from platform source,** not on the Docker Compose fixtures the plan names (see Parked).

- **2026-12-06. A URL whose path holds a `.` or `..` segment (encoded or not) or an empty segment is not requested.** Servers rewrite such paths, so robots.txt rules would be matched against a path other than the one served. A reviewer reached a disallowed path through `/files/../private/`. Cost: a portal that links `//` paths has those links reported `not-tested (blocked)`.
- **2026-12-06. Portal text is cut only between tokens, and never inside a quoted value;** error messages are redacted whole before they are cut. A URL or quoted password cut in the middle is no longer recognisable as a secret.
- **2026-12-06. Redaction also covers `user:password@` without a full scheme, `pwd`, and `pass` before `=`.** A bare `pass:` is left alone because it is the tool's own status word.
- **2026-12-06. `access.robots-agents` counts an agent that robots.txt does not name as falling under its `*` group,** as RFC 9309 says; so a site that allows only named bots fails this check.
- **2026-12-06. A distribution whose identifier fails validation is left out and counted;** one with no identifier at all is kept as "unmatched" and is not compared across runs.
- **2026-12-06. `pages.content` skips a criterion the metadata cannot supply** (no description to look for, or no distribution URL). The plan lists all three as required; a page cannot be asked to show what the catalogue does not hold. The description is matched as its first eight words in order, so Markdown or HTML in the metadata does not matter.
- **2026-12-06. `api.error-names-columns` passes only when the error text holds every column name of the table as a whole word,** and is run only on a table with two or more columns. It is a reading of free text and can be wrong; the README says so.
- **2026-12-06. A dataset that could not be read is reported `not-tested` in every finding that depends on it;** on replay, "missing" means the portal answered 404, and a dataset the earlier run could not read is sampled afresh.
- **2026-12-06. On CKAN, a `/data.json` that answers 404, 410 or a page that is not JSON is "no export" (`not-applicable`);** any other answer is judged.
- **2026-12-06. Up to 500 distributions are read from one dataset's metadata** (so a replay can find a saved one); three are sampled.
- **2026-12-06. Docs: `docs/checks.md` gives each check's reason, source and evidence strength.** Sources were verified by a research pass on the day; two AI tokens (`Bytespider`, `cohere-ai`) have no first-party page and are kept, marked as such.

- **2026-12-06. A path with an encoded `/` or `\` , or a dot segment followed by `;` or `%3b`, is not requested either;** some servers decode or strip these before resolving the path.
- **2026-12-06. Pacing is kept per server address as well as per origin,** so two allowed origins on one address share the one-second floor.
- **2026-12-06. In free text, an unbroken run of more than 2,000 characters is replaced whole,** and labelled values and loose `user:password@` are found in the same pass and merged where they overlap. Bounded patterns cannot see a credential longer than their bound.
- **2026-12-06. A distribution identifier that repeats within a dataset belongs to the first distribution;** later ones are left out and counted.
- **2026-12-06. When no table could be probed and any sampled read failed, the probe checks are `not-tested`,** not `not-applicable`: the table might have been in what was not read.
- **2026-12-06. `compare` prints ids and keys redacted one by one,** so a key such as `public-key-registry` is not read together with its status as a secret.

- **2026-12-06. `Crawl-delay` is read per group and followed up to 10 seconds;** a longer one is cut to 10 so a run finishes, and the report says what was asked and what was used. Reverse: `CRAWL_DELAY_CAP` in `fetcher.py`.
- **2026-12-06. `access.robots-api` is judged last, from the API requests the run made or was stopped from making,** on every origin they reached, for this client and for the AI agent tokens (first 300 targets). It fails when the client is shut out, and also when the client is let in but an AI token is not. An earlier version judged the platform's API root; replaced in review.
- **2026-12-07. Once a platform is detected, every hop of the other platform's probe is left out of `access.robots-api`,** including a redirect that lands on a disallowed path of the detected platform. A reviewer raised that case; it stays because the run's own requests to the detected platform are judged directly. Reverse: `purposes` in `checks/access.py::robots_api`.
- **2026-12-06. The local CKAN's `robots.txt` was given a group for this tool** so the adapter could be exercised; the stock file was run first and gave the expected `access.robots-api: fail`. Steps: `docs/local-ckan.md`.
- **2026-12-06. Smoke results.** DKAN demo site: 26 requests, every finding matched the request log. Local CKAN 2.11.7: 26 requests, every finding matched the seeded data, including the 403 authorisation error for a private dataset and the 400 for the disabled SQL action. Outputs are kept locally in `smoke/` (not committed).
- **2026-12-07. An origin stopped for unreadable `robots.txt` still takes MCP traffic; one stopped by a refusal does not.** The owner's decision is that `robots.txt` is not applied to the MCP endpoint, and "unreadable" is a `robots.txt` rule (RFC 9309 disallow-all), not a refusal. A challenge page on the MCP path replaces the robots-only stop. Reverse: `_refused` in `fetcher.py`.
- **2026-12-07. An MCP 401 with `WWW-Authenticate` and a body that is empty or one JSON object is the application's answer:** the channel closes, the origin stays open, and it counts toward the origin's shared limit of three such answers. Any other 401 is a refusal. The same narrow rule the owner set for API paths.
- **2026-12-07. A broken MCP exchange is reported, not repaired:** no SSE resume, no GET stream, and no fresh `initialize` after a session expires (the 2025-11-25 revision asks for one). Fewer requests to a server that is misbehaving. Reverse: `mcpclient.py::_request`.
- **2026-12-07. A server's own requests are answered while its stream stays open, at most three in a session:** `ping` with an empty result, anything else with error -32601. The next one ends the read as `budget`.
- **2026-12-07. The MCP endpoint is logged as its origin and the label `mcp-endpoint`,** never its path or query: hosted servers issue endpoints whose path is the credential. Stage 2 must identify the endpoint in results some other way. Reverse: `_McpState.logged_url` in `fetcher.py`.
- **2026-12-07. A coded error page on the MCP path stops the origin,** because a challenge in a page this client cannot read cannot be ruled out. The client asked for `identity`.
- **2026-12-07. A reply to a server request that is not answered 202 ends the request that set it off.** An earlier version read on; a reviewer showed it could report a reply as answered that never arrived.
- **2026-12-07. The MCP session's peer address is pinned at the first connection;** a later answer from the resolver that lacks it ends the MCP part of the run, so a session id is never sent to another address.
- **2026-12-07. A notification, or a reply to a server's request, is acknowledged by any 2xx;** what comes with it is read up to 4 KiB and dropped. The owner's decision on 7 December, replacing a rule that only 202 would do: the specification says 202, but a server that answers 200 is harmless and failing its whole check would be a false alarm. A request is still owed a JSON-RPC answer. Reverse: `unanswered` in `fetcher.py::_mcp_exchange`.
- **2026-12-07. An MCP session id is not registered with the run's redactor.** An independent tester showed a server choosing `mcp-endpoint`, the portal's host or `challenge` as its id and blanking those words in the log and in a later finding. `McpClient.text()` removes the id from server text instead; stage 2 must write server text only through it, and analyse the raw text. Known limit, raised in review and kept: a portal that repeats the id in a later GET response (a `Location` path, a page) has it logged like any other path. The id is the server's own, the server is the one repeating it, and the session is ended when the client closes; hiding it there would need the run-wide registration this entry removes. Reverse: `_take_session` in `mcpclient.py`.
- **2026-12-07. An MCP answer with a repeated JSON key, `NaN` or `Infinity` is `protocol-error`;** parsers disagree on which `id` such a message carries. A real server that emits one fails the check.
- **2026-12-07. A JSON-RPC error code is reported only inside the reserved range (-32768 to -32000);** any other number is the server's to choose and could repeat a credential.
- **2026-12-07. Results name the MCP endpoint by origin and path; `--mcp-hide-path` leaves the path out.** The owner's decision. Results carry an `id` (a truncated SHA-256 over origin and path) only when the path is shown. The owner first chose a hash for a hidden path too, then dropped it on 7 December after a reviewer showed twice that a short path code could be guessed against it. The query is never in the id for the same reason. So `compare` treats two runs as possibly of different endpoints when either path was hidden or either endpoint had a query. Reverse: `Fetcher.mcp_identity`. Reverse: `Fetcher.mcp_identity`.
- **2026-12-07. Plainly shaped tool names are written to results; nothing else of a tool is.** A plan reviewer asked for generated row identifiers instead, since a name could itself be a secret. Kept: a finding must name the tool to be of use, and the name is what the server lists to any client. Names are 1 to 64 characters of letters, digits, `_`, `.` and `-`; any other tool is a row named by position.
- **2026-12-07. `mcp.input-schemas` is a shape check, not JSON Schema validation,** and says so. Full validation needs the parked `[validate]` extra.
- **2026-12-07. `mcp.write-tools` fails when a listed tool looks like it writes,** by annotation or by a verb in its name; a read-only annotation does not clear a name. The name rule can be wrong in both directions; the finding says no tool was called.
- **2026-12-07. Smoke run, local `dkan_mcp_server` (list-only).** With anonymous access granted on the owner's local site: handshake at 2025-11-25 over JSON, a session id issued and ended, 25 tools listed (the 25 read tools the source reading predicted), every static check passed but one. `mcp.write-tools` failed on `get_import_status`: a false alarm from the name rule. Without the grant: one POST, 401, `refused (auth-required)`, nothing further sent.
- **2026-12-07. A tool name that opens with a read verb (`get`, `list`, `search`, `find`, `show`, `describe`, `read`, `count`, `query`, `fetch`, `check`) is not write-shaped by its name,** after the smoke run's false alarm. An annotation still counts. Reverse: `_READ_VERBS` in `checks/mcp.py`.
- **2026-12-07. The walk sends no portal text and nothing from an MCP answer.** Its search keyword is the fixed word `data` unless the profile fixes its own; identifiers come from the portal API's sample; column names read from an answer are used only to judge one error. A plan reviewer showed that a title-derived keyword would send portal content to an endpoint that may be on another origin. Cost: `mcp.search` shows that search answers, not that it finds a known dataset. Reverse: stage 4's "What may flow into a call".
- **2026-12-07. Smoke run of the walk, local `dkan_mcp_server`,** with a draft profile written from the server's own listing (five read tools; kept outside the repository until stage 7): 16 calls sent and answered, every walk finding passed but `mcp.error-names-columns`. That one is the server's: its wrong-column answer is an error with a general message and no `available_columns`, though its output schema names that member. The API check `api.error-names-columns` fails on the same site.
- **2026-12-07. A binding may join the run's column list into one string** (`{"from": "columns", "join": ","}`), found necessary by the smoke run: `query_datastore` takes `columns` as comma-separated text. A column name that holds the separator is refused.
- **2026-12-07. The MCP step runs after the portal checks,** so a refusal on the portal is already known and later stages have the sample. A refusal on the endpoint therefore cannot cut the portal checks short.
- **2026-12-07. A tool the server's listing marks as not read-only or as destructive is not called, though the profile approves it.** Raised in review: a server can keep an approved name and schema and change what the tool does. The annotation is the server's claim, and here it is taken against the call. A tool with no such annotation is called on the profile's word. Reverse: `_says_it_writes` in `mcpbroker.py`.
- **2026-12-07. A tool call leaves only as a single-use ticket.** The grant builds the request from the profile's bindings and the gate sends exactly that, once. A plan reviewer showed that a gate judging a tool's name and arguments would let code in this package skip the bindings. The grant is made by the fetcher for its own endpoint and portal origin and cannot be handed to another.
- **2026-12-07. A profile whose bound property needs a schema keyword this tool cannot enforce is refused,** as is one that leaves a destination-like property (by name or `format`) bound to anything but the portal origin. The destination rule goes by a word list; a destination under another name is not caught, so shipped profiles are written against the servers' source.
- **2026-12-07. Schemas are compared exactly, decimals by their text.** A server that rewrites `0.1` as `0.10` fails the pairing. Strict by choice: a profile is a grant.
- **2026-12-07. Without `--profile`, `mcp.profile` is `not-applicable`,** not `not-tested`: a list-only run is a whole run of what was asked for, and `not-tested` would mark every one incomplete.
- **2026-12-07. A JSON-RPC error that answers a tool call does not end the MCP session;** any other request's error still does. The walk in stage 4 probes errors on purpose.
- **2026-12-07. Stage 3's command-line run calls no tool.** The broker is proved by tests against the fake; the first real call comes with the walk in stage 4.
- **2026-12-07. `"nextCursor": null` ends a tool list, like an absent cursor.** A plan reviewer asked for it to count as a broken list. Kept lenient: the field is optional and some serialisers write null for "none"; calling it invalid would fail `mcp.tools` on a harmless server. Reverse: `list_tools` in `mcpclient.py`.
- **2026-12-07. The method gate is in the fetcher:** `McpChannel.post` sends only `initialize`, `notifications/initialized`, `tools/list` and a response to a server request. Stage 3 adds `tools/call` behind the broker's authorisation at that gate.
- **2026-12-07. The MCP budget is separate from the portal's:** 80 requests, 100 dial attempts, 200 messages, 1 MiB a message, 4 MiB a response, 300 s a session. Pacing and refusals are shared with GET traffic on the same origin. Reverse: `McpLimits`.
- **2026-12-07. Stage 5: an MCP answer is compared with the API's only when the profile states `"comparable": true` on the capability.** An automatic rule (every argument bound from the run) was dropped in review: a fixed, unbound or bound-but-unsent argument can filter, sort or move the page by a default this tool cannot read, and comparing two different questions is a false result either way. The walk's first-page call sends `offset: 0` where the bindings take one and the schema accepts it. Reverse: `rows_ok` / `schema_ok` in `checks/mcpconsistency.py`.
- **2026-12-07. The MCP server's total is not written,** only the API's and which is larger: a server chooses what it returns as a total.
- **2026-12-07. Rows are compared in the order returned, numbers by exact value, text against a number as a difference.** `jsonio.loads(exact=True)` keeps each decimal's text (`Written`, a float everywhere else) for the comparison query alone, whose answer must be under 1 MiB; other portal traffic is parsed as before. Reverse: `alike`.
- **2026-12-07. Platform row keys are named by the adapter** (`internal_columns`; CKAN `_id`) and left out of field-name comparison. A server that hides `_id` agrees with the API; one that returns other `_id` values does not.
- **2026-12-07. Result rules may point to a truncation marker** (`"truncated": path`); anything there but `false` makes the rows partial evidence. Added for the CKAN server's `_truncated`.
- **2026-12-07. An API answer that took more than one request, or was not a 200, is not compared.** Covers redirects and DKAN's "contains no data" error.
- **2026-12-07. Stage 5 smoke.** Local `dkan_mcp_server`: totals, rows and row columns equal for both sampled resources; 2 API queries added, no tool call.
- **2026-12-07. Stage 6 plan: stdio caps keep HTTP's mapping to findings** (`budget`, `deadline`, `too-large` as stages 1 and 2 settled), not every cap as `not-tested (budget)` as a plan reviewer asked. One rule for both transports. Reverse: `_CONNECT` in `checks/mcp.py`.
- **2026-12-07. Stage 6, stdio:** `--mcp-command PROGRAM` with repeatable `--mcp-arg` and `--mcp-env NAME` (a name, never a value); POSIX only; environment allowlist `PATH`, `HOME`, `LANG`, `LC_ALL`, `LC_CTYPE`, `TZ`, `TMPDIR`; the operator's working directory; the program's process group is stopped at the end of the MCP check. Reverse: `mcpstdio.command` and `StdioChannel.stop`.
- **2026-12-08. A real stdio server was run, with the owner's go-ahead:** `ddev drush mcp:server 0` on the local DKAN site, started and stopped by the tool: 16 calls, the same findings as over HTTP, the program gone afterwards.
- **2026-12-07. A SIGTERM or an interrupt while a stdio program runs is turned into an exception in the main thread** (held back while the program is being started or stopped), so the callers' cleanup stops the program; the process then ends as terminated. The handler is set only from the main thread and only where SIGTERM had its default action. Reverse: `StdioChannel._on_terminate`.
- **2026-12-07. Declined: reserving the program's process-group id through the last signal** (confirmation 3). The group is signalled only after a check that it has members; reuse of the id needs a pid wraparound between that check and the signal. The remedy (signal while the leader is unreaped) cannot tell an empty group from a live one and would cost every run a fixed wait. Revisit if the tool is ever run with elevated rights.
- **2026-12-07. A stdio command's identity for `compare`:** a digest of its absolute path, working directory and argument count, with a count of variables passed by name. Any argument or passed variable makes two programs "not known to be the same". The id is withheld when the path or directory holds something the operator supplied.
- **2026-12-08. `--profile` takes the name of a shipped profile or a file.** A value is a shipped name only when it equals one in a fixed list (`mcpbroker.SHIPPED`); a file of the same name is reached as `./NAME`. Reverse: `cli._profile`.
- **2026-12-08. The walk does not judge the rows of an answer marked partial** (`truncated` in the result rule): `not-tested`, as in the consistency findings.
- **2026-12-08. The CKAN MCP server's packages are installed by the owner, not the agent:** a dependency-install hook on the owner's machine stops agent-initiated installs, and it was not bypassed.
- **2026-12-08. A destination bound to the portal origin may be declared `format: uri` or `url`.** The CKAN server lists `server_url` so; the broker otherwise refuses a bound argument whose schema has a keyword it does not enforce. No other format, and no other binding. Reverse: `_ORIGIN_FORMATS` in `mcpbroker.py`.
- **2026-12-08. The shipped CKAN profile has no `sample_rows`:** the server has no such tool apart from a query, and a capability is not approximated.
- **2026-12-08. Stage 7 smoke, with the owner's go-ahead:** `ckan-mcp-server` 0.4.147 (installed by the owner from npm, no install scripts) over stdio against the local CKAN: 13 calls, findings equal to the fake's table.
- **2026-12-08. A call hands the portal's origin to an MCP server only while this tool would itself request the portal:** its scheme allowed, its origin not stopped, its name not seen at a refused address. Reverse: `Fetcher._portal_requested`.
- **2026-12-08. Declined (stage 7, confirmation 1): holding delegated calls to the portal's `robots.txt`.** The phase file and the owner's 7 December decision put the MCP server's own requests outside this client's robots rules; the report says they are not observed. A stock CKAN that disallows `/api/` can therefore be `not-tested` in layer 4 and answered through the server in layer 5. To reverse: check `robots_allows` for the API paths in `Fetcher._portal_requested`.
- **2026-12-08. Stated limit: the MCP server resolves the portal's name for itself.** This tool cannot pin the server's connection to an address it vetted.
- **2026-12-08. A resource the portal's API refused to this client is not asked of the MCP server** (any profile, either transport). Reverse: `refused` in `mcpwalk.make_calls`.
- **2026-12-08. A truncation marker excuses only what needs a whole answer** (the place of the rows, and their comparison with the API). Too many entries, entries that are not objects and a missing total are judged first.
- **2026-12-08. The 2026-07-28 specification pages were read from modelcontextprotocol.io with the owner's go-ahead** (an outside request, otherwise parked), and checked against the PHP SDK in the owner's DKAN site and against that server over loopback.
- **2026-12-08. The newer generation is tried first (`auto`):** one `server/discover`, charged to the MCP budget; the handshake follows only on an enumerated set of answers an older server gives. `--mcp-generation` lets the operator speak one generation only. Reverse: `McpClient._discover`.
- **2026-12-08. In the 2026-07-28 revision the client declares no capability, opens no subscription and answers no server request.** A `tools/call` answered `input_required` is a failed step and is not retried.
- **2026-12-08. The suites of stages 1 to 8 run with the `handshake` setting** (`tests/__init__.py`), because they assert the handshake's exact requests; the probe and the fallback are covered by `test_mcp_stateless` and by the smoke runs. To reverse, those suites' expected request sequences would each gain the probe.
- **2026-12-08. Phase-end, plan against diff: a session the server drops is not restarted.** The phase file's protocol notes say a 404 on a session "means start again", and C1/C2 speak of reconnects. As built since stage 1, a 404 on a request that carried the session id ends the MCP part of the run (`session-expired`, a `fail`): nothing is re-sent, and an approval does not outlive its session. Not logged until now. Reason: a restart replays requests against a server that has just shown it is not holding state, and every replay is another request an operator did not ask for. Reverse: `McpClient._expired`.
- **2026-12-08. Phase-end: there is no standalone JSON Schema for the profile format.** The stage 3 row of the phase file names one; `Profile.load` is the only definition, and is what refuses a profile. Reason: a second definition could drift from the one that is enforced. Reverse: add `schema/profile-1.schema.json` and a test that it and `Profile.load` accept and refuse the same fixtures.
- **2026-12-08. Phase-end: `tools/wheel_mcp_check.sh` reads the fixture's call count with `urllib.request`.** The rule that every request goes through `Fetcher` is for the package (and is tested there); this is test tooling asking its own loopback fixture, outside the package.
- **2026-12-08. Phase-end fixes from the plan-against-diff pass:** events after an answer on its stream are charged to the message budget; any session id an answer carries, in either generation, is kept out of the outputs; row columns are not compared over a page the API itself cut short.
- **2026-12-08. Phase-end fixes, adversarial pass and cold read** (each reproduced by a reviewer's script, then by a test): query secrets however the query is punctuated; an authentication challenge on any status ends the check, in either generation; a partial answer is not compared as a whole one, but its rows must be the API's first rows and its names the table's; the portal's origin is withheld once the portal's own budget is spent (`not-tested (budget)`); `compare` notes another `--mcp-generation` setting; `mcp.paging` is not judged for a tool whose offset does not start at 0; `mcp.errors` is judged only for a tool that answered a real identifier; more write verbs, with nouns that are also verbs counted only where nothing in the name says it reads; `docs/profiles.md` is the profile reference.
- **2026-12-08. Only what reads as a code is taken from inside a query value** (digits beside letters, a capital, 16 or more characters, 8 or more digits): ordinary words stay printable and usable in tool names. Reverse: `_codelike` in `fetcher.py`.
- **2026-12-08. Settled by the owner ("go with your recommendations"), three questions the phase-end audit raised:**
  - **`robots.txt` and delegated calls.** Where `robots.txt` stopped any API request this run set out to make to the portal, a call that hands the portal's origin to an MCP server is not sent (`portal-robots`: `not-tested (robots-disallowed)`). This reverses the phase file's "layer 5 can pass where layer 4 was not-tested" and the declined finding of stage 7's confirmation 1. The MCP endpoint itself is still not subject to `robots.txt` (the 7 December decision stands for the endpoint). Reverse: `Fetcher.portal_api_disallowed`.
  - **The newer generation is tried first** (`auto`: one `server/discover`, then the handshake for an older server), as built in stage 9; `--mcp-generation handshake` gives the other order.
  - **Detection of the deprecated HTTP+SSE transport (2024-11-05) is deferred to a later phase.** A server that speaks only that transport is reported as a failed connection. It needs a GET to the MCP endpoint, which this tool does not send.

## Parked for the owner

- **16 December 2026 · Phase 5c.** The live workspace acceptance plan calls for separate authorization to run fresh Gemma and GPT-OSS trials on DKAN and CKAN. The implementation uses scripted trials and a loopback provider double for verification. No real-model trial was started.

- **16 December 2026 · Aggregate discovery.** A new real-model comparison with the table ID withheld and an unguided control needs a separate model run. The current analysis reuses recordings and exercises both controls with loopback scripts.

- **A production portal for the datastore checks that can be named.** The CKAN adapter met a production portal on 2026-12-10 (detection, listing, metadata, dataset pages); none of its sampled data was in the datastore. On 2026-12-11 the owner ran the tool on a production DKAN portal, not named here: 91 requests, complete, every layer 4 check judged (row queries, pagination, SQL, downloads; no dictionary is published there). The CKAN adapter's datastore checks have still met no production portal, and `docs/evidence.md` has no DKAN run it can cite. The owner would name one.
- **PyPI.** Every tag from `v0.1.0` to `v0.10.0` has a GitHub pre-release (as of 2026-12-15). The package is not on PyPI; an upload is the owner's.
- **Observatory follow-up** ([plan](phases/observatory.md#after-compare)). Keep general source import, Watch and Ask parked. The fixed grant cases and saved comparisons work offline. Remote publication and the integrated merge remain separate from the local DKAN demo.
- **The public case study** (`PLAN.md`, Phase 4). Needs a portal the owner names and can change. Not started.
- **A sample steered to datasets with a datastore resource** (2026-12-10). It would let the pagination, wrong-column and SQL checks run on a portal most of whose data is outside the datastore. Cost: a sample no longer drawn from the listing alone, a new member in `sample` saying it was steered, so a schema version; `--same-sample` and `compare` must refuse to pair a steered run with a drawn one. A change to `PLAN.md`'s scope. Recommended: not now.

Settled by the owner on 2026-12-08 (`PLAN.md`, revision 8): layer 6 uses the tool's own model-provider client through the fetcher, not the vendors' SDKs; no `[tasks]` extra. Reverse: restore the extra and make Phase 3 stage 2 an SDK transport confined by the same policy.

Settled by the owner on 2026-12-07 (`PLAN.md`, revision 7): layer 5 uses the tool's own MCP client through the fetcher, not the official SDK; `robots.txt` is not applied to the MCP endpoint and refusals are shared; the two MCP servers' public source may be read. Reverse the first: restore the `[mcp]` extra and make Phase 2 stage 1 an SDK confinement gate.

Settled by the owner on 2026-12-07: `v0.1.0` is a pre-release, repository still private. The owner created it on the commit before the smoke-test follow-up; with the owner's yes it is recreated on the commit that sets `__version__` to 0.1.0.

Settled by the owner on 2026-12-06 (`PLAN.md`, revision 6): loopback fixtures are the Phase 1 gate; the demo-site smoke test; a finding for a `robots.txt` that disallows the API; `Crawl-delay` followed up to a cap; plain-`http` download links fail; CKAN validated on a local install.

Settled by the owner on 2026-12-06 (now in `PLAN.md`, revision 5): the narrow "authentication required" case, which replaces "a 401 on one API path stops the whole origin"; and pacing below one second for loopback addresses only, which replaces "`--allow-private` also unlocks pacing below one second".

## 2026-12-08: CI is started by hand and has no mutation job

Settled by the owner on 2026-12-08: the account's GitHub Actions allowance for the month is nearly spent. The workflow runs only on `workflow_dispatch`; the mutation job (about 45 minutes a run) is removed and the mutation run is local. The merge gate in `AGENTS.md` is: suite and full mutation run locally, plus one hand-started CI run (tests on Python 3.11 to 3.14, wheel) on the pull request head. Reverse: restore the `push` and `pull_request` triggers and the `mutation` job from commit `9e3bbc9`'s `.github/workflows/ci.yml`.

## 2026-12-08: Phase 3 stage 1, questions

- **Reading a table whole costs two requests a page.** Each join between pages is asked again as two rows across it. Reason: with offset paging, counts and row numbers can all agree while a row was skipped (a row deleted and another added between two requests; an offset the portal applied wrongly). Reverse: remove the join loop in `tasks/reading.py`; accept the stated risk.
- **Pages of 100, at most 2,000 rows and 42 requests a table.** Larger tables are `ungradable (too-large)`. Reason: the portal budget; a question does not need a large table. Reverse: raise `PAGE`, `MAX_ROWS`, `MAX_PAGES`.
- **A question shows identifiers as well as titles.** Reason: titles repeat; an identifier makes the question about one table. It also makes the question easier than a title alone would. Reverse: drop `dataset_id` and `table_id` from `make()`; ids change.
- **`distinct-values` is asked only of a column with no empty cell**, and `keyed-value` prefers a column whose values are all different. Reason: "how many different values" has no agreed answer when some are missing.
- **Columns named like a credential are never asked about.** The redactor's own list decides, tried against every word of the name. Reverse: `plain_pair` in `tasks/questions.py`.
- **`column-holder` lists every sampled dataset and needs every table of each read.** A dataset with a table that cannot be described leaves the whole template out for that run.
- **`questions` exits 1 when it wrote no question**, and still writes both files. `--max-requests` defaults to 120.
- **No filters through MCP in this phase** (profiles bind none), so `keyed-value` under the `mcp` condition is answerable only by paging. To be said in the report when stage 5 is built.

## 2026-12-08: Phase 3 stage 2, model egress

- **The hosted key is for the hosted address.** `ANTHROPIC_API_KEY` and `OPENAI_API_KEY` are used only with no base URL given; an operator's base URL gets no key unless a variable is named for it. Reason: a key set for one service must not follow a changed URL to another. Reverse: `providers.credential`.
- **`--model-local` is separate from `--allow-private`**, and plain `http` is for loopback addresses only. A model on a private network must be reached over HTTPS. Reverse: the scheme test in `Fetcher._model_state` and `_model_post`.
- **No query in a model base URL.** Gateways that need one (an API version parameter) are not supported yet.
- **Tried again: 429, 503, 529, and a request never written.** Not 500, 502, 504, a timeout, or a request written and unanswered: each can be a request that ran and was billed. Reverse: `_TURNED_AWAY` in `tasks/providers.py`.
- **`Retry-After` is followed only as plain seconds up to 60.** A date, a longer wait or nonsense ends model calls for the run (`rate-limit`). Reason: one rule that never waits longer than a minute or guesses at a clock.
- **A reply that holds the key is dropped whole** (`malformed`), percent-escaped forms included.
- **No sampling setting is sent**, and `max_tokens` is the parameter name for both providers. Both wire formats are unproven until the smoke run.
- **Model traffic does not share the portal's stops or pacing**, in either direction.

## 2026-12-08: Phase 3 stage 3, the solver

- **What a portal or server returned is shown to the model as it came, less this run's own secrets.** The stage review asked that credential-looking text and signed URL parameters in tool results be redacted before they reach a provider. Not done, with the reason: the tool's own requests to a portal carry no credential, so what comes back is what the portal gives any anonymous client; and the heuristic redactor masks every query value it does not know, which would strip the very URLs a model needs to query the portal's API (a `limit`, a filter value). What is removed is what this run registered: the model key, an MCP endpoint's secret parts, the operator's arguments. Stated in `docs/checks.md` with layer 6 (stage 9). Reverse: `shown.field` calls `redactor.text` in place of `redactor.secrets`.
- **The same holds for the operator's own question text**: this run's secrets are removed from it and nothing else is.
- **A reply without usable usage keeps the estimate** and marks the trial `usage_estimated`; it does not fail the trial (the phase file first said it would).
- **A model's own prose is not replayed on turns where it called a tool**, and call ids are the client's (`c1`, `c2`, ...).
- **A reply cut at the output limit is never graded.**
- **`NO ANSWER` is the decline; `unknown` is an answer like any other.**
- **Identifiers are matched exactly; titles and strings after NFC, case folding, white-space collapse and one pair of quotes.** Numbers within a relative 1e-6 unless the question states a tolerance, in exact arithmetic.
- **The token allowance caps estimates, not bills**: a provider's reported usage is recorded even above the reservation, and the next request is then not made.

## 2026-12-08: Phase 3 stage 4, the fetch tool

- **A model's fetch is one request.** No redirect is followed: the 3xx and its target are returned, and the model may ask for the target, which is then checked like any URL. Reason: every rule (origin, secrets, robots, budget, deadline, authentication marking) is then about one URL, not a chain. Cost: one more tool call where a portal redirects.
- **A task fetch never fetches `robots.txt`.** The run reads it during preparation; without that, nothing is requested.
- **`--allow-origin` does not extend to a model.**
- **The authentication mark** is given only on the routes each adapter marks for its own requests (`Adapter.marked_routes`). Elsewhere a 401 or 403 from a model's request stops the origin for the whole run, checks included.
- **JSON bodies are re-written, not passed through**, and one cut at 256 KiB is not shown. A model must page.
- **Media types named to a model are a fixed list**; anything else is `other`.
- **The adapter-written API guide** says only what the adapter itself relies on (search, one dataset, rows with limit, offset, columns and an equality filter).

## 2026-12-08: Phase 3 stage 5, the MCP condition

- **The portal's stops bind every model-driven MCP call**, whatever the profile binds and on either transport: a refusal, `robots.txt` unread or disallowing the API, the portal budget spent. Layer 5's own walk is unchanged (it applies this only where the origin is handed to the server).
- **A resource this client was refused is not asked of the server**; a refusal that cannot be put to one resource (a SQL route) holds all of them refused for the run.
- **MCP requests keep their own counters** even on the portal's origin; refusals are shared.
- **A model's keyword is 1 to 80 characters of letters, digits, spaces and `-_.'`**; column names one printable line. Narrower than layer 5's own inputs, because a model's text can be text it read.
- **What a model copied into an accepted argument goes back to it as that call's arguments.** Outside data fields that is the one place server-derived text can appear.
- **`get_dataset`-style answers** (no rows, no field names extracted) are shown as the result's structured content, else its text.
- **Short endpoint credentials:** hidden alone from two characters, within text from three. A one-character query value is not hidden.
- **One absolute end (`mcp_until`) for everything written to the server**, teardown included. Stopping a local program keeps its own short allowance.

## 2026-12-09: Phase 3 stage 6, the runner

- **Order:** for attempt `a`, question `i`, the available conditions in turn from `(a + i) mod C`.
- **What ends the run:** its tokens, its time, the model path's request cap, or the model path closed for good (authentication, a redirect, a wait it will not make). Any other provider error is one trial's.
- **What closes a condition:** the portal stopped or spent closes `fetch`, `fetch-guided` and `mcp`; `robots.txt` found to keep this client from the API closes `mcp` only; the server's own caps or a lost session close `mcp`.
- **Admission that leaves the portal spent or stopped, the time up, or nothing to ask ends the run before any setup**: no guidance is asked for and no MCP session opened. `alone` is not run on its own in that case (the parent plan's rule).
- **`--max-seconds` starts when the task run does** (after the run's preparation) and is a hard end for every request after it.
- **A closed condition is not `unavailable`:** its completed trials count, and each trial it missed is a `Skipped` with the first cause.

## 2026-12-09: Phase 3 stage 7, the judge

- **A judge is asked only for `text` questions, once, with no tools**, and only a reply that ended normally and is exactly `CORRECT` or `WRONG` is a verdict.
- **The judge's grading rule** is in its prompt: the candidate means what the expected answer means; leaving out what is needed, or contradicting it beside the right thing, is wrong.
- **An answer that redaction would change is not judged** (`ungraded (redacted)`).
- **A reply whose stop is not `end` is `no-answer`** for every kind of question.
- **The judge shares the solver's provider path** (one channel, one key, one set of caps); it may be another model on it.
- **A model's fetch URL is refused for held secrets and closed paths, not for the short pieces** of an MCP endpoint's address.

## 2026-12-09: Phase 3 stage 8, injection controls

- **No source changed.** The matrix found no enforcement missing. Where two layers enforce one rule, an end-to-end run cannot say which stopped it; each layer keeps its own stage's test.

## 2026-12-09: Phase 3 stage 9, the record and the command

- **Results schema 0.4** is 0.3 with `tasks` (null for a check) and an MCP mode `tasks`. `compare` treats 0.3 and 0.4 checks as the same ground. Reverse: none needed; older files are still read.
- **A task run's file holds no findings and no sample.** Preparation reads `robots.txt`, the home page and the platform, and takes no sample.
- **A model's identity is a digest** of provider, whole name and, for an operator's address with a plain path (`/`, `/v1`), that address. Another path: no digest, and the run is not compared, because a path can hold an access code. A script is its file's digest.
- **`--max-seconds` starts before the portal is asked anything.** This replaces stage 6's "after the run's preparation": a portal's crawl delay is the run's time.
- **Limits of the command:** `--trials` 1 to 10; at most 2,000 trials scheduled; MCP caps 120 calls and 160 requests, 320 connects, 640 messages, and a session as long as the run.
- **A scripted model takes no judge** (`--judge-model` is refused with `--provider scripted`).
- **Spend is an estimate:** the token allowance at the dearer of the two prices given, said to be passable by one request.
- **The model key is refused anywhere in an MCP program's environment or arguments**, by value.
- **A profile's name or version that is a secret of the run, or a piece of a hidden endpoint address, is written as `other`, and the profile's digest is withheld with it.** `mcp` results of such runs are not compared.
- **Output files are published by hard link from a private staging directory**, with the output directory held open; on a platform without directory-relative calls (Windows) the same steps use paths.
- **A fetch outcome of `deadline` is `not-tested (error)`** where a check meets one.
- **Portal text shown to a model is not redacted beyond this run's own secrets** (unchanged from stage 4; restated because T16's test shows it).

## 2026-12-09: Phase 3, phase end

- **The model path's cap is the printed bound** (turns and a judge's request for every trial, each with its retries), not a fixed 400. Reverse: pass no `model_limits`.
- **A run that preparation could not finish is recorded with nothing asked** when the cause is the run's budget or time or the portal's refusal; an address that does not answer, or is not a supported portal, is a usage error.
- **`run.complete` for a task run** means every question of the file asked, every condition asked for able to run, every scheduled trial run, and no origin stopped. The report says which failed.
- **`mcp` is a default condition only when a server is named.**
- **`--max-tokens` is at least 10,000.**
- **A script names questions by `id`**, and is refused for an unknown question or condition, or for a hand-written question another repeats word for word.
- **Kept as they are, and now documented** (`docs/tasks.md`): `alone` is not run when admission leaves the portal refused or spent; a model's fetch of a robots-disallowed path closes `mcp` whatever the profile; a reply the provider stopped or filtered is `no-answer`; `number` answers have a relative tolerance of 0.000001 unless the question states one; a `key` answer is the identifier exactly or the title as a string; a model's fetch paths are written to `requests.jsonl`; a stdio MCP program can outlive `--max-seconds` by 4 s; a model behind an address path other than `/v1` has no identity and its runs are not compared.
- **A 0.4 results file written during development before these fixes no longer validates** (`ungraded`, `usage_estimated`, the model caps). 0.4 has not been released.
- **A 403 (or any refusal) met while the platform is being read is a refusal**, and the run is recorded as `portal-refused` with nothing asked, exit 0, even where the address is not a portal at all: this tool does not tell a refusing portal from a refusing something-else. A `robots.txt` that keeps this client from everything, an address that does not answer, and a portal that answers but is not a supported platform are usage errors (exit 2).

## 2026-12-09: The CI gate is waived until nearer a stable release

Settled by the owner on 2026-12-09. The hand-started run on the Phase 3 head `8bbb501` (run 48284119144) did not start: GitHub refused every job for the account's billing state, so it says nothing about the code. The owner waived the CI gate for now; `AGENTS.md` no longer requires a CI run to merge a phase. Phase 3 merges on the local suite (1,357 tests) and the full local mutation run (1,828 of 1,828), both on Python 3.14 and 3.15.

Not verified for Phase 3 as a result: the suite on Python 3.11 to 3.13, and `tools/wheel_tasks_check.sh` on an installed wheel (ledger T17's second half). Both are owed before a release. Reverse: restore the CI sentence in `AGENTS.md`'s phase gates.

## 2026-12-09: After the merge: CI green, smoke run made

- The owner raised the Actions budget. A hand-started run on `main` at `f3bc16a` (run 48334349334) is green: the suite on Python 3.11 to 3.14 and the wheel check. What the waiver above left unverified for Phase 3 is verified. The waiver stands as the rule for later phases.
- The owner made the stage 10 real-model run (Anthropic, `claude-haiku-5-5`, the DKAN fixture with its MCP fake). Read against the request log; recorded in `phases/phase-3.md`, "Smoke run". No longer parked. The OpenAI wire format has still met the local fake only.

## 2026-12-09: Phase 4, the plan and stage 0

Settled by the owner on 2026-12-09: Phase 4 tests two changes on the fixture (arm A, an `llms.txt`; arm B, a home page that links to the API description), and layer 1 gains a check for the second, `access.api-link` (`PLAN.md` revision 9).

- **The API description cannot be the thing that changes.** The DKAN adapter detects the platform from it. It is served in every fixture state.
- **`access.api-link` counts RFC 8631's relations only** (`service-desc`, `service-doc`), in the `Link` header or in `link` and `a` elements. An ordinary link to an API page is not counted: nothing platform-neutral says which link that is. Reverse: widen `htmlinfo.service_links`.
- **It makes no request.** The home page's answer is read again. A home page that answered outside 2xx is `not-tested` (reason `error`, since the phase-end pass below; first written as `missing`); one that was not read takes the home finding's status.
- **Results from before this check have no such finding.** `compare` lists it as coverage, as for any finding one run lacks. No schema change: finding ids are not enumerated.
- **The fixture with no state named is unchanged** (a one-line `llms.txt`, the JavaScript shell), so every existing expected table changes by the one new finding only.
- **`compare` is pairwise and stays so;** `--common-with` restricts the pairs. The alternative, a command that takes N runs, was a new output format.

## 2026-12-09: Phase 4 stage 1, the trial mark and the MCP caps

- **Every request made during a trial is marked** (`condition`, `trial`), a model's own included, not only fetches and tool calls: one rule, and the model's requests are then attributable too. Requests outside a trial have neither field.
- **`--mcp-max-calls` up to 1,000, `--mcp-max-requests` up to 1,200.** Connections and inbound messages stay at twice and four times the request cap. Recorded in `tasks.bounds` and `mcp.limits`, which schema 0.4 already has: no schema change.
- **The exposure reader's logic is in the package** (`tasks/exposure.py`); `tools/exposure.py` is a wrapper. The mutation run copies `src` and `tests` only, so a test importing from `tools/` fails for every mutation there: a kill that proves nothing. No test run under mutation imports from `tools/`.
- **Files handed to `compare` and to the exposure reader are opened without waiting** (`compare.read_file`), so a pipe under the name is an empty read, not a wait. An empty request log is not a run's.
- **`access.api-link` on a page cut short with no link found is `not-tested`,** not `fail` (reason `error` since the phase-end pass below; first written as `budget`). A link target is kept after URL redaction (fragment dropped, query values removed).
- **A link inside `template` is not counted;** one inside `noscript` is, since that is what a client without JavaScript is shown.
- **Whether a log predates the mark is judged from the log:** a model's fetch with no mark. The tool's version cannot say: the mark arrived without a version change.

## 2026-12-09: Phase 4 stages 2 and 3, the spread and the protocol

- **`compare` says nothing about why attempts differ.** It prints the counts, says when the attempts do not hold the same questions, and ends with one sentence: a spread between attempts is never a sample of questions. The first wording put a spread down to the model's sampling, which the counts cannot show.
- **Reasons from a results file are printed from an allowlist** (`compare._REASONS`), else `other`. A word-shaped reason can be a key. Cost: a reason added later prints as `other` until listed. Reverse: none wanted.
- **`--common-with` refuses a run that is not comparable with the first** (exit 2), not counts around it. Up to 8 runs.
- **What left a comparison and the work done are over all of a run's trials,** labelled so, not over the common pairs: a cut trial is what the reader needs to see, and it is in no pair.
- **The validation check's expected output is a file of printed lines** (`tests/fixtures_expected/validation.txt`), rewritten with `bash tools/validation_check.sh BIN --write`. A reworded line fails the check until the file is rewritten: that is the check.
- **Not built: test models that react to what they fetch.** See the phase file. The shipped scripted model cannot react either; the fixture check shows commands and printed lines, and says so.

## 2026-12-09: Phase 4, phase end

- **`access.api-link` reads more than a model is shown,** and says so (`docs/checks.md`, `docs/validation.md`): the `Link` header and up to 5 MB, against no header and 20,000 characters in the fetch tool. The fetch tool is not changed: what a model is shown is part of how a trial is run (`prompt_version`). For arm B the fixture puts the link in the first few hundred characters of markup. Reverse: show `Link` in the fetch tool's note, with a new prompt version.
- **A link's target must be one a client without scripts can follow:** a relative reference or `http(s)`. `javascript:`, `data:`, `mailto:` and a bare fragment are not links for this check.
- **The `Link` header is split by a small tokenizer** (quotes, escapes, angle brackets), up to 16 KiB, not matched by a pattern: two malformed headers matched the pattern.
- **A home page in an undecoded content coding, one outside 2xx, and one cut short with no link in the part read are `not-tested (error)`.** `missing` and `budget` mean other things in the README.
- **Exposure counts requests that were sent.** Requests this tool stopped (`robots.txt`, the budget, a stopped portal) are counted apart.
- **`compare` gives every run named with `--common-with` its own line,** and notes different token, time and portal allowances and MCP caps over all runs named. None of these makes runs incomparable: they are settings the protocol freezes, and a reader is told when they were not.
- **A condition that a `--common-with` run cannot be compared on (other guidance, another MCP server, unavailable) is left out with the reason.** The plan said a usage error. Run-wide differences (model, prompt, judge, trial limits, portal) are still refused.
- **`--mcp-max-calls` may not exceed `--mcp-max-requests`.** So lowering the request cap below 120 alone is refused until the call cap is lowered with it. Not checked: either option given with no server named (they are then unused).
- **A client whose own request cap ended the session's setup is `unavailable (mcp-budget)`,** not `mcp-refused`.
- **Not changed: the tool's version.** Results from this branch say 0.3.0, as the release does; a log with trial marks and one without carry the same version. A version for what Phase 4 adds is the owner's (parked).
- **Logged, not fixed:** `used.mcp_calls` is the grant's count and can be one more than the server received; the bounds line says "connections" for a stdio server.
- **Round 2.** A link's target is read as a browser reads it (tab and newline removed, control characters stripped) and is not a link when it is the page's own address with a fragment. A `Link` value with an `anchor` is about another resource and is not counted. A `Link` header past 16 KiB is cut at the last whole value, and a cut header with no link found is `not-tested (error)`. In a header a quote opens a string only after `=`, and `<` a target only where a value starts.
- **`compare` counts and lists the attempts both runs set out to make** (`limits.attempts`, at most 10); a trial numbered past them is in no count. Lowest and highest are over attempts that hold a pair.
- **MCP setup ended by the run's own time is `unavailable (time)`.** Untested: no test reaches that state without a clock to move; the mapping is two lines beside the tested `mcp-budget` case.
- **The call cap is held against the request cap only when a server is named.**
- **The fixture check is not the place every rule is shown.** Five mutants pass it (a `--common-with` run with another answer for a question; exposure's sent and ordinal rules; any `rel` in a `Link` header or a `link` element). Each has a unit test and a mutation. The fixture's states now carry a decoy `link` element and ordinary anchors.
- **Second audit.** The exposure reader streams the log and parses only lines that record a model's fetch. Logged, not fixed: over stdio the inbound-message cap is tested after the message is counted, so one more than the cap is taken in before the session closes (`mcpstdio.py`; Phase 2's code, HTTP refuses at the cap). `tools/mutation_check.py` refuses an id that matches no mutation.

## 2026-12-09: Phase 4 stage 6, the first run and the fixture

- **A decoy link on the `bare` home page led to the API,** so the first baseline run was a run of something else. Found by reading that run's log before the next was made. The cause: decoys were added to the fixture during the phase-end fixes to harden the check's tests, and nobody (no reviewer, and not the author) asked what a model would make of them. The fixture check could not show it: its model is scripted.
- **Settled by the owner on 2026-12-09: the baseline is made again.** The finished run is kept as `anchor`, a post-hoc arm.
- **The fixture has a fifth state, `anchor`,** pinned byte for byte to the page that run was served. `bare`, `llms` and `home` carry decoys that lead nowhere near the API. A test asserts which home pages mention `/api` at all.
- **Lesson kept as a rule for this fixture:** a state's home page is part of the treatment. A change to it is a change to the experiment, whatever it was made for.

## 2026-12-10: Phase 4, the runs and the write-up

- **Six runs, not four.** `anchor` (the first baseline, on the wrong page) and `llms-2` (a run meant for `home`, made with the portal in `llms`) are kept and named for what they were. Both were found by reading a run's log before making the next.
- **Reported by the rule set beforehand:** no difference seen for either arm; and `fetch` inconclusive, since 9 of 56 pairs were completed in every run.
- **A second reading is given and labelled as made after the fact:** correct of all 56 `fetch` trials. It does not change the conclusion: `home` (38) and `anchor` (24) both read the API description and fall on opposite sides of four unchanged runs (29 to 35).
- **`docs/checks.md` records the run under `access.llms-txt` and `access.api-link`** as what it is: one model, one fixture.
- **`compare` is not changed.** Counting a cut trial as not correct is what `PLAN.md` rules out for the tool's own report; the write-up does it once, by hand, and says so.
- **The runs' outputs (`v/`) are not in the repository:** they are ignored, as `smoke/` is. The figures in the write-up are from them.

## 2026-12-10: Portals under a path

Asked for by the owner after a run on a CKAN portal at `https://HOST/data/` found no platform. Plan and ledger: `phases/path-prefix.md`.

- **The base path is the path of the target URL as given** (query and one trailing slash dropped), never where a redirect led. Every adapter URL is built under it; `robots.txt` and `llms.txt` stay at the root of the host.
- **`/data.json` is asked under the base path.** It is a route of the platform. Project Open Data wants it at the root of the host; a prefixed portal that also publishes there was not seen (changed the same day: see "A portal with no queryable data, and `/data.json` at the root").
- **Fallback to the root, once.** Where every probe under the base path was sent and answered, and none as a platform, the probes are made at the root (up to two more requests). Why: a target such as `/home` on a root install was detected before this change and must still be. Not when a probe under the path was not made (robots.txt, the budget) or stopped the origin: another installation at the root is not an answer about the path. Paths between the two are not tried. `api.platform` says where the platform was found whenever the target had a path.
- **A probe under a base path that is redirected out of it found nothing there.** At the root of a host a redirect the run may follow is accepted as before.
- **Probes under a path that was then given up are not counted by `access.robots-api`,** nor do they close the API to an MCP server.
- **Results schema 0.5:** 0.4 with `platform.base_path` (`""` at the root). 0.1 to 0.4 are read. `compare` treats checks of 0.3 to 0.5 as the same ground, reads a file without the member as of the root, and treats runs with different base paths as different portals, for checks and task runs alike. A base path the run could not write whole (redacted) equals no other.
- **Question files and saved samples carry the base path.** A questions file names it only where there is one, so a file for a root portal is unchanged; a file without it is of the root. `tasks` and `--same-sample` refuse one of another path after detection and before any identifier in it is asked for.
- **`access.robots-agents` judges the target's own path,** which for a root target is `/` as before.
- **Guidance shown to a model has the base path before each API path;** where the path holds a secret of the run, the adapter's guidance is withheld. For a root portal the text is byte for byte what it was (prompt version unchanged).
- **MCP tools bound to the portal's origin are not called where the target has a path** (`portal-not-requested`). A profile binds the origin alone; handing a server the root of the host would ask another address under other robots.txt rules. Reverse, later: a profile binding for the portal's base URL.
- **An off-origin target:** `access.home`, `access.api-link` and `access.markdown` name the origin the redirect led to and the option that would let the run follow. The fetcher's words for an off-origin hop are unchanged.
- **Checked once, not kept as a test:** on both fixtures at the root, `results.json`, `report.md` and the request log equal `main`'s but for timings, `schema_version` and `platform.base_path`.
- **Diff review, four findings, all taken.** (1) A base path any redaction rule would change (a credential written into the path, read as written or with escapes undone; over 1,000 characters) is written as `REDACTED` everywhere: results, the report, a questions file; guidance is withheld; such a run's sample is replayed nowhere, its questions file is asked of no portal, and `compare` treats it as the same portal as nothing. The run itself still uses the path. (2) Probes given up are left out of `access.robots-api` by which requests they were (their place in the origin's robots decisions, redirects included), not by their paths: with a target of `/api/`, the root's own probe reads as under the path given up. (3) Covered by (1): a path masked without a mark. (4) Base paths are compared as octets, so `/%FE` is not `/%FF`.
- **Not done:** a version number for this change (the owner's; a schema change suggests 0.5.0). `tools/fixture_portal.py` serves no prefixed portal.

## 2026-12-10: Report wording after the first production CKAN run

Asked for by the owner after their run on a CKAN portal under a path (73 log lines, 55 sent). Plan and ledger: `phases/report-wording.md`.

- **`api.download` counts downloads judged by a request apart from those failed on the metadata alone.** "P of N sampled downloads answered a read of their first kilobyte" is of the first kind only; the second follows as "K more failed on the URL in the metadata alone", by kind; with none of the first, "No sampled download was judged by a request". Where no sampled dataset has a download URL the summary says that, not "0 of 0". Reverse: `_download_summary` in `checks/api.py`.
- **A download URL that is not `http` or `https` is a `fail`, not requested,** as a plain `http` link on an `https` portal is. Reason: a client that speaks only HTTP cannot read it, and the metadata says so without a request. It was `not-tested (blocked)` with a `blocked-url` line in the request log; no line is written now. Effects: a run whose only untested item was such a link is now complete; `compare`, between a run made before and one made after on the same sample, lists `api.download` under coverage for that item. `requests_sent`, saved samples and `access.robots-api` are unchanged (the line was never a sent request, and a download is not an API request). Reverse: the `other_scheme` branch in `download`.
- **`netpolicy.other_scheme`** reads a scheme only from text written `scheme://`: `host:8080/x`, which `urlsplit` reads as a scheme, still gets "include the scheme". `parse_url` asks it before `urlsplit`, so a URL with another scheme and a bad port is refused for its scheme in both places.
- **The access findings name the page they read** where a followed redirect led to another origin (the origin is named) or out of the target's path on the same origin (said, with no URL), after what was found. Each finding goes by its own response: the Markdown request can be redirected elsewhere than the HTML one. A page under the target's path, and any page for a target at the root, is "the page at the target URL" as before.
- **`final_url` is in the evidence of `access.api-link` and `access.markdown`,** as it was in `access.home`'s. No schema change: evidence is an open object.
- **A final URL whose path the redactor would change, as written or with escapes undone, is written as `ORIGIN/REDACTED`** in all three findings (`Redactor.whole`, the rule for a base path). Found in plan review: a credential behind a percent-encoded name in a redirect path passed `Redactor.url`. This also changes `access.home`'s `final_url` for such a path. Other places that write a portal's URL through `Redactor.url` alone are not changed here.
- **Plan review, seven findings, all taken** (`phases/report-wording.md`). One in part: the migration above is recorded, with no test of a before-and-after `compare`.
- **Diff review (security profile), two findings, both taken.** (1) A redirect path can itself be a credential (a preview link), which no redaction rule knows: the summary for a page off the target's path no longer writes its URL. `final_url` stays in evidence, as `access.home` has always had it. (2) The README said every link that is not `http` or `https` fails on the metadata; it is those written `scheme://`.

## 2026-12-10: A portal with no queryable data, and `/data.json` at the root

Approved by the owner on 2026-12-10, after the report-wording task set out the options. Ledger: `phases/no-datastore.md`.

- **`api.datastore` says it once.** Where every judged item is a distribution the portal's own metadata puts outside the datastore, the summary is "0 of N sampled distributions can be queried: the portal's own metadata says none of them is in the datastore, so none of the sampled data can be read through the API. None of them was queried." Status and items unchanged. Reverse: the `outside` branch in `datastore`.
- **`api.dictionary` is `not-applicable` for such a distribution on a platform that keeps dictionaries in the datastore** (CKAN). It was a `fail`, a second count of what `api.datastore` reports. The finding is `not-applicable` when that is every item. Metadata that does not say (no `datastore_active`) is not taken to say no: the query is made as before. `compare`, between runs made before and after, lists the item under coverage. Reverse: the `datastore_hint is False` branch in `dictionary`.
- **`/data.json` is asked at the root of the host when it is absent under the portal's path** (404 or 410 there; one more request; never for a portal at the root). The root's answer is used only where it is a catalogue (2xx, decoded, a JSON object with a `dataset` list, or the start of one too large to read): the summary then names `/data.json` and says the path answered 404. Any other answer at the root says nothing of this portal, and the finding is the path's, with "Nor is one served at /data.json, at the root of the host." A root that was not read (robots.txt, a refusal, a content coding) is said to be unknown, not empty. Evidence gains `root`: `catalogue`, `absent`, `not-a-catalogue` or `not-read`. No schema change. Reverse: `dcat_us_at_root` in `checks/catalogue.py` and its call in `Run.run`.
- **The root is asked after every check of the portal itself** (after the MCP listing, before `access.robots-api`), so the two `catalogue.dcat-us` findings come later in `results.json` for such a portal. Why: a 403 at the root of the host stops the origin for this run, and asked earlier it turned a working datastore into `not-tested` (diff review).
- **A path that redirects to the root's `/data.json` is not asked there again:** the answer the redirect ended on is the root's.
- **The start of a catalogue too large to read is a top-level `dataset` array,** found by a scan that follows strings and nesting; `"dataset": [` anywhere in the bytes was enough before. This also tightens the check under the portal's own path: a large answer that wraps a `dataset` array in another member was a pass and is now a failure.
- **A CKAN portal under a path now sends one more request** than the same portal at the root.
- **Dropped as equivalent:** a mutation removing the platform test from the dictionary branch. Only the CKAN adapter sets the hint today; the test stays for an adapter that sets it and keeps dictionaries elsewhere.
- **Diff review, five findings, all taken:** the root request moved after the portal's checks; the truncated-catalogue test; a root not read is not called empty; no second request after a redirect to the root; the datastore statement no longer says no query was made when another distribution was queried.

## 2026-12-10: Phase 4 stage 8, the two fuller descriptions

Asked for by the owner ("the home page arm"; both descriptions; a fresh baseline and a repeat of the stub). Plan, ledger and prediction: `phases/phase-4.md`, stage 8.

- **`home-dkan` serves a saved body, byte for byte.** Saved by the owner from a local install (drupal/dkan 4.x at `02b220f8b`, sample content; `tests/data/dkan-api-1.NOTICE.txt`). It names no host, so nothing is replaced. Reverse: delete the state and the two files.
- **What a model is shown of it holds no path:** the first 20,000 of 71,832 characters, and `paths` begins at 28,083. Pinned by a test through the fetch tool. The stage tests a link to that, as a real DKAN's link would lead to it under this tool's limits.
- **No mutation covers the fixture:** every mutation is of `src`, and the stage changes nothing there.
- **The runs are the owner's to start** (real-model spending). Four, in the order `home-compact`, `bare-3`, `home-2`, `home-dkan`, with `--max-tokens 6000000`.

## 2026-12-10: An MCP error judged on its own words

Asked for by the owner after a walk of `ckan-mcp-server` on a local CKAN was marked incomplete for one finding. Plan and ledger: `phases/mcp-error-text.md`.

- **`mcp.error-names-columns` with no `error_columns` rule is judged on the error's text,** as `api.error-names-columns` is. Reason: the call was already made and answered; leaving it unjudged marked every walk with such a profile incomplete, and "not applicable" would hide what an agent meets. Reverse: restore the `not-tested` return in `mcpwalk._judge` and drop `_by_words`.
- **A changed disposition.** With `ckan-mcp-server` the finding moves from `not-tested` to `fail`. `compare` between a run before and one after reports it as changed. A profile with the rule is read as before.
- **`structuredContent` is not searched** (plan review: its JSON text hides escaped names and matches `true` and `false`). A server that lists columns only there needs the rule.
- **Not judged without a control:** the ordinary rows call for the same table must have succeeded, and the columns must be known from an answer that does not say it is partial.
- **Not done:** a version number for this change (the owner's).

## 2026-12-10: The robots checks grade by the kind of agent

Asked for by the owner, who chose the three recommendations in `phases/robots-grading.md` (search indexers counted and not graded; `DuckAssistBot` among them; `meta-externalfetcher` and `Amzn-User` added).

- **Only a disallow to an agent acting for a user, or to agents the file does not name, fails** `access.robots-agents` and `access.robots-api`. Reason: a disallow to a training crawler or an indexer says nothing of whether an agent can use the portal, and is often deliberate. Reverse: give every token the kind `user` in `access.AI_AGENTS`.
- **Stock CKAN still fails `access.robots-api`.** The check measures effect, not who wrote the rule. The summary names the shape of the shipped rule where it stopped this client, and claims no more.
- **Statuses change with no change to a portal:** `fail` to `pass` for a portal that disallows only crawlers; `fail` to `not-tested` where such a denial stood beside something left unjudged. `compare` across the change reports them as changed. Said in `docs/reference.md`.
- **Four vendors say their user fetcher may not follow `robots.txt`.** The grade is on what the portal asks. Said beside the check in `docs/checks.md`.
- **Not done:** a version number for this change (the owner's). 20 tokens are checked, not 18.

## 2026-12-10: The `validate` extra, and DCAT-US 3.0

The owner approved the dependency, both downloads, both versions (the tool will mostly meet federal catalogues, which are moving to 3.0), and the federal rule below. Plan and ledger: `phases/validate-extra.md`.

- **`conformsTo` is read in 3.0's form too.** Before this a 3.0 catalogue, whose `conformsTo` is an object, was reported as declaring nothing and failed `catalogue.dcat-us-fields`. Fixed in the core, with no dependency: the version is detected and the presence check uses that version's required fields. A status can change for a 3.0 catalogue with no change to the portal.
- **Validation is asked for with `--validate`, not switched on by the extra being installed.** `PLAN.md` says "with `[validate]`". Reason: a result should not depend on what happens to be installed on the machine that made it; the option is in the command, and the finding's evidence says which was done. Reverse: default `Options.validate` to whether `dcatus.library()` succeeds.
- **Schemas are vendored, with their source and date beside them** (`schema/dcat-us-1.1`, `schema/dcat-us-3.0`). 1.1 was read from resources.data.gov, where the address the owner named redirects. No request is made at run time, and a `$ref` to anything not shipped is an error.
- **1.1's non-federal form is made from the federal schema** (the two federal fields taken out of `required`): no file for it is served at the source. A dataset that carries either field is held to the federal form.
- **Errors are written as field names and schema keywords, never values.** A field name that is not a plain word is written `?`.
- **`jsonschema` brings four packages with it**, one compiled (`rpds-py`). The core imports none of them; a test holds the import to one function of one module.
- **Two keywords are bounded** (diff review): a schema's `pattern` is not tried on a string over 1,000 characters, and `uniqueItems` not on a list over 1,000 entries; such a dataset is `not-tested`. Reason: the schemas' address pattern takes the square of a hostile string's length, and nothing in the run would have stopped it. A time limit was the other choice; a size is the same on every platform.
- **Not done:** catalogue-level validation beyond `conformsTo` and the dataset list; format checks (`jsonschema[format]`).

## 2026-12-11: A warning when the sample is unlikely to fit the request budget

Asked for by the owner after a run with `--sample 20` and the default budget stopped at 60 requests with four checks untested. The owner tagged `v0.6.0` on 10 December 2026; the parked entry is removed.

- **The run says so before its first request, and changes nothing else.** The estimate is 10 requests and 5 for each dataset (`cli.likely_requests`), from the request logs of runs on DKAN and CKAN portals with about one distribution per dataset. It is compared with `--max-requests`; a reused sample is counted by its own size. Reason for a warning and not a larger default or an automatic budget: the upper bound printed first is what the user agreed to send. Reverse: remove the block in `cli.main`.
- **Not done:** a count from the sample actually drawn (distributions are known only after requests have been made).
- **Diff review: 3 received, 3 reproduced, 3 fixed.** The preflight lines are flushed before the run starts (through a pipe they arrived at its end); a budget under the estimate for one dataset is not told to lower `--sample`; the tests sit in `CheckOptions`, not a subclass that ran its tests twice. Tests: `tests/test_cli.py`, the five `budget`, `sample` and `flushed` cases; 9 mutations.

## 2026-12-11: Two counts of datasets

On the production DKAN run above the portal's API listed one dataset fewer than its `/data.json`, and the report gave both numbers without remark. The owner tagged `v0.5.1` on 10 December 2026; that parked entry is removed.

- **`catalogue.dcat-us` says when the two counts differ; nothing is graded.** Reason: either count can be the right one (a hidden dataset, a harvest not yet published), and the tool cannot tell which. Evidence gains `listed_by_api` when they differ (the evidence object is open: no schema change).
- **Not compared:** a listing that is truncated, skipped identifiers or gives a total it did not reach; and a catalogue read from another origin or from outside the portal's path (found at the root of the host, or where a redirect led), which may describe more than the portal. Reverse: `checks/catalogue.py::_dcat_us`.
- **Diff review: 3 received, 3 reproduced, 3 fixed** (a redirect out of the portal's path was compared; a listing short of its own total counted as whole; the reference did not say when the comparison is made). Tests: `tests/test_no_datastore.py`, class `TwoCounts`; 11 mutations.
- The DKAN fixture itself differs (7 listed, 6 in `/data.json`: the search index holds one dataset the metastore no longer has), so its report now carries the sentence.

## 2026-12-11: The report says how many, and that it was complete

A reader given only the README and a complete run could not find a total of passes and failures, could not tell that silence meant the run was complete, and took "Items that did not pass" for a list of every failing check.

- **One line of counts above the findings and at the end of the terminal output:** the number of checks, the count of each status in the schema's order, and whether the run was complete, said of a complete run too. Reason: an absent warning is not a statement. It is a count, not a score: nothing is weighted or ranked. Reverse: `results.py::tally` and its two callers.
- **"Items that did not pass" keeps its title and gains a sentence saying what it lists** (the rows of checks made over several items). Reason: listing every failing check there would repeat the tables above it; a new title would break links to the heading for no gain in meaning.
- **`--profile` shows `NAME_OR_FILE` in `--help`**, as the README and the reference do.
- README: who the tool is for, running from a source checkout, the shipped profiles by the names `--profile` takes, and an `--mcp-command` example with `--mcp-arg` and `--mcp-env`.
- Tests: `tests/test_results.py` (`test_the_report_counts_each_status_and_says_whether_the_run_was_complete`, `test_one_check_is_not_called_checks`), `tests/test_cli.py` (`test_help_says_a_profile_is_a_name_or_a_file`, and the full run); 12 mutations.
- **Diff review: 3 received, 3 reproduced, 3 fixed** (an item refused within a passing check made the run incomplete with no status in the counts to show for it; the note on "Items that did not pass" left out the MCP checks, which list a single row; the README said a local program gets only the named variables, where it also gets a default set).

## 2026-12-11: Cleanup after 0.6.0

- **A test holds `check --help` and the reference's Options table to the same set of options** (`tests/test_cli.py::test_every_option_of_check_is_in_the_reference_and_the_reverse`). They agreed; nothing kept them so.
- **`model.OUTCOMES` is removed:** nothing in `src`, `tests` or `tools` referred to it. The outcome words stay in `Got`'s docstring.
- `docs/tasks.md` names `questions --per-template`, which no document did.
- **The install line the tool prints for the `validate` extra names the package, which is not on PyPI.** Left as it is: it becomes right on upload, and a checkout is the only way to have the tool until then. The reference now says so. Reverse: `dcatus.py` and `cli.py`, the two messages.
- Parked: the two release entries are one.
- **`tools/mutation_check.py` copies `docs` and `tools` too, and runs its baseline suite in such a copy.** The new test reads `docs/reference.md`; in a copy without it the test failed under every mutation, so each mutation whose tests include `tests.test_cli` read as killed whatever it changed. A gate run started on the first commit of this branch was stopped for that reason and does not count. The baseline in a copy then showed an older gap of the same kind: tests that read `tools/` (`tests.test_wheel_check`, `tests.test_ckan_sample`) failed in every copy. One mutation runs the whole suite (`latch-body-reads-followed-redirects`) and so had been read as killed for that reason since those tests were added; rerun with the copy made whole, it is killed. No other mutation names those test modules. Reverse: `copy_tree`.
- From a second cold read of the README (11 December): the source-checkout line says `python3`; `--ca-file` names its use for a development site.
- Found clean: links and anchors between the documents; `tests/mutations.json` (no duplicate id, every `old` once).

## 2026-12-11: A check of one item has its row in the report

Found by the adversarial pass over the changes since 0.6.0, reproduced with `--sample 1` on both fixtures: `report.md` listed the rows that did not pass only for checks with more than one item (and for MCP checks), so with a sample of one, or a check that always has one item (`api.error-names-columns`, `api.sql`, `api.description`), the detail of the failing row was in `results.json` and nowhere in the report. The sentence added under "Items that did not pass" earlier that day said nothing was lost.

- **Every row that did not pass is listed, whatever the number of items.** Reason: the row's detail is what says what to fix (which request, what the portal answered). Cost: a check whose one row repeats its summary is listed twice. Reverse: the test on `shown` in `results.py::report`.
- The sentence under the heading, the README and the reference now say what is listed and claim nothing about summaries.
- Tests: `tests/test_results.py::test_a_check_of_one_item_has_its_row_in_the_report`; mutation `s2-single-failure-hidden` repointed, `items-passing-row-shown` added.
- **Diff review: 1 received, 1 reproduced by reading `results.py` (`MAX_ITEMS`), 1 fixed:** the documents said each row is listed, where a check keeps at most 60 and counts the rest.

## 2026-12-11: The mutation tool proves its tests pass before it trusts them to fail

From a cold read of the tool the same day. `tools/mutation_check.py` reads any failing test run as a kill.

- **Each set of tests a mutation names is run with nothing mutated, in a copy, before any mutation; a set that fails stops the run.** Reason: a misspelt or renamed module, or one that fails when run on its own, would otherwise kill every mutation given to it. Checked by hand: a mutation pointed at `tests.test_clii` stops the run with "tests named by a mutation fail with nothing mutated". Cost: one extra pass over the named test sets (87 today), run in parallel. Reverse: the `named` block in `main`.
- **`--changed` reruns a mutation that names no tests whenever anything under `tests/` changed.** It runs the whole suite, and was skipped before unless its source file changed.
- Not changed: the tool cannot tell a skipped test from a passing one, so the `dv-*` mutations survive without `jsonschema` (`AGENTS.md`, Commands: run it with the interpreter that has the extra); `--changed` does not see an untracked file.

## 2026-12-11: The count of rows left out, and two smaller things

From the second adversarial pass and a cold read of the code, all older than the day's changes.

- **"N more item(s) are not listed" is printed only where a row that did not pass may be among them.** A check keeps 60 rows, those that did not pass first. Where a kept row passed, every row left out passed too, and the line under "Items that did not pass" suggested failures that were not there (an MCP server with 71 tools, one of them failing: "11 more"). `items_omitted` in `results.json` is unchanged. Reverse: `results.py::report`.
- The limits bullet for an incomplete run says "a check, or an item within one", as the count line does.
- The pacing notice's reason "its address is not loopback" had no test: one assertion and a mutation (`pacing-why-loopback-text`).
- Parked: a value in the target URL's query that the portal repeats (above, "Parked for the owner"). The reference states the limit.
- Tests: `tests/test_results.py::test_rows_left_out_are_counted_only_where_one_may_not_have_passed`, `tests/test_mcp_static.py::test_failures_are_kept_when_there_are_more_tools_than_rows`, `tests/test_cli.py::test_fast_interval_is_raised_for_any_other_address_and_said`; 4 mutations.
- **Diff review: 1 received, 1 reproduced by reading `redact.py` (`SAFE_QUERY`), 1 fixed:** the reference's new note did not say that a value under a paging or shape name is written in the clear.

## 2026-12-11: A portal URL with a query or a credential is refused

Settled by the owner on 2026-12-11: of the three options parked that morning for a query value the portal repeats (refuse, register as secrets, leave documented), refuse. The parked entry is removed.

- **`check`, `questions` and `tasks` refuse a portal URL with a `?` or with userinfo: exit 2, before any file is opened, any variable read or any request made.** Reason: a query is sent to the portal, and a portal that repeats a value from it (an error message) had it written in full, where the target line showed `REDACTED`; hiding the value everywhere has costs of its own (the plan review of that option: 10 findings). A credential was dropped silently. The words of the refusal repeat nothing of the URL. Reverse: `netpolicy.portal_url` and its three callers (`cli.main`, `Fetcher.__init__`, `Run.__init__`).
- **Cost:** a portal reachable only with a query in its address (a preview token) cannot be checked. An `--mcp` endpoint keeps its query, as before.
- **`access.robots-agents` is no longer judged with a query,** there being none: `test_the_page_is_judged_with_its_query` keeps its path half, and mutation `rg-query-dropped` is retired (it is now equivalent).
- **`compare`: `access.robots-agents` joins the findings that are of the target page.** Two runs of different pages (an older run with a query and a new one without; or `/` and `/data/`) no longer report it as changed: `robots.txt` is judged for the page asked for. Found by the plan review. Reverse: `compare._OF_TARGET`.
- **Plan review: 6 received, 6 taken** (the URL is checked before auxiliary files are read; `Run` holds its own target to the rule; the robots test and its mutation; the planted-secret cases keep running on clean URLs, with refusal cases beside them; the comparison with an older run; `@` and `?` where they are legal: a path, a fragment).
- Tests: `tests/test_netpolicy.py::test_a_portal_url_holds_no_query_and_no_credential`, `tests/test_secrets_e2e.py::test_a_portal_url_with_a_query_or_a_credential_is_refused_and_not_repeated`, `tests/test_fetcher.py`, `tests/test_run.py` (class `Target`), `tests/test_compare.py`; 12 mutations added, 1 retired, 1 repointed.
- **Diff review (security): 2 received, 2 reproduced by reading the code, 2 fixed:** the reference said an MCP endpoint's query values are hidden wherever they appear, where a value under 6 characters is not held as a secret (`Redactor.register_secret`); and `compare` took `https://HOST` and `https://HOST/` for different pages (`_same_page` now compares what was requested).

## 2026-12-11: A small batch from the roadmap

Asked for by the owner on 2026-12-11.

- **The budget estimate is `20 + 4 * datasets`** (was `10 + 5`). Requests to the portal in the four complete runs on disk that day: 56 and 60 at a sample of 10, 45 at 8, 91 at 20; the old estimate gave 60, 60, 50 and 110, the new one 60, 60, 52 and 100: never under, 9 over at 20. The default budget still covers a sample of 10. Reverse: `cli.likely_requests`.
- **`compare` prints, for each condition of two task runs, correct of all the trials both runs set out to make, completed or not** (the questions both asked, times the attempts both made). The parked entry is removed. Reason: over the pairs both completed, a run that lost trials to a limit or a refusal and was right in the rest reads as well as one that completed them all. It is of the two runs compared, not of runs named with `--common-with`. Reverse: `compare._tasks` (`right`) and `_spread`.
- **`access.robots` says what the file holds for this client** ("it addresses this client, by name or as any agent (*)", "it does not address this client, so nothing is disallowed to it"), not the fetcher's word for it ("rules"). `evidence.robots` is unchanged.
- **`report.md` links `docs/checks.md` above the findings:** why each check is there, how strong the evidence is, and which agents the robots checks name. One link, no order of importance: a ranking would be a score. The link is to the repository's `main`.
- **`--same-sample` takes the directory a run wrote to**, as `compare` does.
- Tests: `tests/test_cli.py` (the budget cases; `test_same_sample_takes_the_directory_a_run_wrote_to`), `tests/test_task_record.py::test_correct_is_also_counted_over_every_trial_both_runs_set_out_to_make`, `tests/test_robots_grading.py::test_the_robots_finding_says_what_the_file_holds_for_this_client`, `tests/test_results.py`; `tests/fixtures_expected/validation.txt` regenerated (nine new lines, nothing else); 12 mutations added, 3 repointed.
- **Diff review: 5 received, 5 reproduced by reading the code, 4 fixed, 1 left:** the all-trials count shrank when a run named with `--common-with` asked a question differently (it is now over the questions the two runs share); a pair recorded twice was counted twice; "it has rules" was said of a group with none; `--same-sample` opened its file to block (it now reads as `compare` does: a pipe with no writer is an error). Left: the link to `docs/checks.md` is a bare URL, which some renderers do not make a link. A report holds no Markdown link at all, so that none in it can be a portal's (`tests/test_secrets_e2e.py`, `PlantedInPortalContent`); the tool's own link is not worth the exception.
- No mutation reverts the non-blocking read: its test would then wait on a pipe until the mutation tool's time limit. The test (`test_same_sample_takes_the_directory_a_run_wrote_to`, the pipe case) stands on its own.

## 2026-12-11: `--test-disallowed-api`

Settled by the owner on 2026-12-11 (`PLAN.md`, revision 10), after a look at six production CKAN portals of which five carry the `Disallow: /api/` CKAN ships: an option to test the API all the same, off by default, not a change of the default. The owner tagged `v0.7.0` at `0f64e0a` that day; that parked entry is removed.

- **`check --test-disallowed-api` makes the run's API requests to the portal though `robots.txt` disallows them; what the file says is still reported.** Reason: on such a portal the operator learned what the file tells agents and nothing of what an agent that reaches the API finds, and many agents reach it (those that do not follow the file for a user's request, and any that runs code). The file is the portal's request, so the option is worded for a portal the user operates or has agreement to test; the tool cannot know which, and says in the report that the file was not followed. Reverse: `Fetcher.robots_waived` and its one use in `_run`.
- **What is waived is as little as serves that:** a disallow that was read, of a request with one of the API purposes, to the portal's own origin, as the caller named it. Not where a redirect leads, not another origin, not a model's request, not a file that could not be read, not `Crawl-delay`, never a refusal. The "authentication required" exception is as before, waived request or not (stated; no test of its own).
- **The decision is recorded as `robots.txt` gave it,** so `access.robots-api` and `access.robots-agents` read as without the option. The count of requests made is the fetcher's (`robots_waived_sent`), written to the evidence of `access.robots-api` whatever that finding's status: a probe for the platform that was not found is made and counted though the finding does not judge it.
- **No schema change.** The count is in evidence (an open object); `run` takes no new member without a schema version. `compare` reads it there.
- **An MCP server is still not handed the portal's origin** where `robots.txt` disallows the API. A profile that hands no origin over (DKAN's) is walked over the sample the option made possible: the server reads its own installation, and the operator named both it and the option. Reverse the first: `checks/mcp.py`, where `portal_api_disallowed` is set.
- **Not for `questions` or `tasks`.** A model's requests follow `robots.txt`, so a task test on a stock CKAN still shows what an agent that follows the file finds. Whether a task run should be able to show the other kind of agent is left to the owner.
- **Plan review: 6 received, 6 taken** (a redirect from a waived request is judged as ever; what the MCP walk may still do is said, not promised away; the count is the run's, not the finding's; the summary does not say every disallowed request was made; the authentication exception is stated; the test of a model's request uses the same URL and purpose as the tool's own).
- **Diff review (security): 2 received, 2 reproduced by reading the code, 2 fixed.** A DKAN data dictionary link is the publisher's text; under the dictionary prefix it could name another route (an item's revisions), which went out under the waiver with the purpose `dictionary`. Only the route the API gives a dictionary keeps that purpose now; any other link under the prefix is `dictionary-path`, still a request to the portal's API for `access.robots-api`, and not waived. And a request whose connection failed was counted as made: the count and the mark are now of requests that reached a server.
- Tests: `tests/test_disallowed_api.py`, `tests/test_cli.py::test_the_api_of_a_portal_whose_robots_disallows_it_is_tested_when_asked`; 23 mutations added, 5 repointed. No mutation removes the test that the rules were read and said no (`allowed is False`): an origin whose `robots.txt` was not read is stopped before that line is reached, so the mutation changes nothing a test can see. The guard stays, as a second line; `test_a_robots_file_that_was_not_read_waives_nothing` holds the behaviour.

## 2026-12-11: Two report details

Asked for by the owner on 2026-12-11.

- **A distribution's row in "Items that did not pass" names the sampled dataset it is of** (`` `resource` of dataset `dataset` ``). Reason: a resource identifier alone does not lead back to a dataset page. Worked out when the report is written, from the keys as the checks gave them: item keys in `results.json` are unchanged, so `compare` matches rows across versions and no schema changes. Only in the checks made over distributions (`OVER_DISTRIBUTIONS` in `results.py`). The first sampled dataset that lists the distribution is named; a key that is itself a sampled dataset stands alone. Titles stay out: they are portal text.
- **The terminal lists the checks by layer,** as `report.md` does. `access.robots-api` is judged last and was printed after the API and MCP lines; it now reads with the other access lines. The order of `findings` in `results.json` is unchanged.
- Tests: `tests/test_results.py::test_a_distribution_row_names_the_sampled_dataset_it_is_of` and `::test_the_dataset_a_row_is_of_is_redacted_and_follows_the_rows_kept`, `tests/test_cli.py::test_the_api_of_a_portal_whose_robots_disallows_it_is_tested_when_asked`; 8 mutations added.
- **Diff review: 2 received, 2 reproduced by reading the code, 2 fixed.** The label was looked up by key in any check, so a resource a portal named `api` labelled the one row of `api.description`; and by the redacted key, so two resources that redaction made read alike were both given the first one's dataset.
- Left: `api.pagination` has a row keyed `row-limit` beside its distribution's. A sampled resource with that identifier would give that row a dataset. The two rows would already share a key in `results.json`.
- **A tag for 0.8.0.** The version was raised on 2026-12-11 at the owner's word, for the changes after `v0.7.0`: `check --test-disallowed-api` (`phases/test-disallowed-api.md`), a new option; the two report details above; and responses closed with their connections (the entry below). No schema change. The tag and its push are the owner's.
- **A second production portal in `docs/evidence.md`:** a plain run of a production CKAN whose `robots.txt` allows the API, made at the owner's word on 2026-12-11. The report was read against its request log.

## 2026-12-11: Responses are closed with their connections

Found by the CI run for 0.8.0 (Python 3.13 only, three runs of three): `tests/test_task_command.py` saw `ResourceWarning: unclosed <socket.socket [closed] ...>` in a command's error output.

- **The fetcher closes the response it read, then the connection** (`_PinnedConnection.finish`, in the `finally` of the portal, model and MCP request paths). `http.client` keeps no hold on a response that ends with its connection (`Connection: close`, which every request sends), so `conn.close()` alone left the response's reader, and the socket under it, open until the response was read to its end or collected. Wherever a body was not read whole (a HEAD, a cap, a refusal, a redirect, an event stream left once it answered), the socket waited for the collector. Present since the fetcher was written; no request, finding or log entry changes.
- Not reproduced on the local interpreter (3.15), where the response is released when the function returns. Confirmed there by holding each response: before the change 2 of 6 in the new fetcher test were open after their fetch, and tests across the fetcher, MCP and model suites left one or more open.
- Tests: `tests/support.py::closes_what_it_opens`, run at the end of every test of `tests/test_fetcher.py`, `tests/test_mcp_client.py` and `tests/test_model_egress.py` (each response closed, no connection holding a socket); `tests/test_fetcher.py::test_a_response_is_closed_with_its_connection_whatever_was_read_of_it`; 5 mutations added.

## 2026-12-11: `suggest`

Settled by the owner on 2026-12-11 (`PLAN.md`, revision 11): both drafts, for version 0.9.0.

- **`suggest RUN` drafts `robots-draft.txt` and `llms-draft.txt` from a check run's `results.json`.** Reason: a report that fails `access.llms-txt` or `access.robots-api` did not say what to write, and on a stock CKAN the run ends at the `robots.txt` rule.
- **The `robots.txt` lines are only for the case the run can place:** this tool disallowed, under the `*` group. Not where only named agents were disallowed, and no group per agent: the run holds neither the file nor which group decided. Reverse it by recording the deciding group for each agent token in the evidence of `access.robots-api` (a schema note, not a version: evidence is open).
- **One route per line, bounded** (`PATH$`, `PATH?`, or `PATH/` with the commented `Disallow` below), fixed text in `suggest.ROUTES`, held to the adapters by a test over a run of each fixture. `package_search` and DKAN's search are included though `check` does not request CKAN's: the task test names them to a model.
- **`requests.jsonl` is not read.** It would need its own bounds and a proof that it is the run's; nothing in the drafts needs it.
- **Nothing of the results file is copied as text.** Origin, date, version, base path, crawl delay and an advertised description URL are parsed and written anew, or left out. The catalogue's address and an MCP endpoint are `TODO` lines: the run does not record where the catalogue was found, and the run's MCP address may be private.
- **A run that did not detect the platform takes `--platform` and `--base-path` together,** and the drafts say so. Refused where the run recorded its own.
- **Plan review: 10 received, 10 taken** (`phases/suggest.md`).
- **`access.robots-api` records how many of the requests disallowed to this client were on the portal's own origin** (`disallowed_to_this_client_at_portal`, in evidence; no schema change). `suggest` drafts lines only where that is above zero, and not at all for a run without it: a denial on another host after a redirect is not the portal's file.
- **Where an identifier follows a route, the draft offers `# Disallow: PATH/*/` as a comment.** A robots pattern cannot say "one segment": `Allow: PATH/` admits an item's revisions and whatever else lies beneath. A `Disallow` keeps that out, but as a line it would close paths a file with a narrower rule allows today, and a draft closes nothing. The operator takes it up or not; the draft says what each choice does.
- **The drafts are written by the writer `results.json` is written by** (`results.publish`, taken out of `Results.write` unchanged): the directory held open, every file or none, nothing replaced, and only this call's own file taken back.
- **Diff review (security): 5 received, 5 reproduced by reading the code, 5 fixed:** the first draft was taken back by path after the directory could have been swapped; an identifier route admitted everything beneath it; a denial on another origin alone produced lines for the portal's file; a base path could hold a dot segment; a crawl delay that is an integer too large for a float raised.
- Tests: `tests/test_suggest.py`, `tests/test_robots_grading.py::test_the_rule_is_not_named_for_a_denial_on_another_origin`; 34 mutations added, 9 moved with the writer.
- **Second diff review (security): 3 received, 3 reproduced, 2 fixed, 1 left.** Fixed: a `Disallow` line in the draft could close paths the file allows (now a comment); a file a broken test wrote was committed at the repository root (removed; the test no longer writes outside its directory). Left: the writer follows a link given as the output directory itself, for `suggest` as for `check` since `Results.write` was written. Reason: `--out` is the operator's word and a linked directory is a fair destination; nothing is written through a link inside it, and nothing there is replaced. Reverse it by opening the directory with `O_NOFOLLOW` in `results.publish`, which would refuse such a destination for every command.
- **A tag for 0.9.0.** The version was raised on 2026-12-12, as the owner settled with the plan, for `suggest` and the evidence key it reads. No schema change. The tag and its push are the owner's.

## 2026-12-12: Public portals are not named

Settled by the owner on 2026-12-12: runs on public portals are not named; `docs/evidence.md` keeps to the test sites for now.

- **The two production CKAN rows are removed from `docs/evidence.md`,** and one sentence says that production portals were run and are not named. `README.md` and `phases/report-wording.md` no longer name a portal. This replaces the earlier entries that a production portal would be named there.
- Left: earlier commits, pull requests and the tag `v0.8.0` hold the names; removing them is a history rewrite, which is the owner's. A third-party MCP server's own tool list in `tests/data/ckan-mcp-server-tools.json` gives portals as examples; it is that server's text, not a run.
- Reverse it by restoring the rows from the commit before this one.

## 2026-12-12: Where a check did not pass, the report says where its reasons are

- **Each layer's table in `report.md` is preceded by the address of that layer's section of `docs/checks.md`, where a check of the layer did not pass.** Reason: both README trials asked what to fix first; a ranking is a score, and the page already says why each check is there and how strong the evidence is. A bare address, as the one under Findings: no link is written into a report. Per layer and not per check: the page's rows have no anchors. `results.json` is unchanged. Reverse it by removing `results.WHY`.
- **The hint for the `validate` extra names a checkout** (`pip install '.[validate]'`), in `--help` and the error. The package is not on PyPI; `docs/reference.md` already said so.
- Tests: `tests/test_results.py::test_a_layer_where_a_check_did_not_pass_gives_the_address_of_its_reasons` and `::test_each_layer_s_address_is_a_heading_of_the_page`, `tests/test_cli.py::test_help_names_the_install_that_works_for_the_validate_extra`; 6 mutations added.
- **Diff review: 2 received, 2 reproduced by reading the files, 2 fixed:** the reference still said the tool prints an install line that does not work; nothing held the hint in `--help`.

## 2026-12-12: Local test sites in place of a public case study

Settled by the owner on 2026-12-12: no public portal for now; two local test sites, DKAN and CKAN, with invented federal data and a working MCP server each. The DKAN site is a new one, apart from the owner's development site.

- **One sample for both platforms** (`tools/fed_sample.py`): an invented department, 20 datasets as DCAT-US 1.1, one dataset for each of nine edge cases, named in a manifest; `--clean` leaves the cases out. Bureau and program codes use 999, which no agency has.
- **A loader and a state switcher for each platform** (`tools/dkan_fed_sample.py`, `tools/dkan_state.py`, `tools/ckan_fed_sample.py`, `tools/ckan_state.py`). A state changes one thing (`robots.txt`, `llms.txt`, the home page's API link, JSON-LD, `/data.json`), so two runs differ by a known change. They touch a `ddev.site` name or `localhost:8443` only.
- **The DKAN site gets a test module of two pages** (`oac_test`, written by the loader): a fresh install has no home page an anonymous visitor can read and no dataset pages, and the tool is refused at its first request.
- **The DKAN loader leaves `publisher.subOrganizationOf` out.** DKAN's dataset schema takes a name there; DCAT-US 1.1 takes an organisation; neither form is valid to both.
- **`dkan_mcp_server` is taken from its `1.0.x` branch:** release 1.0.0-alpha7 asks for an `mcp/sdk` that Composer blocks for a security advisory. Reverse it when a newer release is out.
- **CKAN's `/data.json` is a file the proxy serves,** written by the loader. Not an extension: none was verified to write DCAT-US 1.1 for CKAN 2.11.
- **`PLAN.md` Phase 4's public case study is not done and is not replaced in the plan:** the `check`, `suggest`, apply, `check` loop on these sites is recorded in `docs/local-dkan.md` and `docs/evidence.md`. Changing the plan's wording is the owner's.
- **Diff review: 7 received, 7 reproduced by reading the code, 5 fixed, 2 left.** Fixed: the non-public dataset's file and the whole catalogue sat under DKAN's public files; the CKAN loader's `--replace` purged every dataset of the organisation, not the sample's own; the stock `robots.txt` was kept in a folder a reload deletes; the coverage table named runs by the last part of their path, so two of one name were one; the clean sample kept the 40,000-row table. Left: `--replace` on DKAN goes on when the revert of an earlier load fails (an earlier load that is not there fails the same way, and the load that follows is whole); `tools/ckan_state.py` reads CKAN's own `robots.txt` with `urllib` inside the CKAN container (the fetcher rule is the package's; the tools that load a local site are not the tool).
- What the sites cannot show is in `docs/local-dkan.md` ("What the states cover"). Tests: `tests/test_fed_sample.py`.

## 2026-12-12: A test plan for the local sites

- **`docs/test-plan.md` lists the runs to make against the two local sites, by command, site and state, with what each should find.** Reason: the owner asked for thorough local testing and a test plan once the sites were set up. Each row is marked `run` (made on 12 December, result shown) or `to run` (expectation from the design, not yet observed).
- `tasks` rows use a scripted model. A real-model run on the sites spends money and stays parked.
- Reverse it by removing the page and its link in `docs/local-dkan.md`.

## 2026-12-12: First pass over the test plan

Every row of `docs/test-plan.md` was run on both local sites; the page now shows results, not expectations.

- **`tools/dkan_state.py` waits for ddev's file sync (`ddev mutagen sync`) and takes the stock `robots.txt` from Drupal's own copy** (`core/assets/scaffold/files/robots.txt`), not from a copy of the served file. Reason: a run started at once read the old file; the kept copy had an earlier state's lines in it, so `closed-api` closed nothing.
- **The CKAN loaders refuse where `datapusher` or `xloader` is on** (`ckan_sample.no_pusher`). Reason: the plugin loaded each uploaded file again and eight tables held every row twice. The fix on the site is to take it out of `CKAN__PLUGINS`. The CKAN runs recorded earlier today were made on the doubled tables; their check counts are the same on the corrected ones.
- **Left open, for the owner:** `compare` reads a run that detected no platform as a run of another platform, so the documented `check`, `suggest`, apply, `check`, `compare` loop from a closed API lists every change as not comparable; and `compare` does not report a change of the catalogue's declared version. Either is a change to what `compare` says two runs are.
- Test: `tests/test_fed_sample.py::ForCkan::test_a_site_that_loads_uploads_itself_is_refused`.

## 2026-12-12: `compare` and a run that detected no platform; the declared DCAT-US version

Settled by the owner on 2026-12-12: fix both gaps the first pass over the test plan left open.

- **A run that detected no platform and one that did, of the same origin and the same target page, are runs of one portal to `compare`.** The note reads "the first (or second) run detected no platform". Checks both made are compared; each the stopped run could not make is "one run could not test this", as before. Reason: the documented loop (`check` stopped by `robots.txt`, `suggest`, apply, `check`, `compare`) listed every change as not comparable. Another origin or another target page is still not the same portal. Two runs that each detected no platform already compared.
- **Where `catalogue.dcat-us-fields` records a different `dcat_us_version` in each run, `compare` says so in one line** (`declared` in its result). Not a changed finding: the check can pass under either version's schema. Only `1.1` and `3.0` are printed; any other word in a file reads "none this tool knows". A file without the member gives no line.
- **Diff review: 5 received, 5 reproduced by reading the code, 5 fixed.** `access.robots-api` of a run stopped by something other than `robots.txt` judged every platform's probes, so it is not compared; a target with a redaction in it is no known page; the version line no longer says the catalogue "changed" (the runs may be of two portals) nor that the rules differed where one run named no version this tool knows; the README no longer says every check the stopped run missed is listed (one both runs could not make has the same result in each).
- Task runs are untouched: `_settings_apart` still wants the same detected platform.
- Tests: `tests/test_compare.py::test_a_run_stopped_before_the_platform_compares_with_the_run_after_the_fix`, `::test_a_change_of_the_declared_dcat_us_version_is_said`; 15 mutations added.
- Reverse it by removing `_undetected` and `_declared` from `compare.py`.

## 2026-12-12: A trace of a task run, and a page of it

Settled by the owner on 2026-12-12: an opt-in transcript, not a timeline of what is already written. `PLAN.md` revision 12; `phases/trace-view.md`.

- **`tasks --trace` writes `trace.jsonl`; `trace RUN_DIR` writes `trace.html`.** Off by default: a task run otherwise writes no text a model or a portal produced, and that stays so.
- **Recorded for a call the client ran only.** A refused call leaves the client's fixed words and no name or arguments, as the solver withholds them from the model.
- **No question id in the trace or the page:** a hand-written question's id is made from its answer. Trials are joined to `results.json` by their place, questions are numbered.
- **Cleaning, on each value before it is serialised (a value that is not text, leaf by leaf, then once whole):** what cannot be seen is taken out; the MCP client's session ids; an address that starts with a scheme or a `/` is read as a URL; then `Redactor.data` and `Redactor.secrets`; then the MCP client's cleaning again.
- **`Redactor.data` is new: `Redactor.text` without the rule for values a record labels (`"name": value`, `name: value`); `name=value` is still taken.** That rule reads `"keyword": [...]`, `"author": ...`, `monkey_count=12` as a credential's name and value, and took them out of every record in a trace. In a trace they are the data, and the model was shown them. Cost: a portal that publishes `"password": "..."` in a record has it in the trace, as the model had it. `Redactor.text` and everything that uses it are unchanged. Reverse it by calling `text` in `Trace._clean`.
- **One rule for what cannot be seen (`trace.hidden`): the recorder takes such characters out before cleaning, the page marks any it finds and takes none out.** The page's first rule was wider than the redactor's and deleted: a secret split by a carriage return passed the cleaning and was joined on the page. The rule is controls, format characters, surrogates and a named list; not unassigned or private-use characters, which differ between versions of Unicode. URLs keep the query policy of `requests.jsonl` (paging and shape values stay): not a second policy. The plan review asked for every query value to go; not taken, since `requests.jsonl` already holds those URLs.
- **The trace is published in the same set as the other files** (all or none), composed in memory under one byte budget (16 MiB) that the reader shares. A recorder error drops the trace, never the run.
- **Both files are mode 0600.** `publish` takes the names to write so.
- **The page:** no script, a `Content-Security-Policy` of `default-src 'none'` with inline style only, every value from a file through one escaping function after hidden characters are removed, words printed only from this tool's lists, no address from a file made into a link, an unsent request shown without its URL.
- **The three files must be of one run:** digests in the trace's header, and order, trial and request checks. Two runs alike to the byte are one run to this check.
- **A set that holds a trace is written with no line ending translated** (the header's digests are of the bytes on disk). Not run on Windows: untested there.
- **Security review of the diff: 8 received, 8 reproduced (by a failing test or by reading the code at the line), 8 fixed.** A session id echoed with a hidden character inside it came back whole after cleaning; a quote in a query value ended the value for the free-text cleaner (an address in a call's arguments is now read as a URL); one request could be named by many calls and printed each time; a lone surrogate in `results.json` failed the write after the page's file was made; the digests were of text, not of bytes; a result was marked not shown when the provider failed after the request was written; questions were numbered among those admitted, not by their place in the file; a call that was not run listed no requests (they are listed without their addresses).
- **Phase-end reviews (plan-vs-diff, cold-read, final-adversarial, second-audit): 37 received, 37 reproduced, 35 fixed, 2 left, and 2 parts of the second audit's left** (`phases/trace-view.md`, "Stage log"). No further round: `REVIEWERS.md` caps them.
- Left: a judge's exchange is not recorded; `TRIAL_ENTRIES` (60) cannot be reached with today's trial limits (12 replies, 8 calls) and is there for a change of them.
- Tests: `tests/test_task_trace.py`, `tests/test_tracepage.py`; `tests/test_redact.py` (`Data`); 121 mutations added, 9 repaired for moved lines.
- Reverse it by removing `tasks/trace.py`, `tracepage.py`, the `--trace` option and the `trace` command; `solve` and `TaskRun` take `trace=None`.
- **2026-12-12. The shipped `dkan_mcp_server` profile names release 1.0.0-alpha8** (was commit `471f767`). The release lists the five tools with the schemas the profile holds, and its unknown-column error now lists the table's columns: `mcp.error-names-columns` passes over Streamable HTTP and stdio on the local DKAN. The test fake answers as the release does; the old answer is a fault of the fake (`no_columns`). The earlier entry on taking the `1.0.x` branch is reversed: the local site requires the release. Reverse this by setting the profile's `version` and `notes` back.
- **2026-12-13. CKAN under a path, run by hand on the local site** (`docs/test-plan.md`, section 6): every command behaves as at the root, and as `docs/reference.md` says of a path. Nothing in the tool was changed. Noted, not changed: the MCP walk's reason for calling no tool there is the word `portal-not-requested`, which does not say that the path is the cause. The site is back at the root.
- **2026-12-13. A target with a path has its own word and sentence where an MCP tool is not called** (`phases/path-refusal-wording.md`; asked for by the owner). The fetcher's word is `portal-under-path` (was `portal-not-requested`, shared with a portal that was stopped); the walk's row says (and the finding's summary, where that row is its first untested one) `the call was not made: the target URL has a path, and a profile hands a server the portal's origin alone`. Status and reason are unchanged (`not-tested`, `error`), as is every other refusal's text and what `tasks` records. A reader that matched the old word in a detail or summary no longer finds it: both are free text. No binding for origin and path was added (the owner's choice: wording only). Reverse it by returning the old word from `Fetcher._origin_bound` and removing `_WHY` from `checks/mcpwalk.py`.
- **2026-12-13. `tasks`: the `mcp` condition is `unavailable (portal-under-path)` where the target URL has a path and every tool shown takes the portal's address** (`phases/tasks-mcp-under-path.md`; asked for by the owner). Before, each such trial asked the model and had every call refused. A reader of `results.json` that expected those trials (`refused`, `portal`) now finds the condition unavailable and no trial. Left as it was: a profile with tools of both kinds is shown whole and a call to a tool that takes the address is refused (leaving tools out would change what a model is shown with no record of it in the results); the count of trials before a run still counts every condition asked for. Reverse it by removing the `never_callable` test from `TaskRun._unavailable`.
- **2026-12-13. Reviews of the `tasks` change: 14 received, 14 reproduced, 10 fixed, 4 left** (`phases/tasks-mcp-under-path.md`, "Phase end"). The three older behaviours left are about a session for an unavailable `mcp` condition and two reasons that name the wrong cause; none spends a model request.
- **2026-12-13. A model's reply is waited for up to the request's 60 seconds** (`phases/model-reply-wait.md`). The first run with a real model found every reply slower than 10 s failing as `provider-error (network)`: the socket's limit for one operation was applied to the wait for a reply that is silent until it is whole. Connecting, the handshake, writing, and an error status's body keep the 10 s. Reverse it by removing the two `conn.wait` calls in `Fetcher._model_send`.
- **2026-12-13. Reviews of the model reply wait: 12 received, 11 reproduced, 7 fixed, 4 left** (`phases/model-reply-wait.md`, "Phase end"). Left for a change of its own: a wait a provider asked for is taken out of the next request's 60 seconds, so a request after a long `Retry-After` can be sent and then cut.
- **2026-12-13. First runs of `tasks` with real models** (four local models in LM Studio over the OpenAI wire format; the local CKAN; 18 questions, four conditions; results kept outside the repository). 883 model requests, 874 answered, 9 timeouts at 60 s. Correct of 18, `alone` / `fetch` / `fetch-guided` / `mcp`: 6/12/14/11, 6/6/11/11, 2/4/16/16, 4/2/6/10. What they showed of the tool: the reply wait (fixed, above); and two templates a model can answer without looking.
- **A `keyed-value` question is not made where its answer can be had without the row:** a column with one value in every row, or a value written in a title the question shows. One generated question asked for `fiscal_year` in a table titled with its year, and two models answered it with no tool. Questions generated before, with the same seed, can differ. Reverse it by removing the two tests in `questions._keyed`.
- **`column-holder` can be guessed** (decided by the owner the same day: next entry). Three of four models named the dataset for 4 or 5 of 5 columns with no tool, from the titles (`inspection_id` in "Facility inspections"). Column names that describe their table are what a good portal has; no rule on names fixes it. The `alone` condition shows it for what it is.
- Stage review of the `keyed-value` change (codex `review_diff`): 3 received, 3 reproduced by test, 3 fixed. A value is looked for in a title as a word or number of its own, read as an answer is graded (12 is not in "2012"; 1250 is in "$1,250"); spellings the grader reads as one answer are one value; `docs/tasks.md` names the runs through the OpenAI wire format.
- **2026-12-13. `questions` no longer generates `column-holder`** (the owner's decision, on the result above). The template stays in the file format: a file that holds such a question is read, answered from the portal and graded as before, and a hand-kept file is unaffected. `questions` prints and writes three templates; the request that listed every dataset's columns for it is no longer made. Tests that need such a question make it with a helper (`tests/task_fixtures.py`, `column_holders`). Reverse it by setting `GENERATED = TEMPLATES` and restoring the block removed from `questions.generate`.
- Stage review of that change (codex `review_diff`): 2 received, 2 reproduced by reading, 2 fixed (the test plan says which counts a run made today gives; the test helper makes nothing where a title cannot be shown).
- **2026-12-13. A wait before a model request is not taken out of the request's 60 seconds** (`phases/model-wait-outside-call.md`). After `Retry-After: 40` the request that followed had 20 s, was written, and was cut as a timeout a provider may bill. The request's time now starts when the wait ends; the run's end still bounds both, and is checked again on waking. One post can take up to 120 s. Reverse it by setting the deadline before the sleep in `Fetcher._model_post`.
- **2026-12-13. Reviews of the wait change: 12 received, 12 reproduced, 9 fixed, 3 left** (`phases/model-wait-outside-call.md`, "Phase end"). With it: a request cut at this client's own deadline sets no backoff for the next request.
- **2026-12-14. A hosted run of `tasks` on the local CKAN, started by the owner** (`claude-sonnet-5-5`, the Anthropic provider; 13 generated questions, four conditions, `ckan-mcp-server` over stdio; results kept outside the repository). 133 model requests, all answered; 846,109 tokens (820,395 in, 25,714 out), about 1.90 US dollars at the prices given. Correct of 13: `alone` 0, `fetch` 13, `fetch-guided` 13, `mcp` 12 (one cut short at a reply's 4,096 tokens). Tokens in by condition: `fetch` 539,967, `mcp` 159,236, `fetch-guided` 115,069: without guidance the same answers cost about five times the input. The same questions on a local model the day before (`gpt-oss-20b`): 0, 3, 11, 11. A four-question run before it ended at its own allowance of 150,000 tokens after 8 of 16 trials, as it should.
- **2026-12-14. `tasks --reply-tokens N`** (`phases/reply-tokens-option.md`; asked for by the owner): the most one reply may be, 256 to 16,384, default 4,096 as before. It was a fixed limit; one trial of the hosted run met it. A reply the provider ended at the limit is read as that however long its text (it was `provider-error (malformed)` past 100,000 characters). `--max-tokens` must be at least 5,904 more. The bounds line printed before a run now says the value. Left as it is: a provider that refuses the value answers 400 at every trial and the run goes on. Reverse it by removing the option and passing no `trial` to `TaskOptions` in `tasks/commands.py`.
- Reviews of the option: 19 received, 19 reproduced, 17 fixed, 2 left (`phases/reply-tokens-option.md`, "Phase end").
- **2026-12-15. A tag for 0.10.0** (asked for by the owner). The version is raised for the trace view, `tasks --reply-tokens`, the work on a target under a path, the `compare` changes and the fixes the real-model runs led to. No schema change. A CI run on the release branch comes before the tag.

- **2026-12-15. Offline Observatory.** The owner approved phases 1 and 2 and the workflow update. Use a separate scripted export and role-based reviews so teams can demonstrate saved runs offline while keeping the static viewer. Omit log URLs even for sent requests to avoid disclosing refused destinations. Revisit disclosure separately. Reverse by removing the observe command and the Observatory exception in AGENTS.md and REVIEWERS.md.
- **2026-12-15. Observatory disclosure and demo choices.** Keep question numbers in summary mode and expand exact field labels only for replay titles. Retain the original cleaned wording in a disclosure. Suppress ambiguous escaped text, query values and unverified call arguments. Some useful text can disappear, especially with a missing log or a local MCP program. This reduces what an imported recording can expose. Revisit the field policy in `observatory/replay.py` with hostile fixtures before narrowing the masks. The optional demo directory in `tools/wheel_tasks_check.sh` keeps three invented examples for offline use. Omit that argument to keep the smoke test temporary.

- **2026-12-15. PortalScope compatibility.** Publish the name in the interface, reports, documentation and distribution metadata. Keep `opendata-agent-check` as a command alias and retain the Python module and repository URL. Preserve the robots token, User-Agent, MCP client identifiers, sample seed, output paths and schema identifiers so portal rules, comparisons and saved recordings keep working. To reverse the rename, restore the prior metadata, command and display text together. Migrate protocol identifiers separately if needed.

- **2026-12-15. Repository move.** Use the renamed GitHub repository as the canonical source in package metadata, the crawler contact and report links. Derive the checks page from the same URL. Keep the crawler token and saved evidence stable. The owner registered `portalscope.dev`. Keep the source link on GitHub until a site is published. To change the destination, update the repository constant, metadata, documentation and link tests together.
- **2026-12-15. Documentation follow-up.** During the link review, the cold reader found that the README development example omits the validation extra needed for mutation tests (see AGENTS.md), and that the behavior summary omits exceptions for authorized API checks, authentication refusals, task requests and traces (see docs/reference.md and docs/tasks.md). Keep that wider copy review separate from the repository move. Revisit both sections together with the command reference.

- **2026-12-15. CKAN guidance pilot.** Test the same note in the dataset description and the amount field separately. These placements are under a portal owner's control. Keep the adapter guide fixed and inspect the next scripted turn because a saved trace can truncate a delivered field. The test uses synthetic grants and a loopback server. To reverse, remove the pilot, its tests and six related mutations. No production behavior or portal configuration changes.

- **2026-12-15. Real-model CKAN guidance test.** The owner requested an accuracy check. Use local models and vary the amount note in memory so the site and grader stay unchanged. GPT-OSS missed the note on long pages, prompting a separate comparison with field definitions first in both arms. Two Qwen models timed out on both initial questions, so Gemma supplied the second complete comparison. Results and limits are in [the trial report](docs/ckan-guidance-results.md). Keep the recordings private. To repeat the original condition, leave response order and field notes unchanged.

- **2026-12-15. Guidance visibility design.** Keep three linked stages in the selected trial. Plan saved-run evidence before new instrumentation, then source reconstruction and matched comparisons. A supplied table identifier, an HTTP success and a correct answer each support different claims. Treat missing evidence as unknown and keep model reasoning out of the display. To revise the sequence, change the phase 3a and 3b priorities in the [Observatory plan](phases/observatory.md#guidance-visibility). No collection or scoring behavior changed.

- **2026-12-15. Guidance visibility, phase 3a.** Keep opt-in measurements inside the existing private trace so its trial, request and turn checks also cover note delivery. Match one public phrase in a table or dataset fetch result after masking. Keep the added record free of note text and hashes. A control must be declared. Older runs stay unknown because the trace excerpt and the bounded model input differ. Count delivery only after a confirmed reply and check the first matching CKAN distinct query in memory because query values are masked on disk. Preserve scripted and real outcomes separately. To reverse, remove the capture option and keep the version 1 reader for saved runs. The recorder, prompts and results schema stay unchanged for untracked runs.

- **2026-12-15. Phase 3b grant Digital Twin.** Keep the optional source file separate from the task recorder. Only the scripted loopback walkthrough writes it. Pin the exact FY 2025 grant rows and order, bind the trace to the snapshot, and verify the query shape against fixture traffic. The ordinary log masks resource and query values. A clipped preview alone cannot establish later rows. Expose only counts and the four repeated-amount records in the source view. The `--grant-source` export opens on the distinct-amount question and Guided fetch so the first 100 rows match the initial request. To reverse, omit the flag and use the ordinary replay. To support another source, review its provenance, field disclosure and query checks separately.

- **2026-12-15. Phase 4 comparisons.** Extend the offline `observe` export and reuse `compare` for eligibility. Keep at most four independent model sets in one private file to bound import volume. Pair inputs in command order. A repeat represents a restored baseline. Switching to it uses the same common completions and the displayed sides’ schedule. An absent answer fingerprint cannot establish a match, so exclude it in both commands. Keep change labels fixed and paths out of the page. Reuse the digest-checked log for whole-condition requests and the appropriate tracked source for guidance timing. The operator identifies the intervention because the recording cannot establish phrase identity or causation. The demo uses one deterministic test double for all three runs. Reverse by removing the comparison options and resources and retaining the single-run viewer. Revisit the missing-fingerprint rule separately only with another reliable identity.

- **2026-12-15. Tracked CKAN replication.** For the requested real-model comparison, fix the questions, budgets and tracked example before running. Compare the original note, the note with an example and a restored baseline separately for each model and response order. Use four fresh attempts per question in each block so the Observatory can match attempts across all three recordings. This differs from the earlier interleaved study. Report the two studies separately and keep limit stops visible. Apply the changes in memory so the database and grader stay fixed. Check all 202 rows and the original note before each block and after the study. To return to normal operation, omit the local experiment wrapper and use the standard task command. Preserve the [aggregated results](docs/ckan-guidance-tracked.md) and keep the traces private.

- **2026-12-15. DKAN grant replication.** For the requested cross-portal check, preserve DKAN's type-only table schema in the original blocks. Add a tested grouping example to the amount field in memory for the changed blocks. Move only the schema for the fields-first layout so the row count stays after the records. Use the native tracker for phrase delivery and check the example's indexed grouping request separately, since the native distinct marker recognizes CKAN. Withhold an interactive export if its timing conflicts with that check. Compare each portal to its own baseline and report all scheduled attempts. To reverse the experimental changes, run the standard task command without the local wrapper. No persistent change was made to either portal. See the [comparison](docs/dkan-guidance-tracked.md).

- **2026-12-15. Gemma page size.** For the requested DKAN and CKAN experiment, use 10 rows as the small default. Ten rows fit well within the preview while still showing several awards. Keep the fields first and reuse both field examples from the tracked studies. The built-in guide normally requests 100 rows, so vary its example separately and include a pair with the page size omitted from the guide. The local study wrapper supplies a default only on matching grant requests that omit it. Preserve explicit requests and the tool budgets. To reverse, leave out the wrapper. The portals and standard adapter guides were unchanged. Keep the [aggregate findings](docs/gemma-page-size.md) separate from private recordings.

- **2026-12-15. Optional distinct count.** For the requested [Gemma comparison](docs/gemma-distinct-count.md), offer a named tool alongside guided fetch. Use the same 10-row default, example URL and field guidance in both conditions. This isolates the effect of offering the operation, including its schema and description. Count fresh attempts in two rounds with opposite order across portals. Restrict the private wrapper to the fixture and derive the scalar from one exact native query. Verify the model choice, request, returned count and next input separately. A direct call can bypass the field note. To reverse, omit the experiment wrapper. Neither the CLI nor either portal was modified.

- **2026-12-16. [Cross-model aggregate study](docs/model-aggregates.md).** Keep the 10-row example and default from the prior study and adapt the field notes to five new questions. Offer all five tools at once to test selection. Use Gemma 4 E2B and GPT-OSS 20B, the same two local models used in the tracked portal studies. Score the average to cents and the four award-type counts as a single ordered answer. Retain the original grades alongside a separate review of correct counts returned in a different format. Restrict the private tools to fixed read-only queries for the known fields, and check the output against the source data. To reverse, omit the experiment wrapper. The CLI and both portal installations remain unchanged.

- **2026-12-16. DKAN minimum Digital Twin.** Start the three planned improvements with the data visibility case. Ship only the synthetic dollar amounts and reconstructed end positions with a fixed account of the eight trials. A general trace importer cannot recover unseen rows from a clipped excerpt. Keep the case separate from private runs, expose the recorded cutoff and calculate hypothetical minima without predicting answers. Reverse by removing the `--minimum-demo` branch and bundled case assets. Existing replay, grading and stored results remain independent.

- **2026-12-16. [Phase 4a planning](phases/observatory.md#4a--data-visibility).** Plan for opt-in measurement of one table and an optional column per run, separate from guidance tracking. Keep evidence per call. Comparing saved DKAN and CKAN traces showed that an excerpt can be shorter than the prepared field even when all data fits. Derive counts at preparation time and report dispatch independently. Revisit the single-table scope when a fixture can establish stable identity and coverage across tables. The interface is proposed and defaults remain unchanged.

- **2026-12-16. [Phase 4a.1–2 capture](docs/tasks.md#tracking-data-visibility).** Keep one optional `data_tracking` header and one bounded `coverage` object on eligible fetch calls. Reuse the message builder’s cutoff and the fetch tool’s canonical destination. Accept prepared application/json only, since the tool cleans decoded strings in this path. Discard a measurement if trace-owner session masks would hide a value. The strict trace reader must recognize and validate these keys now so a tracked run can still be opened. Leave joins, summaries and UI for 4a.3–4. Omit `--track-data` to restore ordinary capture. Preserve version 1 read support if later formats change.

- **2026-12-16. [Phase 4a.3–4 replay](docs/reference.md#table-data-visibility).** Use one bounded per-call explanation in CLI, static text and the interactive export. Keep the four stages separate so a short page and a clipped preview can both be true. A masked identifier cannot establish source identity. Suppress page ratios for unknown scope and withhold measurements when the log cannot support them. Reverse by revising the reader and shared projection together with the contradiction tests. No change to the trace format or solver is needed.
- **2026-12-16. Presenting data visibility.** Open tracked replays on the first measured call where possible. In Compare, align by the existing matched trial and label calls by position. Keep access to answer quality and the recorded grade. The synthetic comparison holds the reply fixed while reducing each row to the amount column, so it illustrates coverage alone. Reverse by changing the initial view or fixture without changing eligibility, counts or grades.

- **2026-12-16. [Compact grant responses](docs/compact-responses.md).** Use the minimum question from the earlier aggregate study and project ordinary rows to the amount field inside a private test wrapper. This isolates response width without editing the portals. Keep the later fixed-history diagnostic separate because it removes the agent’s choice of requests. Reverse by dropping the wrapper or testing native selection in a separately labeled run. Neither the runtime nor the grading rules changed.

- **2026-12-16. [Page warnings and aggregate tools](docs/compact-pagination.md).** Keep compact rows constant and vary the explicit page warning and dedicated operations independently. A model can skip the page, so measure actual warning delivery and report the follow-up with a supplied first page separately. Reverse by removing the private client adaptations. No portal configuration or shipped behavior changed.

- **2026-12-16. [Four compact grant questions](docs/compact-operations.md).** Keep one relevant field per question and the same four setups as the minimum study. Use the earlier complete-reply check for grouped counts as a secondary measure so format failures remain visible without changing grades. Reverse by omitting the secondary measure or running a separately labeled response-format experiment. The private client made no changes to the sites or shipped grader.

- **2026-12-16. [CKAN maximum Digital Twin](docs/reference.md#ckan-maximum-digital-twin).** Reconstruct round 2, attempt 1 because Gemma submitted the highest amount it received after eight complete pages. The other eight-page trial ended at a limit. Keep the recorded answer and trial totals fixed while presenters explore additional source rows. Reuse the DKAN story controls and ordered synthetic amounts, excluding its preview offsets and all private traces. Reverse by removing the maximum export, templates and associated tests. The minimum story can continue to use the shared controls.
- **2026-12-16. [Aggregate discovery and answer quality](phases/observatory.md#4b--aggregate-readiness).** Plan operation checks before the structured grouped-answer pilot. The compact trials show both a wrong operation with tools available and correct counts that failed the answer contract. Keep choice, delivery, facts and format separate and preserve historical grades. Reorder the planned milestones if the pilot needs to come first. No portal or grading behavior changes in this increment.

- **2026-12-16. [Phase 4b.1 aggregate inventory](docs/reference.md#aggregate-inventory).** Keep the pilot in a separate CLI command with two fixed HTTPS origins pinned to loopback, fixed resource IDs and bounded GET templates. Verify every source page before the operation probes. A digest of the three relevant fields ties the independent calculations to the exact grant fixture. Keep documentation hints, query results and exactness separate. An explicit unknown CKAN SQL action suppresses later SQL probes while distinct count uses regular search. Treat the disabled case as a simulation and leave the sites alone. Reverse by removing the command and its two inventory modules with their tests and mutations. Existing checks, saved reports, model prompts and grades are unchanged.

- **2026-12-16. [Phase 4b.2 agent paths](docs/aggregate-paths.md).** Derive events offline for the fixed grant questions. Operators declare the setup because the trace lacks the offer list. Keep masked choices unknown unless a linked result identifies the operation. Count receipt only on a confirming turn and preserve the original grade. This lets us reuse existing trials without a prompt or trace change. Reverse by removing the agent-paths command, reader and fixture tests. A future recording format could capture the offer list directly.

- **2026-12-16. [Phase 4b.3 aggregate reporting](docs/reference.md#present-aggregate-paths).** Use the measurement reader's all-scheduled comparison for client setups. The ordinary change comparison pairs completed attempts under a shared access method and would exclude the unconfirmed minimum. Keep question ordinals, ID conditions and attempts distinct, label only known models, and use the same in-memory report for CLI and HTML. Export measurements by default. Private Evidence requires explicit trace inclusion and strips tool arguments and control rows. A missing request link or uncertain dispatch leaves the portal cost unknown. Reverse by removing the aggregate rendering branch, assets and optional flags. Ordinary comparisons, solver behavior, traces and grades are unchanged.

- **2026-12-16. [Phase 4c answer quality](docs/reference.md#answer-quality).** Read the complete saved final reply because an absent answer line can hide correct values. Require exact agreement with pinned grant answers, withhold facts on extra claims and preserve the original grade and scheduled totals. Keep reply text out of standard exports. Separate the labeled JSON pilot from the live answer protocol and use unequal counts so a swap is observable. Reverse by removing the additive diagnostics, display assets and demo flag. Existing results and traces require no migration.

- **2026-12-16. [Grouped answer formats](docs/answer-formats.md).** For the requested model comparison, vary only the output instructions in a private client. Keep free generation to measure compliance. Verify facts with the same parser on both sides and report manual inspection of unfamiliar wrappers separately. This preserves the original study and prevents a valid object from counting as correct solely because it parses. Reverse by retiring the private comparison. No shipped change is needed.

- **2026-12-16. [DKAN zero-awards story](docs/reference.md#dkan-zero-awards-digital-twin).** Use round 3 attempt 2 for the zeroes and round 4 attempt 1 for a separate successful path under the same instructions. Reconstruct only synthetic categories, calls, receipt and submitted counts. The original recorder used line grading for bookkeeping, so present the experiment’s JSON checks. Simulate the two rules on the same eight replies to isolate the decision from any change in model behavior. Keep the ordered line as the planned default while JSON remains optional. Reverse by removing the standalone story and flag or revisiting the proposed default before implementation. No portal change or result migration is needed.

- **2026-12-16. [Phase 4d.2 grouped submissions](docs/tasks.md#grouped-counts).** Use `--answer-format line|json` for explicitly typed grouped counts and the two published grant wordings per platform. Retain one question identity across formats so the same file and script IDs work. Bind comparisons to the prompt and protocol separately. Record two nullable checks before cleaning because a trace can omit characters or be unavailable. Keep arbitrary operator prose untouched. To reverse, remove the CLI opt-in and grouped writer while retaining both readers for historical recordings.

- **2026-12-16. [Phase 4d.3 evidence before acceptance](docs/verified-evidence.md).** Keep the rule separate from grading so users can inspect a correct guess and still hold it. Require both a verifiable delivery and matching facts on the pinned local grant question. Add an opt-in exit status to the offline reader. Keep the extra instruction in the authorized local experiment and score both rules on each reply to distinguish behavior from acceptance. No automatic retry, portal change or wider model set. Reverse by omitting the flag and ignoring the additive decision fields. No historical grade or prompt needs migration.

- **2026-12-16. [Evidence recovery](docs/evidence-recovery.md).** Start a separate conversation only for a complete original grant attempt with no tool call. Fixed feedback and a single typed query keep earlier content and answer keys out of the prompt. Require a new receipt and matching facts and format. Preserve each first grade, count the retry separately and deduplicate by trace and attempt within the study. The CLI cap is per invocation. A separate tools-withheld test exercises GPT-OSS without treating it as an ordinary failure. Reverse by removing the explicit command and retaining the original recordings and offline rule.

- **2026-12-16. [Format recovery](docs/format-recovery.md).** Only offer a format correction when the model already received and reported the verified counts. Give the same model its quoted previous answer and the requested format in a new conversation. Keep portal access disabled and require agreement on counts, compliance and grade. An operator explicitly starts each correction. Separate observed errors from deliberately altered copies so the comparison covers both models without inventing ordinary failures. Reverse by removing the command and preserving the original reports and the separate evidence recovery path.

- **2026-12-16. [Local workspace](docs/reference.md#live-workspace).** Use a loopback server with a rotating terminal code and per-tab session because cookies can cross loopback ports. Restrict private grants to a named origin and pinned IP. Keep one worker per private POSIX workspace with an exclusive lock and atomic snapshots so refresh and reconnect cannot restart checks. Cursor polling avoids a streaming dependency. Register current CLI checks in memory through fixed filenames and keep reports separate from private logs. Reverse by removing the serve entry point and local application. Saved CLI outputs still work without it.

## 16 December 2026 · Workspace agent tests

- Offer an offline scripted solver by default and allow named models only on the existing local OpenAI-compatible service at loopback port 1234. Require explicit confirmation per launch. This keeps provider destinations and keys outside the browser. Revisit the fixed endpoint only with a reviewed operator configuration and new isolation tests.
- Keep a separate private question job and re-establish grades at trial admission. Record only cleaned metadata for Journey unless the user requests a private trace. This preserves delivery evidence without copying model replies into the browser. Change the retained fields through a disclosure review and update the restore checks.
- Limit the workspace to generated questions, at most three attempts and the two fetch methods. These bound the live matrix and keep MCP and custom task files on the CLI. Raise these caps after testing larger snapshots and concurrent browser readers.

## 16 December 2026 · Dedicated workspace operations

- Keep the two access methods and vary the tool menu independently. This isolates the effect of offering whole-table operations while preserving the saved prompts and comparability. Mark enabled results with an optional versioned field and identify tool changes in comparisons. Revert to the default fetch menu to repeat a baseline.
- Restrict the first menu to generated grant count questions on the two registered local fixtures. Recheck the source digest once per run and verify each fresh response before returning a value. This permits fixed queries and avoids giving the solver grading keys or arbitrary SQL access through these tools. Generalize only after defining independent validation and scope checks for other tables.

## 16 December 2026 · Calculations in generated sets

- Add calculations to fresh workspace sets. Keep CLI generation and saved sets stable so existing experiments remain reproducible. Reverse by removing the generator opt-in while retaining the loader.
- Use a bounded decimal measure and a categorical field from a table read whole. Skip incomplete columns and ambiguous categories. Prefer the two grant fields where present. Retain the existing answer line for this comparison so the tool menu is the only treatment. Revisit field selection with an operator picker and make submission format a separate experiment.
- Keep one set per portal for both arms and both models. Use 10 trials per job and increase shared job budgets for the larger sets. Alternate which tool menu runs first across the four pairs. Do not combine these results with the earlier two-question study.

## 16 December 2026 · Portal-verified question builder

- Extend the verified templates with operator wording. Use a saved table binding and an explicit whole-table calculation so admission, tool eligibility, comparison and the scripted probe share existing rules. Remove the editor while retaining the loader to reverse this change without losing saved runs.
- Keep one in-memory draft per workspace. A fresh check replaces it and access expires after ten minutes. Allow the author to reveal the answer separately and save only the fingerprint with the question. This bounds disclosure and avoids storing a private key file. Revisit the lifetime or concurrency with explicit draft ownership and lifecycle tests.
- Save a separate set and select the new question alone so authors can try it immediately and earlier comparisons remain reproducible. Restore the first-question selection default independently if needed. Limit authoring to the first 200 eligible fields per table to bound the selector. Add server-side field paging if wider tables require it.

## 16 December 2026 · Bulk question imports

- Start with versioned UTF-8 JSON, 32 KiB and 15 questions. The question cap fits a single trial selection. Carry raw text to the authenticated loopback parser so duplicate keys survive until validation. Keep the usual 8 KiB request limit everywhere except the two import operations on their own path. Revisit these limits with payload and latency tests.
- Resolve exact titles or IDs against the saved set. Require explicit remapping for missing or ambiguous references. Only saved bindings can drive portal reads. Use a single job and cache by dataset and table to keep the budget meaningful. Replace exact matching only if an alternative still requires explicit confirmation of uncertain matches.
- Offer partial success with row errors and a choice of verified questions to save. Recheck after edits and preserve the original set. Reuse authored question identities so the same wording and calculation can be compared across entry methods. Disable the import entry points to reverse this increment while retaining ordinary question files.

## 16 December 2026 · Private grading and provenance

- Keep portal verification as the default. Add a separate local form and versioned private batch format. Each question binds to a saved table. The author and source labels plus review date are deliberately public. Keep them outside the agent message. Remove the entry points to stop authoring while preserving saved revisions.
- Store private keys separately in each owning revision with mode 0600 inside the private directory. Authenticate the expected answer using a random per-key secret retained only alongside the answer. Copies preserve this version. Independent entry gets a new version so comparisons cannot match changed keys or reveal low-entropy answers through an ordinary digest. Revisit shared identity only with a reviewed secret-management design.
- Disable raw traces when a selected question uses supplied or manual grading. A correct reply can independently contain the same value as a key. Maintain call metadata and keep only bounded redacted manual replies in a private run file. Allow on-demand review without changing scores. Revisit raw capture only with a verified disclosure policy for replies and tool data.
- Keep manual declines and replies outside automatic totals and pair matching. The scripted probe cannot infer an operation from prose, so it declines these questions after its first page. Expand the probe only when explicit semantics can be provided without giving it a reference.

## 16 December 2026 · Mixed grading study

- Use a single six-question selection per local portal with two repeated tasks. Compare each task's prompt and fields before running, then check the reconstructed agent messages and grading identities from disk. This isolates differences in what the agent sees. The two attempts still sample the model separately. To test the graders alone, replay a fixed set of replies against both rules.
- Use ordinary fetch for every question because dedicated grant operations require an entirely eligible selection. Keep the written explanations pending for human review and examine their supporting calls separately. Revisit the tool restriction with a per-question capability check, and test a separate explanation prompt before using manual reviews as a quality benchmark.

## 17 December 2026 · Conclusion verification

- Offer reconciliation separately from required evidence. Use the same tools, one reminder and the same limits for both policies. Compare them using the same stricter criterion. Keep the default unchanged. Hide the new choice to stop launching it while retaining support for saved runs.
- Project the selected method only on the matched FY 2025 fixture. The source establishes a unique ID for each row. A row count can work without naming that ID. Keep the projection, citation checks and human review separate because a pattern matcher cannot reliably judge arbitrary prose. Require verified key semantics before extending this to other tables.
- Retain fixed first and final verdicts privately so a new parser cannot rewrite the live experiment. Drop the draft text on a reminder. Omit the sidecar to revert to final-reply checks only. Continue supporting deletion of existing sidecars.

## 17 December 2026 · Executable grant recommendations

- Restrict proposals to two operations and two columns of the verified synthetic grant table. Use typed choices and a bounded integer. Treat unsupported syntax as a format failure. No model text becomes a query. Disable the two menu entries to stop offering execution while retaining saved runs.
- Use the same first prompt and one review opportunity in both structured modes to isolate the effect of showing a result. Only return a locally computed value after the model received the verified whole-table duplicate result in this attempt. Compare with existing reconciliation separately because that prompt only requests a correction when needed. Revisit the delivery gate as a separate experiment.
- Keep draft prose out of the private history. Retain the operation, field, prediction, computed count and delivery flags alongside the existing verdicts. Revalidate on review and keep these details out of ordinary reports. A private saved reply can still be reviewed when history is missing. Drop the optional calculation history to reverse this extension.
- Version 1 required one JSON line. Version 2 also recognizes a single fenced or multiline object or exactly three ordered labels. Keep format recovery visible because a presentation error can hide an otherwise valid calculation. Restore strict-only launch by selecting the original parser and prompt version together. Preserve both version readers so an older experiment keeps its original interpretation.

## 17 December 2026 · Targeted correction

- Stop structured review after a complete first answer. Use the same calculation, evidence and conclusion tests for both policies. A correct number alone still permits a reminder. To restore unconditional review, use a new prompt version and keep the older readers.
- Separate corrections of supplied drafts from revisions of a model's own answer. Use one manual grant question, a verified summary with both pairs, no model tools and one reply. A fixed draft makes a missed count reproducible even when an initial answer would have been correct. Remove the four options to stop offering the exercise. Keep the version tags for existing records.
- Use two deliberately flawed proposals. Distinct dollar amounts predict 202 but return 200. Distinct award IDs predict 50 but return 202. Give both groups the same verified evidence. Only one group sees the computed draft count explicitly. Keep the original live scoring rules available for replay when widening recognition of rejected claims and tool attributions. Revert new runs to the first exercise version to reproduce that scoring.

## 17 December 2026 · Grant format recovery and explanation checks

- Recognize one terminal, comma-separated line of three ordered calculation labels. Use the existing allowlist, raw and redacted agreement, 256-character block limit and separate format indicator. Preserve the one-line JSON instruction. A complete answer can be graded despite a recoverable layout error. Disable inline recovery on new runs to reverse this change.
- Check separate count clauses and common ways of recommending the identifier on the pinned grants question. Exclude recognized draft predictions, reject contradictory recommendations and leave incomplete evidence for a human. The wording rules cannot verify arbitrary prose. Keep the legacy policy readers to replay historical verdicts and use the earlier tags to restore previous behavior.
- Keep both sets of original verdicts unchanged. Compare the same saved replies under both scoring rules and collect fresh responses under the same prompts and budgets. A false rejection observed during the repeat motivated a fourth fixed-exercise version for an explicitly rejected operation. Record its separate offline effect so that a change to the checker cannot be mistaken for a change in model performance.

## 17 December 2026 · Structured grant evidence

- Offer a separate opt-in prompt for the two grant counts and one repeated amount with both IDs. Keep one flat JSON object so the existing bounded parser can isolate it from prose. Execute only the three allowlisted plan fields. Remove the checkbox to suspend new runs and retain the version readers for saved evidence.
- Give each typed claim its own delivery and source check. Prose cannot supply missing fields. Preserve the reasoning and contradiction checks, with no automatic human grades. Store bounded verdicts privately for the first attempt and recheck delivery against the calls preceding it. Return to prose citations by leaving the option clear.
- Use the earlier 96 supplied drafts and eight portal-query trials as a matched historical comparison, with the latest prose checks applied offline. Keep original decisions unchanged and identify the separate batches. A future counterbalanced run can replace this comparison if model variability affects the decision.

## 17 December 2026 · Separate objects and consistency feedback

- Keep one terminal JSON block with two named child objects. This reduces ambiguity between the repeated amount in the evidence and the column chosen for counting. Keep the flat and prose options for comparison. Disable the two new choices to roll back new launches while preserving all version readers.
- Limit consistency feedback to an explicit disagreement between two allowlisted fields. Use only the two canonical names and fixed text. A fixed trial gets at most one additional tool-free reply. A lookup folds the feedback into its existing review. This separates field selection from other errors and preserves the request limits. Turn off the feedback option to use the same first prompt without the targeted reminder.
- Compare the first replies with the previous local flat JSON batch on matched settings. Use each new reply as its own baseline for corrections. This avoids rerunning successful replies. A future interleaved comparison with a generic reminder could separate the effect of specific feedback from a second attempt.

## 17 December 2026 · JSON skeleton and format recovery

- Accept two narrowly defined layouts observed in earlier grant answers. Require complete, typed evidence followed by a complete, allowlisted calculation. Both must fit in the existing block limit. Mark recovery separately so that a checker improvement cannot inflate format compliance. Revert new launches to the original separate-object policy to disable this recovery. Retain version readers for saved runs.
- Offer an opt-in JSON skeleton with null placeholders. Showing a worked answer could bias field choice and the predicted count. Keep consistency feedback independent and leave the original prompt available by clearing the checkbox.
- Alternate which prompt runs first within matched settings. Use the same parser for both prompts, score all scheduled attempts and report independent tool lookups separately. Regrade previous redacted replies offline without rewriting their original verdicts. A larger study can vary questions and datasets before making a default change.

## 17 December 2026 · Duplicate lookup guidance and explanation checks

- Keep the existing requirement to use `duplicate_amounts`. Offer first-call instructions, exact arguments from the registered tool schema and a mapping of returned evidence fields. This isolates guidance from tool availability, answer leakage and extra turns. Clear the option to restore the original prompt.
- Measure first action, any call, verified delivery and the use of a matching pair separately. Credit delivery only when the model received an entire verified result backed by requests. Review the explanation privately. Revert the added summary lines independently of the existing delivery checks.
- Version the wording checks for separate-object policies, including fixed exercises, so historical verdicts stay reproducible. Recheck frozen replies in both directions. Treat recognition rates as checker behavior, with an independent sample review for agreement. Revert new launches to the prior version to disable these checks while preserving saved readers.
- Freeze the checker used in the 288 live trials. Keep follow-up rules for conditional wording, evidence extraction, key uniqueness and the non-null count error under separate policy versions. This preserves the live feedback path. Route new runs to the discovery versions to roll back the follow-up changes.

## 17 December 2026 · Portal-published grant guidance

- Use the two registered fixtures and exact, platform-specific `/llms.txt` files to test publication without trusting arbitrary instructions. In assisted mode the workspace checks the file and renders approved wording in a single tool description. The default stays standard. Restore the original file after each publication test. Remove the portal choice to suspend assisted delivery.
- Hold the live arithmetic reader fixed for the full experiment. Use separate versions for follow-up fixes to local quantities, examples and negation. Preserve all historical verdicts. To roll back the follow-up, select the study versions for new launches.

## 17 December 2026 · Native grant metadata

- Change only the amount field on the two local synthetic fixtures during the experiment. Use the existing native query summaries as a separate control. They describe generic operations. Projecting the approved note onto the workspace tool is assisted delivery. Restore the original note and verify the rows and dictionary. Portal revisions and modification times can remain.
- Limit the workspace to read-only, exact matches and use the adapter guide for Guided trials to keep the field exposure measurable. Keep existing modes and checker versions. To withdraw the experiment, disable the four new launch choices and retain the readers.
- Separate metadata requests, note visibility, assisted delivery, lookup timing and verified evidence. Never infer understanding from tool order. Keep answer diagnostics on demand, outside shared reports and scores. The dashboard can be removed independently of the saved measurements.

## 17 December 2026 · Automatic metadata and full gap verification

- Select metadata from the registered grant table bound to the question. Read once at setup, independently of model fetches, and quote only the exact original or enhanced field note. Apply this only to manual grant trials that opt in. Remove the new delivery choices to revert without changing existing launches.
- Keep one matching pair as the citation. Add an independent list of losses per amount and a total in full-gap modes. Verify against the pinned table and delivered evidence. Keep the existing one-review limit and preserve private diagnostics. Disable the gap choices to return to the earlier task.
- Freeze the original full-gap wording and checker as version 1 for the five-condition experiment. The first CKAN batch exposed incorrect treatment of arithmetic expressions. Use a second version to test a shorter response prompt and correct explicit equations. Replay saved final answers separately to identify checker changes. Retain both readers. Use the prior launch policy to reverse the experiment.
- Preserve the shorter experiment as version 2. Two blinded responses included an impossible number of repeated groups. Version 3 checks explicit group counts and withholds credit on unsupported sums. It keeps the short prompt. Roll back by selecting version 2 for new jobs. No historical score is overwritten.

## 17 December 2026 · Six-table synthetic grants

- Add six matched, separately numbered local datasets to each portal. Keep the original grant fixtures, workspace and previous results intact. The original checker assumes unique sequential IDs and complete dollar values. Isolate the broader schema in checkout tools until those assumptions can be versioned in the workspace. Retire the numbered datasets and these tools to reverse this increment.
- Freeze the same scoped question, JSON skeleton, one revision and snapshot tools across all pairs. Compare automatic native field delivery against requesting the same note. Supply year and currency scope in the lookup to isolate interpretation. Run a separate raw-query study to measure filter construction.
- Keep the first complete citation distinct from complete gap arithmetic. Require all IDs in one example, or explicit absence. Separate exact operation spelling from a case-only replay and keep independent interpretation scores out of the retry decision. Re-score retained private replies to test different rubrics without changing the live protocol.

## 17 December 2026 · Independent API discovery

- Start with the known public dataset and platform to isolate how agents reach the table, page through records and verify a claim. Reuse the six local fixtures and the same answer contract. Keep the original pre-resolved benchmark available as a separate control.
- Bound native requests to verified projections of supported GETs for the selected dataset. Count refused calls separately. Keep preflight and the original field note out of the conversation because the note names a tool unavailable in two conditions. Remove the checkout experiment to reverse this choice. No portal configuration changes are required.
- Rotate the three conditions once per model, case and portal for a 180-trial screen. Separate the extra 60 link trials after observing incomplete page sequences. Reuse the guided observations and report gains and losses within matched pairs. Omit the continuation switch to reproduce only the original comparison.
- Qwen reached full evidence and repeatedly hit the per-call deadline. Repeat every guided Qwen cell serially with the same request budget, prompt and scoring. Keep these trials in a separate directory. Use the original report without the scheduling option to exclude this diagnostic.

## 17 December 2026 · Multi-model discovery workspace

- Share the grant fixtures, admission checks, solver and protocol in the installed package. Keep checkout entry points for earlier commands and reports. Revert the package move together with the forwarding modules to return to a checkout-only experiment.
- The operator registers exact local portals and permitted model identifiers. A run requires fresh confirmation. Models run one at a time with one to four trials from the same model in flight. The six-minute trial budget includes fixture admission. Change the per-call deadline or concurrency on a new run to compare the effect without replacing results.
- Store only bounded observations, grade flags and a digest for new workspace runs. Count settled outcomes and show the planned denominator separately. The explicit archive import replays existing redacted submissions read-only. Remove the import option to hide these historical comparisons. Reopening a local comparison validates its projection and never resumes model work.
- Match each baseline by model, portal, case and access method. Pair a standalone next-link treatment with Guided when the baseline lacks that treatment. Label this exception in the workspace and export. Select no baseline to inspect either run alone.

## 18 December 2026 · Discovery response limits

- Use the CLI range of 256–16,384 tokens and keep 4,096 as the default. Store the requested maximum with each new run and apply it to every model turn. Historical records and archive IDs retain their original digests. Treat an omitted limit as 4,096. Repeat with that value to reproduce the original allowance.
- Count provider-reported length stops separately from timeouts and trial token exhaustion. A length stop alone cannot identify the limiting resource. Revisit the classification if a provider supplies a more precise stop reason. Keep the six-minute trial budget, 100,000-token reservation policy, answer grading and answer retention unchanged.

## 18 December 2026 · Agent operating instructions

- Keep one release-specific operator guide in the repository. Route Codex through AGENTS.md and Claude Code through its existing import of the same file. This separates using PortalScope from developing it and avoids maintaining two sets of command examples. Add optional skill wrappers when the installed workspace commands are stable. Remove the guide links to revert the routing.
- Treat the workspace command names and local transport in the parity plan as proposals. Preserve the standalone CLI and its file formats. Revisit the transport after testing foreground execution and simultaneous dashboard access.

## 18 December 2026 · CLI and Observatory parity

- Keep the standalone commands and add a separate `workspace` group for shared records. Default to an exclusive foreground lease. Enable concurrent same-user operations only on an explicit worker or `serve --attach-cli`. Stop the owner and omit the flag to disable the socket.
- Treat digests as change detection for a trusted operator. Require the operator to supply grants and model disclosure separately from portable setup files. An agent running as the same user can compute these digests. For mutually untrusted users, use separate accounts and private stores. Replace this model with signed approvals if delegated multi-user control becomes a requirement.
- Keep question drafts ephemeral. Verify again on save and compare a private keyed receipt covering the source, selection, input bytes, identities and references. A changed answer needs a fresh preview. Delete no existing revisions on a failed save. Revert to interactive drafts by omitting the terminal authoring actions.
- Keep timestamped CLI assessments separate from browser reviews. Exclude them from human and automated totals. Hide that channel in the report and review pane to reverse the display without losing judgments.
- Supply one operator guide and a shared optional skill with the wheel. Leave global skill directories unchanged. The agent files in the checkout route to the same guide. Remove a project's exported skill to opt out.

## 18 December 2026 · Operator acceptance

- Keep model comparisons explicit in the workspace. A portal change and
  a model change have different controls. Match by graded attempt under
  the existing target and key rules. Limit names to known public labels
  or position aliases. Reverse by removing the model mode and using
  individual reports.
- Derive a blocked scan from a complete local request log with no HTTP
  status. Preserve stored worker state so older recordings can be read
  unchanged. Reverse by treating the diagnostic as advisory at launch.
- Project compact results before the owner socket to reduce client-side
  retention. Keep approval previews complete. Omit the flag to restore
  the full operator response.

## 18 December 2026 · Procurement baseline and operator handoff

- Prefer serial foreground calls and explicit output paths in restricted
  sessions. Publish only bounded reason counts in compact question output
  to help diagnose exclusions. Use the full local view for deeper inspection.
- Use two synthetic event ledgers, separate transaction and contract
  identities, one attempt per cell and the prior two local models. This
  tests transfer to a new task within a bounded budget. Repeat in fresh
  stores before interpreting small differences between models or sites.
- Preserve the existing supplied-key grader. Validate each key against
  hand controls, SQLite and event replay outside the workspace. Retire
  the checkout-only study helpers to reverse this choice without changing
  the saved workspace format. Leave the local datasets in place for replay.

## 18 December 2026 · Matched procurement views

- Publish four versioned materialized snapshots per local portal. Keep
  originals, cancelled contract values, other currencies, separate equal
  payments and prior-year transactions so that a simple row total cannot
  stand in for reconciliation. Keep all-publisher totals out of the data.
  Retire the snapshot datasets independently if a live refresh pipeline
  replaces them. This study does not install a scheduled refresh.
- Re-run raw controls in new stores. Pair by business question, site,
  ledger, model and method after checking exact wording and numeric keys.
  Keep the raw row-count control separate because physical grain changes.
  Leave ordinary workspace matching untouched. Revert to the original
  raw-only study by omitting `--compare-views`.
- A provider timeout or limit can leave a recorded attempt ungraded.
  Show correct per attempt alongside accuracy on pairs with two grades.
  Keep the attempt counts and failure reasons for future sensitivity checks.

## 18 December 2026 · Repeated annual amendments

- Materialize one signed delta per transaction in calendar 2025. Retain
  changes before cancellation and exclude prior and future years. The
  previous tables remain available. Omit `--annual` to run the older
  studies. The separate seeder creates only the new annual datasets.
- Keep guidance fixed and rotate table order in three fresh rounds.
  Preserve every attempt, use common graded denominators, report the
  raw row control separately and compare repeated success on the
  same eight contexts.
- Allow workspace operators to raise the per-template question limit
  when eligible tables are absent. Retain the default five and its
  existing receipt behavior. Omit the flag to restore the default.

## 18 December 2026 · Verified procurement calculations

- Reuse the workspace aggregate opt-in. Keep a distinct procurement
  version for comparisons and previews. Pin the two synthetic sites,
  identities and normalized records. Treat the numeric reference as
  grading material only. Omit the flag to return to fetch-only trials.
- Offer counts and signed sums over explicit business scopes. Preserve
  fetch access and let the model choose. The scope definitions encode
  domain knowledge, so future work can compare guidance alone with
  execution. Replace this menu with a separately versioned operation
  if a more general selection language is needed.
- Keep synthetic IDs and results on verified workspace calls. Check the
  prompt, journey and request log on restore. Report agreement separately
  from accuracy. Keep raw answers and private keys out of exports.
- Use two new isolated arms so temporal variation in the prior control
  cannot determine the gain. Preserve the three-round design and compare
  all eligible pairs including cases where the tool was ignored. Replay
  prior studies independently with their original drivers.

## 18 December 2026 · Procurement scope descriptions

- Keep the original calculator and description for historical replay.
  Opt in to the v2 glossary independently of execution. Omit the guide
  to restore the previous behavior and approval format. The rules are
  fixed by table type so questions and keys cannot select a scope.
- Recheck all four arms on the same ledgers to separate wording from
  execution. Guide-only trials use a verified setup read and only
  expose fetch. Measure the common graded intersection, check pairwise
  coverage and keep row checks separate. A new study can change the
  allocation or ledgers without rewriting these private workspaces.

## 18 December 2026 · Transfer to unfamiliar procurement ledgers

- Preserve Cedar and Maple and the original default catalogue sample.
  Use additive local Birch and Willow resources, matching question and
  menu wording, isolated stores and seed 1 for question generation.
  Omit the seed and transfer switch to restore the former selection
  and approval format. Leave synthetic fixtures in place for replay.
- Balance the order of concurrent pairs within each model. This removes
  the earlier per-model imbalance. Preserve the old schedule in the
  original runner. Keep the all-arm intersection and show sensitivity
  on pairwise cohorts. Count repeatability only on complete triplets.

## 18 December 2026 · Brief glossary follow-up

- Repeat the full fetch condition in fresh stores alongside the brief
  version. Hold scope labels, setup reads and order within jobs fixed.
  Keep the two guide versions separate in approvals and reports. Choose
  the original full guide to return to the earlier behavior.
- Leave the brief version opt-in and fetch-only. More answers came with
  more wrong numbers and little token saving. Revisit if independent
  data show consistent gains. Preserve the clarified execution condition
  as a reference for future discovery experiments.

## 18 December 2026 · Independent operation discovery

- Use one plain-language question per business intent on each ledger
  and let the model choose its own representation. Keep the earlier
  assigned-table studies as historical context. Restore those studies
  to measure only operation choice with the table already supplied.
- Expose the registered catalogue via one read-only tool. Simulate
  publication using PortalScope links, leaving site metadata intact.
  Offer rows, a separate directory link or inline operations. Use the
  rows condition to disable this addition. Real portal publication
  would need a separate experiment and source verification.
- Keep the relative-link pilot separate after diagnosing refusals of
  valid same-origin absolute links. The v2 reader accepts exactly the
  two representations of an issued link. Reuse the v1 results only to
  diagnose the original reader. Retain both stores for audit.

## 18 December 2026 · Native operation publication and continuation

- Publish only the eight registered Birch and Willow manifests per
  local fixture. Use DKAN dictionary extensions and CKAN resource
  descriptions to keep the original dataset descriptions and records
  intact. Restore the known clean values with the guarded administrative
  tool. Keep earlier studies readable and their stores separate.
- Match client and portal rendering. Withhold operations on all older
  distractors equally. Provide no fallback if live publication fails.
  Keep rows-only and directory controls for comparison. A future native
  executor needs a separate condition and its own receipts.
- Use one continuation triggered by observed actions, never the answer
  key. Allow a separate, mutually exclusive formatting reminder after
  a result. Measure the first submission and cumulative costs in every
  conversation. Read the first grade to reproduce no-recovery scoring.

## 18 December 2026 · Receipt and payment comparisons

- Cross receipt wording with a generic or targeted retry. Keep discovery
  and budgets fixed. Separate receipt exposure from assignment. A retry
  depends on visible actions, never a known grade. Compare all assigned
  starts as well as actual stalls. Disable format recovery to isolate
  continuation. The earlier native study remains independently replayable.
- Keep distinct and grouped payment counts in a separate experiment.
  Add two reader operations on top of the existing published menu,
  leaving native metadata unchanged. Use the original menu alone to
  reverse that addition. Keep the installed workspace unchanged.
- Start a fresh v2 store after the pilot review. Bind the assignment to
  the trial ID and record individual token reservations. Retain v1 only
  for diagnostics. Omit results and selected IDs from public journeys
  because they can expose reference values even without model prose.

## 19 December 2026 · Grouped answer recovery

- Add Alder and Linden in an isolated fixture collection with opposite
  half-year imbalances and distinct contract and payment counts.
  Preserve both previous samples. The new reader verifies the expanded
  catalogue. To return to the earlier comparison use its frozen
  16-resource reader and store. No cleanup of historical records or
  automatic deletion of new site resources.
- Use the existing grouped-answer checker to count facts separately
  from strict JSON. Preserve bounded counts privately for regrading.
  After a delivered grouped result allow one tool-free retry on
  noncompliance, including empty replies. Skip explicit declines and
  masked or oversized replies. Omit the previous free-form answer.
  Score the first submission separately to recover the no-retry policy.

## 19 December 2026 · Catalogue and prompt comparison

- The original JSON system instruction already prohibits code fences.
  Repeat the rule beside the question as a controlled treatment. Keep
  benchmark defaults unchanged given the observed drop in Gemma discovery.
  Select the original condition to omit the additional wording.
- Keep the verified catalogue descriptions in link order. The reader
  uses pinned strings checked against both sites before the run. Select
  links alone to recover the prior display. No portal metadata changed.
- Package the inspected, sanitized measurements as a read-only reference
  with shared CLI and dashboard filters. Keep private trial readers and
  real model launches in the checkout. To refresh the snapshot, audit
  the new export and replace the bundled sample with its trials file.
  Ordinary grouped trials expose only measured checks.

## 19 December 2026 · Live payment discovery

- Share the study runner between Discovery and the CLI. Limit it to
  registered loopback fixtures and two models. Install the metadata pins
  so a wheel can verify the same inventory. Rebuild the pins offline with
  `python -m tools.payment_fixtures`. The bundled four-condition study
  stays available without any grants.
- Keep the initial prompt unchanged. Offer the late format note after
  any first grouped calculation so delivery reveals nothing about which
  ledger is correct. Select `original` to omit it. Keep the one tool-free
  retry and record both stages so a no-retry policy can be evaluated.
- Save only checked metrics and settings. This permits comparison and
  reporting but cannot reconstruct raw responses. Use a new versioned
  protocol for any future change to evidence or trace retention.

## 19 December 2026 · Concise descriptions and operation paths

- Test one short event and row-unit description per dataset kind in the
  catalogue only. Keep titles, links, order, dataset pages, task text
  and portal metadata constant. Use the previous three catalogue choices
  explicitly to omit this condition.
- Upgrade live payment measurements to `payment-discovery/2`. Accept a
  choice only for an exact link previously sent on the requested ledger.
  Record dispatch separately so an earlier failed tool call cannot erase
  a choice. Reopen version 1 without inferring selections from delivery.
  Reverting the workspace to version 1 requires a separate store for
  version 2 runs.
- Pool timing conditions for the catalogue comparison because the note
  first appears with a grouped result. Preserve every individual arm,
  all starts and matched views. A later decision can use one timing by
  selecting its condition in the saved data.

## 19 December 2026 · Neutral continuation on unfamiliar ledgers

- Give each early submission the same eligibility regardless of grade,
  including a correct guess. Prevent an answer oracle by sending only
  a fixed message with the existing safe history and tools. Keep all
  limits and the separate tool-free format correction. Select only
  `late` to omit continuation.
- Keep the original study as the default. Use a separate 20-link
  inventory to hold catalogue size fixed and isolate the unfamiliar
  tables. Keep the original twelve distractors. The eight additions
  on each disposable site have their own identifiers. The original
  inventory ignores them and its frozen samples are unchanged. Restore
  a pre-seed site snapshot to undo the local additions.
- Use protocol 3 for the early grade and delivery counters. Preserve
  versions 1 and 2 on read. Use a separate store for a downgrade.
  Cross the same four catalogue styles with late and continue,
  reversing their order over rounds. Pair evidence across recorded
  starts and selection among pairs with both links offered. Recompute
  with the matched filter to require complete graded cases.

## 19 December 2026 · Diagnose malformed replies

- Use payment protocol 4 and expose only closed categories for terminal
  failure and actual refusals. Keep identity errors separate. A missing
  call is observable only after the existing validation checks. No model
  reply or arguments are retained. Keep versions 1–3 readable without
  inventing old measurements. Use a separate store for an older client.
- Repeat the same matrix and change no prompts, gates, recovery conditions
  or inference parameters. This distinguishes response shapes without
  introducing a new intervention. Any change to how invalid replies
  are handled should be a separate controlled comparison.

- Distinguish the initial 512-start diagnostic study from a separate
  GPT-OSS follow-up with protocol 4.1. The first study's validation label
  could not distinguish ID, name, size or argument issues. Only the new
  version can attribute these. Keep older results under their original
  version. Pool labels back into validation to compare broad rates.

### 19 December 2026 · One fresh call after a rejected name

- Version 5 of live payments adds the optional `recover` policy. Pair it
  only with `late` to hold the JSON note constant. Keep neutral continuation
  separate and leave the default unchanged. The earlier diagnostic study
  localized failures to name validation without proving a cause.
- Require a single nonempty invalid string name, a usable argument object
  and the existing identity, validation and credential checks. Discard the
  rejected reply. A fixed message can ask for one new call without altering
  the reader's capability list or budgets. Tool-free formatting stays
  separate. Count evidence delivered on the rejected turn as prior evidence.
- Preserve the failure marker, request, reservation and measured and
  estimated usage separately from terminal diagnostics. Compare all recorded
  starts in independent pairs and measure conversions in the same conversation.
  Neither measure establishes which component produced the invalid name.
- To reverse, hide the setup option and reject new recovery launches while
  keeping the version 5 reader for existing studies. No portal changes.

### 20 December 2026 · Combining payment follow-ups

- Add `combined` as a separate opt-in timing paired with `continue`.
  The question is whether tool-name recovery adds value when an agent
  already has one opportunity to continue. Keep original defaults and
  preserve the existing message text, limits, tools and exclusions.
- Use version 6 for ordered message histories and per-request charges
  in continuation and combined trials. Preserve version 5 as written.
  Cost after the first message belongs to the latest intervention, with
  separate accounting for any later format retry. Within-trial outcome
  subsets can overlap. Compare all starts before matched-only results.
- Test the original inventory only on successful delivery and verified
  data. The criterion in `phases/combined-payments.md` is independent
  of grades. Keep both comparisons separate and label repeat exposure.
- To reverse, remove the new launch choice, keep the version 6 reader
  and return to the independent continuation and recovery comparisons.
  The portal data and supported model list are unchanged.

### 20 December 2026 · Publisher evaluation

- Hold the combined policy, menu, model limits and inventory fixed.
  Start with a repeated task to isolate publisher changes. Replace only
  native dataset titles and descriptions. Document the existing
  PortalScope calculation without changing the API or exposing counts.
  Reverse with the guarded restore operation and retain version 7 replay.
- Use version 7 to bind a public metadata profile and unresolved batch
  identities to a saved run. Compare all recorded starts before shared
  grades. Treat the earliest rejected name as no initial answer. Keep
  the first pre-format grade separately for older consumers. Revert
  the presentation independently by hiding the new derived fields.
- Two blocks run the same five profiles in opposite orders to reduce
  sensitivity to drift. Repeated observations on four ledgers are
  descriptive. Reserve general claims for a different domain.

### 20 December 2026 · Inspection titles and documentation placement

- Use the existing public sample inspections for a different subject with
  similar grouped counting. Count exact failures by calendar half of the
  dated visits. The native fiscal label and dates differ. Keep the seeded
  rows intact. Revert with the guarded descriptive title restoration.
- Hold the eight native reference descriptions fixed across six conditions.
  Change delivery in the reader to separate early exposure, later placement,
  repetition and added character count. Dataset and menu arrive together.
  Restore the reference profile after the study. Retain version 8 playback
  and sent-step location checks if removing the two setup choices.
- Repeat both comparisons in reverse order. Keep all starts and report
  variation by block, file, model and site. New subjects and genuinely
  separate documentation requests would require distinct studies.

### 20 December 2026 · Publisher optimization

- Keep general scan advice separate from experimentally measured
  outcomes. Only fixed observations on the existing bounded sample enter
  findings. Expose missing titles and repeated text for review while
  preserving the description-presence grade. Remove these optional labels
  to revert. Historical scans without observations stay readable.
- Use version 9 for two additional native metadata profiles. Preserve
  currency units, synthetic status and the distinction between events
  and payment rows. Keep tools and questions unchanged. Restore the
  original fixture profile explicitly and retain replay if retiring the
  treatment.
- After the main study, test a single ledger name insertion against fresh
  original runs. The raw summaries still repeated after the rewrite.
  Keep this exploratory follow-up separate. The default sample excludes
  the study files by design, so also check a fixed sample per portal
  chosen to include all eight before looking at its findings. Drop the
  extra samples without changing default sampling or existing grades.
- Restrict performance verdicts to planned contrasts and exact settings.
  Keep exploratory overlaps labelled. Report gains and losses on all
  starts, and call out regressions even with a pooled gain. These are
  observations with repeated files. Remove the assessment independently
  of the underlying before-and-after measurements.

### 20 December 2026 · Collaboration pilot and publisher roadmap

- Use a single risk-based workflow. Codex coordinates, Fable 5.2 independently
  reviews plans, methods and code. Begin with adversarial examples and defer
  parallel production edits until 0.11b. Reassess after two phases. Restore
  the earlier assignments from 199fa9e if the cost exceeds the benefit.
- Select datasets explicitly because the default sample missed the edited
  records. Preserve seeded checks and old recordings. Start with bounded
  metadata and independently test source discovery in 0.11b. Disable the
  explicit path to revert without changing historical samples.

### 20 December 2026 · Selection receipts

- Preserve the adapter's bounded text for `publisher-metadata/1`. Changing
  shared parsing would affect historical checks. A title, description,
  licence or resource difference prompts review before targeted generation.
  Equivalent Unicode near a cutoff can differ. Masked changes, changes
  beyond that cutoff and row edits may be invisible. Version any future
  change and collect a new baseline before comparing across versions.
- Store catalogue labels only in private workspace records. Persist the
  selected IDs and check both membership and resolved identity on reuse
  because a CKAN name can move between packages. Decline ambiguous or
  incomplete resource inventories and repeated resource IDs. Keep ordinary
  scans available if the portal cannot meet those requirements. To roll
  back, disable targeted execution and retain saved receipts for reading.

### 20 December 2026 · Independent source choice

- Use an operator-selected catalogue, one choice and one checked row
  count to separate source selection from numerical accuracy. Freeze
  each verified result before the first turn. A premature or wrong-source
  number can receive factual credit only. Preserve the method as
  `source-choice/1`. Disable new starts or version a new protocol if the
  assumptions change. Preserve historical results for reading.
- Treat ordering as an observed variable. A fresh shuffle makes exact
  order matches rare. Compare identical pools with equal settings and
  frozen tables, flag position changes, and withhold causal judgments.
  0.11c must balance or match positions before attributing a difference.
- Keep independent review. Fable supplied an isolated scoring function
  via text and Codex independently verified it. No new tooling or shared
  write permissions are needed. Revisit parallel work if there is evidence
  of net time savings. Defer real model evaluation to a separately approved
  study design. Fixture acceptance establishes mechanics only.

- **2026-12-20. Keep random source tests and version balanced rotations separately.**
  Cyclic positions permit paired comparisons without silently changing
  earlier experiments. Require two improvements above repeat variation,
  control gaps and one position. Preserve failures in assigned counts.
  Reverse by using the default shuffle and retiring the rotated study
  command for new work. Preserve the protocol on recorded trials.
- **2026-12-20. Separate operator comparisons from a frozen research schedule.**
  The offline report accepts selected groups and omits literal edits for
  privacy. Use a separate audit for the named synthetic study. Require
  a new protocol and fresh evidence for changes to catalogue delivery.
  Revisit when a general schedule registry exists. External staging
  remains pending authorization for a specific site and manual edit.

- **2026-12-20. Keep the staged function experiment in checkout tools.**
  Varying the model interface in an isolated replay protects old
  grades and avoids mixing assisted access into independent tests.
  All calibration cells scored eight of eight. Defer staging and
  preserve two unseen cases. Revisit adding a new workspace protocol
  after a randomized confirmation with discriminating questions.
  Retire the checkout modules to roll back without a store migration.

- **2026-12-20. Compare eight virtual datasets from verified payments.**
  Derive the views in memory on both platforms. This keeps production
  paths unchanged while checking the same source data and scopes.
  Interpret changes as interface results only. Retire the research
  command without migrating workspace data or changing either portal.

- **2026-12-20. Keep structured source choice opt-in.** Source-choice/3 uses two staged functions. A missing action, a wrong table and a provider fault require different handling. Leave the text default in place for providers without tool support. Require matching protocols for linked baselines and one method throughout each impact report. To reverse, disable new structured launches while retaining receipt validation and display for existing records. Keep the synthetic schema diagnostic separate from installed trials.

- **2026-12-20. Compare title cues on equal-length cards.** Keep office and series names in every arm. Replace neutral wording with record type or inclusive ISO dates. Both facts remain in descriptions, so this measures the incremental effect of the title. Score the actual source even when counts tie. Reverse by retiring `tools.catalogue_cues` and its optional public-question override. Historical runs and installed behavior are unchanged.

- **2026-12-20. Separate catalogue entry from title choice.** Use an isolated first-turn diagnostic and matched period tests on local synthetic data. Keep first-try results and never infer absence of a tool call from failure to validate it. Show fixed rejection reasons for new structured trials with no additional disclosure or retry. To reverse, disable new diagnostic recording, keep existing receipt validation and show the generic no-valid-request message. Prior experiments are frozen at their recorded revisions.

- **2026-12-21. Distinguish filtering from agent choice.** Compare simulated shortlists against matched full lists. Keep a guaranteed-target diagnostic separate from deployable filters. Count removals against end-to-end support, preserve the called denominator and compare with blind policies. Retire the checkout command to reverse. No portal or workspace settings change.

- **2026-12-21. Keep discovery diagnostics separate from grading.** A finished source test can explain its stage without testing an edit. Matched publisher reports use actual displayed indices, separate entry and selection and distinguish both-exposed pairs from the full decision. Suppress diagnostic details for either pool when the group is unreliable. Keep the existing seals and decision logic. To reverse, withdraw source advice and the added discovery fields and panels. No receipt migration is needed.

- **2026-12-21. Keep ranking research separate from portal search.**
  The calibrated field parser always ranks the target first. It cannot
  establish general model discrimination. Competition lists require
  the answer key. Keep all three research commands in the checkout,
  with no change to workspace selection, grading or stored evidence.
  Retire the commands to reverse. Use fresh protocols for held-out
  language, real publisher edits or model-issued native searches.

- **2026-12-21. Require a staging comparison before advising a description
  edit.** Real native queries exposed nonempty wrong results and a
  plausible no-edit alternative. No staging site, approved fields or
  restoration authority have been supplied. Park external reads and
  writes. The [proposal](phases/catalogue-staging.md) requires an
  isolated copy, owner-approved wording and rollback verification.
  Keep untreated controls to measure the practical edit including
  timestamp changes. Defer an active control for a term-specific study.
  Withdraw the proposal if the publisher cannot isolate the copy or
  the wording would misdescribe its data.

- **2026-12-21. Keep the description comparison local and distinguish
  search rank from agent accuracy.** The owner approved disposable local
  copies for the proposed edit. CKAN improved on both comparisons.
  Exclude the initial DKAN attempt permanently after its automatic
  timestamp change. Retain the new timestamp-checked study as exploratory
  only. Reverse on each copy and verify public metadata, index and data
  before disposal. Keep original sites unchanged. Revisit publisher
  guidance after recency and wording controls and an agent test.

- **2026-12-21. Require evidence of a retrieval gap before recommending
  a description change.** In the [controlled local comparison](phases/description-discovery.md),
  DKAN gained supported answers on a matching plural phrase. CKAN
  gained first places for a fixed query while the agents already
  answered everything. Keep both sets of measures. Preserve the
  excluded stale-index CKAN attempt separately. The synchronized
  follow-up is exploratory. Retain existing metadata by default and
  revisit on held-out questions against a no-edit recovery option.
  Reversal restored original text on the copies. Retire the lab
  module and offline example together if this protocol is withdrawn.
  No deployment or original-site rollback is required.

- **2026-12-21. Keep recovery optional and score source mistakes.**
  The [matched search study](phases/recovery-window.md) found
  comparable support on the edited DKAN offices with a singular
  retry or the topical edit. A general rewrite led to wrong reads,
  and a longer CKAN list helped mainly with fixed broad queries.
  Keep both controls in checkout research. Withhold installed
  defaults and metadata automation pending held-out verification.
  Revert the isolated lab changes and examples together if retired.
  No installed settings or original portal records need reversal.

- **2026-12-21. Verify scope before a read and keep recovery experimental.**
  The [verification study](phases/verified-recovery.md) prevented
  wrong selections on fixed queries when the target fell outside the
  window. The check depends on synthetic public wording. A second
  search with a larger limit can change which DKAN records appear.
  Preserve the initial query and fail closed on inconsistent prefixes.
  Reconsider after held-out source checks and ranking diagnostics.
  The tools are checkout-only. Retire the study helpers and replay
  together if withdrawn. No site or installed setting needs reversal.

- **2026-12-21. Keep the [source-transfer experiment](phases/source-transfer.md) in the checkout.** The retry relies on a templated subject and scope. The verifier prevented wrong reads on constructed lists but rejected useful paraphrases. Use unchanged ranking for all primary results. Retain the secondary sort as a diagnostic only. Reverse by retiring the lab helpers or promoting an opt-in policy after independent confirmation. Preserve the frozen flags.

- **2026-12-21. Keep the [correction and verification changes](phases/query-correction.md) as experiments.** Contract correction gains concentrated in one model and site. File checks require a trusted ledger. The paging patch needs a unique field on the actual index. Retain deployed defaults. Reverse after an authorized publisher test or remove the lab helpers and retain the study results.

- **2026-12-21. Freeze a small CMS hospital aggregate snapshot.** Six paired national and state tables plus 15 catalogue-only alternatives allow source selection tests without repeated public traffic. Keep the original files, source links and credentials private. To change the selection, review a new manifest and revalidate both copies independently. The existing snapshot stays fixed.
- **2026-12-21. Run the real-data portals sequentially.** Concurrent startup exhausted Docker memory. The checkout switch command stops one group before starting the other and requires full readback. Reverse only after a capacity check and explicit isolation tests. Parking both leaves the synthetic sites available.

- **2026-12-21. Pair search phrases and separate subject probes.** Reuse each validated model phrase across local portals. This isolates query wording from ranking differences. Keep the post hoc short-subject diagnostic separate from independent scores. Only identical ordered inputs share a continuation within a pass. A new protocol can generate site-specific queries or independent continuations with separate usage and denominators.

- **2026-12-21. Separate a search length request from actual truncation.** Keep the existing validator for paired model prompts so invalid calls stay visible. A separate no-retry prefix comparison measures length on eligible phrases. Shared query and selection inputs count once in usage. To test a hard length cap, freeze a new tool contract and compare it with the unchanged control on fresh questions. Keep these study records untouched.

- **2026-12-21. Test two different search limits on the same fresh questions.** The clipped policy preserves the leading terms of an approved proposal. The word-field policy lets the agent choose the single word retained after a miss. Keep both in research commands. Neither changes installed search defaults. Freeze another matched control before transferring either to the workspace.
- **2026-12-21. Keep unrelated transit hits visible.** The fixed negative probe matched two psychiatric entries on CKAN even though bus ridership is absent from the catalogue. Preserve the first preflight, accept only the independently verified order for this snapshot, and remove absence from accuracy on both portals. A new snapshot requires its own reviewed probe and expected results.

- **2026-12-21. Treat source checking as experimental.** All six wrong structured choices were blocked, but 14 supported paths were also lost. The [local verification comparison](phases/cms-relevance.md) preserves separate decisions for invalid, uncertain and mismatched replies. No installed default change. Keep the current reader and revert the checkout-only tools if retiring the study.
- **2026-12-21. Separate card edits and index changes.** Compare native saves on isolated cold copies. A CKAN no-change reindex shifted four ordered lists. Keep its original comparison invalid and use the two agreeing post-save controls for a separate diagnostic. Never pool it with DKAN. To return to the original catalogue park the copies and start the verified original lab.

- **2026-12-21. Recommend searchable measure names and keep verifier defaults unchanged.** The [local replication](phases/cms-confirmation.md) repeated the discovery and supported-answer gains on both portals. Check rankings after publication and retain source verification. Gemma accepted four wrong CKAN sources on edited descriptions with the new verifier. Keep the combined check and malformed-only repair in research commands. Park the replica and revert the checkout changes to retire this experiment.
- **2026-12-21. Preserve verified first choices in research.** The [matched study](phases/cms-first-search.md) improved support without new wrong choices. Keep the stricter prompt experimental because of lost correct sources. Confirm the exploratory deterministic checks separately. Roll back by reverting the phase branch changes. The original labs and installed defaults remain unchanged.
- **2026-12-21. Retain outcome matching in research and hold the combined veto.** The [fresh comparison](phases/cms-outcomes.md) blocked eight wrong uses with outcome matching alone and preserved all supported answers. Low topic overlap rejected relevant readmission records. Keep the apparent fix exploratory pending a new matched test. Revert the checkout-only phase to retire it without changing installed policies.
- **2026-12-21. Keep targeted search in the lab.** In the [paired study](phases/cms-targeted.md) all support gains came from GPT-OSS reporting missing files. Prefer outcome plus geography as the next comparator. The overlap exception tied that simpler rule on portal totals. Keep provenance for automatic status checks separate from agent answers. To retire this study, revert its checkout-only tools, tests and documentation and preserve the private archive. No installed change or publisher action is needed.
- **2026-12-21. Preserve strict missing-file grades and keep procedure checks experimental.** The [matched comparison](phases/cms-file-procedure.md) fixed Gemma’s status label but left an invalid field citation. Global prompt changes also lost valid missing-cell answers. Prefer a separate fileless response contract for testing. To retire the study revert this branch’s checkout-only tools, tests and documentation and retain the private receipts. No installed or portal change is needed.
- **2026-12-21. Keep the compact schema experimental and reject blanket source vetoes.** The [fixed-route study](phases/cms-status-scope.md) showed fewer correct labels despite more usable answers for Gemma. A second check cost 57 supported replies. Separate the reader’s file observation from the agent’s answer in future comparisons. Reverse by retiring the checkout-only study tools, tests and docs and keeping the private archive. No installed or portal changes require rollback.
- **2026-12-21. Keep file observations separate and preserve verification defaults.** The [reader and warning study](phases/cms-notices.md) resolved 46 additional cases through local file notices. Neither model changed a flagged choice on the portal lists. A retrospective blanket acceptance of uncertain proposals would admit two wrong Broad records. Compare an evidence recheck and one bounded new search in research first. Retire this checkout-only study by reverting the phase tools, tests and docs while retaining the sealed archive. No portal or installed settings changed.
- **2026-12-21. Keep the conflict hold and additional search experimental.** The [evidence recheck](phases/cms-recheck.md) recovered the right source for every attempted new keyword on familiar rankings. A deterministic screen also admitted incompatible sources on independent synthetic examples. Retain existing defaults. Test fresh local material with negative controls before adoption. Revert the checkout-only study tools, tests and documentation to retire this experiment. Preserve the private archives. No portal changes are required.
- **2026-12-21. Preserve malformed-only repair as a research option.** The [unfamiliar catalogue](phases/unfamiliar-recovery.md) repeated Gemma’s answer gains, but forced repairs admitted incompatible records even after screening. The targeted search recovered every detected assigned conflict. It had no natural opportunity in this sample. Keep original installed defaults. Retire these checkout-only modules, tests and docs by reverting the phase commits, parking the separate local copies and preserving private receipts. No source portal rollback is necessary.
- **2026-12-22. Reject the blanket scope check and keep prompt repair experimental.** The [competing-title study](phases/coverage-transfer.md) prevented wrong uses on missing targets but lost the same two age-specific answers in every group. Test explicit conflicts separately from unfamiliar wording. Measure missing candidates before changing selection. Revert the checkout-only study tools, tests and docs to retire this comparison. Preserve private receipts and keep the copied projects parked. Installed defaults and source portals remain unchanged.
- **2026-12-22. Use the semantic check as the next local research comparator.** The [matched experiment](phases/semantic-recovery.md) stopped wrong uses on missing targets in every group and retained all supported answers. Subject fallback improved one repeated question. Defer general deployment until unfamiliar series are tested. Revert the checkout-only phase commits to retire this study. Keep the coverage copies parked and preserve both private archives. No installed behavior or source portal needs rollback.
- **2026-12-22. Keep subject fallback unchanged and investigate grouping evidence.** On [unfamiliar records](phases/unseen-transfer.md), only Gemma benefited from semantic checking, with one age-range ambiguity. All remaining unsupported numbers involved missing breakdowns. The [exploratory fallback](phases/unseen-subject.md) changed no final selection. Preserve both as local research capabilities. Revert these checkout-only tools, tests and docs to retire the experiment, park the copies and retain private receipts. No source portal or installed defaults need rollback.

- **2026-12-22. Validate answerable groups before adoption.** The [paired comparison](phases/grouping-evidence.md) preserved eight previously blocked choices and stopped 16 unsupported numbers. All gains were on a familiar panel. Keep the new rules in checkout research and count malformed value replies separately. The older 21 value statuses included six malformed replies. Retire this experiment by reverting its local research code and tests while keeping private receipts and the historical correction. No installed or source portal rollback is needed.

- **2026-12-22. Preserve strict paired citations and keep the new verifier experimental.** The [grouped transfer study](phases/group-transfer.md) recovered multi-measure sources, but Gemma submitted 16 additional replies lacking full support. The reader now uses parallel arrays to satisfy the bounded source adapter. Preserve the original and corrected receipts separately. Retire the study by reverting its checkout-only modules and documentation while retaining the private evidence. No original portal or installed settings need rollback.

- **2026-12-22. Keep field lists and diagnostic rechecks experimental.** In the [citation study](phases/citation-recovery.md) GPT-OSS lost citations on two recurring questions and Gemma gave more numbers on incomplete files. A neutral retry tied targeted support on the new questions. Test field semantics before expanding retries. Retire this study by reverting its checkout-only tools, tests and documentation, keeping the separate copies stopped and preserving the private evidence. Original portals and installed defaults remain unchanged.

- **2026-12-22. Keep column hints and the first-answer guard experimental.** The [matched column study](phases/column-study.md) improved field selection with descriptive labels. The guard blocked correct recoveries and still allowed a prior-year result. Preserve model refusals separately from host decisions and test row-level checks next. Retire this experiment by reverting the checkout-only study changes, leaving the copies parked and retaining the private receipts. No installed settings or original portal data need rollback.

- **2026-12-22. Prefer evidence checks for annual pairs in local research.** In the [row study](phases/row-evidence.md), row verification retained all 51 supported recoveries and first answers and blocked all 29 numerical submissions on incomplete inputs. Separate strict JSON decisions falsely refused 24 complete inputs. Keep constrained decisions diagnostic, expose holds separately, and challenge the narrow verifier before adoption. Roll back by retiring the checkout-only modules, tests and docs while preserving private receipts and leaving the copies parked. Original portals and installed defaults were unchanged.

- **2026-12-22. Keep reference repair experimental.** In the [citation recovery study](phases/reference-recovery.md), locked claims and strict schema improved Gemma citations on the archive only. The two fresh correct holds involved a single question. GPT-OSS had no recovery opportunity. Keep neutral rechecking and evidence verification as local controls. Separate response parsing from citation choice before another comparison. Roll back by retiring the checkout-only modules, tests and documentation while preserving the private receipts and parked copies. No installed defaults, original portal data or external sites changed.

- **2026-12-22. Close 0.11 locally and retain existing defaults.** The [verification studies](phases/verification-close.md) found no supported gains from one-fence parsing or numeric-only fields. The matched follow-up exposed order-sensitive Gemma answers and GPT-OSS refusals under one structured template. Keep these checks in the checkout lab. Show lost and gained answers separately in future work. Begin the [Observatory workflow review](phases/observatory-review.md) ahead of 0.12. Keep 0.11i deferred. The [validation record](phases/0.11-validation.md) separates local checks from release gates. To roll back, retire the new research commands and tests and restore the prior guide and plan from 3e1b3e2. Preserve the sealed archives. No portal or model configuration changed.

- **2026-12-22. Show changes for each matched attempt.** The [publisher retest](phases/publisher-retests.md) reuses the existing question, answer key, method and attempt matches. Report excluded trials separately for each run because a changed key can exclude both attempts. Keep source support separate from ordinary correctness. Retain private links in the workspace and derive report titles from a fixed list. Revert the workflow increment to return to the interface and summaries in 2967923. No saved data migration or grading rollback is needed.

- **2026-12-22. Pin each named evaluation to one finished agent test.** The [0.12a workflow](phases/named-evaluations.md) reuses its question revision, settings and baseline for every repeat. A private name appears only in the workspace. Current access, approval and model consent are checked for each launch. Keep editable configurations for other experiments. To reverse, retire active evaluations before reverting this increment to f2f96d1. Retain the underlying runs and reports.

- **2026-12-22. Apply owner limits to completed named repeats.** The [0.12b check](phases/regression-decisions.md) uses the full planned graded selection per method for coverage. Each lost attempt counts independently of gains. Insufficient coverage takes precedence, preserving visible losses. Keep thresholds per assessment and store the chosen values in each decision report. Existing grades, launches, comparisons and CI behavior remain unchanged. To reverse, revert this increment to 86e1bf6. Keep the underlying runs and report snapshots, which the previous reader can still open.

- **2026-12-22. Preserve the original decision when browsing saved checks.** The [0.13 publisher workflow](phases/0.13-validation.md) stores controlled fields with new reports and joins private evaluation names only in the workspace. Older reports open without regrading. The dashboard uses the CLI's active job ID, command groups and saved decision fields. To reverse, revert the three 0.13 commits to a95d774 in reverse order. Keep the saved reports. The older reader ignores the extra fields. No portal or model changes require rollback.

- **2026-12-23. Compare access methods on one common set of attempts.** The [0.14a comparison](phases/access-methods.md) holds every requested access method in the denominator. Previously each pair could use different questions. Keep the no-tool control and manual work separate. Only a successful tool preview sent to a later recorded turn counts as delivered. Preserve missing evidence as unknown. Use the existing file runner for MCP until the workspace can bind a local profile to a portal. To reverse, revert this increment to cebe444. No storage, grading rules, portal settings or server permissions changed.

- **2026-12-23. Keep local MCP authority on the workspace owner.** [0.14b](phases/live-mcp.md) reuses the task broker with shipped profiles and explicit per-origin registration for local DKAN HTTP and CKAN stdio. Limit launch to reviewed generated questions. Keep MCP requests separate from native API limits. CKAN runs an operator-trusted program and its internal HTTP traffic is outside the protocol counter. Continue to withhold cross-run stdio matches when private launch arguments cannot be compared. Revert this increment to 5eb9446 to remove workspace MCP launches. Preserve new recordings for the file CLI and use a separate store with the older workspace, whose reports assume two methods.

- **2026-12-23. Count direct portal requests separately from MCP messages.** The [reliability review](phases/overnight-reliability.md) found that new reports combined channels that the dashboard separates. Compute whole-run sent totals for agent runs in the workspace API. Preserve task budget charges and previously saved report lines. Keep the full test sweep as a gate because static test imports do not cover dynamic references. To reverse, revert the reporting and selection commits in reverse order back to 08acdd2. No workspace migration, portal change or model run is required.

- **2026-12-23. Preserve study-specific denominators for historical results.** The [research review](phases/historical-findings.md) separates native search, controlled catalogues, calculation tools and assigned evidence. Different tasks have different success requirements and repeated questions. Retain controlled aggregate counts in the checkout and raw records in the private archive. To reverse, remove the review, counts and index entries. Existing scores and product behavior are unchanged.

- **2026-12-23. Separate access inspection from hybrid execution.** [0.14c](phases/access-evidence.md) compares existing methods. Maintain a single intersection, label wrong versus no answer as tied correctness and keep per-attempt output local. Use `access --details` to opt in. Save the coverage header with new workspace journeys because today's preview limit cannot validate an old recording. A CKAN child can make requests outside the broker's HTTP accounting. Defer a combined route until there is a shared dataset and budget check. To reverse, revert this increment against 41a6608. Existing records require no migration.

### 23 December 2026 · Separate MCP page counts from native fetch measurements

The MCP formatter keeps whole rows and can discard some before the
message limit applies. Record counts for intact profile readings on
the exact tracked resource. Only classify values in retained rows.
Keep the profile total, partial warning and later reply distinct.
Use the same projection for the workspace and CLI. Report only call
totals. The tracking specification stays outside the file trace, so
replay can check consistency but cannot independently authenticate
the chosen column or reconstruct a cut excerpt. To reverse, stop
emitting new measurements and retain read support for existing pages.
No prompt, grant or grading changes.

### 23 December 2026 · Observe target values without adding hints

Use unique extrema of admitted tables for [0.14e](phases/grant-order.md).
Retain a match code per measured call. A complete row needs a unique ID
and the exact value. The server can omit individual fields or whole rows,
so record value-only matches separately and never reconstruct identity
from an offset. Treat private run records as sensitive. A match associated
with pagination can narrow where the answer resides. Share only aggregate
counts in reports. Keep admission, grading and prompts unchanged. To reverse,
remove the observation hook and projections together. Historical runs need
no migration. The four isolated development copies can remain unused.

### 23 December 2026 · Separate page access from grant position

Use the same two resource IDs for the count retest before adding
any new fixtures. Then compare two complete-record exchanges with
all four positions inside the full-response preview. Require the
same attempted question at every position for the primary contrast.
Count partial and unknown evidence separately. This keeps the
effect of changing denominators visible. The [study](phases/grant-boundary.md)
introduces research tools only. To reverse, revert the fixture and
analysis changes and leave the isolated copies unused. No product
migration is needed.

### 23 December 2026 · Keep next-page guidance optional

Use a client-side note only on an intact page with a confirmed total
and a checked next offset. Restrict the first version to registered
local DKAN and CKAN extrema trials. Never change tool limits, trigger
automatic reads or put the target in the instruction. Preserve earlier
approval digests when disabled. The [paired results](docs/grant-pagination.md)
show a gain beyond the boundary and a first-page loss. Count only
confirmed deliveries in the target comparison. Keep MCP row error
categories and resource matches without storing error or argument text.

To reverse the intervention, leave the option off or omit the CLI flag.
Preserve the version marker for reading existing runs. The two extra
copies per disposable site can remain unused. No external data changed.

### 23 December 2026 · Compare optional instructions and record structural refusals

Bind the running-value instruction and count descriptions to distinct
versions in dry runs, launch approvals, saved tasks, comparisons and
reports. Keep both off by default. The [experiment](docs/grant-retention.md)
found a count gain alongside repeated Gemma refusals and no overall
pagination improvement over the prior hint. Avoid silently rewriting
empty column lists or widening the grant. Show only the first fixed
argument issue for client-rejected row queries with invalid arguments.
Leaving the flags off restores the default behavior. To retire the
diagnostics, remove the optional Journey labels and retain version
readers for historical comparisons. No portal changes are required.

- **2026-12-24. Keep minimal count and controlled pages optional.**
  The reduced MCP schema rejected explicit columns locally and helped
  Gemma, while GPT-OSS used more tokens and lost two answers.
  Independent cumulative numeric requests isolate delivery and expose
  early losses even with the running reminder. Continue after a
  truncated intermediate reply without sending it to the model.
  Leave the flags off to return to the normal routes. To retire the
  experiment, remove the choices and keep the version readers.
  No portal migration or permission change is required.

- **2026-12-24. Standing review assignments and private demo.**
  The owner authorized Fable 5.2 and Opus 5.6 for review and coding.
  Codex retains integration, task assignment and verification.
  Keep non-author review for each component and the integration.
  Reassign bounded tasks or revert the role table if collaboration
  costs outweigh the findings. Keep the demo on a disposable local
  copy of recorded synthetic results. Start the normal workspace
  for regular operations. This changes no launch policy or grades.

- **2026-12-24. Observatory overview and publisher workflow (0.15b).**
  Show the newest portal check separately from pinned history. Each layer
  segment represents one recorded finding. Keep child coverage gaps
  separate and leave readiness unknown on incomplete scans with no observed
  failures. Question filters preserve selected items. Show hidden counts
  and repeat the question numbers in the plan. Changing a limit clears
  model consent. Revert the workspace assets and paired UI checks to
  faf8428 to undo the redesign. No saved-record migration is involved.

- **2026-12-24. Separate the offline briefing from the saved reports.**
  The publisher needs the selected attempt even when the server stops.
  Keep the original reports intact, add a standalone HTML briefing and
  pack the four files separately from operator materials. To reverse,
  use the original three-report archive and omit the individual preview
  example during an outage.

- **2026-12-24. Check dataset suitability from a saved scan (0.26).**
  Publishers need to know whether one resource meets all their
  requirements. Keep a bounded evidence record with the scan selection,
  use the same evaluator in both clients and disclose only aggregate
  results in saved reports. Preserve unknowns when a publisher has not
  supplied enough evidence. Never infer resource age from a catalog edit.
  To reverse, return the application to 36a2dd4 and keep the new records
  in their original workspace for use with a compatible reader. No portal
  changes, readiness score changes or migration of historical runs.

- **2026-12-24. Compare suitability on the same resources (0.26b).**
  A publisher needs to see evidence gained and evidence lost even if
  the match count stays level. Evaluate both saved scans with the same
  conditions. Match by dataset and resource IDs, allowing CKAN handle
  changes after package ID verification. Keep retest drafts in tab memory
  and omit private evidence from portable reports. Revert to b149c62 to
  remove the comparison workflow. No portal edits or data migration.
  Keep comparison reports with the newer reader.

- **2026-12-25. Save reusable publisher requirements (0.26c).**
  Store only validated conditions and a private name in an owner-only
  profile library. Bind use and deletion to a stable random ID. Changes
  make a custom copy so a saved definition cannot silently drift. Never
  infer a site selection, model permission or grade from a profile. Keep
  free labels out of the portable report. Return to 6d8b6eb to reverse
  the change. The older application ignores the private profile file.
  No scan migration or portal edits are needed.

- **2026-12-25. Pair profiles with named repeats retrospectively.** Keep
  profile values out of prompts and grades. Require a targeted scan, fixed
  question selection and matching rescan between the baseline and repeat.
  Show the planned denominator first because partial runs can otherwise
  look perfect. Roll back by removing the performance action, command,
  interface links and report title registration. Scan, profile and trial
  storage are unchanged. Existing saved summaries remain readable.

- **2026-12-25. Publish a reviewed stack from the public base.** Consolidate
  product increments in dependency order and retain original local history.
  This keeps private ancestry and local author metadata out of public Git.
  Use 0.11.0 as the development version under the existing three-integer
  package contract. Revert a public change with a follow-up PR or close
  an unmerged proposal. No tag or package upload accompanies the preview.

- **2026-12-25. Phase 0.27.** Use a self-contained synthetic DKAN exercise on the development branch (0.12.0). The published 0.11.0 remains unchanged. The demo exercises one real check and a scripted table query in memory, which keeps it usable without a checkout, portal grants or model. Keep it stateless and separate from run history. Reverse by removing the starter command, action, assets and entry links and restoring the previous empty-workspace route. Product releases, internal phase labels and private research have separate plans. Restore the historical active plan from the publication checkpoint if needed. No external release or pilot is part of this change.

- **2026-12-25. Repeat variation.** Compare one to four operator-selected no-edit repeats per named evaluation with a common subset per method. Bound the work to keep saved comparisons responsive. Treat identical records as a warning because separate scripted trials can be byte-identical. One repeat is descriptive. Keep operator choice and uncertainty explicit, with no new gate or causal label. Reverse by removing the variation operation, attached-owner registration and evaluation page link. Saved text reports remain readable.

- **2026-12-25. Controlled comparison.** Keep publisher declarations separate from measured evidence. PortalScope can validate recorded order and matched attempts but cannot verify restoration. Compare the magnitude of signed net changes against the largest observed control displacement only with two or more controls and complete distinct results. One control permits a side-by-side reading. Show churn to avoid treating offsetting gains and losses as stability. Reverse by removing the intervention action, command, role selector and capability entry. No stored run schema, regression threshold or prior report requires migration.

- **2026-12-25. Decision reports.** Keep the edited repeat's regression result separate from the all-run evidence. A publisher may have no controls. In that case show the limits and explicitly leave variation unassessed. Preserve the one-control minimum for `intervention`. The CLI requires explicit thresholds. The Observatory offers the regression form's starting values. Reports do not gate automation or recommend rollout. Reverse by removing the decision action, command and views and restoring the earlier comparison helper. Existing text snapshots remain readable. No publication or live pilot is part of this phase.

- **2026-12-25. Publisher upgrades.** Require the recorded trial writer version to match the current writer before saving or repeating a named baseline. The existing regression check requires exact versions, so a cross-version repeat would spend the request budget without producing a usable regression result. Preserve old matched results, saved text and question sets. The index exposes a derived flag only. If the pairing rule changes, update the preflight and UI together. Removing the guard requires no workspace migration.
- **2026-12-25. Observatory startup.** Increase the loopback server's pending connection queue to 32. A browser can request scripts faster than the default five pending connections can be accepted under load. Keep the connection timeout, workspace lease and permissions unchanged. Remove the override if the asset loading strategy changes and a cold-page burst still passes.

- **2026-12-26. Publisher usability.** Keep readable questions, navigation
  and role selection in the Observatory. Original wording, separate
  fields, stable run IDs and server-validated role order remain authoritative.
  A repeat number describes its current position and can change after
  deletion. Saved comparisons use their own source order. Private names
  and navigation stay out of portable reports. Reverse by reverting the
  usability commit. No workspace migration or CLI rollback is needed.

- **2026-12-26. Question references in selected runs.** Keep run numbers
  aligned with the CLI. When a subset changes the position, append the
  original number from the exact saved set in Evaluations, the trial
  matrix and Journey. Match by question ID. A missing or ambiguous source
  leaves the local label intact. Revert the display helper and its callers
  to remove the extra local read. No stored data changes.

- **2026-12-28. Plan one comparison per named evaluation.** A fixed
  sequence and limits make it possible to tell a planned result from a
  later selection. Bind the role with the launch, keep attempts and
  omissions visible and require a finished scheduled edit. Retain the
  pairwise regression rule. A partial plan cannot support a planned
  control range. The operator verifies portal state. Keep planning
  optional and local. To roll back, export any needed reports and use
  the prior version on a pre-upgrade backup. Preserve new workspaces
  separately because older writers do not protect comparison history.
- **2026-12-28. Test the released starter separately.** Stage the
  0.12.0 files and give participants a neutral task card. Time setup,
  interpretation and offline reopening separately. The proposed four
  of five target is a usability decision rule. Revise the card between
  rounds and restart the round if the instructions change.

- **2026-12-28. Upgrade continuity.** Reuse a pinned selection through
  a separate test with fresh approval. Carry forward no comparison
  evidence or permissions. Store history and declared purpose on the
  new run only. No data migration. Keep MCP identity exclusions and
  explain them before launch. For rollback, use the prior build with a
  pre-upgrade copy and retain the newer workspace separately.

- **2026-12-29. Show comparison status before the pairwise check.** A passing pair can appear beside an unfinished plan. Keep the gate unchanged and test planning separately from the released starter. Reverse by reverting the presentation and observer materials together. Saved reports remain snapshots.

- **2026-12-29.** Start with one description phrase and a manual test plan.
  A targeted scan can verify bounded text, while the publisher supplies
  the search observation. Require fresh proof that the original fit the
  adapter bound. Keep raw descriptions out of new receipts and exports.
  Reverse by removing the optional receipt bit and metadata planning
  action. Existing comparisons retain their original fingerprints.
- **2026-12-29. Compare two publisher observations in metadata-plan.**
  Keep one client action and an optional versioned response. Change one
  whole phrase and require a publisher's equivalence check and a positive
  catalogue control. A confirmed empty list can qualify only in paired
  mode. Retain the original uncertainty rule for a single observation.
  Revert by dropping the optional vocabulary input, paired screen and
  capabilities entry. No storage migration or search default changes.
- **2026-12-29. Use the existing metadata review for inert proposals.**
  Preserve the worksheet and keep the new snapshot scoped to the scan
  and target. This avoids a second copy of the description and any
  deployment endpoint. Remove the additive fields and preview together
  if the workflow needs revision. See [review](phases/proposals.md).
- **2026-12-29. Show recorded effort alongside the regression gate.**
  Individual run totals preserve setup costs without inventing a
  per-method allocation. Keep absent counters unknown and invalidate
  stale previews. Revert the additive view and preview version together
  if needed. Existing reports remain readable. See [effort](phases/effort.md).
- **2026-12-29. Keep operator-recorded discovery evidence separate.**
  Unassisted native search requires different evidence from a named
  table trial. The optional [record](phases/observation-review.md)
  uses fixed slots and private handoffs. Disable its opt-in field and
  form together to withdraw it. Existing grade history stays unchanged.

- **2026-12-30. Keep annual publication drafts offline.** Both reviewers
  favored explicit publisher evidence over inferring source completeness
  from a sample. Start with [monthly event counts](phases/annual-evidence.md).
  The arithmetic establishes neither the origin nor an agent benefit.
  Withdraw the action, capability and panel together if this scope changes.

- **2026-12-30. Carry reported annual observations without assigning a grade.**
  A summary draft does not establish that an agent could find or use it.
  Add [one optional comparison](phases/annual-observations.md) per
  question and model. Preserve missing values, both controls and a
  separate repeat. Remove the optional field and panel together to
  withdraw this feature without changing older evidence.

- **2026-12-30. Assess the latest evidence without rewriting a draft.**
  In [0.32](phases/discovery-diagnosis.md), a candidate describes a
  historical opportunity. A separate decision can withhold it when a
  control fails, evidence is missing or restored results differ. Only
  matched wording gains with stable controls merit another local test.
  Keep identifiers and proposal text out of the offline brief. To
  withdraw this behavior remove the assessment, exports, capability
  and client panels together. Stored observations require no migration.

- **2026-12-30. Keep search checks separate from model trials.**
  The [paired visibility check](phases/native-search-regression.md) uses
  a fixed eight-result window, direct identity checks and opposite pass
  orders to distinguish repeated loss from variation. An authorized
  loopback grant and separate approval cover each stage. Preserve
  interrupted attempts. Require a fresh check to retry. Keep raw phrases
  in the protected definition, display A and B, and let the fixture
  operator establish settlement independently. To withdraw the feature,
  remove the command, capability and read-only view together. Export
  required briefs before retiring private definitions. Other evaluations
  need no migration.

- **2026-12-30. Explain Discovery at the existing routing boundary.**
  [0.34](phases/search-receipts.md) records closed codes by issued call
  and preserves the existing validator, coarse refusal count and grade.
  Malformed tool envelopes cannot prove intent. Use null counts for
  missing detail, and distinguish a connection from an HTTP response.
  Save worker failures separately, outside paired scores. To withdraw,
  stop emitting new traces and remove the presentation together. Keep
  the versioned reader so previously saved runs remain accessible.

- **2026-12-30. Count exact search results in completed model writes.**
  The trial path alone conflates CKAN table events and search matches.
  Match client-issued call ordinals and rendered tool content in the
  serialized grant Discovery request. Require a completed write. Keep
  only states and ordinals in an optional versioned extension. This
  avoids storing text or treating a response as proof of model use.
  To reverse, stop emitting the extension and retain its reader for
  saved trials. Never rewrite historical digests or grades.

- **2026-12-30. Group follow-ups by the first carrying request.**
  A reply can follow several results and propose several actions.
  Count it once by platform. Show all recorded actions in order and
  distinguish earlier table ID writes, simultaneous calls and alternate
  dataset routes. Preserve missing observations and avoid interpreting
  prose. To reverse, stop emitting the optional follow-up block and
  retain its validated reader for historical comparisons.

- **2026-12-30 · Grant coverage and matched decisions.** Keep the
  existing grade. Count distinct scoped source records at the confirmed
  request boundary and verified summaries separately. Show the first
  submission, corrections and uncertain writes. Match the scheduled
  union using the same protocol and effective limits. After independent
  review, preserve excluded losses, narrow bounds for one-sided missing
  results and keep timing descriptive. A transient delay alone should
  not change a recommendation. The operator sees the precise setting
  differences. No publisher effect follows from these scripted controls.
  To reverse, retire the optional writer and review panels, keep validated
  readers for recorded versions and preserve old grade and consent paths.

- **2026-12-30 · Rebuild the publisher candidate on the roadmap merge.**
  The original commit metadata is unsuitable for this handoff. Preserve
  the candidate locally and port the screened deltas in dependency order.
  Retain the adopted workflow, intent and roadmap. See the [1A inventory](phases/consolidation.md#commit-inventory).
  To withdraw before publication, keep the branch for review and use the
  public base with a separate workspace. No release version change.
- **2026-12-30 · Protect the source of a damaged search check.**
  A failed integrity check hides the link. A damaged scan can lose its
  selection on reload. Preserve possible sources until recovery. Intact
  multi-dataset and untargeted scans remain removable. Keep backups
  private. Replace this conservative block only with a verified linkage
  mechanism. No new deletion or repair operation.
- **2026-12-30 · Separate single-measure gains from a paired test.**
  Two reported gains warrant inspection. Without the paired terminology
  control, hold the edit and ask for that evidence. Preserve the underlying
  observations and existing grade. To withdraw this route, default to a
  hold and keep the worksheet readable. Older saved reports remain snapshots.
