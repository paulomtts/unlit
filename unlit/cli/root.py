import typer

GUIDE = """\
Cards are units of work. There are no Epic/Story/Task types: a card with children \
(`--parent <its-id>`) is a container, not work, so `unlit next` skips it and surfaces its leaves.

Issues are bugs, questions, and findings that aren't work yet. An open issue can block a card \
(`unlit block <card> --by <issue>`); closing it, for any reason, unblocks the card.

Blocking: `status` is authoritative. `blocked` already accounts for blockers in other projects, \
not-found blockers, container release and a blocked parent, and `unlit next` lists only cards \
that can start now.

`blocked_by` is a list of ids that may belong to other projects or be not-found (the blocker's \
project was forgotten or not imported here); a not-found blocker blocks until its id returns. \
`blockers` gives each one's id, kind, project, title, status and `released`, in the same order. \
A card blocker releases its dependents once it is done, merged, canceled or archived; blocking \
a story or milestone waits for all of its children, even while its own status still reads todo.

Documents are registered `.md` files that unlit backs up. Whenever you edit a registered document, \
run `unlit doc update <id>` right after; after moving or renaming one, run \
`unlit doc update <id> --path <new>`.

Links: write \\[\\[doc-stem]] or \\[\\[<id>]] in card descriptions, issue bodies, and comments; \
`unlit show` lists refs and backlinks.

Comments record progress or decisions on cards and issues. The author is --author, else \
$UNLIT_AUTHOR, else $BRD_AUTHOR, else the OS user; agents should set UNLIT_AUTHOR to their name.

Board data lives outside the repo (~/.local/share/unlit/), keyed to the project's path. \
`unlit export > docs/board/snapshot.json` gives a committable snapshot; `unlit import <file>` restores it.

Output is JSON by default; add --pretty for human-readable text. \
Run `unlit <command> --help` for a command's options."""


def _show_version(ctx: typer.Context, value: bool) -> None:
    if value:
        typer.echo(ctx.obj.version)
        raise typer.Exit()


def root(
    ctx: typer.Context,
    version: bool = typer.Option(False, "--version", callback=_show_version, is_eager=True),
) -> None:
    """A dark software factory."""


def register(cli: typer.Typer) -> None:
    """Install `root` as `cli`'s callback, the usage guide as the root help's epilog, and the root help as the answer to no
    command."""
    cli.callback(epilog=GUIDE, no_args_is_help=True)(root)
