# iniparse

Write `iniparse.py`, a single-file INI parser using only the Python 3 standard library.

## API
- `parse(text: str) -> dict`: returns `{section_name: {key: value}}`. All keys and values are `str`.
- `dumps(data: dict) -> str`: writes a dict of sections back to INI text.
- `class IniError(Exception)` with attributes `line` (1-based int) and `message` (str). `str(error)` is `"line N: message"`.

## Rules
1. A section header is `[name]` on its own line. A line `key = value` belongs to the current section. Whitespace around the section name, key and value is trimmed.
2. Blank lines are ignored. A line whose first non-space character is `;` or `#` is a comment and is ignored.
3. Keys that appear before any section header go into the section named `""` (empty string). That section only exists in the result if it has at least one key.
4. An inline comment is a `;` or `#` that is preceded by whitespace, outside quotes. It and everything after it are removed from the value. A `;` or `#` with no whitespace before it is part of the value (`a=b;c` gives `b;c`).
5. A value that starts with a double quote is a quoted value. It ends at the next unescaped double quote. Inside quotes, whitespace and `;` `#` are kept literally, and the escapes `\n`, `\t`, `\"` and `\\` are decoded. After the closing quote only whitespace or a comment may follow.
6. A repeated key in the same section keeps the last value. A repeated section header merges into the existing section.
7. Line continuation: if an unquoted value ends with a backslash as its last character, the next line is appended to the value (the backslash is removed, and the leading whitespace of the next line is trimmed). Several continuation lines are allowed.
8. Errors: raise `IniError` for a non-blank, non-comment line that has no `=` and is not a section header (`message` = `"expected key=value"`), for a section header without a closing `]` (`"unclosed section"`), and for a quoted value without a closing quote (`"unterminated quote"`). `line` is the 1-based line number where the logical line starts.
9. `dumps(data)` writes sections as `[name]` followed by `key = value` lines, with a blank line between sections. The `""` section is written first without a header. Values containing `;` `#` a leading or trailing space, a newline, a tab, a double quote or a backslash are written as quoted values with the escapes from rule 5. `parse(dumps(d))` must equal `d` for any dict of str to dict of str to str (keys are simple: letters, digits, underscore).
