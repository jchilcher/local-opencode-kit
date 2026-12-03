def _order(deps):
    nodes = set(deps)
    for ds in deps.values():
        nodes.update(ds)
    req = {n: set(deps.get(n, ())) for n in nodes}
    users = {n: [] for n in nodes}
    for n, ds in req.items():
        for d in ds:
            users[d].append(n)
    left = {n: len(ds) for n, ds in req.items()}
    ready = sorted(n for n in nodes if left[n] == 0)
    order = []
    while ready:
        n = ready.pop()
        order.append(n)
        for u in users[n]:
            left[u] -= 1
            if left[u] == 0:
                ready.append(u)
    if len(order) != len(nodes):
        raise ValueError("cycle")
    return order, req


def parallel_levels(deps):
    order, req = _order(deps)
    level = {}
    for n in order:
        level[n] = 1 + max((level[d] for d in req[n]), default=-1)
    out = [[] for _ in range(max(level.values(), default=-1) + 1)]
    for n, lv in level.items():
        out[lv].append(n)
    return [sorted(x) for x in out]


def makespan(deps, durations):
    order, req = _order(deps)
    missing = [n for n in order if n not in durations]
    if missing:
        raise ValueError(f"no duration for {missing}")
    finish = {}
    for n in order:
        finish[n] = durations[n] + max((finish[d] for d in req[n]), default=0)
    return max(finish.values(), default=0)
