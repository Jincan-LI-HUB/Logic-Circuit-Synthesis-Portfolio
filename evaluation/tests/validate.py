"""Acceptance tests for ordering, translation, verification, processes and scores."""
import argparse
from itertools import product
import json
from pathlib import Path
import random
import runpy
import sys
import tempfile

from evaluation.adapters.formats import read_truth, write_native
from evaluation.analysis.scoring import audit_archives, score_validation
from evaluation.runner.pilot import atomic_write, fingerprint
from evaluation.runner.pipeline import Failure, convert, execute, parse_cec, run_step, verify_candidate
from evaluation.setup.setup import EVAL

COSTS = {"AND2": [3, 5], "OR2": [7, 11], "NOT": [2, 1]}
TARGET = 80


def case(path, n, functions):
    # Generate the disk representation by explicitly enumerating ABC PI assignments.
    vectors = [tuple(reversed(bits)) for bits in product((1, 0), repeat=n)]
    path.write_text("\n".join("".join(str(int(f(*x))) for x in vectors) for f in functions) + "\n")


def assert_failure(expected, call):
    try:
        call()
    except Failure as failure:
        assert failure.status == expected, (expected, failure.status, str(failure))
    else:
        raise AssertionError(f"expected {expected}")


def validate(work):
    config = json.loads((EVAL / "configs/pilot_config.json").read_text())
    selection = json.loads((EVAL / "benchmarks/pilot_selection.json").read_text())
    independent_verify = runpy.run_path(
        str(EVAL.parent / "Final_integration/tools/check_circuit.py"))["verify"]
    results = []

    def fixture(label, n, functions, netlist, expected):
        cwd = Path(tempfile.mkdtemp(prefix=label + "_", dir=root))
        case(cwd / "source.truth", n, functions)
        truth = read_truth(cwd / "source.truth")
        native = cwd / "input.native"
        write_native(native, truth, COSTS, TARGET, 1000, config["native_memory_kib"])
        scalar = ["".join(str(int(f(*x))) for f in functions)
                  for x in product((0, 1), repeat=n)]
        assert native.read_text().splitlines()[2].split() == scalar, label
        candidate = cwd / "candidate.net"
        candidate.write_text(netlist)
        data = {}
        check = lambda: verify_candidate(work, cwd, truth, COSTS, TARGET, 10, data)
        if isinstance(expected, str):
            assert_failure(expected, check)
        else:
            check()
            extra = independent_verify(native, candidate)
            assert (extra["gates"], extra["area"], extra["delay"]) == (
                data["native_gate_count"], data["native_area"], data["native_delay"]), label
            assert (data["aig_ands"], data["aig_depth"]) == expected, (label, data, expected)
            assert data["status"] == "verified" and data["abc_equivalence"] == "pass", data
        results.append(dict(test=label, passed=True, expected=expected))
        return cwd

    root = Path(tempfile.mkdtemp(prefix="validation_", dir=work))
    ident = lambda x: x
    neg = lambda x: not x
    fixture("identity", 1, [ident], "1\n", (0, 0))
    fixture("negation", 1, [neg], "2 NOT 1\n2\n", (0, 0))
    fixture("constants_with_nonconstant_first_output", 2,
            [lambda a, b: a, lambda a, b: 0, lambda a, b: 1], "3 NOT 0\n1 0 3\n", (0, 0))
    constant = fixture("official_reader_constant_only", 2, [lambda a, b: 0, lambda a, b: 1],
                       "3 NOT 0\n0 3\n", "cec_execution_error")
    # ABC's read_truth derives the network input count from the first SOP.
    # Cross-check a constant-only AIG against an explicit-port ABC reference.
    (constant / "reference.blif").write_text(
        ".model ref\n.inputs a b\n.outputs x y\n.names x\n.names y\n1\n.end\n")
    parse_cec(*run_step("cec", [work / "deps/abc/abc", "-s", "-c",
                               "read_blif reference.blif; st; &get; &cec -t candidate.aig"],
                        constant, 5))
    results.append(dict(test="constant_only_explicit_ports", passed=True, expected="verified"))
    fixture("and_or", 2, [lambda a, b: a and b, lambda a, b: a or b],
            "3 AND2 1 2\n4 OR2 1 2\n3 4\n", (2, 1))
    fixture("xor_and_parity", 3, [lambda a, b, c: a ^ b, lambda a, b, c: a ^ b ^ c],
            "4 AND2 1 2\n5 NOT 4\n6 OR2 1 2\n7 AND2 5 6\n"
            "8 AND2 7 3\n9 NOT 8\n10 OR2 7 3\n11 AND2 9 10\n7 11\n", (6, 4))
    mux = lambda s, a, b: a if s else b
    asymmetric = lambda s, a, b: s and not a
    good = "4 NOT 1\n5 AND2 1 2\n6 AND2 4 3\n7 OR2 5 6\n8 NOT 2\n9 AND2 1 8\n7 9 7\n"
    cwd = fixture("mux_asymmetry_repetition", 3, [mux, asymmetric, mux], good, (4, 2))
    fixture("shared_multi_output", 3, [lambda a, b, c: a and b,
                                       lambda a, b, c: (a and b) or c],
            "4 AND2 1 2\n5 OR2 4 3\n4 5\n", (2, 2))
    fixture("abc_reader_normalization", 2, [lambda a, b: a and b, lambda a, b: a, lambda a, b: 0],
            "3 AND2 1 2\n4 AND2 2 1\n5 AND2 1 1\n6 OR2 1 2\n"
            "7 NOT 1\n8 AND2 1 7\n9 AND2 0 2\n3 5 8\n", (1, 1))
    # Ask both solvers for small independent random functions, including both cost profiles.
    rng = random.Random(1926)
    for n in (2, 3, 4):
        functions = []
        for output in range(3):
            while True:
                lookup = {row: rng.randrange(2) for row in product((0, 1), repeat=n)}
                if output or len(set(lookup.values())) == 2:
                    break
            functions.append(lambda *row, values=lookup: values[row])
        truth = root / f"random{n}.truth"
        case(truth, n, functions)
        for solver in config["solvers"]:
            for profile, costs in config["costs"].items():
                run = root / f"random{n}_{solver}_{profile}"
                run.mkdir()
                observed = execute(work, run, truth, costs, TARGET, 1, config, solver)
                assert observed["status"] == "verified", observed
                results.append(dict(test=run.name, passed=True, expected="verified"))

    fixture("wrong_assignment", 1, [neg], "1\n", "native_non_equivalent")
    fixture("wrong_output_order", 3, [mux, asymmetric, mux],
            good.replace("7 9 7", "9 7 7"), "native_non_equivalent")
    fixture("wrong_input_order", 3, [mux, asymmetric, mux],
            good.replace("5 AND2 1 2", "5 AND2 1 3"), "native_non_equivalent")
    for label, netlist in [
        ("unsupported_gate", "2 XOR2 0 1\n2\n"), ("bad_arity", "2 NOT 0 1\n2\n"),
        ("bad_reference", "2 AND2 1 2\n2\n"), ("missing_output", ""),
    ]:
        fixture(label, 1, [ident], netlist, "native_illegal")
    for label, text in [("nonbinary_truth", "0x00\n"), ("wrong_length", "100\n"),
                        ("different_lengths", "10\n0011\n")]:
        broken = root / f"{label}.truth"
        broken.write_text(text)
        try:
            read_truth(broken)
        except ValueError:
            results.append(dict(test=label, passed=True, expected="rejected truth"))
        else:
            raise AssertionError(label)

    invalid = root / "invalid-aiger"
    invalid.mkdir()
    (invalid / "candidate.aag").write_text("aag 2 1 0 1 1\n2\n4\n4 4 2\n")
    assert_failure("invalid_aiger", lambda: convert(work / "deps/aiger/aigtoaig", invalid, 1))
    results.append(dict(test="invalid_aiger", passed=True, expected="invalid_aiger"))

    # Inject an independently generated wrong truth table after native verification.
    case(cwd / "source.truth", 3, [asymmetric, mux, mux])
    abc = work / "deps/abc/abc"
    cmd = "read_truth -xf source.truth; st; &get; &cec -t candidate.aig"
    assert_failure("cec_non_equivalent",
                   lambda: parse_cec(*run_step("cec", [abc, "-s", "-c", cmd], cwd, 5)))
    results.append(dict(test="abc_wrong_outputs", passed=True, expected="cec_non_equivalent"))
    # Mock a real process giving incomplete output and another exceeding the deadline.
    assert_failure("cec_undecided", lambda: parse_cec(0, "Networks are undecided"))
    assert_failure("cec_execution_error", lambda: parse_cec(3, "cannot read"))
    assert_failure("cec_timeout",
                   lambda: run_step("cec", [sys.executable, "-c", "import time; time.sleep(2)"], cwd, 0.05))
    for status in ("cec_undecided", "cec_execution_error", "cec_timeout"):
        results.append(dict(test=status, passed=True, expected=status))

    for status, command in [
        ("solver_crash", "kill -SEGV $$"), ("solver_timeout", "exec sleep 10"),
        ("solver_nonzero_exit", "exit 42"), ("solver_execution_error", ""),
    ]:
        run = root / status
        run.mkdir()
        fake = run / "fake"
        if command:
            fake.write_text(f"#!/bin/sh\n{command}\n")
            fake.chmod(0o755)
        observed = execute(work, run, root / "random2.truth", COSTS, TARGET, 0.1, config, "fake", fake)
        assert observed["status"] == status, observed
        if status != "solver_execution_error":
            assert observed["peak_rss_kib"] > 0 and observed["synthesis_wall_s"] > 0
        results.append(dict(test=status, passed=True, expected=status))

    scores = score_validation(work / "deps/iwls")
    scores["archive_audit"] = audit_archives(work, selection["pilot_ids"], scores["higher_table_scores"])
    identity = fingerprint(work, config, selection)
    record = dict(status="passed", tests=results, scoring=scores, identity=identity)
    atomic_write(work / "validation.json", json.dumps(record, indent=2) + "\n")
    print(f"{len(results)} checks passed. Pareto validation: {scores}", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("work", type=lambda value: Path(value).resolve())
    a = p.parse_args()
    validate(a.work)
