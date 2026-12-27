#!/usr/bin/env bash
# Layer 6 with an installed copy of the tool, against the fixture portals and their fake MCP servers.
#
#   tools/wheel_tasks_check.sh /path/to/venv/bin [NEW_DEMO_DIRECTORY]
#
# For each platform: questions are written from the portal, then asked of a scripted model in all four
# conditions, and what the run came to must be the expected table (tests/fixtures_expected/tasks-PLATFORM.json).
# The tool calls are counted at the fake server too, not only read from the tool's own record.
# No model is asked anything: this shows the plumbing.
set -euo pipefail
bin="$1"
demo="${2:-}"
if [ -n "$demo" ]; then
  mkdir -m 700 "$demo"
  demo="$(cd "$demo" && pwd)"
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'kill $(jobs -p) 2>/dev/null || true; rm -rf "$work"' EXIT
check() {  # platform profile-name
  python3 "$root/tools/fixture_portal.py" "$1" 0 mcp >"$work/$1-portal.txt" &
  portal=$!
  base=""
  for _ in $(seq 100); do
    base="$(sed -n 's#.* fixture portal at \(http://127\.0\.0\.1:[0-9]*\)/.*#\1#p' "$work/$1-portal.txt")"
    [ -n "$base" ] && break
    kill -0 "$portal" 2>/dev/null || { echo "the $1 fixture portal did not start" >&2; exit 1; }
    sleep 0.1
  done
  [ -n "$base" ] || { echo "the $1 fixture portal did not say where it is" >&2; exit 1; }
  (cd "$work" && "$bin/portalscope" questions "$base/" --allow-private --interval 0 --out "$work/$1-questions" >/dev/null)
  "$bin/python" "$root/tools/tasks_table.py" script "$work/$1-questions/questions.json" "$1" >"$work/$1-script.json"
  (cd "$work" && "$bin/portalscope" tasks "$base/" --allow-private --interval 0 \
      --questions "$work/$1-questions/questions.json" --provider scripted --model "$work/$1-script.json" \
      --mcp "$base/mcp" --profile "$2" --trace --out "$work/$1-tasks" >/dev/null)
  received="$("$bin/python" -c 'import json, sys, urllib.request; print(len(json.load(urllib.request.urlopen(sys.argv[1] + "/__calls", timeout=10))["calls"]))' "$base")"
  "$bin/python" "$root/tools/tasks_table.py" table "$work/$1-tasks/results.json" >"$work/$1-table.json"
  "$bin/python" - "$work/$1-tasks" "$work/$1-table.json" "$root/tests/fixtures_expected/tasks-$1.json" "$received" "$1" <<'PY'
import json, sys
from opendata_agent_check.results import load_schema, validate
out, got, expected, received, platform = sys.argv[1:6]
document = json.load(open(out + "/results.json"))
assert validate(document, load_schema()) == [], "results do not match the packaged schema"
got, expected = json.load(open(got)), json.load(open(expected))
if got != expected:
    different = sorted(name for name in set(got) | set(expected) if got.get(name) != expected.get(name))
    sys.exit(f"{platform}: the run is not the expected table; these differ: {', '.join(different)}")
if int(received) != expected["mcp_calls"]:
    sys.exit(f"{platform}: the server received {received} tool calls, not {expected['mcp_calls']}")
assert document["tasks"]["model"]["provider"] == "scripted" and document["mcp"]["mode"] == "tasks", document["tasks"]["model"]
assert document["platform"]["name"] == platform and document["findings"] == [] and document["sample"] is None
log = [json.loads(line) for line in open(out + "/requests.jsonl")]
assert not [entry for entry in log if entry["purpose"] == "model"], "a scripted run wrote a request to a model"
assert "a **scripted** stand-in for a model" in open(out + "/report.md").read()
PY
  # Read the complete comparison so grep cannot close the pipe while the CLI is writing.
  (cd "$work" && "$bin/portalscope" compare "$work/$1-tasks" "$work/$1-tasks" > "$1-comparison.txt")
  grep -q "Task results, correct of the question-and-attempt pairs both runs completed" "$work/$1-comparison.txt" \
    || { echo "$1: compare did not set the task run beside itself" >&2; exit 1; }
  (cd "$work" && "$bin/portalscope" check "$base/" --allow-private --interval 0 --mcp "$base/mcp" --profile "$2" --out "$1-checks" >/dev/null)
  (cd "$work" && "$bin/portalscope" observe --checks "$1-checks" --tasks "$1-tasks" --out "$1.html" >/dev/null)
  grep -q 'Content-Security-Policy' "$work/$1.html"
  grep -q 'Scripted demonstration' "$work/$1.html"
  (cd "$work" && "$bin/portalscope" trace "$1-tasks" --out "$1-static.html" >/dev/null)
  if grep -q '<script' "$work/$1-static.html"; then exit 1; fi
  (cd "$work" && "$bin/portalscope" observe --checks "$1-checks" --tasks "$1-tasks" --include-trace --out "$1-replay.html" >/dev/null)
  grep -q '"replay":{"calls":' "$work/$1-replay.html"
  if [ -n "$demo" ]; then
    cp "$work/$1-replay.html" "$demo/$1.html"
    if [ "$1" = ckan ]; then
      # The first tool returns, then the second hits the allowance before the next scripted turn.
      (cd "$work" && "$bin/portalscope" tasks "$base/" --allow-private --interval 0 \
        --questions "$1-questions/questions.json" --provider scripted --model "$1-script.json" --conditions mcp \
        --mcp "$base/mcp" --profile "$2" --mcp-max-calls 1 --trace --out limited >/dev/null)
      (cd "$work" && "$bin/portalscope" observe --tasks limited --include-trace --out "$demo/limited.html" >/dev/null)
      grep -q '"shown":false' "$demo/limited.html"
    fi
  fi
  kill "$portal" 2>/dev/null || true
  wait "$portal" 2>/dev/null || true
}
check dkan dkan_mcp_server
check ckan ckan-mcp-server
echo "layer 6: both fixture portals gave the expected tables"
