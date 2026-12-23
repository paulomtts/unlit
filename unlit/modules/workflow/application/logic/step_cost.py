"""What one step cost, as the payload of a `step_cost` notice."""

from collections.abc import Sequence

from unlit.kernel.usage import ResourceUse


def cost_payload(kind: str, use: ResourceUse) -> dict[str, object]:
    """The `step_cost` payload of a step of the class `kind` that used `use`: exactly the keys `class`, `wall_seconds`,
    `cpu_seconds` and `peak_rss_kb`, in that order, each value as given."""
    return {"class": kind, "wall_seconds": use.wall_seconds, "cpu_seconds": use.cpu_seconds, "peak_rss_kb": use.peak_rss_kb}


def suite_use(uses: Sequence[ResourceUse | None]) -> ResourceUse | None:
    """What a suite of commands used in all: `None` when no element of `uses` is a `ResourceUse`; otherwise the sum of
    the measured elements' CPU and wall seconds and the largest of their peaks. A `None` element adds nothing."""
    measured = [use for use in uses if use is not None]
    if not measured:
        return None
    return ResourceUse(
        cpu_seconds=sum(use.cpu_seconds for use in measured),
        peak_rss_kb=max(use.peak_rss_kb for use in measured),
        wall_seconds=sum(use.wall_seconds for use in measured),
    )
