from pathlib import Path

from unlit.modules.workflow.application.logic.repository_git import required_repo
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import Card, CardNode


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

    def tree(self, repo: object, card_id: str) -> CardNode:
        """The card `card_id` of the board of the repository at `repo` with its descendants nested under `children`, in
        the board's order, read fresh with no lock, each status as the board resolves it.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("read_card_tree needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates."""
        return self._board.tree(card_id, repo_dir=Path(required_repo(repo, "read_card_tree")))

    def roots(self, repo: object) -> list[CardNode]:
        """Every top-level card of the board of the repository at `repo`, in the board's order, each with its
        descendants nested as `tree` gives them, read fresh with no lock; empty for a board with no cards.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("read_board_roots needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates."""
        return self._board.roots(repo_dir=Path(required_repo(repo, "read_board_roots")))
