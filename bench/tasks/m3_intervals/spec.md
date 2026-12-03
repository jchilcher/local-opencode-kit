Write a Python function `merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]`.

Each interval `(start, end)` is closed: it covers every integer from start to end inclusive. Merge intervals that overlap or that are adjacent (end of one plus 1 equals start of the next, e.g. `(1, 3)` and `(4, 6)` merge to `(1, 6)`). Return the merged intervals as tuples sorted by start. The input may be unsorted and may contain duplicates. Raise `ValueError` if any interval has start greater than end. An empty input returns `[]`. Do not modify the input.
