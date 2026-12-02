import json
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


def _engine_text(envelope: dict[str, object], pretty: bool) -> str:
    if pretty:
        return json.dumps(envelope, indent=2, sort_keys=True, default=str)
    return json.dumps(envelope, separators=(",", ":"), sort_keys=True, default=str)


def engine_show(data: object, *, pretty: bool) -> None:
    """Show an engine command's answer: `{"ok": true, "data": data}` as one line of compact JSON with sorted keys, or
    indented by 2 with `pretty`; a value JSON has no type for (a `Path`, a `datetime`) is printed as its `str()`."""
    typer.echo(_engine_text({"ok": True, "data": data}, pretty))


def engine_fail(kind: str, message: str, *, pretty: bool) -> NoReturn:
    """Show an engine command's refusal, `{"ok": false, "error": {"type": kind, "message": message}}`, as
    `engine_show` prints; then exit with `EXIT_ERROR`."""
    typer.echo(_engine_text({"ok": False, "error": {"type": kind, "message": message}}, pretty))
    raise typer.Exit(EXIT_ERROR)
