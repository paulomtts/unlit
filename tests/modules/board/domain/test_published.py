from dataclasses import fields

from unlit.modules.board.domain.published import Card, Owner


def test_a_card_opens_its_detail_with_its_fields_in_this_order():
    names = [field.name for field in fields(Card)]
    assert names == ["id", "title", "description", "status", "parent_id", "created_at", "updated_at"]


def test_an_owner_is_a_project_id_and_name():
    assert [field.name for field in fields(Owner)] == ["id", "name"]
