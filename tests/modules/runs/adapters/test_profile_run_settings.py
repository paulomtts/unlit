from dataclasses import replace
from pathlib import Path

import pytest

from unlit.modules.profile.contract import Checked, CheckProfile, CheckResult, Invalid, Problem, Profile, Unreadable
from unlit.modules.runs.adapters.profile_run_settings import ProfileRunSettings
from unlit.modules.runs.domain.errors import InvalidProfileError, UnreadableProfileError
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.settings import ProfileValues

REPO = Path("/w/repo")
PROFILE_FILE = REPO / "unlit.toml"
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

FULL = Profile(
    version=1,
    base_branch="develop",
    max_concurrent=2,
    isolation="unshare",
    verify_commands=("uv run pytest -q", "uv run ruff check"),
    harness_timeout=900,
    harness_timeouts=(("implement", 3600), ("plan", 120)),
    specs_dir="d/specs",
    plans_dir="d/plans",
)
"""A profile that sets every key."""


class StubProfile:
    """Answers every `check` with `answer`; keeps each command asked, in order."""

    def __init__(self, answer: CheckResult) -> None:
        self.answer = answer
        self.asked: list[CheckProfile] = []

    def check(self, cmd: CheckProfile) -> CheckResult:
        self.asked.append(cmd)
        return self.answer


def test_the_file_asked_for_is_unlit_toml_in_the_repository():
    stub = StubProfile(Checked(SILENT, found=False))

    ProfileRunSettings(stub).profile_values(REPO)

    assert stub.asked == [CheckProfile(PROFILE_FILE)]


@pytest.mark.parametrize("profile, expected", [
    pytest.param(FULL, ProfileValues(
        base_branch="develop",
        max_concurrent=2,
        isolation="unshare",
        verify=("uv run pytest -q", "uv run ruff check"),
        harness_timeout=900.0,
        harness_timeouts={"implement": 3600.0, "plan": 120.0},
        specs_dir="d/specs",
        plans_dir="d/plans",
    ), id="every-key"),
    pytest.param(replace(SILENT, harness_timeouts=(("review", 600),)), ProfileValues(
        max_concurrent=4,
        isolation="auto",
        harness_timeouts={"review": 600.0},
        specs_dir="docs/superpowers/specs",
        plans_dir="docs/superpowers/plans",
    ), id="per-phase-only"),
])
def test_a_found_profile_becomes_its_values(profile, expected):
    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values == expected
    assert (type(values.harness_timeouts), {type(seconds) for seconds in values.harness_timeouts.values()}) == (
        dict, {float},
    )


def test_the_profile_default_timeout_is_a_float():
    values = ProfileRunSettings(StubProfile(Checked(FULL, found=True))).profile_values(REPO)

    assert type(values.harness_timeout) is float


def test_empty_verify_commands_and_timeouts_read_as_silent():
    values = ProfileRunSettings(StubProfile(Checked(SILENT, found=True))).profile_values(REPO)

    assert values == ProfileValues(
        max_concurrent=4,
        isolation="auto",
        specs_dir="docs/superpowers/specs",
        plans_dir="docs/superpowers/plans",
    )


def test_a_missing_profile_says_nothing():
    values = ProfileRunSettings(StubProfile(Checked(FULL, found=False))).profile_values(REPO)

    assert values == ProfileValues()


def test_an_invalid_profile_raises_its_problems():
    problems = (
        Problem("run.max_concurrent", "must be 1 or more"),
        Problem("docs.specs", "must be a non-empty relative path"),
    )

    with pytest.raises(InvalidProfileError) as raised:
        ProfileRunSettings(StubProfile(Invalid(problems))).profile_values(REPO)

    assert (raised.value.path, raised.value.problems, str(raised.value)) == (
        PROFILE_FILE,
        (("run.max_concurrent", "must be 1 or more"), ("docs.specs", "must be a non-empty relative path")),
        "/w/repo/unlit.toml is not a valid profile: run.max_concurrent: must be 1 or more;"
        " docs.specs: must be a non-empty relative path",
    )


def test_an_unreadable_profile_raises_its_reason():
    with pytest.raises(UnreadableProfileError) as raised:
        ProfileRunSettings(StubProfile(Unreadable("Expected '=' after a key"))).profile_values(REPO)

    assert (raised.value.path, raised.value.reason) == (PROFILE_FILE, "Expected '=' after a key")


def test_a_relative_repository_is_refused_and_nothing_is_asked():
    stub = StubProfile(Checked(SILENT, found=False))

    with pytest.raises(ValueError, match="absolute") as raised:
        ProfileRunSettings(stub).profile_values(Path("repo"))

    assert (str(raised.value), stub.asked) == ("profile_values needs an absolute repo_dir, got PosixPath('repo')", [])


@pytest.mark.parametrize("max_fixes, protected", [
    pytest.param(2, (), id="the-defaults"),
    pytest.param(4, ("tests/architecture/test_rules.py",), id="max-fixes-and-protected-set"),
    pytest.param(9, ("a.py",), id="max-fixes-out-of-bounds"),
])
def test_empty_check_commands_read_as_no_checker(max_fixes, protected):
    profile = replace(FULL, check_commands=(), check_max_fixes=max_fixes, check_protected=protected)

    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values.check is None


def test_check_commands_become_a_check_config():
    profile = replace(
        FULL,
        check_commands=("uv run xlint", "uv run pytest -q"),
        check_max_fixes=3,
        check_protected=("tests/b.py", "tests/a.py"),
    )

    check = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO).check

    assert (check, type(check.commands), type(check.protected)) == (
        CheckConfig(commands=["uv run xlint", "uv run pytest -q"], max_fixes=3, protected=["tests/b.py", "tests/a.py"]),
        list,
        list,
    )


def test_a_missing_profile_has_no_checker():
    profile = replace(FULL, check_commands=("make check",))

    values = ProfileRunSettings(StubProfile(Checked(profile, found=False))).profile_values(REPO)

    assert (values, values.check) == (ProfileValues(), None)


TASK_EDITS = {"name": "task", "remove": ["validate_plan"]}


def test_a_profile_with_a_task_flow_reports_its_edits():
    profile = replace(FULL, flows=(("task", TASK_EDITS),))

    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values.task_edits == {"name": "task", "remove": ["validate_plan"]}


@pytest.mark.parametrize("flows", [
    pytest.param((), id="no-flow"),
    pytest.param((("milestone", {"name": "milestone", "remove": ["validate_plan"]}),), id="a-flow-other-than-task"),
    pytest.param((("task", {"name": "task"}),), id="a-task-flow-that-wrote-no-key"),
])
def test_a_profile_with_no_task_flow_reports_no_edits(flows):
    profile = replace(FULL, flows=flows)

    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values.task_edits is None


def test_a_missing_profile_has_no_edits():
    profile = replace(FULL, flows=(("task", TASK_EDITS),))

    values = ProfileRunSettings(StubProfile(Checked(profile, found=False))).profile_values(REPO)

    assert (values, values.task_edits) == (ProfileValues(), None)


FAST_EDITS = {"name": "fast", "remove": ["spec"]}


@pytest.mark.parametrize("flows, reported", [
    pytest.param((("task", TASK_EDITS), ("fast", FAST_EDITS), ("quick", {"name": "quick"})),
                 {"task": TASK_EDITS, "fast": FAST_EDITS}, id="the-flows-that-wrote-a-key"),
    pytest.param((("fast", FAST_EDITS), ("task", TASK_EDITS)), {"fast": FAST_EDITS, "task": TASK_EDITS},
                 id="in-file-order"),
    pytest.param((), None, id="no-flow"),
    pytest.param((("quick", {"name": "quick"}),), None, id="only-a-flow-that-wrote-no-key"),
])
def test_the_flows_that_wrote_a_key_are_reported_by_name(flows, reported):
    values = ProfileRunSettings(StubProfile(Checked(replace(FULL, flows=flows), found=True))).profile_values(REPO)

    assert (values.flows, list(values.flows or ())) == (reported, list(reported or ()))
