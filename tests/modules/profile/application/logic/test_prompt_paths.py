import copy

import pytest

from unlit.modules.profile.application.logic.prompt_paths import (
    prompt_keys,
    prompt_path_problem,
    with_prompt_texts,
)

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


def test_with_prompt_texts_loads_every_named_prompt():
    quick_a = {"prompt": "q.md", "after": "plan"}
    quick_b = {"after": "review"}
    quick = {"name": "quick", "step": {"a": quick_a, "b": quick_b}}
    idle = {"name": "idle", "verify": False}
    task_z = {"after": "review", "prompt": "z.md", "blocks": False}
    task = {"name": "task", "verify": False, "step": {"z": task_z}}
    flows = (("quick", quick), ("idle", idle), ("task", task))
    before = copy.deepcopy(flows)
    texts = {"workflow.quick.step.a.prompt": "Q\n", "workflow.task.step.z.prompt": "Z\r\n"}
    result = with_prompt_texts(flows, texts)
    assert result == (
        ("quick", {"name": "quick", "step": {
            "a": {"prompt": {"path": "q.md", "text": "Q\n"}, "after": "plan"}, "b": {"after": "review"}}}),
        ("idle", {"name": "idle", "verify": False}),
        ("task", {"name": "task", "verify": False, "step": {
            "z": {"after": "review", "prompt": {"path": "z.md", "text": "Z\r\n"}, "blocks": False}}}),
    )
    assert flows == before
    assert (result[1][1] is idle, result[0][1]["step"]["b"] is quick_b) == (True, True)
    assert (list(result[2][1]), list(result[2][1]["step"]["z"])) == (
        ["name", "verify", "step"], ["after", "prompt", "blocks"])


def test_with_no_text_every_flow_is_the_one_given():
    quick = {"name": "quick", "step": {"a": {"prompt": "q.md"}}}
    task = {"name": "task", "verify": False}
    result = with_prompt_texts((("quick", quick), ("task", task)), {})
    assert (result[0][1] is quick, result[1][1] is task) == (True, True)
