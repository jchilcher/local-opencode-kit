import pytest
from solution import wrap


def test_example():
    assert wrap("the quick brown fox", 10) == ["the quick", "brown fox"]


def test_exact_fit():
    assert wrap("aaaa bbbb", 9) == ["aaaa bbbb"]
    assert wrap("aaaa bbbb", 8) == ["aaaa", "bbbb"]


def test_whitespace_collapse():
    assert wrap("  a\tb\n\nc   ", 80) == ["a b c"]


def test_empty():
    assert wrap("", 5) == []
    assert wrap("   \n ", 5) == []


def test_long_word_split():
    assert wrap("abcdefghij", 4) == ["abcd", "efgh", "ij"]


def test_long_word_after_text_and_continuation():
    assert wrap("hi abcdefghij xy z", 4) == ["hi", "abcd", "efgh", "ij", "xy z"]
    assert wrap("abcdefg h", 4) == ["abcd", "efg", "h"]
    assert wrap("abcdef g", 4) == ["abcd", "ef g"]


def test_width_one():
    assert wrap("ab c", 1) == ["a", "b", "c"]


@pytest.mark.parametrize("w", [0, -3])
def test_bad_width(w):
    with pytest.raises(ValueError):
        wrap("x", w)
