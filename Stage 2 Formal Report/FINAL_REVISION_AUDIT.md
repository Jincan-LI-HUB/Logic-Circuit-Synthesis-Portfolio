# Final academic manuscript revision audit

## Branch and deliverables

The revision is on `report/academic-revision`, created directly from `main` at `244dbcd54e5f56069a351f1df0ffc8c882ba3c4a`. The baseline PDF has 14 pages and the revised IEEEtran manuscript has 18. The title is *Resource-Constrained Multi-Output Boolean Circuit Synthesis and Optimization*, with Jincan Li and Zeyun Du as the authors. The report preserves the original contribution and AI-assistance disclosures. The research questions organize the completed work retrospectively.

[Revised PDF](main.pdf) · [Sources and reproduction](README.md) · [Changes](REVISION_CHANGELOG.md) · [Claim–evidence matrix](CLAIM_EVIDENCE_MATRIX.md)

## Literature verification

The bibliography contains twelve mandatory external publications and six internal references. All twelve external entries are substantively cited. Publication metadata was checked against publisher pages or Crossref registrations, with primary author copies used for the synthesis methods as available. The 2010 volume year is used for Marler and Arora, following online publication in 2009. The conditional DAGON reference is omitted because the paper does not develop a technology-binding comparison. The discussion distinguishes published NPN/AIG rewriting, LUT priority cuts, dynamic variable reordering and SAT/interpolation from the study's actual methods. [Literature matrix with sources](LITERATURE_MATRIX.md)

## Secondary analysis and checkpoints

- The analysis validated 400 unique records, 50 cases, two repeats and four methods. Inputs span 8–20 variables and 100–100,000 ms time limits. All 400 records are historically evaluator-accepted, on target and within the recorded runtime limit. Only the 100 Integrated Final observations have separate archived exhaustive replay.
- The standalone RSS series contains 200 successful process runs, 50 per method. The main inputs have no RAM cap and the RSS series has no repeat dimension.
- R10.0 is the geometric normalization reference. Integrated Final's repeat 1 summed, arithmetic and geometric area ratios are 0.856079, 0.877843 and 0.864550. The corresponding runtime ratios are 2.195304, 3.008125 and 2.328121. The summed delay ratio is 1.052057.
- Integrated Final falls within 1.10 times the best observed area on 47/50 cases in both repeats. The two-method area–delay crossover is 26.0707% and 26.2238% area weight. The four-method geometric weighted-sum region for Integrated Final occupies 5.6126% and 5.7351% of the simplex. J51 occupies the complementary regions. Z1 and R10.0 have empty regions for this scalarization. Both convex certificates passed.
- The illustrative aggregate delay and runtime bounds at one admit J51 and R10.0, with R10.0 selected on area. Requiring both normalized conditions per instance admits only R10.0. Its observed maximum time-limit shares were 21.95% and 23.62%. J51's were 97.92% and 96.93%.

| Solver | Repeat 1 geometric area | Delay | Runtime | Repeat 2 geometric area | Delay | Runtime |
|---|---:|---:|---:|---:|---:|---:|
| Z1 | 0.998309 | 0.999043 | 4.211904 | 0.995914 | 0.999043 | 4.112832 |
| J51 | 1.032965 | 0.948555 | 0.608234 | 1.032965 | 0.948555 | 0.631160 |
| R10.0 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| Integrated Final | 0.864550 | 1.047766 | 2.328121 | 0.865620 | 1.047766 | 2.295686 |

[Protocol](secondary_analysis/PROTOCOL.md) · [Machine-readable results](secondary_analysis/derived/analysis.json) · [Aggregation and quartiles](secondary_analysis/derived/aggregation.csv) · [Profile jumps](secondary_analysis/derived/profile_steps.csv)

## Mathematical audit

The prior propositions retain their hypotheses. The shared-area identity charges only gates outside the other selected cones. The invariant counts each live use and propagates on first and last references, and the two-switch counterexample verifies that strict coordinate moves can reject a joint improvement. Exact cut signatures are sufficient because every attainable leaf vector is included in the full cut cube. The timing lemma applies to a feasible original circuit with unchanged downstream wiring, gate delays, and arrivals at untouched sources. The proof uses topological propagation of the required-time bound. The archived `verify.py` checks the constructed cut, timing and decomposition examples, archived comparison counts and upstream decisions.

The new ratio-of-sums identity follows from baseline shares and gives a different estimand than arithmetic or geometric means of ratios. The profile checker includes ties and compares exact rational case ratios. The preference engine checks each feasible intersection of boundary lines, including lower-dimensional ties, and distinguishes an empty intersection from a region of zero area. The strict convex certificate closes the R10.0 result for all nonnegative weights, including boundary weights. It describes a hypothetical convex combination of objective vectors. The dominance tests concern only the specified observed objective spaces. The epsilon analysis does not imply feasibility under a new execution budget.

## Execution and PDF review

| Check | Observed result |
|---|---|
| `python -B build_casewise.py` and `--check` | Regenerated table formatting and verified 100 paired case rows and 400 observations. |
| `python -B verify.py` | Passed historical comparisons, original constructed examples, 100 independent replay records, upstream decisions and the appendix check. |
| `python -B secondary_analysis/analyze.py` and `check.py` | Passed the fixed design, feasibility, all numerical checkpoints, archived pairs, exact profiles, simplex geometry and negative input checks. |
| `python -B secondary_analysis/figures.py` | Produced four vector figures and the generated manuscript table rows. |
| `python -B build_phase_c_figures.py --out <scratch-directory>` | Exported all 18 historical figure variants in each supported format to scratch. |
| `latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex` | pdfLaTeX and BibTeX produced the complete 18-page manuscript. The final log contains no unresolved citations or references and no overfull boxes. Some vertically underfull diagnostics occur at float/page breaks. |
| PDF inspection | Rendered and reviewed all 18 pages with Poppler. Checked the 16 numbered figures, eight tables, four algorithms, 45 unique cross-reference labels, 18 bibliography entries and consecutive page numbers. Rebuilt and rechecked the two appendix pages after grouping them by repeat. |

Build environment was Windows, Python 3.13.5, pandas 2.2.3, NumPy 2.1.3, Matplotlib 3.10.0, TeX Live 2025, pdfTeX 1.40.28, BibTeX 0.99d and latexmk 4.87.

## Reproduction limits and preservation

The original referenced archive verifier, `Final_integration/integration/verify_evidence.py`, was invoked without its write flag. It stops on the pre-migration manifest's size check for `official/README.md`. The baseline Git blob already differs from the manifest. The same verifier also requires the original input case tree, which is absent from the portfolio. The report-local checks and rebuild use available matched records and do pass. The original matched netlists are unavailable for an all-solvers check that every serialized gate was reachable. The report uses the recorded gate-cost measurements and states this limitation explicitly.

The case set is fixed and the two repeats revisit the same inputs. The archive has no equal-internal-budget control for the comparison of complete architectures. No synthesis runs were added during the revision. Both solver packages, the Research Trial Log, the original Trial Log PDF, all original experimental data and the portfolio-level README retain their baseline Git content. The IWLS branch and its history remain separate. Publication is confined to the manuscript revision branch. Remote `main` retains the baseline.

## F5.1 targeted correction audit

The review baseline was ebb4b0520c476aaa8590d38cc810d04f78f1ee9a. The abstract now identifies 50 distinct cases with 8–20 input variables. The discussion identifies Integrated Final's consistent relative area advantage across the three principal aggregations and explains the sensitivity of the R10.0–Z1 comparison.

- The plotted weighted-area range is approximately 0.8361–1.1258 in both repeats. It includes the Z1 summed-area ratios of 1.1058342578 and 1.1055851275 with padding. All metrics in the aggregation figure use shared, data-aware limits by metric.
- Checked all four secondary-analysis figures and the retained empirical contribution, trade-off, resource and ablation plots against their axis bounds. The circuit-slack panel has padding around the zero-slack jump. The performance profiles retain their declared truncation at a factor of two.
- Recomputed and matched the identities, counts and numeric fields for all 24 aggregation, 400 paired-ratio and 811 profile-step records. Profile ratio identities and integer counts are exact. Continuous values use absolute and relative tolerances of 10^-12. Isolated missing, duplicate and stale-value fixtures were rejected for each CSV. The committed CSV bytes are unchanged.
- The casewise check and historical report verifier passed. The complete manuscript compiled to 18 pages without unresolved references or overfull boxes. A page-by-page raster comparison identified changes only on pages 1, 10, 13, 15 and 16. Those pages were inspected, including both corrected figure panels.
- The F5.1 delta consists of main.tex, main.pdf, secondary_analysis/check.py, secondary_analysis/figures.py, secondary_analysis/figures/aggregation.pdf, secondary_analysis/figures/pareto_and_slack.pdf, FINAL_REVISION_AUDIT.md and REVISION_CHANGELOG.md. The original archival verification manifest and its documented reproduction limitations are preserved.

## Complete changed-file inventory

All paths are relative to this report directory.

| Area | Files |
|---|---|
| Manuscript and references | `main.tex`, `main.pdf`, `references.bib`, `casewise.tex` |
| Report build and path repairs | `build_casewise.py`, `phase_c_data.py`, `FIGURE_REVISION_PLAN.md`, `PHASE_C_REVISION.md`, `README.md` |
| Review records | `LITERATURE_MATRIX.md`, `CLAIM_EVIDENCE_MATRIX.md`, `REVISION_CHANGELOG.md`, `FINAL_REVISION_AUDIT.md` |
| Secondary method and code | `secondary_analysis/PROTOCOL.md`, `secondary_analysis/analyze.py`, `secondary_analysis/check.py`, `secondary_analysis/figures.py`, `secondary_analysis/evaluation.tex` |
| Derived results | `secondary_analysis/derived/aggregation.csv`, `secondary_analysis/derived/analysis.json`, `secondary_analysis/derived/paired_ratios.csv`, `secondary_analysis/derived/profile_steps.csv`, `secondary_analysis/derived/tables.tex` |
| New figures | `secondary_analysis/figures/aggregation.pdf`, `secondary_analysis/figures/pareto_and_slack.pdf`, `secondary_analysis/figures/performance_profiles.pdf`, `secondary_analysis/figures/weight_simplex.pdf` |
