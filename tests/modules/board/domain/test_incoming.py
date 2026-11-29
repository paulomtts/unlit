from dataclasses import FrozenInstanceError, fields

import pytest

from unlit.modules.board.domain.incoming import IncomingCard, IncomingDocument, IncomingEntry, PlacedEntry
from unlit.modules.board.domain.published import Card, Document, Issue, ProjectRecord

OLD = "2026-01-02T03:04:05.000006+00:00"
RECORD = ProjectRecord(id="5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e", name="source", root_path="/r/source", created_at=OLD)
C1 = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"
C2 = "c2c2c2c2-c2c2-4c2c-8c2c-c2c2c2c2c2c2"
I1 = "91919191-9191-4919-8919-919191919191"
D1 = "d0d0d0d0-d0d0-4d0d-8d0d-d0d0d0d0d0d0"


def _card(card_id: str, parent_id: str | None = None) -> IncomingCard:
    return IncomingCard(Card(card_id, "t", None, "todo", parent_id, OLD, OLD), ())


def test_the_incoming_records_name_their_fields_in_this_order():
    assert ([field.name for field in fields(IncomingCard)], [field.name for field in fields(IncomingDocument)],
            [field.name for field in fields(IncomingEntry)]) == (
        ["card", "blocked_by"], ["document", "content"], ["project", "cards", "issues", "documents", "comments", "tags", "refs"])


def test_an_entrys_entity_ids_are_its_cards_then_its_issues_then_its_documents_each_in_order():
    entry = IncomingEntry(RECORD, (_card(C2), _card(C1, C2)), (Issue(I1, "t", None, "open", None, OLD, OLD),),
                          (IncomingDocument(Document(D1, "n", "docs/n.md", "n", "h", OLD, OLD), None),), (), (), ())
    assert entry.entity_ids() == (C2, C1, I1, D1)


def test_an_empty_entry_has_no_entity_ids():
    assert IncomingEntry(RECORD, (), (), (), (), (), ()).entity_ids() == ()


def test_the_incoming_records_are_frozen_and_equal_by_value():
    entry = IncomingEntry(RECORD, (_card(C1),), (), (), (), (), ())
    with pytest.raises(FrozenInstanceError):
        entry.cards = ()
    assert entry == IncomingEntry(ProjectRecord(RECORD.id, "source", "/r/source", OLD), (_card(C1),), (), (), (), (), ())


def test_an_entry_may_record_no_project():
    entry = IncomingEntry(None, (_card(C1),), (), (), (), (), ())
    assert (entry.project, entry.entity_ids()) == (None, (C1,))


def test_a_placed_entry_names_its_target_whether_the_import_registers_it_and_its_entry():
    entry = IncomingEntry(None, (), (), (), (), (), ())
    placed = PlacedEntry(RECORD, True, entry)
    with pytest.raises(FrozenInstanceError):
        placed.registered = False
    assert ([field.name for field in fields(PlacedEntry)], placed) == (
        ["target", "registered", "entry"], PlacedEntry(ProjectRecord(RECORD.id, "source", "/r/source", OLD), True,
                                                       IncomingEntry(None, (), (), (), (), (), ())))
