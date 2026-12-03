Write a Python function `slugify(text: str) -> str`.

Rules:
- Convert to lowercase.
- Every run of one or more characters that are not ASCII letters or digits becomes a single `-`.
- Remove `-` from the start and end of the result.
- Non-ASCII letters (for example `é`) count as "not ASCII letters or digits".
- An input with no ASCII letters or digits returns the empty string.

Examples: `slugify("Hello, World!")` returns `"hello-world"`; `slugify("  a__b  ")` returns `"a-b"`.
