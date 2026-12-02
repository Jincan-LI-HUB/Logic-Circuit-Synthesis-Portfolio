# Resource-Constrained Multi-Output Boolean Circuit Synthesis and Optimization

Jincan Li and Zeyun Du. The academic manuscript revises the IEEEtran report at portfolio baseline `244dbcd54e5f56069a351f1df0ffc8c882ba3c4a`. It retains the original constructions and historical evidence and adds a retrospective analysis of the integration archive's two matched repeats.

[Manuscript PDF](main.pdf) · [LaTeX source](main.tex) · [Literature matrix](LITERATURE_MATRIX.md) · [Claim–evidence matrix](CLAIM_EVIDENCE_MATRIX.md) · [Final audit](FINAL_REVISION_AUDIT.md)

## Rebuild and verify

From this report directory, use Python 3.11 or later with pandas, NumPy and Matplotlib, and a TeX Live installation containing IEEEtran, the packages loaded by `main.tex`, pdfLaTeX and BibTeX. The revision was verified on Windows with TeX Live 2025 and the Python environment versions recorded in the audit. These commands use the retained evidence and invoke no solver.

```bash
python -B build_casewise.py --check
python -B verify.py
python -B secondary_analysis/analyze.py
python -B secondary_analysis/check.py
python -B secondary_analysis/figures.py
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
```

To regenerate the casewise table, run `python -B build_casewise.py`. To rebuild the retained Phase C graphics independently, run `python -B build_phase_c_figures.py --out <scratch-directory>`. The default Phase C export also includes legacy Trial Log graphics, so use scratch output to compare them without modifying the archive. For a manual TeX build, run pdfLaTeX, BibTeX and pdfLaTeX twice more on `main`.

## Evidence and scope

The [mathematical evaluation protocol](secondary_analysis/PROTOCOL.md) specifies eligibility, aggregation, profiles, Pareto comparisons and preference analysis. The source for its matched measurements is [the integration archive](../Final_integration/integration/data/matched_case_metrics.csv). The similarly named CSV in this report's `data/` directory is a separate historical campaign. The manuscript retains both separate matched repeats and uses the direct RSS records as a separate resource description.

The commands above verified the report and reproduced its derived evidence. Reconstructing the original benchmarks and replaying saved circuits requires authorized copies of the restricted input cases, evaluator and the original archival dependencies. The protected integration verifier's raw-source manifest refers to pre-migration artifacts. Its first failing byte check on this checkout is `official/README.md`, which the portfolio migration revised before the manuscript baseline. The public checkout also lacks the original truth tables required by that verifier. The report-local `verify.py` checks the available measurements, archived replay records and constructed examples.
