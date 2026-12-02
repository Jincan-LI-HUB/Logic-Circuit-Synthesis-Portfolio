"""Score verified candidates, export derived evidence, and build pilot figures."""
import argparse
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
from statistics import mean, median
import subprocess
import sys

from evaluation.analysis.scoring import load_reference, load_scorer
from evaluation.analysis.figures import draw
from evaluation.runner.pilot import atomic_write, read_csv, write_csv
from evaluation.runner.pipeline import CEC_COMMAND, parse_cec
from evaluation.setup.setup import EVAL, source_hashes


def case_scores(scorer, rows, vbs):
    points = scorer.pareto_filter([(int(r["aig_depth"]), int(r["aig_ands"]), r)
                                   for r in rows if r["status"] == "verified"])
    scores = scorer.per_delay_scores(points, vbs)
    chosen = []
    for depth, _, *_ in vbs:
        chosen.append(next((r for d, _, r in reversed(points) if d <= depth), None))
    # Reconcile the official implementation against exact integer arithmetic.
    independent = []
    for (_, ref, *_), row in zip(vbs, chosen):
        if row is None:
            independent.append(0)
        else:
            area = int(row["aig_ands"])
            independent.append((100 * ref) // area if area else (100 if ref == 0 else 0))
    if scores != independent:
        raise AssertionError("official scorer disagrees with integer specification")
    return points, scores, chosen


def verify_improvement(work, row):
    cwd = work / row["diagnostics_dir"]
    if hashlib.sha256((cwd / "candidate.aig").read_bytes()).hexdigest() != row["aig_sha256"]:
        raise ValueError("recorded AIG hash mismatch")
    oracle = EVAL.parent / "Final_integration/tools/check_circuit.py"
    proc = subprocess.run([sys.executable, oracle, "input.native", "candidate.net"], cwd=cwd,
                          text=True, capture_output=True, check=True, timeout=180)
    checked = json.loads(proc.stdout)
    if not checked["valid"] or (checked["area"], checked["delay"]) != (
        int(row["native_area"]), int(row["native_delay"])
    ):
        raise AssertionError("independent Python checker disagrees")
    recheck = subprocess.run([work / "deps/abc/abc", "-s", "-c", CEC_COMMAND], cwd=cwd,
                             text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    (cwd / "cec_recheck.log").write_text(recheck.stdout)
    parse_cec(recheck.returncode, recheck.stdout)


def summarize(rows, cases, scope, entry, profile, budget):
    verified = [r for r in rows if r["status"] == "verified"]
    times = [float(r["synthesis_wall_s"]) for r in rows if r["synthesis_wall_s"]]
    memory = [int(r["peak_rss_kib"]) for r in rows if r["peak_rss_kib"]]
    statuses = Counter(r["status"] for r in rows)
    points = sum(c["reference_points"] for c in cases)
    covered = sum(c["covered_points"] for c in cases)
    return dict(
        scope=scope, entry=entry, profile=profile, budget_s=budget,
        score=round(mean(c["score"] for c in cases), 8),
        benchmarks=len(cases), benchmarks_verified=sum(c["n_verified"] > 0 for c in cases),
        executions=len(rows), verified=len(verified),
        successful_exits=sum(r["exit_code"] == "0" for r in rows),
        native_pass=sum(r["native_equivalence"] == "pass" for r in rows),
        abc_pass=sum(r["abc_equivalence"] == "pass" for r in rows),
        targets_met=sum(r["native_target_met"] == "True" for r in verified),
        timeouts=statuses["solver_timeout"], crashes=statuses["solver_crash"],
        other_failures=len(rows)-len(verified)-statuses["solver_timeout"]-statuses["solver_crash"],
        covered_points=covered, reference_points=points, coverage_percent=round(100*covered/points, 6),
        allocated_s=sum(int(r["budget_s"]) for r in rows),
        actual_s=round(sum(times), 6), median_wall_s=median(times) if times else "",
        median_peak_rss_kib=median(memory) if memory else "",
        max_peak_rss_kib=max(memory) if memory else "",
    )


def main(work, raw, base):
    results = base / "results"
    diagnostics = results / "diagnostics"
    diagnostics.mkdir(parents=True, exist_ok=True)
    config = json.loads((EVAL / "configs/pilot_config.json").read_text())
    selection = json.loads((EVAL / "benchmarks/pilot_selection.json").read_text())
    ids = selection["pilot_ids"]
    budgets = config["budgets_s"]
    solvers = config["solvers"]
    profiles = list(config["costs"])
    iwls = work / "deps/iwls"
    scorer = load_scorer(iwls)
    historical, reference = load_reference(iwls)
    records = read_csv(raw)
    index = {(r["benchmark_id"], r["solver"], r["profile"], int(r["budget_s"]), int(r["repeat"])): r
             for r in records}
    expected = set(product(ids, solvers, profiles, budgets, range(1, config["repeats"] + 1)))
    if len(records) != len(expected) or index.keys() != expected:
        raise ValueError("incomplete or duplicated pilot run matrix")
    smoke = read_csv(work / "smoke.csv")
    smoke_scores = []
    for row in smoke:
        vbs, _ = reference[row["benchmark_id"]]
        _, scores, eligible = case_scores(scorer, [row], vbs)
        smoke_scores.append(row | dict(score=mean(scores), covered_points=sum(x is not None for x in eligible),
                                       reference_points=len(vbs)))
    write_csv(results / "smoke_results.csv", smoke_scores, list(smoke_scores[0]))
    casewise, delay_rows, pareto_rows, summaries, improvements = [], [], [], [], []
    improvement_runs = set()

    def evaluate(scope, solver, profile, budget):
        group, all_rows = [], []
        for bench in ids:
            rows = [
                row for (b, s, p, t, _), row in index.items() if b == bench and s == solver
                and (p == profile and t == budget if scope == "individual" else t <= budget)
            ]
            all_rows.extend(rows)
            vbs, _ = reference[bench]
            points, values, chosen = case_scores(scorer, rows, vbs)
            n_verified = sum(r["status"] == "verified" for r in rows)
            key = dict(scope=scope, entry=solver, profile=profile, budget_s=budget, benchmark_id=bench)
            coverage = sum(r is not None for r in chosen)
            group.append(key | dict(
                score=mean(values), covered_points=coverage, reference_points=len(vbs),
                n_verified=n_verified, n_frontier=len(points),
                min_depth=points[0][0] if points else "",
                smallest_aig=points[-1][1] if points else "",
                allocated_s=sum(int(r["budget_s"]) for r in rows),
                actual_s=round(sum(float(r["synthesis_wall_s"] or 0) for r in rows), 6),
            ))
            if scope != "cumulative":
                continue
            for d, a, r in points:
                pareto_rows.append(key | dict(aig_depth=d, aig_ands=a, run_budget_s=r["budget_s"],
                                               run_profile=r["profile"], aig_sha256=r["aig_sha256"]))
            for (depth, area, *_), score, row in zip(vbs, values, chosen):
                candidate_area = int(row["aig_ands"]) if row is not None else None
                reference_point = key | dict(
                    reference_depth=depth, reference_area=area, score=score,
                    best_area=candidate_area, best_depth=row["aig_depth"] if row else "",
                    area_ratio=candidate_area / area if row and area else "",
                    missing_reason="" if row else ("too_deep" if points else "no_verified_candidate"),
                    run_budget_s=row["budget_s"] if row else "", run_profile=row["profile"] if row else "",
                )
                delay_rows.append(reference_point)
                if row and candidate_area < area and budget == max(budgets):
                    run = row["diagnostics_dir"]
                    if run not in improvement_runs:
                        verify_improvement(work, row)
                        improvement_runs.add(run)
                    improvements.append(reference_point | dict(
                        aig_sha256=row["aig_sha256"], independent_recheck="passed"))
        casewise.extend(group)
        summaries.append(summarize(all_rows, group, scope, solver, profile, budget))

    for solver, budget, profile in product(solvers, budgets, profiles):
        evaluate("individual", solver, profile, budget)
    for solver, budget in product(solvers, budgets):
        evaluate("cumulative", solver, "both", budget)
    for team in historical["FINAL_AVG"]:
        value = mean(float(historical[bench][team]) for bench in ids)
        summaries.append(dict(scope="published", entry=team, score=round(value, 8), benchmarks=len(ids)))
        for bench in ids:
            casewise.append(dict(scope="published", entry=team, benchmark_id=bench,
                                 score=historical[bench][team]))

    pairs = []
    for bench, profile, budget, repeat in product(ids, profiles, budgets,
                                                  range(1, config["repeats"] + 1)):
        r10, final = (index[bench, s, profile, budget, repeat] for s in solvers)
        row = dict(benchmark_id=bench, profile=profile, budget_s=budget, repeat=repeat,
                   r10_status=r10["status"], final_status=final["status"])
        metric_fields = ["native_area", "native_delay", "aig_ands", "aig_depth"]
        if all(r["status"] == "verified" for r in (r10, final)):
            for metric in metric_fields:
                row[f"final_minus_r10_{metric}"] = int(final[metric]) - int(r10[metric])
            da, dd = row["final_minus_r10_aig_ands"], row["final_minus_r10_aig_depth"]
            if da == dd == 0:
                dominance = "tie"
            elif da <= 0 and dd <= 0:
                dominance = "final"
            elif da >= 0 and dd >= 0:
                dominance = "r10"
            else:
                dominance = "tradeoff"
            row["aig_dominance"] = dominance
        pairs.append(row)

    write_csv(results / "pilot_raw_results.csv", records, list(records[0]))
    write_csv(results / "pilot_summary.csv", summaries, list(summaries[0]))
    write_csv(results / "pilot_casewise_scores.csv", casewise, list(casewise[0]))
    write_csv(results / "pilot_pareto.csv", pareto_rows,
              ["scope", "entry", "profile", "budget_s", "benchmark_id",
               "aig_depth", "aig_ands", "run_budget_s", "run_profile", "aig_sha256"])
    write_csv(results / "pilot_delay_points.csv", delay_rows, list(delay_rows[0]))
    write_csv(results / "pilot_improvements.csv", improvements,
              list(delay_rows[0]) + ["aig_sha256", "independent_recheck"])
    write_csv(results / "pilot_paired_results.csv", pairs, list(dict.fromkeys(
        field for row in pairs for field in row)))
    write_csv(diagnostics / "failed_runs.csv", [r for r in records if r["status"] != "verified"],
              list(records[0]))
    validation = json.loads((work / "validation.json").read_text())
    validation["smoke"] = {"executions": len(smoke), "verified": sum(r["status"] == "verified"
                                                                    for r in smoke)}
    validation["historical_improvements_rechecked"] = len(improvement_runs)
    atomic_write(results / "validation_summary.json", json.dumps(validation, indent=2) + "\n")
    (results / "environment.json").write_bytes((work / "environment.json").read_bytes())
    before = json.loads((work / "source_hashes_before.json").read_text())
    after = source_hashes()
    if before != after:
        raise ValueError("solver sources differ from initial worktree hashes")
    atomic_write(results / "source_integrity.json", json.dumps({
        "baseline_commit": validation["identity"]["source_commit"],
        "unchanged": before == after, "before": before, "after": after,
    }, indent=2) + "\n")
    profile = read_csv(EVAL / "benchmarks/benchmark_profile.csv")
    draw(base, ids, solvers, budgets, records, casewise, summaries, pareto_rows, reference, profile)
    print(f"Exported {len(records)} runs, {len(delay_rows)} cumulative delay-point rows, "
          f"{len(improvements)} historical improvements at individual reference depths",
          flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=lambda value: Path(value).resolve())
    p.add_argument("raw", type=lambda value: Path(value).resolve())
    p.add_argument("base", type=lambda value: Path(value).resolve())
    a = p.parse_args()
    main(a.work, a.raw, a.base)
