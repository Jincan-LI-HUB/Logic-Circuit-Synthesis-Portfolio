# Mathematical evaluation protocol

This protocol reanalyzes the two retained integration repeats. The case set, solvers and original run limits precede this retrospective analysis. The unit of comparison is a case within a repeat. The two repeats use the same 50 cases, so they are reported separately. The formal report's older CSV with the same basename belongs to a different campaign.

## Input and eligibility

Use [the integration matched case records](../../Final_integration/integration/data/matched_case_metrics.csv) for area, weighted delay, evaluator-reported runtime and case limits. Validate exactly one row for every repeat, bank, case and method, for a total of 400. Check consistent targets, time limits and assignment counts across all measurements of a case. Recover the input dimension from the power-of-two assignment count. Require positive area, delay and time. Validate PASS, target attainment, observed time no greater than the original limit and nonnegative timing slack. The analysis halts if these assumptions fail, leaving ineligible entries outside all quality comparisons. All rows in this snapshot are eligible.

Historical PASS is the official evaluator outcome. [The independent records](../../Final_integration/integration/data/matched/independent/) contain exhaustive replay of 100 Integrated Final outputs. The archived Python checker sums prices of listed gates. This equals the mathematical reachable-gate objective when the serialized network is pruned. Main finalization paths prune, but the full matched netlist collection is unavailable for a casewise reachability audit. Retain the reported area values as listed-gate measurements. Area and delay are weighted circuit proxies.

Use the separate [direct RSS records](../../Final_integration/integration/data/matched/direct_memory.csv) only to summarize process memory by solver. There is one RSS observation per solver and case, outside both evaluator repeats. The matched cases have no input RAM cap. Time-limit fraction and slack are recorded separately from the circuit metrics.

## Aggregation and profiles

For solver $s$, case $i$ and metric $m$ in one repeat, let $r_i=x_{ism}/x_{i,\mathrm{R10.0},m}$. The ratio of sums equals the mean of $r_i$ weighted by each case's share of the reference total. The arithmetic mean assigns equal weight to ratios. The geometric mean is $\exp(\operatorname{mean}(\log r_i))$, so each case receives equal weight in log space. Report these three estimands plus the median, linear inclusive quartiles and extrema. Summed time is total synthesis effort across the bank. Summed delay is a descriptive aggregate across different circuits.

With the comparison set fixed to Z1, J51, R10.0 and Integrated Final, divide each case's metric by its best observed eligible value. The Dolan–Moré profile at $\kappa$ is the number of ratios at most $\kappa$, divided by 50. Equality includes ties. A hypothetical ineligible outcome would lie beyond every finite threshold. All actual ratios are finite. Ratios and thresholds are compared as exact fractions of the recorded decimals. Store every jump and report counts at 1.00, 1.10, 1.25, 1.50 and 2.00. The figures show right-continuous steps over this range.

## Multi-objective decision analysis

A recorded vector dominates another in a named objective space if it is no greater in every component and smaller in at least one. Compute the Pareto sets separately in the space of summed area and runtime, geometric mean area and runtime, and geometric mean area, delay and runtime. The scatter diagrams show measured points. The nondominance relation is limited to the four recorded solvers.

Set $f_s=(g_A,g_D,g_T)$ after metric-level geometric aggregation and let $J_s=w^\top f_s$ for $w\ge 0$ with $\sum w=1$. For a fixed solver, substitute $w_T=1-w_A-w_D$ and intersect the simplex with the linear inequalities $J_s\le J_q$. The analysis tests intersections of boundary lines using rational arithmetic on the stored decimal representations of the computed coefficients. This gives all vertices of the closed bounded intersection, including feasible point and edge ties. Use the shoelace formula and divide by the area of the full simplex. Region area measures the size of a region in this coordinate system and provides no frequency estimate for preferences. Boundaries are located by intersection, with no grid approximation.

The area–delay results include both the Integrated Final–R10.0 slice and the all-four optimum on that edge. The full analysis repeats the region calculation with ratios of sums, arithmetic means, medians and geometric means with casewise best normalization. The last option rescales each geometric coordinate by a positive constant, preserving the Pareto set and the existence of support under any nonnegative weight. It changes the coordinate measure of weight regions. The analysis checks $0.8 f_{\mathrm{J51}}+0.2 f_{\mathrm{IF}}<f_{\mathrm{R10.0}}$ componentwise. Linearity then makes it impossible for both comparator scores to be at least R10.0's at any admissible weight. The convex combination expresses a proof, with no candidate circuit associated with it.

The illustrative epsilon-constraint rule minimizes $g_A$ with $g_D,g_T\le1$. Separately check the per-case requirement that delay and runtime are both at most R10.0's values and report the observed maximum share of each case's original time budget. All three rules concern recorded operating points. The observations came from the original limits and cannot predict coverage at new limits.

## Reproduce

From the report directory:

```bash
python -B secondary_analysis/analyze.py
python -B secondary_analysis/check.py
python -B secondary_analysis/figures.py
```

Python 3.13.5, NumPy 2.1.3 and Matplotlib 3.10.0 were used. The computations and checks use the Python standard library. The figures use Matplotlib. The results include the matched ratios, aggregation summaries, profile jumps and geometry. [The report build](../README.md) also regenerates and checks the historical tables and figures.
