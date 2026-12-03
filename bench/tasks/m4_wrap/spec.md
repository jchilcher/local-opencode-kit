Write a Python function `wrap(text: str, width: int) -> list[str]` that word-wraps text greedily.

- Words are maximal runs of non-whitespace characters; any whitespace (spaces, tabs, newlines) only separates words.
- Build lines from left to right: put as many words on a line as fit, separated by single spaces, with line length at most `width`.
- A word longer than `width` is split into pieces: it starts on a new line (unless the current line is empty), and every piece except the last has exactly `width` characters; the last piece starts a line that may then receive further words.
- No line has leading or trailing spaces. Text with no words returns `[]`.
- Raise `ValueError` if `width` is less than 1.
- Do not use the `textwrap` module.

Example: `wrap("the quick brown fox", 10)` returns `["the quick", "brown fox"]`.
