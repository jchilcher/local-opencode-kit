"""Acceptance ladder for minitemplate. Gates run in order; the first failing gate stops the run.
Output contract: 'PROGRESS n' (gates*10 + cases passed in the failing gate), 'FAIL ...' with the case, exit 0 only if all pass."""
import importlib
import os
import sys

sys.path.insert(0, os.getcwd())
try:
    m = importlib.import_module("minitemplate")
except Exception as exc:
    print(f"FAIL import: could not import minitemplate.py: {type(exc).__name__}: {exc}")
    print("PROGRESS 0")
    sys.exit(1)


class Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def R(src, **ctx):
    return lambda: m.render(src, ctx)


def E(src, line, msg, **ctx):
    def f():
        try:
            m.render(src, ctx)
        except m.TemplateSyntaxError as e:
            return (e.line, e.message, str(e))
        except Exception as e:
            return f"raised {type(e).__name__}: {e}"
        return "no error raised"
    return (f, (line, msg, f"line {line}: {msg}"))


GATES = [
    ("text and variables", [
        (R("hello"), "hello"),
        (R("Hi {{ name }}!", name="Ann"), "Hi Ann!"),
        (R("{{a}}+{{ b }}={{c}}", a=1, b=2, c=3), "1+2=3"),
        (R("[{{ missing }}]"), "[]"),
        (R("{{ 'lit' }} {{ \"q\" }} {{ 42 }} {{ none }}"), "lit q 42 "),
    ]),
    ("lookup", [
        (R("{{ u.name }} {{ u.tags.1 }}", u={"name": "Bo", "tags": ["x", "y"]}), "Bo y"),
        (R("{{ o.size }}", o=Obj(size=7)), "7"),
        (R("[{{ u.nope }}][{{ x.y.z }}]", u={}), "[][]"),
    ]),
    ("escaping and comments", [
        (R("{{ s }}", s="<a href=\"x\">Tom & 'Jo'</a>"), "&lt;a href=&quot;x&quot;&gt;Tom &amp; &#39;Jo&#39;&lt;/a&gt;"),
        (R("{{ s|safe }}", s="<b>"), "<b>"),
        (R("a{# note {{ x }} #}b{#\nmulti\n#}c"), "abc"),
    ]),
    ("filters", [
        (R("{{ s|upper }} {{ s|lower }} {{ t|title }}", s="Ab", t="hello wide world"), "AB ab Hello Wide World"),
        (R("{{ xs|length }} {{ xs|join(', ') }} {{ xs|first }} {{ xs|last }}", xs=["a", "b", "c"]), "3 a, b, c a c"),
        (R("{{ v|default('n/a') }}|{{ e|default(\"-\") }}|{{ z|default('x') }}", e="", z=0), "n/a|-|0"),
        (R("{{ f|round }} {{ s|trim|upper }}", f=2.6, s="  pad  "), "3 PAD"),
    ]),
    ("if", [
        (R("{% if ok %}yes{% endif %}", ok=True), "yes"),
        (R("{% if ok %}yes{% else %}no{% endif %}", ok=0), "no"),
        (R("{% if n > 10 %}big{% elif n > 5 %}mid{% else %}small{% endif %}", n=7), "mid"),
        (R("{% if a and not b or c %}T{% else %}F{% endif %}", a=1, b=1, c=0), "F"),
        (R("{% if (a or b) and c %}T{% endif %}", a=0, b=1, c=1), "T"),
        (R("{% if 'x' in xs and 'q' not in xs and xs|length >= 2 %}T{% endif %}", xs=["x", "y"]), "T"),
        (R("{% if u.role == \"admin\" %}A{% elif u.role != 'x' %}B{% endif %}", u={"role": "dev"}), "B"),
    ]),
    ("for", [
        (R("{% for x in xs %}{{ x }},{% endfor %}", xs=[1, 2, 3]), "1,2,3,"),
        (R("{% for x in xs %}{{ loop.index }}/{{ loop.length }}{% if not loop.last %} {% endif %}{% endfor %}", xs="ab"), "1/2 2/2"),
        (R("{% for x in xs %}x{% else %}empty{% endfor %}", xs=[]), "empty"),
        (R("{% for k, v in ps %}{{ k }}={{ v }};{% endfor %}", ps=[("a", 1), ("b", 2)]), "a=1;b=2;"),
        (R("{% for x in xs %}{% endfor %}[{{ x }}]", xs=[1]), "[]"),
    ]),
    ("nesting", [
        (R("{% for r in rows %}{% for c in r %}{{ loop.index0 }}{{ c }}{% endfor %}|{% endfor %}", rows=[["a", "b"], ["c"]]), "0a1b|0c|"),
        (R("{% for u in us %}{% if u.on %}{{ u.n|upper }}{% if loop.first %}!{% endif %}{% endif %}{% endfor %}",
           us=[{"n": "a", "on": 1}, {"n": "b", "on": 0}, {"n": "c", "on": 1}]), "A!C"),
        (R("{% for o in outer %}{% for i in inner %}{{ loop.index }}{% endfor %}{{ loop.index }} {% endfor %}", outer=[1, 2], inner=[1, 2]), "121 122 "),
    ]),
    ("whitespace control", [
        (R("<ul>\n  {%- for x in xs %}\n  <li>{{ x }}</li>\n  {%- endfor %}\n</ul>", xs=[1, 2]), "<ul>\n  <li>1</li>\n  <li>2</li>\n</ul>"),
        (R("a  {{- ' b ' -}}  c"), "a b c"),
        (R("x {#- c -#} y"), "xy"),
    ]),
    ("errors", [
        E("ok\n{% frobnicate %}", 2, "unknown tag 'frobnicate'"),
        E("{% if a %}\nx\n{% endfor %}", 3, "unexpected 'endfor'"),
        E("a\n{% for x in y %}\nno end", 2, "unclosed 'for'"),
        E("{% if a %}{% if b %}{% endif %}", 1, "unclosed 'if'"),
        E("line1\nline2 {{ x ", 2, "unclosed tag"),
        E("{{ x|bogus }}", 1, "unknown filter 'bogus'"),
        E("{% else %}", 1, "unexpected 'else'"),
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
