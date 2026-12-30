LINE_PATIENCE = 2
"""The asks in a row answered `"line"` that each place ahead of an asker buys, before its next ask is no longer
refused for the line."""

LINE_PATIENCE_MAX = 12
"""The most asks in a row answered `"line"`, whatever the number of places ahead."""


def slot_verdict(
    *, running: int, limit: int, short: bool, held: int, ceiling: int | None, ahead: int = 0, passes: int = 0,
) -> str | None:
    """Whether a slot of a class may be taken now. `running` is the slots of the class held machine-wide, `limit` this
    process's limit for the class, `short` that free memory is below the reserve plus the class's cost, `held` the
    slots of the class this process holds, `ceiling` the project's ceiling (`None`: no ceiling, `0` refuses every
    slot), `ahead` the live places ahead of the asker in line and `passes` the asks in a row this place was answered
    `"line"` since the number ahead of it last fell. `None` means "start"; otherwise the answer is the first reason
    that holds, in this order: `"limit"` (`running` at or above `limit`), `"memory"` (`short` with at least one
    running), `"project ceiling"` (`held` at or above `ceiling`), `"line"` (anyone ahead and `passes` below
    `min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX)`). With `ahead` 0, `passes` has no effect. `passes` never lifts
    the first three reasons. Pure: reads no clock, does no I/O and raises nothing."""
    if running >= limit:
        return "limit"
    if short and running >= 1:
        return "memory"
    if ceiling is not None and held >= ceiling:
        return "project ceiling"
    if ahead > 0 and passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX):
        return "line"
    return None
