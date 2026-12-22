"""Samples built from values for the control law's tests: calm for both classes unless a field is replaced."""
from dataclasses import replace
from typing import Literal

from unlit.modules.resources.domain.host import HostLoad
from unlit.modules.resources.domain.sample import Sample

CALM_LOAD = HostLoad(
    load1=0.1, cpu_some10=1.0, mem_some10=0.0, mem_some60=0.0, mem_full10=0.0, io_some10=1.0,
    mem_available_mb=64000, swap_used_mb=0,
)
"""A load calm for both classes on a machine of 8 CPUs and 16 GiB."""

HIGH_FIELDS = {"memory": {"mem_some10": 12.0}, "cpu": {"cpu_some10": 90.0}, "io": {"io_some10": 50.0}}
"""The field that makes each signal high, and its value."""


def calm(seq: int, at: float, *, running: tuple[int, int] = (0, 0), **load: float | int | None) -> Sample:
    """A sample `seq` at `at` with `CALM_LOAD`, its named fields replaced by `load`, and `running` as
    `(agents_running, gates_running)`."""
    return Sample(seq=seq, at=at, load=replace(CALM_LOAD, **load), agents_running=running[0], gates_running=running[1])


def high(seq: int, at: float, *, signal: Literal["memory", "cpu", "io"] = "memory", running: tuple[int, int] = (0, 0)) -> Sample:
    """A sample high for `signal`, otherwise calm."""
    return calm(seq, at, running=running, **HIGH_FIELDS[signal])


def plain(seq: int, at: float, *, running: tuple[int, int] = (0, 0)) -> Sample:
    """A sample neither calm nor high: the memory PSI `some avg10` is 5.0, otherwise calm."""
    return calm(seq, at, running=running, mem_some10=5.0)
