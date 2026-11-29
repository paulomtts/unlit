from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import UUID

from tests.fakes.fake_board_loader import FakeBoardLoader
from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_current_project import FakeCurrentProject
from tests.fakes.fake_document_backups import FakeDocumentBackups
from tests.fakes.fake_document_repo import FakeDocumentRepo
from tests.fakes.fake_id_source import FakeIdSource
from tests.fakes.fake_issue_repo import FakeIssueRepo
from tests.fakes.fake_ref_repo import FakeRefRepo
from tests.fakes.fake_snapshot_file import FakeSnapshotFile
from tests.fakes.fake_source_files import FakeSourceFiles
from tests.fakes.fake_tag_repo import FakeTagRepo
from tests.modules.board.builders import AN_ID, AWAY, AWAY_RECORD, AWAY_ROOT, HOME, HOME_RECORD, NOW, ROOT
from unlit.modules.board.application.controller import BoardController
from unlit.modules.board.application.services.card_service import CardService
from unlit.modules.board.application.services.comment_service import CommentService
from unlit.modules.board.application.services.document_service import DocumentService
from unlit.modules.board.application.services.import_service import ImportService
from unlit.modules.board.application.services.issue_service import IssueService
from unlit.modules.board.application.services.link_service import LinkService
from unlit.modules.board.application.services.ref_service import RefService
from unlit.modules.board.application.services.snapshot_service import SnapshotService
from unlit.modules.board.application.services.tag_service import TagService
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner, ProjectRecord

ROOTS = {HOME.id: ROOT, AWAY.id: AWAY_ROOT}


@dataclass(frozen=True)
class Wired:
    """A controller over fakes, with the fakes a test reads after the call."""

    board: BoardController
    documents: FakeDocumentRepo
    sources: FakeSourceFiles
    backups: FakeDocumentBackups
    tags: FakeTagRepo
    refs: FakeRefRepo
    cards: FakeCardRepo
    issues: FakeIssueRepo
    comments: FakeCommentRepo
    current: FakeCurrentProject


def wired(
    owners: Iterable[Owner] = (HOME, AWAY),
    cards: Iterable[tuple[str, Card]] = (),
    current: Owner | None = HOME,
    now: datetime = NOW,
    ids: tuple[UUID, ...] = (AN_ID,),
    edges: Iterable[tuple[str, str]] = (),
    others: Iterable[tuple[str, str, str, str, str | None]] = (),
    issues: Iterable[tuple[str, Issue]] = (),
    comments: Iterable[Comment] = (),
    author: str | None = "alice",
    documents: Iterable[tuple[str, Document]] = (),
    sources: Mapping[Path, bytes] = {},
    links: Mapping[Path, Path] = {},
    backups: Mapping[str, bytes] = {},
    roots: Mapping[str, Path] = ROOTS,
    tags: Iterable[tuple[str, str]] = (),
    refs: Iterable[tuple[str, str, str]] = (),
    registered: Sequence[ProjectRecord] = (HOME_RECORD, AWAY_RECORD),
    files: Mapping[Path, object] = {},
    refusal: str | None = None,
    folders: Iterable[str] = (),
) -> Wired:
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current, roots, registered), FakeClock(now), FakeIdSource(*ids)
    notes, filed = FakeCommentRepo(repo, comments), FakeIssueRepo(repo, issues)
    papers, sourced, kept = FakeDocumentRepo(repo, documents), FakeSourceFiles(sources, links, folders), FakeDocumentBackups(backups)
    labels, references = FakeTagRepo(repo, tags), FakeRefRepo(repo, filed, notes, refs)
    linker = LinkService(repo, filed, notes, papers, kept, references)
    issue_service = IssueService(filed, repo, project, clock, source, notes, references, linker)
    comment_service = CommentService(notes, repo, project, clock, source, author, linker)
    document_service = DocumentService(papers, sourced, kept, project, clock, source, repo, labels, references, linker)
    card_service = CardService(repo, project, clock, source, issue_service, notes, document_service, references, linker)
    tag_service = TagService(labels, repo, project)
    snapshots = SnapshotService(project, repo, filed, notes, labels, references, document_service)
    loader = FakeBoardLoader(repo, filed, papers, notes, labels, references, project, refusal)
    imports = ImportService(FakeSnapshotFile(files), project, repo, filed, papers, notes, kept, loader, source, clock, sourced, linker)
    board = BoardController(card_service, issue_service, comment_service, document_service, tag_service,
                            RefService(references, repo, project), snapshots, imports)
    return Wired(board=board, documents=papers, sources=sourced, backups=kept, tags=labels, refs=references, cards=repo, issues=filed,
                 comments=notes, current=project)


def controller(**given) -> BoardController:
    """The controller of `wired(**given)`, for a test that reads only the `Result`."""
    return wired(**given).board
