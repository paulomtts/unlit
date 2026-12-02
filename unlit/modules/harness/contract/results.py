from dataclasses import dataclass


@dataclass(frozen=True)
class ArgvLeftAlone:
    """Nothing to move: the process goes on with its argv, and there is no warning."""


@dataclass(frozen=True)
class ArgvVisible:
    """The re-exec failed: the process goes on with its original argv and environment, and `warning` says the
    verification commands are visible in its command line."""

    warning: str


ReexecNeutralResult = ArgvLeftAlone | ArgvVisible
