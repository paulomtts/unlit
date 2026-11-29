from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import elsewhere, issue_detail, nowhere, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    Absent,
    Closed,
    CloseIssue,
    Elsewhere,
    Filed,
    Invalid,
    IssueDetail,
    ListIssues,
    Missing,
    Nowhere,
    Opened,
    OpenIssue,
    Outside,
    Reopened,
    ReopenIssue,
    Revised,
    Unreasoned,
    UpdateIssue,
)

app = typer.Typer(help="Track bugs, questions, and findings.", no_args_is_help=True)

_Title = typer.Option(..., "--title", help="Issue title.")
_Body = typer.Option(None, "--body", help="Issue body; may contain [[links]].")
_Ref = typer.Option([], "--ref", help="Id of a card/issue/document it references (repeatable).")
_Blocks = typer.Option([], "--blocks", help="Id of a card it blocks while open (repeatable).")
_StatusFilter = typer.Option(None, "--status", help="open or closed.")
_IssueId = typer.Argument(..., metavar="ISSUE_ID", help="Issue id.")
_NewTitle = typer.Option(None, "--title", help="New title.")
_NewBody = typer.Option(None, "--body", help="New body.")
_Reason = typer.Option("resolved", "--reason", help="resolved, wontfix, or duplicate.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="open")
def open_issue(
    ctx: typer.Context,
    title: str = _Title,
    body: str | None = _Body,
    ref: list[str] = _Ref,
    blocks: list[str] = _Blocks,
    pretty: bool = _Pretty,
) -> None:
    """Open an issue."""
    match board_controller(ctx).open_issue(OpenIssue(Path.cwd().resolve(), title, body, tuple(blocks), tuple(ref))):
        case Opened(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Nowhere(missing_id):
            nowhere(missing_id, pretty=pretty)
        case Missing(card_id):
            refuse("CardNotFoundError", f"no card with id {card_id}", pretty=pretty)


@app.command(name="list")
def list_issues(ctx: typer.Context, status: str | None = _StatusFilter, pretty: bool = _Pretty) -> None:
    """List issues, oldest first."""
    match board_controller(ctx).list_issues(ListIssues(Path.cwd().resolve(), status)):
        case Filed(details):
            render(_lines(details) if pretty else [issue_detail(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Invalid(invalid):
            refuse("InvalidStatusError", f"invalid issue status {invalid!r}; use one of open, closed", pretty=pretty)


def _lines(details: Sequence[IssueDetail]) -> str:
    return "\n".join(f"{detail.issue.id}  [{detail.issue.status}]  {detail.issue.title}" for detail in details)


@app.command(name="update")
def update_issue(
    ctx: typer.Context,
    issue_id: str = _IssueId,
    title: str | None = _NewTitle,
    body: str | None = _NewBody,
    pretty: bool = _Pretty,
) -> None:
    """Edit an issue's title or body."""
    match board_controller(ctx).update_issue(UpdateIssue(Path.cwd().resolve(), issue_id, title, body)):
        case Revised(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Absent(absent_id):
            refuse("IssueNotFoundError", f"no issue with id {absent_id}", pretty=pretty)
        case Elsewhere(foreign_id, owner):
            elsewhere(foreign_id, owner, pretty=pretty)


@app.command(name="close")
def close_issue(ctx: typer.Context, issue_id: str = _IssueId, reason: str = _Reason, pretty: bool = _Pretty) -> None:
    """Close an issue (unblocks any cards it blocks)."""
    match board_controller(ctx).close_issue(CloseIssue(Path.cwd().resolve(), issue_id, reason)):
        case Closed(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Unreasoned(unreasoned):
            refuse("InvalidCloseReasonError", f"invalid close reason {unreasoned!r}; use one of resolved, wontfix, duplicate",
                   pretty=pretty)
        case Absent(absent_id):
            refuse("IssueNotFoundError", f"no issue with id {absent_id}", pretty=pretty)
        case Elsewhere(foreign_id, owner):
            elsewhere(foreign_id, owner, pretty=pretty)


@app.command(name="reopen")
def reopen_issue(ctx: typer.Context, issue_id: str = _IssueId, pretty: bool = _Pretty) -> None:
    """Reopen a closed issue."""
    match board_controller(ctx).reopen_issue(ReopenIssue(Path.cwd().resolve(), issue_id)):
        case Reopened(detail):
            render(issue_detail(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Absent(absent_id):
            refuse("IssueNotFoundError", f"no issue with id {absent_id}", pretty=pretty)
        case Elsewhere(foreign_id, owner):
            elsewhere(foreign_id, owner, pretty=pretty)
