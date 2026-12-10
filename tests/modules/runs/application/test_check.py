"""Use case: check that a board has the shape a run accepts, and plan nothing."""

import contextlib
import json
from collections.abc import Iterator, Mapping, Sequence
from dataclasses import fields, replace

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, Wired, wired
from unlit.modules.runs.contract import CheckRefused, CheckShape, ShapeChecked

MILESTONE_TITLE = "Milestone 3: orchestration"

NOWHERE = SANDBOX / "nowhere"

REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"

MILESTONE = f"<{MILESTONE_TITLE}>"

NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"


def a_chained_milestone() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
    ]


def an_unchained_story() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 1 subtask 2", parent="Story 1"),
    ]


def two_misshapen_milestones_one_after_the_other() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 2", parent=MILESTONE_TITLE),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
        CardSeed("Story 2 deep card", parent="Story 2 subtask 1"),
        CardSeed("Milestone 901", blocked_by=[MILESTONE_TITLE]),
        CardSeed("Story 1", parent="Milestone 901"),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 1 subtask 2", parent="Story 1"),
    ]


def two_stories_one_after_the_other() -> list[CardSeed]:
    return [
        CardSeed(MILESTONE_TITLE),
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1"),
        CardSeed("Story 2", parent=MILESTONE_TITLE, blocked_by=["Story 1"]),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
    ]


def two_milestones_one_after_the_other() -> list[CardSeed]:
    return [
        CardSeed("Milestone 902"),
        CardSeed("Story 2", parent="Milestone 902"),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
        CardSeed("Milestone 903", blocked_by=["Milestone 902"]),
        CardSeed("Story 3", parent="Milestone 903"),
        CardSeed("Story 3 subtask 1", parent="Story 3"),
    ]


def _cards(cards: list[dict]) -> Iterator[dict]:
    for card in cards:
        yield card
        yield from _cards(card["children"])


def blocked_into_a_cycle(w: Wired, title: str, blocker: str) -> None:
    """Make the card `title` blocked by the card `blocker` too, through `unlit export` and `unlit import --yes` of the
    whole board, since `unlit add` and `unlit update` refuse an edge that closes a cycle."""
    runner = CliRunner()
    snapshot = SANDBOX / "snapshot.json"
    with contextlib.chdir(w.repository):
        exported = runner.invoke(w.app.cli, ["export"], obj=w.app)
        assert exported.exit_code == 0, exported.output
        data = json.loads(exported.stdout)["data"]
        for card in _cards(data["projects"][0]["cards"]):
            if card["id"] == w.ids[title]:
                card["blocked_by"].append(w.ids[blocker])
        snapshot.write_text(json.dumps(data), encoding="utf-8")
        imported = runner.invoke(w.app.cli, ["import", "--yes", str(snapshot)], obj=w.app)
        assert imported.exit_code == 0, imported.output


def with_edges(w: Wired, edges: Sequence[tuple[str, str]]) -> None:
    for title, blocker in edges:
        blocked_into_a_cycle(w, title, blocker)


def minted[T](value: T, ids: Mapping[str, str]) -> T:
    """`value` with every `<title>` in its texts, at any depth of its fields, dicts and lists, replaced by the id the
    board minted for `title`."""
    if isinstance(value, str):
        for title, card in ids.items():
            value = value.replace(f"<{title}>", card)
        return value
    if isinstance(value, dict):
        return {key: minted(each, ids) for key, each in value.items()}
    if isinstance(value, list):
        return [minted(each, ids) for each in value]
    if hasattr(value, "__dataclass_fields__"):
        return replace(value, **{field.name: minted(getattr(value, field.name), ids) for field in fields(value)})
    return value


def unchained(n: int) -> str:
    return (
        f'subtask "Story {n} subtask 2" (<Story {n} subtask 2>) of story "Story {n}" (<Story {n}>) '
        f'is not blocked by "Story {n} subtask 1" (<Story {n} subtask 1>), the subtask before it'
    )


def deep_card(n: int) -> str:
    return f'card "Story {n} deep card" (<Story {n} deep card>) sits under subtask "Story {n} subtask 1" (<Story {n} subtask 1>)'


def shape_refusal(milestone: str, title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        (a_chained_milestone(), []), CheckShape(REPO, MILESTONE),
        ShapeChecked({"milestones": [{"milestone_id": MILESTONE, "title": MILESTONE_TITLE}]}),
        id="checked",
    ),
    pytest.param(([], []), CheckShape(NOWHERE), CheckRefused("RepoDirError", REPO_DIR), id="records-refused"),
    pytest.param(([], []), CheckShape(REPO), CheckRefused("BoardError", NO_BOARD), id="board-failed"),
    pytest.param(
        (a_chained_milestone(), []), CheckShape(REPO, "nothing like it"),
        CheckRefused(
            "MilestoneNotFoundError",
            'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
        ),
        id="milestone-not-found",
    ),
    pytest.param(
        (two_stories_one_after_the_other(), [("Story 1", "Story 2")]), CheckShape(REPO, MILESTONE),
        CheckRefused(
            "CensusOrderError",
            "census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: <Story 1>, <Story 2>",
        ),
        id="census-order",
    ),
    pytest.param(
        (two_milestones_one_after_the_other(), [("Milestone 902", "Milestone 903")]), CheckShape(REPO),
        CheckRefused("DependencyCycleError", "dag: dependency cycle among milestones #<Milestone 902>, #<Milestone 903>"),
        id="dependency-cycle",
    ),
    pytest.param(
        (an_unchained_story(), []), CheckShape(REPO, MILESTONE),
        CheckRefused("CardShapeError", shape_refusal(MILESTONE, MILESTONE_TITLE, unchained(1))),
        id="card-shape",
    ),
    pytest.param(
        (two_misshapen_milestones_one_after_the_other(), []), CheckShape(REPO),
        CheckRefused("CardShapeError", "\n".join([
            shape_refusal(MILESTONE, MILESTONE_TITLE, deep_card(2)),
            shape_refusal("<Milestone 901>", "Milestone 901", unchained(1)),
        ])),
        id="card-shape-several",
    ),
])
def test_check(given, when, then):
    cards, edges = given
    w = wired(cards=cards)
    with_edges(w, edges)

    assert w.runs.check(minted(when, w.ids)) == minted(then, w.ids)


def test_a_check_locates_the_folder_as_given():
    w = wired(cards=a_chained_milestone())

    with contextlib.chdir(SANDBOX):
        answer = w.runs.check(CheckShape(REPO.relative_to(SANDBOX), w.ids[MILESTONE_TITLE]))

    assert answer == ShapeChecked({
        "milestones": [{"milestone_id": w.ids[MILESTONE_TITLE], "title": MILESTONE_TITLE}],
    })
