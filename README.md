# PortalScope

**AI Agent Observatory for DKAN and CKAN**

Can an agent answer a question from your portal? PortalScope checks what the
portal exposes, records what happened during a test and compares answers
after a change. You can do the whole job from a terminal. Open the optional
Observatory to inspect a run with a colleague.

A portal can report **137 rows** while the first response contains only
**10**. That can support a row count. It cannot establish how many distinct
values occur in the table. Check which rows reached the next request before
attributing a mistake to the portal or the agent.

[Operator guide](src/opendata_agent_check/workspace/guide.md) ·
[Agent quick start](docs/agent-operations.md) ·
[Experimental findings](docs/experiment-findings.md) ·
[Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)

## Install

Use Python 3.11 or later on macOS or Linux. From a source checkout, start
in a fresh environment. The core uses the standard library.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
portalscope --version
portalscope workspace --help
```

The [0.13.0 preview wheel](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.13.0)
predates this cleanup. Follow its [versioned instructions](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/README.md)
for that release. See [changes to supported commands](docs/reference.md#changes-to-supported-commands)
before upgrading scripts or opening an existing workspace.
Avoid installing the legacy distribution alongside PortalScope. The
`opendata-agent-check` command remains available for existing scripts.

## Run from a terminal or an agent session

Run `portalscope workspace example` to check the installation offline.
Look for `data.plan.format` equal to `portalscope/study/1` and three steps
for a scan, question generation and scripted trials. This prints a template
without opening a workspace, contacting a site or running a model.

For a complete local rehearsal, start a disposable fixture in the checkout.
Use `ckan` instead of `dkan` to try the other platform.

```sh
.venv/bin/python tools/fixture_portal.py dkan 8765
```

In another terminal at the checkout, give the workspace access only to that
fixture. This example creates a private directory for the study and results.

```sh
. .venv/bin/activate
umask 077
WORKSPACE=$(mktemp -d "$HOME/portalscope.XXXXXXXX") || exit 1
SITE=http://127.0.0.1:8765
portal_work() { portalscope workspace --workspace "$WORKSPACE" --local "$SITE" "$@"; }
portal_work capabilities
portal_work example --out "$WORKSPACE/study.json"
portal_work plan "$WORKSPACE/study.json" --target "$SITE"
```

Review the proposed target, request limits and recipients. For this
scripted exercise there should be no model recipients. Set `APPROVAL` to
the preview's `data.approval` only after checking the plan.

```sh
portal_work run "$WORKSPACE/study.json" --target "$SITE" --approve "$APPROVAL" --jsonl
```

Read the last JSON event. Check `ok` and the final state before continuing.
A finished scan can still have incomplete coverage. Look for skipped items
and refusals before treating a check as comprehensive.
The study scans, generates questions and runs a scripted probe. If the scan
is blocked, resolve access first. A script checks the workflow. For an
actual agent evaluation, [select a model and review exactly what data
it will receive](docs/reference.md#live-agent-tests).

Set `RUN_ID` to the finished trial ID from `data.steps`. Inspect the
question, chosen source, calls, responses and grades. Some older recordings
lack call details. Missing evidence cannot establish that a call never happened.

```sh
portal_work show "$RUN_ID"
portal_work report "$RUN_ID" --format html --out "$WORKSPACE/finding.html"
```

For a real site, use only an approved target and the required grants.
A trial can send records, instructions and schemas to a model. Review
permissions for that transfer separately from permission to read a portal.
Follow the [operator guide](src/opendata_agent_check/workspace/guide.md)
or run `portalscope workspace guide`. The [agent quick start](docs/agent-operations.md)
also covers Codex and Claude Code skills, standalone files and hosted providers.

## Try the Observatory

```sh
portalscope serve --workspace "$WORKSPACE" --local "$SITE"
```

Open the printed loopback URL and enter the private one-time code from
that terminal.

- **Runs** lists checks, question sets and tests. Find the trial ID from
  the terminal. Select **Inspect** for its results or **New agent test**
  to prepare another test.
- **Journey** lets you choose a recorded attempt. Read the question,
  follow each call and check the result. Missing steps stay unknown.
- **Compare** pairs saved runs. Open **Evaluations** for planned repeats.

On a result or comparison, select **Generate report** to preview, save or
download it. Find saved copies under **Runs → Saved reports**.
Stop the server and fixture with Control-C.

For simultaneous use, start the server with `--attach-cli` and use
`--attach` on supported workspace commands. Other processes under your
account can then operate the workspace. Enable it only on a trusted account.

![Reading evidence for the missing API link on the DKAN fixture](docs/images/readiness.png)

## From a finding to a decision

1. Check the source and verify the questions. A test with a supplied table
   addresses a different question from independent discovery.
2. Save the finished trial as a [named evaluation](src/opendata_agent_check/workspace/guide.md#named-evaluations).
   Repeat it unchanged to estimate variation. Keep the same model, questions,
   permissions and budget.
3. Have the publisher make one approved change on a disposable copy. Repeat,
   then [compare matched results](src/opendata_agent_check/workspace/guide.md#compare-a-portal-change).
   Include lost answers, missing attempts and cost. A better readiness check
   alone does not demonstrate better answers.
4. Share a reviewed finding. Keep workspace files, model inputs, logs and
   raw evidence private. Publishers control deployment.

PortalScope reads `robots.txt` first and respects refusals, request budgets
and origin limits. The scan uses the `opendata-agent-check` user agent. A
blocked path describes this client and target. Never bypass site policies.

### Upgrading an existing workspace

Finish the series, stop the server and back up the entire private workspace,
including hidden files. Rehearse with a copy. Never open an upgraded store
in an older version. For a new version, [prepare a fresh baseline](src/opendata_agent_check/workspace/guide.md#continue-after-a-portalscope-upgrade).
Historical pairs and reports keep their original meaning. Tests that used
[retired options](docs/reference.md#changes-to-supported-commands) are
available for inspection only. Start an independent test with current settings.

## Documentation

- [Check definitions](docs/checks.md), [command reference and safety limits](docs/reference.md#what-the-tool-will-and-will-not-do),
  [task testing](docs/tasks.md) and [MCP profiles](docs/profiles.md)
- [Local DKAN](docs/local-dkan.md), [local CKAN](docs/local-ckan.md),
  [verification procedure](docs/validation.md) and [tested installations](docs/evidence.md)
- [Study findings](docs/experiment-findings.md) and [compatibility plans](docs/cleanup.md#compatibility-policy)
- [Project intent](INTENT.md), [current work](PLAN.md) and [decisions](DECISIONS.md)

## Historical walkthroughs

The [0.13.0 walkthroughs](https://github.com/dcgoodwin2112/portalscope/blob/9f66f2ce285558450974a6fe9510a6e9af73aaa4/README.md#present-a-saved-run-offline) preserve the specialized examples.

## Develop

Follow [AGENTS.md](AGENTS.md). Tests use loopback fixtures and OpenSSL.
For optional schema validation install `python -m pip install ".[validate]"`.

```sh
python -m unittest discover -s tests -t .
python tools/mutation_check.py
```

## Licence

GPL-2.0-or-later. See [LICENSE](LICENSE).
