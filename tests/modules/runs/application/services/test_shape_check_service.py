from collections.abc import Mapping, Sequence
from contextlib import nullcontext
from typing import Any

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, Wired, blocked_into_a_cycle, events, wired
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneNotFoundError,
    RecordsRefusedError,
)

MILESTONE_TITLE = "Milestone 3: orchestration"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"

Seeds = tuple[list[CardSeed], list[tuple[str, str]]]
"""The cards of a board, and the `(title, blocker)` edges added after them through an import of the whole board."""


def a_story(milestone: str, n: int, *, subtasks: int = 1, status: str | None = None) -> list[CardSeed]:
    """`Story <n>` under `milestone`, with `subtasks` subtasks, each blocked by the one before it, all set to
    `status` when one is given."""
    story = f"Story {n}"
    chain = [
        CardSeed(f"{story} subtask {k}", parent=story, blocked_by=[f"{story} subtask {k - 1}"] if k > 1 else [],
                 status=status)
        for k in range(1, subtasks + 1)
    ]
    return [CardSeed(story, parent=milestone, status=status), *chain]


def a_misshapen_story(milestone: str, n: int, shape: str) -> list[CardSeed]:
    """`Story <n>` under `milestone` with `shape`: `no subtask`, `unchained` (a second subtask not blocked by the
    first) or `deep card` (a card under its one subtask)."""
    if shape == "no subtask":
        return a_story(milestone, n, subtasks=0)
    if shape == "unchained":
        return [*a_story(milestone, n), CardSeed(f"Story {n} subtask 2", parent=f"Story {n}")]
    return [*a_story(milestone, n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def a_milestone(n: int, story: int, *, blocked_by: Sequence[int] = (), status: str | None = None) -> list[CardSeed]:
    """`Milestone <n>`, blocked by `Milestone <each>` of `blocked_by`, with `Story <story>` and its one subtask, every
    card set to `status` when one is given."""
    title = f"Milestone {n}"
    return [
        CardSeed(title, blocked_by=[f"Milestone {each}" for each in blocked_by], status=status),
        *a_story(title, story, status=status),
    ]


def a_misshapen_milestone(n: int, story: int, shape: str, *, status: str | None = None) -> list[CardSeed]:
    title = f"Milestone {n}"
    return [CardSeed(title, status=status), *a_misshapen_story(title, story, shape)]


def problem(n: int, shape: str) -> str:
    """The text `assert_card_shape` gives for `Story <n>` of `shape`, with `<title>` where a card's id goes."""
    if shape == "no subtask":
        return f'story "Story {n}" (<Story {n}>) has no subtask'
    if shape == "unchained":
        return (
            f'subtasks "Story {n} subtask 1" (<Story {n} subtask 1>) and "Story {n} subtask 2" (<Story {n} subtask 2>) '
            f'of story "Story {n}" (<Story {n}>) can run at the same time; block one of them by the other so the story is one chain'
        )
    return f'card "Story {n} deep card" (<Story {n} deep card>) sits under subtask "Story {n} subtask 1" (<Story {n} subtask 1>)'


def refusal(title: str, *problems: str) -> str:
    return (
        f'card shape: milestone "{title}" (<{title}>) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


def named(text: str, ids: Mapping[str, str]) -> str:
    """`text` with every `<title>` replaced by the id the board minted for `title`."""
    for title, card in ids.items():
        text = text.replace(f"<{title}>", card)
    return text


def a_board(seeds: Seeds) -> Wired:
    cards, edges = seeds
    w = wired(cards=cards, initialized=True)
    for title, blocker in edges:
        blocked_into_a_cycle(w, title, blocker)
    return w


def check(w: Wired, milestone: str | None) -> dict[str, object]:
    return w.shape_checks().check(REPO, None if milestone is None else named(milestone, w.ids))


def a_chained_milestone() -> Seeds:
    return [CardSeed(MILESTONE_TITLE), *a_story(MILESTONE_TITLE, 1, subtasks=2)], []


def a_chained_milestone_beside_a_milestone_cycle() -> Seeds:
    cards, _ = a_chained_milestone()
    return [*cards, *a_milestone(902, 2), *a_milestone(903, 3, blocked_by=[902])], [("Milestone 902", "Milestone 903")]


def three_open_milestones_the_first_blocked_by_the_last() -> Seeds:
    return [*a_milestone(901, 1), *a_milestone(902, 2), *a_milestone(903, 3)], [("Milestone 901", "Milestone 903")]


def a_done_and_a_canceled_misshapen_milestone_beside_an_open_one() -> Seeds:
    return [
        CardSeed("Milestone 901", status="done"), *a_misshapen_story("Milestone 901", 1, "unchained"),
        CardSeed("Milestone 902", status="canceled"), *a_misshapen_story("Milestone 902", 2, "no subtask"),
        *a_milestone(903, 3),
    ], []


def only_finished_milestones() -> Seeds:
    return [*a_milestone(901, 1, status="done"), *a_milestone(902, 2, status="merged")], []


def two_open_milestones() -> Seeds:
    return [*a_milestone(901, 1), *a_milestone(902, 2)], []


def an_empty_board() -> Seeds:
    return [], []


def a_chained_milestone_with(*shapes: tuple[int, str]) -> Any:
    def seeds() -> Seeds:
        cards, edges = a_chained_milestone()
        return [*cards, *(card for n, shape in shapes for card in a_misshapen_story(MILESTONE_TITLE, n, shape))], edges

    return seeds


def a_finished_misshapen_and_a_finished_chained_milestone() -> Seeds:
    return [
        CardSeed("Milestone 904", status="done"), *a_misshapen_story("Milestone 904", 4, "unchained"),
        *a_milestone(905, 5, status="done"),
    ], []


def two_misshapen_milestones_around_a_chained_one() -> Seeds:
    return [
        *a_misshapen_milestone(903, 3, "deep card"),
        *a_milestone(902, 2, blocked_by=[903]),
        *a_misshapen_milestone(901, 1, "unchained"),
    ], [("Milestone 901", "Milestone 902")]


def a_misshapen_milestone_then(*cards: CardSeed, edges: Sequence[tuple[str, str]] = ()) -> Seeds:
    return [
        *a_misshapen_milestone(901, 1, "unchained"),
        CardSeed("Milestone 902", blocked_by=["Milestone 901"]),
        *cards,
    ], list(edges)


def a_misshapen_milestone_then_one_whose_stories_cycle() -> Seeds:
    return a_misshapen_milestone_then(
        *a_story("Milestone 902", 5), *a_story("Milestone 902", 6), edges=[("Story 5", "Story 6"), ("Story 6", "Story 5")],
    )


def a_misshapen_milestone_then_one_whose_story_blocks_itself() -> Seeds:
    return a_misshapen_milestone_then(*a_story("Milestone 902", 5), edges=[("Story 5", "Story 5")])


def a_misshapen_milestone_then_a_misshapen_story_whose_subtasks_cycle() -> Seeds:
    return a_misshapen_milestone_then(
        *a_misshapen_story("Milestone 902", 4, "deep card"),
        CardSeed("Story 4 subtask 2", parent="Story 4"),
        CardSeed("Story 4 subtask 3", parent="Story 4"),
        edges=[("Story 4 subtask 2", "Story 4 subtask 3"), ("Story 4 subtask 3", "Story 4 subtask 2")],
    )


def a_misshapen_milestone_beside_two_that_block_each_other() -> Seeds:
    return [
        *a_misshapen_milestone(901, 1, "unchained"), *a_milestone(902, 2), *a_milestone(903, 3, blocked_by=[902]),
    ], [("Milestone 902", "Milestone 903")]


@pytest.mark.parametrize("seeds, milestone", [
    pytest.param(a_chained_milestone, f"<{MILESTONE_TITLE}>",
                 id="named by its id, a chained milestone passes and is named"),
    pytest.param(a_chained_milestone, "orchestration",
                 id="named by a piece of its title, a chained milestone passes and is named"),
    pytest.param(a_chained_milestone_beside_a_milestone_cycle, f"<{MILESTONE_TITLE}>",
                 id="named, a chained milestone passes beside a cycle among other milestones"),
])
def test_a_well_shaped_milestone_passes_and_is_named(seeds, milestone):
    w = a_board(seeds())

    assert check(w, milestone) == {"milestones": [{"milestone_id": w.ids[MILESTONE_TITLE], "title": MILESTONE_TITLE}]}


@pytest.mark.parametrize("seeds, problems", [
    pytest.param(a_chained_milestone_with((4, "no subtask")), (problem(4, "no subtask"),),
                 id="a story with no subtask is refused with the run's own text"),
    pytest.param(a_chained_milestone_with((4, "unchained")), (problem(4, "unchained"),),
                 id="an unchained subtask is refused with the run's own text"),
    pytest.param(a_chained_milestone_with((4, "deep card")), (problem(4, "deep card"),),
                 id="a card under a subtask is refused with the run's own text"),
    pytest.param(a_chained_milestone_with((4, "deep card"), (5, "unchained")),
                 (problem(4, "deep card"), problem(5, "unchained")),
                 id="two misshapen stories of one milestone are one line naming both"),
])
def test_a_misshapen_milestone_is_refused_with_the_runs_own_text(seeds, problems):
    w = a_board(seeds())

    with pytest.raises(CardShapeError) as caught:
        check(w, f"<{MILESTONE_TITLE}>")

    assert str(caught.value) == named(refusal(MILESTONE_TITLE, *problems), w.ids)
    assert "\n" not in str(caught.value)


def test_a_named_finished_milestone_is_still_judged():
    w = a_board(a_finished_misshapen_and_a_finished_chained_milestone())

    with pytest.raises(CardShapeError) as caught:
        check(w, "<Milestone 904>")

    assert str(caught.value) == named(refusal("Milestone 904", problem(4, "unchained")), w.ids)
    assert check(w, "<Milestone 905>") == {"milestones": [{"milestone_id": w.ids["Milestone 905"], "title": "Milestone 905"}]}


def test_no_name_judges_every_open_milestone_in_level_order():
    w = a_board(three_open_milestones_the_first_blocked_by_the_last())

    assert check(w, None) == {"milestones": [
        {"milestone_id": w.ids["Milestone 902"], "title": "Milestone 902"},
        {"milestone_id": w.ids["Milestone 903"], "title": "Milestone 903"},
        {"milestone_id": w.ids["Milestone 901"], "title": "Milestone 901"},
    ]}


def test_no_name_skips_a_milestone_that_is_not_open():
    w = a_board(a_done_and_a_canceled_misshapen_milestone_beside_an_open_one())

    assert check(w, None) == {"milestones": [{"milestone_id": w.ids["Milestone 903"], "title": "Milestone 903"}]}


@pytest.mark.parametrize("seeds", [
    pytest.param(an_empty_board, id="an empty board passes with no milestone"),
    pytest.param(only_finished_milestones, id="a board of finished milestones passes with no milestone"),
])
def test_a_board_with_no_open_milestone_passes_with_none(seeds):
    w = a_board(seeds())

    assert check(w, None) == {"milestones": []}


def test_every_misshapen_milestone_is_in_the_one_refusal():
    w = a_board(two_misshapen_milestones_around_a_chained_one())

    with pytest.raises(CardShapeError) as caught:
        check(w, None)

    assert str(caught.value) == named("\n".join([
        refusal("Milestone 903", problem(3, "deep card")),
        refusal("Milestone 901", problem(1, "unchained")),
    ]), w.ids)


@pytest.mark.parametrize("seeds, error, text", [
    pytest.param(a_misshapen_milestone_then_one_whose_stories_cycle, CensusOrderError,
                 "census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: <Story 5>, <Story 6>",
                 id="a cycle among the stories wins over a misshapen milestone judged before it"),
    pytest.param(a_misshapen_milestone_then_one_whose_story_blocks_itself, CensusOrderError,
                 "census: 1 card(s) could not be ordered — cyclic blocked_by among siblings: <Story 5>",
                 id="a story blocking itself is a census cycle that wins over a misshapen milestone judged before it"),
    pytest.param(a_misshapen_milestone_then_a_misshapen_story_whose_subtasks_cycle, CensusOrderError,
                 "census: 2 card(s) could not be ordered — cyclic blocked_by among siblings: "
                 "<Story 4 subtask 2>, <Story 4 subtask 3>",
                 id="a cycle among a story's subtasks wins over a misshapen milestone judged before it"),
    pytest.param(a_misshapen_milestone_beside_two_that_block_each_other, DependencyCycleError,
                 "dag: dependency cycle among milestones #<Milestone 902>, #<Milestone 903>",
                 id="a cycle among the milestones is raised before any milestone is judged"),
])
def test_a_cycle_is_raised_at_once_whatever_else_is_misshapen(seeds, error, text):
    w = a_board(seeds())

    with pytest.raises(error) as caught:
        check(w, None)

    assert str(caught.value) == named(text, w.ids)


@pytest.mark.parametrize("seeds, milestone, text", [
    pytest.param(a_chained_milestone, "nothing like it",
                 'no milestone card matching "nothing like it" — root cards are: Milestone 3: orchestration',
                 id="a name that matches no root is refused"),
    pytest.param(two_open_milestones, "Milestone 90",
                 'ambiguous milestone "Milestone 90" — matches: Milestone 901, Milestone 902',
                 id="a piece of two titles is refused as ambiguous"),
    pytest.param(two_open_milestones, "",
                 'ambiguous milestone "" — matches: Milestone 901, Milestone 902',
                 id="the empty name is a name, ambiguous on a board of two roots"),
])
def test_a_name_that_matches_no_milestone_or_several_is_refused(seeds, milestone, text):
    w = a_board(seeds())

    with pytest.raises(MilestoneNotFoundError) as caught:
        check(w, milestone)

    assert str(caught.value) == text


def test_a_repository_that_cannot_be_located_is_refused_before_the_board_is_read():
    w = wired()

    with pytest.raises(RecordsRefusedError) as caught:
        w.shape_checks().check(NOWHERE, None)

    with pytest.raises(BoardError):
        w.shape_checks().check(REPO, None)
    assert (caught.value.kind, caught.value.message) == ("RepoDirError", NOT_A_FOLDER)


def test_a_board_that_is_down_is_its_own_refusal():
    w = wired()

    with pytest.raises(BoardError) as caught:
        check(w, None)

    assert str(caught.value) == NO_BOARD


@pytest.mark.parametrize("seeds, outcome", [
    pytest.param(a_chained_milestone, nullcontext(), id="a passing check reads the board once and writes nothing"),
    pytest.param(a_chained_milestone_with((4, "unchained")), pytest.raises(CardShapeError),
                 id="a refused check reads the board once and writes nothing"),
])
def test_a_check_reads_the_board_once_and_writes_nothing(seeds, outcome):
    w = a_board(seeds())
    before = (w.statuses(), w.posts(), events(w))

    with outcome:
        check(w, None)

    assert (w.statuses(), w.posts(), events(w)) == before
