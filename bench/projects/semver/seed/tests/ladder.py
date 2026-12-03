"""Acceptance ladder for semver. Gates run in order; the first failing gate stops the run.
Output contract: 'PROGRESS n' (gates*10 + cases passed in the failing gate), 'FAIL ...' with the case, exit 0 only if all pass."""
import importlib
import os
import sys

sys.path.insert(0, os.getcwd())
try:
    m = importlib.import_module("semver")
except Exception as exc:
    print(f"FAIL import: could not import semver.py: {type(exc).__name__}: {exc}")
    print("PROGRESS 0")
    sys.exit(1)


def V(t):
    def f():
        v = m.parse(t)
        return (v.major, v.minor, v.patch, tuple(v.prerelease), tuple(v.build), str(v))
    return f


def LT(*vs):  # each strictly lower than the next
    return lambda: all(m.parse(a) < m.parse(b) and not m.parse(b) < m.parse(a) for a, b in zip(vs, vs[1:]))


def S(rng, *vs):
    return lambda: [m.satisfies(v, rng) for v in vs]


def BAD(fn, *args):
    def f():
        try:
            fn(*args)
        except m.SemverError:
            return "SemverError"
        except Exception as e:
            return f"raised {type(e).__name__}: {e}"
        return "no error raised"
    return (f, "SemverError")


GATES = [
    ("parse", [
        (V("1.2.3"), (1, 2, 3, (), (), "1.2.3")),
        (V(" v1.0.0-alpha.1+build.5 "), (1, 0, 0, ("alpha", 1), ("build", "5"), "1.0.0-alpha.1+build.5")),
        (V("=0.0.0-0"), (0, 0, 0, (0,), (), "0.0.0-0")),
        (V("10.20.30-rc-1.x7"), (10, 20, 30, ("rc-1", "x7"), (), "10.20.30-rc-1.x7")),
    ]),
    ("invalid versions", [
        BAD(m.parse, "1.2"), BAD(m.parse, "01.2.3"), BAD(m.parse, "1.2.3-01"), BAD(m.parse, "1.2.3-"), BAD(m.parse, "a.b.c"),
    ]),
    ("precedence", [
        (LT("1.0.0", "2.0.0", "2.1.0", "2.1.1", "10.0.0"), True),
        (LT("1.0.0-alpha", "1.0.0-alpha.1", "1.0.0-alpha.beta", "1.0.0-beta", "1.0.0-beta.2", "1.0.0-beta.11", "1.0.0-rc.1", "1.0.0"), True),
        (lambda: m.parse("1.0.0+a") == m.parse("1.0.0+b") and m.parse("1.0.0") >= m.parse("1.0.0+x"), True),
        (LT("1.0.0-2", "1.0.0-10", "1.0.0-a"), True),
    ]),
    ("primitive ranges", [
        (S(">=1.2.3 <2.0.0", "1.2.3", "1.9.9", "2.0.0", "1.2.2"), [True, True, False, False]),
        (S("1.2.3", "1.2.3", "v1.2.3", "1.2.4"), [True, True, False]),
        (S("<1.0.0 || >=3.0.0", "0.9.0", "2.0.0", "3.1.0"), [True, False, True]),
        (S("", "0.0.1", "99.0.0"), [True, True]),
    ]),
    ("x-ranges", [
        (S("1.2.x", "1.2.0", "1.2.99", "1.3.0"), [True, True, False]),
        (S("1", "1.0.0", "1.99.0", "2.0.0", "0.9.9"), [True, True, False, False]),
        (S("*", "0.0.0", "5.4.3"), [True, True]),
        (S(">1.2", "1.2.9", "1.3.0"), [False, True]),
        (S("<=1.2", "1.2.9", "1.3.0"), [True, False]),
    ]),
    ("tilde", [
        (S("~1.2.3", "1.2.3", "1.2.9", "1.3.0", "1.2.2"), [True, True, False, False]),
        (S("~1.2", "1.2.0", "1.3.0"), [True, False]),
        (S("~1", "1.5.0", "2.0.0"), [True, False]),
    ]),
    ("caret", [
        (S("^1.2.3", "1.2.3", "1.9.0", "2.0.0", "1.2.2"), [True, True, False, False]),
        (S("^0.2.3", "0.2.9", "0.3.0"), [True, False]),
        (S("^0.0.3", "0.0.3", "0.0.4"), [True, False]),
        (S("^0.x", "0.9.9", "1.0.0"), [True, False]),
    ]),
    ("hyphen", [
        (S("1.2.3 - 2.3.4", "1.2.3", "2.3.4", "2.3.5"), [True, True, False]),
        (S("1.2 - 2.3.4", "1.2.0", "1.1.9"), [True, False]),
        (S("1.2.3 - 2.3", "2.3.99", "2.4.0"), [True, False]),
    ]),
    ("prereleases", [
        (S(">1.2.3-alpha.3", "1.2.3-alpha.7", "3.4.5-alpha.9", "3.4.5"), [True, False, True]),
        (S("^1.2.3", "1.5.0-beta"), [False]),
        (S("~1.2.3-beta.2", "1.2.3-beta.4", "1.2.4-beta.2", "1.2.5"), [True, False, True]),
        (S("*", "1.0.0-rc.1"), [False]),
    ]),
    ("max_satisfying and errors", [
        (lambda: m.max_satisfying(["1.2.3", "1.2.4", "1.3.0", "2.0.0"], "~1.2"), "1.2.4"),
        (lambda: m.max_satisfying(["v1.0.0", "1.0.1-rc.1"], "^1.0.0"), "v1.0.0"),
        (lambda: m.max_satisfying(["0.1.0"], ">=1"), None),
        BAD(m.satisfies, "1.0.0", ">>1.0.0"),
        BAD(m.satisfies, "1.0.0", "1.2.3.4"),
        BAD(m.satisfies, "nope", "*"),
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
