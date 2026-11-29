from dataclasses import fields

from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Owner


def test_a_node_is_what_the_status_rule_reads_of_an_entity_in_this_order():
    assert [field.name for field in fields(Node)] == ["kind", "title", "owner", "status", "parent_id", "blocked_by"]


def test_a_node_that_is_not_a_card_has_no_parent_and_no_blockers():
    node = Node(kind="issue", title="t", owner=Owner(id="p", name="home"), status="open")
    assert (node.parent_id, node.blocked_by) == (None, ())
