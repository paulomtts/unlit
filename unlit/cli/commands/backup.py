from pathlib import Path

import typer

from unlit.cli.dependencies import runstore_controller
from unlit.cli.terminal import engine_fail, engine_show
from unlit.modules.runstore.contract import BackupRefused, BackupTaken, TakeBackup


def backup(
    ctx: typer.Context,
    out: Path | None = typer.Option(
        None,
        "--out",
        help="The file to create; default <data dir>/backups/unlit-<UTC stamp>.db.",
    ),
    pretty: bool = typer.Option(False, "--pretty", help="Indent the JSON envelope."),
) -> None:
    """Copy `runs.db` to a new file through SQLite's online-backup API: safe
    while runs are live, never overwriting an existing file."""
    match runstore_controller(ctx).backup(TakeBackup(out)):
        case BackupTaken(data):
            engine_show(data, pretty=pretty)
        case BackupRefused(kind, message):
            engine_fail(kind, message, pretty=pretty)


def register(cli: typer.Typer) -> None:
    """Add `backup` to `cli` as a top-level command."""
    cli.command()(backup)
