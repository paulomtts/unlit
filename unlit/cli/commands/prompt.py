import typer

SNIPPET = """## Task tracking with unlit

This repo tracks work with `unlit`, a local kanban CLI. At the start of your
first session here, run `unlit --help` (and `unlit <command> --help` for any
command you use) and save what you learn to your memory. Re-run it if unlit
reports an unknown command or option.

Blocking: a card's `status` is authoritative — `blocked` already covers
blockers in other projects, not-found blockers and containers, and
`unlit next` lists only cards that can start now. `blocked_by` ids may
belong to other projects or be not-found; `blockers` gives each one's
project, title, status and `released`. Blocking a story or milestone
waits for all of its children.

**Whenever you edit a registered document, run `unlit doc update <id>` right after.**
"""


def prompt() -> None:
    """Print a short CLAUDE.md snippet explaining how to use unlit."""
    typer.echo(SNIPPET, nl=False)


def register(cli: typer.Typer) -> None:
    """Add `prompt` to `cli` as a top-level command."""
    cli.command()(prompt)
