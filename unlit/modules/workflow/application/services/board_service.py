from contextlib import AbstractContextManager, ExitStack
from pathlib import Path

from unlit.modules.workflow.application.logic.repository_git import required_repo
from unlit.modules.workflow.application.ports.board import BoardPort
from unlit.modules.workflow.domain.board import BoardComment, Card, CardNode


class BoardService:
    """Reads the board of a repository given by its absolute path, adds comments to its cards and holds its write
    lock."""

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

    def comment_add(self, repo: object, card_id: str, body: str, author: str) -> str:
        """Adds one comment with `body` exactly as given, by `author`, to the card `card_id` of the board of the
        repository at `repo`, with no lock, and answers the id the board gave it. Not safe to repeat: a second call adds
        a second comment with a new id.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("add_card_comment needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates, and the comment is then not written."""
        return self._board.comment_add(card_id, body, author=author, repo_dir=Path(required_repo(repo, "add_card_comment")))

    def comment_list(self, repo: object, card_id: str) -> list[BoardComment]:
        """Every comment of the card `card_id` of the board of the repository at `repo`, oldest first, read fresh with no
        lock; empty for a card with no comment.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("list_card_comments needs an absolute path for repo, got <repo!r>")` is raised and the board is not
        asked. A `BoardError` from the board propagates."""
        return self._board.comment_list(card_id, repo_dir=Path(required_repo(repo, "list_card_comments")))

    def held_lock(self, repo: object) -> AbstractContextManager[None]:
        """The board's write lock for the repository at `repo`, taken now by the calling thread, as a context manager
        that already holds it: `with` on it does not wait and does not take the lock a second time, and its block runs
        holding the lock. Leaving the block releases this hold, by a normal exit or by an exception, which is not
        swallowed. The lock is reentrant on one thread and exclusive across threads and processes.

        `repo` must be a string or a `Path` whose stripped text is a non-empty absolute path; otherwise
        `ValueError("hold_board_lock needs an absolute path for repo, got <repo!r>")` is raised and no lock is asked
        for. A `BoardLockError` from the board's lock propagates, and nothing is held."""
        lock = self._board.write_lock(Path(required_repo(repo, "hold_board_lock")))
        held = ExitStack()
        held.enter_context(lock)
        return held
