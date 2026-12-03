def chunk(items, size, pad=None, fill=False):
    if size < 1:
        raise ValueError("size must be >= 1")
    out = [list(items[i:i + size]) for i in range(0, len(items), size)]
    if fill and out and len(out[-1]) < size:
        out[-1] += [pad] * (size - len(out[-1]))
    return out
