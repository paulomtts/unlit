from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.comment_row import CommentRow
from unlit.modules.runstore.domain.lease_row import LeaseRow


class FakeRunReads:
    """`RunReads` that answers `returns[method]` (`None` when the method has no entry) and raises `raises[method]` when
    it has one. Each call's `(method, arguments)` is kept in `calls`, `is_live` callables included."""

    def __init__(
        self, returns: Mapping[str, object] | None = None, raises: Mapping[str, BaseException] | None = None
    ) -> None:
        self.returns = dict(returns or {})
        self.raises = dict(raises or {})
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    def load_run(self, root: Path, run_id: str) -> Mapping[str, object] | None:
        answer = self._answer("load_run", root, run_id)
        return answer if isinstance(answer, Mapping) else None

    def recorded_run(self, run_id: str) -> Mapping[str, object]:
        answer = self._answer("recorded_run", run_id)
        return answer if isinstance(answer, Mapping) else {}

    def latest_open_checkpoint(self, card_id: str, workflow: str) -> Checkpoint | None:
        answer = self._answer("latest_open_checkpoint", card_id, workflow)
        return answer if isinstance(answer, Checkpoint) else None

    def latest_run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        answer = self._answer("latest_run_checkpoint", run_id, card_id, turn_only)
        return answer if isinstance(answer, Checkpoint) else None

    def checkpoint_cards(self, run_id: str) -> list[tuple[str, str]]:
        answer = self._answer("checkpoint_cards", run_id)
        return list(answer) if isinstance(answer, list) else []

    def live_claim(
        self, root: Path, keys: Sequence[str], excluding: str | None, is_live: Callable[[LeaseRow], bool]
    ) -> tuple[str, LeaseRow] | None:
        answer = self._answer("live_claim", root, tuple(keys), excluding, is_live)
        return answer if isinstance(answer, tuple) else None

    def live_lease(self, run_id: str, is_live: Callable[[LeaseRow], bool]) -> LeaseRow | None:
        answer = self._answer("live_lease", run_id, is_live)
        return answer if isinstance(answer, LeaseRow) else None

    def pending_comments(self, run_id: str | None, card_ids: Sequence[str] | None) -> list[CommentRow]:
        answer = self._answer("pending_comments", run_id, None if card_ids is None else tuple(card_ids))
        return list(answer) if isinstance(answer, list) else []

    def called(self, method: str) -> list[tuple[object, ...]]:
        """The arguments of each call of `method`, in order."""
        return [arguments for name, arguments in self.calls if name == method]

    def _answer(self, method: str, *arguments: object) -> object:
        self.calls.append((method, arguments))
        if method in self.raises:
            raise self.raises[method]
        return self.returns.get(method)
