Write a Python function `parse_duration(text: str) -> int` that returns a number of seconds.

The input is one or more `<integer><unit>` parts with no separators, where unit is one of `w` (week, 604800 s), `d` (86400), `h` (3600), `m` (60), `s` (1). Rules:
- Units must appear in that order (w, d, h, m, s), each at most once. `"1h30m"` is valid, `"30m1h"` and `"1h1h"` are not.
- Integers are non-negative decimal without sign. `"0s"` is valid and returns 0.
- Leading and trailing whitespace around the whole string is ignored; whitespace anywhere else is invalid.
- Uppercase units are invalid.
- Raise `ValueError` for anything invalid, including the empty string and a bare number like `"90"`.

Examples: `parse_duration("1h30m15s")` returns `5415`; `parse_duration("2w")` returns `1209600`.
