Write a Python function `dump_ini(data: dict) -> str` that serializes `{section_name: {key: value}}` (all `str`) to INI text, for a parser with these rules:

- `[name]` starts a section; `key = value` lines belong to the current section; whitespace around keys and values is trimmed.
- Lines whose first non-space character is `;` or `#` are comments. A `;` or `#` preceded by whitespace starts an inline comment that is removed from an unquoted value.
- A value that starts with `"` is quoted: it ends at the next unescaped `"`, and inside it the escapes `\n`, `\t`, `\"` and `\\` mean newline, tab, `"` and `\`.
- Keys before any section header belong to the section `""`.

Output format, exactly:
1. The `""` section, if it has at least one key, comes first, as `key = value` lines with no header.
2. Then every other section in the dict's order: a `[name]` line followed by its `key = value` lines. A section with no keys is just its header line.
3. Exactly one blank line between consecutive blocks (the global block counts as a block). No blank line at the start.
4. Every line, including the last, ends with `\n`. An empty dict, or a dict whose only section is an empty `""`, gives `""`.
5. A value is written as a quoted value if it is empty, or contains any of `;` `#` `"` `\` a newline or a tab, or has a leading or trailing space. Inside quotes, write `\` as `\\`, `"` as `\"`, newline as `\n` and tab as `\t`. Other values are written as they are.

Section names and keys are simple (letters, digits, underscore). Parsing the output with the rules above must give back exactly `data`.

Example: `dump_ini({"": {"g": "1"}, "a": {"x": "1", "y": " pad"}, "b": {}})` returns `'g = 1\n\n[a]\nx = 1\ny = " pad"\n\n[b]\n'`.
