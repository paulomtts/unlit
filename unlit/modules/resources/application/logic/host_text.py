import re
from collections.abc import Mapping
from pathlib import PurePosixPath

from unlit.modules.resources.domain.host import HostFacts, HostLoad

UNKNOWN_CORES = 4
"""The CPUs of a machine whose CPU list cannot be read."""

UNKNOWN_RAM_MB = 8192
"""The memory in MiB of a machine whose `MemTotal` cannot be read."""

NOT_STORAGE = ("loop", "ram", "zram", "sr")
"""The prefixes of the `/sys/block` names that are not storage: loop, RAM, compressed RAM and optical devices."""

_ESCAPE = re.compile(r"\\([0-7]{3})")


def read_cores(online: str | None) -> int:
    """The number of CPUs in the kernel CPU list `online` (`"0-3,8-11"` is 8), white space around it ignored;
    `UNKNOWN_CORES` when it is `None`, empty, does not parse, or counts none."""
    text = (online or "").strip()
    try:
        count = sum(_span(part) for part in text.split(","))
    except ValueError:
        return UNKNOWN_CORES
    return count if count > 0 else UNKNOWN_CORES


def read_memory(meminfo: str | None) -> dict[str, int]:
    """Each line `<Key>: <number> [kB]` of `/proc/meminfo` text as `{key: number}`, the number as the file gives it;
    a line of another shape is skipped, and `None` or an empty text is `{}`."""
    values: dict[str, int] = {}
    for line in (meminfo or "").splitlines():
        key, colon, rest = line.partition(":")
        words = rest.split()
        if colon and key and 1 <= len(words) <= 2 and words[0].isdecimal() and words[1:] in ([], ["kB"]):
            values[key] = int(words[0])
    return values


def read_facts(online: str | None, meminfo: str | None, *, rotational: bool = False, temp_on_tmpfs: bool = False) -> HostFacts:
    """The facts of the machine from its CPU list and its `/proc/meminfo` text: `read_cores(online)` CPUs, `MemTotal`
    in MiB (`UNKNOWN_RAM_MB` without it), `SwapTotal` in MiB (0 without it), and `rotational` and `temp_on_tmpfs` as
    given."""
    memory = read_memory(meminfo)
    ram = memory.get("MemTotal")
    return HostFacts(
        cores=read_cores(online),
        ram_mb=UNKNOWN_RAM_MB if ram is None else ram // 1024,
        swap_mb=memory.get("SwapTotal", 0) // 1024,
        rotational=rotational,
        temp_on_tmpfs=temp_on_tmpfs,
    )


def pressure(text: str | None, line: str, window: str) -> float | None:
    """The value of the token `<window>=<number>` on the first line of the PSI text `text` whose first word is
    `line`, such as `pressure(text, "some", "avg10")`; `None` when `text` is `None` or empty, no line starts with
    `line`, that line has no token whose key is exactly `window`, or the value is not ASCII digits with an optional
    single `.` followed by ASCII digits."""
    for row in (text or "").splitlines():
        words = row.split()
        if words and words[0] == line:
            for word in words[1:]:
                key, equals, value = word.partition("=")
                if equals and key == window:
                    return _number(value)
            return None
    return None


def read_load(loadavg: str | None, cpu: str | None, memory: str | None, io: str | None, meminfo: str | None) -> HostLoad:
    """The load of the machine from the texts of `/proc/loadavg`, `/proc/pressure/cpu`, `/proc/pressure/memory`,
    `/proc/pressure/io` and `/proc/meminfo`, each possibly `None`: `load1` is the first word of `loadavg` when it is a
    number; the PSI values are `pressure(...)` of their file; `mem_available_mb` is `MemAvailable // 1024`;
    `swap_used_mb` is `(SwapTotal - SwapFree) // 1024`, never below 0, and needs both lines. Any value that cannot be
    read is `None`; the others are read all the same."""
    words = (loadavg or "").split()
    values = read_memory(meminfo)
    available = values.get("MemAvailable")
    total, free = values.get("SwapTotal"), values.get("SwapFree")
    return HostLoad(
        load1=_number(words[0]) if words else None,
        cpu_some10=pressure(cpu, "some", "avg10"),
        mem_some10=pressure(memory, "some", "avg10"),
        mem_some60=pressure(memory, "some", "avg60"),
        mem_full10=pressure(memory, "full", "avg10"),
        io_some10=pressure(io, "some", "avg10"),
        mem_available_mb=None if available is None else available // 1024,
        swap_used_mb=None if total is None or free is None else max(total - free, 0) // 1024,
    )


def is_rotational(flags: Mapping[str, str | None]) -> bool:
    """`True` exactly when some disk of `flags` (`/sys/block` name to the text of its `queue/rotational`, `None` when
    unreadable) whose name starts with none of `NOT_STORAGE` has the text `"1"`, white space around it ignored."""
    return any(not name.startswith(NOT_STORAGE) and (text or "").strip() == "1" for name, text in flags.items())


def on_tmpfs(mounts: str | None, folder: str) -> bool:
    """`True` exactly when the deepest mount point of the `/proc/mounts` text `mounts` that holds the absolute path
    `folder` (by whole path components, a trailing `/` ignored) has the file system type `tmpfs`. Octal escapes in a
    mount point (`\\040` for a space) are decoded; of several lines with one mount point the last counts; a line of
    fewer than three words is skipped. `False` when `mounts` is `None` or empty, `folder` is relative, or no mount
    point holds it."""
    types: dict[PurePosixPath, str] = {}
    for line in (mounts or "").splitlines():
        words = line.split()
        if len(words) >= 3:
            types[PurePosixPath(_unescape(words[1]))] = words[2]
    path = PurePosixPath(folder)
    if not path.is_absolute():
        return False
    holder = next((point for point in (path, *path.parents) if point in types), None)
    return holder is not None and types[holder] == "tmpfs"


def _number(word: str) -> float | None:
    whole, dot, fraction = word.partition(".")
    if whole.isascii() and whole.isdecimal() and (not dot or (fraction.isascii() and fraction.isdecimal())):
        return float(word)
    return None


def _unescape(word: str) -> str:
    return _ESCAPE.sub(lambda match: chr(int(match.group(1), 8)), word)


def _span(part: str) -> int:
    first, dash, last = part.partition("-")
    if not first.isdecimal() or (dash and not last.isdecimal()):
        raise ValueError(part)
    count = int(last) - int(first) + 1 if dash else 1
    if count < 1:
        raise ValueError(part)
    return count
