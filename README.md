# Resource-Constrained Multi-Output Boolean Circuit Synthesis and Optimization

**Jincan Li · Zeyun Du | HKUST (Guangzhou) | 2026**

A research portfolio on exact Boolean synthesis, shared-DAG optimization, bounded heuristic search, and empirical area–delay–runtime trade-offs. Implemented in C++17, with Python analysis and an IEEEtran research manuscript.

**[Read the 18-page research manuscript (PDF)](Stage%202%20Formal%20Report/main.pdf)** · [Quick start](QUICK_START.md) · [Research trial log (PDF)](Stage%202%20Formal%20Report/Research_Trial_Log/UFUG2106_Stage2_Research_Trial_Log_v3.pdf)

## Research problem

Given a complete multi-output truth table, construct an equivalent acyclic circuit using AND2, OR2 and NOT gates. Minimize weighted gate area subject to the specified circuit-delay target and synthesis resource limits. Equivalent Boolean representations can have different costs; sharing a gate across outputs also means the cost of a local change depends on the entire reachable DAG.

The study investigates three questions: how to exploit structural sharing, how to allocate finite search effort, and how to evaluate competing synthesis strategies when circuit quality and computational costs conflict.

![Research framework linking Boolean equivalence, resource-constrained search and mapped network cost](Stage%202%20Formal%20Report/figures/phase_c_framework.png)

The problem uses explicit truth tables, not compact industrial RTL. The primary matched benchmark comprises 50 distinct released course cases with 8–20 input variables and time limits of 0.1–100 seconds. Area and delay are abstract weighted gate costs rather than measured silicon characteristics.

## Two synthesis architectures

| | R10.0 — independent research freeze | Integrated Final — collaborative solver |
|---|---|---|
| Core strategy | BDD-based candidate construction, bounded four-leaf SOP/Shannon resynthesis, guarded repeated SOP | Diverse BDD and J51 mapping candidates, shared output-cone selection, inherited cut mapper, conditional timing recovery |
| Observed operating point | Lower synthesis time and greater time-budget headroom | Lower aggregate weighted area |
| Implementation | [Source](UFUG2106_Round10_0_Delivery/submission/synth.cpp) · [Delivery](UFUG2106_Round10_0_Delivery/) | [Source](Final_integration/src/synth_stage2.cpp) · [Build and provenance](Final_integration/) |

Both architectures use established Boolean representation and rewriting techniques. The manuscript develops exact marginal-area accounting, a counterexample to greedy cone selection, and the conditions under which cut replacement preserves equivalence and timing. The independent studies investigate candidate coverage, search quotas, and repeated optimization, rather than treating extra runtime as an unconditional benefit.

## Experimental evidence

The later four-solver matched experiment evaluates the same 50 cases in two repeats (400 records). The historical evaluator accepted every record and every delay target was met. Separate archived exhaustive replay verifies the 100 Integrated Final outputs.

| Solver | Repeat 1 weighted area | Repeat 1 synthesis time (s) | Repeat 2 weighted area | Repeat 2 synthesis time (s) |
|---|---:|---:|---:|---:|
| Z1 | 1,127,450 | 37.151 | 1,127,196 | 36.954 |
| J51 | 1,037,549 | 8.663 | 1,037,549 | 9.419 |
| R10.0 | 1,019,547 | 14.736 | 1,019,547 | 15.047 |
| Integrated Final | 872,813 | 32.350 | 872,919 | 32.243 |

- R10.0 reduces summed weighted area by approximately 9.6% relative to Z1 in the four-solver matched experiment. This is an aggregate result, not uniform casewise superiority.
- Integrated Final reduces summed area by approximately 14.4% relative to R10.0, with 2.14–2.20 times its summed synthesis runtime. It has smaller area on 43 of 50 cases in each repeat.
- Integrated Final achieves area within 1.10 times the best observed result among the four solvers on 47/50 cases in both repeats.

![Absolute and cumulative area contributions of Integrated Final relative to R10.0, repeat 1](Stage%202%20Formal%20Report/figures/phase_c_contributions.png)

**[Matched case data](Final_integration/integration/data/matched_case_metrics.csv)** · [Integration audit](Final_integration/integration/AUDIT.md) · [Derived analysis](Stage%202%20Formal%20Report/secondary_analysis/derived/analysis.json)

### Why a single ranking is insufficient

The retrospective analysis compares ratios of sums, arithmetic and geometric mean ratios, performance profiles, observed Pareto sets, and constrained selection.

Integrated Final's area advantage over R10.0 persists across all three principal aggregation methods. The R10.0–Z1 area comparison changes with the aggregation convention. R10.0 is nondominated in geometric mean area, delay and runtime, yet a strict convex-combination certificate proves that it cannot minimize any nonnegative linear weighted sum of those three particular normalized metrics over the four observed solvers. It is selected instead when minimizing geometric mean area subject to illustrative aggregate delay and runtime bounds equal to its own.

These decision rules are retrospective, not official scoring weights. The [evaluation protocol](Stage%202%20Formal%20Report/secondary_analysis/PROTOCOL.md) and [analysis code](Stage%202%20Formal%20Report/secondary_analysis/analyze.py) specify the definitions and allow the comparisons to be regenerated.

## Research materials and reproduction

| Resource | Purpose |
|---|---|
| [Academic manuscript](Stage%202%20Formal%20Report/main.pdf) · [LaTeX](Stage%202%20Formal%20Report/main.tex) | Mathematical models, proofs, both architectures, controlled studies and multi-objective evaluation |
| [Unified research trial log](Stage%202%20Formal%20Report/Research_Trial_Log/UFUG2106_Stage2_Research_Trial_Log_v3.pdf) | Historical research iterations, positive and negative findings, and original experiments |
| [Original trial log](trial_log_record.pdf) | Preserved early research record |
| [Quick start](QUICK_START.md) | Build the two solvers and verify an included example; rebuild the manuscript |
| [Literature matrix](Stage%202%20Formal%20Report/LITERATURE_MATRIX.md) · [Claim–evidence matrix](Stage%202%20Formal%20Report/CLAIM_EVIDENCE_MATRIX.md) | Citation roles and traceability of mathematical and empirical claims |
| [Revision audit](Stage%202%20Formal%20Report/FINAL_REVISION_AUDIT.md) · [Report build guide](Stage%202%20Formal%20Report/README.md) | Numerical checks, compilation and known reproduction limitations |

The manuscript's secondary analysis can be reproduced without new synthesis runs using the retained matched CSV records. The earlier trial log and original evidence are preserved. Original course inputs, specification and evaluator are not redistributed; full historical replay requires authorized access and the corresponding archive dependencies.

## Limitations

The benchmark is a fixed collection, and two repeats do not constitute 100 independent cases. The comparison evaluates complete solvers with different internal search allowances, not an equal-budget causal comparison. A generated case remains late at delay 28 against a feasible target of 27 ([archived residual](Final_integration/reports/stage2-timing-20261124/residual.csv)). The study establishes neither global circuit optimality nor general performance superiority; no official score or hidden-case claim is made.

## Authorship and acknowledgements

Jincan Li developed J51 and led the independent optimization research culminating in R10.0, including the cut mapper reused in the integration. Zeyun Du authored Z1 and coordinated collaborative final integration and validation, including its area and timing objectives. The manuscript preserves both authors' contributions, original source attribution, and disclosures of generative AI assistance with implementation, experiment tooling, mathematical exposition and drafting.
