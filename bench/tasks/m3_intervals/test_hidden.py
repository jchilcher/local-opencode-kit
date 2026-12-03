import pytest
from solution import merge_intervals


def test_overlap():
    assert merge_intervals([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]


def test_adjacent_merge():
    assert merge_intervals([(1, 3), (4, 6)]) == [(1, 6)]


def test_gap_of_one_kept():
    assert merge_intervals([(1, 3), (5, 6)]) == [(1, 3), (5, 6)]


def test_unsorted_and_contained():
    assert merge_intervals([(10, 12), (1, 20), (2, 3)]) == [(1, 20)]


def test_duplicates_and_points():
    assert merge_intervals([(5, 5), (5, 5), (7, 7)]) == [(5, 5), (7, 7)]


def test_negative():
    assert merge_intervals([(-5, -2), (-1, 0)]) == [(-5, 0)]


def test_empty():
    assert merge_intervals([]) == []


def test_bad_interval():
    with pytest.raises(ValueError):
        merge_intervals([(1, 2), (5, 4)])


def test_input_unchanged_and_tuples():
    data = [(4, 6), (1, 3)]
    res = merge_intervals(data)
    assert data == [(4, 6), (1, 3)]
    assert all(isinstance(x, tuple) for x in res)
