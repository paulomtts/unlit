import math
from collections.abc import Sequence

from unlit.modules.runs.domain.errors import RunFlagError

HARNESS_TIMEOUT_MIN = 60
"""The smallest `--harness-timeout` in seconds; the flag's bound, not the record's."""

HARNESS_TIMEOUT_MAX = 86400
"""The largest `--harness-timeout` in seconds."""

TIMEOUT_OPTION = "'--harness-timeout'"
"""The option hint every `--harness-timeout` refusal names."""


def _seconds(text: str, given: str) -> float:
    if not text:
        raise RunFlagError(TIMEOUT_OPTION, f"{given!r} has an empty value; expected [PHASE=]SECONDS")
    try:
        seconds = float(text)
    except ValueError:
        raise RunFlagError(TIMEOUT_OPTION, f"{given!r}: {text!r} is not a number of seconds") from None
    if not math.isfinite(seconds):
        raise RunFlagError(TIMEOUT_OPTION, f"{given!r}: {text!r} is not a finite number of seconds")
    if not HARNESS_TIMEOUT_MIN <= seconds <= HARNESS_TIMEOUT_MAX:
        raise RunFlagError(
            TIMEOUT_OPTION, f"{given!r}: seconds must be from {HARNESS_TIMEOUT_MIN} to {HARNESS_TIMEOUT_MAX} inclusive",
        )
    return seconds


def parse_harness_timeouts(values: Sequence[str], *, phases: Sequence[str]) -> tuple[float | None, dict[str, float]]:
    """Every `--harness-timeout` value parsed to `(run default, per-phase map)`; no values give `(None, {})`.

    A value with no `=` is the run default; `PHASE=SECONDS` is split on the first `=`, and `PHASE` must be one of
    `phases`, matched exactly, checked before the seconds. `SECONDS` is a finite `float` from `HARNESS_TIMEOUT_MIN` to
    `HARNESS_TIMEOUT_MAX` inclusive. Order does not matter; the run default or one phase given twice is refused. Every
    refusal is `RunFlagError(TIMEOUT_OPTION, message)`, the first bad value in the order given deciding.
    """
    default: float | None = None
    per_phase: dict[str, float] = {}
    for value in values:
        name, separator, text = value.partition("=")
        if not separator:
            seconds = _seconds(value, value)
            if default is not None:
                raise RunFlagError(TIMEOUT_OPTION, "the run default is given twice; give one bare SECONDS")
            default = seconds
            continue
        if not name:
            raise RunFlagError(TIMEOUT_OPTION, f"{value!r} has an empty phase name; expected PHASE=SECONDS")
        if name not in phases:
            raise RunFlagError(
                TIMEOUT_OPTION, f"{value!r}: unknown phase {name!r}; the agent phases are: {', '.join(phases)}",
            )
        seconds = _seconds(text, value)
        if name in per_phase:
            raise RunFlagError(TIMEOUT_OPTION, f"phase {name!r} is given twice")
        per_phase[name] = seconds
    return default, per_phase
