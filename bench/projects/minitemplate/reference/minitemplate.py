"""Reference implementation for the minitemplate ladder (not given to the agents)."""
import re


class TemplateSyntaxError(Exception):
    def __init__(self, line, message):
        super().__init__(f"line {line}: {message}")
        self.line, self.message = line, message


class _Undef:
    def __str__(self):
        return ""

    def __bool__(self):
        return False


UNDEF = _Undef()
ESC = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}
FILTERS = {
    "upper": lambda v: str(v).upper(), "lower": lambda v: str(v).lower(), "title": lambda v: str(v).title(),
    "length": lambda v: len(v), "default": lambda v, d="": d if v is UNDEF or v is None or v == "" else v,
    "join": lambda v, s="": s.join(str(x) for x in v), "first": lambda v: v[0], "last": lambda v: v[-1],
    "round": lambda v: round(v), "trim": lambda v: str(v).strip(), "safe": lambda v: v,
}


def _tokens(src):
    """Yield (kind, text, line): kind in text/out/stmt; applies whitespace control and drops comments."""
    out, pos, line = [], 0, 1
    pat = re.compile(r"\{\{|\{%|\{#")
    while True:
        mo = pat.search(src, pos)
        if not mo:
            out.append(["text", src[pos:], line])
            break
        out.append(["text", src[pos:mo.start()], line])
        line += src.count("\n", pos, mo.start())
        start, opener = mo.start(), mo.group()
        closer = {"{{": "}}", "{%": "%}", "{#": "#}"}[opener]
        end = src.find(closer, mo.end())
        if end < 0:
            raise TemplateSyntaxError(line, "unclosed tag")
        inner = src[mo.end():end]
        lstrip = inner.startswith("-")
        rstrip = inner.endswith("-")
        inner = inner[1 if lstrip else 0:len(inner) - (1 if rstrip else 0)].strip()
        if lstrip:
            out[-1][1] = out[-1][1].rstrip()
        kind = {"{{": "out", "{%": "stmt", "{#": "comment"}[opener]
        out.append([kind, inner, line, rstrip])
        line += src.count("\n", start, end)
        pos = end + 2
    res, strip_next = [], False
    for t in out:
        if t[0] == "text":
            txt = t[1].lstrip() if strip_next else t[1]
            strip_next = False
            if txt:
                res.append(("text", txt, t[2]))
        else:
            strip_next = t[3]
            if t[0] != "comment":
                res.append((t[0], t[1], t[2]))
    return res


TOK = re.compile(r"\s*(?:(\d+)|('[^']*'|\"[^\"]*\")|(==|!=|<=|>=|<|>|\(|\)|\||,|\.)|([A-Za-z_][A-Za-z_0-9]*))")


class _Expr:
    def __init__(self, text, line):
        self.toks, self.i, self.line = [], 0, line
        pos = 0
        text = text.strip()
        while pos < len(text):
            mo = TOK.match(text, pos)
            if not mo or mo.end() == pos:
                raise TemplateSyntaxError(line, "invalid expression")
            num, s, op, name = mo.groups()
            self.toks.append(("num", int(num)) if num else ("str", s[1:-1]) if s else ("op", op) if op else ("name", name))
            pos = mo.end()

    def peek(self, *vals):
        t = self.toks[self.i] if self.i < len(self.toks) else (None, None)
        return t if not vals or t[1] in vals else None

    def take(self):
        t = self.toks[self.i]
        self.i += 1
        return t

    def parse(self):
        node = self.p_or()
        return node

    def p_or(self):
        n = self.p_and()
        while self.peek("or"):
            self.take(); n = ("or", n, self.p_and())
        return n

    def p_and(self):
        n = self.p_not()
        while self.peek("and"):
            self.take(); n = ("and", n, self.p_not())
        return n

    def p_not(self):
        if self.peek("not"):
            self.take()
            return ("not", self.p_not())
        return self.p_cmp()

    def p_cmp(self):
        n = self.p_filter()
        t = self.peek("==", "!=", "<", ">", "<=", ">=", "in", "not")
        if t:
            op = self.take()[1]
            if op == "not":
                if not self.peek("in"):
                    raise TemplateSyntaxError(self.line, "invalid expression")
                self.take(); op = "not in"
            n = ("cmp", op, n, self.p_filter())
        return n

    def p_filter(self):
        n = self.p_atom()
        while self.peek("|"):
            self.take()
            name = self.take()[1]
            if name not in FILTERS:
                raise TemplateSyntaxError(self.line, f"unknown filter '{name}'")
            args = []
            if self.peek("("):
                self.take()
                while not self.peek(")"):
                    args.append(self.p_or())
                    if self.peek(","):
                        self.take()
                self.take()
            n = ("filter", name, n, args)
        return n

    def p_atom(self):
        kind, val = self.take()
        if val == "(" and kind == "op":
            n = self.p_or(); self.take(); return n
        if kind in ("num", "str"):
            return ("lit", val)
        if val in ("true", "false", "none"):
            return ("lit", {"true": True, "false": False, "none": None}[val])
        n = ("name", val)
        while self.peek("."):
            self.take()
            k, v = self.take()
            n = ("attr", n, v)
        return n


def _ev(n, ctx):
    k = n[0]
    if k == "lit":
        return n[1]
    if k == "name":
        for scope in reversed(ctx):
            if n[1] in scope:
                return scope[n[1]]
        return UNDEF
    if k == "attr":
        base = _ev(n[1], ctx)
        key = n[2]
        if isinstance(base, dict):
            return base.get(key, UNDEF)
        if isinstance(key, int) or (isinstance(key, str) and key.isdigit()):
            try:
                return base[int(key)]
            except Exception:
                return UNDEF
        return getattr(base, key, UNDEF) if base is not UNDEF else UNDEF
    if k == "or":
        return _ev(n[1], ctx) or _ev(n[2], ctx)
    if k == "and":
        return _ev(n[1], ctx) and _ev(n[2], ctx)
    if k == "not":
        return not _ev(n[1], ctx)
    if k == "cmp":
        a, b = _ev(n[2], ctx), _ev(n[3], ctx)
        try:
            return {"==": lambda: a == b, "!=": lambda: a != b, "<": lambda: a < b, ">": lambda: a > b,
                    "<=": lambda: a <= b, ">=": lambda: a >= b, "in": lambda: a in b, "not in": lambda: a not in b}[n[1]]()
        except TypeError:
            return False
    if k == "filter":
        return FILTERS[n[1]](_ev(n[2], ctx), *[_ev(x, ctx) for x in n[3]])


def _parse(tokens):
    root, stack = [], []
    cur = root
    for kind, text, line in tokens:
        if kind == "text":
            cur.append(("text", text))
        elif kind == "out":
            e = _Expr(text, line).parse()
            cur.append(("out", e))
        else:
            word = text.split()[0] if text.split() else ""
            rest = text[len(word):].strip()
            if word == "if":
                node = ["if", [(_Expr(rest, line).parse(), [])], None, line]
                cur.append(node); stack.append(node); cur = node[1][0][1]
            elif word == "elif":
                if not stack or stack[-1][0] != "if" or stack[-1][2] is not None:
                    raise TemplateSyntaxError(line, "unexpected 'elif'")
                stack[-1][1].append((_Expr(rest, line).parse(), [])); cur = stack[-1][1][-1][1]
            elif word == "else":
                if not stack or stack[-1][2] is not None:
                    raise TemplateSyntaxError(line, "unexpected 'else'")
                stack[-1][2] = []; cur = stack[-1][2]
            elif word == "for":
                mo = re.match(r"^([A-Za-z_]\w*)(?:\s*,\s*([A-Za-z_]\w*))?\s+in\s+(.+)$", rest)
                if not mo:
                    raise TemplateSyntaxError(line, "invalid for")
                node = ["for", (mo.group(1), mo.group(2), _Expr(mo.group(3), line).parse(), []), None, line]
                cur.append(node); stack.append(node); cur = node[1][3]
            elif word in ("endif", "endfor"):
                if not stack or stack[-1][0] != word[3:]:
                    raise TemplateSyntaxError(line, f"unexpected '{word}'")
                stack.pop()
                cur = _current(stack, root)
            else:
                raise TemplateSyntaxError(line, f"unknown tag '{word}'")
    if stack:
        raise TemplateSyntaxError(stack[0][3] if False else stack[-1][3], f"unclosed '{stack[-1][0]}'") if len(stack) == 1 else \
            TemplateSyntaxError(stack[0][3], f"unclosed '{stack[0][0]}'")
    return root


def _current(stack, root):
    if not stack:
        return root
    top = stack[-1]
    if top[2] is not None:
        return top[2]
    return top[1][-1][1] if top[0] == "if" else top[1][3]


def _run(nodes, ctx, out):
    for n in nodes:
        if n[0] == "text":
            out.append(n[1])
        elif n[0] == "out":
            e = n[1]
            safe = e[0] == "filter" and e[1] == "safe"
            v = _ev(e, ctx)
            s = "" if v is None or v is UNDEF else str(v)
            out.append(s if safe else "".join(ESC.get(c, c) for c in s))
        elif n[0] == "if":
            for cond, body in n[1]:
                if _ev(cond, ctx):
                    _run(body, ctx, out)
                    break
            else:
                if n[2] is not None:
                    _run(n[2], ctx, out)
        elif n[0] == "for":
            a, b, expr, body = n[1]
            seq = _ev(expr, ctx)
            seq = list(seq) if seq is not UNDEF and seq is not None else []
            if not seq:
                if n[2] is not None:
                    _run(n[2], ctx, out)
                continue
            for i, item in enumerate(seq):
                scope = {"loop": {"index": i + 1, "index0": i, "first": i == 0, "last": i == len(seq) - 1, "length": len(seq)}}
                if b:
                    scope[a], scope[b] = item
                else:
                    scope[a] = item
                ctx.append(scope)
                _run(body, ctx, out)
                ctx.pop()


def render(source, context):
    tree = _parse(_tokens(source))
    out = []
    _run(tree, [dict(context)], out)
    return "".join(out)
