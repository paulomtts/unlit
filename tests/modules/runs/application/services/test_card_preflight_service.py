import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType

import pytest

from tests.fakes.edges import DATA, REPO
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_repository,
    events,
    git,
    wired,
)
from unlit.modules.runs.application.logic.card_branch import lacks_base
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardBranchError,
    CardShapeError,
    ClaimedError,
    ClosedCardError,
    ParentlessCardError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight
from unlit.modules.runs.domain.resume import CARD_WORKFLOW

PREFIX = "m3"
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
MILESTONE = "Milestone 3: orchestration"
STORY = "Story 1"
SUBTASK = "Story 1 subtask 1"
UNKNOWN = "00000063-0000-0000-0000-000000000063"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
BOARD = (CardSeed(MILESTONE), CardSeed(STORY, parent=MILESTONE), CardSeed(SUBTASK, parent=STORY))


def a_board(*more: CardSeed) -> Wired:
    """The milestone `MILESTONE` with `STORY` and its one subtask `SUBTASK`, then `more`, on a real board in `REPO`,
    the clock at `NOW`, each card with its own short id."""
    return wired(cards=(*BOARD, *more), now=NOW, uuids=SPREAD_UUIDS)


def preflight(w: Wired, card_id: str, **overrides: object) -> CardPreflight:
    """The card preflight of `card_id` in `REPO`, located first as a run locates it, on base `main` with `PREFIX`."""
    given: dict[str, object] = {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main"}
    given.update(overrides)
    w.app.ports.runs.records.locate(REPO)
    return w.card_preflights().preflight(card_id, **given)


def trail(w: Wired) -> tuple[object, ...]:
    """What a preflight could have written: the store's events, and each seeded card's status and comments."""
    return events(w), w.statuses(), w.posts()


def refused(w: Wired, card_id: str, error: type[BaseException], **overrides: object) -> tuple[BaseException, bool, int]:
    """The `error` the preflight of `card_id` raises, whether the store and the board are as they were before it, and
    how many times it read the clock."""
    before, reads = trail(w), w.fakes.clock.reads
    with pytest.raises(error) as raised:
        preflight(w, card_id, **overrides)
    return raised.value, trail(w) == before, w.fakes.clock.reads - reads


def claimed(w: Wired, card_id: str, run_id: str = OTHER_RUN) -> None:
    """The run `run_id` holds a live lease that claims `card_id`, handed off so it stays held."""
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(run_id, (card_claim(card_id),)) as token:
        records.hand_off(token)


def reparented(w: Wired, title: str, parent_id: str) -> None:
    """The board's row of the card `title` names `parent_id` as its parent, written straight into the board's table
    with foreign keys off, so the parent may be a card the board does not have."""
    with closing(sqlite3.connect(DATA / "unlit" / "unlit.db")) as connection:
        connection.execute("UPDATE cards SET parent_id = ? WHERE id = ?", (parent_id, w.ids[title]))
        connection.commit()


def branch_of(w: Wired, title: str) -> str:
    return task_branch(PREFIX, w.app.ports.runs.board.show(w.ids[title], repo_dir=REPO))


def story_refusal(w: Wired, title: str) -> str:
    return (
        f'card shape: card "{title}" ({w.ids[title]}) is a story of milestone "{MILESTONE}" ({w.ids[MILESTONE]}), not a'
        " subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story"
        " for a parent"
    )


def below_refusal(w: Wired, title: str, parent: str) -> str:
    return (
        f'card shape: card "{title}" ({w.ids[title]}) sits under subtask "{parent}" ({w.ids[parent]})'
        " — `run --card` drives a subtask of a story; move the card under a story and run again"
    )


def a_story_with_no_subtask() -> tuple[Wired, str]:
    return a_board(CardSeed("Story 2", parent=MILESTONE)), "Story 2"


def a_card_below() -> tuple[Wired, str]:
    return a_board(CardSeed("Deep card", parent=SUBTASK)), "Deep card"


def test_a_card_run_returns_the_run_it_would_record_and_writes_nothing():
    w = a_board()
    branch = branch_of(w, SUBTASK)
    worktree = worktree_for(REPO, branch)
    run_id = mint_run_id(w.ids[SUBTASK], NOW)
    before = trail(w)

    pre = preflight(w, w.ids[SUBTASK])

    assert (
        pre.root, pre.card.id, pre.parent.id, pre.branch, pre.worktree, pre.base_branch, pre.claims, pre.run_id,
        pre.run_record, pre.story, pre.subtask, CARD_WORKFLOW, trail(w) == before, w.run(run_id),
    ) == (
        REPO, w.ids[SUBTASK], w.ids[STORY], branch, worktree, "main", [f"card:{w.ids[SUBTASK]}"], run_id,
        Run(
            id=run_id, workflow="task", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX, status="started",
            started_at=NOW, config=RunConfig(max_limit_wait_hours=0.0),
        ),
        StoryRun(card_id=w.ids[STORY], title=STORY, level=0, status="started", tip_branch=branch),
        SubtaskRun(card_id=w.ids[SUBTASK], branch=branch, base_branch="main", status="started", worktree_path=worktree),
        "task", True, None,
    )


@pytest.mark.parametrize("title", [
    pytest.param(MILESTONE, id="a root card"),
])
def test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read(title):
    w = a_board()

    error, untouched, reads = refused(w, w.ids[title], ParentlessCardError)

    assert (str(error), untouched, reads) == (
        f"card {w.ids[title]} ({title!r}) has no parent card; `run --card` drives a subtask of a story, and the story is"
        " what every run record is keyed by",
        True,
        0,
    )


@pytest.mark.parametrize("holder", [
    pytest.param(lambda w: OTHER_RUN, id="another run"),
    pytest.param(lambda w: mint_run_id(w.ids[SUBTASK], NOW), id="a run with the id this run would mint"),
])
def test_a_card_another_live_run_claims_is_refused_leaving_nothing_written(holder):
    w = a_board()
    holder_run = holder(w)
    claimed(w, w.ids[SUBTASK], holder_run)

    error, untouched, _reads = refused(w, w.ids[SUBTASK], ClaimedError)

    assert (error.key, error.run_id, untouched) == (f"card:{w.ids[SUBTASK]}", holder_run, True)


def test_a_card_run_records_the_suite_and_the_opt_out():
    w = a_board()

    pre = preflight(w, w.ids[SUBTASK], commands=("a", "b"), allow_no_verification=True)
    default = preflight(w, w.ids[SUBTASK])

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_limit_wait_hours=0.0, verify=["a", "b"], allow_no_verification=True), RunConfig(max_limit_wait_hours=0.0),
    )


def test_a_card_run_records_the_launcher_and_its_warning():
    w = a_board()

    fallback = preflight(w, w.ids[SUBTASK], launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = preflight(w, w.ids[SUBTASK], launcher="unshare")
    default = preflight(w, w.ids[SUBTASK])

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_limit_wait_hours=0.0, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_limit_wait_hours=0.0, launcher="unshare"),
        RunConfig(max_limit_wait_hours=0.0),
    )


def test_a_card_run_records_its_harness_timeouts():
    w = a_board()

    pre = preflight(w, w.ids[SUBTASK], harness_timeout=900.0, harness_timeouts={"implement": 3600.0})
    default = preflight(w, w.ids[SUBTASK])

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((900.0, {"implement": 3600.0}), (None, {}))


def test_a_card_run_records_its_limit_wait():
    w = a_board()

    pre = preflight(w, w.ids[SUBTASK], max_limit_wait_hours=6.0)
    default = preflight(w, w.ids[SUBTASK])

    assert (pre.run_record.config.max_limit_wait_hours, default.run_record.config.max_limit_wait_hours) == (6.0, 0.0)


def test_a_card_run_records_its_checker():
    w = a_board()

    pre = preflight(w, w.ids[SUBTASK], checks=CHECK)
    default = preflight(w, w.ids[SUBTASK])

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_card_run_records_its_task_edits():
    w = a_board()

    pre = preflight(w, w.ids[SUBTASK], task_edits=EDITS)
    default = preflight(w, w.ids[SUBTASK])

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json")["config"]


def test_a_card_run_records_a_plain_dict_of_a_read_only_mapping():
    w = a_board()

    pre = preflight(w, w.ids[SUBTASK], task_edits=MappingProxyType(EDITS))

    edits = pre.run_record.config.task_edits
    assert (type(edits), edits) == (dict, EDITS)


def an_unknown_card() -> tuple[Wired, str]:
    return a_board(), UNKNOWN


def a_parent_the_board_does_not_know() -> tuple[Wired, str]:
    w = a_board()
    reparented(w, SUBTASK, UNKNOWN)
    return w, w.ids[SUBTASK]


def the_board_down() -> tuple[Wired, str]:
    return wired(now=NOW), UNKNOWN


@pytest.mark.parametrize("arrange, message", [
    pytest.param(an_unknown_card, f"no card, issue, or document with id {UNKNOWN}", id="an unknown card"),
    pytest.param(a_parent_the_board_does_not_know, f"no card, issue, or document with id {UNKNOWN}",
                 id="a parent the board does not know"),
    pytest.param(the_board_down, NO_BOARD, id="the board down"),
])
def test_a_board_refusal_leaves_nothing_behind(arrange, message):
    w, card_id = arrange()

    error, untouched, reads = refused(w, card_id, BoardError)

    assert (error.message, untouched, reads) == (message, True, 0)


def test_a_relative_root_is_refused_before_the_board_is_asked():
    w = wired(now=NOW)

    with pytest.raises(ValueError, match="needs an absolute root"):
        w.card_preflights().preflight(UNKNOWN, root=Path("repo"), branch_prefix=PREFIX, base_branch="main")

    assert (events(w), w.fakes.clock.reads) == ([], 0)


def test_an_omitted_base_branch_is_master_on_the_record_the_subtask_and_the_preflight():
    w = a_board()
    w.app.ports.runs.records.locate(REPO)

    pre = w.card_preflights().preflight(w.ids[SUBTASK], root=REPO, branch_prefix=PREFIX)

    assert (pre.base_branch, pre.run_record.base_branch, pre.subtask.base_branch) == ("master", "master", "master")


def a_story_with_a_subtask() -> tuple[Wired, str]:
    return a_board(), STORY


@pytest.mark.parametrize("arrange", [
    pytest.param(a_story_with_a_subtask, id="a story with a subtask"),
    pytest.param(a_story_with_no_subtask, id="a story with no subtask"),
])
def test_a_story_is_refused_before_a_third_card_or_the_clock_is_read(arrange):
    w, title = arrange()

    error, untouched, reads = refused(w, w.ids[title], CardShapeError)

    assert (str(error), untouched, reads) == (story_refusal(w, title), True, 0)


def a_card_two_below() -> tuple[Wired, str]:
    return a_board(CardSeed("Deep card", parent=SUBTASK), CardSeed("Deeper card", parent="Deep card")), "Deeper card"


@pytest.mark.parametrize("arrange, parent", [
    pytest.param(a_card_below, SUBTASK, id="a card one level below a subtask"),
    pytest.param(a_card_two_below, "Deep card", id="a card two levels below a subtask names its own parent"),
])
def test_a_card_below_a_subtask_is_refused_leaving_nothing_written(arrange, parent):
    w, title = arrange()

    error, untouched, reads = refused(w, w.ids[title], CardShapeError)

    assert (str(error), untouched, reads) == (below_refusal(w, title, parent), True, 0)


def test_a_parents_parent_the_board_does_not_show_is_a_board_error():
    w = a_board()
    reparented(w, STORY, UNKNOWN)

    error, untouched, reads = refused(w, w.ids[SUBTASK], BoardError)

    assert (error.message, untouched, reads) == (f"no card, issue, or document with id {UNKNOWN}", True, 0)


@pytest.mark.parametrize("arrange", [
    pytest.param(a_story_with_a_subtask, id="a story"),
    pytest.param(a_card_below, id="a card below a subtask"),
])
def test_a_misplaced_card_is_refused_before_a_claim_is_asked(arrange):
    w, title = arrange()
    claimed(w, w.ids[title])

    _error, untouched, reads = refused(w, w.ids[title], CardShapeError)

    assert (untouched, reads) == (True, 0)


def test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged():
    w = wired(
        cards=(CardSeed(MILESTONE), CardSeed(STORY, parent=MILESTONE, status="merged"), CardSeed(SUBTASK, parent=STORY)),
        now=NOW, uuids=SPREAD_UUIDS,
    )

    error, untouched, reads = refused(w, w.ids[STORY], ClosedCardError)

    assert (str(error), untouched, reads) == (
        f"card {w.ids[STORY]} is merged, so `run --card` does not run it; set its status to todo to run it again",
        True, 0,
    )


def test_a_subtask_runs_whatever_status_its_story_and_milestone_show():
    w = wired(
        cards=(
            CardSeed(MILESTONE, status="archived"), CardSeed(STORY, parent=MILESTONE, status="merged"),
            CardSeed(SUBTASK, parent=STORY),
        ),
        now=NOW, uuids=SPREAD_UUIDS,
    )

    pre = preflight(w, w.ids[SUBTASK])

    assert (pre.card.id, pre.parent.id, pre.parent.status) == (w.ids[SUBTASK], w.ids[STORY], "merged")


def test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch():
    w = a_board(CardSeed("!!!", parent=STORY))
    short = w.ids["!!!"][:8]

    pre = preflight(w, w.ids["!!!"])

    assert (pre.branch, pre.worktree, pre.subtask.branch) == (
        f"{PREFIX}/task-{short}", REPO / ".claude" / "worktrees" / PREFIX / f"task-{short}", f"{PREFIX}/task-{short}",
    )


def test_a_card_whose_branch_does_not_fit_the_base_is_refused_before_the_clock_is_read():
    base = f"{PREFIX}/task-b"
    a_repository({base: ["b1"]})
    w = a_board()
    branch = branch_of(w, SUBTASK)
    git(REPO, "branch", branch, "main")

    error, untouched, reads = refused(w, w.ids[SUBTASK], CardBranchError, base_branch=base)

    assert (str(error), untouched, reads) == (lacks_base(branch, base, worktree_for(REPO, branch)), True, 1)


@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read(status):
    w = wired(
        cards=(CardSeed(MILESTONE), CardSeed(STORY, parent=MILESTONE), CardSeed(SUBTASK, parent=STORY, status=status)),
        now=NOW, uuids=SPREAD_UUIDS,
    )
    reparented(w, SUBTASK, UNKNOWN)

    error, untouched, reads = refused(w, w.ids[SUBTASK], ClosedCardError)

    assert (str(error), untouched, reads) == (
        f"card {w.ids[SUBTASK]} is {status}, so `run --card` does not run it; set its status to todo to run it again",
        True, 0,
    )


def test_a_done_card_can_be_run_again():
    w = wired(
        cards=(CardSeed(MILESTONE), CardSeed(STORY, parent=MILESTONE), CardSeed(SUBTASK, parent=STORY, status="done")),
        now=NOW, uuids=SPREAD_UUIDS,
    )

    assert preflight(w, w.ids[SUBTASK]).card.id == w.ids[SUBTASK]
