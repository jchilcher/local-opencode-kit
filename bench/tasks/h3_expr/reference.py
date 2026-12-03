import re

TOKEN = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+)|(\*\*|[-+*/()]))")


def _tokens(expr):
    pos, out = 0, []
    expr = expr.rstrip()
    while pos < len(expr):
        m = TOKEN.match(expr, pos)
        if not m:
            raise ValueError(f"bad character at {pos}")
        out.append(("num", float(m.group(1))) if m.group(1) else ("op", m.group(2)))
        pos = m.end()
    return out


def evaluate(expr):
    toks = _tokens(expr)
    pos = 0

    def peek():
        return toks[pos] if pos < len(toks) else (None, None)

    def take(op):
        nonlocal pos
        if peek() == ("op", op):
            pos += 1
            return True
        return False

    def atom():
        nonlocal pos
        kind, val = peek()
        if kind == "num":
            pos += 1
            return val
        if take("("):
            v = sum_()
            if not take(")"):
                raise ValueError("missing )")
            return v
        raise ValueError("expected a number or (")

    def power():
        base = atom()
        if take("**"):
            return base ** unary()
        return base

    def unary():
        if take("-"):
            return -unary()
        if take("+"):
            return unary()
        return power()

    def product():
        v = unary()
        while True:
            if take("*"):
                v *= unary()
            elif take("/"):
                d = unary()
                if d == 0:
                    raise ZeroDivisionError("division by zero")
                v /= d
            else:
                return v

    def sum_():
        v = product()
        while True:
            if take("+"):
                v += product()
            elif take("-"):
                v -= product()
            else:
                return v

    if not toks:
        raise ValueError("empty")
    v = sum_()
    if pos != len(toks):
        raise ValueError("unexpected token")
    return v
