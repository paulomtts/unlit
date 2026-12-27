import pytest

from unlit.modules.runs.application.logic.checkpoint_card_text import checkpoint_card_text
from unlit.modules.runs.application.logic.continuable_checkpoint import stale_fields

MODEL = "unlit.modules.workflow.domain.board:Card"


def pooled(*items: object) -> dict[str, object]:
    return {"current_turn": None, "queue": [], "context_pool": {"items": list(items)}}


def subtask(content: object) -> dict[str, object]:
    return {"id": "subtask", "content": content}


def carded(card_details: object) -> dict[str, object]:
    """An agent state whose `subtask` item holds `card_details` beside a suite."""
    return pooled(subtask({"card_details": card_details, "commands": ["true"]}))


def modelled(**data: object) -> dict[str, object]:
    """A card as the context codec stores a pydantic model, with `data` beside its id and status."""
    return {"$model": MODEL, "data": {"id": "c1", "status": "todo", **data}}


@pytest.mark.parametrize("agent, text", [
    pytest.param(carded(modelled(title="t", description="d")), ("t", "d"), id="model-card"),
    pytest.param(carded(modelled(title="t", description=None)), ("t", ""), id="description-null"),
    pytest.param(carded(modelled(title="t")), ("t", ""), id="description-missing"),
    pytest.param(carded({"title": "t", "description": "d"}), ("t", "d"), id="plain-mapping"),
    pytest.param(carded({"$model": "elsewhere:Thing", "data": {"title": "t", "description": "d"}}), ("t", "d"),
                 id="model-path-not-checked"),
    pytest.param(pooled("subtask", subtask({"card_details": modelled(title="t", description="d")})), ("t", "d"),
                 id="item-not-a-mapping-skipped"),
    pytest.param(pooled({"id": "spec", "content": {"card_details": modelled(title="x")}},
                        subtask({"card_details": modelled(title="t", description="d")})), ("t", "d"),
                 id="other-item-first"),
    pytest.param(carded(modelled(title="", description="d")), ("", "d"), id="empty-title"),
    pytest.param(carded(modelled(title=" t ", description=" d\n")), (" t ", " d\n"), id="not-stripped"),
    pytest.param(pooled(subtask({"commands": []}), subtask({"card_details": modelled(title="t", description="d")})),
                 None, id="only-the-first-subtask-item"),
    pytest.param({"current_turn": None, "queue": []}, None, id="no-pool"),
    pytest.param({"context_pool": ["x"]}, None, id="pool-not-a-mapping"),
    pytest.param({"context_pool": {"items": {"id": "subtask"}}}, None, id="items-not-a-list"),
    pytest.param(pooled({"id": "spec", "content": {"card_details": modelled(title="t")}}), None,
                 id="no-subtask-item"),
    pytest.param(pooled(subtask(["x"])), None, id="content-not-a-mapping"),
    pytest.param(pooled(subtask({"commands": []})), None, id="card-details-missing"),
    pytest.param(carded(None), None, id="card-details-none"),
    pytest.param(carded("s1"), None, id="card-details-a-string"),
    pytest.param(carded(["t", "d"]), None, id="card-details-a-list"),
    pytest.param(carded({"$model": MODEL, "data": ["t", "d"]}), None, id="model-data-not-a-mapping"),
    pytest.param(carded(modelled(description="d")), None, id="title-missing"),
    pytest.param(carded(modelled(title=3, description="d")), None, id="title-not-a-str"),
    pytest.param(carded(modelled(title="t", description=4)), None, id="description-an-int"),
])
def test_checkpoint_card_text(agent, text):
    assert checkpoint_card_text(agent) == text


SAVED = carded(modelled(title="s1", description="old"))


@pytest.mark.parametrize("agent, title, description, fields", [
    pytest.param(SAVED, "s1", "old", (), id="same-text"),
    pytest.param(SAVED, "s1", "new", ("description",), id="another-description"),
    pytest.param(SAVED, "s2", "old", ("title",), id="another-title"),
    pytest.param(SAVED, "s2", "new", ("title", "description"), id="both"),
    pytest.param(carded(modelled(title="s1", description=None)), "s1", None, (), id="board-none-saved-null"),
    pytest.param(carded(modelled(title="s1")), "s1", "", (), id="board-empty-saved-missing"),
    pytest.param(SAVED, "s1", None, ("description",), id="board-none-saved-text"),
    pytest.param(SAVED, "s1 ", "old", ("title",), id="trailing-space"),
    pytest.param(SAVED, "S1", "old", ("title",), id="case"),
    pytest.param(pooled(subtask({"commands": []})), "anything", "else", (), id="no-card"),
    pytest.param({"context_pool": ["x"]}, "anything", None, (), id="malformed"),
])
def test_stale_fields(agent, title, description, fields):
    assert stale_fields(agent, title, description) == fields
