Write a Python function `is_valid_ipv4(s: str) -> bool`.

Return True only if `s` is a dotted-decimal IPv4 address:
- exactly four parts separated by `.`;
- each part is 1 to 3 ASCII digits (no signs, spaces or other characters);
- each part is between 0 and 255;
- a part with more than one digit must not start with `0` (so `"01"` is invalid, `"0"` is valid).

No surrounding whitespace is allowed. Do not use the `ipaddress` module.
