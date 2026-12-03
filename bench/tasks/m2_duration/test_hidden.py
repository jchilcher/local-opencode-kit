import pytest
from solution import parse_duration


@pytest.mark.parametrize("s,n", [("1h30m15s", 5415), ("2w", 1209600), ("0s", 0), ("1d", 86400),
                                 ("90m", 5400), ("1w1d1h1m1s", 694861), ("  45s ", 45), ("100h", 360000)])
def test_valid(s, n):
    assert parse_duration(s) == n


@pytest.mark.parametrize("s", ["", "   ", "90", "30m1h", "1h1h", "1H", "1h 30m", "-5s", "+5s", "1.5h",
                               "h", "5x", "1hm", "s1"])
def test_invalid(s):
    with pytest.raises(ValueError):
        parse_duration(s)
