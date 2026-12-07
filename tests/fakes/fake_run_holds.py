from collections.abc import Awaitable, Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.lease_row import LeaseRow


class FakeRunHolds:
    """`RunHolds` that answers `returns[method]` (`None` when the method has no entry) and raises `raises[method]` when
    it has one, before anything else. Each call's `(method, arguments)` is kept in `calls`; `controlled` runs its work
    and answers its value, so a held run's work happens as in a real hold."""

    def __init__(
        self, returns: Mapping[str, object] | None = None, raises: Mapping[str, BaseException] | None = None
    ) -> None:
        self.returns = dict(returns or {})
        self.raises = dict(raises or {})
        self.calls: list[tuple[str, tuple[object, ...]]] = []

    def hold(self, root: Path, run_id: str, claims: Sequence[str]) -> str:
        return str(self._answer("hold", root, run_id, tuple(claims)))

    def adopt(self, root: Path, run_id: str, token: str) -> None:
        self._answer("adopt", root, run_id, token)

    def release(self, token: str, *, failed: bool) -> None:
        self._answer("release", token, failed)

    def hand_off(self, token: str) -> None:
        self._answer("hand_off", token)

    def took_over(self, token: str) -> LeaseRow | None:
        answer = self._answer("took_over", token)
        return answer if isinstance(answer, LeaseRow) else None

    def set_holder(self, root: Path, run_id: str, token: str, pid: int) -> None:
        self._answer("set_holder", root, run_id, token, pid)

    def release_handed_off(self, root: Path, run_id: str, token: str) -> None:
        self._answer("release_handed_off", root, run_id, token)

    def controlled[T](self, token: str, work: Callable[[], T], stop: StopSignal) -> T:
        self._answer("controlled", token, work, stop)
        return work()

    async def controlled_async[T](self, token: str, work: Awaitable[T], stop: StopSignal) -> T:
        self._answer("controlled_async", token, work, stop)
        return await work

    def record_run(self, run: Mapping[str, object]) -> None:
        self._answer("record_run", run)

    def record_story(self, story: Mapping[str, object]) -> None:
        self._answer("record_story", story)

    def record_subtask_row(self, story_id: str, subtask: Mapping[str, object]) -> None:
        self._answer("record_subtask_row", story_id, subtask)

    def record_attempt(self, story_id: str, card_id: str, phase_name: str, attempt: Mapping[str, object]) -> None:
        self._answer("record_attempt", story_id, card_id, phase_name, attempt)

    def latest_checkpoint(self, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        answer = self._answer("latest_checkpoint", card_id, turn_only)
        return answer if isinstance(answer, Checkpoint) else None

    def enqueue_comment(self, *, run_id: str, card_id: str, key: str, body: str, now: datetime) -> None:
        self._answer("enqueue_comment", run_id, card_id, key, body, now)

    def mark_comment_posted(self, key: str, comment_id: str, now: datetime) -> None:
        self._answer("mark_comment_posted", key, comment_id, now)

    def record_comment_failure(self, key: str) -> int:
        answer = self._answer("record_comment_failure", key)
        return answer if isinstance(answer, int) else 0

    def called(self, method: str) -> list[tuple[object, ...]]:
        """The arguments of each call of `method`, in order."""
        return [arguments for name, arguments in self.calls if name == method]

    def _answer(self, method: str, *arguments: object) -> object:
        self.calls.append((method, arguments))
        if method in self.raises:
            raise self.raises[method]
        return self.returns.get(method)
