"""Reference implementation for the semver ladder (not given to the agents)."""
import functools
import re

ID = r"[0-9A-Za-z-]+"
VER = re.compile(rf"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-({ID}(?:\.{ID})*))?(?:\+({ID}(?:\.{ID})*))?$")
PART = r"(?:0|[1-9]\d*|[xX*])"
PARTIAL = re.compile(rf"^({PART})(?:\.({PART})(?:\.({PART})(?:-({ID}(?:\.{ID})*))?(?:\+({ID}(?:\.{ID})*))?)?)?$")


class SemverError(ValueError):
    pass


@functools.total_ordering
class Version:
    def __init__(self, major, minor, patch, prerelease=(), build=(), text=None):
        self.major, self.minor, self.patch = major, minor, patch
        self.prerelease, self.build = tuple(prerelease), tuple(build)

    def _key(self):
        return (self.major, self.minor, self.patch)

    def __eq__(self, o):
        return self._key() == o._key() and self.prerelease == o.prerelease

    def __lt__(self, o):
        if self._key() != o._key():
            return self._key() < o._key()
        a, b = self.prerelease, o.prerelease
        if a == b:
            return False
        if not a or not b:
            return bool(a)
        for x, y in zip(a, b):
            if x == y:
                continue
            if isinstance(x, int) and isinstance(y, int):
                return x < y
            if isinstance(x, int) != isinstance(y, int):
                return isinstance(x, int)
            return x < y
        return len(a) < len(b)

    def __hash__(self):
        return hash((self._key(), self.prerelease))

    def __str__(self):
        s = f"{self.major}.{self.minor}.{self.patch}"
        if self.prerelease:
            s += "-" + ".".join(map(str, self.prerelease))
        if self.build:
            s += "+" + ".".join(self.build)
        return s


def _ids(text):
    out = []
    for i in text.split("."):
        if i.isdigit():
            if len(i) > 1 and i[0] == "0":
                raise SemverError(f"leading zero in {text!r}")
            out.append(int(i))
        else:
            out.append(i)
    return tuple(out)


def _clean(text):
    t = text.strip()
    t = t.lstrip("=").strip()
    if t[:1] in "vV":
        t = t[1:]
    return t


def parse(text):
    t = _clean(text)
    mm = VER.match(t)
    if not mm:
        raise SemverError(f"invalid version {text!r}")
    pre = _ids(mm.group(4)) if mm.group(4) else ()
    return Version(int(mm.group(1)), int(mm.group(2)), int(mm.group(3)), pre, tuple((mm.group(5) or "").split(".")) if mm.group(5) else ())


def _partial(text):
    t = _clean(text)
    mm = PARTIAL.match(t)
    if not mm:
        raise SemverError(f"invalid comparator {text!r}")
    parts = [None if g is None or g in "xX*" else int(g) for g in mm.group(1, 2, 3)]
    for i in range(1, 3):  # once a part is missing/x, the rest are too
        if parts[i - 1] is None:
            parts[i] = None
    pre = _ids(mm.group(4)) if mm.group(4) else ()
    return parts, pre


def _lo(p, pre=()):
    return Version(p[0] or 0, p[1] or 0, p[2] or 0, pre)


def _upper(p):  # exclusive upper bound for an x-range (p has at least one None)
    if p[0] is None:
        return None
    if p[1] is None:
        return Version(p[0] + 1, 0, 0, (0,))
    return Version(p[0], p[1] + 1, 0, (0,))


def _comparators(tok):
    m_ = re.match(r"^(<=|>=|<|>|=|~|\^)?(.*)$", tok)
    op, rest = m_.group(1) or "", m_.group(2)
    if rest.startswith(("<", ">", "=", "~", "^")) and op:
        raise SemverError(f"invalid comparator {tok!r}")
    p, pre = _partial(rest)
    full = None not in p
    if op == "~":
        if p[0] is None:
            return []
        hi = Version(p[0] + 1, 0, 0, (0,)) if p[1] is None else Version(p[0], p[1] + 1, 0, (0,))
        return [(">=", _lo(p, pre)), ("<", hi)]
    if op == "^":
        if p[0] is None:
            return []
        if p[0] > 0 or p[1] is None:
            hi = Version(p[0] + 1, 0, 0, (0,))
        elif p[1] > 0 or p[2] is None:
            hi = Version(0, p[1] + 1, 0, (0,))
        else:
            hi = Version(0, 0, p[2] + 1, (0,))
        return [(">=", _lo(p, pre)), ("<", hi)]
    if full:
        return [(op or "=", _lo(p, pre))]
    if p[0] is None:
        return [] if op in ("", "=", ">=", "<=") else [("<", Version(0, 0, 0, (0,)))]
    if op in ("", "="):
        return [(">=", _lo(p)), ("<", _upper(p))]
    if op == ">":
        return [(">=", _upper(p).__class__(*(_upper(p)._key())))]
    if op == ">=":
        return [(">=", _lo(p))]
    if op == "<":
        return [("<", Version(*_lo(p)._key(), (0,)))]
    return [("<", _upper(p))]  # <=


def _set(text):
    text = text.strip()
    h = re.match(r"^(\S+)\s+-\s+(\S+)$", text)
    if h:
        lp, lpre = _partial(h.group(1))
        rp, rpre = _partial(h.group(2))
        out = [(">=", _lo(lp, lpre))] if lp[0] is not None else []
        if None in rp:
            if rp[0] is not None:
                out.append(("<", _upper(rp)))
        else:
            out.append(("<=", _lo(rp, rpre)))
        return out
    out = []
    for tok in re.sub(r"(<=|>=|<|>|=|~|\^)\s+", r"\1", text).split():
        out += _comparators(tok)
    return out


def _test(v, op, c):
    return {"=": v == c, "<": v < c, "<=": v <= c, ">": v > c, ">=": v >= c}[op]


def _set_ok(v, comps):
    if not all(_test(v, op, c) for op, c in comps):
        return False
    if v.prerelease:
        return any(c.prerelease and c._key() == v._key() for _, c in comps)
    return True


def satisfies(version, rng):
    v = parse(version)
    sets = [_set(s) for s in rng.split("||")]
    return any(_set_ok(v, s) for s in sets)


def max_satisfying(versions, rng):
    ok = [x for x in versions if satisfies(x, rng)]
    return max(ok, key=parse) if ok else None
