import pytest
from solution import is_valid_ipv4


@pytest.mark.parametrize("s", ["0.0.0.0", "203.0.113.20", "255.255.255.255", "1.2.3.4", "10.0.0.1"])
def test_valid(s):
    assert is_valid_ipv4(s) is True


@pytest.mark.parametrize("s", ["256.1.1.1", "1.2.3", "1.2.3.4.5", "01.2.3.4", "1.2.3.-4", "1.2..4",
                               " 1.2.3.4", "1.2.3.4 ", "a.b.c.d", "1.2.3.4\n", "", "1.2.3.0x1",
                               "1.2.3.+4", "1.2.3.٣", "1234.1.1.1"])
def test_invalid(s):
    assert is_valid_ipv4(s) is False
