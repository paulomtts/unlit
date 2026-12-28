"""Unit: `UserScopes` asks the user's systemd manager to move one process, waits until it is moved, and never raises for a
manager that does not do it. The call, the control group and the pause are stubs."""
import subprocess
from collections.abc import Callable

import pytest

from unlit.infra.user_scopes import CALL_TIMEOUT, MOVE_PAUSE, MOVE_READS, UserScopes

OLD = "0::/user.slice/app.slice/session.scope\n"
MOVED = "0::/user.slice/app.slice/unlit-run-42.scope\n"


def answering(result: int | Exception) -> Callable[..., int]:
    def run(argv: list[str], *, timeout: float) -> int:
        if isinstance(result, Exception):
            raise result
        return result

    return run


def test_it_names_the_process_and_waits_until_the_move_is_made():
    calls: list[tuple[list[str], float]] = []
    pauses: list[float] = []
    groups = iter([OLD, OLD, MOVED])

    def run(argv: list[str], *, timeout: float) -> int:
        calls.append((argv, timeout))
        return 0

    answer = UserScopes(run, lambda pid: next(groups), pauses.append).give_own(42)

    [(argv, timeout)] = calls
    assert (answer, pauses, timeout, argv[:3]) == (None, [MOVE_PAUSE] * 2, CALL_TIMEOUT, ["busctl", "--user", "call"])
    assert argv[argv.index("StartTransientUnit") + 2:] == [
        "unlit-run-42.scope", "fail", "2", "PIDs", "au", "1", "42", "CollectMode", "s", "inactive-or-failed", "0",
    ]


def test_a_machine_without_busctl_has_no_scope_to_leave():
    assert UserScopes(answering(FileNotFoundError("busctl")), lambda pid: OLD).give_own(42) is None


@pytest.mark.parametrize("result, said", [
    (1, "exit code 1"),
    (PermissionError("not allowed"), "not allowed"),
    (subprocess.TimeoutExpired(["busctl"], CALL_TIMEOUT), "timed out"),
])
def test_a_manager_that_does_not_answer_is_a_reason_and_not_an_error(result: int | Exception, said: str):
    answer = UserScopes(answering(result), lambda pid: MOVED).give_own(42)

    assert answer is not None and said in answer


def test_a_move_that_is_never_made_is_a_reason_after_the_last_read():
    pauses: list[float] = []

    answer = UserScopes(answering(0), lambda pid: OLD, pauses.append).give_own(42)

    assert (answer, len(pauses)) == ("systemd did not move process 42 into unlit-run-42.scope", MOVE_READS)


def test_a_process_that_is_gone_is_a_reason():
    def gone(pid: int) -> str:
        raise ProcessLookupError("no such process")

    answer = UserScopes(answering(0), gone).give_own(42)

    assert answer is not None and "no such process" in answer
