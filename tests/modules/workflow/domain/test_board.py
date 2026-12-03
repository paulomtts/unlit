import pytest
from pydantic import ValidationError

from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode


def test_a_card_with_only_its_id_title_and_status_takes_the_defaults():
    card = Card(id="c1", title="A card", status="todo")
    assert (card.id, card.title, card.status) == ("c1", "A card", "todo")
    assert (card.parent_id, card.description, card.blocked_by, card.created_at) == (None, None, [], None)


@pytest.mark.parametrize("record, fields", [
    pytest.param(Card, {"id": "c1", "title": "t", "status": "todo"}, id="a card drops an unknown key"),
    pytest.param(CardNode, {"id": "c1", "title": "t", "status": "todo"}, id="a node drops an unknown key"),
    pytest.param(BoardComment, {"id": "k1", "body": "b", "author": "unlit"}, id="a comment drops an unknown key"),
])
def test_an_unknown_key_is_ignored(record, fields):
    assert "kind" not in record.model_validate({**fields, "kind": "card"}).model_dump()


@pytest.mark.parametrize("record, fields", [
    pytest.param(Card, {"id": "", "title": "t", "status": "todo"}, id="a card with an empty id"),
    pytest.param(Card, {"id": "c1", "title": "t", "status": ""}, id="a card with an empty status"),
    pytest.param(CardNode, {"id": "", "title": "t", "status": "todo"}, id="a node with an empty id"),
    pytest.param(CardNode, {"id": "c1", "title": "t", "status": ""}, id="a node with an empty status"),
    pytest.param(CardNode, {"id": "c1", "title": "t", "status": "todo", "children": [{"id": "c2", "title": "u", "status": ""}]},
                 id="a node whose child has an empty status"),
])
def test_a_record_without_an_id_or_a_status_is_refused(record, fields):
    with pytest.raises(ValidationError):
        record.model_validate(fields)


def test_a_node_ignores_a_parent_id_and_validates_its_children():
    node = CardNode.model_validate({
        "id": "m", "title": "M", "status": "todo", "parent_id": "x",
        "children": [{"id": "s", "title": "S", "status": "done", "children": [{"id": "t", "title": "T", "status": "todo"}]}],
    })
    assert "parent_id" not in node.model_dump()
    assert [child.id for child in node.children] == ["s"]
    assert isinstance(node.children[0], CardNode)
    assert node.children[0].children[0].id == "t"
    assert node.children[0].children[0].children == []


def test_a_comment_keeps_only_its_id_body_and_author():
    comment = BoardComment.model_validate(
        {"id": "k1", "body": "b", "author": "unlit", "created_at": "2026-01-01T00:00:00+00:00", "entity_id": "c1"})
    assert comment.model_dump() == {"id": "k1", "body": "b", "author": "unlit"}
