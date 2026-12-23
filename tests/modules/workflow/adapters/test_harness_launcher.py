import asyncio
import threading
from pathlib import Path

import pytest

from unlit.kernel.limits import LimitHit
from unlit.kernel.usage import ResourceUse
from unlit.modules.harness.contract import (
    BuildCommand,
    BuildCommandResult,
    CommandBuilt,
    CommandRefused,
    Harnesses,
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchHandle,
    LaunchRefused,
    LaunchResult,
    ListHarnesses,
    Outcome,
)
from unlit.modules.workflow.adapters.harness_launcher import HarnessLauncher
from unlit.modules.workflow.adapters.thread_bridge import ThreadBridge
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd
from unlit.modules.workflow.domain.errors import LaunchFailed

ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
CWD = Path("/work/tree")
PROMPT = ATTEMPT / "prompt.txt"
RESULT = ATTEMPT / "result.json"
LOG = ATTEMPT / "stdout.log"
DISPATCH = Dispatch(harness="claude", model="sonnet", role="explorer", cwd=CWD, prompt_path=PROMPT, result_path=RESULT,
                    timeout=45.0)
ARGV = ("claude", "--model", "sonnet", "-p", f"Read {PROMPT}")
HIT = LimitHit("session", None, "You've hit your session limit")
BUILT = CommandBuilt(ARGV)
EXITED = Launched(Outcome(argv=list(ARGV), exit_code=1, timed_out=False, duration=2.5, stdout_path=LOG), HIT)
USED = ResourceUse(1.5, 2048, 2.5)
MEASURED = Launched(Outcome(argv=list(ARGV), exit_code=1, timed_out=False, duration=2.5, stdout_path=LOG, usage=USED), HIT)
TIMED_OUT = Launched(Outcome(argv=list(ARGV), exit_code=None, timed_out=True, duration=45.0, stdout_path=LOG), None)
HANG_GUARD = 30.0


class Answering:
    def __init__(self, built: BuildCommandResult = BUILT, launched: LaunchResult = EXITED) -> None:
        self.built = built
        self.launched = launched
        self.sent: list[ListHarnesses | BuildCommand | Launch] = []

    def list_harnesses(self, cmd: ListHarnesses) -> Harnesses:
        self.sent.append(cmd)
        return Harnesses(("claude",), "claude")

    def build_command(self, cmd: BuildCommand) -> BuildCommandResult:
        self.sent.append(cmd)
        return self.built

    def launch(self, cmd: Launch) -> LaunchResult:
        self.sent.append(cmd)
        return self.launched


def test_harnesses():
    harness = Answering()

    names = HarnessLauncher(harness).harnesses()

    assert (names, harness.sent) == (HarnessNames(frozenset({"claude"}), "claude"), [ListHarnesses()])


@pytest.mark.parametrize("launched, then", [
    pytest.param(EXITED, ProcessEnd(1, False, 2.5, HIT), id="a non-zero exit ends with its limit hit"),
    pytest.param(TIMED_OUT, ProcessEnd(None, True, 45.0, None), id="a timeout ends with no exit code"),
])
def test_launch(launched, then):
    harness = Answering(launched=launched)

    end = HarnessLauncher(harness).launch(DISPATCH, mode="bwrap", stdout_path=LOG)
    build, launch = harness.sent

    assert (end, build, (launch.mode, launch.argv, launch.cwd, launch.timeout, launch.stdout_path)) == (
        then, BuildCommand("claude", "sonnet", PROMPT, RESULT, CWD), ("bwrap", ARGV, CWD, 45.0, LOG))


def test_the_launchers_usage_reaches_the_process_end():
    end = HarnessLauncher(Answering(launched=MEASURED)).launch(DISPATCH, mode="bwrap", stdout_path=LOG)

    assert end == ProcessEnd(1, False, 2.5, HIT, ResourceUse(1.5, 2048, 2.5))


@pytest.mark.parametrize("built, launched, kind, message, sent", [
    pytest.param(CommandRefused("LookupError", "no adapter for harness 'claude' (adapters: none)"), EXITED,
                 "LookupError", "no adapter for harness 'claude' (adapters: none)", ["BuildCommand"],
                 id="a refused build launches nothing"),
    pytest.param(BUILT, LauncherUnsupported("container", "named but not built"), "LauncherUnsupported",
                 "container: named but not built", ["BuildCommand", "Launch"], id="an unsupported launcher mode"),
    pytest.param(BUILT, IsolationUnavailable("bwrap", "bwrap --bind / / true exited 1"), "IsolationUnavailable",
                 "bwrap: bwrap --bind / / true exited 1", ["BuildCommand", "Launch"], id="an unavailable isolation"),
    pytest.param(BUILT, LaunchRefused("NotADirectoryError", "launcher cwd is not a directory: /work/tree"),
                 "NotADirectoryError", "launcher cwd is not a directory: /work/tree", ["BuildCommand", "Launch"],
                 id="a refused launch"),
])
def test_launch_refuses(built, launched, kind, message, sent):
    harness = Answering(built, launched)

    with pytest.raises(LaunchFailed) as caught:
        HarnessLauncher(harness).launch(DISPATCH, mode="direct", stdout_path=LOG)

    assert (caught.value.kind, caught.value.message, str(caught.value), [type(cmd).__name__ for cmd in harness.sent]) == (
        kind, message, f"{kind}: {message}", sent)


def test_every_launch_gets_a_fresh_unkilled_handle():
    harness = Answering()
    launcher = HarnessLauncher(harness)

    launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)
    launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)
    first, second = harness.sent[1].handle, harness.sent[3].handle

    assert (first is second, first.killed, second.killed) == (False, False, False)


class Process:
    def __init__(self) -> None:
        self.kills = 0
        self.killed = threading.Event()

    def kill(self) -> None:
        self.kills += 1
        self.killed.set()


class Running(Answering):
    def __init__(self) -> None:
        super().__init__()
        self.process = Process()
        self.started = threading.Event()

    def launch(self, cmd: Launch) -> LaunchResult:
        self.sent.append(cmd)
        cmd.handle.attach(self.process)
        self.started.set()
        self.process.killed.wait(HANG_GUARD)
        return EXITED


def test_a_launch_inside_a_bridge_call_carries_the_calls_handle():
    harness = Answering()
    seen: list[LaunchHandle | None] = []

    def runner(phase, context, rendered):
        seen.append(ThreadBridge.current_handle())
        launcher = HarnessLauncher(harness)
        launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)
        launcher.launch(DISPATCH, mode="direct", stdout_path=LOG)

    asyncio.run(ThreadBridge.call_agent(runner, "explore", {}, "brief"))
    handle, first, second = seen[0], harness.sent[1].handle, harness.sent[3].handle

    assert (isinstance(handle, LaunchHandle), first is handle, second is handle, handle.killed) == (
        True, True, True, False)


def test_cancelling_a_bridge_call_kills_the_process_its_launch_started():
    harness = Running()
    finished = threading.Event()

    def runner(phase, context, rendered):
        try:
            return HarnessLauncher(harness).launch(DISPATCH, mode="direct", stdout_path=LOG)
        finally:
            finished.set()

    async def scenario():
        task = asyncio.create_task(ThreadBridge.call_agent(runner, "explore", {}, "brief"))
        assert await asyncio.to_thread(harness.started.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await asyncio.to_thread(finished.wait, HANG_GUARD)

    asyncio.run(scenario())

    assert harness.process.kills == 1
