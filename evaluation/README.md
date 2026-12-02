# IWLS 2026 external feasibility study

[Protocol](experiment_protocol.md) · [Pilot report](PILOT_REPORT.md) · [Dependency manifest](dependency_manifest.json)

The pilot evaluates the public R10.0 and Final Integration release programs on a fixed 12-case subset. It preserves upstream licenses in the dependency checkouts and records only derived data, scripts and figures in this repository. The upstream truth tables, Pareto and score tables, tools and notices remain available from their pinned public repositories. [IWLS repository](https://github.com/alanminko/iwls2026-ls-contest/tree/91ad493f4b7732fcbf5384c24c18baef3e07a0c2) · [ABC reader](https://github.com/berkeley-abc/abc/blob/4669be7aff551411bb05fe724389300818625205/src/base/io/ioReadAiger.c) · [AIGER implementation](https://github.com/arminbiere/aiger/blob/039ec1a2cc37d3093ac35c4b6df65336b346f409/aiger.c)

## Reproduce

In a Linux or WSL shell at the portfolio repository root, with Git, Make, GCC, Python 3.12 and its venv module installed, use a fresh work directory on Linux storage. CPU 0 must be present in the shell's Linux affinity mask. Run on an idle machine. The wall-clock heuristic can produce different valid circuits on a new run.

```bash
work="$HOME/iwls2026-reproduction"
python3 -m evaluation.setup.setup "$work"
py="$work/venv/bin/python"
"$py" -m evaluation.benchmarks.profile "$work/deps/iwls" evaluation/benchmarks
"$py" -m evaluation.tests.validate "$work"
"$py" -m evaluation.runner.pilot "$work" smoke "$work/smoke.csv"
"$py" -m evaluation.setup.environment "$work"
"$py" -m evaluation.runner.pilot "$work" pilot "$work/pilot_raw_results.csv"
"$py" -m evaluation.analysis.analyze "$work" "$work/pilot_raw_results.csv" evaluation
```

The pilot checks the validation and smoke records before execution. Reissue the same pilot command to resume. Each completed attempt has a JSON record. An interrupted attempt uses a new directory on resume. Keep the original work directory to inspect exact circuits and logs. The raw CSV's `diagnostics_dir` is relative to that directory.

To recheck one retained circuit, enter its diagnostics directory in the Linux shell.

```bash
"$work/bin/verify" input.native candidate.net
"$work/deps/aiger/aigtoaig" candidate.aag candidate.aig
"$work/deps/abc/abc" -s -c 'read_truth -xf source.truth; st; &get; &cec -t candidate.aig'
"$work/deps/abc/abc" -s -c 'read_aiger candidate.aig; print_stats'
```

The ABC commands follow the published contest scorer. [IWLS script](https://github.com/alanminko/iwls2026-ls-contest/blob/91ad493f4b7732fcbf5384c24c18baef3e07a0c2/score_iwls2026.py)
