# Quick Start — Logic Circuit Synthesis Portfolio

**Integrated Final** is the collaborative solver; **R10.0** is the independent research freeze. Use Linux or WSL2 with Git, a C++17 GCC toolchain, GNU Make, Python 3 and NumPy. The course evaluator is a Linux x86-64 executable. The original course specification, benchmark inputs, and official evaluator are not redistributed due to copyright and course-material restrictions. Full benchmark replay requires authorized access to those materials; the historical experimental records remain available. Clone on the Linux filesystem when using WSL.

## 1. Clone, build and verify Integrated Final

```bash
git clone --branch main --config core.autocrlf=false \
  https://github.com/Jincan-LI-HUB/Logic-Circuit-Synthesis-Portfolio.git
cd Logic-Circuit-Synthesis-Portfolio

team="$PWD/Final_integration"
out=$(mktemp -d)
make -C "$team" stage2
"$team/build/synth_stage2" Final_integration/examples/shared_outputs.txt "$out/case_001.net"
python3 "$team/tools/check_circuit.py" Final_integration/examples/shared_outputs.txt "$out/case_001.net"
```

The checker reports exact truth-table equivalence, area, circuit delay and target attainment. Expect `"valid": true` and `"target_met": true` for this input. The clone option avoids line-ending conversion. This example uses the included self-authored fixture and does not require the original course assets.

## 2. Evaluate both released banks (requires separately authorized course assets)

Continue from the repository root in the same shell only if you have authorized copies of the original evaluator and data.

```bash
install -m755 evaluator "$out/evaluator"
for bank in stage1 stage2; do
  "$out/evaluator" "$team/build/synth_stage2" "$PWD/data/$bank" \
    --report "$out/$bank.csv" --save-outputs "$out/$bank-netlists"
  python3 "$team/tools/verify_all.py" "$PWD/data/$bank" "$out/$bank-netlists" \
    "$out/$bank.csv" "$out/$bank-independent.json"
done
printf 'Reports and netlists are in %s\n' "$out"
```

Each bank contains 25 inputs. The evaluator CSV records functional status, whether the delay target was met, weighted area, circuit delay and synthesis runtime. The independent replay checks the emitted netlists against every assignment and reconciles the circuit metrics. Run the two commands for each bank together, since the replay needs that bank's CSV and saved netlists. Use an authorized copy of the original evaluator for the flags above. The archive records the source ZIP build and the four-method matched experiment. [Solver guide](Final_integration/README.md) · [Integration audit](Final_integration/integration/AUDIT.md)

## Historical solver workflows

### R10.0 independent Stage 2 freeze

```bash
make -C UFUG2106_Round10_0_Delivery -j2 build/submission_synth build/verify_exhaustive
history=$(mktemp -d)
UFUG2106_Round10_0_Delivery/build/submission_synth \
  Final_integration/examples/shared_outputs.txt "$history/r100_case_001.net"
UFUG2106_Round10_0_Delivery/build/verify_exhaustive \
  Final_integration/examples/shared_outputs.txt "$history/r100_case_001.net"
```

To run the course evaluator against this freeze, use the absolute path to `UFUG2106_Round10_0_Delivery/build/submission_synth` as its program argument. Keep the output directory separate from the Integrated Final run. The historical [R10.0 runner](UFUG2106_Round10_0_Delivery/run_round100.sh) supports `--local-only`, `--quick` and the full controlled experiment. The full default runs 600 policy-case evaluations.

## Rebuild the academic manuscript from retained evidence

The revised 18-page manuscript and secondary evaluation can be regenerated without invoking a solver or accessing the restricted benchmark inputs. Use Python 3.11 or later with NumPy, pandas and Matplotlib, and TeX Live with IEEEtran, pdfLaTeX, BibTeX, latexmk and the packages listed in the manuscript.

From the repository root:

```bash
cd "Stage 2 Formal Report"
python3 -B build_casewise.py --check
python3 -B verify.py
python3 -B secondary_analysis/analyze.py
python3 -B secondary_analysis/check.py
python3 -B secondary_analysis/figures.py
latexmk -pdf -interaction=nonstopmode -halt-on-error -file-line-error main.tex
```

To regenerate the original casewise table, use `python3 -B build_casewise.py`. To regenerate the retained historical figures, use `python3 -B build_phase_c_figures.py --out <scratch-directory>` (replace the placeholder with an actual directory). Use scratch output so the preserved Trial Log graphics are not overwritten. Without latexmk, run pdfLaTeX, BibTeX and pdfLaTeX twice more on `main`.

- [Academic manuscript PDF](Stage%202%20Formal%20Report/main.pdf) and [report build guide](Stage%202%20Formal%20Report/README.md)
- [Secondary-analysis protocol](Stage%202%20Formal%20Report/secondary_analysis/PROTOCOL.md) and [revision audit](Stage%202%20Formal%20Report/FINAL_REVISION_AUDIT.md)
- [Unified Research Trial Log PDF](Stage%202%20Formal%20Report/Research_Trial_Log/UFUG2106_Stage2_Research_Trial_Log_v3.pdf) and [historical reassembly guide](Stage%202%20Formal%20Report/Research_Trial_Log/README.md)
- [Original trial log](trial_log_record.pdf)

## Historical reproduction limits

The Trial Log and original solver evidence remain unchanged. Some historical checks and regeneration commands require the pre-migration archive, including original paths and restricted course assets. In particular, `Final_integration/integration/verify_evidence.py` references a pre-migration manifest and cannot fully pass in this public checkout: the migrated `official/README.md` differs from the original manifest, and the restricted truth tables are absent. Do not change the historical manifest to bypass these checks.

The report-local commands above were validated during the academic revision. They reproduce the retained-data analysis and manuscript, not the original solver runs. Time-bounded search may produce different circuits on fresh runs. Course submission status, official scores and hidden-case performance remain unverified.

[Repository overview](README.md)
