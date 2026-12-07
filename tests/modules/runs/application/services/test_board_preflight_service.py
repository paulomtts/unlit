import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import (
    SHAPES,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
NOTHING_BEHIND = ([], [], [], 0)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    clock: FakeClock

    def service(self) -> BoardPreflightService:
        return BoardPreflightService(self.records, self.board, self.steps, self.clock)

    def run(self, **overrides: object) -> BoardPreflight:
        given: dict[str, object] = {
            "root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix, "max_concurrent": 2,
        }
        given.update(overrides)
        return self.service().preflight(**given)

    def seed(self, n: int, *, blocked_by: tuple[int, ...] = (), status: str = "todo", done_children: bool = False) -> str:
        child_status = "done" if done_children else "todo"
        board = self.board.board
        milestone = board.add_card(
            f"milestone {n}", card_id=a_plan_id(n), status=status, blocked_by=[a_plan_id(each) for each in blocked_by],
        )
        story = board.add_card(f"story of milestone {n}", parent_id=milestone, card_id=a_plan_id(n * 100 + 1), status=child_status)
        board.add_card(f"subtask of milestone {n}", parent_id=story, card_id=a_plan_id(n * 100 + 2), status=child_status)
        return milestone

    def branch(self, n: int, present: bool | Exception = True) -> None:
        self.steps.refs[f"refs/heads/p{n:08x}-integrate"] = present

    def hold_every_card(self) -> None:
        self.records.claims = tuple(a_holder(f"card:{card_id}") for card_id in self.board.board.cards)

    def behind(self) -> tuple[list[tuple], list[tuple], list[tuple], int]:
        others = [entry for entry in self.steps.journal if entry[0] != "ref_exists"]
        return self.records.journal, self.board.board.writes, others, self.clock.reads

    def lookups(self) -> list[tuple]:
        return [entry for entry in self.steps.journal if entry[0] == "ref_exists"]


def a_rig() -> Rig:
    return Rig(FakeRunsBoard(), FakeRunRecords(settled=True), FakeWorkflowSteps(), FakeClock(NOW))


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12))


def lookup(branch: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{branch}")


def ids(cards: list[CardNode]) -> list[str]:
    return [card.id for card in cards]


def blank_for_the_first(prefix: str | None) -> Callable[[CardNode], str | None]:
    return lambda card: prefix if card.id == a_plan_id(1) else a_board_prefix(card)


def a_cycle(rig: Rig) -> None:
    rig.seed(1, blocked_by=(2,))
    rig.seed(2, blocked_by=(1,))


def two_independent(rig: Rig) -> None:
    rig.seed(1)
    rig.seed(2)


def a_done_blocker_root(rig: Rig) -> None:
    rig.seed(1, status="done", done_children=True)
    rig.seed(2, blocked_by=(1,))


def two_open_blockers(rig: Rig) -> None:
    rig.seed(1)
    rig.seed(2)
    rig.seed(3, blocked_by=(1, 2))


def an_open_and_an_unlanded_blocker(rig: Rig) -> None:
    rig.seed(1)
    rig.seed(4, status="done", done_children=True)
    rig.seed(3, blocked_by=(1, 4))
    rig.branch(4)


def test_the_preflight_returns_the_state_the_engine_runs_on():
    rig = a_rig()
    c = rig.seed(3, blocked_by=(2,))
    b = rig.seed(2, blocked_by=(1,))
    a = rig.seed(1, status="done", done_children=True)
    rig.branch(1)

    pre = rig.run()

    assert (
        pre.root, pre.base_branch, pre.max_concurrent, ids(pre.milestones), [ids(level) for level in pre.levels],
        list(pre.prefixes.items()), list(pre.bases.items()), pre.levels_payload, rig.steps.journal,
        rig.board.board.call_dirs,
    ) == (
        ROOT, "main", 2, [b, c], [[b], [c]],
        [(b, "p00000002"), (c, "p00000003"), (a, "p00000001")],
        [(c, "p00000002-integrate"), (b, "p00000001-integrate")],
        [{"level": 0, "milestones": [b]}, {"level": 1, "milestones": [c]}],
        [lookup("p00000001-integrate")],
        [ROOT],
    )
    assert rig.behind() == NOTHING_BEHIND


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="a zero max_concurrent"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="a negative max_concurrent"),
    pytest.param({"base_branch": None}, "a board run needs a base branch", id="no base branch"),
    pytest.param({"base_branch": ""}, "a board run needs a base branch", id="an empty base branch"),
    pytest.param({"root": Path("repo")}, f"preflight needs an absolute root, got {Path('repo')!r}", id="a relative root"),
    pytest.param({"max_concurrent": 0, "base_branch": None}, "max_concurrent must be at least 1, got 0",
                 id="max_concurrent before the base branch"),
    pytest.param({"base_branch": None, "root": Path("repo")}, "a board run needs a base branch",
                 id="the base branch before the root"),
])
def test_bad_arguments_are_refused_before_the_board_is_read(overrides, message):
    rig = a_rig()
    rig.seed(1)
    rig.hold_every_card()

    with pytest.raises(ValueError, match=re.escape(message)) as caught:
        rig.run(**overrides)

    assert (str(caught.value), rig.board.board.calls, rig.behind()) == (message, [], NOTHING_BEHIND)


@pytest.mark.parametrize("seed, overrides, error, match", [
    pytest.param(a_cycle, {}, DependencyCycleError, "dependency cycle among milestones", id="a cycle"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "same"}, ValueError, "share the branch prefix 'same'",
                 id="a shared prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: ""}, ValueError, "has no branch prefix",
                 id="an empty prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "   "}, ValueError, "has no branch prefix",
                 id="a blank prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: None}, ValueError, "has no branch prefix",
                 id="no prefix"),
    pytest.param(a_done_blocker_root, {"branch_prefix_of": blank_for_the_first("")}, ValueError,
                 f"milestone {a_plan_id(1)} has no branch prefix", id="an empty prefix for a done blocker root"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", id="two open blockers"),
    pytest.param(an_open_and_an_unlanded_blocker, {}, MilestoneBlockersError, f"mark {a_plan_id(4)} merged",
                 id="an open and an unlanded blocker with its branch"),
])
def test_each_board_problem_is_refused_before_the_claim_check(seed, overrides, error, match):
    rig = a_rig()
    seed(rig)
    rig.hold_every_card()

    with pytest.raises(error, match=match):
        rig.run(**overrides)

    assert rig.behind() == NOTHING_BEHIND


def test_a_cycle_is_refused_before_two_blockers():
    rig = a_rig()
    two_open_blockers(rig)
    rig.seed(4, blocked_by=(5,))
    rig.seed(5, blocked_by=(4,))
    rig.hold_every_card()

    with pytest.raises(DependencyCycleError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_a_shared_prefix_is_refused_before_two_blockers():
    rig = a_rig()
    two_open_blockers(rig)
    rig.hold_every_card()

    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        rig.run(branch_prefix_of=lambda card: "same")

    assert (isinstance(caught.value, MilestoneBlockersError), rig.behind()) == (False, NOTHING_BEHIND)


def test_two_blockers_are_refused_before_the_claim_check():
    rig = a_rig()
    two_open_blockers(rig)
    rig.hold_every_card()

    with pytest.raises(MilestoneBlockersError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


@pytest.mark.parametrize("shape", SHAPES)
def test_a_misshapen_open_milestone_is_refused_before_the_claim_check(shape):
    rig = a_rig()
    rig.seed(2)
    seed_misshapen_board_milestone(rig.board.board, 1, 51, shape)
    rig.hold_every_card()

    with pytest.raises(CardShapeError) as caught:
        rig.run()

    assert (str(caught.value), rig.behind()) == (
        shape_refusal(a_plan_id(1), "Milestone 1", shape_problem(51, shape)), NOTHING_BEHIND,
    )


def test_the_first_misshapen_milestone_in_level_order_is_the_refusal():
    rig = a_rig()
    seed_misshapen_board_milestone(rig.board.board, 2, 52, "no subtask", blocked_by=(1,))
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "unchained")

    with pytest.raises(CardShapeError) as caught:
        rig.run()

    assert str(caught.value) == shape_refusal(a_plan_id(1), "Milestone 1", shape_problem(51, "unchained"))


def test_a_finished_misshapen_milestone_is_not_judged():
    rig = a_rig()
    open_one = rig.seed(1)
    finished = rig.board.board.add_card("Milestone 7", card_id=a_plan_id(7), status="done")
    seed_misshapen_story(rig.board.board, finished, 57, "unchained")

    pre = rig.run()

    assert (ids(pre.milestones), rig.behind()) == ([open_one], NOTHING_BEHIND)


def test_a_milestone_cycle_wins_over_a_misshapen_milestone():
    rig = a_rig()
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "unchained", blocked_by=(2,))
    rig.seed(2, blocked_by=(1,))
    rig.hold_every_card()

    with pytest.raises(DependencyCycleError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_two_open_blockers_win_over_a_misshapen_milestone():
    rig = a_rig()
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "deep card")
    rig.seed(2)
    rig.seed(3, blocked_by=(1, 2))
    rig.hold_every_card()

    with pytest.raises(MilestoneBlockersError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check():
    rig = a_rig()
    board = rig.board.board
    milestone = board.add_card("Milestone 1", card_id=a_plan_id(1))
    story = board.add_card("Story 51", parent_id=milestone, card_id=a_plan_id(51))
    board.add_card("Story 51 subtask 1", parent_id=story, card_id=a_plan_id(511), blocked_by=[a_plan_id(512)])
    board.add_card("Story 51 subtask 2", parent_id=story, card_id=a_plan_id(512), blocked_by=[a_plan_id(511)])
    rig.hold_every_card()

    with pytest.raises(CensusOrderError, match=re.escape(f"{a_plan_id(511)}, {a_plan_id(512)}")):
        rig.service().read(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix, max_concurrent=2)

    assert rig.behind() == NOTHING_BEHIND


def test_a_live_claim_is_refused_with_one_clock_read():
    rig = a_rig()
    rig.seed(1)
    rig.seed(2, blocked_by=(1,))
    holder = a_holder("branch:p00000002-integrate")
    rig.records.claims = (holder,)

    with pytest.raises(ClaimedError) as caught:
        rig.run()

    assert (caught.value.key, caught.value.run_id, str(caught.value), rig.behind()) == (
        "branch:p00000002-integrate", OTHER_RUN, str(ClaimedError(holder, NOW)), ([], [], [], 1),
    )


def test_the_claim_keys_are_asked_in_level_order():
    rig = a_rig()
    later = rig.seed(2, blocked_by=(1,))
    first = rig.seed(1)
    rig.records.claims = (a_holder(f"card:{later}"), a_holder(f"card:{first}"))

    with pytest.raises(ClaimedError) as caught:
        rig.run()

    assert caught.value.key == f"card:{first}"


def test_an_open_blockers_branch_is_stacked_on_without_a_lookup():
    rig = a_rig()
    first = rig.seed(1)
    second = rig.seed(2, blocked_by=(1,))

    pre = rig.run()

    assert (pre.bases, rig.lookups()) == ({first: "main", second: "p00000001-integrate"}, [])


def test_a_chain_listed_backwards_stacks_each_on_the_one_before():
    rig = a_rig()
    c = rig.seed(3, blocked_by=(2,))
    b = rig.seed(2, blocked_by=(1,))
    a = rig.seed(1)

    pre = rig.run()

    assert (list(pre.bases.items()), ids(pre.milestones), rig.lookups()) == (
        [(c, "p00000002-integrate"), (b, "p00000001-integrate"), (a, "main")], [a, b, c], [],
    )


@pytest.mark.parametrize("present, base", [
    pytest.param(True, "p00000001-integrate", id="present"),
    pytest.param(False, "main", id="absent"),
])
def test_an_unlanded_done_blockers_branch_is_used_only_when_present(present, base):
    rig = a_rig()
    rig.seed(1, status="done", done_children=True)
    later = rig.seed(2, blocked_by=(1,))
    rig.branch(1, present)

    pre = rig.run()

    assert (pre.bases, pre.levels_payload, rig.lookups()) == (
        {later: base}, [{"level": 0, "milestones": [later]}], [lookup("p00000001-integrate")],
    )


@pytest.mark.parametrize("status", [
    pytest.param("merged", id="merged"),
    pytest.param("canceled", id="canceled"),
    pytest.param("archived", id="archived"),
])
def test_a_landed_blocker_is_never_looked_up(status):
    rig = a_rig()
    rig.seed(1, status=status, done_children=True)
    later = rig.seed(2, blocked_by=(1,))
    rig.branch(1)

    pre = rig.run()

    assert (pre.bases, rig.lookups()) == ({later: "main"}, [])


def test_a_lookup_failure_propagates_unchanged():
    rig = a_rig()
    a_done_blocker_root(rig)
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.branch(1, failure)
    rig.hold_every_card()

    with pytest.raises(WorkflowStepError) as caught:
        rig.run()

    assert (caught.value is failure, rig.lookups(), rig.behind()) == (
        True, [lookup("p00000001-integrate")], NOTHING_BEHIND,
    )


def test_a_later_milestones_failing_lookup_wins_over_an_earlier_milestones_two_blockers():
    rig = a_rig()
    two_open_blockers(rig)
    rig.seed(4, status="done", done_children=True)
    rig.seed(5, blocked_by=(4,))
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.branch(4, failure)

    with pytest.raises(WorkflowStepError) as caught:
        rig.run()

    assert (caught.value is failure, rig.behind()) == (True, NOTHING_BEHIND)


def test_a_later_cards_failing_derivation_wins_over_an_earlier_cards_blank_prefix():
    rig = a_rig()
    two_independent(rig)
    failure = LookupError("no prefix can be derived from this title")

    def prefix_of(card: CardNode) -> str:
        if card.id == a_plan_id(2):
            raise failure
        return ""

    with pytest.raises(LookupError) as caught:
        rig.run(branch_prefix_of=prefix_of)

    assert (caught.value is failure, rig.behind()) == (True, NOTHING_BEHIND)


def test_a_board_with_nothing_open_skips_the_claim_check():
    rig = a_rig()
    rig.seed(1, status="done", done_children=True)
    rig.hold_every_card()

    pre = rig.run()

    assert (pre.milestones, pre.levels, pre.levels_payload, pre.prefixes, pre.bases, rig.lookups(), rig.behind()) == (
        [], [], [], {}, {}, [], NOTHING_BEHIND,
    )


def test_a_preflight_writes_nothing_and_starts_nothing():
    rig = a_rig()
    first = rig.seed(1)
    second = rig.seed(2, blocked_by=(1,))
    rig.seed(3, status="done", done_children=True)
    fourth = rig.seed(4, blocked_by=(3,))
    rig.branch(3)

    pre = rig.run()

    assert (ids(pre.milestones), rig.steps.journal, rig.behind()) == (
        [first, fourth, second], [lookup("p00000003-integrate")], NOTHING_BEHIND,
    )


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    rig = a_rig()
    rig.seed(1)
    rig.board.down = True

    with pytest.raises(BoardError) as caught:
        rig.run()

    assert (str(caught.value), rig.board.board.calls, rig.behind()) == ("the board is down", [], NOTHING_BEHIND)


def test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots():
    rig = a_rig()
    blocker = rig.seed(1, status="done", done_children=True)
    blocked = rig.seed(2, blocked_by=(1,))
    unrelated = rig.seed(3, status="done", done_children=True)
    other = rig.seed(4)
    rig.branch(1, False)
    calls: list[str] = []

    def prefix_of(card: CardNode) -> str:
        calls.append(card.id)
        if card.id == unrelated:
            raise LookupError(f"no prefix for {card.id}")
        return a_board_prefix(card)

    pre = rig.run(branch_prefix_of=prefix_of)

    assert (calls, list(pre.prefixes)) == ([blocked, other, blocker], [blocked, other, blocker])


def test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim():
    rig = a_rig()
    a_done_blocker_root(rig)
    rig.branch(1)
    rig.hold_every_card()
    failure = LookupError("no prefix can be derived from this title")

    def prefix_of(card: CardNode) -> str:
        if card.id == a_plan_id(1):
            raise failure
        return a_board_prefix(card)

    with pytest.raises(LookupError) as caught:
        rig.run(branch_prefix_of=prefix_of)

    assert (caught.value is failure, rig.lookups(), rig.behind()) == (True, [], NOTHING_BEHIND)


def test_a_branch_two_milestones_need_is_looked_up_once():
    rig = a_rig()
    rig.seed(1, status="done", done_children=True)
    second = rig.seed(2, blocked_by=(1,))
    third = rig.seed(3, blocked_by=(1,))
    rig.branch(1)

    pre = rig.run()

    assert (pre.bases, rig.lookups()) == (
        {second: "p00000001-integrate", third: "p00000001-integrate"}, [lookup("p00000001-integrate")],
    )


def test_a_blocker_that_is_a_story_card_is_ignored():
    rig = a_rig()
    first = rig.seed(1)
    second = rig.seed(2, blocked_by=(101,))

    pre = rig.run()

    assert ([ids(level) for level in pre.levels], list(pre.prefixes), pre.bases, rig.lookups(), rig.behind()) == (
        [[first, second]], [first, second], {first: "main", second: "main"}, [], NOTHING_BEHIND,
    )


def test_read_answers_what_preflight_answers_without_the_claim_check():
    unclaimed = a_rig()
    unclaimed.seed(1)
    unclaimed.seed(2, blocked_by=(1,))
    expected = unclaimed.run()
    rig = a_rig()
    rig.seed(1)
    rig.seed(2, blocked_by=(1,))
    rig.records.claims = (a_holder(f"card:{a_plan_id(1)}"),)

    pre = rig.service().read(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix, max_concurrent=2)

    assert (pre, rig.behind()) == (expected, NOTHING_BEHIND)
    with pytest.raises(ClaimedError):
        rig.run()


def a_board_down(rig: Rig) -> None:
    rig.seed(1)
    rig.board.down = True


def a_failing_lookup(rig: Rig) -> None:
    a_done_blocker_root(rig)
    rig.branch(1, WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git"))


def a_misshapen_milestone(rig: Rig) -> None:
    seed_misshapen_board_milestone(rig.board.board, 1, 51, "unchained")


@pytest.mark.parametrize("seed, overrides, error", [
    pytest.param(two_independent, {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(two_independent, {"base_branch": ""}, ValueError, id="blank-base"),
    pytest.param(two_independent, {"root": Path("repo")}, ValueError, id="relative-root"),
    pytest.param(a_board_down, {}, BoardError, id="board-down"),
    pytest.param(a_cycle, {}, DependencyCycleError, id="a-milestone-cycle"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "same"}, ValueError, id="a-shared-prefix"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, id="two-open-blockers"),
    pytest.param(a_failing_lookup, {}, WorkflowStepError, id="a-failing-lookup"),
    pytest.param(a_misshapen_milestone, {}, CardShapeError, id="a-misshapen-milestone"),
])
def test_read_refuses_what_preflight_refuses_before_the_claim_check(seed, overrides, error):
    given: dict[str, object] = {
        "root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix, "max_concurrent": 2,
    }
    given.update(overrides)
    refusals = []
    for call in ("read", "preflight"):
        rig = a_rig()
        seed(rig)
        rig.hold_every_card()
        with pytest.raises(error) as caught:
            getattr(rig.service(), call)(**given)
        refusals.append((type(caught.value), str(caught.value), rig.behind()))

    assert refusals == [(error, refusals[0][1], NOTHING_BEHIND)] * 2
