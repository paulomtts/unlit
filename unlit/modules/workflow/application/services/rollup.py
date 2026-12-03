from pathlib import Path

from unlit.modules.workflow.application.logic.rollup import (
    MAX_ANCESTRY_DEPTH,
    is_human_terminal,
    rollup_status,
    stored_status,
)
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.errors import BoardError


class RollupService:
    """Writes a card's status on the board and rolls it up the card's ancestors."""

    def __init__(self, board: BoardPort) -> None:
        self._board = board

    def set_status(self, card: str, status: str, repo_dir: Path | None = None) -> dict[str, object]:
        """Writes `status` on `card`, then walks every ancestor up to the root and writes each one whose status, rolled
        up from its direct children, differs from what it stores.

        A card or ancestor whose status only a person sets (`merged`, `canceled`, `archived`, any case) is never
        written; the walk still goes on past it, and past every ancestor left unchanged. Every ancestor is read fresh.
        The whole call holds the board's write lock for `repo_dir` once, and `repo_dir` is passed as given to every
        board call. More than `MAX_ANCESTRY_DEPTH` ancestors raises `BoardError("exceeded maximum ancestry depth")`.
        A `BoardError` from the board propagates; writes made before it stay. An error taking the lock propagates
        before any board call. Safe to repeat.

        Answers `{"card": id, "status": status, "rolled_up": [{"card": id, "status": status}, ...]}`: the statuses the
        board answered with, `rolled_up` holding only the ancestors this call changed, nearest first.
        """
        board = self._board
        with board.write_lock(repo_dir):
            current_card = board.show(card, repo_dir=repo_dir)
            if is_human_terminal(current_card.status):
                written = current_card
            else:
                written = board.set_status(card, status, repo_dir=repo_dir)
            rolled_up: list[dict[str, str]] = []
            current = written.id
            depth = 0
            while True:
                parent_id = board.show(current, repo_dir=repo_dir).parent_id
                if not parent_id:
                    break
                depth += 1
                if depth > MAX_ANCESTRY_DEPTH:
                    raise BoardError("exceeded maximum ancestry depth")
                node = board.tree(parent_id, repo_dir=repo_dir)
                target = rollup_status(child.status for child in node.children)
                if target is not None and not is_human_terminal(node.status) and stored_status(node.status) != target:
                    parent = board.set_status(parent_id, target, repo_dir=repo_dir)
                    rolled_up.append({"card": parent.id, "status": parent.status})
                current = parent_id
            return {"card": written.id, "status": written.status, "rolled_up": rolled_up}
