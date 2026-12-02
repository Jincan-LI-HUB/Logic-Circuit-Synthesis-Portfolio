# Truth Table to Circuit — Logic Circuit Synthesis Portfolio

**HKUST (Guangzhou) · Discrete Mathematics research project**  
**Core implementation:** C++17 · **Evaluation/research tools:** Python 3, shell scripts, LaTeX

[Quick Start](QUICK_START.md) · [Final integration](Final_integration/) · [R10.0](UFUG2106_Round10_0_Delivery/) · [Formal Report (PDF)](Stage%202%20Formal%20Report/main.pdf) · [Complete Research Trial Log (PDF)](Stage%202%20Formal%20Report/Research_Trial_Log/UFUG2106_Stage2_Research_Trial_Log_v3.pdf) · [Original trial log (PDF)](trial_log_record.pdf)

## Overview

The project synthesizes a **functionally equivalent, acyclic multi-output combinational circuit** from a complete Boolean truth table. The generated netlist uses only `AND2`, `OR2`, and `NOT` gates, and must respect per-instance gate costs and synthesis resource limits. The principal circuit-quality measures are:

- **Area:** sum of the given area costs of the emitted gates;
- **Circuit delay:** longest output-path delay under the given gate-delay costs;
- **Synthesis runtime / memory:** resources used by the synthesis *program*, not by the circuit.

Functional validity (`PASS`) and satisfaction of the target delay are distinct evaluator outcomes. The project does not assume an undisclosed grading formula or claim globally minimum circuit area.

## Integrated Final

Integrated Final is the collaborative final solver. The archive pins the source to `59e3350` and preserves its provenance, build instructions, and public test records. The integration adapts J51 mapping and R10.0 cut rewriting and adds its own variable-order scheduling, shared-output selection, and timing recovery. The course submission status is unverified. [Source and build](Final_integration/) · [Integration audit and matched evaluation](Final_integration/integration/AUDIT.md)

The executable first completes a natural-order BDD mapping, then schedules BDD order screening and the imported J51 portfolio. It ranks complete shared DAGs against a one-unit internal delay reserve. When admitted, it mixes output cones, polishes cuts with the inherited SOP mapper, explores shared factors and repairs late paths. An output still late to the stated target can trigger exact cofactor reconstruction. [Integrated source](Final_integration/src/synth_stage2.cpp) · [Formal Report](Stage%202%20Formal%20Report/main.pdf)

In both matched repeats, **all four solvers passed all 50 released cases and met every delay target**. Integrated Final had at least one delay unit of slack on each public case. It reduced aggregate area by **22.6% versus Z1** and **14.4% versus R10.0**, using **2.14–2.20× R10.0's summed synthesis time**. Independent replay checked all 100 integrated netlists. The comparison measures the architecture and its search budget together. [Matched results](Final_integration/integration/data/public_summary.csv) · [Paired results](Final_integration/integration/data/matched_pairs.csv)

![Matched repeat 1 whole-system area and time, alongside timing-slack distributions](Stage%202%20Formal%20Report/figures/phase_c_systems.png)

Each of J51, R10.0 and Integrated Final used less total time and weighted area than Z1 in both matched repeats. Integrated Final used the least area, and J51 the least total time. These two metrics omit per-case margin and limit exposure. The matched case data also show that 43 of 50 cases improve in area relative to R10.0, while the three largest gains supply 60.75% of repeat 1's gross savings. In each repeat, nine cases improve both weighted area and circuit delay, twelve reduce area at equal delay, and twenty-two reduce area with higher delay. The 22 slower circuits still meet their individual delay targets.

![Absolute, cumulative and bank-level weighted-area contributions relative to R10.0](Stage%202%20Formal%20Report/figures/phase_c_contributions.png)

The upstream ZIP acceptance runs separately passed all 50 public cases and targets in each of three repeats, with total areas of 884,234, 876,694, and 876,694. The upstream freeze record lists 168/168 targets on the development banks, 55/56 on four designated validation banks, and 28/28 on two banks generated after the final ZIP freeze. The four validation banks were prospective in one snapshot and labeled development in the later extended-window snapshot. The freeze grouping preserves their upstream designation. Across the six banks, 83/84 targets were met in 72 generated networks and twelve observations of two repeated exact-delay controls. One generated case remains late at delay 28 against target 27. [Upstream public results](Final_integration/reports/stage2-timing-20261124/public-runs.csv) · [Generated case and witness](Final_integration/reports/stage2-timing-20261124/residual.csv)

## Independent Stage 2 research freeze — R10.0

R10.0 is the selected solver from Jincan Li's independent Stage 2 research. Its bounded cut mapper and repeat-SOP settings carry into Integrated Final. The original controller and controlled experiments remain documented in the independent delivery and the unified trial log. [Frozen R10.0 source](UFUG2106_Round10_0_Delivery/submission/) · [Full delivery](UFUG2106_Round10_0_Delivery/)

### Main approach

1. **Exact construction and representation diversity:** build candidate circuits through Shannon/BDD-based plans and other available Boolean forms; detect simple structures where the time/resource budget warrants a specialized path.
2. **Cost-aware mapped network:** map to permitted gates, share reusable signals with structural hashing, and recover circuit timing/area on the output-reachable DAG.
3. **Bounded four-leaf rewriting:** represent cut functions by complete truth signatures; explore SOP- and Shannon-oriented alternatives subject to pruning and resource checks.
4. **Global selection and guarded refinement:** compare completed networks rather than accepting a purely local gate-count estimate. The ordinary default employs the R8.6 `extra_sop` selection and an optional R10.0 `repeat_sop` pass, accepted only for strict whole-network area reduction while meeting the target.
5. **Final serialization:** prune unused gates and produce a topologically ordered netlist. Short-limit and RAM-guarded cases may take different source-defined paths.

For formal definitions, pseudocode, correctness assumptions, implementation details and experimental results, see [`Stage 2 Formal Report/main.pdf`](Stage%202%20Formal%20Report/main.pdf) and its [LaTeX source](Stage%202%20Formal%20Report/main.tex).

### Stage 2 development: area and delay

![Stage 2 historical area savings and delay changes across feasible research milestones](Stage%202%20Formal%20Report/Research_Trial_Log/figures/14_stage2_area_delay_trajectory.png)

*Stage 2 milestone trajectory.* The upper panel tracks weighted area saved against R7.2 on the **25 released Stage 2 cases**; the lower panel tracks the corresponding change in the sum of circuit delays. Only checkpoints with **25/25 functional PASS and delay targets met** are included (R7's incomplete 24/25 result is omitted). These archived milestone snapshots show the path of development, **not** the isolated causal effect of each feature. [Source data](Stage%202%20Formal%20Report/Research_Trial_Log/data/stage2_full_milestone_trace.csv) · [Chart-generation script](Stage%202%20Formal%20Report/Research_Trial_Log/scripts/plot_high_resolution_comparisons.py).

### Historical public-case comparison

The **first historical matched repeat** compares submitted Stage 1 (Z1) with R10.0 on the same 50 released truth tables (25 from each stage):

| Metric | Submitted Stage 1 (Z1) | Independent Stage 2 (R10.0) |
|---|---:|---:|
| Functional PASS | 50/50 | **50/50** |
| Delay target met | 50/50 | **50/50** |
| Sum of weighted gate area | 1,144,244 | **1,019,547** |
| Net area change | — | **−124,697 (−10.90%)** |

R10.0 has smaller area on 18 cases and larger area on 32; the aggregate improvement is concentrated in a subset of cases. A second paired repeat confirmed the same direction of the per-case differences, while exact runtime and area values can vary with time-bounded search. The result is a **whole-solver comparison**, not a claim that the final SOP pass alone produced the aggregate gain.

The historical casewise CSV retains both repeats. The current Formal Report appendix covers the later four-method matched experiment. [Historical casewise data](Stage%202%20Formal%20Report/data/matched_case_metrics.csv) · [Numerical checks](Stage%202%20Formal%20Report/verify.py)

![Signed area changes on all 50 released cases, comparing the submitted Stage 1 solver Z1 with Stage 2 R10.0](Stage%202%20Formal%20Report/Research_Trial_Log/figures/07_matched_area_rank_reversal.png)

*Why the aggregate result needs a casewise view.* In the **first matched repeat**, the 18 improved cases contribute **160,696 weighted area units saved**, while 32 regressions offset **35,999 units**, for a net reduction of **124,697 units**. The result is driven by the magnitude of improvements, not by winning on most cases; the plot compares **the entire submitted Z1 and R10.0 solvers**, not one isolated optimization pass. [Full matched data](Stage%202%20Formal%20Report/data/matched_case_metrics.csv) · [Related cumulative view](Stage%202%20Formal%20Report/Research_Trial_Log/figures/08_matched_cumulative_contribution.png).


## Publication and reproduction

The original course specification, benchmark inputs, and official evaluator are not redistributed due to copyright and course-material restrictions. Full benchmark replay requires authorized access to those materials; the historical experimental records remain available.

Only the two final solver packages are included; earlier versions are documented in the research log. The reports are preserved in their original edition. No official score or hidden-case claim is made.

## Acknowledgements

Jincan Li developed J51 and led the independent optimization research culminating in R10.0. Zeyun Du authored Z1 and led the final team integration, including additional scheduling and timing-recovery work. The final integrated solver is collaborative and incorporates J51 and R10.0 methods. Original source attribution and report authorship are preserved.
