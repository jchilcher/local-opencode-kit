"""Check that a task's hidden tests catch wrong solutions: mutate the reference solution (AST-level) and
count how many mutants the tests kill. A surviving mutant is either a test gap or an equivalent mutant.

  python mutants.py [--tasks-dir tasks] [--min-kill 0.8] [task ...]
"""
import argparse
import ast
import copy
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import harness  # noqa: E402

SWAP_CMP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
            ast.In: ast.NotIn, ast.NotIn: ast.In}
SWAP_BIN = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.FloorDiv, ast.FloorDiv: ast.Mult, ast.Div: ast.Mult}


def sites(tree):
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            out += [("cmp", node, i) for i, op in enumerate(node.ops) if type(op) in SWAP_CMP]
        elif isinstance(node, ast.BinOp) and type(node.op) in SWAP_BIN:
            out.append(("bin", node, None))
        elif isinstance(node, ast.BoolOp):
            out.append(("bool", node, None))
        elif isinstance(node, ast.Constant) and type(node.value) is int:
            out.append(("int", node, None))
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            out.append(("not", node, None))
        elif isinstance(node, (ast.If, ast.While)):
            out.append(("cond", node, None))
        elif isinstance(node, ast.Return) and node.value is not None:
            out.append(("ret", node, None))
    return out


def mutate(src, k):
    tree = ast.parse(src)
    kind, node, i = sites(tree)[k]
    if kind == "cmp":
        node.ops[i] = SWAP_CMP[type(node.ops[i])]()
    elif kind == "bin":
        node.op = SWAP_BIN[type(node.op)]()
    elif kind == "bool":
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
    elif kind == "int":
        node.value = node.value + 1
    elif kind == "not":
        return ast.unparse(_replace(tree, node, node.operand))
    elif kind == "cond":
        node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
    elif kind == "ret":
        node.value = ast.Constant(value=None)
    return ast.unparse(tree)


def _replace(tree, old, new):
    for parent in ast.walk(tree):
        for field, val in ast.iter_fields(parent):
            if val is old:
                setattr(parent, field, new)
            elif isinstance(val, list):
                parent.__dict__[field] = [new if v is old else v for v in val]
    return tree


def check(task, max_mutants=25):
    src = open(os.path.join(harness.TASKS, task, "reference.py"), encoding="utf-8").read()
    n = len(sites(ast.parse(src)))
    idx = list(range(n))
    random.Random(task).shuffle(idx)
    killed = total = 0
    survivors = []
    for k in idx[:max_mutants]:
        try:
            m = mutate(src, k)
        except Exception:
            continue
        if m.strip() == ast.unparse(ast.parse(src)).strip():
            continue
        total += 1
        ok, *_ = harness.run_tests(task, m)
        if ok:
            survivors.append(k)
        else:
            killed += 1
    return killed, total, survivors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tasks", nargs="*")
    ap.add_argument("--tasks-dir")
    ap.add_argument("--min-kill", type=float, default=0.8)
    a = ap.parse_args()
    if a.tasks_dir:
        harness.TASKS = os.path.abspath(a.tasks_dir)
    tasks = a.tasks or harness.task_list("all")
    bad = 0
    for t in tasks:
        killed, total, surv = check(t)
        rate = killed / total if total else 0
        flag = "OK " if rate >= a.min_kill else "LOW"
        bad += rate < a.min_kill
        print(f"{flag} {t:<22} killed {killed}/{total} mutants ({rate:.0%})", flush=True)
    print(f"{len(tasks) - bad}/{len(tasks)} tasks at or above {a.min_kill:.0%} mutant kill rate")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
