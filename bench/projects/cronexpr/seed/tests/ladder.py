"""Acceptance ladder for cronexpr. Gates run in order; the first failing gate stops the run.
Output contract: 'PROGRESS n' (gates*10 + cases passed in the failing gate), 'FAIL ...' with the case, exit 0 only if all pass."""
import importlib
import os
import sys
from datetime import datetime as D

sys.path.insert(0, os.getcwd())
try:
    m = importlib.import_module("cronexpr")
except Exception as exc:
    print(f"FAIL import: could not import cronexpr.py: {type(exc).__name__}: {exc}")
    print("PROGRESS 0")
    sys.exit(1)


def F(expr):
    def f():
        c = m.parse(expr)
        return (c.minutes, c.hours, c.days, c.months, c.weekdays)
    return f


def M(expr, *dts):
    return lambda: [m.parse(expr).matches(d) for d in dts]


def N(expr, after):
    return lambda: m.parse(expr).next(after)


def E(expr, field, msg):
    def f():
        try:
            c = m.parse(expr)
            c.next(D(2026, 1, 1))
        except m.CronError as e:
            return (e.field, e.message, str(e))
        except Exception as e:
            return f"raised {type(e).__name__}: {e}"
        return "no error raised"
    return (f, (field, msg, f"{field}: {msg}"))


ALLM, ALLH, ALLD, ALLMO, ALLW = list(range(60)), list(range(24)), list(range(1, 32)), list(range(1, 13)), list(range(7))
GATES = [
    ("numbers and star", [
        (F("5 4 * * *"), ([5], [4], ALLD, ALLMO, ALLW)),
        (F("0 0 1 1 0"), ([0], [0], [1], [1], [0])),
        (F("*  *\t* * *"), (ALLM, ALLH, ALLD, ALLMO, ALLW)),
    ]),
    ("lists and ranges", [
        (F("0,15,30,45 9-17 * * 1-5"), ([0, 15, 30, 45], list(range(9, 18)), ALLD, ALLMO, [1, 2, 3, 4, 5])),
        (F("30,5,5 1-3,2-4 * * *"), ([5, 30], [1, 2, 3, 4], ALLD, ALLMO, ALLW)),
    ]),
    ("steps", [
        (F("*/15 */6 * * *"), ([0, 15, 30, 45], [0, 6, 12, 18], ALLD, ALLMO, ALLW)),
        (F("10-20/5 * */10 * *"), ([10, 15, 20], ALLH, [1, 11, 21, 31], ALLMO, ALLW)),
        (F("5/20 * * 2/5 *"), ([5, 25, 45], ALLH, ALLD, [2, 7, 12], ALLW)),
    ]),
    ("names and sunday 7", [
        (F("0 0 * jan,mar sun-tue"), ([0], [0], ALLD, [1, 3], [0, 1, 2])),
        (F("0 0 * DEC Mon-Fri"), ([0], [0], ALLD, [12], [1, 2, 3, 4, 5])),
        (F("0 0 * * 5-7"), ([0], [0], ALLD, ALLMO, [0, 5, 6])),
    ]),
    ("aliases", [
        (F("@yearly"), ([0], [0], [1], [1], ALLW)),
        (F("@weekly"), ([0], [0], ALLD, ALLMO, [0])),
        (F("@hourly"), ([0], ALLH, ALLD, ALLMO, ALLW)),
        (F("@midnight"), ([0], [0], ALLD, ALLMO, ALLW)),
    ]),
    ("matches", [
        (M("30 9 * * 1-5", D(2026, 12, 7, 9, 30, 59), D(2026, 12, 6, 9, 30), D(2026, 12, 7, 9, 31)), [True, False, False]),
        (M("0 0 13 * 5", D(2026, 11, 13, 0, 0), D(2026, 11, 6, 0, 0), D(2026, 11, 7, 0, 0)), [True, True, False]),
        (M("0 0 13 * *", D(2026, 11, 13), D(2026, 11, 6)), [True, False]),
        (M("0 0 * * 5", D(2026, 11, 13), D(2026, 11, 6), D(2026, 11, 7)), [True, True, False]),
    ]),
    ("next", [
        (N("*/15 * * * *", D(2026, 12, 2, 10, 7, 30)), D(2026, 12, 2, 10, 15)),
        (N("0 9 * * *", D(2026, 12, 2, 9, 0)), D(2026, 12, 3, 9, 0)),
        (N("0 0 1 * *", D(2026, 12, 31, 23, 59)), D(2027, 1, 1, 0, 0)),
        (N("0 12 * * mon", D(2026, 12, 2, 13, 0)), D(2026, 12, 7, 12, 0)),
    ]),
    ("next, hard dates", [
        (N("0 0 29 2 *", D(2025, 3, 1)), D(2028, 2, 29, 0, 0)),
        (N("0 0 31 * *", D(2026, 4, 1)), D(2026, 5, 31, 0, 0)),
        (N("0 0 13 * 5", D(2026, 11, 7)), D(2026, 11, 13, 0, 0)),
        (N("59 23 31 12 *", D(2026, 12, 31, 23, 59)), D(2027, 12, 31, 23, 59)),
    ]),
    ("errors", [
        E("* * * *", "expr", "expected 5 fields"),
        E("@sometimes", "expr", "unknown alias"),
        E("60 * * * *", "minute", "value out of range"),
        E("* * 0 * *", "day", "value out of range"),
        E("* 5-2 * * *", "hour", "invalid range"),
        E("*/0 * * * *", "minute", "invalid step"),
        E("* * * foo *", "month", "invalid syntax"),
        E("* * * * 8", "weekday", "value out of range"),
        E("0 0 31 2 *", "expr", "no match within 5 years"),
    ]),
]

done = 0
for gi, (name, cases) in enumerate(GATES, 1):
    passed = 0
    for ci, (call, want) in enumerate(cases, 1):
        try:
            got = call()
        except Exception as exc:
            got = f"raised {type(exc).__name__}: {exc}"
        if got != want:
            print(f"FAIL gate {gi} ({name}) case {ci}: expected {want!r} got {got!r}")
            print(f"PROGRESS {done * 10 + passed}")
            sys.exit(1)
        passed += 1
    done += 1
print(f"PROGRESS {done * 10}")
print(f"PASS {done}/{len(GATES)} gates")
