"""Sandboxed pytest runner for the bench tasks (hidden tests never enter the agent's directory)."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TASKS = os.path.join(HERE, "tasks")
PYTEST_TIMEOUT = 60


# ---------------------------------------------------------------- sandboxed test run
def _limits():  # Linux only: applied in the child before exec
    import resource
    resource.setrlimit(resource.RLIMIT_AS, (2 << 30, 2 << 30))
    resource.setrlimit(resource.RLIMIT_FSIZE, (50 << 20, 50 << 20))
    resource.setrlimit(resource.RLIMIT_CPU, (PYTEST_TIMEOUT, PYTEST_TIMEOUT + 5))
    os.setsid()


_UNSHARE = None


def _netless_prefix():
    """Use `unshare -rn` (no network, unprivileged user namespace) when the kernel allows it."""
    global _UNSHARE
    if _UNSHARE is None:
        _UNSHARE = []
        if sys.platform.startswith("linux") and shutil.which("unshare"):
            ok = subprocess.run(["unshare", "-rn", "true"], capture_output=True).returncode == 0
            _UNSHARE = ["unshare", "-rn"] if ok else []
    return _UNSHARE


def _pytest(task, code, tb="line"):
    """Returns (returncode, output) or (None, 'timeout')."""
    tmp = tempfile.mkdtemp(prefix="swarm-eval-")
    try:
        with open(os.path.join(tmp, "solution.py"), "w", encoding="utf-8") as fh:
            fh.write(code)
        shutil.copy(os.path.join(TASKS, task, "test_hidden.py"), tmp)
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0",
               "HOME": tmp, "TMPDIR": tmp, "TEMP": tmp, "TMP": tmp, "PYTHONIOENCODING": "utf-8"}
        if os.name == "nt":
            env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", r"C:\Windows")
        cmd = _netless_prefix() + [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rfE",
                                   f"--tb={tb}", "-o", "console_output_style=classic", "test_hidden.py"]
        kw = {"preexec_fn": _limits} if os.name != "nt" else {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
        try:
            res = subprocess.run(cmd, cwd=tmp, env=env, capture_output=True, text=True,
                                 timeout=PYTEST_TIMEOUT, encoding="utf-8", errors="replace", **kw)
        except subprocess.TimeoutExpired:
            return None, "timeout"
        return res.returncode, res.stdout + res.stderr
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def run_tests(task, code):
    """Run the task's hidden tests against `code`. Returns (passed: bool, n_pass, n_total, summary)."""
    rc, out = _pytest(task, code)
    if rc is None:
        return False, 0, 0, "timeout"
    n_pass = sum(int(x) for x in re.findall(r"(\d+) passed", out))
    n_fail = sum(int(x) for x in re.findall(r"(\d+) (?:failed|error)", out))
    last = [ln for ln in out.strip().splitlines() if ln.strip()][-1:] or [""]
    return rc == 0, n_pass, n_pass + n_fail, last[0][:200]


def run_tests_detail(task, code):
    """Full pytest output with short tracebacks, for failure analysis; 'timeout' on timeout."""
    rc, out = _pytest(task, code, tb="short")
    return out


def task_list(sel):
    allt = sorted(d for d in os.listdir(TASKS) if os.path.isdir(os.path.join(TASKS, d)))
    allt.sort(key=lambda t: "emh".index(t[0]))
    return allt if sel in (None, "", "all") else [t for t in allt if t in sel.split(",")]
