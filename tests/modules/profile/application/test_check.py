"""Use case: check a profile."""
import copy
from dataclasses import replace
from pathlib import Path

import pytest

from tests.modules.profile.application.helpers import controller, wired
from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.contract import Checked, CheckProfile, Invalid, Problem, Profile, Unreadable

P = Path("unlit.toml")

_DEFAULTS = Profile(
    version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
    harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, CheckProfile(P), Checked(_DEFAULTS, False), id="no file gives the defaults"),
    pytest.param({P: {"run": {"max_concurrent": 2}}}, CheckProfile(P),
                 Checked(replace(_DEFAULTS, max_concurrent=2), True), id="a valid file is read"),
    pytest.param({P: "line 3: expected a value"}, CheckProfile(P), Unreadable("line 3: expected a value"),
                 id="a file that is not TOML is unreadable"),
])
def test_check(given, when, then):
    assert controller(given).check(when) == then


def test_an_invalid_file_names_each_bad_key():
    result = controller({P: {"colour": 1, "run": {"isolation": "x"}}}).check(CheckProfile(P))
    assert isinstance(result, Invalid) and sorted(p.key for p in result.problems) == ["colour", "run.isolation"]


_PROMPTED = {"workflow": {"task": {"step": {"changelog": {"after": "review", "prompt": ".unlit/p.md"}}}}}


def test_check_hands_on_the_prompt_text_and_shows_its_hash():
    path = Path("repo/unlit.toml")
    check, file = wired({path: _PROMPTED}, {Path("repo/.unlit/p.md"): "Be brief.\n"})
    result = check.check(CheckProfile(path))
    assert isinstance(result, Checked) and result.found
    assert result.profile.task_edits["step"]["changelog"]["prompt"] == {"path": ".unlit/p.md", "text": "Be brief.\n"}
    assert result.profile.as_document()["workflow"]["task"]["step"]["changelog"]["prompt"] == {
        "path": ".unlit/p.md", "sha256": "96fb1c7f068c5ce63e2b45fc4aea602d48d5302be6ca033f3e1f0c7148558a49", "bytes": 10,
    }
    assert file.prompts_read == [(Path("repo"), ".unlit/p.md")]


def test_every_unreadable_prompt_is_one_problem_under_its_key():
    document = {"workflow": {
        "quick": {"step": {"a": {"prompt": "a.md"}, "b": {"prompt": "b.md"}}},
        "task": {"step": {"c": {"after": "review", "prompt": "c.md"}}},
    }}
    result = controller({P: document}, {Path("b.md"): "B\n"}).check(CheckProfile(P))
    assert result == Invalid((
        Problem("workflow.quick.step.a.prompt", "names no file: a.md"),
        Problem("workflow.task.step.c.prompt", "names no file: c.md"),
    ))


def test_a_form_problem_is_reported_before_any_prompt_is_read():
    document = {"workflow": {"Bad": {"verify": False}, "task": {"step": {"c": {"prompt": "c.md"}}}}}
    check, file = wired({P: document})
    result = check.check(CheckProfile(P))
    assert isinstance(result, Invalid) and [problem.key for problem in result.problems] == ["workflow.Bad"]
    assert file.prompts_read == []


def test_a_profile_without_a_prompt_reads_no_prompt():
    document = {"workflow": {"task": {"verify": False, "step": {"c": {"after": "review"}}}}}
    check, file = wired({P: document})
    assert check.check(CheckProfile(P)) == Checked(read_profile(document), True)
    assert file.prompts_read == []


def test_the_document_read_is_not_changed():
    document = {"workflow": {
        "quick": {"remove": ["spec"]},
        "task": {"verify": False, "step": {"changelog": {"after": "review", "prompt": ".unlit/p.md"}}},
    }}
    before = copy.deepcopy(document)
    result = controller({P: document}, {Path(".unlit/p.md"): "Be brief.\n"}).check(CheckProfile(P))
    assert isinstance(result, Checked)
    assert document == before
