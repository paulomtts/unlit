"""When a phase that hit a usage limit dispatches again, how much a turn's timeout grows so the waits fit, and the texts
a wait records and warns with."""

from datetime import datetime, timedelta

from unlit.kernel.limits import LimitHit
from unlit.modules.workflow.domain.dispatch import MAX_LIMIT_WAITS, UNKNOWN_RESET_RETRIES, RunnerSettings

INTERRUPTED_DETAIL = "usage-limit wait interrupted by a stop request"
"""The detail of a phase whose usage-limit wait a stop interrupted."""


def limit_deadline(
    hit: LimitHit, waits: int, unknown_waits: int, now: datetime, settings: RunnerSettings
) -> tuple[datetime | None, str]:
    """When to dispatch again after `hit`, as `(until, "")`, or `(None, why)` when the phase escalates instead.

    `waits` counts this phase call's limit hits and `unknown_waits` those with no reset time, this one included. In
    order: a cap (`settings.max_limit_wait_hours`) of 0 or less escalates; more than `MAX_LIMIT_WAITS` waits, or more
    than `UNKNOWN_RESET_RETRIES` with no reset time, escalates; no reset time waits `settings.unknown_reset_backoff`
    seconds from `now`; a stated reset waits until it plus `settings.limit_margin` seconds, unless that is more than
    the cap away from `now`, which escalates. A reset already past gives an `until` at or before `now`. Every `why`
    starts `usage limit hit (<kind>, <reset>): <raw>`.
    """
    cap = settings.max_limit_wait_hours
    reset = "reset time unknown" if hit.resets_at is None else f"resets at {hit.resets_at.isoformat()}"
    prefix = f"usage limit hit ({hit.kind}, {reset}): {hit.raw}"
    if cap <= 0:
        return None, f"{prefix}; waiting is disabled (--max-limit-wait 0)"
    if waits > MAX_LIMIT_WAITS or unknown_waits > UNKNOWN_RESET_RETRIES:
        return None, f"{prefix}; the limit was still hit after {waits - 1} waits"
    if hit.resets_at is None:
        return now + timedelta(seconds=settings.unknown_reset_backoff), ""
    until = hit.resets_at + timedelta(seconds=settings.limit_margin)
    away = (until - now).total_seconds()
    if away > cap * 3600.0:
        return None, f"{prefix}; that is {away / 3600.0:.1f}h away, over --max-limit-wait {cap:g}h"
    return until, ""


def turn_allowance(settings: RunnerSettings) -> float:
    """The seconds a phase's turn timeout must grow by so its usage-limit waits fit inside it; 0 when waiting is off."""
    cap = settings.max_limit_wait_hours
    if cap <= 0:
        return 0.0
    return MAX_LIMIT_WAITS * (max(cap * 3600.0, settings.unknown_reset_backoff) + settings.limit_margin)


def waiting_detail(until: datetime, kind: str) -> str:
    """The detail of a phase waiting until `until` for a usage limit of kind `kind` to reset."""
    return f"waiting for usage limit reset at {until.isoformat()} ({kind} limit)"


def waited_warning(phase: str, n: int, kind: str, until: datetime) -> str:
    """The warning that attempt `n` of `phase` hit a `kind` usage limit and the phase waited until `until`."""
    return f"phase {phase!r}: attempt {n} hit the {kind} usage limit; waited until {until.isoformat()} and dispatched again"
