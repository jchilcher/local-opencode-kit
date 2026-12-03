Write two Python functions for Roman numerals (standard subtractive form, I V X L C D M).

`to_roman(n: int) -> str`: convert 1..3999 to the canonical numeral (4 is `IV`, 9 is `IX`, 40 is `XL`, 90 is `XC`, 400 is `CD`, 900 is `CM`). Raise `ValueError` for any other integer.

`from_roman(s: str) -> int`: convert a numeral back. Accept only canonical numerals, in uppercase: the input must be exactly the string that `to_roman` would produce for that value. Raise `ValueError` otherwise (for example `"IIII"`, `"VX"`, `"IC"`, `"MMMM"`, `""`, `"iv"`).
