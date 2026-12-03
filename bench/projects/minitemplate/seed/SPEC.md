# minitemplate

Write `minitemplate.py`, a single-file template engine using only the Python 3 standard library.

## API
- `render(source: str, context: dict) -> str`
- `class TemplateSyntaxError(Exception)` with attributes `line` (1-based int) and `message` (str); `str(error)` is `"line N: message"`.

## Syntax
1. Text outside tags is copied unchanged. Tags: `{{ expr }}` output, `{% stmt %}` statement, `{# ... #}` comment (removed, may span lines).
2. Names are looked up in the context. `a.b` looks up key `b` if `a` is a dict, else attribute `b`. `a.0` is index 0 of a list. An undefined name or missing key/attribute renders as an empty string (and is falsy). Literals: integers, double- or single-quoted strings, `true`, `false`, `none`.
3. Output escaping: the result of `{{ }}` is converted with `str()` (`none` and undefined -> empty string) and HTML-escaped: `&` `<` `>` `"` `'` become `&amp;` `&lt;` `&gt;` `&quot;` `&#39;`. The filter `safe` (last in the chain) turns escaping off for that output.
4. Filters: `expr|name` or `expr|name(arg)`, chained left to right: `upper`, `lower`, `title` (str.title), `length`, `default(x)` (x when the value is undefined, none or empty string), `join(sep)`, `first`, `last`, `round` (to int, Python round), `trim`, `safe`.
5. Expressions in `if`: comparisons `==` `!=` `<` `>` `<=` `>=`, membership `in` and `not in`, `not`, `and`, `or`, parentheses. Precedence from low to high: `or`, `and`, `not`, comparison/membership. Filters may be used inside expressions (`items|length > 2`).
6. `{% if expr %} ... {% elif expr %} ... {% else %} ... {% endif %}`; `elif` and `else` optional; blocks nest.
7. `{% for x in expr %} ... {% else %} ... {% endfor %}`: the else block renders when the sequence is empty. `for k, v in d.items` is not required; `for a, b in pairs` unpacks 2-tuples. Inside the loop, `loop.index` (1-based), `loop.index0`, `loop.first`, `loop.last`, `loop.length`. The loop variable does not leak after `endfor`. Loops nest (an inner `loop` shadows the outer).
8. Whitespace control: `{%-` / `{{-` / `{#-` strips all whitespace (including newlines) immediately before the tag; `-%}` / `-}}` / `-#}` strips all whitespace immediately after it.
9. Errors (`TemplateSyntaxError`, `line` = line where the offending tag starts): unknown statement -> `"unknown tag 'name'"`; `endif`/`endfor`/`elif`/`else` without a matching block -> `"unexpected 'name'"`; an `if`/`for` block not closed at the end -> `"unclosed 'if'"` / `"unclosed 'for'"`; a tag not closed -> `"unclosed tag"`; an unknown filter -> `"unknown filter 'name'"`.
