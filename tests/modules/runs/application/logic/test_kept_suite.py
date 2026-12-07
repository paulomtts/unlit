import pytest

from unlit.modules.runs.application.logic.kept_suite import kept_suite


def pooled(*items: object) -> dict[str, object]:
    return {"current_turn": None, "queue": [], "context_pool": {"items": list(items)}}


def subtask(content: object) -> dict[str, object]:
    return {"id": "subtask", "content": content}


@pytest.mark.parametrize("agent, kept", [
    pytest.param(pooled(subtask({"commands": ["uv run pytest", "ruff check"]})), ["uv run pytest", "ruff check"],
                 id="commands"),
    pytest.param(pooled({"id": "spec", "content": {"commands": ["x"]}}, subtask({"commands": ["b", "a"]})), ["b", "a"],
                 id="stored-order"),
    pytest.param(pooled(subtask({"commands": []})), [], id="opted-out"),
    pytest.param(pooled(subtask({"title": "t"})), None, id="no-commands"),
    pytest.param(pooled(subtask({"commands": "uv run pytest"})), None, id="commands-not-a-list"),
    pytest.param({"current_turn": None, "queue": []}, None, id="no-pool"),
    pytest.param({"context_pool": ["x"]}, None, id="pool-not-a-mapping"),
    pytest.param({"context_pool": {"items": {"id": "subtask"}}}, None, id="items-not-a-list"),
    pytest.param(pooled({"id": "spec", "content": {"commands": ["x"]}}), None, id="no-subtask-item"),
    pytest.param(pooled(subtask(["x"])), None, id="content-not-a-mapping"),
    pytest.param(pooled("subtask", subtask({"commands": ["x"]})), ["x"], id="item-not-a-mapping"),
])
def test_kept_suite(agent, kept):
    assert kept_suite(agent) == kept


def test_the_kept_suite_is_a_new_list():
    stored = ["a"]

    kept = kept_suite(pooled(subtask({"commands": stored})))
    kept.append("b")

    assert (kept is stored, stored) == (False, ["a"])
