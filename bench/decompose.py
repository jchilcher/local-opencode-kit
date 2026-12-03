"""Context-aware generation for small-context local models (2026-12-03).

A big task in one opencode session overflows a 32k window: the history grows with every file write and test run, and a
500-line file write hits the output cap (semver, minitemplate on 2026-12-02). Here the work is split so that no single
session needs much context:
  1. plan       fresh session: read SPEC.md, write PLAN.json = parts in build order, each a file under ~150 lines with
                its exact public interface. The entry file comes last and exposes the spec's interface.
  2. parts      one fresh session per part: sees SPEC.md + the plan (interfaces of all parts, not their code); writes
                test_<part>.py first, runs it, then writes <part>.py. Touches only its own two files.
  3. integrate  fresh session: run every test, check the entry file against the spec, fix; then spec re-check turns.
All phases share the case's time budget. A bad or missing PLAN.json falls back to one part (= the entry file).
Used by opencode_bench.py --decompose (hard tier only).
"""
import json
import os
import time

from opencode_bench import RECHECK, oc_turn

MAX_PARTS = 5
PLAN = ("Read SPEC.md. Do not write any code yet. Plan how to build {entry} so that no file is longer than about 150 "
        "lines, because each part will be written in a separate session that sees only SPEC.md and your plan. Write "
        "PLAN.json with the write tool: a JSON list of parts in build order (a part comes after the parts it uses). "
        "Each part is an object with keys: \"file\" (a .py file name), \"purpose\" (one sentence), \"interface\" "
        "(the exact signatures of the functions, classes and constants this file provides to other parts or to the "
        "user), \"uses\" (list of part files it imports) and \"covers\" (the spec rules and sections it implements). "
        "Use 1 part if everything fits in about 150 lines, at most {maxp} parts. The last part must be {entry} and "
        "must provide exactly the public interface the spec defines (it may import and re-export from other parts). "
        "Python standard library only. Reply DONE when PLAN.json is written.")
PART = ("You are building part {i} of {n} of the project specified in SPEC.md. The plan for all parts:\n\n{plan}\n\n"
        "Your part: {file}. Purpose: {purpose}\nIt must provide: {interface}\nIt implements: {covers}\n\n"
        "Read SPEC.md. {deps}First write test_{stem}.py with tests for every rule, example and error case of your part, "
        "and run it (it should fail). Then write {file} and run the tests until they pass. Only create or edit {file} "
        "and test_{stem}.py; do not change other parts. Keep {file} under about 150 lines.")
INTEGRATE = ("All parts of the plan in PLAN.json are written. Run every test (python -m pytest -q). Then check that "
             "{entry} provides exactly the public interface in SPEC.md, and that each example in the spec gives the "
             "stated result. Add tests for anything not yet covered. Fix every failure, in whichever part it is, and "
             "run the tests again until they all pass.")


def load_plan(case, entry):
    """Validated part list from PLAN.json, or an error string."""
    try:
        parts = json.load(open(os.path.join(case, "PLAN.json"), encoding="utf-8"))
    except (OSError, ValueError) as e:
        return f"PLAN.json is missing or not valid JSON ({e})"
    if isinstance(parts, dict):
        parts = parts.get("parts", [])
    if not isinstance(parts, list) or not 1 <= len(parts) <= MAX_PARTS:
        return f"PLAN.json must be a JSON list of 1 to {MAX_PARTS} parts"
    seen = set()
    for p in parts:
        if not isinstance(p, dict) or not str(p.get("file", "")).endswith(".py"):
            return "every part needs a \"file\" ending in .py"
        f = os.path.basename(p["file"])
        if f.startswith("test_") or f in seen:
            return f"bad or duplicate part file {f}"
        seen.add(f)
        p["file"] = f
    if entry not in seen:
        return f"the plan must contain {entry} as its last part"
    parts.sort(key=lambda p: p["file"] == entry)  # entry last, the rest in the given order
    return parts


def text(v):
    return v if isinstance(v, str) else json.dumps(v)


def run(a, case, env, evf, files, t0):
    entry = files[0]
    events, errs, timed_out, rc = [], [], False, None
    left = lambda: a.timeout - (time.time() - t0)  # noqa: E731

    def turn(msg, session=None, budget=None):
        nonlocal timed_out, rc
        budget = min(budget or left(), left())
        new, err, to, rc, session = oc_turn(a, case, env, evf, msg, session, budget)
        events.extend(new)
        errs.append(err)
        if to and left() < 60:
            timed_out = True
        return new, session

    def log(msg):
        evf.write(json.dumps({"type": "decompose", "t": round(time.time() - t0, 1), "msg": msg}) + "\n")

    # 1. plan (at most 15% of the budget, one repair turn)
    _, s = turn(PLAN.format(entry=entry, maxp=MAX_PARTS), budget=0.15 * a.timeout)
    parts = load_plan(case, entry)
    if isinstance(parts, str) and s and left() > 300:
        log(f"plan invalid: {parts}")
        turn(f"{parts}. Fix PLAN.json as described before.", s, budget=0.05 * a.timeout)
        parts = load_plan(case, entry)
    if isinstance(parts, str):
        log(f"plan fallback: {parts}")
        parts = [{"file": entry, "purpose": "the whole project", "interface": "the public interface in SPEC.md",
                  "uses": [], "covers": "everything in SPEC.md"}]
    plan_txt = "\n".join(f"- {p['file']}: {text(p.get('purpose', ''))} Provides: {text(p.get('interface', ''))}"
                         for p in parts)
    log(f"plan: {len(parts)} parts {[p['file'] for p in parts]}")

    # 2. one fresh session per part; keep a reserve of 1 share for integration
    for i, p in enumerate(parts, 1):
        if left() < 120:
            log(f"no time for part {p['file']}")
            break
        uses = [u for u in (p.get("uses") or []) if isinstance(u, str)]
        deps = f"It may import from {', '.join(uses)} (already written; read them if needed). " if uses else ""
        msg = PART.format(i=i, n=len(parts), plan=plan_txt, file=p["file"], stem=p["file"][:-3],
                          purpose=text(p.get("purpose", "")), interface=text(p.get("interface", "")),
                          covers=text(p.get("covers", "")), deps=deps)
        t = time.time()
        turn(msg, budget=left() / (len(parts) - i + 2))
        log(f"part {p['file']} {time.time() - t:.0f}s exists={os.path.exists(os.path.join(case, p['file']))}")

    # 3. integrate, then spec re-check turns in the same session
    rounds, session = 0, None
    if left() > 60:
        new, session = turn(INTEGRATE.format(entry=entry))
        while session and rounds < a.recheck and left() > 60:
            rounds += 1
            new, _ = turn(RECHECK, session)
            if not any((e.get("part") or {}).get("tool") in ("edit", "write", "patch", "multiedit") for e in new):
                break
    return events, errs, timed_out, session, rc, rounds
