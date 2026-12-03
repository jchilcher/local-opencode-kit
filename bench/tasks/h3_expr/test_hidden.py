import inspect
import math
import re

import pytest
import solution
from solution import evaluate


@pytest.mark.parametrize("expr,val", [
    ("1 + 2 * 3", 7), ("(1 + 2) * 3", 9), ("10 / 4", 2.5), ("2 ** 10", 1024), ("-2**2", -4),
    ("(-2)**2", 4), ("2**-1", 0.5), ("2**3**2", 512), ("2*-3", -6), ("--3", 3), ("+-+3", -3),
    ("8 - 3 - 2", 3), ("64 / 4 / 2", 8), (".5 + 2.", 2.5), ("  3.25*4  ", 13), ("((((7))))", 7),
    ("1 - -1", 2), ("2 * (3 + 4) ** 2 / 7 - 1", 13), ("-(2 + 3) * 2", -10), ("0.1 + 0.2", 0.3),
])
def test_values(expr, val):
    assert math.isclose(evaluate(expr), val, rel_tol=1e-9, abs_tol=1e-9)


@pytest.mark.parametrize("expr", ["", "   ", "1 +", "* 2", "()", "1 2", "2(3)", "(1 + 2", "1 + 2)",
                                  "3 $ 4", "1e3", "abs(1)", "2 ** ", "4 // 2", "1..2"])
def test_malformed(expr):
    with pytest.raises(ValueError):
        evaluate(expr)


def test_div_zero():
    with pytest.raises(ZeroDivisionError):
        evaluate("1 / (2 - 2)")


def test_no_eval():
    src = inspect.getsource(solution)
    assert not re.search(r"(?<![\w.])(eval|exec|compile)\s*\(", src)  # re.compile( is fine
    assert not re.search(r"^\s*(import|from)\s+ast\b", src, re.M)
