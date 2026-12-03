# semver

Write `semver.py`, a single-file Semantic Versioning 2.0.0 library with npm-style ranges, using only the Python 3 standard library.

## API
- `parse(text: str) -> Version`. `Version` has `major`, `minor`, `patch` (int), `prerelease` (tuple of str and int identifiers), `build` (tuple of str). `str(v)` gives the canonical text.
- Versions compare with `<`, `<=`, `==`, `>`, `>=` by SemVer precedence. Build metadata is ignored for comparison and equality.
- `satisfies(version: str, range: str) -> bool`
- `max_satisfying(versions: list[str], range: str) -> str | None`: the highest version in the list that satisfies the range, as given in the list.
- `class SemverError(ValueError)`: raised for invalid versions and invalid ranges.

## Versions
1. `MAJOR.MINOR.PATCH`, each a non-negative integer without leading zeros (`0` is fine, `01` is invalid). Optional `-prerelease` (dot-separated identifiers of `[0-9A-Za-z-]`, numeric identifiers have no leading zeros) and optional `+build` (dot-separated `[0-9A-Za-z-]` identifiers). A leading `v` or `=` and surrounding whitespace are allowed in `parse` and in ranges.
2. Precedence: compare major, minor, patch numerically. A version with a prerelease is lower than the same version without one. Prerelease identifiers compare left to right: numeric ones numerically, alphanumeric ones in ASCII order, numeric lower than alphanumeric; a shorter list is lower if all preceding identifiers are equal.

## Ranges
3. A range is one or more comparator sets joined by `||`; it matches if any set matches. A set is comparators separated by whitespace; it matches if all match. An empty range or `*` matches any version without a prerelease.
4. Primitive comparators: `<`, `<=`, `>`, `>=`, `=` and a bare version (same as `=`).
5. X-ranges: `*`, `x` or `X` in a part, or a missing part: `1.2.x` = `1.2` = `>=1.2.0 <1.3.0-0`; `1.x` = `1` = `>=1.0.0 <2.0.0-0`. With operators: `>1.2` = `>=1.3.0`, `<=1.2` = `<1.3.0-0`, `>=1.x` = `>=1.0.0`, `<1.x` = `<1.0.0-0`.
6. Tilde: `~1.2.3` = `>=1.2.3 <1.3.0-0`, `~1.2` = `>=1.2.0 <1.3.0-0`, `~1` = `>=1.0.0 <2.0.0-0`.
7. Caret (do not change the left-most non-zero part): `^1.2.3` = `>=1.2.3 <2.0.0-0`, `^0.2.3` = `>=0.2.3 <0.3.0-0`, `^0.0.3` = `>=0.0.3 <0.0.4-0`, `^1.x` = `>=1.0.0 <2.0.0-0`, `^0.x` = `>=0.0.0 <1.0.0-0`.
8. Hyphen: `1.2.3 - 2.3.4` = `>=1.2.3 <=2.3.4`. A partial left side fills zeros (`1.2 - 2.3.4` = `>=1.2.0 <=2.3.4`); a partial right side is an x-range upper bound (`1.2.3 - 2.3` = `>=1.2.3 <2.4.0-0`).
9. Prereleases: a version with a prerelease satisfies a set only if it satisfies every comparator AND at least one comparator in that set has a version with a prerelease and the same major.minor.patch (so `1.2.3-alpha.7` satisfies `>1.2.3-alpha.3` but `3.4.5-alpha.9` does not).
10. Invalid versions in `parse`, or invalid comparators in a range (e.g. `>>1.0.0`, `1.2.3.4`, `~a.b`), raise `SemverError`. `satisfies` with an invalid version raises `SemverError`.
