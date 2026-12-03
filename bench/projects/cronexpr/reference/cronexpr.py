"""Reference implementation for the cronexpr ladder (not given to the agents)."""
from datetime import datetime, timedelta

ALIASES = {"@yearly": "0 0 1 1 *", "@annually": "0 0 1 1 *", "@monthly": "0 0 1 * *", "@weekly": "0 0 * * 0",
           "@daily": "0 0 * * *", "@midnight": "0 0 * * *", "@hourly": "0 * * * *"}
FIELDS = [("minute", 0, 59, None), ("hour", 0, 23, None), ("day", 1, 31, None),
          ("month", 1, 12, "jan feb mar apr may jun jul aug sep oct nov dec".split()),
          ("weekday", 0, 7, "sun mon tue wed thu fri sat".split())]


class CronError(Exception):
    def __init__(self, field, message):
        super().__init__(f"{field}: {message}")
        self.field, self.message = field, message


def _num(tok, name, lo, hi, names):
    t = tok.lower()
    if names and t in names:
        return names.index(t) + (1 if name == "month" else 0)
    if not t.isdigit():
        raise CronError(name, "invalid syntax")
    v = int(t)
    if not lo <= v <= hi:
        raise CronError(name, "value out of range")
    return v


def _field(text, name, lo, hi, names):
    out = set()
    for item in text.split(","):
        if not item:
            raise CronError(name, "invalid syntax")
        base, step = item, 1
        if "/" in item:
            base, s = item.split("/", 1)
            if not s.isdigit() or int(s) == 0:
                raise CronError(name, "invalid step")
            step = int(s)
        if base == "*":
            a, b = lo, hi if name != "weekday" else 6
        elif "-" in base:
            x, y = base.split("-", 1)
            a, b = _num(x, name, lo, hi, names), _num(y, name, lo, hi, names)
            if a > b:
                raise CronError(name, "invalid range")
        else:
            a = _num(base, name, lo, hi, names)
            b = (hi if name != "weekday" else 6) if "/" in item else a
        out.update(range(a, b + 1, step))
    if name == "weekday":
        out = {0 if v == 7 else v for v in out}
    return sorted(out)


class Cron:
    def __init__(self, expr):
        expr = expr.strip()
        if expr.startswith("@"):
            if expr.lower() not in ALIASES:
                raise CronError("expr", "unknown alias")
            expr = ALIASES[expr.lower()]
        parts = expr.split()
        if len(parts) != 5:
            raise CronError("expr", "expected 5 fields")
        vals = [_field(p, *f) for p, f in zip(parts, FIELDS)]
        self.minutes, self.hours, self.days, self.months, self.weekdays = vals
        self._dom_r, self._dow_r = parts[2] != "*", parts[4] != "*"

    def _day_ok(self, d):
        dom = d.day in self.days
        dow = (d.weekday() + 1) % 7 in self.weekdays
        if self._dom_r and self._dow_r:
            return dom or dow
        return dom and dow

    def matches(self, dt):
        return (dt.minute in self.minutes and dt.hour in self.hours and dt.month in self.months and self._day_ok(dt))

    def next(self, after):
        t = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
        end = after + timedelta(days=366 * 5 + 2)
        while t <= end:
            if t.month not in self.months or not self._day_ok(t):
                t = (t + timedelta(days=1)).replace(hour=0, minute=0)
                continue
            if t.hour not in self.hours:
                t = (t + timedelta(hours=1)).replace(minute=0)
                continue
            if t.minute in self.minutes:
                return t
            t += timedelta(minutes=1)
        raise CronError("expr", "no match within 5 years")


def parse(expr):
    return Cron(expr)
