from pathlib import Path

import pytest

from tests.fakes.fake_agent_launcher import FakeAgentLauncher
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.domain.dispatch import Dispatch, HarnessNames, ProcessEnd

ATTEMPT = Path("/data/unlit/runs/r1/bf8e415b/explore.1")
DISPATCH = Dispatch(harness="fake", model="fake-model", role="explorer", cwd=Path("/work/tree"),
                    prompt_path=ATTEMPT / "prompt.txt", result_path=ATTEMPT / "result.json", timeout=45.0)
LOG = ATTEMPT / "stdout.log"
CLEAN = ProcessEnd(0, False, 1.25, None)
EXIT_3 = ProcessEnd(3, False, 1.25, None)


def files() -> FakeDispatchFiles:
    return FakeDispatchFiles(folders={ATTEMPT}, files={DISPATCH.prompt_path: b"the brief\n"})


@pytest.mark.parametrize("results, ends, then", [
    pytest.param(['{"a": 1}'], [CLEAN], ([CLEAN], b'{"a": 1}'), id="a launch answers its end and lands its result"),
    pytest.param(["one", "two"], [EXIT_3, CLEAN], ([EXIT_3, CLEAN, CLEAN], b"two"),
                 id="the last result and the last end repeat"),
])
def test_launches_answer_their_ends_and_land_their_results(results, ends, then):
    disk = files()
    port: AgentLauncher = FakeAgentLauncher(disk, results, ends)

    answered = [port.launch(DISPATCH, mode="direct", stdout_path=LOG) for _ in then[0]]

    assert (answered, disk.files[DISPATCH.result_path]) == then


def test_no_result_leaves_no_result_file():
    disk = files()

    FakeAgentLauncher(disk, [None], [CLEAN]).launch(DISPATCH, mode="direct", stdout_path=LOG)

    assert DISPATCH.result_path not in disk.files


def test_each_launch_is_recorded_with_the_prompt_it_was_pointed_at():
    fake = FakeAgentLauncher(files(), ["{}"], [CLEAN])

    fake.launch(DISPATCH, mode="bwrap", stdout_path=LOG)

    assert (fake.calls, fake.prompts) == ([(DISPATCH, "bwrap", LOG)], ["the brief\n"])


def test_the_fake_lands_its_files_through_no_port_call():
    disk = files()

    FakeAgentLauncher(disk, ["{}"], [CLEAN]).launch(DISPATCH, mode="direct", stdout_path=LOG)

    assert (disk.calls, disk.writes, LOG in disk.files) == ([], [], True)


def test_a_scripted_exception_is_raised():
    port: AgentLauncher = FakeAgentLauncher(files(), [None], [OSError("the harness binary vanished")])

    with pytest.raises(OSError, match="the harness binary vanished"):
        port.launch(DISPATCH, mode="direct", stdout_path=LOG)


@pytest.mark.parametrize("names, then", [
    pytest.param(None, HarnessNames(frozenset({"fake"}), "fake"), id="the default is the fake harness alone"),
    pytest.param(HarnessNames(frozenset({"fake", "codex"}), "codex"), HarnessNames(frozenset({"fake", "codex"}), "codex"),
                 id="given names are answered"),
])
def test_harnesses(names, then):
    port: AgentLauncher = FakeAgentLauncher(files(), [None], [CLEAN], names)

    assert port.harnesses() == then
