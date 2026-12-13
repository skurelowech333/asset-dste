# SOW Summary

Integrated framework combining DSTE (robust initial guess generation for cislunar multi-body trajectories) with ASSET (trajectory design and optimal control, interior-point optimizer).

## Technical Objectives
1. Establish interface requirements and data structures between ASSET and DSTE.
2. Build a preliminary interface and API to streamline trajectory optimization.
3. Test and complete interface V&V, including mission constraints and objectives.
4. Document end-to-end working examples.

## Quarterly Milestones
| Months | Focus | Deliverables |
|---|---|---|
| 1-3 | Understand needs | Explore API/file data flow DSTE to ASSET; define trajectory segment data flow; determine DSTE/Java and ASSET/Python/C++ binding |
| 4-6 | Preliminary interface | Generate discontinuous trajectory arcs in DSTE; pass data to ASSET for end-to-end optimization; complete DSTE/ASSET binding |
| 7-9 | Interface V&V | Verify constraints/objectives; demo ASSET trajectory visualization in DSTE; develop trade space capabilities |
| 10-12 | Documentation | Direct lunar transit (Earth to LLO); low-energy/ballistic lunar transfer; document examples and API |

A tech interchange meeting (TIM) with EV-42 occurs at the end of each quarterly milestone.

## Key Performance Parameters
| KPP | State of Art | Target | Goal |
|---|---|---|---|
| Number of import/export steps to complete analysis | 4 | 1 | 1 |
| End-to-end analysis development time (normalized) | 1.0 | 0.5 (50% reduction) | 0.3 (70% reduction) |

## TRL
Advance end-to-end trajectory analysis software from TRL 4 to TRL 6.
