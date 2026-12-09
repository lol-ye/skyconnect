# 12. Staffing and budget

<a id="Section12"></a>

*Draft by Amey Malhotra, 2026-12-03. Assignment brief: Part 11, p. 7. Basis: the 1,130-hour [backlog](10-product-backlog.md), four-sprint [timeline](11-sprint-plan-timeline.md) and assumptions in [PROJECT_PLAN.md](../../PROJECT_PLAN.md).*

The estimated cost of delivering the proposed local prototype is **$147,380**. The model assumes three part-time developers and one part-time tester across four three-week sprints. The assignment fixes both rates at **$100/hour** and overhead at **30% of labor**. These are planning estimates, not actual wages, student time sheets, expenditure or vendor quotes. The professional staffing model is distinct from the three-student ownership arrangement.

## Staffing and labor by sprint

Hours per person are hours across the whole three-week sprint. Aggregate hours multiply that figure by the number of people. All work in section 10, including design, documentation and rehearsal, is included in the developer/tester allocation rather than added again.

| Sprint | Developers | Hours per developer | Total developer h | Testers | Hours per tester | Total tester h | Labor cost |
|---|---:|---:|---:|---:|---:|---:|---:|
| 1 Foundation | 3 | 70 | 210 | 1 | 20 | 20 | $23,000 |
| 2 Core development | 3 | 80 | 240 | 1 | 60 | 60 | $30,000 |
| 3 Integration | 3 | 80 | 240 | 1 | 80 | 80 | $32,000 |
| 4 Verification and delivery | 3 | 50 | 150 | 1 | 130 | 130 | $28,000 |
| **Total hours / cost** | | | **840** | | | **290** | **$113,000** |

For example, Sprint 2 costs `(3 × 80 + 1 × 60) × $100 = $30,000`. Developer demand ranges from approximately 16.7 to 26.7 hours per person per week. The tester’s allocation rises from approximately 6.7 hours per week in Sprint 1 to 43.3 in Sprint 4. The last sprint therefore assumes a short peak above a 40-hour week; if that capacity is unavailable, testing hours must move earlier or be shared without changing the budgeted total.

Total labor is `(840 + 290) × $100 = $113,000`. Overhead is `0.30 × $113,000 = $33,900`.

## Other cost assumptions

The inherited software allowance is **$480**, calculated as four people × two tool subscriptions × $20 per month × three months. The $20 figure is a hypothetical blended allowance, not a verified current subscription price. No purchase is proposed; the team must confirm the actual tools and educational access before treating this as an expenditure forecast. Both subscriptions are assumed available to each planned staff member for the whole period.

| Resource | Estimated cost | Assumption |
|---|---:|---|
| AI-development tools / software licenses | $480 | Planning allowance described above; no extra commercial licenses assumed |
| Design and diagram tools | $0 | Use existing free/educational access and editable Mermaid diagrams |
| Database/cloud services | $0 | Local SQLite and local execution; no paid hosting |
| Testing tools | $0 | pytest and Flask test client; no paid test service |
| Hardware | $0 | Existing computers; no new equipment |

## Budget summary

| Cost category | Estimated cost |
|---|---:|
| Development: 840 h × $100 | $84,000 |
| Testing: 290 h × $100 | $29,000 |
| 30% management/overhead on $113,000 labor | $33,900 |
| Software/AI tools, including design/testing licenses | $480 |
| Cloud/test services | $0 |
| Hardware | $0 |
| **Total estimated budget** | **$147,380** |

The budget includes the prototype workflows, security, integration, tests, portfolio and demonstration. It excludes production reservation/aircraft integrations, payments, multi-zone availability, hardware procurement and airline-wide deployment. It is not comparable in scope to the charter’s $3.8 million production initiative. The $15,600 student-hours alternative in the original plan is not combined with this model. The team still needs to confirm this budget basis and the tool allowance; the draft consistently uses the $147,380 model across sections 10–12.
