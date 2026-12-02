"""Load published frontiers and use the pinned IWLS score and Pareto functions."""
import csv
import importlib.util
from pathlib import Path
import re
from statistics import mean
import subprocess
import tarfile
import tempfile


def load_scorer(iwls):
    spec = importlib.util.spec_from_file_location("iwls_scorer", iwls / "score_iwls2026.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_pareto(path):
    lines = Path(path).read_text().splitlines()
    if not lines[0].startswith(Path(path).stem + " VBS"):
        raise ValueError(f"unexpected Pareto header in {path}")
    names = lines[2].split()
    spans = [m.span() for m in re.finditer("-+", lines[3])]
    if len(names) != len(spans) or names[0] != "Level" or names[-1] != "VBS":
        raise ValueError(f"invalid Pareto columns in {path}")
    points = {team: [] for team in names[1:-1]}
    vbs = []
    for line in lines[4:]:
        if not line.strip():
            break
        cells = [line[a:b].strip() for a, b in spans]
        depth = int(cells[0])
        for team, cell in zip(names[1:-1], cells[1:-1]):
            if cell:
                points[team].append((depth, int(cell), None))
        vbs.append((depth, int(cells[-1]), None, None))
    if not vbs or any(da >= db or aa <= ab
                      for (da, aa, *_), (db, ab, *_) in zip(vbs, vbs[1:])):
        raise ValueError(f"invalid frozen frontier in {path}")
    for depth, area, *_ in vbs:
        if min(a for team in points.values() for d, a, _ in team if d == depth) != area:
            raise ValueError(f"VBS value disagrees with published exact-level entries in {path}")
    return vbs, points


def load_reference(iwls):
    with (iwls / "results/scores.csv").open(newline="") as f:
        official = {row.pop("benchmark"): row for row in csv.DictReader(f)}
    cases = {bench: read_pareto(iwls / "results/pareto_tables" / f"{bench}.txt")
             for bench in official if bench != "FINAL_AVG"}
    return official, cases


def score_validation(iwls):
    scorer = load_scorer(iwls)
    official, cases = load_reference(iwls)
    exact = []
    lower = []
    higher = []
    for bench, (vbs, points) in cases.items():
        for team, candidates in points.items():
            score = mean(scorer.per_delay_scores(candidates, vbs))
            published = official[bench][team]
            if f"{score:.4f}" == published:
                exact.append({"benchmark": bench, "team": team, "score": published})
            elif score <= float(published):
                lower.append((bench, team))
            else:
                higher.append(dict(benchmark=bench, team=team,
                                   table_score=round(score, 4), published_score=float(published)))
    examples = []
    for team, published in official["FINAL_AVG"].items():
        value = mean(float(official[bench][team]) for bench in cases)
        if abs(value - float(published)) > 0.000101:  # rounding of 100 inputs and final cell
            raise AssertionError((team, value, published))
        example = next(item for item in exact if item["team"] == team and float(item["score"]) > 0)
        examples.append(example)
    reference = [(0, 0, None, None), (1, 3, None, None), (2, 3, None, None)]
    if scorer.per_delay_scores([], reference) != [0, 0, 0]:
        raise AssertionError("missing-candidate policy differs")
    if scorer.per_delay_scores([(0, 0, None)], reference) != [100, 0, 0]:
        raise AssertionError("zero-area policy differs")
    if scorer.per_delay_scores([(1, 2, None)], reference) != [0, 150, 150]:
        raise AssertionError("positive frozen-reference improvements must remain uncapped")
    return dict(frontiers=len(cases), exact_table_cells=len(exact), lower_bound_cells=len(lower),
                higher_table_scores=higher,
                examples=examples, published_total_rows_checked=len(official["FINAL_AVG"]))


def audit_archives(work, pilot_ids, discrepancies):
    """Reconcile the published VBS with its AIGs and measure only disputed participant cases."""
    iwls = work / "deps/iwls"
    scorer = load_scorer(iwls)
    official, cases = load_reference(iwls)
    abc = work / "deps/abc/abc"

    def measure(path, ids, cwd, is_vbs=False):
        groups = {bench: [] for bench in ids}
        with tarfile.open(path) as archive:
            for entry in archive:
                member = Path(entry.name)
                match = re.fullmatch(r"(ex\d{3})_(\d{3})\.aig", member.name)
                if not entry.isfile() or not match or match[1] not in groups:
                    continue
                normal_location = member.parent == Path("vbs") if is_vbs else member.parent == Path(".")
                if not normal_location:
                    continue
                (cwd / "reference.aig").write_bytes(archive.extractfile(entry).read())
                output = subprocess.check_output(
                    [abc, "-s", "-c", "read_aiger reference.aig; print_stats"], cwd=cwd,
                    timeout=60, text=True, stderr=subprocess.STDOUT)
                depth = int(scorer.RE_LEV.search(output)[1])
                if depth != int(match[2]):
                    raise ValueError(f"unexpected archived level for {member}")
                groups[match[1]].append((depth, int(scorer.RE_AND.search(output)[1]), member.name))
        return {bench: scorer.pareto_filter(points) for bench, points in groups.items()}

    with tempfile.TemporaryDirectory(prefix="reference_", dir=work) as folder:
        cwd = Path(folder)
        ids = sorted(set(pilot_ids) | {item["benchmark"] for item in discrepancies})
        measured = measure(iwls / "virtual_best_solver.tar.gz", ids, cwd, is_vbs=True)
        changes = []
        for bench in ids:
            table = {d: a for d, a, *_ in cases[bench][0]}
            actual = {d: a for d, a, _ in measured[bench]}
            if table.keys() != actual.keys():
                raise AssertionError(f"archived and tabulated depths differ for {bench}")
            for d in table:
                if table[d] != actual[d]:
                    changes.append(dict(benchmark=bench, depth=d, table_area=table[d],
                                        archived_area=actual[d]))
        if any(row["benchmark"] in pilot_ids for row in changes):
            raise AssertionError("pilot VBS table differs from the archive")
        resolved = []
        for item in discrepancies:
            bench, team = item["benchmark"], item["team"]
            points = measure(iwls / "submissions" / f"{team}.tar.gz", [bench], cwd)[bench]
            vbs = [(d, a, name, None) for d, a, name in measured[bench]]
            value = f"{mean(scorer.per_delay_scores(points, vbs)):.4f}"
            if value != official[bench][team]:
                raise AssertionError((bench, team, value, official[bench][team]))
            resolved.append(item | {"archive_score": value})
    return dict(pilot_tables_checked=len(pilot_ids), archive_differences=changes,
                corrected_scores=resolved)
