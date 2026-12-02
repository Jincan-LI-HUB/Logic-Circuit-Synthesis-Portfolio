"""Record versions and host conditions from the Linux shell used for synthesis."""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess

from evaluation.setup.setup import EVAL, MANIFEST


def capture(work):
    def command(argv, cwd=work):
        return subprocess.check_output(argv, text=True, cwd=cwd).strip()

    def upstream(name):
        return command(["git", "-C", work / "deps" / name, "rev-parse", "HEAD"])

    config = json.loads((EVAL / "configs/pilot_config.json").read_text())
    binaries = ("bin/r10", "bin/final", "bin/verify", "deps/abc/abc", "deps/aiger/aigtoaig")
    mem = (line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
    cpu = next(line.split(":", 1)[1].strip()
               for line in Path("/proc/cpuinfo").read_text().splitlines()
               if line.startswith("model name"))
    data = dict(
        pilot_start_local=datetime.now().astimezone().isoformat(timespec="seconds"),
        source_commit=MANIFEST["source_commit"],
        branch=command(["git", "-c", f"safe.directory={EVAL.parent}", "branch", "--show-current"],
                       EVAL.parent),
        os=platform.freedesktop_os_release()["PRETTY_NAME"],
        kernel=platform.release(), machine=platform.machine(),
        cpu_model=cpu, visible_logical_cpus=len(os.sched_getaffinity(0)), timed_vcpu=config["cpu"],
        memory={key: value.strip() for key, value in mem
                if key in {"MemTotal", "MemAvailable", "SwapTotal"}},
        compiler=command(["g++", "--version"]).splitlines()[0],
        compiler_flags=MANIFEST["compiler_flags"],
        python=platform.python_version(),
        python_packages=command([work / "venv/bin/python", "-m", "pip", "freeze"]).splitlines(),
        native_work_filesystem=command(["findmnt", "-n", "-o", "FSTYPE", "-T", work]),
        abc_version=command([work / "deps/abc/abc", "-s", "-c", "version"]).splitlines()[-1],
        abc_build_options=["ABC_USE_NO_READLINE=1"],
        revisions={name: upstream(name) for name in ("iwls", "abc", "aiger")},
        binary_sha256={p: hashlib.sha256((work / p).read_bytes()).hexdigest() for p in binaries},
    )
    (work / "environment.json").write_text(json.dumps(data, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=lambda value: Path(value).resolve())
    capture(parser.parse_args().work)
