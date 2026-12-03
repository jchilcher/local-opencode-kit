import re

ESC = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


def _quoted(raw):
    s = raw.lstrip()
    out, i = [], 1
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] in ESC:
            out.append(ESC[s[i + 1]])
            i += 2
            continue
        if ch == '"':
            rest = s[i + 1:]
            if rest.strip() and not re.match(r"\s+[;#]", rest):
                raise ValueError("text after closing quote")
            return "".join(out)
        out.append(ch)
        i += 1
    raise ValueError("unterminated quote")


def parse_ini(text):
    result, section = {}, ""
    for line in text.splitlines():
        s = line.strip()
        if not s or s[0] in ";#":
            continue
        if s.startswith("["):
            if not s.endswith("]"):
                raise ValueError("unclosed section")
            section = s[1:-1].strip()
            result.setdefault(section, {})
            continue
        if "=" not in s:
            raise ValueError("expected key=value")
        key, raw = s.split("=", 1)
        if raw.lstrip().startswith('"'):
            value = _quoted(raw)
        else:
            m = re.search(r"\s[;#]", raw)
            value = (raw[:m.start()] if m else raw).strip()
        result.setdefault(section, {})[key.strip()] = value
    return result
