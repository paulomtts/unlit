import pytest

from unlit.modules.board.application.logic.import_report import import_report
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import (
    Card,
    Comment,
    Document,
    ImportedProject,
    ImportReport,
    Issue,
    ProjectRecord,
    Removed,
    Replacement,
    StoredRef,
)

OLD = "2026-01-02T03:04:05.000006+00:00"
RECORD = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
STORED = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
RECORDED_HOME = ProjectRecord(id=STORED.id, name="recorded", root_path="/r/elsewhere", created_at="2020-01-01T00:00:00+00:00")
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
C3 = "c3c3c3c3-c3c3-4c3c-8c3c-c3c3c3c3c3c3"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
GHOST = "6a6a6a6a-6a6a-4a6a-8a6a-6a6a6a6a6a6a"
FAR = "bebebebe-bebe-4beb-8beb-bebebebebebe"
ZERO = Removed(0, 0, 0, 0)


def _card(card_id: str, parent_id: str | None = None, blocked_by: tuple[str, ...] = ()) -> IncomingCard:
    return IncomingCard(Card(card_id, "t", None, "todo", parent_id, OLD, OLD), blocked_by)


def _entry(cards=(), issues=(), documents=(), comments=(), refs=()) -> IncomingEntry:
    return IncomingEntry(RECORD, tuple(cards), tuple(issues), tuple(documents), tuple(comments), (), tuple(refs))


NESTED = _entry([_card(C1), _card(C2, C1), _card(C3, C2)], [Issue(I1, "t", None, "open", None, OLD, OLD)],
                [IncomingDocument(Document(D1, "n", "docs/n.md", "n", "h", OLD, OLD), None)], [Comment(M1, C1, "a", "b", OLD)])


def _report(imported: int, cards: int, issues: int, documents: int, comments: int, registered: bool, not_found: int) -> ImportReport:
    line = ImportedProject(STORED, registered, imported, cards, issues, documents, comments, ZERO)
    return ImportReport(imported, cards, issues, documents, comments, (line,), not_found)


@pytest.mark.parametrize("entry, registered, known, expected", [
    pytest.param(NESTED, False, {C1, C2, C3, I1, D1}, _report(5, 3, 1, 1, 1, False, 0),
                 id="cards counted over the nested tree, imported without comments, removed all zero (brd test_snapshot.py:634)"),
    pytest.param(_entry(), True, set(), _report(0, 0, 0, 0, 0, True, 0), id="an empty entry registered"),
    pytest.param(_entry([_card(C1, None, (GHOST,)), _card(C2, None, (GHOST, I1))], refs=[StoredRef(C1, GHOST, "explicit")]), False,
                 {C1, C2, I1}, _report(2, 2, 0, 0, 0, False, 3), id="a ghost target counted at each occurrence (brd test_snapshot.py:573)"),
    pytest.param(_entry([_card(C1, None, (FAR,))], refs=[StoredRef(C1, FAR, "explicit")]), False, {C1, FAR},
                 _report(1, 1, 0, 0, 0, False, 0), id="a target stored in another project is not counted (brd test_snapshot.py:279)"),
])
def test_import_report_of_one_entry(entry, registered, known, expected):
    assert import_report((PlacedEntry(STORED, registered, entry),), (), (STORED,), known) == expected


def test_two_entries_give_two_lines_in_order_their_sums_the_stored_records_and_every_ghost():
    first = _entry([_card(C1, None, (GHOST,))])
    second = _entry([_card(C2), _card(C3, C2)], comments=[Comment(M1, C2, "a", "b", OLD)], refs=[StoredRef(C2, GHOST, "explicit")])
    removed = Removed(4, 0, 0, 1)
    placed = (PlacedEntry(RECORD, True, first), PlacedEntry(RECORDED_HOME, False, second))
    report = import_report(placed, (Replacement(STORED, removed, Removed(2, 0, 0, 1)),), (STORED, RECORD), {C1, C2, C3})
    assert report == ImportReport(3, 3, 0, 0, 1, (ImportedProject(RECORD, True, 1, 1, 0, 0, 0, ZERO),
                                                  ImportedProject(STORED, False, 2, 2, 0, 0, 1, removed)), 2)
