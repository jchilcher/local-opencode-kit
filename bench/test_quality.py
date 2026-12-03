"""How trustworthy are the bench's hidden tests? (2026-12-03, runs on the Pi 5; CPU only, no model)

For every task in eval/tasks:
  - mutation score: every AST mutant of reference.py (up to --max), killed = the hidden tests fail. Each survivor is
    listed with the line it changed: either a test gap or an equivalent mutant (judge by reading it).
  - flakiness: the reference solution must pass --runs times in a row; reports pass count and min/max time.
Writes <out>.json and <out>.md.
  python3 test_quality.py --out ~/data/test_quality [--max 80] [--runs 5] [task ...]
"""
import argparse
import ast
import difflib
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness  # noqa: E402
import mutants  # noqa: E402


def changed_line(src, mut):
    a, b = ast.unparse(ast.parse(src)).splitlines(), mut.splitlines()
    minus = [ln.strip() for ln in difflib.unified_diff(a, b, lineterm="", n=0) if ln.startswith("-") and not ln.startswith("---")]
    plus = [ln.strip() for ln in difflib.unified_diff(a, b, lineterm="", n=0) if ln.startswith("+") and not ln.startswith("+++")]
    return f"{minus[0][1:].strip()[:90]}  ->  {plus[0][1:].strip()[:90]}" if minus and plus else "?"


def task_quality(task, max_mut, runs):
    src = open(os.path.join(harness.TASKS, task, "reference.py"), encoding="utf-8").read()
    times, passes = [], 0
    for _ in range(runs):
        t = time.time()
        ok, *_ = harness.run_tests(task, src)
        times.append(time.time() - t)
        passes += ok
    n = len(mutants.sites(ast.parse(src)))
    idx = list(range(n))
    random.Random(task).shuffle(idx)
    killed, total, survivors = 0, 0, []
    base = ast.unparse(ast.parse(src)).strip()
    for k in idx[:max_mut]:
        try:
            m = mutants.mutate(src, k)
        except Exception:
            continue
        if m.strip() == base:
            continue
        total += 1
        ok, n_pass, n_tot, last = harness.run_tests(task, m)
        if ok:
            survivors.append({"site": k, "kind": mutants.sites(ast.parse(src))[k][0], "change": changed_line(src, m)})
        else:
            killed += 1
    return {"task": task, "sites": n, "mutants": total, "killed": killed,
            "score": round(killed / total, 3) if total else None, "survivors": survivors,
            "ref_runs": runs, "ref_passes": passes, "ref_s_min": round(min(times), 2), "ref_s_max": round(max(times), 2)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks", nargs="*")
    ap.add_argument("--out", required=True)
    ap.add_argument("--max", type=int, default=80)
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args()
    tasks = a.tasks or sorted(t for t in os.listdir(harness.TASKS) if os.path.isdir(os.path.join(harness.TASKS, t)))
    rows = []
    for t in tasks:
        r = task_quality(t, a.max, a.runs)
        rows.append(r)
        print(f"{t:14s} mutation {r['killed']}/{r['mutants']} ({r['score']}) survivors {len(r['survivors'])} "
              f"ref {r['ref_passes']}/{r['ref_runs']} {r['ref_s_min']}-{r['ref_s_max']}s", flush=True)
        json.dump(rows, open(a.out + ".json", "w"), indent=1)
    md = ["# Hidden-test quality (mutation score, flakiness)", "",
          "| task | mutants | killed | score | reference passes | time (s) |", "|---|---|---|---|---|---|"]
    md += [f"| {r['task']} | {r['mutants']} | {r['killed']} | {r['score']} | {r['ref_passes']}/{r['ref_runs']} | "
           f"{r['ref_s_min']}-{r['ref_s_max']} |" for r in rows]
    md += ["", "## Surviving mutants (test gap or equivalent mutant)", ""]
    for r in rows:
        for s in r["survivors"]:
            md.append(f"- {r['task']} ({s['kind']}): `{s['change']}`")
    open(a.out + ".md", "w").write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
