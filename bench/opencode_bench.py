"""Headless opencode benchmark (2026-12-02): validates local models as opencode backends on agentic coding tasks.

Each case is a fresh directory with spec.md (+ a buggy solution.py in fix mode) and a project opencode.json that allows
file edits and shell commands (curl, wget, Invoke-WebRequest, pip and git push are denied, as are the web tool and
opencode's access outside the directory). This is not a sandbox: commands the model runs have your user's rights, so
run the benchmark on a machine or account where that is acceptable. opencode runs headless:
  opencode run --dir <case> -m <provider/model> --format json --auto "<prompt>"
Scoring uses the task's hidden tests (eval/tasks/<task>/test_hidden.py, never copied into the case dir).

Modes:  implement  create solution.py from spec.md
        fix        solution.py = reference with one seeded bug that the hidden tests catch; find and fix it
Usage:  python opencode_bench.py --model local/qwen3.6-35b-a3b [--tasks all|e1_slugify,...] [--modes implement,fix]
                                 [--label NAME] [--timeout 1200] [--out results/ocbench]
Writes  <out>/<label>/results.jsonl (one row per case) and <out>/<label>/<case>/events.jsonl (raw opencode events).
"""
import argparse
import ast
import json
import os
import random
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECTS = os.path.join(HERE, "projects")
HARD = ["semver", "minitemplate", "cronexpr", "iniparse"]  # larger projects, scored by a hidden test ladder
sys.path.insert(0, HERE)
import harness  # noqa: E402
import mutants  # noqa: E402

PERMS = {
    "$schema": "https://opencode.ai/config.json",
    "permission": {
        "edit": "allow", "read": "allow", "webfetch": "deny", "external_directory": "deny",
        # allow by default (2026-12-07): deny-by-default blocked ~11% of the model's own checks on Windows. Python was already
        # allowed, so this widens little; external folders stay denied, network tools stay denied.
        "bash": {"*": "allow", "curl *": "deny", "wget *": "deny", "Invoke-WebRequest *": "deny", "pip *": "deny", "git push *": "deny"},
    },
}
PROMPTS = {
    "implement": ("Read spec.md and create solution.py in this directory implementing it exactly. You may write a "
                  "small test file and run it with python to check your work. Finish when solution.py is correct."),
    "fix": ("solution.py is supposed to implement spec.md, but users report wrong results. Find and fix the bug in "
            "solution.py with a minimal change. You may write a small test and run it with python to check."),
}
# Outer verify-before-finish turn (2026-12-02): the in-process plugin cannot re-prompt under `opencode run`, which
# exits on idle. Uses only what the agent sees (the spec, its own files and tests), never the hidden tests.
RECHECK = ("Before finishing, check your work against the spec once more. 1) List every module-level function, class, "
           "method, exception and constant the spec names, and prove each exists with the exact name, signature and "
           "return type the spec gives by importing it in a short python command. 2) Check each example in the spec "
           "against your code. 3) Re-run your tests. Fix every mismatch you find. If everything already matches, "
           "reply DONE and change nothing.")


def ladder(project, files_dir):
    """Run the project's hidden ladder against the agent's files. Returns (exit_ok, progress, output_tail)."""
    import re
    import tempfile
    seed = os.path.join(PROJECTS, project, "seed")
    cfg = json.load(open(os.path.join(seed, "project.json")))
    tmp = tempfile.mkdtemp(prefix="ocb-ladder-")
    try:
        extra = [f for f in os.listdir(files_dir) if f.endswith(".py") and not f.startswith(("test_", "conftest"))]
        for f in dict.fromkeys(cfg["files"] + extra):
            src = os.path.join(files_dir, f)
            if os.path.isfile(src):
                shutil.copy(src, tmp)
        shutil.copytree(os.path.join(seed, "tests"), os.path.join(tmp, "tests"))
        try:
            r = subprocess.run([sys.executable, "tests/ladder.py"], cwd=tmp, capture_output=True, text=True,
                               timeout=int(cfg.get("ci_timeout", 120)), encoding="utf-8", errors="replace")
            out, ok = r.stdout + r.stderr, r.returncode == 0
        except subprocess.TimeoutExpired:
            out, ok = "FAIL: ladder timed out", False
        m = re.search(r"^PROGRESS (\d+)", out, re.M)
        return ok, int(m.group(1)) if m else 0, out.strip()[-300:]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


_MAXP = {}


def max_progress(project):
    """PROGRESS of the reference implementation (all gates)."""
    if project not in _MAXP:
        _MAXP[project] = ladder(project, os.path.join(PROJECTS, project, "reference"))[1]
    return _MAXP[project]


def buggy(task, seed=7):
    """A mutant of the reference that the hidden tests catch (deterministic per task)."""
    ref = open(os.path.join(harness.TASKS, task, "reference.py"), encoding="utf-8").read()
    ks = list(range(len(mutants.sites(ast.parse(ref)))))
    random.Random(f"{seed}:{task}").shuffle(ks)
    for k in ks:
        try:
            m = mutants.mutate(ref, k)
        except Exception:
            continue
        if not harness.run_tests(task, m)[0]:
            return m
    raise RuntimeError(f"no killable mutant for {task}")


def kill_tree(pid):
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True) if os.name == "nt" \
        else subprocess.run(["pkill", "-TERM", "-P", str(pid)], capture_output=True)


def summarize(events):
    """Counts from opencode's JSON event stream (format is not formally documented; count defensively)."""
    s = {"events": len(events), "tool_calls": 0, "tool_errors": 0, "tools": {}, "steps": 0, "errors": 0,
         "tokens_in": 0, "tokens_cached": 0, "tokens_out": 0, "text_chars": 0}
    for e in events:
        t = e.get("type", "")
        part = e.get("part") or {}
        if t == "tool_use" or part.get("type") == "tool":
            s["tool_calls"] += 1
            name = part.get("tool") or e.get("tool") or "?"
            s["tools"][name] = s["tools"].get(name, 0) + 1
            st = (part.get("state") or {}).get("status")
            if st == "error":
                s["tool_errors"] += 1
        if t in ("step_finish", "step-finish") or part.get("type") == "step-finish":
            s["steps"] += 1
            tok = part.get("tokens") or {}
            s["tokens_in"] += int(tok.get("input") or 0)
            s["tokens_cached"] += int((tok.get("cache") or {}).get("read") or 0)
            s["tokens_out"] += int(tok.get("output") or 0) + int(tok.get("reasoning") or 0)
        if t == "error" or e.get("error"):
            s["errors"] += 1
        if t == "text" or part.get("type") == "text":
            s["text_chars"] += len(part.get("text") or "")
    return s


def oc_turn(a, case, env, evf, msg, session, left, agent=None):
    """One `opencode run` turn (new session, or continuing `session`). Returns (events, stderr, timed_out, rc, session)."""
    agent = agent or a.agent
    cmd = ["opencode", "run", "--dir", case, "-m", a.model, "--format", "json", "--auto"] + \
        (["--agent", agent] if agent else []) + (["--session", session] if session else []) + [msg]
    if os.name == "nt":
        cmd = ["cmd", "/c"] + cmd
    p = subprocess.Popen(cmd, cwd=case, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="replace")
    timed_out = False
    try:
        out, err = p.communicate(timeout=max(left, 1))
    except subprocess.TimeoutExpired:
        kill_tree(p.pid)
        out, err = p.communicate()
        timed_out = True
    new = []
    for ln in out.splitlines():
        ln = ln.strip()
        if ln.startswith("{"):
            try:
                new.append(json.loads(ln))
            except ValueError:
                pass
        evf.write(ln + "\n")
    session = session or next((e.get("sessionID") for e in new if e.get("sessionID")), None)
    return new, err, timed_out, p.returncode, session


def run_case(a, task, mode, root):
    case = os.path.join(root, f"{task}-{mode}")
    shutil.rmtree(case, ignore_errors=True)
    os.makedirs(case)
    hard = task in HARD
    if hard:
        seed = os.path.join(PROJECTS, task, "seed")
        shutil.copy(os.path.join(seed, "SPEC.md"), case)
        files = json.load(open(os.path.join(seed, "project.json")))["files"]
        prompt = (f"Implement {', '.join(files)} exactly as specified in SPEC.md, using only the Python standard library. "
                  "This is a larger task: read the whole spec, implement it, then write your own tests covering every "
                  "rule, example and error case in the spec, run them, and fix failures until they all pass.")
    else:
        shutil.copy(os.path.join(harness.TASKS, task, "spec.md"), case)
        prompt = PROMPTS[mode]
    if mode == "fix" and not hard:
        open(os.path.join(case, "solution.py"), "w", encoding="utf-8").write(buggy(task))
    json.dump(PERMS, open(os.path.join(case, "opencode.json"), "w"), indent=1)
    subprocess.run(["git", "init", "-q"], cwd=case)  # opencode treats the git root as the project
    t0 = time.time()
    evf = open(os.path.join(case, "..", f"{task}-{mode}.events.jsonl"), "w", encoding="utf-8")
    env = dict(os.environ, OPENCODE_VERIFY="1" if a.verify else "0", OPENCODE_SIZE_GUARD="1" if getattr(a, "size_guard", False) else "0")
    events, errs, timed_out, session, rounds, rc = [], [], False, None, 0, None
    msg = prompt
    if getattr(a, "decompose", False) and hard:
        import decompose
        events, errs, timed_out, session, rc, rounds = decompose.run(a, case, env, evf, files, t0)
    else:
        while True:  # first run, then up to a.recheck outer re-check turns in the same session, one shared time budget
            new, err, to, rc, session = oc_turn(a, case, env, evf, msg, session, a.timeout - (time.time() - t0))
            errs.append(err)
            events += new
            timed_out = timed_out or to
            edited = any((e.get("part") or {}).get("tool") in ("edit", "write", "patch", "multiedit") for e in new)
            if timed_out or not session or rounds >= a.recheck or (rounds > 0 and not edited) \
                    or a.timeout - (time.time() - t0) < 60:
                break
            rounds += 1
            msg = RECHECK
    evf.close()
    wall = time.time() - t0
    err = "\n".join(errs)
    if hard:
        ok, prog, last = ladder(task, case)
        n_pass, n_tot = prog, max_progress(task)
        sol = os.path.join(case, files[0])
        code = open(sol, encoding="utf-8").read() if os.path.exists(sol) else ""
    else:
        sol = os.path.join(case, "solution.py")
        code = open(sol, encoding="utf-8").read() if os.path.exists(sol) else ""
        ok, n_pass, n_tot, last = harness.run_tests(task, code) if code else (False, 0, 0, "no solution.py")
    row = {"task": task, "mode": mode, "model": a.model, "agent": a.agent or "build", "verify": a.verify, "size_guard": getattr(a, "size_guard", False), "label": a.label, "pass": ok, "tests": f"{n_pass}/{n_tot}",
           "score": 1.0 if ok else (n_pass / n_tot if n_tot else 0.0), "wall_s": round(wall, 1), "timeout": timed_out,
           "exit": rc, "solution_lines": code.count("\n"), "pytest_last": last,
           "stderr_tail": err.strip()[-400:], "recheck_rounds": rounds, "decompose": bool(getattr(a, "decompose", False) and hard), "session": session,
           "t_start": round(t0, 1), "t_end": round(t0 + wall, 1), **summarize(events)}
    return row


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tasks", default="all")
    ap.add_argument("--modes", default="implement,fix")
    ap.add_argument("--label", default=None)
    ap.add_argument("--verify", action="store_true", help="enable the verify-loop opencode plugin (OPENCODE_VERIFY=1)")
    ap.add_argument("--agent", default=None, help="opencode agent name (e.g. lean); default = build")
    ap.add_argument("--timeout", type=int, default=1200)
    ap.add_argument("--recheck", type=int, default=0, help="max outer re-check turns after the agent stops (same session)")
    ap.add_argument("--size-guard", action="store_true", help="enable the size-guard plugin (blocks single writes over 250 lines)")
    ap.add_argument("--decompose", action="store_true", help="hard tier: plan -> one fresh session per part -> integrate")
    ap.add_argument("--out", default="results/ocbench")
    a = ap.parse_args()
    a.label = a.label or a.model.replace("/", "_")
    tasks = sorted(os.listdir(harness.TASKS)) if a.tasks == "all" else HARD if a.tasks == "hard" else a.tasks.split(",")
    root = os.path.join(a.out, a.label)
    os.makedirs(root, exist_ok=True)
    res = os.path.join(root, "results.jsonl")
    done = set()
    if os.path.exists(res):  # resumable
        done = {(r["task"], r["mode"]) for r in map(json.loads, open(res, encoding="utf-8"))}
    for mode in a.modes.split(","):
        for task in tasks:
            if (task, mode) in done:
                continue
            row = run_case(a, task, mode, root)
            open(res, "a", encoding="utf-8").write(json.dumps(row) + "\n")
            print(f"{task:14s} {mode:9s} {'PASS' if row['pass'] else 'fail'} {row['tests']:>6s} {row['wall_s']:6.0f}s "
                  f"tools {row['tool_calls']} (err {row['tool_errors']}) steps {row['steps']}"
                  f"{' TIMEOUT' if row['timeout'] else ''}", flush=True)
    rows = [json.loads(x) for x in open(res, encoding="utf-8")]
    n = len(rows)
    print(f"\n{a.label}: {sum(r['pass'] for r in rows)}/{n} pass, mean score {sum(r['score'] for r in rows) / n:.2f}, "
          f"median wall {sorted(r['wall_s'] for r in rows)[n // 2]:.0f}s")


if __name__ == "__main__":
    main()
