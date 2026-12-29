# PortalScope roadmap

[0.12.0 pre-release](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.12.0) · [Active plan](PLAN.md) · [Release notes](CHANGELOG.md)

PortalScope helps open data publishers choose a change, test it on DKAN or
CKAN and explain the result. The CLI can operate independently. The
Observatory uses the same evidence, permissions and grading rules.

## Shipped in 0.12.0

The [published preview](https://github.com/dcgoodwin2112/portalscope/releases/tag/v0.12.0)
includes the offline starter, named repeat comparisons, controlled comparisons
and portable decision reports. The CLI and Observatory use the same evidence.
The [installed checks](phases/publisher-integration.md) used scripted answers.
They do not establish unaided first use or better live model performance.

## Next decisions

These are priorities, not dates. See the [active plan](PLAN.md) for phase IDs.

| Target | Publisher outcome | Evidence for moving on |
|---|---|---|
| **0.13 · A trustworthy workflow** | Try the installed example, plan one change and [start a fresh series after upgrading](phases/publisher-continuity.md). | [First-use observations](docs/first-use.md), [separate development exercise](docs/publisher-development.md), recorded roles, failed and extra runs visible, gate unchanged, historical reports readable. |
| **0.14 · One intervention** | Decide when a verified operation helps. | Compare paged access, guidance, calculations across pages and one-row results on fresh local DKAN and CKAN data. Separate discovery, delivery and accuracy. Keep negative and inconclusive outcomes. |
| **0.15 · Distribution** | Start from public docs with sample reports, platform guides and agent instructions. | Test instructions with new users. Prepare docs alongside earlier work. Review package publishing separately. |
| **0.16 · Staging pilot** | Evaluate one reversible change in a publisher's staging environment. | Separate approval, request limits, restoration and a recorded keep, revert or inconclusive decision. |

Later candidates include scheduled regression checks, CI integration and
prioritizing fixes by observed evidence. Keep private model research independent.

## Boundaries

Keep the core dependency-free. The product does not edit a live portal,
host findings or publicly rank sites. A passing check cannot certify an
agent answer. Keep experimental guidance optional until repeated evidence
supports changing a default. Private research, recordings and the external
pilot stay separate from product releases.
