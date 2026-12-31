# PortalScope · AI Agent Observatory

[Roadmap](ROADMAP.md) · [Current checkpoint](PLAN.md#current-checkpoint) · [Workflow](AGENTS.md)

## Project intent

*See how AI agents use your open data. Understand where they struggle. Verify what makes a difference.*

PortalScope helps open data publishers and developers test whether an AI agent can answer a real question from their data. Follow the observable steps, check the answer against its source and repeat the task to see whether a change helped. A useful result may be a reason to leave the portal alone.

An agent or operator can run the complete workflow from the CLI. The optional Observatory lets people launch a test, follow a journey and inspect the evidence. Preserve unattended checks and stable machine outputs. Give publishers a one-page finding they can forward with the limits of the evidence and a safe way to reproduce it.

Start with a known table on DKAN or CKAN. Clearly state what the agent was given. General discovery starting with only a portal URL and a question remains a separate goal.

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
- Keep verification and evidence available in both clients. Export a finding directly from a run or comparison. Keep advice conditional. Never promise an improvement from one example.

These commitments describe the intended product. See the [cleanup plan](docs/cleanup.md) for the limits of today's implementation.

## Priority rule

Before adding a capability, name a recurring user task. Can it work on two unrelated datasets through configuration alone? Can an agent operate it from the CLI? Does it help reproduce a problem or verify a change? Why do the existing controls fall short?

Prefer the smallest change that completes that task. Preserve distinct evidence, safety and compatibility obligations. Keep a research finding even when its original command goes away.
