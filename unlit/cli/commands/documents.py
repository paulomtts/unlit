from collections.abc import Sequence
from pathlib import Path

import typer

from unlit.cli.commands.board import document_summary, escaped, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    AddDocument,
    Ambiguous,
    Catalogued,
    DocumentDetail,
    Escaped,
    ListDocuments,
    Outside,
    Plain,
    Sourceless,
    Taken,
    Tracked,
)

app = typer.Typer(help="Register and track markdown documents.", no_args_is_help=True)

_Path = typer.Argument(..., metavar="PATH", help="Path to a .md file inside the project.")
_Title = typer.Option(None, "--title", help="Title (default: filename stem).")
_Missing = typer.Option(False, "--missing", help="Only documents whose source file is gone.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, path: Path = _Path, title: str | None = _Title, pretty: bool = _Pretty) -> None:
    """Register a markdown file as a document; unlit keeps a backup of it."""
    match board_controller(ctx).add_document(AddDocument(Path.cwd().resolve(), path, title)):
        case Tracked(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Plain(shown):
            refuse("NotMarkdownError", f"{shown} is not a .md file", pretty=pretty)
        case Sourceless(shown):
            refuse("DocumentSourceNotFoundError", f"{shown} does not exist", pretty=pretty)
        case Taken(source_path, document_id):
            refuse("DuplicatePathError", f"{source_path} is already registered as document {document_id}", pretty=pretty)
        case Ambiguous(stem, source_path):
            refuse("DuplicateStemError", f"a document named {stem!r} is already registered ({source_path}); "
                                         f"rename one of the files so [[{stem}]] stays unambiguous", pretty=pretty)


@app.command(name="list")
def list_documents(ctx: typer.Context, missing: bool = _Missing, pretty: bool = _Pretty) -> None:
    """List documents, syncing each backup first."""
    match board_controller(ctx).list_documents(ListDocuments(Path.cwd().resolve(), missing)):
        case Catalogued(details):
            render(_lines(details) if pretty else [document_summary(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)


def _lines(details: Sequence[DocumentDetail]) -> str:
    return "\n".join(f"{detail.document.id}  [{detail.state}]  {detail.document.title}  ({detail.document.source_path})"
                     for detail in details)
