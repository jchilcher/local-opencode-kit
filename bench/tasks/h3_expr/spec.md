Write a Python function `evaluate(expr: str) -> float` that evaluates an arithmetic expression. Do not use `eval`, `exec`, `compile` or the `ast` module.

Grammar and semantics:
- Numbers: decimal integers (`42`) and decimals (`3.5`, `.5`, `2.`). No signs inside numbers and no exponent notation.
- Binary operators `+`, `-`, `*`, `/` and `**`, parentheses, and unary `+` and `-`.
- Precedence from lowest to highest: `+ -` (left-associative), then `* /` (left-associative), then unary `+ -`, then `**` (right-associative). As in Python: `-2**2` is `-4`, `2**-1` is `0.5`, `2**3**2` is `512`, `2*-3` is `-6`.
- `/` is true division. Division by zero raises `ZeroDivisionError`.
- Spaces between tokens are allowed and ignored.
- Raise `ValueError` for any malformed input: empty or blank text, unknown characters, unbalanced parentheses, missing operands (`1 +`, `* 2`, `()`), two numbers in a row (`1 2`), or implicit multiplication (`2(3)`).

Return the value as a number (an `int` or a `float` is fine; tests compare with a tolerance of 1e-9).
