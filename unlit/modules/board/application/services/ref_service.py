from collections.abc import Mapping
from pathlib import Path

from unlit.modules.board.application.logic.owned_node import owned_node
from unlit.modules.board.application.logic.required_project import required_project
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.current_project import CurrentProject
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.domain.errors import EntityNotFound, SelfReference
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Reference


class RefService:
    def __init__(self, refs: RefRepo, cards: CardRepo, current: CurrentProject) -> None:
        self._refs = refs
        self._cards = cards
        self._current = current

    def add(self, cwd: Path, src_id: str, dst_id: str) -> tuple[Reference, ...]:
        graph = self._source(cwd, src_id)
        if dst_id not in graph:
            raise EntityNotFound(dst_id)
        if src_id == dst_id:
            raise SelfReference(src_id)
        self._refs.add(src_id, dst_id)
        return self._refs.outgoing(src_id)

    def remove(self, cwd: Path, src_id: str, dst_id: str) -> tuple[Reference, ...]:
        self._source(cwd, src_id)
        self._refs.remove(src_id, dst_id)
        return self._refs.outgoing(src_id)

    def _source(self, cwd: Path, src_id: str) -> Mapping[str, Node]:
        project = required_project(str(cwd), self._current.at(cwd))
        graph = self._cards.graph()
        owned_node(src_id, project, graph)
        return graph
