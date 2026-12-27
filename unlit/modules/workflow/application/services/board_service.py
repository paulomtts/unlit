from pathlib import Path

from unlit.modules.workflow.application.logic.repository_git import required_repo
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import Card


class BoardService:
    """Reads the board of a repository given by its absolute path."""

    def __init__(self, board: BoardPort) -> None:
        self._board = board

    def show(self, repo: object, card_id: str) -> Card:
        """The card `card_id` of the board of the repository at `repo`, read fresh with no lock, its status as the board
        resolves it.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("read_card needs an absolute path for repo, got <repo!r>")` is raised and the board is not asked. A
        `BoardError` from the board propagates."""
        return self._board.show(card_id, repo_dir=Path(required_repo(repo, "read_card")))
