"""Acceptance ladder for iniparse. Gates run in order; the first failing gate stops the run.
Output contract: 'PROGRESS n' (gates*10 + cases passed in the failing gate), 'FAIL ...' with the case, exit 0 only if all pass."""
import importlib
import os
import sys

sys.path.insert(0, os.getcwd())
try:
    m = importlib.import_module("iniparse")
except Exception as exc:
    print(f"FAIL import: could not import iniparse.py: {type(exc).__name__}: {exc}")
    print("PROGRESS 0")
    sys.exit(1)


def perr(text):
    def f():
        try:
            m.parse(text)
        except m.IniError as e:
            return (e.line, e.message, str(e))
        except Exception as e:
            return f"raised {type(e).__name__}: {e}"
        return "no error raised"
    return f


def E(text, line, msg):
    return (perr(text), (line, msg, f"line {line}: {msg}"))


P = lambda t: (lambda: m.parse(t))
GATES = [
    ("sections and key=value", [
        (P("[a]\nx=1"), {"a": {"x": "1"}}),
        (P("[a]\n  x =  hello world  \n[ b ]\ny=2"), {"a": {"x": "hello world"}, "b": {"y": "2"}}),
        (P("[a]\nx=\n"), {"a": {"x": ""}}),
        (P("[a]\nx=a=b"), {"a": {"x": "a=b"}}),
    ]),
    ("comments and blank lines", [
        (P("; c\n# c\n\n[a]\n  ; c\nx=1\n  # c"), {"a": {"x": "1"}}),
        (P("[a]\n\n\nx=1\n\ny=2"), {"a": {"x": "1", "y": "2"}}),
    ]),
    ("global keys", [
        (P("x=1\n[a]\ny=2"), {"": {"x": "1"}, "a": {"y": "2"}}),
        (P("[a]\ny=2"), {"a": {"y": "2"}}),
        (P(""), {}),
    ]),
    ("inline comments", [
        (P("[a]\nx=1 ; note"), {"a": {"x": "1"}}),
        (P("[a]\nx=1\t# note"), {"a": {"x": "1"}}),
        (P("[a]\nx=b;c"), {"a": {"x": "b;c"}}),
        (P("[a]\nx=b#c d"), {"a": {"x": "b#c d"}}),
    ]),
    ("quoted values", [
        (P('[a]\nx="  hi  "'), {"a": {"x": "  hi  "}}),
        (P('[a]\nx="a ; b # c"'), {"a": {"x": "a ; b # c"}}),
        (P('[a]\nx="l1\\nl2\\tq\\"\\\\"'), {"a": {"x": 'l1\nl2\tq"\\'}}),
        (P('[a]\nx="v" ; note'), {"a": {"x": "v"}}),
    ]),
    ("duplicates", [
        (P("[a]\nx=1\nx=2"), {"a": {"x": "2"}}),
        (P("[a]\nx=1\n[b]\ny=1\n[a]\nz=3"), {"a": {"x": "1", "z": "3"}, "b": {"y": "1"}}),
    ]),
    ("line continuation", [
        (P("[a]\nx=ab\\\n   cd"), {"a": {"x": "abcd"}}),
        (P("[a]\nx=1\\\n2\\\n3\ny=z"), {"a": {"x": "123", "y": "z"}}),
        (P('[a]\nx="a\\\\"'), {"a": {"x": "a\\"}}),
    ]),
    ("errors", [
        E("[a]\nbogus", 2, "expected key=value"),
        E("[a\nx=1", 1, "unclosed section"),
        E('[a]\nx=1\ny="abc', 3, "unterminated quote"),
        E("\n\nnope", 3, "expected key=value"),
    ]),
    ("dumps round trip", [
        (lambda: m.dumps({"a": {"x": "1"}}), "[a]\nx = 1\n"),
        (lambda: m.dumps({"": {"g": "1"}, "a": {"x": "2"}}), "g = 1\n\n[a]\nx = 2\n"),
        (lambda: m.parse(m.dumps({"a": {"x": " lead", "y": "a;b", "z": 'q"\\\n\t', "w": ""}})), {"a": {"x": " lead", "y": "a;b", "z": 'q"\\\n\t', "w": ""}}),
        (lambda: m.parse(m.dumps({"": {"k": "#v"}, "s1": {"a": "1"}, "s2": {"b": "2"}})), {"": {"k": "#v"}, "s1": {"a": "1"}, "s2": {"b": "2"}}),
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
