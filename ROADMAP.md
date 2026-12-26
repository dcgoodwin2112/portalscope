# PortalScope roadmap

[0.11.0 pre-release](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.11.0) · [Active plan](PLAN.md) · [Release notes](CHANGELOG.md)

PortalScope helps open data publishers choose a change, test it on DKAN or
CKAN and explain the result. The CLI can operate independently. The
Observatory uses the same evidence, permissions and grading rules.

## Shipped in 0.11.0

Publishers can inspect readiness, author and verify questions, track what
reached an agent, repeat a named evaluation and export results. Suitability
profiles connect requirements to measured performance. Local MCP support
and direct and guided access offer different ways to test a dataset.

## Proposed releases

These are priorities, not dates. Internal phase numbers identify workstreams
and do not imply that a package with that version exists.

| Target | Publisher outcome | Evidence for shipping |
|---|---|---|
| **0.12 · Onboarding** | Install a wheel, try one fix, repeat the check and explain a report. | A new operator succeeds unaided with the installed example. CLI and Observatory agree. The example works without a real site or model. |
| **0.13 · Evaluation reliability** | Judge an observed change against variation on unchanged runs. | Display common attempts, losses, exclusions and insufficient evidence beside existing per-method limits. Explain why some portable CKAN MCP comparisons lack a verified runtime identity. |
| **0.14 · Publisher interventions** | Decide when a verified operation could help answer a question. | Compare paged access, guidance, calculations over pages and one-row results on fresh local data. Verify discovery, delivery and accuracy independently. Distinguish tool assistance from published changes. |
| **0.15 · Distribution** | Try and operate PortalScope from public documentation. | Test installation, example reports, platform guides and agent instructions with new users. Review package publishing separately. |
| **0.16 · Staging pilot** | A publisher evaluates one reversible change on their own staging environment. | Obtain separate approval, agree request limits, document restoration and measure usefulness and repeat variation. |

## Publisher acceptance

The 0.12.0 pre-release candidate includes onboarding and a preview of
the repeat comparisons and decision reports from the reliability target.
[Installed fixture checks](phases/publisher-integration.md) cover both.
The [independent first-use exercise](docs/first-use.md) and the remaining
questions about runtime identity are still open.

## Boundaries

Keep the core dependency-free. The product does not edit a live portal,
host findings or publicly rank sites. A passing check cannot certify an
agent answer. Keep experimental guidance optional until repeated evidence
supports changing a default. Private research, recordings and the external
pilot stay separate from product releases.
