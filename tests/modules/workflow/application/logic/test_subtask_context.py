from dataclasses import dataclass
from pathlib import Path

from unlit.modules.workflow.application.logic.binding import bind_arguments
from unlit.modules.workflow.application.logic.subtask_context import subtask_context
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

REPO = Path("/repo")
WORKTREE = Path("/repo/.claude/worktrees/m1/task-ed77a917")
KEYS = ["card", "card_details", "parent_story_details", "branch", "base", "base_branch", "worktree", "repo_dir", "commands"]


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(card_id="ed77a917", branch="m1/task-ed77a917", base_branch="m1/story-base", worktree_path=WORKTREE)
CARD = Card(
    id="968fba15-0971-456a-ae9f-57ff2210f0ce",
    title="Resolve phase inputs",
    status="todo",
    parent_id="2143808b-b236-4cf9-b172-53809bdbc1a1",
)
PARENT = Card(id="2143808b-b236-4cf9-b172-53809bdbc1a1", title="The workflow document and the engine", status="in_progress")


def ensure(branch, repo_dir):
    return None


def test_subtask_context_renames_the_record_fields_the_steps_ask_for():
    context = subtask_context(SUBTASK, REPO, ["uv run pytest"])

    assert context == {
        "card": "ed77a917",
        "card_details": None,
        "parent_story_details": None,
        "branch": "m1/task-ed77a917",
        "base": "m1/story-base",
        "base_branch": "m1/story-base",
        "worktree": WORKTREE,
        "repo_dir": REPO,
        "commands": ["uv run pytest"],
    }
    assert list(context) == KEYS


def test_the_cards_land_under_the_details_keys_and_leave_the_id_string_alone():
    context = subtask_context(SUBTASK, REPO, card=CARD, parent_story=PARENT)

    assert context["card"] == "ed77a917"
    assert context["card_details"] is CARD
    assert context["parent_story_details"] is PARENT


def test_the_base_branch_alias_is_the_same_string_the_steps_bind_as_base():
    context = subtask_context(SUBTASK, REPO)

    assert context["base_branch"] == context["base"] == "m1/story-base"


def test_a_subtask_with_no_worktree_yet_binds_none():
    subtask = Subtask(card_id="ed77a917", branch="m1/task-ed77a917", base_branch="m1/story-base", worktree_path=None)

    assert subtask_context(subtask, REPO)["worktree"] is None


def test_commands_default_to_an_empty_list_of_the_tables_own():
    given = ["uv run pytest"]
    first = subtask_context(SUBTASK, REPO, given)
    second = subtask_context(SUBTASK, REPO, given)

    first["commands"].append("uv run ruff check")

    assert subtask_context(SUBTASK, REPO)["commands"] == []
    assert subtask_context(SUBTASK, REPO, ("a", "b"))["commands"] == ["a", "b"]
    assert given == ["uv run pytest"]
    assert second["commands"] == ["uv run pytest"]


def test_every_key_the_engine_sets_is_reserved():
    keys = set(subtask_context(SUBTASK, REPO, ["uv run pytest"], card=CARD, parent_story=PARENT))

    assert keys | {"spec_path", "plan_path"} == set(RESERVED_CONTEXT_KEYS)
    assert keys.isdisjoint({"spec_path", "plan_path"})


def test_a_step_binds_only_its_own_parameters_out_of_the_context():
    context = subtask_context(SUBTASK, REPO, ["uv run pytest"])

    bound = bind_arguments(ensure, context, phase="worktree", function="worktree.ensure")

    assert bound == {"branch": "m1/task-ed77a917", "repo_dir": REPO}
