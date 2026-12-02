from dataclasses import dataclass

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.domain.published import Isolation


@dataclass(frozen=True)
class LimitReached:
    """The log reports a usage-limit hit: `hit`, the last limit line of its end."""

    hit: LimitHit


@dataclass(frozen=True)
class NoLimitReached:
    """The log reports no usage-limit hit: its end holds no limit line, or it cannot be read."""


ReadLimitResult = LimitReached | NoLimitReached


@dataclass(frozen=True)
class IsolationResolved:
    """The request resolved: `isolation` is the launcher mode the run uses and the warning to show, if any."""

    isolation: Isolation


@dataclass(frozen=True)
class IsolationUnavailable:
    """The isolation mode `mode` was asked for by name and cannot start on this host; `detail` is the failed probe's
    reason, which starts with the probe's argv."""

    mode: str
    detail: str


ResolveIsolationResult = IsolationResolved | IsolationUnavailable
