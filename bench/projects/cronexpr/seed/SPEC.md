# cronexpr

Write `cronexpr.py`, a single-file cron expression library using only the Python 3 standard library.

## API
- `parse(expr: str) -> Cron`
- `Cron.minutes`, `Cron.hours`, `Cron.days`, `Cron.months`, `Cron.weekdays`: sorted lists of ints, the values each field allows.
- `Cron.matches(dt: datetime.datetime) -> bool`: True if the expression fires at that minute (seconds are ignored).
- `Cron.next(after: datetime.datetime) -> datetime.datetime`: the first firing time strictly after `after`, with seconds and microseconds 0. Naive datetimes only.
- `class CronError(Exception)` with attributes `field` and `message`; `str(error)` is `"<field>: <message>"`.

## Rules
1. Five fields separated by whitespace: minute (0-59), hour (0-23), day of month (1-31), month (1-12), day of week (0-6, 0 = Sunday; 7 is also accepted and means Sunday).
2. A field is a comma-separated list of items. An item is `*`, a number `n`, or a range `a-b` (a <= b). Any item may have a step `/s` (s >= 1): `*/s` steps over the whole field, `a-b/s` over the range, and `n/s` means `n-max/s`.
3. Month names `jan`..`dec` and weekday names `sun`..`sat` are accepted anywhere a number is, case-insensitive (also in ranges, e.g. `mon-fri`).
4. Aliases replace the whole expression: `@yearly` and `@annually` = `0 0 1 1 *`, `@monthly` = `0 0 1 * *`, `@weekly` = `0 0 * * 0`, `@daily` and `@midnight` = `0 0 * * *`, `@hourly` = `0 * * * *`.
5. Day matching: if both the day-of-month and day-of-week fields are restricted (their text is not `*`), a day matches when EITHER matches. Otherwise both must match (an unrestricted field always matches).
6. `next()` must find dates up to 5 years ahead (for example `0 0 29 2 *` waits for a leap year). If there is none within 5 years (e.g. `0 0 31 2 *`), raise `CronError("expr", "no match within 5 years")`.
7. Errors (`field` is `minute`, `hour`, `day`, `month`, `weekday`, or `expr`): wrong number of fields -> `("expr", "expected 5 fields")`; unknown alias -> `("expr", "unknown alias")`; a value outside the field's range -> `(<field>, "value out of range")`; a range with a > b -> `(<field>, "invalid range")`; step 0 or a non-number step -> `(<field>, "invalid step")`; anything else unparsable -> `(<field>, "invalid syntax")`.
