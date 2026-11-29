from pathlib import Path

import typer

from unlit.cli.commands.board import issue_detail, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import Missing, Opened, OpenIssue, Outside

app = typer.Typer(help="Track bugs, questions, and findings.", no_args_is_help=True)

_Title = typer.Option(..., "--title", help="Issue title.")
_Body = typer.Option(None, "--body", help="Issue body; may contain [[links]].")
_Blocks = typer.Option([], "--blocks", help="Id of a card it blocks while open (repeatable).")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="open")
def open_issue(
    ctx: typer.Context,
    title: str = _Title,
    body: str | None = _Body,
    blocks: list[str] = _Blocks,
    pretty: bool = _Pretty,
) -> None:
    """Open an issue."""
    match board_controller(ctx).open_issue(OpenIssue(Path.cwd().resolve(), title, body, tuple(blocks))):
        case Opened(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=pretty)
