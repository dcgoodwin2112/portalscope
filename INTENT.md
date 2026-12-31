# PortalScope · AI Agent Observatory

[Roadmap](ROADMAP.md) · [Current checkpoint](PLAN.md#current-checkpoint) · [Workflow](AGENTS.md)

## Project intent

PortalScope helps open data publishers and developers **follow one question from the agent's starting information to its answer**. See which requests ran, what the portal returned, what evidence was available and where the record ends. Repeat the test to see whether a change helped.

An agent can do this from the CLI without a browser. A person can use the optional Observatory to launch a run, inspect a step, replay the journey and compare attempts. Both clients should tell the same story from the same evidence. A short, privacy-safe export lets someone else reproduce a problem. A scheduled check should still work for someone who never opens the Observatory.

## What a journey must tell us

1. **What was supplied?** Identify the question, starting point, actor, access method, instructions and limits. A known table, supplied shortlist or connected tool changes what we can claim about discovery.
2. **What happened?** Separate setup reads, scripted probes, agent calls and evaluator checks. Distinguish a client refusal, an attempted request, an empty response and a failure. Preserve order, retries, missing steps and cost.
3. **What evidence was available?** Distinguish reported totals, returned rows, retained previews and content written into a subsequent request. A successful write cannot establish model receipt, understanding or use. Leave unknowns visible. Never invent reasoning.
4. **Was the answer supported?** Check source, scope, method, evidence and factual accuracy separately from formatting. A justified decline, an unsupported answer and a missing reply mean different things.
5. **What should we repeat?** Identify an observable gap and a bounded next check. Compare like attempts, unchanged repeats, losses and cost. A single difference cannot establish causality.

For example, a first-page script receives 10 rows and a reported total of 137. It can quote the total. It cannot establish a distinct count from the sample alone. If it stops there by design, the record says nothing about whether the portal allows another page.

## Product boundaries

- Start with DKAN and CKAN. Ordinary datasets must work through questions, input configuration and shared capabilities. No subject-specific command, prompt branch, field alias or result screen belongs in the default runtime.
- Preserve the findings from research. Keep the smallest portable test that demonstrates each reusable lesson. Keep experimental runners, private records and presentation stories outside the shipped product.
- Keep a dependency-free core, explicit authority, bounded read-only access, redaction and private storage. Use disposable copies for interventions. Publishers alone decide whether to deploy or restore a change.
- Use recommendations only when the evidence supports them. A report is an export from a run. Ranked advice, proposed edits and presentation design are secondary to accurate observation and reproducibility.

These commitments describe the intended product. See the [cleanup plan](docs/cleanup.md) for the limits of today's implementation.

## Priority rule

First remove work that distracts from a trustworthy journey. Before adding anything, name the recurring user task, show why existing controls are insufficient, and specify what can be simplified or removed. A finding can survive the experiment that produced it.
