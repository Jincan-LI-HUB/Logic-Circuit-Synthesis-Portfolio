"""Derive descriptive matched comparisons from the retained integration archive."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
from itertools import combinations, product
import json
import math
from pathlib import Path
from statistics import mean, median, quantiles

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[1] / "Final_integration/integration/data"
METHODS = ("Z1", "J51", "R10.0", "Integrated Final")
REFERENCE = "R10.0"
REPEATS = (1, 2)
BANKS = ("stage1", "stage2")
CASES = tuple(product(BANKS, (f"case_{i:03}.txt" for i in range(1, 26))))
METRICS = ("area", "delay", "runtime_ms")
THRESHOLDS = tuple(map(Fraction, ("1", "1.10", "1.25", "1.50", "2")))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        return list(csv.DictReader(source))


def digest(path):
    return sha256(path.read_text(encoding="utf-8-sig").encode("utf-8")).hexdigest()


def load_data(path):
    records = {}
    metadata = {}
    source = read_csv(path)
    for row in source:
        key = int(row["repeat"]), row["bank"], row["case"], row["method"]
        require(key not in records, f"duplicate observation {key}")
        require(row["status"] == "PASS" and row["target_met"] == "1",
                f"ineligible observation {key}")
        require(row["independent_replay"] == str(int(row["method"] == "Integrated Final")),
                f"unexpected independent replay scope {key}")
        values = {m: Fraction(row[m]) for m in METRICS}
        target, limit, ram, assignments = (int(row[k]) for k in (
            "target", "time_limit_ms", "ram_limit_kib", "assignments"))
        require(all(v > 0 for v in values.values()), f"nonpositive metric {key}")
        require(values["area"].denominator == values["delay"].denominator == 1,
                f"noninteger weighted circuit metrics {key}")
        require(limit > 0 and ram == 0 and assignments > 0 and assignments.bit_count() == 1,
                f"unexpected resource or assignment metadata {key}")
        slack = target - values["delay"]
        require(slack == int(row["delay_slack"]) and slack >= 0 and values["runtime_ms"] <= limit,
                f"timing or resource infeasibility {key}")
        meta = (target, limit, ram, assignments)
        case = key[1:3]
        require(metadata.setdefault(case, meta) == meta, f"case metadata drift {key}")
        records[key] = values | {"slack": int(slack), "time_fraction": values["runtime_ms"]/limit}
    expected = {(repeat, bank, case, method)
                for repeat, (bank, case), method in product(REPEATS, CASES, METHODS)}
    require(set(records) == expected, "matched design has missing or unexpected rows")
    ns = [item[3].bit_length() - 1 for item in metadata.values()]
    times = [item[1] for item in metadata.values()]
    info = dict(records=len(records), cases=len(metadata), repeats=list(REPEATS),
                inputs=[min(ns), max(ns)], limits_ms=[min(times), max(times)],
                evaluator_passes=len(records), target_met=len(records),
                independent_replay_rows=sum(int(r["independent_replay"]) for r in source),
                native_ram_caps=0, normalized_csv_sha256=digest(path))
    return records, info


def memory_summary(path):
    rows = read_csv(path)
    expected = {(b, c, m) for (b, c), m in product(CASES, METHODS)}
    require(len(rows) == len(expected) and {(r["bank"], r["case"], r["method"]) for r in rows}
            == expected, "incomplete independent RSS collection")
    data = {m: [] for m in METHODS}
    for row in rows:
        size = int(row["peak_rss_kib"])
        require(row["exit_code"] == "0" and size > 0, "invalid independent RSS observation")
        data[row["method"]].append(size)
    return {m: dict(n=len(sizes), median_kib=median(sizes), max_kib=max(sizes))
            for m, sizes in data.items()}


def geometric(values):
    return math.exp(mean(math.log(float(v)) for v in values))


def nondominated(vectors):
    def dominates(left, right):
        return all(x <= y for x, y in zip(left, right)) and any(x < y for x, y in zip(left, right))

    return [s for s, v in vectors.items()
            if not any(dominates(u, v) for other, u in vectors.items() if other != s)]


def halfplanes(vectors, solver):
    """Represent u*A+v*D+t*T with (u,v)=(area,delay) and t=1-u-v."""
    exact = {s: tuple(Fraction(str(x)) for x in vec) for s, vec in vectors.items()}
    result = [(Fraction(-1), Fraction(0), Fraction(0)),
              (Fraction(0), Fraction(-1), Fraction(0)),
              (Fraction(1), Fraction(1), Fraction(1))]
    for other in vectors:
        if other != solver:
            a, d, t = (x-y for x, y in zip(exact[solver], exact[other]))
            result.append((a-t, d-t, -t))
    return result


def region(vectors, solver):
    """Intersect closed half-planes by enumerating exact boundary intersections."""
    inequalities = halfplanes(vectors, solver)
    points = set()
    for (a, b, c), (d, e, f) in combinations(inequalities, 2):
        det = a*e - b*d
        if det:
            x, y = (c*e - b*f)/det, (a*f - c*d)/det
            if all(j*x+k*y <= l for j, k, l in inequalities):
                points.add((x, y))
    if not points:
        return dict(optimal_somewhere=False, simplex_share=0.0, vertices=[], area_delay_edge=[])
    center = tuple(mean(p[i] for p in points) for i in (0, 1))
    vertices = sorted(points, key=lambda p: math.atan2(p[1]-center[1], p[0]-center[0]))
    twice_area = abs(sum(x*w-y*z for (x, y), (z, w) in zip(vertices, vertices[1:]+vertices[:1])))
    edge = [x for x, y in vertices if x+y == 1]
    return dict(optimal_somewhere=True, simplex_share=float(twice_area),
                vertices=[[float(x), float(y), float(1-x-y)] for x, y in vertices],
                area_delay_edge=[float(min(edge)), float(max(edge))] if edge else [])


def step_points(ratios):
    # Jump exactly at a distinct observed ratio, including all tied instances.
    support = sorted(set(ratios) | {Fraction(1)})
    return [(x, sum(r <= x for r in ratios)) for x in support]


def derive(records):
    aggregates, pairs, steps = [], [], []
    summary = {}
    for rep in REPEATS:
        observations = {s: [records[rep, *case, s] for case in CASES] for s in METHODS}
        aggregate = {s: {} for s in METHODS}
        best_geometric = {s: {} for s in METHODS}
        at_threshold = {s: {} for s in METHODS}
        for metric in METRICS:
            values = {s: [r[metric] for r in rows] for s, rows in observations.items()}
            ref = values[REFERENCE]
            best = list(map(min, zip(*(values[s] for s in METHODS))))
            for solver, raw in values.items():
                ratios = [x/y for x, y in zip(raw, ref)]
                profile_ratios = [x/y for x, y in zip(raw, best)]
                q1, _, q3 = quantiles(ratios, n=4, method="inclusive")
                result = dict(total=float(sum(raw)), ratio_of_sums=float(sum(raw)/sum(ref)),
                              arithmetic_mean=float(mean(ratios)), geometric_mean=geometric(ratios),
                              median=float(median(ratios)), q1=float(q1), q3=float(q3),
                              minimum=float(min(ratios)), maximum=float(max(ratios)))
                aggregate[solver][metric] = result
                best_geometric[solver][metric] = geometric(profile_ratios)
                aggregates.append(dict(repeat=rep, solver=solver, metric=metric, **result))
                for x, hits in step_points(profile_ratios):
                    steps.append(dict(repeat=rep, solver=solver, metric=metric,
                                      ratio_exact=str(x), ratio=float(x), count=hits, cases=len(CASES)))
                at_threshold[solver][metric] = {
                    f"{float(t):.2f}": sum(x <= t for x in profile_ratios) for t in THRESHOLDS}
        for solver, obs in observations.items():
            for (bank, case), row, ref_row in zip(CASES, obs, observations[REFERENCE]):
                pairs.append(dict(repeat=rep, bank=bank, case=case, solver=solver,
                                  **{k: float(row[k]) for k in METRICS}, delay_slack=row["slack"],
                                  time_fraction=float(row["time_fraction"]),
                                  **{f"{m}_ratio": float(row[m]/ref_row[m]) for m in METRICS}))

        def vectors(estimand, metrics=METRICS):
            return {s: tuple(aggregate[s][m][estimand] for m in metrics) for s in METHODS}

        geom = vectors("geometric_mean")
        full = {s: region(geom, s) for s in METHODS}
        delta = [b-a for a, b in zip(geom[REFERENCE], geom["Integrated Final"])]
        cross = delta[1]/(delta[1]-delta[0])
        best_norm = {s: tuple(best_geometric[s][m] for m in METRICS) for s in METHODS}
        sensitivity = {
            name: {s: region(vec, s)["simplex_share"] for s in METHODS}
            for name, vec in (
                ("sum_ratio", vectors("ratio_of_sums")),
                ("arithmetic_mean", vectors("arithmetic_mean")),
                ("median", vectors("median")),
                ("geometric_best_normalized", best_norm))
        }
        certificate = [0.8*a+0.2*b for a, b in zip(geom["J51"], geom["Integrated Final"])]
        eligible = [s for s, (_, d, t) in geom.items() if d <= 1 and t <= 1]
        pointwise = [s for s, rows in observations.items() if all(
            r["delay"] <= b["delay"] and r["runtime_ms"] <= b["runtime_ms"]
            for r, b in zip(rows, observations[REFERENCE]))]
        summary[rep] = dict(
            geometric_vectors=geom, thresholds=at_threshold, preference=full,
            area_delay_pair_crossover=cross, final_minus_r10_vector=delta,
            scalarization_sensitivity=sensitivity, convex_certificate=certificate,
            pareto=dict(summed_area_runtime=nondominated(vectors("total", ("area", "runtime_ms"))),
                        geometric_area_runtime=nondominated(vectors("geometric_mean", ("area", "runtime_ms"))),
                        geometric_area_delay_runtime=nondominated(geom)),
            constraint=dict(eligible=eligible, selected=min(eligible, key=lambda s: geom[s][0]),
                            pointwise_eligible=pointwise,
                            max_case_budget_fraction={s: float(max(r["time_fraction"] for r in rows))
                                                      for s, rows in observations.items()}))
    return aggregates, pairs, steps, summary


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main(data=DATA, output=HERE / "derived"):
    output.mkdir(exist_ok=True, parents=True)
    records, info = load_data(data / "matched_case_metrics.csv")
    memory = memory_summary(data / "matched/direct_memory.csv")
    aggregates, pairs, steps, summary = derive(records)
    for filename, rows in (("aggregation.csv", aggregates), ("paired_ratios.csv", pairs),
                           ("profile_steps.csv", steps)):
        write_csv(output / filename, rows)
    (output / "analysis.json").write_text(
        json.dumps(dict(validation=info, direct_rss=memory, by_repeat=summary), indent=2) + "\n",
        encoding="utf-8")
    print(f"Validated {info['records']} observations over {info['cases']} cases and two repeats")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA)
    parser.add_argument("--out", type=Path, default=HERE / "derived")
    args = parser.parse_args()
    main(args.data, args.out)
