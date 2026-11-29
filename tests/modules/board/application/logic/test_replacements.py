import pytest

from unlit.modules.board.application.logic.replacements import replacements
from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Card, Comment, Document, Issue, ProjectRecord, Removed, Replacement

OLD = "2026-01-02T03:04:05.000006+00:00"
HOME = ProjectRecord(id="aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", name="home", root_path="/r/home", created_at=OLD)
AWAY = ProjectRecord(id="bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", name="away", root_path="/r/away", created_at=OLD)
NEW = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"
M1 = "e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7"
ZERO = Removed(0, 0, 0, 0)
ENTRY = IncomingEntry(None, (IncomingCard(Card(C1, "t", None, "todo", None, OLD, OLD), ()),
                             IncomingCard(Card(C2, "t", None, "todo", C1, OLD, OLD), ())),
                      (Issue(I1, "t", None, "open", None, OLD, OLD),),
                      (IncomingDocument(Document(D1, "n", "docs/n.md", "n", "h", OLD, OLD), None),),
                      (Comment(M1, C1, "a", "b", OLD),), (), ())
EMPTY = IncomingEntry(None, (), (), (), (), (), ())
ADDED = Removed(2, 1, 1, 1)


@pytest.mark.parametrize("placed, held, expected", [
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(1, 0, 0, 0)}, (Replacement(HOME, Removed(1, 0, 0, 0), ADDED),),
                 id="a target holding only a card without comments (brd test_snapshot.py:923)"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(0, 1, 0, 0)}, (Replacement(HOME, Removed(0, 1, 0, 0), ADDED),),
                 id="a target holding only an issue"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(0, 0, 1, 0)}, (Replacement(HOME, Removed(0, 0, 1, 0), ADDED),),
                 id="a target holding only a document"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: Removed(1, 0, 0, 1)}, (Replacement(HOME, Removed(1, 0, 0, 1), ADDED),),
                 id="a target holding a card with a comment"),
    pytest.param((PlacedEntry(HOME, False, ENTRY),), {HOME.id: ZERO}, (), id="an empty target the import does not register is none"),
    pytest.param((PlacedEntry(NEW, True, ENTRY),), {}, (), id="a project the import registers is never one"),
    pytest.param((PlacedEntry(AWAY, False, EMPTY), PlacedEntry(NEW, True, ENTRY), PlacedEntry(HOME, False, ENTRY)),
                 {AWAY.id: Removed(0, 0, 0, 2), HOME.id: Removed(3, 0, 0, 0)},
                 (Replacement(AWAY, Removed(0, 0, 0, 2), ZERO), Replacement(HOME, Removed(3, 0, 0, 0), ADDED)),
                 id="in file order, each with its own entry's counts"),
])
def test_replacements(placed, held, expected):
    assert replacements(placed, held) == expected
