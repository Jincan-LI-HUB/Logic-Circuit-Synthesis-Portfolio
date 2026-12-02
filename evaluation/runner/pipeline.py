"""Verify a native solver candidate through the official IWLS ABC commands."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys

from evaluation.adapters.formats import read_native, read_truth, write_aag, write_native

MONITOR = Path(__file__).with_name("monitor.py").resolve()
CEC_COMMAND = "read_truth -xf source.truth; st; &get; &cec -t candidate.aig"
STATS_COMMAND = "read_aiger candidate.aig; print_stats"
MANUAL_PROCESSES = {"native", "aiger", "cec", "stats"}


class Failure(Exception):
    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status


def run_step(stage, argv, cwd, timeout):
    assert stage in MANUAL_PROCESSES
    with (cwd / f"{stage}.log").open("wb") as log:
        try:
            run = subprocess.run(argv, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                 timeout=timeout, check=False,
                                 env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TZ": "UTC"})
        except subprocess.TimeoutExpired as exc:
            raise Failure(stage + "_timeout", f"{stage} exceeded {timeout}s") from exc
        except OSError as exc:
            raise Failure(stage + "_execution_error", str(exc)) from exc
    return run.returncode, (cwd / f"{stage}.log").read_text(errors="replace")


def convert(aigtoaig, cwd, timeout):
    code, output = run_step("aiger", [aigtoaig, "candidate.aag", "candidate.aig"], cwd, timeout)
    if code or not (cwd / "candidate.aig").is_file():
        raise Failure("invalid_aiger", (output or f"exit {code}").strip()[-400:])


def parse_cec(code, output):
    msg = output.upper()
    if code or re.search(r"\b(ERROR|FAILED|CANNOT|UNABLE)\b", msg):
        raise Failure("cec_execution_error", output.strip()[-400:] or f"exit {code}")
    if "NOT EQUIVALENT" in msg:
        raise Failure("cec_non_equivalent", output.strip()[-400:])
    if re.search(r"\bNETWORKS ARE EQUIVALENT\b", msg):
        return
    raise Failure("cec_undecided", output.strip()[-400:] or "no conclusive ABC verdict")


def binary_header(path):
    with path.open("rb") as f:
        fields = f.readline(4096).split()
    if len(fields) != 6 or fields[0] != b"aig":
        raise Failure("invalid_aiger", "missing binary AIGER header")
    try:
        return tuple(map(int, fields[1:]))
    except ValueError as exc:
        raise Failure("invalid_aiger", "malformed binary AIGER header") from exc


def verify_candidate(tools, cwd, truth, costs, target, timeout, result):
    try:
        circuit = read_native(cwd / "candidate.net", truth.n, truth.m)
    except (OSError, ValueError) as exc:
        raise Failure("native_illegal", str(exc)) from exc
    count, area, delay = circuit.metrics(costs)
    result.update(native_gate_count=count, native_area=area, native_delay=delay,
                  native_target_met=delay <= target)
    status, log = run_step("native", [tools / "bin/verify", "input.native", "candidate.net"], cwd, timeout)
    if status == 7:
        raise Failure("native_non_equivalent", log.strip()[-400:])
    if status:
        raise Failure("native_verification_error", log.strip()[-400:] or f"exit {status}")
    match = re.search(r"PASS exact_assignments=(\d+) area=(\d+) delay=(\d+) target=(\d+)", log)
    if not match or tuple(map(int, match.groups())) != (truth.assignments, area, delay, target):
        raise Failure("native_metric_disagreement", log.strip()[-400:])
    result["native_equivalence"] = "pass"

    (raw_ands, raw_depth), normalized = write_aag(cwd / "candidate.aag", circuit)
    result.update(ascii_aig_ands=raw_ands, ascii_aig_depth=raw_depth)
    convert(tools / "deps/aiger/aigtoaig", cwd, timeout)
    if binary_header(cwd / "candidate.aig") != (
        truth.n + raw_ands, truth.n, 0, truth.m, raw_ands
    ):
        raise Failure("aiger_structure_disagreement", "converter changed the canonical header")
    result["aig_sha256"] = hashlib.sha256((cwd / "candidate.aig").read_bytes()).hexdigest()
    abc = tools / "deps/abc/abc"
    code, log = run_step("cec", [abc, "-s", "-c", CEC_COMMAND], cwd, timeout)
    parse_cec(code, log)
    result["abc_equivalence"] = "pass"
    code, log = run_step("stats", [abc, "-s", "-c", STATS_COMMAND], cwd, timeout)
    ands = re.search(r"\band\s*=\s*(\d+)\b", log)
    depth = re.search(r"\blev\s*=\s*(\d+)\b", log)
    counts = re.search(r"\bi/o\s*=\s*(\d+)\s*/\s*(\d+)\b", log)
    if code or not (ands and depth and counts):
        raise Failure("stats_invalid", log.strip()[-400:] or f"exit {code}")
    if tuple(map(int, counts.groups())) != (truth.n, truth.m):
        raise Failure("stats_dimensions_disagreement", log.strip()[-400:])
    result.update(aig_ands=int(ands[1]), aig_depth=int(depth[1]))
    if (result["aig_ands"], result["aig_depth"]) != normalized:
        raise Failure("aig_metric_disagreement", f"ABC stats disagree with independent {normalized}")
    result["status"] = "verified"


def execute(tools, cwd, truth_path, costs, target, budget_s, config, solver, executable=None):
    truth = read_truth(truth_path)
    shutil.copyfile(truth_path, cwd / "source.truth")
    timeout = budget_s + config["external_grace_s"]
    result = dict(
        solver=solver, n_inputs=truth.n, n_outputs=truth.m,
        native_target=target, budget_s=budget_s, timeout_s=timeout,
        native_memory_kib=config["native_memory_kib"],
        external_address_space_kib=config["external_address_space_kib"],
    )
    if not 1 <= truth.n <= 20:
        return result | dict(status="unsupported", diagnostic="input count outside 1..20")
    write_native(cwd / "input.native", truth, costs, target, round(1000 * budget_s),
                 config["native_memory_kib"])
    binary = executable if executable is not None else tools / "bin" / solver
    try:
        command = [sys.executable, MONITOR, str(timeout), str(config["external_address_space_kib"]),
                   str(config["cpu"]) if config["cpu"] is not None else "-", binary,
                   "input.native", "candidate.net"]
        run = subprocess.Popen(command, cwd=cwd, text=True, stdout=subprocess.PIPE,
                               stderr=subprocess.PIPE, start_new_session=True)
        try:
            stdout, stderr = run.communicate()
        except BaseException:
            run.terminate()
            run.communicate()
            raise
        if run.returncode != 0:
            raise Failure("monitor_execution_error", stderr.strip()[-400:])
        result.update(json.loads(stdout))
        if result["status"] == "solver_exit_ok":
            verify_candidate(tools, cwd, truth, costs, target, config["verification_timeout_s"], result)
        elif (cwd / "solver.stderr").exists():
            with (cwd / "solver.stderr").open("rb") as diag:
                line = diag.read(8192).decode(errors="replace").strip()
            result.setdefault("diagnostic", line[-400:])
    except Failure as failure:
        result.update(status=failure.status, diagnostic=str(failure))
    return result
