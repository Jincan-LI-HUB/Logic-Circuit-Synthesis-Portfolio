"""Profile the pinned public truth tables and select the pilot before synthesis."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path

from evaluation.adapters.formats import read_truth

RULE = (
    "Sort supported benchmarks by (truth-table bits, input count, output count, benchmark ID). "
    "Split into four equal-count strata using floor(k*N/4) boundaries. Within each stratum, "
    "choose indices floor((2*j+1)*stratum_size/6) for j=0,1,2 (zero-based)."
)


def main(iwls, out):
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for index in range(200, 300):
        bench = f"ex{index}"
        path = iwls / "benchmarks/truth" / f"{bench}.truth"
        truth = read_truth(path)
        supported = 1 <= truth.n <= 20
        rows.append(dict(
            benchmark_id=bench, n_inputs=truth.n, n_outputs=truth.m,
            assignments=truth.assignments, truth_table_size=path.stat().st_size,
            truth_table_bits=truth.assignments * truth.m,
            supported=supported, unsupported_reason="" if supported else "input_count_outside_1_to_20",
            source_sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    with (out / "benchmark_profile.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    eligible = sorted((r for r in rows if r["supported"]), key=lambda r: (
        r["truth_table_bits"], r["n_inputs"], r["n_outputs"], r["benchmark_id"]))
    n = len(eligible)
    strata = []
    for k in range(4):
        group = eligible[k*n//4:(k+1)*n//4]
        if len(group) < 3:
            raise ValueError("too few eligible benchmarks")
        indices = [(2*j+1)*len(group)//6 for j in range(3)]
        strata.append(dict(population=len(group), min_bits=group[0]["truth_table_bits"],
                          max_bits=group[-1]["truth_table_bits"],
                          selected=[group[i]["benchmark_id"] for i in indices]))
    (out / "pilot_selection.json").write_text(json.dumps(dict(
        rule=RULE, random_seed=None, strata=strata, supported=n,
        pilot_ids=[b for s in strata for b in s["selected"]],
        smoke_ids=[eligible[0]["benchmark_id"], eligible[n//2]["benchmark_id"]],
    ), indent=2) + "\n")
    print("Supported", n, "of", len(rows))
    print("Input dimensions", dict(sorted(Counter(r["n_inputs"] for r in rows).items())))
    print("Output dimensions", dict(sorted(Counter(r["n_outputs"] for r in rows).items())))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("iwls", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    main(args.iwls, args.out)
