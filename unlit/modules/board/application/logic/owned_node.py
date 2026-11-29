from collections.abc import Mapping

from unlit.modules.board.domain.errors import EntityInOtherProject, EntityNotFound
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Owner


def owned_node(entity_id: str, project: Owner, graph: Mapping[str, Node]) -> Node:
    """The node of `graph` whose id is exactly `entity_id`, when `project` owns it; `EntityNotFound` naming `entity_id`
    when `graph` has no such id; `EntityInOtherProject` naming it, its kind and its owner when another project owns it."""
    node = graph.get(entity_id)
    if node is None:
        raise EntityNotFound(entity_id)
    if node.owner.id != project.id:
        raise EntityInOtherProject(entity_id, node.kind, node.owner)
    return node
