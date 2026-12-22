from dataclasses import dataclass, field, replace
from pathlib import Path

import pytest

from unlit.modules.profile.contract import Checked, CheckProfile, CheckResult, Invalid, Problem, Profile, Unreadable
from unlit.modules.workflow.adapters.profile_project_caps import ProfileProjectCaps
from unlit.modules.workflow.domain.slots import StepCaps

FOLDER = Path("/w/repo")
PROFILE_FILE = FOLDER / "unlit.toml"
WARNING = f"resources: {PROFILE_FILE} could not be read, no project ceiling applies: "
OUT_OF_RANGE = Problem("resources.gates_max", "must be an integer from 1 to 64")
NOT_AN_INTEGER = Problem("resources.gate_nice", "must be an integer")
SILENT = Profile(
    version=1,
    base_branch=None,
    max_concurrent=4,
    isolation="auto",
    verify_commands=(),
    harness_timeout=None,
    harness_timeouts=(),
    specs_dir="docs/superpowers/specs",
    plans_dir="docs/superpowers/plans",
)
"""A profile as `profile` answers for a file that sets nothing: its own defaults."""


@dataclass
class StubProfile:
    """The profile controller's `check`: records each command it is given and answers `answer`."""

    answer: CheckResult
    received: list[CheckProfile] = field(default_factory=list)

    def check(self, cmd: CheckProfile) -> CheckResult:
        self.received.append(cmd)
        return self.answer


@pytest.mark.parametrize("answer, calls, expected", [
    pytest.param(Checked(SILENT, False), 1, (StepCaps(), None), id="no file"),
    pytest.param(Checked(replace(SILENT, gates_max=2), True), 1, (StepCaps(gates_max=2), None), id="two gates"),
    pytest.param(Checked(replace(SILENT, agents_max=3, gates_max=2, gate_nice=5), True), 1, (StepCaps(3, 2, 5), None),
                 id="all three keys"),
    pytest.param(Checked(SILENT, True), 1, (StepCaps(), None), id="a file with no resources table caps nothing"),
    pytest.param(Invalid((OUT_OF_RANGE,)), 1,
                 (StepCaps(), WARNING + "resources.gates_max: must be an integer from 1 to 64"),
                 id="an invalid file warns and caps nothing"),
    pytest.param(Invalid((OUT_OF_RANGE, NOT_AN_INTEGER)), 1,
                 (StepCaps(), WARNING + "resources.gates_max: must be an integer from 1 to 64; resources.gate_nice: must be an integer"),
                 id="two problems are joined in order"),
    pytest.param(Unreadable("Expected ']' at the end of a table declaration (at line 1, column 11)"), 1,
                 (StepCaps(), WARNING + "Expected ']' at the end of a table declaration (at line 1, column 11)"),
                 id="an unreadable file warns and caps nothing"),
    pytest.param(Checked(replace(SILENT, gates_max=2), True), 2, (StepCaps(gates_max=2), None),
                 id="the file is read once"),
    pytest.param(Invalid((OUT_OF_RANGE,)), 2,
                 (StepCaps(), WARNING + "resources.gates_max: must be an integer from 1 to 64"),
                 id="a warning is kept with its answer"),
])
def test_caps(answer, calls, expected):
    stub = StubProfile(answer)
    caps = ProfileProjectCaps(stub)

    answers = [caps.caps(FOLDER) for _ in range(calls)]

    assert (answers, stub.received) == ([expected] * calls, [CheckProfile(PROFILE_FILE)])


def test_two_folders_are_two_reads():
    stub = StubProfile(Checked(replace(SILENT, gates_max=2), True))
    caps = ProfileProjectCaps(stub)

    caps.caps(FOLDER)
    caps.caps(FOLDER / "wt")

    assert stub.received == [CheckProfile(PROFILE_FILE), CheckProfile(FOLDER / "wt" / "unlit.toml")]


def test_an_error_the_controller_raises_propagates():
    class Raising:
        def check(self, cmd: CheckProfile) -> CheckResult:
            raise RuntimeError("the profile module broke")

    with pytest.raises(RuntimeError, match="the profile module broke"):
        ProfileProjectCaps(Raising()).caps(FOLDER)
