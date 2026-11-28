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
