"""Install pinned tools and build the two public release entry points."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

EVAL = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((EVAL / "dependency_manifest.json").read_text())
SOURCES = {
    "r10": "UFUG2106_Round10_0_Delivery/submission/synth.cpp",
    "final": "Final_integration/src/synth_stage2.cpp",
    "verify": "UFUG2106_Round10_0_Delivery/tests/verify_exhaustive.cpp",
}
PROTECTED = [
    "UFUG2106_Round10_0_Delivery", "Final_integration",
    "Stage 2 Formal Report", "trial_log_record.pdf",
]


def git(*args):
    repo = EVAL.parent
    return subprocess.check_output(["git", "-c", f"safe.directory={repo}", "-C", repo, *args])


def source_hashes():
    paths = [str(Path(SOURCES["r10"]).parent), str(Path(SOURCES["final"]).parent),
             "UFUG2106_Round10_0_Delivery/src"]
    files = git("ls-files", "-z", "--", *paths).decode().rstrip("\0").split("\0")
    return {
        name: {
            "baseline_sha256": hashlib.sha256(
                git("show", f'{MANIFEST["source_commit"]}:{name}')).hexdigest(),
            "worktree_sha256": hashlib.sha256((EVAL.parent / name).read_bytes()).hexdigest(),
        }
        for name in files
    }


def setup(work, jobs):
    work.mkdir(parents=True, exist_ok=True)
    deps = work / "deps"
    deps.mkdir(exist_ok=True)
    for name in ("iwls", "abc", "aiger"):
        pin = MANIFEST[name]
        path = deps / name
        if not path.exists():
            subprocess.run(["git", "init", "-q", path], check=True)
            subprocess.run(["git", "-C", path, "remote", "add", "origin", pin["url"]], check=True)
        subprocess.run(["git", "-C", path, "fetch", "--depth=1", "origin", pin["revision"]], check=True)
        subprocess.run(["git", "-C", path, "checkout", "-q", "--detach", pin["revision"]], check=True)
        if not (path / pin["notice"]).is_file():
            raise ValueError(f"missing upstream notice for {name}")
    subprocess.run(["make", "-C", deps / "abc", f"-j{jobs}", "ABC_USE_NO_READLINE=1"], check=True)
    subprocess.run(["./configure.sh"], cwd=deps / "aiger", check=True)
    subprocess.run(["make", "aigtoaig"], cwd=deps / "aiger", check=True)

    before = source_hashes()
    subprocess.run(["tar", "-x", "-C", work], check=True, input=git(
        "archive", MANIFEST["source_commit"], "--",
        "UFUG2106_Round10_0_Delivery/src", "UFUG2106_Round10_0_Delivery/submission",
        SOURCES["verify"], "Final_integration/src"))
    bin_dir = work / "bin"
    bin_dir.mkdir(exist_ok=True)
    for name, source in SOURCES.items():
        subprocess.run(["g++", *MANIFEST["compiler_flags"], work / source, "-o", bin_dir / name],
                       check=True)
    (work / "source_hashes_before.json").write_text(json.dumps(before, indent=2) + "\n")
    if not (work / "venv/bin/python").exists():
        subprocess.run([sys.executable, "-m", "venv", work / "venv"], check=True)
    subprocess.run([work / "venv/bin/python", "-m", "pip", "install", "-r",
                    EVAL / MANIFEST["python"]["requirements"]], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=lambda value: Path(value).resolve())
    parser.add_argument("--jobs", type=int, default=min(8, os.cpu_count() or 1))
    args = parser.parse_args()
    setup(args.work, args.jobs)
