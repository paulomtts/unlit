from unlit.modules.resources.domain.host import HostFacts

UNKNOWN_CORES = 4
"""The CPUs of a machine whose CPU list cannot be read."""

UNKNOWN_RAM_MB = 8192
"""The memory in MiB of a machine whose `MemTotal` cannot be read."""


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


def read_facts(online: str | None, meminfo: str | None) -> HostFacts:
    """The facts of the machine from its CPU list and its `/proc/meminfo` text: `read_cores(online)` CPUs, `MemTotal`
    in MiB (`UNKNOWN_RAM_MB` without it), `SwapTotal` in MiB (0 without it), no spinning storage and no temp folder in
    memory."""
    memory = read_memory(meminfo)
    ram = memory.get("MemTotal")
    return HostFacts(
        cores=read_cores(online),
        ram_mb=UNKNOWN_RAM_MB if ram is None else ram // 1024,
        swap_mb=memory.get("SwapTotal", 0) // 1024,
    )


def _span(part: str) -> int:
    first, dash, last = part.partition("-")
    if not first.isdecimal() or (dash and not last.isdecimal()):
        raise ValueError(part)
    count = int(last) - int(first) + 1 if dash else 1
    if count < 1:
        raise ValueError(part)
    return count
