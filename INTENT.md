# PortalScope · AI Agent Observatory

[Active plan](PLAN.md) · [Roadmap](ROADMAP.md) · [Development workflow](AGENTS.md)

## Project intent

PortalScope helps open data publishers see how AI agents find, interpret and use their data, identify where the process breaks down, and verify which changes make reliable answers easier and less expensive to obtain.

An agent should be able to operate PortalScope from the command line, starting with an authorized portal URL and the questions people need answered. A publisher should be able to inspect the same work in the optional Observatory, intervene, compare results and share a decision with the evidence behind it.

## Three responsibilities

- **Observatory.** Show how agents find and use open data. Trace failures to the earliest observable stage. The dashboard lets people explore the same work an agent can perform with the CLI.
- **Advisor.** Prioritize fixes by affected tasks, evidence strength, risk and effort. Say who owns each change, why it might help and how to tell if it worked.
- **Optimization agent.** Prepare reviewable drafts for metadata, documentation, schemas, configuration or implementation patches. Tie each proposal to its evidence and target. Include risks, prerequisites, verification and restoration steps. Withhold the draft when evidence cannot support one.

**Only publishers decide whether to apply, deploy or restore changes.** PortalScope never edits a publisher's site. A generated patch, a passing check and a saved report confer no permission to deploy. Keep proposals inert.

## The questions every evaluation should help answer

1. **What could an agent discover independently?** Start from a realistic request. Trace the portal’s catalogue, documentation, APIs, downloads and available tools. Identify what the agent was told in advance.
2. **What actually reached the agent?** Distinguish information a portal publishes from information the agent found, received and used. Record relevant guidance, fields, rows, pages, units, dates and limits where observable. Label unknowns.
3. **Was the result justified?** Verify the dataset, scope, calculation, claims and citations. Score factual accuracy separately from formatting. Reward necessary clarification and justified refusals. Count avoidable deferrals and unsupported answers.
4. **What did it cost?** Compare requests, transferred data, tokens, elapsed time, retries and failures where measured. Count the cost of failed attempts. Compare efficiency at comparable quality and coverage.
5. **Who can fix it?** Distinguish a publisher change from an agent instruction, model behavior, tool limitation or evaluation error. Recommend a specific reversible test. State what evidence could change the recommendation.
6. **Did the change help?** Compare the same tasks before and after a change against unchanged repeats. Show gains, losses, missing attempts and uncertainty by portal, model and method. Preserve the evidence for another operator to check.

## Product commitments

- **Agent-first operation.** Every evaluation action has a documented CLI path with discoverable capabilities, structured inputs and outputs, explicit permissions and limits, stable run references and actionable errors. No browser or dashboard service is required.
- **One evaluation record.** The CLI and Observatory share execution, evidence, scoring and permissions. People can start, monitor and inspect work, then export a readable report. Either client can pick up where the other left off.
- **Independent discovery first.** Separate what a typical agent can do unaided from what it can do with extra instructions, supplied identifiers, retries or PortalScope-provided tools. Keep publisher changes and agent changes independently measurable.
- **Evidence over scores.** A readiness finding suggests a test. A correct number can come from the wrong table. A missing search result cannot establish that data is absent. Say what was observed and leave uncertainty visible.
- **Safe, repeatable improvement.** Begin with DKAN and CKAN. Use authorized, bounded, read-only operations on real sites. Keep experiments on disposable local copies, respect privacy and keep private research separate from product releases. The publisher controls any deployment.
- **Continuous verification.** Save reusable evaluations and regression checks so publishers can see when a portal, data update or model change breaks previously successful tasks.

## Priority rule

Favor work that helps a publisher make a better decision on a real question. When evidence is weak, improve the measurement or design a test that can distinguish competing explanations. Stop repeating experiments when the result will no longer change the decision.
