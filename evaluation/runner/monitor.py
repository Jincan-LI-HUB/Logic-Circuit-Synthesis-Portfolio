"""Run one executable with Linux wait4 accounting in a small supervisor."""
import json
import os
import resource
import signal
import subprocess
import sys
import time


def main(argv):
    seconds, limit_kib, cpu, executable, *args = argv
    timeout = float(seconds)
    cap = 1024 * int(limit_kib)

    def limits():
        resource.setrlimit(resource.RLIMIT_AS, (cap, cap))
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        if cpu != "-":
            os.sched_setaffinity(0, {int(cpu)})

    with open("solver.stdout", "wb") as stdout, open("solver.stderr", "wb") as stderr:
        start = time.monotonic()
        try:
            process = subprocess.Popen(
                [executable, *args], stdout=stdout, stderr=stderr,
                env={"PATH": os.defpath, "LC_ALL": "C", "TZ": "UTC"},
                start_new_session=True, preexec_fn=limits,
            )
        except (OSError, subprocess.SubprocessError) as exc:
            print(json.dumps(dict(status="solver_execution_error", diagnostic=str(exc))))
            return
        expired = False

        def kill_on_timeout(*_):
            nonlocal expired
            expired = True
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

        signal.signal(signal.SIGALRM, kill_on_timeout)
        signal.signal(signal.SIGTERM, kill_on_timeout)
        signal.setitimer(signal.ITIMER_REAL, max(1e-6, timeout - (time.monotonic() - start)))
        try:
            _, wait_status, usage = os.wait4(process.pid, 0)
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
        elapsed = time.monotonic() - start
        process.returncode = os.waitstatus_to_exitcode(wait_status)
    code = process.returncode
    if expired:
        status = "solver_timeout"
    elif code < 0:
        status = "solver_crash"
    elif code:
        status = "solver_nonzero_exit"
    else:
        status = "solver_exit_ok"
    print(json.dumps(dict(status=status, exit_code=code, synthesis_wall_s=round(elapsed, 6),
                          peak_rss_kib=usage.ru_maxrss)))


if __name__ == "__main__":
    main(sys.argv[1:])
