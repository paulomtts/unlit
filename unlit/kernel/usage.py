"""What a finished process used."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ResourceUse:
    """What one finished process used; no field is validated.

    `cpu_seconds` is the user plus system CPU time of the process and of every descendant it waited for;
    `peak_rss_kb` is the peak resident memory, in KiB, of the largest single one of them; `wall_seconds` is the
    elapsed time the caller measured.
    """

    cpu_seconds: float
    peak_rss_kb: int
    wall_seconds: float
