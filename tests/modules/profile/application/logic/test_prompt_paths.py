import pytest

from unlit.modules.profile.application.logic.prompt_paths import prompt_keys, prompt_path_problem

_NOT_A_PATH = "must be a path"
_OUT_OF_REPOSITORY = "must be a relative path with no '..' part"


@pytest.mark.parametrize("value, problem", [
    pytest.param(5, _NOT_A_PATH, id="a number is not a path"),
    pytest.param(None, _NOT_A_PATH, id="nothing is not a path"),
    pytest.param(["x.md"], _NOT_A_PATH, id="a list is not a path"),
    pytest.param("", _NOT_A_PATH, id="an empty string is not a path"),
    pytest.param("  ", _NOT_A_PATH, id="spaces are not a path"),
    pytest.param("\t\n", _NOT_A_PATH, id="whitespace is not a path"),
    pytest.param("/abs.md", _OUT_OF_REPOSITORY, id="an absolute path"),
    pytest.param("/etc/passwd", _OUT_OF_REPOSITORY, id="an absolute system path"),
    pytest.param("..", _OUT_OF_REPOSITORY, id="the parent alone"),
    pytest.param("../x.md", _OUT_OF_REPOSITORY, id="a leading parent part"),
    pytest.param("../shared/p.md", _OUT_OF_REPOSITORY, id="a sibling folder"),
    pytest.param("a/../b.md", _OUT_OF_REPOSITORY, id="a parent part in the middle"),
    pytest.param("a/..", _OUT_OF_REPOSITORY, id="a trailing parent part"),
    pytest.param("x.md", None, id="a file name is a path"),
    pytest.param("./x.md", None, id="a leading dot part is a path"),
    pytest.param(".unlit/prompts/a.md", None, id="a hidden folder is a path"),
    pytest.param("..x/a.md", None, id="two dots starting a name are a path"),
    pytest.param("a..b.md", None, id="two dots inside a name are a path"),
])
def test_prompt_path_problem(value, problem):
    assert prompt_path_problem(value) == problem


def test_prompt_keys_lists_every_prompt_in_order():
    document = {"workflow": {
        "quick": {"step": {"b": {"prompt": "q.md"}, "a": {"after": "plan"}}},
        "task": {"verify": False, "step": {"z": {"after": "review", "prompt": "z.md"}}},
    }}
    assert prompt_keys(document) == (
        ("quick", "workflow.quick.step.b.prompt", "q.md"),
        ("task", "workflow.task.step.z.prompt", "z.md"),
    )


@pytest.mark.parametrize("document", [
    pytest.param({}, id="no workflow table"),
    pytest.param({"version": 1, "run": {"max_concurrent": 2}}, id="other tables only"),
    pytest.param({"workflow": {"task": {"verify": False}, "quick": {"step": {"a": {"after": "plan"}}}}},
                 id="flows without a prompt"),
])
def test_a_document_without_a_prompt_has_no_prompt_keys(document):
    assert prompt_keys(document) == ()
