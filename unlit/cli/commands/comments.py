import sys
from pathlib import Path

import typer

from unlit.cli.commands.board import comment_dict, comment_lines, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddComment,
    Alien,
    Anonymous,
    Blank,
    Commented,
    DeleteComment,
    Erased,
    ListComments,
    Mute,
    Nowhere,
    Outside,
    Overseas,
    Owner,
    Thread,
    Unheard,
)

app = typer.Typer(help="Comment on cards and issues.", no_args_is_help=True)

_EntityId = typer.Argument(..., metavar="ENTITY_ID", help="Card or issue id.")
_Body = typer.Argument(..., metavar="BODY", help='Comment text; "-" reads it from stdin.')
_Author = typer.Option(None, "--author", help="Author name (default: $UNLIT_AUTHOR, then $BRD_AUTHOR, then the OS user).")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")
_CommentId = typer.Argument(..., metavar="COMMENT_ID", help="Comment id.")
_NOT_FOUND = {"card": "CardNotFoundError", "issue": "IssueNotFoundError", "document": "DocumentNotFoundError"}


@app.command(name="add")
def add(
    ctx: typer.Context,
    entity_id: str = _EntityId,
    body: str = _Body,
    author: str | None = _Author,
    pretty: bool = _Pretty,
) -> None:
    """Add a comment."""
    text = sys.stdin.read() if body == "-" else body
    match board_controller(ctx).add_comment(AddComment(Path.cwd().resolve(), entity_id, text, author)):
        case Commented(comment):
            render(comment_dict(comment), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Anonymous():
            refuse("NoAuthorError", "no comment author; pass --author or set $UNLIT_AUTHOR", pretty=pretty)
        case Nowhere(missing_id):
            refuse("EntityNotFoundError", f"no entity with id {missing_id}", pretty=pretty)
        case Alien(foreign_id, kind, owner):
            refuse(_NOT_FOUND[kind], _elsewhere(kind, foreign_id, owner), pretty=pretty)
        case Mute(kind):
            refuse("NotCommentableError", f"{kind}s can't be commented on", pretty=pretty)
        case Blank():
            refuse("EmptyCommentError", "comment body is empty", pretty=pretty)


@app.command(name="list")
def list_comments(ctx: typer.Context, entity_id: str = _EntityId, pretty: bool = _Pretty) -> None:
    """List comments, oldest first."""
    match board_controller(ctx).list_comments(ListComments(Path.cwd().resolve(), entity_id)):
        case Thread(comments):
            render("\n".join(comment_lines(comments)) if pretty else [comment_dict(comment) for comment in comments], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            refuse("EntityNotFoundError", f"no entity with id {missing_id}", pretty=pretty)
        case Alien(foreign_id, kind, owner):
            refuse(_NOT_FOUND[kind], _elsewhere(kind, foreign_id, owner), pretty=pretty)


@app.command(name="delete")
def delete(ctx: typer.Context, comment_id: str = _CommentId, pretty: bool = _Pretty) -> None:
    """Delete a comment."""
    match board_controller(ctx).delete_comment(DeleteComment(Path.cwd().resolve(), comment_id)):
        case Erased(comment):
            render(comment_dict(comment), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Unheard(missing_id):
            refuse("CommentNotFoundError", f"no comment with id {missing_id}", pretty=pretty)
        case Overseas(foreign_id, owner):
            refuse("CommentNotFoundError", _elsewhere("comment", foreign_id, owner), pretty=pretty)


def _elsewhere(what: str, item_id: str, owner: Owner) -> str:
    return f"no {what} with id {item_id} in this project; it belongs to project {owner.name} ({owner.id})"
