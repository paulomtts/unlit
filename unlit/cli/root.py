import typer


def _show_version(ctx: typer.Context, value: bool) -> None:
    if value:
        typer.echo(ctx.obj.version)
        raise typer.Exit()


def root(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", callback=_show_version, is_eager=True),
) -> None:
    """A dark software factory."""
