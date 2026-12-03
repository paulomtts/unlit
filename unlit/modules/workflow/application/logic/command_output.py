"""How a finished command's output is read: its last line, its text flattened and capped, the one line that says why
it failed, and its exit code as a person reads it."""

import re
import signal

ELLIPSIS = "…"
"""One character, appended to text `plain_text` had to cut."""

NO_OUTPUT = "no output"
"""The diagnostic when every stream and the fallback are blank, so a diagnostic is never empty."""

_ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]+")


def last_line(text: object) -> str:
    """The last non-empty line of `text`, stripped, or `""`.

    `None` reads as `""`, anything else as `str(text)`. Lines are split on `"\\n"` and each is stripped, so the `\\r`
    of CRLF output never survives.
    """
    raw = "" if text is None else str(text)
    lines = [line.strip() for line in raw.split("\n")]
    hits = [line for line in lines if line]
    return hits[-1] if hits else ""


def plain_text(text: object, max_chars: int = 300) -> str:
    """`text` flattened to printable text of at most `max_chars` characters plus one `ELLIPSIS` when cut.

    `None` reads as `""`. Every ANSI CSI sequence is removed, each run of control characters (`\\x00`-`\\x1f`,
    `\\x7f`) becomes one space, and the result is stripped. Text longer than `max_chars` is cut to `max_chars` and
    `ELLIPSIS` appended; text exactly `max_chars` long is returned whole.
    """
    raw = "" if text is None else str(text)
    flat = _CONTROL.sub(" ", _ANSI.sub("", raw)).strip()
    return flat if len(flat) <= max_chars else flat[:max_chars] + ELLIPSIS


def command_diagnostic(stdout: object, stderr: object, fallback: object) -> str:
    """One line saying why a command failed; never empty.

    The first non-empty of: the last line of `stderr`, the last line of `stdout`, `str(fallback).strip()` (a `None`
    fallback reads as `""`), then `NO_OUTPUT`.
    """
    return (
        last_line(stderr)
        or last_line(stdout)
        or ("" if fallback is None else str(fallback).strip())
        or NO_OUTPUT
    )


def exit_label(exit_code: int) -> str:
    """`exit_code` as a person reads it; never raises.

    A code of zero or more is `exit N`, shown as given. A negative code is a kill by signal `-N`:
    `exit -9 (signal SIGKILL)`, or the bare number when the platform knows no such signal, `exit -200 (signal 200)`.
    """
    if exit_code >= 0:
        return f"exit {exit_code}"
    number = -exit_code
    try:
        name = signal.Signals(number).name
    except ValueError:
        name = str(number)
    return f"exit {exit_code} (signal {name})"
