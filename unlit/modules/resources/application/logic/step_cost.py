import math
from collections.abc import Sequence

from unlit.modules.resources.domain.limits import COST_LONG_PERCENT, COST_MINIMUM, StepUse


def need_mb(use: StepUse) -> int:
    """The memory in MiB one step needs: its peak in whole MiB, rounded up, times the processes it ran at once, its CPU
    seconds over its wall seconds rounded up and at least 1. Every value of `use` must be above 0; it is not checked."""
    peak_mb = -(-use.peak_rss_kb // 1024)
    return peak_mb * max(1, math.ceil(use.cpu_seconds / use.wall_seconds))


def class_cost(uses: Sequence[StepUse], default: int) -> int:
    """`default` when fewer than `COST_MINIMUM` uses are given; otherwise the 90th percentile by nearest rank of their
    `need_mb`: of the `n` needs sorted ascending, the one at rank `ceil(9 * n / 10)` (1-based), whatever the order of
    `uses` and whether it is above `default` or below."""
    if len(uses) < COST_MINIMUM:
        return default
    needs = sorted(need_mb(use) for use in uses)
    return needs[-(-9 * len(needs) // 10) - 1]


def settled_cost(uses: Sequence[StepUse], default: int) -> int:
    """`default` when fewer than `COST_MINIMUM` uses are given; otherwise the `COST_LONG_PERCENT`th percentile by
    nearest rank of their `need_mb`: of the `n` needs sorted ascending, the one at rank `ceil(COST_LONG_PERCENT * n /
    100)` (1-based, computed in integers), whatever the order of `uses` and whether it is above `default` or below."""
    if len(uses) < COST_MINIMUM:
        return default
    needs = sorted(need_mb(use) for use in uses)
    return needs[-(-COST_LONG_PERCENT * len(needs) // 100) - 1]
