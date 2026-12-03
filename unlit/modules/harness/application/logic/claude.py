"""The `claude` harness adapter: one dispatch in, one `claude -p` argv out.

The module itself is the adapter: its `name`, `capabilities`, `build_command` and `limit_hit` satisfy `HarnessAdapter`
and `LimitReporting`.
"""

from datetime import datetime

from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.logic.claude_limits import parse_limit
from unlit.modules.harness.domain.adapter import HarnessDispatch

COMMAND = "claude"
"""The executable, a bare name resolved on `PATH` by whoever runs the argv."""

PROMPT_INSTRUCTION = "Read {path} and follow the instructions in it exactly. It is your complete brief for this task."
"""The `-p` argument, formatted with the prompt file's `path`: the prompt is referenced, never inlined."""

name = "claude"
"""The harness name a dispatch is routed by, and this adapter's key in the registry."""

capabilities = frozenset({"bash", "edit"})
"""What the harness can do: run commands and edit files. It does not claim `browser`."""

_PATH_FIELDS = ("cwd", "prompt_path", "result_path")


def build_command(d: HarnessDispatch) -> list[str]:
    """The argv for one attempt at `d`: a new list of plain strings. Reads no file, clock or process.

    Raises `ValueError` when `d.harness` is not exactly `name`; else when `d.cwd`, `d.prompt_path` or `d.result_path`,
    checked in that order, is not absolute, naming the first such field and its path. An absolute path is passed as
    written, never resolved.
    """
    if d.harness != name:
        raise ValueError(
            f"dispatch is routed to harness {d.harness!r}, not {name!r}: building a {name!r} argv for it would run the"
            " wrong program against a real worktree"
        )
    for field in _PATH_FIELDS:
        path = getattr(d, field)
        if not path.is_absolute():
            raise ValueError(
                f"Dispatch.{field} must be absolute, got {str(path)!r}: the harness starts in the worktree, so a relative"
                " path would resolve inside it -- and a result file written there gets committed (D4 keeps it outside)"
            )
    return [COMMAND, "--model", d.model, "--dangerously-skip-permissions", "-p", PROMPT_INSTRUCTION.format(path=d.prompt_path)]


def limit_hit(text: str, now: datetime) -> LimitHit | None:
    """The usage-limit hit `text`, the end of a `claude` log, reports; `None` when it reports none.

    `now` must be aware; it anchors a reset time stated without a date.
    """
    return parse_limit(text, now)
