import pytest
from solution import to_roman, from_roman


@pytest.mark.parametrize("n,s", [(1, "I"), (4, "IV"), (9, "IX"), (14, "XIV"), (40, "XL"), (90, "XC"),
                                 (400, "CD"), (944, "CMXLIV"), (1994, "MCMXCIV"), (2024, "MMXXIV"),
                                 (3999, "MMMCMXCIX")])
def test_pairs(n, s):
    assert to_roman(n) == s
    assert from_roman(s) == n


def test_round_trip_all():
    for n in range(1, 4000):
        assert from_roman(to_roman(n)) == n


@pytest.mark.parametrize("n", [0, -5, 4000])
def test_to_roman_range(n):
    with pytest.raises(ValueError):
        to_roman(n)


@pytest.mark.parametrize("s", ["IIII", "VX", "IC", "MMMM", "", "iv", "IIV", "XM", "VV", "ABC", "CMCM"])
def test_from_roman_invalid(s):
    with pytest.raises(ValueError):
        from_roman(s)
