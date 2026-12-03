import re

UNITS = (604800, 86400, 3600, 60, 1)
PAT = re.compile(r"(?:([0-9]+)w)?(?:([0-9]+)d)?(?:([0-9]+)h)?(?:([0-9]+)m)?(?:([0-9]+)s)?")


def parse_duration(text):
    t = text.strip()
    m = PAT.fullmatch(t)
    if not t or not m or all(g is None for g in m.groups()):
        raise ValueError(text)
    return sum(int(g) * u for g, u in zip(m.groups(), UNITS) if g is not None)
