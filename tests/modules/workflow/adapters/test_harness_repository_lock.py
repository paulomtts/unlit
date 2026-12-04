from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from unlit.modules.harness.contract import HoldProjectLock, LockHeld, LockRefused, LockTimedOut
from unlit.modules.workflow.adapters.harness_repository_lock import HarnessRepositoryLock
from unlit.modules.workflow.domain.errors import RepositoryLockTimeoutError


class Stub:
    """Answers `hold_project_lock` with `answer`; `events` records the commands and the lock's enter and exit."""

    def __init__(self, answer: object | None = None) -> None:
        self.events: list[object] = []
        self.answer = LockHeld(self.lock()) if answer is None else answer

    @contextmanager
    def lock(self) -> Iterator[None]:
        self.events.append("enter")
        try:
            yield
        finally:
            self.events.append("exit")

    def hold_project_lock(self, cmd: HoldProjectLock) -> object:
        self.events.append(cmd)
        return self.answer


def test_a_held_lock_is_held_for_the_block_and_released_after_it_raised() -> None:
    stub = Stub()

    def block() -> None:
        with HarnessRepositoryLock(stub).held("/w/repo"):
            stub.events.append("block")
            raise KeyError("boom")

    with pytest.raises(KeyError):
        block()
    assert stub.events == [HoldProjectLock(Path("/w/repo"), "git", None), "enter", "block", "exit"]


def test_the_wait_is_the_one_given() -> None:
    stub = Stub()
    with HarnessRepositoryLock(stub, timeout=2.5).held("/w/repo"):
        pass
    assert stub.events[0] == HoldProjectLock(Path("/w/repo"), "git", 2.5)


@pytest.mark.parametrize("answer, message", [
    pytest.param(LockTimedOut(Path("/d/locks/git.lock"), 600.0),
                 "timed out after 600.0s waiting for the git lock /d/locks/git.lock", id="timed out"),
    pytest.param(LockRefused("RuntimeError", "this thread holds the board lock"),
                 "RuntimeError: this thread holds the board lock", id="refused"),
])
def test_a_refused_lock_is_a_lock_timeout_with_nothing_held(answer, message) -> None:
    stub = Stub(answer)
    with pytest.raises(RepositoryLockTimeoutError) as refused, HarnessRepositoryLock(stub).held("/w/repo"):
        stub.events.append("block")
    assert ((refused.value.repo, str(refused.value)), stub.events) == (
        ("/w/repo", message), [HoldProjectLock(Path("/w/repo"), "git", None)]
    )
