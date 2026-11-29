import pytest

from tests.modules.board.builders import AWAY, HOME, a_document, a_node
from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.domain.errors import EntityInOtherProject, EntityNotFound

GRAPH = {"d1": a_document("Notes"), "f1": a_node(owner=AWAY), "da": a_document("Far", AWAY)}


def test_an_entity_the_project_owns_is_its_node():
    assert owned_node("d1", HOME, GRAPH) == GRAPH["d1"]


def test_an_unknown_id_raises_naming_it():
    with pytest.raises(EntityNotFound) as raised:
        owned_node("nope", HOME, GRAPH)
    assert raised.value.entity_id == "nope"


@pytest.mark.parametrize("entity_id, kind", [
    pytest.param("f1", "card", id="another project's card"),
    pytest.param("da", "document", id="another project's document"),
])
def test_another_projects_entity_raises_naming_its_kind_and_owner(entity_id, kind):
    with pytest.raises(EntityInOtherProject) as raised:
        owned_node(entity_id, HOME, GRAPH)
    assert (raised.value.entity_id, raised.value.kind, raised.value.owner) == (entity_id, kind, AWAY)


def test_an_id_is_matched_exactly_never_by_prefix():
    with pytest.raises(EntityNotFound):
        owned_node("d", HOME, GRAPH)
