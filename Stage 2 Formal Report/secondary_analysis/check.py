"""Check the analysis against the study checkpoints and independent archive summaries."""
import csv
from fractions import Fraction
from itertools import product
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory

from analyze import (
    CASES, DATA, HERE, METHODS, REPEATS, derive, load_data, region, require, step_points, write_csv,
)

EXPECTED = {
    1: ((.998309, .999043, 4.211904), (1.032965, .948555, .608234),
        (1., 1., 1.), (.864550, 1.047766, 2.328121)),
    2: ((.995914, .999043, 4.112832), (1.032965, .948555, .631160),
        (1., 1., 1.), (.865620, 1.047766, 2.295686)),
}


def close(observed, target, tolerance=5.1e-7):
    require(math.isclose(observed, target, rel_tol=0, abs_tol=tolerance),
            f"{observed} differs from {target}")


def check_negative_data():
    original = (DATA / "matched_case_metrics.csv").read_text(encoding="utf-8")
    fields = list(csv.DictReader(original.splitlines()))[0]
    names = list(fields)
    cases = {
        "area": "0", "runtime_ms": "0", "delay": "-1", "status": "FAIL",
        "target": "0", "time_limit_ms": "1", "ram_limit_kib": "5120",
    }
    with TemporaryDirectory() as folder:
        fixture = Path(folder) / "metrics.csv"
        for field, invalid in cases.items():
            lines = original.splitlines()
            changed = fields | {field: invalid}
            lines[1] = ",".join(changed[k] for k in names)
            fixture.write_text("\n".join(lines)+"\n", encoding="utf-8")
            try:
                load_data(fixture)
            except ValueError:
                continue
            raise AssertionError(f"accepted invalid {field}")


def check_derived_csv(path, expected, identity, exact_counts=()):
    """Compare regenerated records by key, with exact counts and profile ratios."""
    with path.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required = set(expected[0])
        require(reader.fieldnames is not None and len(reader.fieldnames) == len(required)
                and set(reader.fieldnames) == required, f"{path.name}: unexpected columns")
        rows = list(reader)

    require(len(rows) == len(expected), f"{path.name}: wrong row count")
    by_key = {tuple(str(row[field]) for field in identity): row for row in expected}
    seen = set()
    for row in rows:
        require(set(row) == required and all(value is not None for value in row.values()),
                f"{path.name}: malformed record")
        key = tuple(row[field] for field in identity)
        require(key in by_key and key not in seen, f"{path.name}: unexpected or duplicate key {key}")
        seen.add(key)
        for field in required.difference(identity):
            expected_value = by_key[key][field]
            if field in exact_counts:
                matches = int(row[field]) == expected_value
            else:
                matches = math.isclose(float(row[field]), expected_value, rel_tol=1e-12, abs_tol=1e-12)
            require(matches, f"{path.name}: stale {field} for {key}")


def check_negative_derived(path, expected, identity, exact_counts):
    # Use isolated copies so the tracked evidence is never touched by a test.
    with TemporaryDirectory() as folder:
        fixture = Path(folder) / path.name
        metric = next(field for field in expected[0] if field not in identity)
        altered_value = expected[0] | {metric: expected[0][metric] + 1}
        for rows in (expected[1:], [expected[1], *expected[1:]], [altered_value, *expected[1:]]):
            write_csv(fixture, rows)
            try:
                check_derived_csv(fixture, expected, identity, exact_counts)
            except ValueError:
                continue
            raise AssertionError(f"accepted a missing, duplicate, or stale record in {path.name}")


def main():
    records, info = load_data(DATA / "matched_case_metrics.csv")
    require(info["records"] == 400 and info["cases"] == 50, "unexpected design size")
    require(info["independent_replay_rows"] == 100, "replay coverage changed")
    aggregates, paired, steps, repeats = derive(records)
    published = json.loads((HERE / "derived/analysis.json").read_text(encoding="utf-8"))
    require(published["by_repeat"] == json.loads(json.dumps(repeats)), "derived analysis is stale")
    require(len(aggregates) == 24 and len(paired) == 400, "incomplete outputs")
    for filename, rows, identity, exact_counts in (
        ("aggregation.csv", aggregates, ("repeat", "solver", "metric"), ()),
        ("paired_ratios.csv", paired, ("repeat", "bank", "case", "solver"), ("delay_slack",)),
        ("profile_steps.csv", steps, ("repeat", "solver", "metric", "ratio_exact"), ("count", "cases")),
    ):
        path = HERE / "derived" / filename
        check_derived_csv(path, rows, identity, exact_counts)
        check_negative_derived(path, rows, identity, exact_counts)
        print(f"PASS: {filename}, {len(rows)} records, including missing/duplicate/stale rejection")
    for rep in REPEATS:
        s = repeats[rep]
        for solver, reference in zip(METHODS, EXPECTED[rep]):
            for got, want in zip(s["geometric_vectors"][solver], reference):
                close(got, want)
        require(s["thresholds"]["Integrated Final"]["area"]["1.10"] == 47,
                "area profile checkpoint")
        close(s["area_delay_pair_crossover"], (0.260707, 0.262238)[rep-1])
        close(s["preference"]["Integrated Final"]["simplex_share"], (0.056126, 0.057351)[rep-1])
        close(sum(r["simplex_share"] for r in s["preference"].values()), 1)
        require([solver for solver in METHODS if s["preference"][solver]["optimal_somewhere"]]
                == ["J51", "Integrated Final"], "optimal region membership changed")
        require(all(x < 1 for x in s["convex_certificate"]), "not a strict certificate")
        require(s["constraint"]["selected"] == "R10.0", "epsilon constraint changed")
        require(s["pareto"]["geometric_area_delay_runtime"] == list(METHODS),
                "three-dimensional nondominance changed")
        require(s["pareto"]["summed_area_runtime"] == s["pareto"]["geometric_area_runtime"]
                == list(METHODS[1:]), "area/runtime nondominance changed")

    final_area = next(x for x in aggregates if
                      (x["repeat"], x["solver"], x["metric"]) == (1, "Integrated Final", "area"))
    for metric, name, target in (
        ("area", "ratio_of_sums", .856079), ("area", "arithmetic_mean", .877843),
        ("delay", "ratio_of_sums", 1.052057), ("runtime_ms", "ratio_of_sums", 2.195304),
        ("runtime_ms", "arithmetic_mean", 3.008125),
    ):
        row = next(r for r in aggregates if (r["repeat"], r["solver"], r["metric"]) ==
                   (1, "Integrated Final", metric))
        close(row[name], target)
    require(final_area["total"] == 872813, "repeat 1 area checkpoint")
    with (DATA / "matched_pairs.csv").open(encoding="utf-8", newline="") as file:
        for pair in csv.DictReader(file):
            repeat, other = int(pair["repeat"]), pair["baseline"]
            final = [records[repeat, *c, "Integrated Final"] for c in CASES]
            comparator = [records[repeat, *c, other] for c in CASES]
            require(sum(a["area"]-b["area"] for a, b in zip(final, comparator))
                    == int(pair["final_minus_base_area"]), "pair archive area mismatch")
            close(float(sum(r["runtime_ms"] for r in final) /
                        sum(r["runtime_ms"] for r in comparator)),
                  float(pair["sum_runtime_ratio_common_cases"]))
    for rep, solver, metric in product(REPEATS, METHODS, ("area", "delay", "runtime_ms")):
        group = [r for r in steps if (r["repeat"], r["solver"], r["metric"]) == (rep, solver, metric)]
        require(group[0]["ratio_exact"] == "1" and group[-1]["count"] == 50,
                "invalid empirical profile endpoints")
        require(all(a["count"] < b["count"] for a, b in zip(group, group[1:])),
                "nonmonotone empirical jumps")

    require(step_points([Fraction(1), Fraction(1), Fraction(3, 2)]) ==
            [(Fraction(1), 2), (Fraction(3, 2), 3)], "profile lost tied outcomes")
    line = region({"x": (2, 1, 1), "y": (1, 1, 1)}, "x")
    require(line["optimal_somewhere"] and line["simplex_share"] == 0 and len(line["vertices"]) == 2,
            "degenerate optimal edge was misclassified as empty")
    check_negative_data()
    print("PASS: complete design, feasibility, frozen numerical checkpoints, archive pairs, "
          "all empirical profiles, exact preference geometry and negative data tests")


if __name__ == "__main__":
    main()
