import json
import os
from collections.abc import Callable, Collection, Sequence
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import HERE, REPO, SANDBOX
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    added,
    blocked_into_a_cycle,
    events,
    git,
    marked,
    wired,
)
from tests.modules.runs.builders import a_board_prefix
from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    StoryBlockedError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import Run, RunConfig
from unlit.modules.runs.domain.preflight import BoardPreflight, BoardReread
from unlit.modules.runs.domain.published import CardNode

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
NO_PREFIX = "no prefix can be derived from this title"
TRACE = SANDBOX / "git-trace.json"
STORE_READS = 1
"""How often the real store reads the clock to judge the leases of one claim check."""
LIVE_READ = 1
"""How often the real store reads the clock to list the live milestone runs, read once when the board holds a milestone
that is finished but not landed."""
PAST_STALE = 31.0
"""Seconds past which a lease that no longer heartbeats is no longer live in the store."""


def a_milestone(n: int, blocked_by: Sequence[str] = (), status: str | None = None) -> list[CardSeed]:
    """`Milestone <n>`, blocked by the cards `blocked_by` names, with `Story <n>` and its one subtask; with a `status`
    the milestone has it and the cards under it are `done`."""
    under = None if status is None else "done"
    return [
        CardSeed(f"Milestone {n}", blocked_by=blocked_by, status=status),
        CardSeed(f"Story {n}", parent=f"Milestone {n}", status=under),
        CardSeed(f"Story {n} subtask 1", parent=f"Story {n}", status=under),
    ]


def a_misshapen_milestone(
    n: int, shape: str, blocked_by: Sequence[str] = (), status: str | None = None,
) -> list[CardSeed]:
    """`Milestone <n>` whose `Story <n>` has `shape`: `no subtask`, `unchained` (a second subtask not blocked by the
    first) or `deep card` (a card under its one subtask)."""
    _, story, subtask = a_milestone(n)
    top = CardSeed(f"Milestone {n}", blocked_by=blocked_by, status=status)
    if shape == "no subtask":
        return [top, story]
    if shape == "unchained":
        return [top, story, subtask, CardSeed(f"Story {n} subtask 2", parent=story.title)]
    return [top, story, subtask, CardSeed(f"Story {n} deep card", parent=subtask.title)]


def a_board(*milestones: list[CardSeed], edges: Sequence[tuple[str, str]] = ()) -> Wired:
    """The program over `REPO` at `NOW` with `milestones` on its board in the order given, every card with its own
    short id, then each `(title, blocker)` of `edges` added; `REPO` is located."""
    w = wired(cards=[seed for seeds in milestones for seed in seeds], now=NOW, uuids=SPREAD_UUIDS)
    for title, blocker in edges:
        blocked_into_a_cycle(w, title, blocker)
    w.app.ports.runs.records.locate(REPO)
    return w


def milestone(w: Wired, n: int) -> str:
    return w.ids[f"Milestone {n}"]


def integrate(w: Wired, n: int) -> str:
    """The integrate branch of `Milestone <n>` under `a_board_prefix`."""
    return f"p{milestone(w, n)[:8]}-integrate"


def branched(w: Wired, n: int) -> None:
    git(REPO, "branch", integrate(w, n), "main")


def held(w: Wired, *claims: str) -> None:
    """`OTHER_RUN` holds `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, claims) as token:
        records.hand_off(token)


def every_card_held(w: Wired) -> None:
    held(w, *(card_claim(card) for card in w.ids.values()))


def without_git() -> None:
    """`REPO` is no git repository any more, so a ref looked up in it fails."""
    (REPO / ".git").rename(SANDBOX / "git-aside")


def trace_git(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every `git` started from now on writes its arguments where `traced` reads them."""
    monkeypatch.setenv("GIT_TRACE2_EVENT", str(TRACE))


def traced() -> list[list[str]]:
    """The arguments of each `git` started since `trace_git`, in order."""
    lines = TRACE.read_text(encoding="utf-8").splitlines() if TRACE.exists() else []
    return [entry["argv"][1:] for entry in map(json.loads, lines) if entry["event"] == "start"]


def lookup(branch: str) -> list[str]:
    return ["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"]


def strays() -> list[list[str]]:
    """The arguments of each `git` started since `trace_git` that is no lookup of a local branch."""
    return [args for args in traced() if args != lookup(args[-1].removeprefix("refs/heads/"))]


def arguments(**overrides: object) -> dict[str, Any]:
    return {
        "root": REPO, "base_branch": "main", "branch_prefix_of": a_board_prefix, "max_concurrent": 2, **overrides,
    }


def preflight(w: Wired, **overrides: object) -> BoardPreflight:
    return w.board_preflights().preflight(**arguments(**overrides))


def read(w: Wired, **overrides: object) -> BoardPreflight:
    return w.board_preflights().read(**arguments(**overrides))


def reread(w: Wired, pre: BoardPreflight, started: Collection[str] = (), **overrides: object) -> BoardReread:
    kwargs = {"branch_prefix_of": a_board_prefix, **overrides}
    return w.board_preflights().reread(pre, started=started, **kwargs)


def edited(asked: list[str], card_id: str) -> Callable[[CardNode], str]:
    """`a_board_prefix`, except `"edited"` for the card `card_id`, recording in `asked` each card id it is asked about."""

    def prefix_of(card: CardNode) -> str:
        asked.append(card.id)
        return "edited" if card.id == card_id else a_board_prefix(card)

    return prefix_of


def trail(w: Wired) -> tuple[object, ...]:
    """What a preflight could have left: the store's events, each card's status and comments, the repository's refs,
    the agents launched and the commands run."""
    return (
        events(w), w.statuses(), w.posts(), git(REPO, "for-each-ref") if (REPO / ".git").exists() else None,
        list(w.agent.launches), list(w.fakes.commands.calls),
    )


def refused(
    w: Wired, error: type[BaseException], call: Callable[..., BoardPreflight] = preflight, *, clock_reads: int = 0,
    **overrides: object,
) -> BaseException:
    """The `error` that `call` raises, having left the trail as it was and the clock read `clock_reads` times, and
    started no `git` but lookups of local branches."""
    before, reads = trail(w), w.fakes.clock.reads
    with pytest.MonkeyPatch.context() as patch:
        trace_git(patch)
        with pytest.raises(error) as caught:
            call(w, **overrides)
    assert (strays(), w.fakes.clock.reads, trail(w)) == ([], reads + clock_reads, before)
    return caught.value


def named(text: str, w: Wired) -> str:
    """`text` with every `<title>` replaced by the id of the card `title`."""
    for title, card in w.ids.items():
        text = text.replace(f"<{title}>", card)
    return text


def shape_refusal(n: int, problem: str) -> str:
    return (
        f'card shape: milestone "Milestone {n}" (<Milestone {n}>) has 1 problem(s) — {problem}'
        " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


def unchained(n: int) -> str:
    return (
        f'subtasks "Story {n} subtask 1" (<Story {n} subtask 1>) and "Story {n} subtask 2" (<Story {n} subtask 2>) '
        f'of story "Story {n}" (<Story {n}>) can run at the same time; block one of them by the other so the story is one chain'
    )


def deep_card(n: int) -> str:
    return f'card "Story {n} deep card" (<Story {n} deep card>) sits under subtask "Story {n} subtask 1" (<Story {n} subtask 1>)'


def ids(cards: list[CardNode]) -> list[str]:
    return [card.id for card in cards]


def a_cycle() -> Wired:
    return a_board(a_milestone(1), a_milestone(2, ["Milestone 1"]), edges=[("Milestone 1", "Milestone 2")])


def two_independent() -> Wired:
    return a_board(a_milestone(1), a_milestone(2))


def a_chain() -> Wired:
    return a_board(a_milestone(1), a_milestone(2, ["Milestone 1"]))


def a_done_blocker_root() -> Wired:
    return a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]))


def two_open_blockers() -> Wired:
    return a_board(a_milestone(1), a_milestone(2), a_milestone(3, ["Milestone 1", "Milestone 2"]))


def an_open_and_an_unlanded_blocker() -> Wired:
    w = a_board(a_milestone(1), a_milestone(4, status="done"), a_milestone(3, ["Milestone 1", "Milestone 4"]))
    branched(w, 4)
    return w


def test_the_preflight_returns_the_state_the_engine_runs_on(monkeypatch):
    w = a_board(
        a_milestone(3), a_milestone(2), a_milestone(1, status="done"),
        edges=[("Milestone 3", "Milestone 2"), ("Milestone 2", "Milestone 1")],
    )
    branched(w, 1)
    before, reads = trail(w), w.fakes.clock.reads
    a, b, c = (milestone(w, n) for n in (1, 2, 3))
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (
        pre.root, pre.base_branch, pre.max_concurrent, ids(pre.milestones), [ids(level) for level in pre.levels],
        list(pre.prefixes.items()), list(pre.bases.items()), pre.levels_payload, traced(),
    ) == (
        REPO, "main", 2, [b, c], [[b], [c]],
        [(b, f"p{b[:8]}"), (c, f"p{c[:8]}"), (a, f"p{a[:8]}")],
        [(c, f"p{b[:8]}-integrate"), (b, f"p{a[:8]}-integrate")],
        [{"level": 0, "milestones": [b]}, {"level": 1, "milestones": [c]}],
        [lookup(integrate(w, 1))],
    )
    assert (w.fakes.clock.reads, trail(w)) == (reads + LIVE_READ + STORE_READS, before)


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
    w = wired(now=NOW)

    error = refused(w, ValueError, **overrides)

    assert (str(error), str(refused(w, BoardError))) == (message, NO_BOARD)


@pytest.mark.parametrize("make, overrides, error, match, reads", [
    pytest.param(a_cycle, {}, DependencyCycleError, "dependency cycle among milestones", 0, id="a cycle"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "same"}, ValueError, "share the branch prefix 'same'",
                 0, id="a shared prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: ""}, ValueError, "has no branch prefix", 0,
                 id="an empty prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "   "}, ValueError, "has no branch prefix", 0,
                 id="a blank prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: None}, ValueError, "has no branch prefix", 0,
                 id="no prefix"),
    pytest.param(a_done_blocker_root,
                 {"branch_prefix_of": lambda card: "" if card.title == "Milestone 1" else a_board_prefix(card)},
                 ValueError, "milestone <Milestone 1> has no branch prefix", LIVE_READ,
                 id="an empty prefix for a done blocker root"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", 0, id="two open blockers"),
    pytest.param(an_open_and_an_unlanded_blocker, {}, MilestoneBlockersError, "mark <Milestone 4> merged", LIVE_READ,
                 id="an open and an unlanded blocker with its branch"),
])
def test_each_board_problem_is_refused_before_the_claim_check(make, overrides, error, match, reads):
    w = make()
    every_card_held(w)

    assert named(match, w) in str(refused(w, error, clock_reads=reads, **overrides))


@pytest.mark.parametrize("call", [preflight, read])
def test_a_story_blocked_by_an_open_story_of_a_milestone_run_beside_it_is_refused(call):
    w = a_board(a_milestone(1), a_milestone(2), edges=[("Story 2", "Story 1")])

    error = refused(w, StoryBlockedError, call)

    assert (error.story_id, error.blockers, str(error).endswith("— they are in another milestone; run them first")) == (
        w.ids["Story 2"], (w.ids["Story 1"],), True,
    )


@pytest.mark.parametrize("status", [None, "done"], ids=["an open blocker milestone", "a done blocker milestone"])
def test_a_story_blocked_by_a_story_of_the_milestone_it_waits_for_is_not_refused(status):
    w = a_board(a_milestone(1, status=status), a_milestone(2, ["Milestone 1"]), edges=[("Story 2", "Story 1")])

    pre = read(w)

    assert ids(pre.milestones) == [milestone(w, n) for n in ((2,) if status else (1, 2))]


@pytest.mark.parametrize("status", ["done", "merged"])
def test_a_story_blocked_by_an_open_story_of_a_closed_milestone_it_names_is_refused(status):
    w = a_board(
        [CardSeed("Milestone 1", status=status), *a_milestone(1)[1:]], a_milestone(2, ["Milestone 1"]),
        edges=[("Story 2", "Story 1")],
    )

    error = refused(w, StoryBlockedError, read, clock_reads=LIVE_READ if status == "done" else 0)

    assert (error.story_id, error.blockers) == (w.ids["Story 2"], (w.ids["Story 1"],))


def test_a_story_blocked_by_a_story_of_a_milestone_it_waits_for_through_another_is_not_refused():
    w = a_board(
        a_milestone(1), a_milestone(2, ["Milestone 1"]), a_milestone(3, ["Milestone 2"]), edges=[("Story 3", "Story 1")],
    )

    assert ids(read(w).milestones) == [milestone(w, n) for n in (1, 2, 3)]


def test_a_cycle_is_refused_before_two_blockers():
    w = a_board(
        a_milestone(1), a_milestone(2), a_milestone(3, ["Milestone 1", "Milestone 2"]),
        a_milestone(4), a_milestone(5, ["Milestone 4"]), edges=[("Milestone 4", "Milestone 5")],
    )
    every_card_held(w)

    refused(w, DependencyCycleError)


def test_a_shared_prefix_is_refused_before_two_blockers():
    w = two_open_blockers()
    every_card_held(w)

    error = refused(w, ValueError, branch_prefix_of=lambda card: "same")

    assert ("share the branch prefix" in str(error), isinstance(error, MilestoneBlockersError)) == (True, False)


def test_two_blockers_are_refused_before_the_claim_check():
    w = two_open_blockers()
    every_card_held(w)

    refused(w, MilestoneBlockersError)


def test_a_misshapen_open_milestone_is_refused_before_the_claim_check():
    w = a_board(a_milestone(2), a_misshapen_milestone(1, "deep card"))
    every_card_held(w)

    assert str(refused(w, CardShapeError)) == named(shape_refusal(1, deep_card(1)), w)


def test_the_first_misshapen_milestone_in_level_order_is_the_refusal():
    w = a_board(
        a_misshapen_milestone(2, "no subtask"), a_misshapen_milestone(1, "unchained"),
        edges=[("Milestone 2", "Milestone 1")],
    )

    assert str(refused(w, CardShapeError)) == named(shape_refusal(1, unchained(1)), w)


def test_a_finished_misshapen_milestone_is_not_judged(monkeypatch):
    w = a_board(a_milestone(1), a_misshapen_milestone(7, "unchained", status="done"))
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (ids(pre.milestones), traced(), w.fakes.clock.reads, trail(w)) == (
        [milestone(w, 1)], [], reads + LIVE_READ + STORE_READS, before,
    )


def test_a_milestone_cycle_wins_over_a_misshapen_milestone():
    w = a_board(
        a_misshapen_milestone(1, "unchained"), a_milestone(2, ["Milestone 1"]), edges=[("Milestone 1", "Milestone 2")],
    )
    every_card_held(w)

    refused(w, DependencyCycleError)


def test_two_open_blockers_win_over_a_misshapen_milestone():
    w = a_board(
        a_misshapen_milestone(1, "deep card"), a_milestone(2), a_milestone(3, ["Milestone 1", "Milestone 2"]),
    )
    every_card_held(w)

    refused(w, MilestoneBlockersError)


def test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check():
    subtasks = ("Story 1 subtask 1", "Story 1 subtask 2")
    w = a_board(a_misshapen_milestone(1, "unchained"), edges=[subtasks, (subtasks[1], subtasks[0])])
    every_card_held(w)

    for call in (read, preflight):
        assert ", ".join(w.ids[title] for title in subtasks) in str(refused(w, CensusOrderError, call))


def test_a_live_claim_is_refused_with_one_clock_read(monkeypatch):
    w = a_chain()
    key = branch_claim(integrate(w, 2))
    held(w, key)
    w.fakes.clock.advance(12)
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    with pytest.raises(ClaimedError) as caught:
        preflight(w)

    holder = ClaimHolder(key=key, run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert (caught.value.key, caught.value.run_id, str(caught.value), traced()) == (
        key, OTHER_RUN, str(ClaimedError(holder, NOW + timedelta(seconds=12))), [],
    )
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS + 1, before)


def test_the_claim_keys_are_asked_in_level_order():
    w = a_board(a_milestone(2), a_milestone(1), edges=[("Milestone 2", "Milestone 1")])
    first, later = card_claim(milestone(w, 1)), card_claim(milestone(w, 2))
    held(w, later, first)

    with pytest.raises(ClaimedError) as caught:
        preflight(w)

    assert caught.value.key == first


def test_an_open_blockers_branch_is_stacked_on_without_a_lookup(monkeypatch):
    w = a_chain()
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (pre.bases, traced()) == ({milestone(w, 1): "main", milestone(w, 2): integrate(w, 1)}, [])


def test_a_chain_listed_backwards_stacks_each_on_the_one_before(monkeypatch):
    w = a_board(
        a_milestone(3), a_milestone(2), a_milestone(1),
        edges=[("Milestone 3", "Milestone 2"), ("Milestone 2", "Milestone 1")],
    )
    a, b, c = (milestone(w, n) for n in (1, 2, 3))
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (list(pre.bases.items()), ids(pre.milestones), traced()) == (
        [(c, integrate(w, 2)), (b, integrate(w, 1)), (a, "main")], [a, b, c], [],
    )


@pytest.mark.parametrize("present", [
    pytest.param(True, id="present"),
    pytest.param(False, id="absent"),
])
def test_an_unlanded_done_blockers_branch_is_used_only_when_present(present, monkeypatch):
    w = a_done_blocker_root()
    if present:
        branched(w, 1)
    later = milestone(w, 2)
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (pre.bases, pre.levels_payload, traced()) == (
        {later: integrate(w, 1) if present else "main"}, [{"level": 0, "milestones": [later]}], [lookup(integrate(w, 1))],
    )


@pytest.mark.parametrize("status", [
    pytest.param("merged", id="merged"),
    pytest.param("canceled", id="canceled"),
    pytest.param("archived", id="archived"),
])
def test_a_landed_blocker_is_never_looked_up(status, monkeypatch):
    w = a_board(a_milestone(1, status=status), a_milestone(2, ["Milestone 1"]))
    branched(w, 1)
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (pre.bases, traced()) == ({milestone(w, 2): "main"}, [])


def test_a_lookup_failure_propagates_unchanged(monkeypatch):
    w = a_done_blocker_root()
    every_card_held(w)
    without_git()
    with pytest.raises(WorkflowStepError) as lookup_failure:
        w.app.ports.runs.steps.ref_exists(REPO, f"refs/heads/{integrate(w, 1)}")
    trace_git(monkeypatch)

    error = refused(w, WorkflowStepError, clock_reads=LIVE_READ)

    assert (str(error), "not a git repository" in str(error), traced()) == (
        str(lookup_failure.value), True, [lookup(integrate(w, 1))],
    )


def test_a_later_milestones_failing_lookup_wins_over_an_earlier_milestones_two_blockers():
    w = a_board(
        a_milestone(1), a_milestone(2), a_milestone(3, ["Milestone 1", "Milestone 2"]),
        a_milestone(4, status="done"), a_milestone(5, ["Milestone 4"]),
    )
    without_git()

    assert "not a git repository" in str(refused(w, WorkflowStepError, clock_reads=LIVE_READ))


def test_a_later_cards_failing_derivation_wins_over_an_earlier_cards_blank_prefix():
    w = two_independent()
    failure = LookupError(NO_PREFIX)

    def prefix_of(card: CardNode) -> str:
        if card.title == "Milestone 2":
            raise failure
        return ""

    assert refused(w, LookupError, branch_prefix_of=prefix_of) is failure


def test_a_board_with_nothing_open_skips_the_claim_check(monkeypatch):
    w = a_board(a_milestone(1, status="done"))
    every_card_held(w)
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (pre.milestones, pre.levels, pre.levels_payload, pre.prefixes, pre.bases, traced()) == ([], [], [], {}, {}, [])
    assert (w.fakes.clock.reads, trail(w)) == (reads + LIVE_READ, before)


def test_a_preflight_writes_nothing_and_starts_nothing(monkeypatch):
    w = a_board(
        a_milestone(1), a_milestone(2, ["Milestone 1"]), a_milestone(3, status="done"), a_milestone(4, ["Milestone 3"]),
    )
    branched(w, 3)
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (ids(pre.milestones), traced()) == ([milestone(w, n) for n in (1, 4, 2)], [lookup(integrate(w, 3))])
    assert (w.fakes.clock.reads, trail(w)) == (reads + LIVE_READ + STORE_READS, before)


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    w = wired(now=NOW)

    assert str(refused(w, BoardError)) == NO_BOARD


def test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots():
    w = a_board(
        a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3, status="done"), a_milestone(4),
    )
    blocker, blocked, unrelated, other = (milestone(w, n) for n in (1, 2, 3, 4))
    calls: list[str] = []

    def prefix_of(card: CardNode) -> str:
        calls.append(card.id)
        if card.id == unrelated:
            raise LookupError(f"no prefix for {card.id}")
        return a_board_prefix(card)

    pre = preflight(w, branch_prefix_of=prefix_of)

    assert (calls, list(pre.prefixes)) == ([blocked, other, blocker], [blocked, other, blocker])


def test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim(monkeypatch):
    w = a_done_blocker_root()
    every_card_held(w)
    without_git()
    failure = LookupError(NO_PREFIX)
    trace_git(monkeypatch)

    def prefix_of(card: CardNode) -> str:
        if card.title == "Milestone 1":
            raise failure
        return a_board_prefix(card)

    assert (refused(w, LookupError, clock_reads=LIVE_READ, branch_prefix_of=prefix_of) is failure, traced()) == (True, [])


def test_a_branch_two_milestones_need_is_looked_up_once(monkeypatch):
    w = a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3, ["Milestone 1"]))
    branched(w, 1)
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (pre.bases, traced()) == (
        {milestone(w, 2): integrate(w, 1), milestone(w, 3): integrate(w, 1)}, [lookup(integrate(w, 1))],
    )


def test_a_blocker_that_is_a_story_card_is_ignored(monkeypatch):
    w = a_board(a_milestone(1), a_milestone(2, ["Story 1"]))
    first, second = milestone(w, 1), milestone(w, 2)
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (
        pre.milestones[1].blocked_by, [ids(level) for level in pre.levels], list(pre.prefixes), pre.bases, traced(),
    ) == ([w.ids["Story 1"]], [[first, second]], [first, second], {first: "main", second: "main"}, [])
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS, before)


def test_read_answers_what_preflight_answers_without_the_claim_check(monkeypatch):
    w = a_chain()
    expected = preflight(w)
    held(w, card_claim(milestone(w, 1)))
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    pre = read(w)

    assert (pre, traced(), w.fakes.clock.reads, trail(w)) == (expected, [], reads, before)
    with pytest.raises(ClaimedError):
        preflight(w)


def a_board_down() -> Wired:
    return wired(now=NOW)


def a_failing_lookup() -> Wired:
    w = a_done_blocker_root()
    every_card_held(w)
    without_git()
    return w


def a_claimed(make: Callable[[], Wired]) -> Callable[[], Wired]:
    """`make` with every card of its board held by another live run."""

    def claimed() -> Wired:
        w = make()
        every_card_held(w)
        return w

    return claimed


def a_misshapen_board() -> Wired:
    return a_board(a_misshapen_milestone(1, "unchained"))


def a_misshapen_board_beside_a_done_milestone() -> Wired:
    return a_board(a_milestone(1, status="done"), a_misshapen_milestone(2, "unchained"))


@pytest.mark.parametrize("make, overrides, error, reads", [
    pytest.param(a_claimed(two_independent), {"max_concurrent": 0}, ValueError, 0, id="bound-zero"),
    pytest.param(a_claimed(two_independent), {"base_branch": ""}, ValueError, 0, id="blank-base"),
    pytest.param(a_claimed(two_independent), {"root": Path("repo")}, ValueError, 0, id="relative-root"),
    pytest.param(a_board_down, {}, BoardError, 0, id="board-down"),
    pytest.param(a_claimed(a_cycle), {}, DependencyCycleError, 0, id="a-milestone-cycle"),
    pytest.param(a_claimed(two_independent), {"branch_prefix_of": lambda card: "same"}, ValueError, 0, id="a-shared-prefix"),
    pytest.param(a_claimed(two_open_blockers), {}, MilestoneBlockersError, 0, id="two-open-blockers"),
    pytest.param(a_failing_lookup, {}, WorkflowStepError, LIVE_READ, id="a-failing-lookup"),
    pytest.param(a_claimed(a_misshapen_board), {}, CardShapeError, 0, id="a-misshapen-milestone"),
    pytest.param(
        a_claimed(a_misshapen_board_beside_a_done_milestone), {}, CardShapeError, LIVE_READ,
        id="a-misshapen-milestone-beside-a-done-unlanded-one",
    ),
])
def test_read_refuses_what_preflight_refuses_before_the_claim_check(make, overrides, error, reads):
    w = make()

    refusals = [refused(w, error, call, clock_reads=reads, **overrides) for call in (read, preflight)]

    assert [(type(refusal), str(refusal)) for refusal in refusals] == [(error, str(refusals[0]))] * 2


ADOPTED_RUN = "20260930T075800Z-0000cafe"


def a_live_run(
    w: Wired, run_id: str, keys: Sequence[str], milestone_id: str | None, story: str | None = None,
    started_at: datetime = NOW,
) -> None:
    """`run_id` holds `keys` under a live lease of this process, its run row recorded as a run of the milestone
    `milestone_id` (a task run when `None`) started at `started_at`, of its story `story` only when one is given."""
    records = w.app.ports.runs.records
    with records.hold(run_id, keys) as token:
        records.record_run(Run(
            id=run_id, workflow="task" if milestone_id is None else "milestone", repo_dir=REPO, base_branch="main",
            branch_prefix="p", status="started", started_at=started_at, milestone_id=milestone_id,
            config=RunConfig(story_id=story),
        ))
        records.hand_off(token)


def own_keys(w: Wired, n: int) -> list[str]:
    return [card_claim(milestone(w, n)), card_claim(w.ids[f"Story {n}"]), branch_claim(integrate(w, n))]


def test_a_live_run_of_an_open_milestone_adopts_it_and_the_others_stay_as_they_are():
    w = a_board(a_milestone(1), a_milestone(2), a_milestone(3, ["Milestone 1"]))
    expected = preflight(w)
    a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))
    before = trail(w)

    pre = preflight(w)

    assert (pre.adopted, pre, expected.adopted, trail(w)) == (
        {milestone(w, 1): ADOPTED_RUN}, replace(expected, adopted={milestone(w, 1): ADOPTED_RUN}), {}, before,
    )


def test_read_never_adopts():
    w = a_chain()
    a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))

    assert read(w).adopted == {}


def test_every_open_milestone_with_its_own_live_run_is_adopted_in_level_order():
    w = a_board(a_milestone(2), a_milestone(1), edges=[("Milestone 2", "Milestone 1")])
    a_live_run(w, OTHER_RUN, own_keys(w, 2), milestone(w, 2))
    a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))

    assert list(preflight(w).adopted.items()) == [(milestone(w, 1), ADOPTED_RUN), (milestone(w, 2), OTHER_RUN)]


@pytest.mark.parametrize("milestone_of, story", [
    pytest.param(None, None, id="a-card-run"),
    pytest.param(1, "Story 1", id="a-story-run"),
    pytest.param(2, None, id="another-milestones-run"),
])
def test_a_live_run_that_is_not_the_milestones_own_run_still_refuses_the_board(milestone_of, story):
    w = two_independent()
    key = card_claim(w.ids["Story 1"])
    a_live_run(
        w, OTHER_RUN, [key], None if milestone_of is None else milestone(w, milestone_of),
        None if story is None else w.ids[story],
    )

    with pytest.raises(ClaimedError) as caught:
        preflight(w)

    holder = ClaimHolder(key=key, run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert str(caught.value) == str(ClaimedError(holder, NOW))


def test_another_run_on_a_key_of_a_milestone_with_its_own_live_run_refuses_the_board():
    w = two_independent()
    key = card_claim(w.ids["Story 1"])
    a_live_run(w, ADOPTED_RUN, [card_claim(milestone(w, 1))], milestone(w, 1))
    a_live_run(w, OTHER_RUN, [key], None)

    with pytest.raises(ClaimedError) as caught:
        preflight(w)

    assert (caught.value.key, caught.value.run_id) == (key, OTHER_RUN)


@pytest.mark.parametrize("edges", [
    pytest.param([], id="the-run-s-own-milestone-first"),
    pytest.param([("Milestone 1", "Milestone 2")], id="the-other-milestone-first"),
])
def test_a_milestone_run_holding_a_key_of_another_open_milestone_refuses_the_board(edges):
    w = a_board(a_milestone(1), a_milestone(2), edges=edges)
    key = card_claim(w.ids["Story 2"])
    a_live_run(w, ADOPTED_RUN, [card_claim(milestone(w, 1)), key], milestone(w, 1))

    with pytest.raises(ClaimedError) as caught:
        preflight(w)

    assert (caught.value.key, caught.value.run_id) == (key, ADOPTED_RUN)


def test_a_reread_holds_a_milestone_added_since():
    w = two_independent()
    pre = preflight(w)
    new = added(w, a_milestone(3, ["Milestone 1"]))
    m1, m2, m3 = milestone(w, 1), milestone(w, 2), new["Milestone 3"]

    again = reread(w, pre)

    card = next(card for card in again.plan.milestones if card.id == m3)
    assert (
        ids(again.plan.milestones), again.plan.levels_payload, again.plan.bases[m3], again.plan.prefixes[m3],
        again.set_aside,
    ) == (
        [m1, m2, m3], [{"level": 0, "milestones": [m1, m2]}, {"level": 1, "milestones": [m3]}], integrate(w, 1),
        a_board_prefix(card), {},
    )


def test_a_reread_drops_a_milestone_canceled_since():
    w = two_independent()
    pre = preflight(w)
    marked(w, "Milestone 2", "canceled")
    m1, m2 = milestone(w, 1), milestone(w, 2)

    again = reread(w, pre)

    listed = [card_id for entry in again.plan.levels_payload for card_id in entry["milestones"]]
    assert (ids(again.plan.milestones), list(again.plan.prefixes), list(again.plan.bases), listed, again.set_aside) == (
        [m1], [m1], [m1], [m1], {},
    )
    assert m2 in pre.prefixes


def test_a_reread_moves_a_dependent_to_the_base_branch_once_its_blocker_is_merged():
    w = a_chain()
    pre = preflight(w)
    marked(w, "Milestone 1", "merged")
    m2 = milestone(w, 2)

    again = reread(w, pre)

    assert (pre.bases[m2], again.plan.bases, ids(again.plan.milestones)) == (integrate(w, 1), {m2: "main"}, [m2])


def test_a_started_milestone_keeps_its_prefix_and_base_after_a_title_edit():
    w = a_chain()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    asked: list[str] = []

    again = reread(w, pre, started={m2}, branch_prefix_of=edited(asked, m2))

    assert (again.plan.prefixes[m2], again.plan.bases[m2], asked) == (pre.prefixes[m2], integrate(w, 1), [m1])
    assert pre.bases[m2] == integrate(w, 1)


def test_a_fresh_dependent_stacks_on_a_started_milestone_under_its_first_prefix():
    w = a_chain()
    pre = preflight(w)
    m2 = milestone(w, 2)
    m3 = added(w, a_milestone(3, ["Milestone 2"]))["Milestone 3"]
    asked: list[str] = []

    again = reread(w, pre, started={m2}, branch_prefix_of=edited(asked, m2))

    assert (again.plan.bases[m3], again.plan.bases[m2], m2 in asked) == (
        f"{pre.prefixes[m2]}-integrate", pre.bases[m2], False,
    )


def test_a_started_milestone_is_not_judged_for_the_blockers_it_gained(monkeypatch):
    w = a_board(a_milestone(1), a_milestone(2), a_milestone(3), a_milestone(4, status="done"))
    branched(w, 4)
    pre = preflight(w)
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    for blocker in ("Milestone 1", "Milestone 2", "Milestone 4"):
        blocked_into_a_cycle(w, "Milestone 3", blocker)
    asked: list[str] = []
    trace_git(monkeypatch)

    again = reread(w, pre, started={m3}, branch_prefix_of=edited(asked, m3))

    assert (asked, list(again.plan.prefixes), again.plan.bases[m3], again.plan.levels_payload, traced()) == (
        [m1, m2], [m1, m2, m3], "main", [{"level": 0, "milestones": [m1, m2]}, {"level": 1, "milestones": [m3]}], [],
    )
    judged = reread(w, pre)
    assert (judged.set_aside[m3].startswith("MilestoneBlockersError: "), m3 in ids(judged.plan.milestones)) == (True, False)


def test_a_started_id_without_a_first_prefix_is_judged_as_a_fresh_milestone():
    w = two_independent()
    pre = preflight(w)
    m3 = added(w, a_milestone(3))["Milestone 3"]
    asked: list[str] = []

    again = reread(w, pre, started={m3}, branch_prefix_of=edited(asked, m3))

    assert (again.plan.prefixes[m3], m3 in asked) == ("edited", True)


def test_a_reread_leaves_a_started_milestone_out_of_the_claim_check():
    w = two_independent()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    held(w, card_claim(m1))

    again = reread(w, pre, started={m1})

    assert (ids(again.plan.milestones), again.plan.adopted, again.set_aside) == ([m1, m2], {}, {})
    judged = reread(w, pre)
    holder = ClaimHolder(key=card_claim(m1), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert (judged.set_aside, ids(judged.plan.milestones)) == ({m1: f"ClaimedError: {ClaimedError(holder, NOW)}"}, [m2])


def test_a_reread_adopts_a_milestone_whose_own_run_went_live():
    w = two_independent()
    pre = preflight(w)
    a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))

    again = reread(w, pre)

    assert (pre.adopted, again.plan.adopted, again.set_aside) == ({}, {milestone(w, 1): ADOPTED_RUN}, {})


def a_finished_blocker(status: str) -> Wired:
    """`Milestone 1`, its every card `done` and its own card `status`, blocking `Milestone 2`, with its integrate branch
    in `REPO`."""
    w = a_board(a_milestone(1, status=status), a_milestone(2, ["Milestone 1"]))
    branched(w, 1)
    return w


@pytest.mark.parametrize("status", ["in_progress", "done"])
@pytest.mark.parametrize("keys", [own_keys, lambda w, n: []], ids=["holding-its-keys", "holding-no-key"])
def test_a_finished_milestone_with_its_own_live_run_is_adopted_and_its_dependent_stacks_on_it(status, keys, monkeypatch):
    w = a_finished_blocker(status)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    a_live_run(w, ADOPTED_RUN, keys(w, 1), m1)
    trace_git(monkeypatch)

    pre, preview = preflight(w), read(w)

    assert (
        [ids(level) for level in pre.levels], pre.levels_payload, pre.adopted, pre.bases, preview.levels_payload,
        traced(),
    ) == (
        [[m1], [m2]], [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}], {m1: ADOPTED_RUN},
        {m1: "main", m2: integrate(w, 1)}, pre.levels_payload, [],
    )


def test_of_two_live_own_runs_of_a_finished_milestone_the_newest_is_adopted():
    w = a_finished_blocker("done")
    m1 = milestone(w, 1)
    a_live_run(w, OTHER_RUN, [], m1)
    a_live_run(w, ADOPTED_RUN, [], m1, started_at=NOW + timedelta(seconds=1))

    pre = preflight(w)

    assert (ids(pre.milestones), pre.adopted) == ([m1, milestone(w, 2)], {m1: ADOPTED_RUN})


def a_story_run(w: Wired) -> None:
    a_live_run(w, ADOPTED_RUN, [card_claim(w.ids["Story 1"])], milestone(w, 1), w.ids["Story 1"])


def an_ended_run(w: Wired) -> None:
    a_run_written(w, ADOPTED_RUN, milestone(w, 1))


def a_stale_run(w: Wired) -> None:
    """`ADOPTED_RUN` holds the keys of `Milestone 1` as its run, under a lease that stopped heartbeating long enough ago
    to be live no more."""
    a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1))
    w.fakes.clock.advance(PAST_STALE)


def a_run_written(w: Wired, run_id: str, milestone_id: str) -> None:
    """`run_id` recorded as a run of the milestone `milestone_id` under a lease released right after."""
    records = w.app.ports.runs.records
    with records.hold(run_id, ()):
        records.record_run(Run(
            id=run_id, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix="p", status="done",
            started_at=NOW, milestone_id=milestone_id,
        ))


@pytest.mark.parametrize("status, given", [
    pytest.param("done", lambda w: None, id="done-with-no-run"),
    pytest.param("done", a_story_run, id="done-with-a-live-story-run"),
    pytest.param("in_progress", lambda w: None, id="every-card-done-with-no-run"),
    pytest.param("merged", lambda w: a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1)), id="merged-live"),
    pytest.param("canceled", lambda w: a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1)), id="canceled-live"),
    pytest.param("archived", lambda w: a_live_run(w, ADOPTED_RUN, own_keys(w, 1), milestone(w, 1)), id="archived-live"),
])
def test_a_finished_milestone_without_its_own_live_run_or_landed_stays_closed(status, given):
    w = a_finished_blocker(status)
    given(w)
    m2 = milestone(w, 2)
    base = "main" if status in ("merged", "canceled", "archived") else integrate(w, 1)

    pre = preflight(w)

    assert (pre.levels_payload, pre.adopted, pre.bases) == ([{"level": 0, "milestones": [m2]}], {}, {m2: base})


@pytest.mark.parametrize("status, given, refuses", [
    pytest.param("done", a_stale_run, True, id="done-with-a-run-whose-lease-went-stale"),
    pytest.param("merged", a_stale_run, False, id="merged-with-a-run-whose-lease-went-stale"),
    pytest.param("done", an_ended_run, False, id="done-with-a-run-that-recorded-its-end"),
])
def test_a_finished_milestone_whose_run_recorded_no_end_stays_closed_and_is_no_base(status, given, refuses):
    w = a_finished_blocker(status)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    empty = BoardPreflight(REPO, "main", 2, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])
    given(w)

    again = reread(w, empty)

    levels = [] if refuses else [{"level": 0, "milestones": [m2]}]
    assert (again.plan.levels_payload, again.plan.adopted) == (levels, {})
    if not refuses:
        assert (preflight(w), again.set_aside, again.plan.bases) == (
            again.plan, {}, {m2: "main" if status == "merged" else integrate(w, 1)},
        )
        return
    text = (
        f"milestone {m2} is blocked by milestone {m1}, whose run {ADOPTED_RUN} recorded no end and is not live:"
        f" `unlit resume {ADOPTED_RUN}`, or mark {m1} merged if its work has landed"
    )
    errors = [str(refused(w, MilestoneBlockersError, call, clock_reads=LIVE_READ)) for call in (preflight, read)]
    assert (errors, again.set_aside) == ([text] * 2, {m2: f"MilestoneBlockersError: {text}"})


def test_a_reread_adopts_a_finished_milestone_whose_own_run_went_live_and_drops_it_once_that_run_ended(monkeypatch):
    w = a_finished_blocker("done")
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pre = preflight(w)
    records = w.app.ports.runs.records
    with records.hold(ADOPTED_RUN, own_keys(w, 1)):
        records.record_run(Run(
            id=ADOPTED_RUN, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix="p",
            status="started", started_at=NOW, milestone_id=m1,
        ))
        trace_git(monkeypatch)
        live = reread(w, pre)
        looked_up = traced()
    ended = reread(w, live.plan, started={m1})

    assert (
        pre.levels_payload, live.plan.levels_payload, live.plan.adopted, live.plan.bases, looked_up,
        ended.plan.levels_payload,
    ) == (
        [{"level": 0, "milestones": [m2]}], [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}],
        {m1: ADOPTED_RUN}, {m1: "main", m2: integrate(w, 1)}, [], [{"level": 0, "milestones": [m2]}],
    )


def test_a_reread_adopts_a_finished_milestone_through_its_own_live_run_holding_none_of_its_keys(monkeypatch):
    w = a_finished_blocker("done")
    m1, m2 = milestone(w, 1), milestone(w, 2)
    pre = preflight(w)
    a_live_run(w, ADOPTED_RUN, [], m1)
    trace_git(monkeypatch)

    again = reread(w, pre)

    assert ([ids(level) for level in again.plan.levels], again.plan.adopted, again.set_aside, traced()) == (
        [[m1], [m2]], {m1: ADOPTED_RUN}, {}, [],
    )


def test_a_reread_keeps_the_adopted_run_of_a_started_milestone():
    w = two_independent()
    m1 = milestone(w, 1)
    pre = replace(preflight(w), adopted={m1: ADOPTED_RUN})

    kept, judged = reread(w, pre, started={m1}), reread(w, pre)

    assert (kept.plan.adopted, judged.plan.adopted) == ({m1: ADOPTED_RUN}, {})


def test_a_reread_writes_nothing(monkeypatch):
    w = a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]))
    branched(w, 1)
    pre = preflight(w)
    m3 = added(w, a_milestone(3))["Milestone 3"]
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    again = reread(w, pre)

    assert (strays(), traced(), m3 in ids(again.plan.milestones)) == ([], [lookup(integrate(w, 1))], True)
    assert (w.fakes.clock.reads, trail(w)) == (reads + LIVE_READ + STORE_READS, before)


@pytest.mark.parametrize("shape", ["deep card", "unchained"], ids=["deep-card", "subtask-cycle"])
def test_a_misshapen_new_milestone_is_set_aside_and_the_others_join(shape):
    w = two_independent()
    pre = preflight(w)
    w = replace(w, ids={**w.ids, **added(w, a_misshapen_milestone(3, shape))})
    if shape == "unchained":
        blocked_into_a_cycle(w, "Story 3 subtask 1", "Story 3 subtask 2")
        blocked_into_a_cycle(w, "Story 3 subtask 2", "Story 3 subtask 1")
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))

    again = reread(w, pre)

    if shape == "deep card":
        assert again.set_aside == {m3: "CardShapeError: " + named(shape_refusal(3, deep_card(3)), w)}
    else:
        assert (list(again.set_aside), again.set_aside[m3].startswith("CensusOrderError: ")) == ([m3], True)
    assert (ids(again.plan.milestones), again.plan.levels_payload, list(again.plan.bases), again.plan.adopted) == (
        [m1, m2], [{"level": 0, "milestones": [m1, m2]}], [m1, m2], {},
    )


def test_a_milestone_with_an_open_outside_blocker_is_set_aside_alone():
    w = two_independent()
    pre = preflight(w)
    story = CardSeed("Story 3", parent="Milestone 3", blocked_by=["Story 1"])
    m3 = added(w, [CardSeed("Milestone 3"), story, CardSeed("Story 3 subtask 1", parent="Story 3")])["Milestone 3"]

    again = reread(w, pre)

    reason, tail = again.set_aside[m3], "— they are in another milestone; run them first"
    assert (list(again.set_aside), reason.startswith("StoryBlockedError: "), reason.endswith(tail), ids(again.plan.milestones)) == (
        [m3], True, True, [milestone(w, 1), milestone(w, 2)],
    )


@pytest.mark.parametrize("row", ["shared-with-a-started-one", "shared-with-an-earlier-new-one", "blank", "derivation-raises"])
def test_a_new_milestone_whose_prefix_clashes_with_a_started_one_is_set_aside(row):
    w = a_chain()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    m3 = added(w, a_milestone(3))["Milestone 3"]
    first, second = pre.prefixes[m1], pre.prefixes[m2]
    given, expected = {
        "shared-with-a-started-one": (second, f"ValueError: milestones {m2} and {m3} share the branch prefix {second!r}"),
        "shared-with-an-earlier-new-one": (first, f"ValueError: milestones {m1} and {m3} share the branch prefix {first!r}"),
        "blank": ("", f"ValueError: milestone {m3} has no branch prefix (got '')"),
        "derivation-raises": (LookupError(NO_PREFIX), f"LookupError: {NO_PREFIX}"),
    }[row]
    started = set() if row == "shared-with-an-earlier-new-one" else {m2}
    asked: list[str] = []

    def prefix_of(card: CardNode) -> str:
        asked.append(card.id)
        if card.id == m3 and isinstance(given, Exception):
            raise given
        return given if card.id == m3 else a_board_prefix(card)

    again = reread(w, pre, started=started, branch_prefix_of=prefix_of)

    assert (again.set_aside, ids(again.plan.milestones), m3 in again.plan.prefixes, m3 in again.plan.bases, asked) == (
        {m3: expected}, [m1, m2], False, False, [m1, m3] if started else [m1, m3, m2],
    )
    assert (again.plan.prefixes[m2], again.plan.bases[m2]) == (pre.prefixes[m2], pre.bases[m2])


def test_a_milestone_with_two_blockers_to_stack_on_is_set_aside_alone():
    w = two_independent()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    m3 = added(w, a_milestone(3, ["Milestone 1", "Milestone 2"]))["Milestone 3"]

    again = reread(w, pre)

    assert (again.set_aside, ids(again.plan.milestones), list(again.plan.bases)) == (
        {m3: f"MilestoneBlockersError: milestone {m3} is blocked by 2 milestones that are not landed ({m1}, {m2});"
             " a milestone stacks on at most one: chain them (A <- B <- C)"},
        [m1, m2], [m1, m2],
    )


@pytest.mark.parametrize("milestone_of, story", [
    pytest.param(None, None, id="a-card-run"),
    pytest.param(1, "Story 1", id="a-story-run"),
    pytest.param(2, None, id="another-milestones-run"),
])
def test_a_foreign_claim_sets_its_milestone_aside_and_the_others_join(milestone_of, story):
    w = two_independent()
    pre = preflight(w)
    m1, m2 = milestone(w, 1), milestone(w, 2)
    key = card_claim(w.ids["Story 1"])
    a_live_run(w, OTHER_RUN, [key], milestone_of and milestone(w, milestone_of), story and w.ids[story])
    if milestone_of != 2:
        a_live_run(w, ADOPTED_RUN, own_keys(w, 2), m2)

    again = reread(w, pre)

    holder = ClaimHolder(key=key, run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert (again.set_aside, ids(again.plan.milestones), again.plan.adopted) == (
        {m1: f"ClaimedError: {ClaimedError(holder, NOW)}"}, [m2], {} if milestone_of == 2 else {m2: ADOPTED_RUN},
    )
    with pytest.raises(ClaimedError):
        preflight(w)


def test_a_dependent_of_a_milestone_set_aside_keeps_its_edge():
    w = a_chain()
    pre = preflight(w)
    added(w, [CardSeed("Story 1 deep card", parent="Story 1 subtask 1")])
    m1, m2 = milestone(w, 1), milestone(w, 2)

    again = reread(w, pre)

    assert (list(again.set_aside), again.set_aside[m1].startswith("CardShapeError: ")) == ([m1], True)
    assert (
        ids(again.plan.milestones), again.plan.milestones[0].blocked_by, again.plan.bases, again.plan.levels_payload,
        again.plan.prefixes[m1],
    ) == ([m2], [m1], {m2: integrate(w, 1)}, [{"level": 0, "milestones": [m2]}], pre.prefixes[m1])


def test_a_cycle_between_milestones_still_raises():
    w = two_independent()
    pre = preflight(w)
    blocked_into_a_cycle(w, "Milestone 1", "Milestone 2")
    blocked_into_a_cycle(w, "Milestone 2", "Milestone 1")

    refused(w, DependencyCycleError, lambda w: reread(w, pre))


def test_an_unreadable_board_still_raises():
    w = wired(now=NOW)
    pre = BoardPreflight(REPO, "main", 1, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])

    assert str(refused(w, BoardError, lambda w: reread(w, pre))) == NO_BOARD


def test_a_dependent_of_a_milestone_set_aside_for_its_prefix_is_set_aside_and_no_claim_is_asked():
    w = a_board(a_milestone(1), a_milestone(2, ["Milestone 1"]), a_milestone(3))
    pre = preflight(w)
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    every_card_held(w)
    reads = w.fakes.clock.reads

    again = reread(w, pre, started={m3}, branch_prefix_of=lambda card: "" if card.id == m1 else a_board_prefix(card))

    assert (list(again.set_aside.items()), ids(again.plan.milestones), list(again.plan.bases), w.fakes.clock.reads) == (
        [
            (m1, f"ValueError: milestone {m1} has no branch prefix (got '')"),
            (m2, f"ValueError: milestone {m2}'s blocker {m1} has no branch prefix (got None)"),
        ],
        [m3], [m3], reads,
    )


def test_a_closed_blocker_root_without_a_prefix_sets_aside_only_the_dependents_that_need_it():
    w = a_board(
        a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3, status="merged"), a_milestone(4, ["Milestone 3"]),
    )
    pre = preflight(w)
    m1, m2, m3, m4 = (milestone(w, n) for n in (1, 2, 3, 4))
    asked: list[str] = []

    def prefix_of(card: CardNode) -> str:
        asked.append(card.id)
        if card.id in (m1, m3):
            raise LookupError(NO_PREFIX)
        return a_board_prefix(card)

    again = reread(w, pre, branch_prefix_of=prefix_of)

    assert (again.set_aside, ids(again.plan.milestones), again.plan.bases, list(again.plan.prefixes), asked) == (
        {m2: f"ValueError: milestone {m2}'s blocker {m1} has no branch prefix (got None)"}, [m4], {m4: "main"}, [m2, m4],
        [m2, m4, m1, m3],
    )


def an_own_run(w: Wired, n: int, prefix: str, status: str = "done", minutes: int = 0) -> str:
    """The id of a run of `Milestone <n>` itself that recorded `prefix`, started `minutes` after `NOW`, ended `status`
    and gave its lease back."""
    run_id = f"20260930T08{minutes:02d}00Z-{n:08x}"
    records = w.app.ports.runs.records
    with records.hold(run_id, ()):
        records.record_run(Run(
            id=run_id, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=prefix, status=status,
            started_at=NOW + timedelta(minutes=minutes), milestone_id=milestone(w, n),
        ))
    return run_id


def gone(w: Wired, n: int, blocker: int, prefix: str) -> str:
    """The refusal of `Milestone <n>` for its built blocker `Milestone <blocker>`, whose branch under `prefix` is gone."""
    first = milestone(w, blocker)
    return (
        f"milestone {milestone(w, n)} is blocked by milestone {first}, which was built and is not marked merged, and its"
        f" branch {prefix}-integrate does not exist: mark {first} merged if its work has landed, or, when the branches of"
        f" its cards still exist, join them again with `unlit run --milestone {first} --branch-prefix {prefix}`"
    )


@pytest.mark.parametrize("status", ["in_progress", "done"])
@pytest.mark.parametrize("ended", ["escalated", "stopped", "canceled"])
def test_a_finished_milestone_whose_last_run_failed_is_planned_again_under_the_prefix_of_that_run(status, ended):
    w = a_board(a_milestone(1, status=status), a_milestone(2, ["Milestone 1"]))
    m1, m2 = milestone(w, 1), milestone(w, 2)
    an_own_run(w, 1, "mine", ended)

    pre, preview, again = preflight(w), read(w), reread(w, preflight(w)).plan

    assert (pre.levels_payload, pre.prefixes, pre.bases, pre.adopted) == (
        [{"level": 0, "milestones": [m1]}, {"level": 1, "milestones": [m2]}],
        {m1: "mine", m2: f"p{m2[:8]}"}, {m1: "main", m2: "mine-integrate"}, {},
    )
    assert (preview, again) == (pre, pre)


@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_landed_milestone_whose_last_run_failed_stays_closed(status):
    w = a_board(a_milestone(1, status=status), a_milestone(2, ["Milestone 1"]), a_milestone(3, status="done"))
    m2 = milestone(w, 2)
    an_own_run(w, 1, "mine", "escalated")

    pre = preflight(w)

    assert (ids(pre.milestones), pre.bases) == ([m2], {m2: "main"})


def test_a_board_under_another_prefix_still_stacks_on_the_branch_its_blocker_was_built_on():
    w = a_done_blocker_root()
    m2 = milestone(w, 2)
    an_own_run(w, 1, a_prefix := f"p{milestone(w, 1)[:8]}")
    branched(w, 1)

    pre = preflight(w, branch_prefix_of=lambda card: f"other-{a_board_prefix(card)}")

    assert (pre.prefixes, pre.bases) == ({m2: f"other-p{m2[:8]}", milestone(w, 1): a_prefix}, {m2: f"{a_prefix}-integrate"})


def test_a_built_blocker_whose_branch_is_gone_refuses_the_launch_and_the_preview():
    w = a_done_blocker_root()
    an_own_run(w, 1, "mine")

    errors = [refused(w, MilestoneBlockersError, call, clock_reads=LIVE_READ) for call in (preflight, read)]

    assert [str(error) for error in errors] == [gone(w, 2, 1, "mine")] * 2


def test_a_branch_an_older_run_left_is_not_taken_for_the_branch_of_the_newest_run():
    w = a_done_blocker_root()
    an_own_run(w, 1, f"p{milestone(w, 1)[:8]}", "escalated")
    an_own_run(w, 1, "mine", minutes=1)
    branched(w, 1)

    assert str(refused(w, MilestoneBlockersError, clock_reads=LIVE_READ)) == gone(w, 2, 1, "mine")


def test_a_reread_sets_aside_only_the_dependent_of_a_built_blocker_whose_branch_is_gone():
    w = a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3))
    an_own_run(w, 1, "mine")
    git(REPO, "branch", "mine-integrate", "main")
    pre = preflight(w)
    git(REPO, "branch", "-D", "mine-integrate")

    again = reread(w, pre)

    marked(w, "Milestone 1", "merged")
    landed = reread(w, again.plan)
    m2, m3 = milestone(w, 2), milestone(w, 3)
    assert (pre.bases[m2], again.set_aside, ids(again.plan.milestones)) == (
        "mine-integrate", {m2: f"MilestoneBlockersError: {gone(w, 2, 1, 'mine')}"}, [m3],
    )
    assert (landed.set_aside, landed.plan.bases) == ({}, {m2: "main", m3: "main"})


def test_two_waited_for_blockers_that_ran_under_one_prefix_clash_with_no_other_milestone():
    w = a_board(
        a_milestone(1, status="done"), a_milestone(2, status="done"), a_milestone(3, ["Milestone 1"]),
        a_milestone(4, ["Milestone 2"]),
    )
    m1, m2, m3, m4 = (milestone(w, n) for n in (1, 2, 3, 4))
    runs = {m1: an_own_run(w, 1, "mine"), m2: an_own_run(w, 2, "mine", minutes=1)}
    git(REPO, "branch", "mine-integrate", "main")
    pre = replace(preflight(w), adopted=runs)

    first = reread(w, pre, started={m1, m2})
    second = reread(w, first.plan, started={m1, m2})

    assert [(each.set_aside, each.plan.bases, each.plan.adopted) for each in (first, second)] == [
        ({}, {m3: "mine-integrate", m4: "mine-integrate"}, runs),
    ] * 2


@pytest.mark.parametrize("branch", [True, False], ids=["with-its-branch", "without-its-branch"])
def test_a_blocker_whose_run_recorded_no_end_refuses_the_launch_and_is_set_aside_at_a_reread(branch):
    w = a_board(a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3))
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    before = BoardPreflight(REPO, "main", 2, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])
    run_id = an_own_run(w, 1, "mine", "started")
    if branch:
        git(REPO, "branch", "mine-integrate", "main")
    text = (
        f"milestone {m2} is blocked by milestone {m1}, whose run {run_id} recorded no end and is not live:"
        f" `unlit resume {run_id}`, or mark {m1} merged if its work has landed"
    )

    errors = [str(refused(w, MilestoneBlockersError, call, clock_reads=LIVE_READ)) for call in (preflight, read)]
    again = reread(w, before)
    marked(w, "Milestone 1", "merged")

    assert (errors, again.set_aside, ids(again.plan.milestones), preflight(w).bases) == (
        [text] * 2, {m2: f"MilestoneBlockersError: {text}"}, [m3], {m2: "main", m3: "main"},
    )


def test_a_failed_milestone_is_run_again_only_when_an_open_one_waits_for_it_through_failed_ones():
    w = a_board(
        a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"], status="done"), a_milestone(3, ["Milestone 2"]),
        a_milestone(4, status="done"), a_milestone(5, ["Milestone 4"], status="done"),
    )
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    for n in (1, 2, 4, 5):
        an_own_run(w, n, f"own{n}", "escalated")

    pre, preview, again = preflight(w), read(w), reread(w, preflight(w)).plan

    assert ([ids(level) for level in pre.levels], pre.bases, preview, again) == (
        [[m1], [m2], [m3]], {m1: "main", m2: "own1-integrate", m3: "own2-integrate"}, pre, pre,
    )


@pytest.mark.parametrize("ended, once_finished", [("escalated", [1, 3, 2]), ("done", [2, 3])])
def test_a_blocker_done_over_open_cards_is_not_built_and_refuses_its_dependent(ended, once_finished):
    w = a_board(
        [CardSeed("Milestone 1", status="done"), *a_milestone(1)[1:]], a_milestone(2, ["Milestone 1"]), a_milestone(3),
    )
    m1, m2, m3 = (milestone(w, n) for n in (1, 2, 3))
    before = BoardPreflight(REPO, "main", 2, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])
    run_id = an_own_run(w, 1, "mine", ended)
    git(REPO, "branch", "mine-integrate", "main")
    text = (
        f"milestone {m2} is blocked by milestone {m1}, which is done over open cards ({w.ids['Story 1']},"
        f" {w.ids['Story 1 subtask 1']}) while its last run {run_id} ended {ended}: build them with"
        f" `unlit run --milestone {m1} --branch-prefix mine`, or cancel them, or mark {m1} merged if its work has landed"
    )

    errors = [str(refused(w, MilestoneBlockersError, call, clock_reads=LIVE_READ)) for call in (preflight, read)]
    again = reread(w, before)
    for title in ("Story 1 subtask 1", "Story 1"):
        marked(w, title, "done")

    assert (errors, again.set_aside, ids(again.plan.milestones), ids(preflight(w).milestones)) == (
        [text] * 2, {m2: f"MilestoneBlockersError: {text}"}, [m3], [milestone(w, n) for n in once_finished],
    )


@pytest.mark.parametrize("ended, over", [
    pytest.param("escalated", None, id="failed-over-open-cards"),
    pytest.param("done", None, id="done-over-open-cards"),
    pytest.param("started", "done", id="recorded-no-end"),
    pytest.param("done", "done", id="done-with-its-branch-gone"),
])
def test_a_blocker_no_open_milestone_needs_refuses_nothing(ended, over):
    first = [CardSeed("Milestone 1", status="done"), *(replace(seed, status=over) for seed in a_milestone(1)[1:])]
    w = a_board(first, a_milestone(2, ["Milestone 1"]), a_milestone(3, ["Milestone 1"], status="done"), a_milestone(4))
    m2, m4 = milestone(w, 2), milestone(w, 4)
    an_own_run(w, 1, "mine", ended)
    a_live_run(w, ADOPTED_RUN, own_keys(w, 2), m2)

    pre = preflight(w)
    again = reread(w, BoardPreflight(REPO, "main", 2, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[]))

    assert (ids(pre.milestones), pre.adopted, pre.bases[m4]) == ([m2, m4], {m2: ADOPTED_RUN}, "main")
    assert (again.set_aside, ids(again.plan.milestones), again.plan.adopted) == ({}, [m2, m4], {m2: ADOPTED_RUN})


def listing(prefix: str) -> list[str]:
    """The arguments of the `git` that lists the branches a reading of the builds under `prefix` starts from."""
    return [
        "-C", str(REPO), "for-each-ref", "--sort=-committerdate", "--format=%(objectname) %(refname)", f"refs/heads/{prefix}/",
        f"refs/unlit/stale/{prefix}/", f"refs/heads/{prefix}-integrate", f"refs/heads/{prefix}-integrate-*", "refs/heads/main",
        "refs/remotes/origin/main",
    ]


def test_a_built_blocker_two_milestones_need_is_listed_once_and_one_nothing_needs_never(monkeypatch):
    w = a_board(
        a_milestone(1, status="done"), a_milestone(2, ["Milestone 1"]), a_milestone(3, ["Milestone 1"]),
        a_milestone(4, status="done"),
    )
    m2, m3 = milestone(w, 2), milestone(w, 3)
    for n in (1, 4):
        an_own_run(w, n, f"own{n}")
        git(REPO, "branch", f"own{n}-integrate", "main")
    empty = BoardPreflight(REPO, "main", 2, levels=[], milestones=[], prefixes={}, bases={}, levels_payload=[])
    trace_git(monkeypatch)

    pre = preflight(w)
    at_launch = traced()
    again = reread(w, empty)

    assert (pre.bases, again.plan.bases, again.set_aside) == (
        {m2: "own1-integrate", m3: "own1-integrate"}, {m2: "own1-integrate", m3: "own1-integrate"}, {},
    )
    assert (at_launch.count(listing("own1")), traced().count(listing("own1")), listing("own4") in traced()) == (1, 2, False)


def test_a_git_that_cannot_list_the_branches_refuses_the_dependent_of_a_built_blocker():
    w = a_done_blocker_root()
    m1, m2 = milestone(w, 1), milestone(w, 2)
    an_own_run(w, 1, "mine")
    git(REPO, "branch", "mine-integrate", "main")
    (REPO / ".git/refs/heads/mine-integrate").write_text("1" * 40 + "\n", encoding="utf-8")

    with pytest.raises(MilestoneBlockersError) as caught:
        preflight(w)

    assert str(caught.value) == (
        f"milestone {m2} is blocked by milestone {m1}, and git could not list the branches mine-integrate does not hold: run"
        f" the board again once git answers, or mark {m1} merged if its work has landed"
    )
