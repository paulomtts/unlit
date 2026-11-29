from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn

import typer

from unlit.cli.commands.board import abroad, document_summary, escaped, malformed, outside
from unlit.cli.dependencies import board_controller
from unlit.cli.terminal import refuse, render
from unlit.modules.board.contract import (
    Abroad,
    AddDocument,
    Ambiguous,
    Amended,
    Catalogued,
    Diverged,
    DocumentDetail,
    Escaped,
    ListDocuments,
    Malformed,
    Outside,
    Plain,
    Restored,
    RestoreDocument,
    Sourceless,
    Taken,
    Tracked,
    Unbacked,
    Untracked,
    UpdateDocument,
)

app = typer.Typer(help="Register and track markdown documents.", no_args_is_help=True)

_Path = typer.Argument(..., metavar="PATH", help="Path to a .md file inside the project.")
_Title = typer.Option(None, "--title", help="Title (default: filename stem).")
_Tag = typer.Option([], "--tag", help="Tag (repeatable).")
_Missing = typer.Option(False, "--missing", help="Only documents whose source file is gone.")
_WantedTag = typer.Option([], "--tag", help="Only documents with this tag (repeatable: all must match).")
_DocId = typer.Argument(..., metavar="DOC_ID", help="Document id.")
_NewPath = typer.Option(None, "--path", help="Record a move/rename to this path.")
_NewTitle = typer.Option(None, "--title", help="New title.")
_Force = typer.Option(False, "--force", help="Overwrite a source file that differs.")
_Pretty = typer.Option(False, "--pretty", "--human", help="Human-readable output.")


@app.command(name="add")
def add(ctx: typer.Context, path: Path = _Path, title: str | None = _Title, tags: list[str] = _Tag, pretty: bool = _Pretty) -> None:
    """Register a markdown file as a document; unlit keeps a backup of it."""
    match board_controller(ctx).add_document(AddDocument(Path.cwd().resolve(), path, title, tuple(tags))):
        case Tracked(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Plain() | Sourceless() | Taken() | Ambiguous() as refused:
            _misplaced(refused, pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="list")
def list_documents(ctx: typer.Context, tags: list[str] = _WantedTag, missing: bool = _Missing, pretty: bool = _Pretty) -> None:
    """List documents, syncing each backup first."""
    match board_controller(ctx).list_documents(ListDocuments(Path.cwd().resolve(), missing, tuple(tags))):
        case Catalogued(details):
            render(_lines(details) if pretty else [document_summary(detail) for detail in details], pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Malformed(tag):
            malformed(tag, pretty=pretty)


@app.command(name="update")
def update(ctx: typer.Context, doc_id: str = _DocId, path: Path | None = _NewPath, title: str | None = _NewTitle,
           pretty: bool = _Pretty) -> None:
    """Sync unlit's backup after editing a document (run this after every edit)."""
    match board_controller(ctx).update_document(UpdateDocument(Path.cwd().resolve(), doc_id, path, title)):
        case Amended(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Untracked(document_id):
            _untracked(document_id, pretty=pretty)
        case Abroad(document_id, owner):
            abroad(document_id, owner, pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Plain() | Sourceless() | Taken() | Ambiguous() as refused:
            _misplaced(refused, pretty=pretty)


@app.command(name="restore")
def restore(ctx: typer.Context, doc_id: str = _DocId, force: bool = _Force, pretty: bool = _Pretty) -> None:
    """Write unlit's backup back to the document's source path."""
    match board_controller(ctx).restore_document(RestoreDocument(Path.cwd().resolve(), doc_id, force)):
        case Restored(detail):
            render(document_summary(detail), pretty=pretty)
        case Outside(start):
            outside(start, pretty=pretty)
        case Untracked(document_id):
            _untracked(document_id, pretty=pretty)
        case Abroad(document_id, owner):
            abroad(document_id, owner, pretty=pretty)
        case Unbacked(document_id):
            refuse("DocumentContentLostError", f"no backup exists for document {document_id}", pretty=pretty)
        case Escaped(shown, root):
            escaped(shown, root, pretty=pretty)
        case Diverged(source_path):
            refuse("RestoreConflictError", f"{source_path} exists and differs from unlit's backup; pass --force to overwrite it",
                   pretty=pretty)


def _untracked(document_id: str, *, pretty: bool) -> NoReturn:
    refuse("DocumentNotFoundError", f"no document with id {document_id}", pretty=pretty)


def _misplaced(refused: Plain | Sourceless | Taken | Ambiguous, *, pretty: bool) -> NoReturn:
    match refused:
        case Plain(shown):
            refuse("NotMarkdownError", f"{shown} is not a .md file", pretty=pretty)
        case Sourceless(shown):
            refuse("DocumentSourceNotFoundError", f"{shown} does not exist", pretty=pretty)
        case Taken(source_path, document_id):
            refuse("DuplicatePathError", f"{source_path} is already registered as document {document_id}", pretty=pretty)
        case Ambiguous(stem, source_path):
            refuse("DuplicateStemError", f"a document named {stem!r} is already registered ({source_path}); "
                                         f"rename one of the files so [[{stem}]] stays unambiguous", pretty=pretty)


def _lines(details: Sequence[DocumentDetail]) -> str:
    return "\n".join(_line(detail) for detail in details)


def _line(detail: DocumentDetail) -> str:
    line = f"{detail.document.id}  [{detail.state}]  {detail.document.title}  ({detail.document.source_path})"
    return (line + "  " + " ".join(f"#{tag}" for tag in detail.tags)) if detail.tags else line
