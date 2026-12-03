Write two Python functions for run-length encoding.

`rle_encode(text: str) -> str`: replace each run of the same character by the character followed by the run length in decimal, always including the count. `rle_encode("aaabcc")` returns `"a3b1c2"`. The empty string encodes to `""`.

`rle_decode(code: str) -> str`: the inverse. The input is a sequence of (one character, decimal count) pairs, and the character is never a digit. `rle_decode("a3b1c2")` returns `"aaabcc"`; `rle_decode("x12")` returns twelve `x`. Raise `ValueError` if the input is malformed: a pair without a count, a count of 0, or a digit where a character is expected.

The input to `rle_encode` never contains digits.
