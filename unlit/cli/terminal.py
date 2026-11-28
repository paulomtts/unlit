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
