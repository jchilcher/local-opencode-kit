import pytest
from solution import rle_encode, rle_decode


def test_encode():
    assert rle_encode("aaabcc") == "a3b1c2"
    assert rle_encode("") == ""
    assert rle_encode("z") == "z1"


def test_encode_long_run():
    assert rle_encode("q" * 15 + "r") == "q15r1"


def test_decode():
    assert rle_decode("a3b1c2") == "aaabcc"
    assert rle_decode("x12") == "x" * 12
    assert rle_decode("") == ""


def test_round_trip():
    for s in ["hello  world", "  ", "abcabc", "mmmmmmmmmmmmn!!"]:
        assert rle_decode(rle_encode(s)) == s


@pytest.mark.parametrize("bad", ["a", "a3b", "a0", "3a", "a3 "])
def test_decode_errors(bad):
    with pytest.raises(ValueError):
        rle_decode(bad)
