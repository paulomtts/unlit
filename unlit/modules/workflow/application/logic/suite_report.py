"""How a verification suite reports a command: how it is shown, its green or red row, the detail of a failed suite,
and its section of a log."""

from unlit.modules.workflow.application.logic.command_output import command_diagnostic, exit_label, last_line, plain_text
from unlit.modules.workflow.domain.command_result import CommandResult

DETAIL_MAX = 600
"""The most characters of a failed suite's detail, before its `ELLIPSIS`."""


def display(command: object, argv: list[str]) -> str:
    """`command` when it is a string, else the words of `argv` joined by single spaces."""
    return command if isinstance(command, str) else " ".join(argv)


def green_row(command: object, result: CommandResult) -> dict[str, object]:
    """The row of a command that exited 0: exactly `command` (kept as given), `ok` `True` and `tail`, the last stdout
    line flattened by `plain_text`."""
    return {"command": command, "ok": True, "tail": plain_text(last_line(result.stdout))}


def _reason(result: CommandResult) -> str:
    return f"{exit_label(result.exit_code)} — {command_diagnostic(result.stdout, result.stderr, None)}"


def red_row(command: object, result: CommandResult) -> dict[str, object]:
    """The row of a command that exited non-zero: exactly `command` (kept as given), `ok` `False`, its `exit_code`, and
    `tail`, `"<exit label> — <diagnostic>"` flattened by `plain_text`, so the exit label always leads."""
    return {"command": command, "ok": False, "exit_code": result.exit_code, "tail": plain_text(_reason(result))}


def failure_detail(shown: str, result: CommandResult) -> str:
    """`"verification failed: <shown> — <exit label> — <diagnostic>"` flattened by `plain_text` to at most
    `DETAIL_MAX` characters."""
    return plain_text(f"verification failed: {shown} — {_reason(result)}", DETAIL_MAX)


def log_section(shown: str, exit_code: int, text: str) -> str:
    """One command's section of a log: the line `==> <shown> (<exit label>)`, then `text` verbatim, then a newline only
    when `text` is not empty and does not end with one."""
    ending = "\n" if text and not text.endswith("\n") else ""
    return f"==> {shown} ({exit_label(exit_code)})\n{text}{ending}"
