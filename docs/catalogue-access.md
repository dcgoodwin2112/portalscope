# Catalogue access research commands

These checkout-only experiments replay synthetic inputs on two already
loaded local models. They do not fetch a portal, publish edits or
alter a workspace. To run a real site evaluation use the
[workspace operator guide](../src/opendata_agent_check/workspace/guide.md).
See [the study record](../phases/catalogue-qualification.md) for
interpretation, assignments and decision rules.

## Review without inference

Read the study before choosing a command. From the checkout root the
following commands print local previews. Each inspects the local application,
runtime, installed model files and loaded model status. None starts or
downloads a model. Keep local paths and CLI errors private.

```sh
export PYTHONPATH=src:.
.venv/bin/python -m tools.catalogue_qualification
.venv/bin/python -m tools.catalogue_functions
.venv/bin/python -m tools.catalogue_calibration
```

| Module | Inputs | Maximum trials / model requests |
|---|---|---|
| `catalogue_qualification` | Text, one catalogue function, assisted upfront delivery | 96 / 256 |
| `catalogue_functions` | One catalogue function, then one numbered read function | 32 / 96 |
| `catalogue_calibration` | The two-function method on invented contracts and requests | 32 / 96 |

The frozen Mac lab uses LM Studio 0.4.26+4, the selected MLX 1.16.0
NAX runtime and the original local MLX file sets for Gemma 4 E2B
and GPT-OSS 20B. Both models must already be idle with 32,768-token
contexts. The modules assume the original lab's installation paths.
Check the preview against the study record. Code, environment and
fixture changes can change the digest. The preview is a review of
the current setup. It cannot certify that a provider used particular
weights or respected sampling parameters.

## Running an approved new study

The recorded studies are closed. Repeating a module produces a separate
run. With authorization for a specific new experiment, inspect that
module's preview and add `--consent "$DIGEST" --out "$NEW_FILE"` to
the same command. Supply the current preview's `consent` value and
a fresh private JSONL path under a trusted directory. Existing outputs
cannot be overwritten. The modules are independent. Check the research
gate before any follow-up. Supplying a digest confirms the previewed
settings and does not grant permission to run another phase.

Only synthetic URLs, questions, cards, validated action history and the
selected count go to the loopback model endpoint. There are no automatic
retries. The initial JSONL line contains the plan, each trial contributes
a category and numerical measurements, and the last line is the summary.
Require a successful exit, a complete schedule, matching installation
checks, zero adapter errors and a valid footer. Keep incomplete or
excluded files for accounting and never splice results across files.

Read `entry` to separate independent catalogue requests from assisted
delivery, `exposed` for a response after supplying cards, `read` for
a valid table action, `source` for a correct selection and `supported`
for a correct, evidenced, formatted answer. Use the final `qualified`
list for either access study. In calibration, inspect `byCase` and
`advance`. A ceiling result means there is little room for title
improvements. Never treat support on these fixtures as unrestricted
API discovery or a production performance estimate.
