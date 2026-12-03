Write a Python function `chunk(items: list, size: int, pad=None, fill: bool = False) -> list`.

Split `items` into consecutive lists of length `size`, in order. The last chunk may be shorter, unless `fill` is True, in which case it is padded with `pad` up to `size`. An empty input returns `[]`. Raise `ValueError` if `size` is less than 1. Do not modify the input list.

Examples: `chunk([1,2,3,4,5], 2)` returns `[[1,2],[3,4],[5]]`; `chunk([1,2,3], 2, pad=0, fill=True)` returns `[[1,2],[3,0]]`.
