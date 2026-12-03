import pytest
from solution import chunk


def test_basic():
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


def test_exact():
    assert chunk([1, 2, 3, 4], 2) == [[1, 2], [3, 4]]


def test_fill():
    assert chunk([1, 2, 3], 2, pad=0, fill=True) == [[1, 2], [3, 0]]
    assert chunk([1, 2, 3], 5, fill=True) == [[1, 2, 3, None, None]]


def test_fill_exact_no_padding():
    assert chunk([1, 2], 2, pad=9, fill=True) == [[1, 2]]


def test_empty():
    assert chunk([], 3) == []
    assert chunk([], 3, fill=True) == []


def test_size_one():
    assert chunk(["a", "b"], 1) == [["a"], ["b"]]


@pytest.mark.parametrize("size", [0, -1])
def test_bad_size(size):
    with pytest.raises(ValueError):
        chunk([1], size)


def test_input_unchanged():
    data = [1, 2, 3]
    chunk(data, 2, pad=0, fill=True)
    assert data == [1, 2, 3]
