import random
import re

from solution import dump_ini

ESC = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


def _parse(text):
    """Reference parser for the rules in the spec (same as task h1)."""
    result, section = {}, ""
    for line in text.splitlines():
        s = line.strip()
        if not s or s[0] in ";#":
            continue
        if s.startswith("["):
            assert s.endswith("]"), "unclosed section"
            section = s[1:-1].strip()
            result.setdefault(section, {})
            continue
        assert "=" in s, "expected key=value: %r" % s
        key, raw = s.split("=", 1)
        if raw.lstrip().startswith('"'):
            q, out, i = raw.lstrip(), [], 1
            while True:
                assert i < len(q), "unterminated quote"
                ch = q[i]
                if ch == "\\" and i + 1 < len(q) and q[i + 1] in ESC:
                    out.append(ESC[q[i + 1]])
                    i += 2
                    continue
                if ch == '"':
                    rest = q[i + 1:]
                    assert not rest.strip() or re.match(r"\s+[;#]", rest), "text after quote"
                    break
                out.append(ch)
                i += 1
            value = "".join(out)
        else:
            m = re.search(r"\s[;#]", raw)
            value = (raw[:m.start()] if m else raw).strip()
        result.setdefault(section, {})[key.strip()] = value
    return result


def test_example():
    assert dump_ini({"": {"g": "1"}, "a": {"x": "1", "y": " pad"}, "b": {}}) == 'g = 1\n\n[a]\nx = 1\ny = " pad"\n\n[b]\n'


def test_empty():
    assert dump_ini({}) == ""
    assert dump_ini({"": {}}) == ""


def test_no_global():
    assert dump_ini({"a": {"k": "v"}, "b": {"k": "w"}}) == "[a]\nk = v\n\n[b]\nk = w\n"


def test_global_after_in_dict_order_still_first():
    assert dump_ini({"a": {"k": "v"}, "": {"g": "1"}}) == "g = 1\n\n[a]\nk = v\n"


def test_quoting_rules():
    out = dump_ini({"s": {"a": "x;y", "b": "plain text", "c": "", "d": 'q"t', "e": "b\\s", "f": "l1\nl2",
                          "g": "t\tb", "h": "trail ", "i": "a=b", "j": "#x"}})
    assert out == ('[s]\na = "x;y"\nb = plain text\nc = ""\nd = "q\\"t"\ne = "b\\\\s"\nf = "l1\\nl2"\n'
                   'g = "t\\tb"\nh = "trail "\ni = a=b\nj = "#x"\n')


def test_round_trip_examples():
    data = {"": {"top": "  spaced  "}, "paths": {"win": "C:\\dir\\file", "quote": '"', "both": '\\"'},
            "x": {"semi": "a ; b", "hash": "a # b", "nl": "\n", "end": "ends with \\"}}
    assert _parse(dump_ini(data)) == data


def test_round_trip_random():
    rng = random.Random(1234)
    alphabet = "ab =;#\"\\\n\t[]x"
    for _ in range(300):
        data = {}
        for s in range(rng.randint(0, 3)):
            name = "" if s == 0 and rng.random() < 0.5 else f"sec{s}"
            data[name] = {f"k{i}": "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 8)))
                          for i in range(rng.randint(1, 4))}
        assert _parse(dump_ini(data)) == data, data
