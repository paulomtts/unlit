# RC.66 tests(runs): board_preflight_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_board_preflight_service.py` runs the real code over `wired(...)`,
all 54 of its ids kept.

**Architecture:** `Wired.board_preflights()` already builds the `BoardPreflightService` as `bootstrap/` does, so
`wired.py` is not changed. The file's own rig over `FakeRunsBoard`, `FakeRunRecords` and `FakeWorkflowSteps` goes: cards
are seeded on the real board, a claim is a live lease in the real store, a branch is a real git branch, a failing lookup
is a repository whose `.git` is gone, a board that is down is a board never made. What the fakes' journals said is read
from the store, the board, the repository's refs, the `FakeClock`, and git's own trace (`GIT_TRACE2_EVENT`).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`0be0cef1`, quoted below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

---

## The card (the spec of this plan)

Card RC.66, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 66.

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_board_preflight_service.py` (599 lines).

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason with an expectation flipped; (5) move the assertions off own-code fakes;
(6) inject failures at the edge or as a real condition, else drop the case by name; (7) delete what nothing names;
(8) check times, ids and `tests/architecture`; (9) gates and commit.

**Out of scope:** the other Story G batches; other modules' tests; `tests/fakes/edges.py`,
`tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`,
`tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. A refusal that passes because an earlier real refusal has the same type (`ValueError`, `WorkflowStepError`): each such
   test also checks the text, and every ordering test sets up the later refusal for real (every card claimed by a live
   run, `.git` gone). Pinned by `test_each_board_problem_is_refused_before_the_claim_check` and
   `test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim`.
2. The claims of `every_card_held` not being live, so "before the claim check" proves nothing: Step 4 removes the earlier
   problem and sees `ClaimedError`. Pinned by `test_a_misshapen_open_milestone_is_refused_before_the_claim_check` and
   `test_a_board_with_nothing_open_skips_the_claim_check`.
3. A lookup done twice, or for a landed blocker, gives the same answer and goes unseen: git's own trace counts them.
   Pinned by `test_a_branch_two_milestones_need_is_looked_up_once` and `test_a_landed_blocker_is_never_looked_up`.
4. A preflight that writes to the store, the board, the refs, or starts an agent or a command: `trail(w)` is compared
   before and after, in `refused(...)` and in `test_a_preflight_writes_nothing_and_starts_nothing`.
5. A board listed in another order than its dependencies, or a blocker that is not a milestone. Pinned by
   `test_a_chain_listed_backwards_stacks_each_on_the_one_before` and `test_a_blocker_that_is_a_story_card_is_ignored`.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `rig.seed(...)`, `seed_misshapen_board_milestone` on `FakeRunsBoard` | `CardSeed`s through the real CLI; an edge to a later card, or one that closes a cycle, through `blocked_into_a_cycle` |
| `rig.branch(n)` | `git branch <prefix>-integrate main` in `REPO` |
| `rig.branch(n, WorkflowStepError(...))` | `without_git()`: `REPO/.git` moved aside |
| `rig.records.claims` / `hold_every_card()` | `held(w, ...)`: `records.hold(...)` then `hand_off`, a live lease of this process |
| `rig.board.down = True` | `wired(now=NOW)` with no cards: no board was made |
| `rig.lookups()`, `rig.steps.journal` | `traced()`: the argv of every `git` started, from git's trace |
| `records.journal`, `board.writes` empty | `trail(w)` the same before and after |
| `board.calls == []` | the board is one never made: a read would be `BoardError`, which the test shows by making it |
| `board.call_dirs == [ROOT]` | the preflight answers the cards of `REPO`'s board; the test process runs outside any board |
| `clock.reads` 0 or 1 | the same `FakeClock`, plus `STORE_READS`: the real store reads it once to judge leases |
| `caught.value is failure` (lookup) | the text equals what the same `ref_exists` raises when called directly |

Not observable over real code: that the board is read exactly once. Every other fact is still asserted.

## File structure

- Modify (rewrite whole): `tests/modules/runs/application/services/test_board_preflight_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (the notes of ten rows that name the fakes; no test is renamed)

---

### Task 1: The board preflight tests run the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_board_preflight_service.py` (all)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:647-678`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., now=..., uuids=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `events(w)`, `git(repository, *args) -> str`,
  `blocked_into_a_cycle(w, title, blocker)`, `Wired.board_preflights()`, `.ids`, `.statuses()`, `.posts()`, `.agent`,
  `.fakes`, `.app.ports.runs`; from `tests/fakes/edges.py`: `REPO`, `SANDBOX`, `HERE`; `a_board_prefix(card)` from
  `tests/modules/runs/builders.py`.
- Produces: nothing another task uses.

- [ ] **Step 1: Keep temporary files in RAM, and record the ids**

The sandbox follows `TMPDIR`. When that is on disk each SQLite commit waits for the disk: this file takes about 24 s in
place of 5 to 7 s, and the whole suite passes 10 minutes in place of about 5. In every shell call that runs pytest, set it
to a folder on a `tmpfs` first:

```bash
mkdir -p /tmp/rc66-tmp && export TMPDIR=/tmp/rc66-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_board_preflight_service.py | grep :: > /tmp/rc66-before.txt
wc -l < /tmp/rc66-before.txt
```

Expected: `54`.

- [ ] **Step 2: Check what the file may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: `integration tier`; it may import its module's services, logic, domain and ports, and `tests/fakes/`.

- [ ] **Step 3: Replace the whole file**

Write `tests/modules/runs/application/services/test_board_preflight_service.py` with exactly:

```python
import json
import os
from collections.abc import Callable, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import HERE, REPO, SANDBOX
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    blocked_into_a_cycle,
    events,
    git,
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
    WorkflowStepError,
)
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
NO_PREFIX = "no prefix can be derived from this title"
TRACE = SANDBOX / "git-trace.json"
STORE_READS = 1
"""How often the real store reads the clock to judge the leases of one claim check."""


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


def arguments(**overrides: object) -> dict[str, Any]:
    return {
        "root": REPO, "base_branch": "main", "branch_prefix_of": a_board_prefix, "max_concurrent": 2, **overrides,
    }


def preflight(w: Wired, **overrides: object) -> BoardPreflight:
    return w.board_preflights().preflight(**arguments(**overrides))


def read(w: Wired, **overrides: object) -> BoardPreflight:
    return w.board_preflights().read(**arguments(**overrides))


def trail(w: Wired) -> tuple[object, ...]:
    """What a preflight could have left: the store's events, each card's status and comments, the repository's refs,
    the agents launched and the commands run."""
    return (
        events(w), w.statuses(), w.posts(), git(REPO, "for-each-ref") if (REPO / ".git").exists() else None,
        list(w.agent.launches), list(w.fakes.commands.calls),
    )


def refused(
    w: Wired, error: type[BaseException], call: Callable[..., BoardPreflight] = preflight, **overrides: object,
) -> BaseException:
    """The `error` that `call` raises, having left the trail as it was and the clock unread."""
    before, reads = trail(w), w.fakes.clock.reads
    with pytest.raises(error) as caught:
        call(w, **overrides)
    assert (w.fakes.clock.reads, trail(w)) == (reads, before)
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
        f'subtask "Story {n} subtask 2" (<Story {n} subtask 2>) of story "Story {n}" (<Story {n}>) '
        f'is not blocked by "Story {n} subtask 1" (<Story {n} subtask 1>), the subtask before it'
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
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS, before)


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


@pytest.mark.parametrize("make, overrides, error, match", [
    pytest.param(a_cycle, {}, DependencyCycleError, "dependency cycle among milestones", id="a cycle"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "same"}, ValueError, "share the branch prefix 'same'",
                 id="a shared prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: ""}, ValueError, "has no branch prefix",
                 id="an empty prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "   "}, ValueError, "has no branch prefix",
                 id="a blank prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: None}, ValueError, "has no branch prefix",
                 id="no prefix"),
    pytest.param(a_done_blocker_root,
                 {"branch_prefix_of": lambda card: "" if card.title == "Milestone 1" else a_board_prefix(card)},
                 ValueError, "milestone <Milestone 1> has no branch prefix", id="an empty prefix for a done blocker root"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", id="two open blockers"),
    pytest.param(an_open_and_an_unlanded_blocker, {}, MilestoneBlockersError, "mark <Milestone 4> merged",
                 id="an open and an unlanded blocker with its branch"),
])
def test_each_board_problem_is_refused_before_the_claim_check(make, overrides, error, match):
    w = make()
    every_card_held(w)

    assert named(match, w) in str(refused(w, error, **overrides))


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


def test_a_finished_misshapen_milestone_is_not_judged():
    w = a_board(a_milestone(1), a_misshapen_milestone(7, "unchained", status="done"))
    before, reads = trail(w), w.fakes.clock.reads

    pre = preflight(w)

    assert (ids(pre.milestones), w.fakes.clock.reads, trail(w)) == (
        [milestone(w, 1)], reads + STORE_READS, before,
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


def test_a_live_claim_is_refused_with_one_clock_read():
    w = a_chain()
    key = branch_claim(integrate(w, 2))
    held(w, key)
    w.fakes.clock.advance(12)
    before, reads = trail(w), w.fakes.clock.reads

    with pytest.raises(ClaimedError) as caught:
        preflight(w)

    holder = ClaimHolder(key=key, run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW)
    assert (caught.value.key, caught.value.run_id, str(caught.value), w.fakes.clock.reads - reads, trail(w)) == (
        key, OTHER_RUN, str(ClaimedError(holder, NOW + timedelta(seconds=12))), STORE_READS + 1, before,
    )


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

    error = refused(w, WorkflowStepError)

    assert (str(error), "not a git repository" in str(error), traced()) == (
        str(lookup_failure.value), True, [lookup(integrate(w, 1))],
    )


def test_a_later_milestones_failing_lookup_wins_over_an_earlier_milestones_two_blockers():
    w = a_board(
        a_milestone(1), a_milestone(2), a_milestone(3, ["Milestone 1", "Milestone 2"]),
        a_milestone(4, status="done"), a_milestone(5, ["Milestone 4"]),
    )
    without_git()

    assert "not a git repository" in str(refused(w, WorkflowStepError))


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
    assert (w.fakes.clock.reads, trail(w)) == (reads, before)


def test_a_preflight_writes_nothing_and_starts_nothing(monkeypatch):
    w = a_board(
        a_milestone(1), a_milestone(2, ["Milestone 1"]), a_milestone(3, status="done"), a_milestone(4, ["Milestone 3"]),
    )
    branched(w, 3)
    before, reads = trail(w), w.fakes.clock.reads
    trace_git(monkeypatch)

    pre = preflight(w)

    assert (ids(pre.milestones), traced()) == ([milestone(w, n) for n in (1, 4, 2)], [lookup(integrate(w, 3))])
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS, before)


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

    assert (refused(w, LookupError, branch_prefix_of=prefix_of) is failure, traced()) == (True, [])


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


def test_read_answers_what_preflight_answers_without_the_claim_check():
    w = a_chain()
    expected = preflight(w)
    held(w, card_claim(milestone(w, 1)))
    before, reads = trail(w), w.fakes.clock.reads

    pre = read(w)

    assert (pre, w.fakes.clock.reads, trail(w)) == (expected, reads, before)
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


@pytest.mark.parametrize("make, overrides, error", [
    pytest.param(a_claimed(two_independent), {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(a_claimed(two_independent), {"base_branch": ""}, ValueError, id="blank-base"),
    pytest.param(a_claimed(two_independent), {"root": Path("repo")}, ValueError, id="relative-root"),
    pytest.param(a_board_down, {}, BoardError, id="board-down"),
    pytest.param(a_claimed(a_cycle), {}, DependencyCycleError, id="a-milestone-cycle"),
    pytest.param(a_claimed(two_independent), {"branch_prefix_of": lambda card: "same"}, ValueError, id="a-shared-prefix"),
    pytest.param(a_claimed(two_open_blockers), {}, MilestoneBlockersError, id="two-open-blockers"),
    pytest.param(a_failing_lookup, {}, WorkflowStepError, id="a-failing-lookup"),
    pytest.param(a_claimed(a_misshapen_board), {}, CardShapeError, id="a-misshapen-milestone"),
])
def test_read_refuses_what_preflight_refuses_before_the_claim_check(make, overrides, error):
    w = make()

    refusals = [refused(w, error, call, **overrides) for call in (read, preflight)]

    assert [(type(refusal), str(refusal)) for refusal in refusals] == [(error, str(refusals[0]))] * 2
```

Notes:
- `wired(...)` seeds an edge only to an earlier card, so a blocker listed later is added by `blocked_into_a_cycle`, which
  adds any edge, a cycle or not.
- The store's `live_claim` needs a located repository; `a_board` locates `REPO`, as a board run's caller does.
- `trail(w)` runs a `git` of its own. Read `traced()` before it, as the tests do.

Run: `TMPDIR=/tmp/rc66-tmp timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: `54 passed`, in about 5 to 7 s, no test over 1 s.

- [ ] **Step 4: See the tests fail for the right reason**

Make one change at a time, run the named test with `-k`, read the failure, put the line back:

| Test | Change | The failure shows |
|---|---|---|
| `test_the_preflight_returns_the_state_the_engine_runs_on` | expect `"master"` for `"main"` in `REPO, "main", 2` | the tuples differ |
| `test_bad_arguments_are_refused_before_the_board_is_read` | `refused(w, BoardError, **overrides)` for the first `refused` | the real `ValueError` of each row |
| `test_each_board_problem_is_refused_before_the_claim_check` | `refused(w, ClaimedError, **overrides)` | each row's own error (`DependencyCycleError`, `ValueError`, `MilestoneBlockersError`) |
| `test_a_misshapen_open_milestone_is_refused_before_the_claim_check` | `a_misshapen_milestone` returns `[top, story, subtask]` for a deep card | `ClaimedError`: the claims are live |
| `test_a_subtask_cycle_in_an_open_milestone_is_refused_before_the_claim_check` | drop the edge `subtasks` | `DID NOT RAISE CensusOrderError` |
| `test_a_live_claim_is_refused_with_one_clock_read` | hold `"branch:other"` | `DID NOT RAISE ClaimedError` |
| `test_the_claim_keys_are_asked_in_level_order` | expect `later` | the key of the first level's milestone |
| `test_a_lookup_failure_propagates_unchanged` | drop `without_git()` | `DID NOT RAISE WorkflowStepError` |
| `test_a_later_milestones_failing_lookup_wins_over_an_earlier_milestones_two_blockers` | drop `without_git()` | `MilestoneBlockersError` |
| `test_a_landed_blocker_is_never_looked_up` | seed `status="done"` for `status=status` | the integrate branch as base, and one lookup |
| `test_a_board_with_nothing_open_skips_the_claim_check` | drop `status="done"` | `ClaimedError` |
| `test_a_board_that_is_down_is_refused_leaving_nothing_behind` | `w = two_independent()` | `DID NOT RAISE BoardError` |
| `test_read_answers_what_preflight_answers_without_the_claim_check` | `pre = preflight(w)` for `pre = read(w)` | `ClaimedError` |

Then, for the lookup count and the claim skip, change `unlit/modules/runs/application/services/board_preflight_service.py`
and put it back with `git checkout unlit/`:
- `if pre.milestones:` to `if True:`: only `test_a_board_with_nothing_open_skips_the_claim_check` fails.
- add the line `[self._steps.ref_exists(root, f"refs/heads/{branch}") for branch in lookups]` before
  `bases = milestone_bases(...)`: `test_a_branch_two_milestones_need_is_looked_up_once` fails, with four others.

Rerun the file: `54 passed`. `git status --short` shows no change under `unlit/`.

- [ ] **Step 5: Update the engine test map**

In `docs/project/engine-test-map/test_orchestrate.md` the notes of ten rows name what the fakes did. Apply this patch
(save it as `/tmp/rc66-map.patch`, then `git apply --unidiff-zero /tmp/rc66-map.patch`), or edit the rows by hand to the
`+` text:

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index 44c1b3a5..0e5f3132 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -647 +647 @@ Not built here:
-| `test_run_board_refuses_bad_arguments_before_it_reads_the_board:7669` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; `board_seams` → the fakes, the board unread is `board.board.calls == []`; nothing dispatched is the board run's (Finding 26) |
+| `test_run_board_refuses_bad_arguments_before_it_reads_the_board:7669` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; the board unread is a board never made, whose read would be `BoardError`; nothing dispatched is the board run's (Finding 26) |
@@ -651,2 +651,2 @@ Not built here:
-| `test_run_board_checks_every_open_milestones_claims_once_in_level_order:7722` | reshaped | `BF::test_the_claim_keys_are_asked_in_level_order` | `cli.refuse_claimed` recording its keys → `FakeRunRecords` holders on both milestone cards, the level-order one named; the dispatch is Finding 26 |
-| `test_run_board_starts_no_milestone_when_the_upfront_claim_check_refuses:7745` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a `FakeRunRecords` holder; no milestone started is Finding 26 |
+| `test_run_board_checks_every_open_milestones_claims_once_in_level_order:7722` | reshaped | `BF::test_the_claim_keys_are_asked_in_level_order` | `cli.refuse_claimed` recording its keys → a live lease in the real store on both milestone cards, the level-order one named; the dispatch is Finding 26 |
+| `test_run_board_starts_no_milestone_when_the_upfront_claim_check_refuses:7745` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a live lease in the real store; no milestone started is Finding 26 |
@@ -665,2 +665,2 @@ Not built here:
-| `test_run_board_stacks_on_an_unlanded_done_blockers_integrate_branch_only_when_it_exists:8048` | reshaped | `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present` | `runs.resolve_repo_dir(root)` → the absolute `ROOT` (Finding 24); the lookup is `refs/heads/<branch>`; the dispatch is Finding 26 |
-| `test_run_board_never_asks_git_about_a_landed_blocker:8070` | reshaped | `BF::test_a_landed_blocker_is_never_looked_up` | `board_seams.branches` → the ref scripted present; the dispatch is Finding 26 |
+| `test_run_board_stacks_on_an_unlanded_done_blockers_integrate_branch_only_when_it_exists:8048` | reshaped | `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present` | `runs.resolve_repo_dir(root)` → the absolute `REPO` (Finding 24); the lookup is `refs/heads/<branch>`; the dispatch is Finding 26 |
+| `test_run_board_never_asks_git_about_a_landed_blocker:8070` | reshaped | `BF::test_a_landed_blocker_is_never_looked_up` | `board_seams.branches` → the branch made in the repository, and git's own trace names no lookup; the dispatch is Finding 26 |
@@ -672,2 +672,2 @@ Not built here:
-| `test_preflight_board_returns_the_state_the_engine_runs_on:8186` | reshaped | `BF::test_the_preflight_returns_the_state_the_engine_runs_on` | `runs.resolve_repo_dir(root)` → the absolute `ROOT` (Finding 24); `board_seams.claims` → no holder and the preflight answered |
-| `test_preflight_board_refuses_bad_arguments_before_it_reads_the_board:8217` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; `board.roots` failing the test → `board.board.calls == []` |
+| `test_preflight_board_returns_the_state_the_engine_runs_on:8186` | reshaped | `BF::test_the_preflight_returns_the_state_the_engine_runs_on` | `runs.resolve_repo_dir(root)` → the absolute `REPO` (Finding 24); `board_seams.claims` → no holder and the preflight answered |
+| `test_preflight_board_refuses_bad_arguments_before_it_reads_the_board:8217` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; `board.roots` failing the test → a board never made, whose read would be `BoardError` |
@@ -675,2 +675,2 @@ Not built here:
-| `test_preflight_board_lets_a_claim_conflict_propagate_with_nothing_started:8274` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a `FakeRunRecords` holder; nothing started is nothing written, no refresh and one clock read |
-| `test_preflight_board_lets_a_git_failure_from_the_branch_check_propagate:8291` | reshaped | `BF::test_a_lookup_failure_propagates_unchanged` | `GitError(exit_code=128)` → a scripted `WorkflowStepError`, the same object |
+| `test_preflight_board_lets_a_claim_conflict_propagate_with_nothing_started:8274` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a live lease in the real store; nothing started is nothing written, no refresh and one clock read beside the store's own |
+| `test_preflight_board_lets_a_git_failure_from_the_branch_check_propagate:8291` | reshaped | `BF::test_a_lookup_failure_propagates_unchanged` | `GitError(exit_code=128)` → a repository whose `.git` is gone, the `WorkflowStepError` text the lookup itself gives |
@@ -678 +678 @@ Not built here:
-| `test_preflight_board_never_starts_an_event_loop:8332` | reshaped | `BF::test_a_preflight_writes_nothing_and_starts_nothing` | no event loop to patch: nothing written, no refresh, the clock unread, only lookups in `steps.journal` |
+| `test_preflight_board_never_starts_an_event_loop:8332` | reshaped | `BF::test_a_preflight_writes_nothing_and_starts_nothing` | no event loop to patch: nothing written, no refresh, the clock read by the store's claim check alone, only the lookup in git's own trace |
```

Run: `grep "BF::" docs/project/engine-test-map/test_orchestrate.md | grep -c "FakeRunRecords\|steps.journal\|board.calls"`
Expected: `0`.

- [ ] **Step 6: Check that nothing lost its last user**

```bash
for name in FakeRunsBoard FakeRunRecords FakeWorkflowSteps seed_misshapen_board_milestone seed_misshapen_story shape_problem shape_refusal; do
  echo "$name: $(grep -rlw "$name" tests/modules | grep -v test_board_preflight_service | wc -l)"
done
```

Expected: every count above 1 (`story_rig.py`, `test_lane_service.py`, `test_dry_run_service.py`,
`test_milestone_preflight_service.py` and others still use them). Delete nothing; `LEGACY_RUNS` is unchanged.

- [ ] **Step 7: Check the ids and the architecture tests**

```bash
export TMPDIR=/tmp/rc66-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_board_preflight_service.py | grep :: > /tmp/rc66-after.txt
diff /tmp/rc66-before.txt /tmp/rc66-after.txt && echo same
timeout 300 uv run pytest -q tests/architecture
```

Expected: `same`, and the architecture tests pass (about 40 s).

- [ ] **Step 8: Gates**

The suite takes about 5 minutes, so give the call a 10-minute timeout:

```bash
export TMPDIR=/tmp/rc66-tmp
timeout 590 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: about 16052 passed; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -F - <<'EOF'
tests(runs): board_preflight_service runs the real code

Each test runs BoardPreflightService over the wired program: the cards are on the real board, a claim is a live lease
the real store holds, an integrate branch is a real git branch, a failing lookup is a repository whose .git is gone, and
a board that is down is a board never made. The lookups are counted from git's own trace; that nothing is written is the
store's events, the cards' statuses and comments and the repository's refs, the same before and after. All 54 ids are
kept. No fake or helper loses its last user, so LEGACY_RUNS is unchanged.

The code wins: the board-down text is the real one; the store reads the clock once to judge the leases of a claim check,
so a refused claim reads it once more than that; a failing lookup is compared by its text with the same lookup made
directly, not by identity. Not observable over real code: that the board is read exactly once.

Map: ten notes of test_orchestrate.md say what the tests assert now in place of the fakes.

Time: 54 tests in 5 to 7 s with temporary files in RAM, about 100 to 130 ms each, none over 1 s; about 24 s when TMPDIR
is on disk.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
```

---

## Self-review against the card

- The file over `wired(...)`, ids kept: Steps 3 and 7; none dropped.
- Recipe steps 1 to 9: Steps 1, 2, 3 (wiring, assertions and failures together), 4, 6, 7, 8, 9.
- Map rows: Step 5. Time: Step 3 and the commit body.
- No new fake, no `#` comment in code, no wall clock, no change under `unlit/`.
