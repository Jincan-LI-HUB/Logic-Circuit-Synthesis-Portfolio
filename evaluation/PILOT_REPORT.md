# IWLS 2026 external benchmark feasibility study

**Finalize the existing portfolio.** The two released solvers can be evaluated independently under the IWLS protocol. Their verified circuits cover much of the reference depth grid, but area remains substantially above the frozen reference and the 60-second configuration delivers the same circuits as the 10-second configuration. The evidence supports closing this extension and returning to the academic revision of the Formal Report after human review.

## RQ1. Benchmark compatibility

All 100 published truth tables satisfy both solvers' dimensional limits. The inputs span 8–16 variables and 4–32 outputs. Input counts are 8 (five cases), 10 (five), 12 (nine), 13 (four), 14 (nine), 15 (four), and 16 (64). Each truth table was validated for dimensions and Boolean symbols and hashed. The deterministic truth-table-size stratification was set before performance runs. It selected ex270, ex257, ex286, ex292, ex241, ex249, ex201, ex209, ex217, ex226, ex234, and ex284. All 12 produced verified circuits in all configurations. [Benchmark profile](benchmarks/benchmark_profile.csv) · [Selection](benchmarks/pilot_selection.json)

![Benchmark compatibility and correctness coverage](analysis/figures/01_compatibility_correctness.png)

## RQ2. Functional and measurement validity

The acceptance suite passed 41 checks. Positive cases cover constants, identity, negation, AND, OR, XOR, parity, multiplexers, asymmetry, shared and repeated outputs, and seeded random functions run through both solvers. Negative cases cover wrong truth values and ordering, malformed native and AIGER forms, and separate failure classifications for crashes, solver timeouts, verification timeouts, ABC disagreement and an undecided ABC verdict. ABC's truth reader derives arity from the first output and cannot read the synthetic constant-first case at its original width. That edge case was independently verified in ABC with an explicit-port reference. Every official truth table begins with a varying output.

All eight smoke runs on ex265 and ex254 passed, including both cost profiles for both solvers at 10 seconds. Pilot synthesis produced 144 successful exits, 144 exact native checks, 144 ABC equivalence passes, and 144 verified AIG measurements. There were zero unsupported pilot cases, timeouts, crashes or verification failures. Native delay targets were met in 52/72 R10.0 runs and 72/72 Final Integration runs. R10.0's 20 misses were concentrated in ex257, ex217, ex226 and ex284. Target-missing circuits stayed eligible under the independent AIG depth criterion.

The exact native metrics agreed with the independent C++ check for each run. On fixtures they also agreed with the portfolio's separate Python checker. All binary AIGER headers preserved the raw ASCII node counts. ABC's reader removed or folded 2–202 AND nodes per pilot output. The independently computed normalized area and logic depth matched ABC in every run. ABC reading left the emitted AIG logic depth unchanged on this sample. The primary pipeline used the published CEC and statistics commands with no candidate-side synthesis passes. [Protocol](experiment_protocol.md) · [Validation](results/validation_summary.json) · [Smoke results](results/smoke_results.csv) · [Raw results](results/pilot_raw_results.csv)

## RQ3. Circuit quality and frozen-reference performance

Of 72 paired configurations, Final Integration strictly Pareto-dominated R10.0 in 36, R10.0 dominated Final Integration in 10, and 26 traded size for depth. Final Integration produced smaller AIGs in 39 configurations and shallower AIGs in 39. R10.0 produced smaller AIGs in 33 and shallower AIGs in three. The other 30 depth comparisons tied.

| Solver | Median unit-cost native area | Median unit-cost native delay | Median proxy-cost native area | Median proxy-cost native delay |
|---|---:|---:|---:|---:|
| R10.0 | 2,628 | 20 | 251,790.5 | 1,903 |
| Final Integration | 2,458.5 | 20 | 243,686.5 | 1,902.5 |

The native medians pool the three budgets within each cost profile. At each budget the proxy produced the higher mean individual-run VBS score for both solvers. Combining both profiles produced a better portfolio than either individual configuration. For Final Integration on ex270, the unit profile achieved 459 ANDs at depth 12 and the proxy achieved 543 at depth 10. [Paired metrics](results/pilot_paired_results.csv) · [Pareto points](results/pilot_pareto.csv)

![AIG area and logic depth by benchmark](analysis/figures/02_aig_area_depth.png)

The published VBS frontiers contain 244 reference depths across the 12 selected cases. The full R10.0 portfolio met 168 depth constraints (68.85%) and Final Integration met 178 (72.95%). Among feasible points, the median best-candidate area was 4.60× the frozen area for R10.0 and 7.54× for Final Integration. These medians condition on each solver's own feasible depth grid. No verified candidate improved the reference at a listed depth.

R10.0 and Final Integration missed 76 and 66 reference depths respectively, even though every benchmark had a verified output. At depth 23 on ex284, both were feasible, yet R10.0 used 18,120 ANDs and Final Integration used 28,136 against 172. Both scores rounded to zero. On ex226 at reference depth 25, the best R10.0 candidate used 41,894 ANDs at depth 22 and scored 74. The best eligible Final Integration candidate used 68,481 at depth 20 and scored 45 against a reference area of 31,417. Among the 12 cases, the full portfolio mean was higher for Final Integration on six, higher for R10.0 on four, and tied on two. These comparisons establish an area and depth gap under the external objective. They leave the contribution of individual solver modules unresolved. [Per-depth results](results/pilot_delay_points.csv) · [Case scores](results/pilot_casewise_scores.csv)

![Per-case frozen VBS scores](analysis/figures/04_casewise_vbs.png)

### Same-subset historical comparison

| Published team ID | Score | Published team ID | Score |
|---|---:|---|---:|
| nup | 91.98 | sjtu1 | 42.84 |
| nthu | 77.01 | cuhk | 40.78 |
| freiburg | 74.36 | thu | 38.76 |
| ningbo | 67.00 | sjtu2 | 23.63 |
| ntu | 63.07 | hkust | 21.71 |
| ucla | 52.00 | lix | 8.16 |

On exactly the same 12 benchmarks, the cumulative scores were **12.99 for R10.0** and **13.37 for Final Integration**. Both exceeded one of the 12 historical team subset scores. The comparison is retrospective, using the published VBS and participants' stored case scores. Historical candidate volumes and resource policies differ from this pilot's. [Pinned published scores](https://github.com/alanminko/iwls2026-ls-contest/blob/91ad493f4b7732fcbf5384c24c18baef3e07a0c2/results/scores.csv)

![Same-subset comparison with published participants](analysis/figures/05_same_subset_participants.png)

### Published-score validation

The published tables reproduce 817 of 1,200 participant-case scores to four decimal places, including a positive example for every team. There were 378 lower reconstructions. The tables list participants only at VBS depths, which can omit an incumbent that still qualifies for later scores. Five reconstructions were higher than the published scores. Targeted checks against the archived AIGs found that the table reports one extra AND at depth 15 in ex211 (174 versus 173) and ex253 (116 versus 115). Using the archived reference reproduced all five published scores. ABC confirmed that all 12 selected tables match their archived VBS area–depth points exactly. The original scoring script supplied the official Pareto and scoring functions, and independent integer arithmetic agreed at every pilot score point. [Validation record](results/validation_summary.json) · [Pinned scoring script](https://github.com/alanminko/iwls2026-ls-contest/blob/91ad493f4b7732fcbf5384c24c18baef3e07a0c2/score_iwls2026.py)

## RQ4. Budget sensitivity

Each portfolio uses both profiles and every configured budget up to the listed threshold. Allocation is equal across solvers. Actual times sum all attempted solver processes across the 12 cases.

| Solver | Requested threshold | Allocated time | Actual time | Frozen VBS score | Feasible depth points |
|---|---:|---:|---:|---:|---:|
| R10.0 | 1 s | 24 s | 3.22 s | 11.90 | 167/244 |
| R10.0 | 10 s | 264 s | 9.07 s | 12.99 | 168/244 |
| R10.0 | 60 s | 1,704 s | 14.92 s | 12.99 | 168/244 |
| Final Integration | 1 s | 24 s | 6.48 s | 13.36 | 178/244 |
| Final Integration | 10 s | 264 s | 21.42 s | 13.37 | 178/244 |
| Final Integration | 60 s | 1,704 s | 36.23 s | 13.37 | 178/244 |

R10.0 gained about 1.09 portfolio points when adding 10-second attempts. Final Integration gained about 0.0075 points. All 48 matched 10- versus 60-second runs produced byte-identical binary AIGs. The complete experiment used 51.15 seconds of serial solver time on a nominal 3,408-second allocation. Individual runs topped out at 1.12 seconds for R10.0 and 2.61 seconds for Final Integration. Observed peak RSS maxima were 53,440 KiB and 41,196 KiB, under a shared 4 GiB address-space limit. Measurements exclude input preparation and verification. Final Integration's internal optional-search cap was 3.3 seconds. The release policies and the one-repeat design limit what can be inferred about additional compute. [Summary CSV](results/pilot_summary.csv)

![Quality and runtime sensitivity](analysis/figures/03_quality_runtime.png)

## RQ5. Research decision

**No-go for further solver development as part of this portfolio.** The external evaluation is reliable and both solvers are compatible. The remaining gap combines insufficient coverage of shallow reference depths and large AIG areas when candidates are feasible. The full portfolios generally retain only one or two nondominated points per benchmark. There were no observed resource failures, and the increased nominal budget added no quality beyond 10 seconds. Closing the observed area and depth gaps would require changing how the solvers optimize, with limited evidence that additional development would serve the current portfolio objective.

Preserve the adapters, evidence and negative findings, then prioritize the planned academic revision of the original Formal Report after review. If a later research project revisits IWLS, two hypotheses merit isolated tests: direct AIG-area selection and deliberate generation at multiple AIG depth targets. The present whole-solver comparison establishes neither hypothesis.

## Environment, scope and integrity

The pilot ran serially on WSL2 Ubuntu 24.04.4 LTS, kernel 6.6.87.2, using ext4 and vCPU 0 of 24 visible logical CPUs on an Intel Core Ultra 9 275HX. WSL reported about 15.34 GiB total and 14.21 GiB available at launch. Both releases used GCC 13.3.0 and identical `-O2 -std=c++17 -pipe -DNDEBUG` flags. The evaluation used Python 3.12.3, NumPy 2.2.6, Matplotlib 3.10.8, ABC 1.01, and AIGER 1.9. Exact revisions, binary hashes and Python versions are recorded. The original Windows checkout had CRLF normalization enabled. The actual Linux solver builds came from the pinned LF Git archive. The before and after hashes of the checked-out solver files matched. [Environment](results/environment.json) · [Source hashes](results/source_integrity.json) · [Dependency manifest](dependency_manifest.json)

The baseline is `244dbcd54e5f56069a351f1df0ffc8c882ba3c4a` on `research/iwls2026-pilot`. Both solver trees, the Formal Report, the Research Trial Log and historical results retain their baseline content. The evaluation used public IWLS assets and the portfolio's existing verification source. The committed evidence includes only derived records, figures and analysis. Original run directories remain in the Linux workspace. A fresh Linux work directory independently reproduced the dependency builds, benchmark profile, selection and all 41 validation checks. The study used one repeat and synthesized 12 of the 100 cases. Timing and scores describe this host, matrix and frozen reference. [Reproduction instructions](README.md)
