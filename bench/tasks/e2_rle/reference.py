import re
from itertools import groupby


def rle_encode(text):
    return "".join(f"{ch}{len(list(g))}" for ch, g in groupby(text))


def rle_decode(code):
    out, i = [], 0
    for m in re.finditer(r"(\D)(\d*)", code):
        if m.start() != i or not m.group(2) or int(m.group(2)) == 0:
            raise ValueError(code)
        out.append(m.group(1) * int(m.group(2)))
        i = m.end()
    if i != len(code):
        raise ValueError(code)
    return "".join(out)
