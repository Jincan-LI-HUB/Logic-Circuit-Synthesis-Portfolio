"""Run the fixed smoke or pilot matrix serially and resume from completed records."""
import argparse
from collections import Counter
import csv
import fcntl
import hashlib
import json
from pathlib import Path
import tempfile

from evaluation.adapters.formats import read_truth, relaxed_target
from evaluation.runner.pipeline import execute
from evaluation.setup.setup import MANIFEST, EVAL, source_hashes

RESULT_FIELDS = [
    "benchmark_id", "solver", "profile", "repeat", "status", "n_inputs", "n_outputs",
    "budget_s", "timeout_s", "native_memory_kib", "external_address_space_kib",
    "native_target", "synthesis_wall_s", "peak_rss_kib", "exit_code",
    "native_gate_count", "native_area", "native_delay", "native_target_met", "native_equivalence",
    "ascii_aig_ands", "ascii_aig_depth", "aig_ands", "aig_depth", "abc_equivalence",
    "aig_sha256", "diagnostic", "diagnostics_dir",
]


def atomic_write(path, content):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False, newline="") as file:
        file.write(content)
        staging = Path(file.name)
    staging.replace(path)


def write_csv(path, rows, fields):
    import io

    sink = io.StringIO(newline="")
    writer = csv.DictWriter(sink, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    atomic_write(path, sink.getvalue())


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def fingerprint(work, config, selection):
    targets = [work / "bin" / s for s in (*config["solvers"], "verify")]
    targets.extend([work / "deps/abc/abc", work / "deps/aiger/aigtoaig"])
    targets.extend(sorted((EVAL / "runner").glob("*.py")))
    targets.extend(sorted((EVAL / "adapters").glob("*.py")))
    return {
        "config": config, "selection": selection, "source_commit": MANIFEST["source_commit"],
        "file_sha256": {str(path.relative_to(work if path.is_relative_to(work) else EVAL)):
                        hashlib.sha256(path.read_bytes()).hexdigest() for path in targets},
    }


def main(work, mode, out):
    config = json.loads((EVAL / "configs/pilot_config.json").read_text())
    selection = json.loads((EVAL / "benchmarks/pilot_selection.json").read_text())
    scores = {r["benchmark_id"]: r for r in read_csv(EVAL / "benchmarks/benchmark_profile.csv")}
    if mode == "pilot":
        validation = json.loads((work / "validation.json").read_text())
        if validation.get("status") != "passed" or validation["identity"] != fingerprint(work, config, selection):
            raise ValueError("current evaluation has no matching acceptance record")
        smoke = read_csv(work / "smoke.csv")
        expected = {(bench, profile, solver) for bench in selection["smoke_ids"]
                    for profile in config["costs"] for solver in config["solvers"]}
        if len(smoke) != len(expected) or {
            (r["benchmark_id"], r["profile"], r["solver"]) for r in smoke
            if r["status"] == "verified"
        } != expected:
            raise ValueError("smoke test has not passed")
    truth_dir = work / "deps/iwls/benchmarks/truth"
    ledger = work / mode
    ledger.mkdir(exist_ok=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    with (work / "runner.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        identity_path = ledger / "identity.json"
        identity = fingerprint(work, config, selection)
        if identity_path.exists() and json.loads(identity_path.read_text()) != identity:
            raise ValueError(f"evaluation inputs changed since {mode} began")
        atomic_write(identity_path, json.dumps(identity, indent=2))
        rows = []
        before = json.loads((work / "source_hashes_before.json").read_text())
        if source_hashes() != before:
            raise ValueError("solver source hashes differ from the setup snapshot")
        ids = selection[f"{mode}_ids"]
        budgets = [10] if mode == "smoke" else config["budgets_s"]
        for i, bench in enumerate(ids):
            truth_path = truth_dir / f"{bench}.truth"
            if hashlib.sha256(truth_path.read_bytes()).hexdigest() != scores[bench]["source_sha256"]:
                raise ValueError(f"truth table changed after profiling: {bench}")
            n = read_truth(truth_path).n
            for j, (profile, costs) in enumerate(config["costs"].items()):
                for k, budget in enumerate(budgets):
                    for repeat in range(1, config["repeats"] + 1):
                        # Alternate order across each matched pair deterministically.
                        solvers = config["solvers"][::(-1 if (i+j+k+repeat) % 2 else 1)]
                        for solver in solvers:
                            key = f"{bench}_{profile}_{budget}s_{repeat}_{solver}"
                            record = ledger / f"{key}.json"
                            if record.exists():
                                rows.append(json.loads(record.read_text()))
                                continue
                            temp = Path(tempfile.mkdtemp(prefix=f"{key}_", dir=ledger))
                            target = relaxed_target(n, costs)
                            result = execute(work, temp, truth_path, costs, target, budget, config, solver)
                            result.update(benchmark_id=bench, profile=profile, repeat=repeat,
                                          diagnostics_dir=str(temp.relative_to(work)))
                            atomic_write(record, json.dumps(result, indent=2) + "\n")
                            rows.append(result)
                            print(len(rows), key, result["status"], result.get("synthesis_wall_s"),
                                  result.get("aig_ands"), result.get("aig_depth"), flush=True)
        if source_hashes() != before:
            raise ValueError("solver source hashes changed during execution")
        write_csv(out, rows, RESULT_FIELDS)
        print(dict(Counter(row["status"] for row in rows)), flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=lambda value: Path(value).resolve())
    p.add_argument("mode", choices=("smoke", "pilot"))
    p.add_argument("out", type=lambda value: Path(value).resolve())
    a = p.parse_args()
    main(a.work, a.mode, a.out)
