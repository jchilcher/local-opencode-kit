"""Reference solution (kept outside the seed repo; used only to validate the ladder)."""
import re


class IniError(Exception):
    def __init__(self, line, message):
        super().__init__(f"line {line}: {message}")
        self.line = line
        self.message = message


ESC = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


def _strip_comment(v):
    return re.split(r"\s[;#]", " " + v, 1)[0][1:].rstrip() if re.search(r"\s[;#]", " " + v) else v.strip()


def _quoted(v, ln):
    out, i = [], 1
    while i < len(v):
        ch = v[i]
        if ch == "\\" and i + 1 < len(v):
            out.append(ESC.get(v[i + 1], "\\" + v[i + 1]))
            i += 2
            continue
        if ch == '"':
            rest = v[i + 1:].strip()
            if rest and not (rest[0] in ";#"):
                raise IniError(ln, "unterminated quote")
            return "".join(out)
        out.append(ch)
        i += 1
    raise IniError(ln, "unterminated quote")


def parse(text):
    lines = text.split("\n")
    data, cur, i = {}, "", 0
    while i < len(lines):
        ln, raw = i + 1, lines[i].strip()
        i += 1
        if not raw or raw[0] in ";#":
            continue
        if raw[0] == "[":
            if "]" not in raw:
                raise IniError(ln, "unclosed section")
            cur = raw[1:raw.index("]")].strip()
            data.setdefault(cur, {})
            continue
        if "=" not in raw:
            raise IniError(ln, "expected key=value")
        key, val = raw.split("=", 1)
        key, val = key.strip(), val.strip()
        if val.startswith('"'):
            data.setdefault(cur, {})[key] = _quoted(val, ln)
            continue
        val = _strip_comment(val)
        while val.endswith("\\") and i < len(lines):
            val = val[:-1] + _strip_comment(lines[i].strip())
            i += 1
        data.setdefault(cur, {})[key] = val
    if "" in data and not data[""]:
        del data[""]
    return data


def _fmt(v):
    if v == "" or not (any(c in v for c in ';#\n\t"\\') or v != v.strip()):
        return v
    esc = v.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t")
    return f'"{esc}"'


def dumps(data):
    blocks = []
    for name in sorted(data, key=lambda n: (n != "", )):
        body = "".join(f"{k} = {_fmt(v)}\n" for k, v in data[name].items())
        blocks.append(body if name == "" else f"[{name}]\n{body}")
    return "\n".join(blocks)
