"""Whether an agent attempt ran near its time limit, and the warning that says so."""

NEAR_LIMIT_SHARE = 0.8
"""The share of its timeout at or above which an attempt's run time is near its limit."""


def near_limit_warning(phase: str, n: int, duration: float, timeout: float) -> str | None:
    """The warning that attempt `n` of `phase` ran `duration` seconds of its `timeout` (positive) seconds, or `None`
    when `duration` is under `NEAR_LIMIT_SHARE` of `timeout`.

    The text is `phase '<phase>': attempt <n> ran <minutes> of <minutes> min (<percent>% of its limit)`, the minutes
    to one decimal and the percent of `duration` over `timeout` to a whole number, above 100 when `duration` is over
    `timeout`.
    """
    if duration < NEAR_LIMIT_SHARE * timeout:
        return None
    percent = duration / timeout * 100
    return f"phase {phase!r}: attempt {n} ran {duration / 60:.1f} of {timeout / 60:.1f} min ({percent:.0f}% of its limit)"
