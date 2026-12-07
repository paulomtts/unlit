import json
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from typing import NoReturn

import typer


def _print(document: dict[str, object], pretty: bool) -> None:
    typer.echo(json.dumps(document, indent=2 if pretty else None))


def show(data: object, *, pretty: bool) -> None:
    _print({"ok": True, "data": data}, pretty)


def fail(type: str, message: str, *, pretty: bool, **more: object) -> NoReturn:
    _print({"ok": False, "error": {"type": type, "message": message, **more}}, pretty)
    raise typer.Exit(1)


def render(data: object, *, pretty: bool) -> None:
    """Show `data` as a board command does: the envelope as one line of JSON, or with `pretty` the data's Python text,
    an empty list being an empty line."""
    if not pretty:
        typer.echo(json.dumps({"ok": True, "data": data}))
    elif data == []:
        typer.echo("")
    else:
        typer.echo(str(data))


def refuse(type: str, message: str, *, pretty: bool) -> NoReturn:
    """Show a failure as a board command does: the error envelope as one line of JSON, or with `pretty` the line
    `Error (type): message`; then exit with 1."""
    if pretty:
        typer.echo(f"Error ({type}): {message}")
    else:
        typer.echo(json.dumps({"ok": False, "error": {"type": type, "message": message}}))
    raise typer.Exit(1)


EXIT_ERROR = 3
"""The exit code of an engine command that refused; `2` is Typer's usage error and `1` a board command's refusal."""

EXIT_ESCALATED = 1
"""The exit code of an engine command whose run escalated; its envelope is still `{"ok": true, ...}`."""


def _json_default(value: object) -> str:
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)


def _engine_text(envelope: dict[str, object], pretty: bool) -> str:
    if pretty:
        return json.dumps(envelope, indent=2, sort_keys=True, default=_json_default)
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=_json_default)


def engine_show(data: object, *, pretty: bool) -> None:
    """Show an engine command's answer: `{"ok": true, "data": data}` as one line of compact JSON with sorted keys, or
    indented by 2 with `pretty`; a value JSON has no type for is printed as its `str()`, a `datetime` as its `isoformat()`."""
    typer.echo(_engine_text({"ok": True, "data": data}, pretty))


def engine_report(data: Mapping[str, object], *, pretty: bool) -> None:
    """Show an engine command's run report as `engine_show` does; then exit with `EXIT_ESCALATED` when the report's
    `status` is `escalated` or its `escalated` is `True` (that very value), and return otherwise."""
    engine_show(data, pretty=pretty)
    if data.get("status") == "escalated" or data.get("escalated") is True:
        raise typer.Exit(EXIT_ESCALATED)


def engine_fail(kind: str, message: str, *, pretty: bool) -> NoReturn:
    """Show an engine command's refusal, `{"ok": false, "error": {"type": kind, "message": message}}`, as
    `engine_show` prints; then exit with `EXIT_ERROR`."""
    typer.echo(_engine_text({"ok": False, "error": {"type": kind, "message": message}}, pretty))
    raise typer.Exit(EXIT_ERROR)


def with_warnings(data: Mapping[str, object], warnings: Sequence[str]) -> dict[str, object]:
    """A copy of `data`. When `warnings` is not empty, the copy's `warnings` is a new list: `data`'s own (none when it
    has no `warnings` key), then `warnings` in order; a missing key is added last. Every other key is kept in place,
    and `data` is not changed."""
    if not warnings:
        return dict(data)
    return {**data, "warnings": [*data.get("warnings", []), *warnings]}


def stream_line(obj: Mapping[str, object]) -> None:
    """Print one stream line: `obj` as one line of compact JSON with sorted keys, a value JSON has no type for printed as
    its `str()` (a `datetime` as its `isoformat()`), flushed at once so a reader of a pipe gets it as it is written."""
    typer.echo(_engine_text(dict(obj), False))


def silence_stdout() -> None:
    """Point the file descriptor behind `sys.stdout` at `/dev/null`, so the interpreter's own flush at exit raises no
    second `BrokenPipeError` once the reader has closed the pipe. A stdout with no descriptor is left alone."""
    try:
        descriptor = sys.stdout.fileno()
    except (OSError, ValueError):
        return
    devnull = os.open(os.devnull, os.O_WRONLY)
    os.dup2(devnull, descriptor)
    os.close(devnull)


def stream_fail(command: str, message: str) -> NoReturn:
    """End a stream that can no longer print an envelope: `unlit <command>: <message>` on stderr, then exit with
    `EXIT_ERROR`."""
    typer.echo(f"unlit {command}: {message}", err=True)
    raise typer.Exit(EXIT_ERROR)


def one_of(*choices: str) -> Callable[[str], str]:
    """A Typer option parser: the value when it is one of `choices`; any other value is a usage error whose message is
    `'<value>' is not one of '<a>', '<b>'.`, every choice quoted, in the order given. The match is exact."""

    def parse(value: str) -> str:
        if value in choices:
            return value
        raise typer.BadParameter(f"{value!r} is not one of {', '.join(repr(choice) for choice in choices)}.")

    return parse


def whole_number(value: str) -> int:
    """A Typer option parser: the integer `value` spells; anything else is a usage error whose message is
    `'<value>' is not a valid int.`"""
    try:
        return int(value)
    except ValueError:
        raise typer.BadParameter(f"{value!r} is not a valid int.") from None
