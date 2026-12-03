Write two Python functions for scheduling tasks with dependencies.

`deps` is a dict mapping a task name (str) to a list of task names it depends on (they must finish first). A name that only appears inside a dependency list is also a task, with no dependencies. Duplicate entries in a dependency list are allowed and mean the same as one entry.

`parallel_levels(deps: dict[str, list[str]]) -> list[list[str]]`
Group tasks into levels that can run in parallel. A task's level is 0 if it has no dependencies, otherwise 1 + the largest level among its dependencies. Return a list where item `i` is the alphabetically sorted list of tasks at level `i`. An empty dict returns `[]`. If there is a cycle (including a task that depends on itself), raise `ValueError`.

`makespan(deps: dict[str, list[str]], durations: dict[str, int]) -> int`
With unlimited workers, a task starts when all its dependencies have finished and runs for `durations[name]`. Return the time at which the last task finishes (0 when there are no tasks). Raise `ValueError` on a cycle, and `ValueError` if any task has no entry in `durations`.

Both functions must handle 5000 tasks in a single chain without hitting Python's recursion limit.
