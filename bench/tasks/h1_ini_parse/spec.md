Write a Python function `parse_ini(text: str) -> dict` that parses INI text into `{section_name: {key: value}}`. All keys and values are `str`. Use only the standard library and do not use `configparser`.

Rules:
1. A section header is `[name]` on its own line. A line `key = value` belongs to the current section. Whitespace around the section name, the key and the value is trimmed. Keys are case-sensitive. A section with no keys still appears as an empty dict.
2. Blank lines are ignored. A line whose first non-space character is `;` or `#` is a comment and is ignored.
3. Keys before any section header go into the section named `""` (empty string). That section only exists in the result if it has at least one key.
4. The line is split at the first `=`. An inline comment is a `;` or `#` that is preceded by a whitespace character (counting the whitespace right after the `=`), outside quotes. It and everything after it are removed from the value. A `;` or `#` with no whitespace before it is part of the value: `a=b;c` gives `b;c`, but `a = ;c` gives `""`.
5. A value that starts with a double quote (after trimming) is a quoted value. It ends at the next unescaped double quote. Inside quotes, whitespace, `;` and `#` are kept literally, and the escapes `\n`, `\t`, `\"` and `\\` are decoded to newline, tab, `"` and `\`. After the closing quote only whitespace, or whitespace followed by a comment, may follow.
6. A repeated key in the same section keeps the last value. A repeated section header merges into the existing section.
7. Raise `ValueError` for: a non-blank, non-comment line that is not a section header and has no `=`; a line that starts with `[` but has no closing `]` at its end; a quoted value without a closing quote; anything other than whitespace or a comment after a closing quote.

Example:
```
g = 1
[server]
host = example.com   ; main host
motd = "  hi ; there  "
```
returns `{"": {"g": "1"}, "server": {"host": "example.com", "motd": "  hi ; there  "}}`.
