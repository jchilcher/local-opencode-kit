import pytest
from solution import parallel_levels, makespan

DEPS = {"deploy": ["test", "build"], "test": ["build"], "build": ["fetch", "configure"], "docs": ["fetch"]}


def test_levels():
    assert parallel_levels(DEPS) == [["configure", "fetch"], ["build", "docs"], ["test"], ["deploy"]]


def test_levels_longest_path_not_first_seen():
    assert parallel_levels({"c": ["a", "b"], "b": ["a"]}) == [["a"], ["b"], ["c"]]


def test_levels_empty_and_isolated():
    assert parallel_levels({}) == []
    assert parallel_levels({"z": [], "a": []}) == [["a", "z"]]


def test_duplicates_ok():
    assert parallel_levels({"b": ["a", "a"]}) == [["a"], ["b"]]


@pytest.mark.parametrize("deps", [{"a": ["a"]}, {"a": ["b"], "b": ["c"], "c": ["a"]}, {"x": [], "a": ["b"], "b": ["a"]}])
def test_cycles(deps):
    with pytest.raises(ValueError):
        parallel_levels(deps)
    with pytest.raises(ValueError):
        makespan(deps, {k: 1 for k in "abcx"})


def test_makespan():
    dur = {"fetch": 2, "configure": 1, "build": 5, "test": 3, "deploy": 1, "docs": 10}
    assert makespan(DEPS, dur) == 12
    dur["docs"] = 20
    assert makespan(DEPS, dur) == 22


def test_makespan_empty_and_missing():
    assert makespan({}, {}) == 0
    with pytest.raises(ValueError):
        makespan({"b": ["a"]}, {"b": 1})


def test_long_chain():
    n = 5000
    deps = {f"t{i}": [f"t{i - 1}"] for i in range(1, n)}
    levels = parallel_levels(deps)
    assert len(levels) == n and levels[0] == ["t0"] and levels[-1] == [f"t{n - 1}"]
    assert makespan(deps, {f"t{i}": 2 for i in range(n)}) == 2 * n
