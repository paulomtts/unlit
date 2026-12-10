# RC.67 tests(runs): story_preflight_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_story_preflight_service.py` runs the real code over `wired(...)`,
54 of its 56 ids kept and two named under `Dropped:`.

**Architecture:** `Wired.preflights()` already builds the `StoryPreflightService` as `bootstrap/` does, so `wired.py` is
not changed. The file's own rig over `FakeRunsBoard`, `FakeRunRecords` and `FakeWorkflowSteps` goes: cards are seeded on
the real board, a claim is a live lease in the real store, a blocker's tip is a real git branch, a failing lookup is a
repository whose `.git` is gone, a failing refresh is a missing `origin` or a refused git lock, a board that is down is a
board never made. What the fakes' journals said is read from the store, the board, the repository's refs, the
`FakeClock`, and git's own trace (`GIT_TRACE2_EVENT`).

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`0c1e9171`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

---

## The card (the spec of this plan)

Card RC.67, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 67.

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_story_preflight_service.py` (699 lines).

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
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. A refusal that passes because the thing it must come before was never set up: each ordering test sets up the later
   refusal for real. Pinned by `test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind`,
   `test_a_failed_tip_lookup_propagates_leaving_nothing_behind` and
   `test_a_misshapen_story_is_refused_leaving_nothing_behind` (live claims), and Step 4 sees `ClaimedError` when the
   earlier problem is taken away.
2. A blocker "dropped without a lookup" whose branch does not exist would pass with a lookup too: the branch is made, and
   git's own trace names every command. Pinned by `test_a_merged_blocker_is_dropped_without_a_lookup` and
   `test_an_out_of_play_blocker_is_ignored_without_a_lookup`.
3. Blockers in `blocked_by` order instead of census order: the real board gives `blocked_by` by id, so an edge from
   Story 1 to a later story makes the census order differ. Pinned by
   `test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked` and
   `test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base`.
4. A preflight that refreshes git twice or before a refusal, writes, or starts an agent or a command: `trail(w)`, the
   clock and the exact `git` commands are compared in `preflighted(...)` and `refused(...)`.
5. A sibling claim that is not live proves nothing: `test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story`
   also shows the sibling itself refused with `ClaimedError`.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `seed_milestone`, `seed_story`, `seed_misshapen_story` on `FakeRunsBoard` | `CardSeed`s through the real CLI; an edge to a later card, or one that closes a cycle, through `blocked_into_a_cycle` |
| `rig.script_tip(card)` | `branched(w, title)`: `git branch <tip> main` in `REPO` |
| `rig.records.claims = (a_holder(key),)` | `held(w, key)`: `records.hold(...)` then `hand_off`, a live lease of this process |
| `rig.steps.journal`, `rig.lookups()` | `traced()`: the argv of every `git` started on `REPO`, from git's trace; a refresh is `REFRESH` |
| `records.journal == []` | `trail(w)` the same before and after |
| `clock.reads` 0 or 1 | the same `FakeClock`, plus `STORE_READS`: the real store reads it once to judge leases |
| `rig.steps.refreshed = WorkflowStepError(...)` | `origin` is a repository that is not there |
| `rig.steps.refreshed = RepositoryBusyError(...)` | this thread holds another lock of `REPO`, so the harness refuses the git lock at once (a real wait is 600 s) |
| `rig.steps.refs[...] = WorkflowStepError(...)` | `without_git()`: `REPO/.git` moved aside |
| `raised.value is failure` | the text equals what the same step raises when called directly |
| `rig.board.down = True` | `wired(now=NOW)` with no cards: no board was made |
| `board.calls == []` | a board never made: a read would be `BoardError`, which the test shows by making it |
| status `started` (row id kept) | `in_progress`, the board's own name for it |

Not observable over real code: that the board is read exactly twice. Every other fact is still asserted.

Two cases have no way through the real board, and both are already pinned one level down:
- `test_a_blocker_listed_twice_counts_once`: `blocked_by` has the primary key `(card_id, blocks_on_id)`, so a card never
  holds a blocker twice. Moved to `logic/test_story_blockers.py::test_a_blocker_named_twice_gives_its_tip_once`.
- `test_blocker_statuses_are_read_case_insensitively`: `StoredStatus` and the `CHECK` of `cards.status` take lower case
  only. Moved to `logic/test_story_blockers.py::test_only_a_done_blocker_with_subtasks_gives_a_tip[a done blocker in any case gives its last subtask's branch]`
  (`MERGED` is in `logic/test_card_status.py`).

## File structure

- Modify (rewrite whole): `tests/modules/runs/application/services/test_story_preflight_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (17 rows: 15 notes that name the fakes, 2 rows whose test moved)

---

### Task 1: The story preflight tests run the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_story_preflight_service.py` (all)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:699-723`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., now=..., uuids=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `added(w, cards) -> dict[str, str]`, `events(w)`,
  `git(repository, *args) -> str`, `blocked_into_a_cycle(w, title, blocker)`, `Wired.preflights()`, `.ids`,
  `.statuses()`, `.posts()`, `.agent`, `.fakes`, `.app.ports.runs`, `.app.ports.harness.project_locks`; from
  `tests/fakes/edges.py`: `REPO`, `SANDBOX`.
- Produces: nothing another task uses.

- [ ] **Step 1: Keep temporary files in RAM, and record the ids**

The sandbox follows `TMPDIR`; on disk each SQLite commit waits for the disk and the file and the suite get several times
slower. In every shell call that runs pytest, set it to a folder on a `tmpfs` first:

```bash
mkdir -p /tmp/rc67-tmp && export TMPDIR=/tmp/rc67-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_story_preflight_service.py | grep :: > /tmp/rc67-before.txt
wc -l < /tmp/rc67-before.txt
```

Expected: `56`.

- [ ] **Step 2: Check what the file may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_story_preflight_service.py`
Expected: `integration tier`; it may import its module's services, logic, domain and ports, `bootstrap/` and
`tests/fakes/`. It may not import `unlit/modules/harness/`: the lock is reached through `app.ports`.

- [ ] **Step 3: Replace the whole file**

Write `tests/modules/runs/application/services/test_story_preflight_service.py` with exactly:

```python
import json
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    added,
    blocked_into_a_cycle,
    events,
    git,
    wired,
)
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim, story_claims
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, story_root, subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census, SubtaskPlan
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    RepositoryBusyError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
PREFIX = "m3"
MILESTONE = "Milestone 3: orchestration"
ELSEWHERE = "Milestone 4: later"
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
TRACE = SANDBOX / "git-trace.json"
REFRESH = [["-C", str(REPO), "remote"], ["-C", str(REPO), "worktree", "prune"]]
"""The `git` commands of one refresh of `REPO`, which has no `origin`."""
STORE_READS = 1
"""How often the real store reads the clock to judge the leases of one claim check."""


def story(
    n: int, *, subtasks: int = 1, status: str | None = None, subtask_status: str | None = None,
    blocked_by: Sequence[int] = (), title: str | None = None, milestone: str = MILESTONE,
) -> list[CardSeed]:
    """The seeds of `Story <n>`, or of `title`, under `milestone`, blocked by the stories numbered in `blocked_by`, with
    its subtasks `Story <n> subtask <k>` chained in order, each of `subtask_status`, which is `done` when none is given
    and `status` is finished."""
    top = f"Story {n}" if title is None else title
    under = "done" if subtask_status is None and is_finished(status) else subtask_status
    seeds = [CardSeed(top, parent=milestone, blocked_by=[f"Story {each}" for each in blocked_by], status=status)]
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if k > 1 else []
        seeds.append(CardSeed(f"Story {n} subtask {k}", parent=top, blocked_by=before, status=under))
    return seeds


def a_board(*stories: list[CardSeed], edges: Sequence[tuple[str, str]] = ()) -> Wired:
    """The program over `REPO` at `NOW` with `MILESTONE` and `stories` on its board in the order given, every card with
    its own short id, then each `(title, blocker)` of `edges` added; `REPO` is located."""
    w = wired(
        cards=[CardSeed(MILESTONE), *(seed for seeds in stories for seed in seeds)], now=NOW, uuids=SPREAD_UUIDS,
    )
    for title, blocker in edges:
        blocked_into_a_cycle(w, title, blocker)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_chained_story() -> Wired:
    return a_board(story(1, subtasks=2))


def card(w: Wired, n: int) -> str:
    return w.ids[f"Story {n}"]


def branch_of(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))


def branched(w: Wired, title: str) -> str:
    """The branch of the subtask `title`, made in `REPO` at `main`."""
    branch = branch_of(w, title)
    git(REPO, "branch", branch, "main")
    return branch


def held(w: Wired, *claims: str) -> None:
    """`OTHER_RUN` holds `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, claims) as token:
        records.hand_off(token)


def without_git() -> None:
    """`REPO` is no git repository any more, so a ref looked up in it fails."""
    (REPO / ".git").rename(SANDBOX / "git-aside")


def lookup(branch: str) -> list[str]:
    return ["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"]


@contextmanager
def traced() -> Iterator[list[list[str]]]:
    """A list that holds, once the block has ended, the arguments of each `git` started on `REPO` in it, in order."""
    started: list[list[str]] = []
    TRACE.unlink(missing_ok=True)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GIT_TRACE2_EVENT", str(TRACE))
        yield started
    lines = TRACE.read_text(encoding="utf-8").splitlines() if TRACE.exists() else []
    commands = [entry["argv"][1:] for entry in map(json.loads, lines) if entry["event"] == "start"]
    started.extend(args for args in commands if args[:2] == ["-C", str(REPO)])


def trail(w: Wired) -> tuple[object, ...]:
    """What a preflight could have left: the store's events, each card's status and comments, the repository's refs,
    the agents launched and the commands run."""
    return (
        events(w), w.statuses(), w.posts(), git(REPO, "for-each-ref") if (REPO / ".git").exists() else None,
        list(w.agent.launches), list(w.fakes.commands.calls),
    )


def preflight(w: Wired, needle: str, **overrides: object) -> MilestonePreflight:
    given: dict[str, object] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return w.preflights().preflight(needle, **given)


def preflighted(w: Wired, needle: str) -> tuple[MilestonePreflight, list[list[str]]]:
    """What the preflight of `needle` answers and the `git` commands it ran, having left the trail as it was and read
    the clock once beside the store's own reads."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        pre = preflight(w, needle)
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS + 1, before)
    return pre, started


def refused(
    w: Wired, error: type[BaseException], needle: str, *, ran: Sequence[list[str]] = (), reads: int = 0,
    **overrides: object,
) -> BaseException:
    """The `error` the preflight of `needle` raises, having left the trail as it was, run exactly the `git` commands
    `ran` and read the clock `reads` times."""
    before, read = trail(w), w.fakes.clock.reads
    with traced() as started:
        with pytest.raises(error) as caught:
            preflight(w, needle, **overrides)
    assert (started, w.fakes.clock.reads - read, trail(w)) == (list(ran), reads, before)
    return caught.value


def named(text: str, w: Wired) -> str:
    """`text` with every `<title>` replaced by the id of the card `title`."""
    for title, card_id in w.ids.items():
        text = text.replace(f"<{title}>", card_id)
    return text


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(each.id, each.blocked_by) for each in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def root_of(pre: MilestonePreflight, story_id: str) -> RootPlan:
    by_id = {each.id: each for each in pre.plan.stories}
    return story_root(by_id[story_id], by_id, PREFIX, "main")


def census_of(w: Wired, n: int) -> Census:
    """The story census of `Story <n>`, cut from the board as it is now."""
    ports = w.app.ports.runs
    return StoryCensusService(ports.steps).story_census(
        ports.board.tree(w.ids[MILESTONE], repo_dir=REPO), ports.board.tree(card(w, n), repo_dir=REPO), root=REPO,
        branch_prefix=PREFIX,
    )


def test_a_story_selected_by_its_exact_id_is_planned_as_a_one_story_milestone_run():
    w = a_chained_story()
    selected, milestone = card(w, 1), w.ids[MILESTONE]

    pre = preflight(w, selected)

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.plan.milestone_title, pre.plan.stories[-1].id, pre.run_id,
        pre.run_record, (pre.base_branch, pre.branch_prefix, pre.max_concurrent),
    ) == (
        REPO, None, milestone, MILESTONE, selected, mint_run_id(selected, NOW),
        Run(
            id=mint_run_id(selected, NOW), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main",
            branch_prefix=PREFIX, status="started", started_at=NOW,
            config=RunConfig(max_concurrent_stories=1, story_id=selected), milestone_id=milestone,
        ),
        ("main", PREFIX, 1),
    )


@pytest.mark.parametrize("needle", [
    pytest.param("cols", id="a piece of the title"),
    pytest.param("  COLS  ", id="a piece in another case with spaces around it"),
    pytest.param("story 1: COLS", id="the whole title in another case"),
])
def test_a_story_selected_by_its_title_is_the_same_story(needle):
    w = a_board(story(1, subtasks=2, title="Story 1: cols"), story(2))
    selected = w.ids["Story 1: cols"]

    pre = preflight(w, needle)

    assert (pre.run_record.config.story_id, pre.plan.stories[-1].id, pre.run_id) == (
        selected, selected, mint_run_id(selected, NOW),
    )


@pytest.mark.parametrize("needle, match", [
    pytest.param("Story", "ambiguous story", id="an ambiguous needle"),
    pytest.param(f"<{MILESTONE}>", "is a milestone, not a story", id="a milestone id"),
    pytest.param("<Story 1 subtask 1>", "is a subtask, not a story", id="a subtask id"),
    pytest.param("Story 9", "no story card matching", id="no story at all"),
])
def test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind(needle, match):
    w = a_board(story(1, subtasks=2), story(2))

    assert match in str(refused(w, StoryNotFoundError, named(needle, w)))


def test_a_blocker_cycle_elsewhere_in_the_milestone_is_refused_leaving_nothing_behind():
    w = a_board(story(1, subtasks=2), story(2), story(3, blocked_by=[2]), edges=[("Story 2", "Story 3")])

    assert "could not be ordered" in str(refused(w, CensusOrderError, card(w, 1)))


def test_a_story_run_records_the_suite_and_the_opt_out():
    w = a_chained_story()
    selected = card(w, 1)

    pre = preflight(w, selected, commands=("x",), allow_no_verification=True)
    default = preflight(w, selected)

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, story_id=selected, verify=["x"], allow_no_verification=True),
        RunConfig(max_concurrent_stories=1, story_id=selected),
    )


def test_a_story_run_records_the_launcher_and_its_warning():
    w = a_chained_story()
    selected = card(w, 1)

    fallback = preflight(w, selected, launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = preflight(w, selected, launcher="bwrap")
    default = preflight(w, selected)

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, story_id=selected, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_concurrent_stories=1, story_id=selected, launcher="bwrap"),
        RunConfig(max_concurrent_stories=1, story_id=selected),
    )


def test_a_story_run_records_its_harness_timeouts():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), harness_timeout=600.0, harness_timeouts={"review": 900.0})
    default = preflight(w, card(w, 1))

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((600.0, {"review": 900.0}), (None, {}))


def test_a_story_run_records_its_limit_wait():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), max_limit_wait_hours=6.0)
    default = preflight(w, card(w, 1))

    assert (pre.run_record.config.max_limit_wait_hours, default.run_record.config.max_limit_wait_hours) == (6.0, 0.0)


def test_a_story_run_records_its_checker():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), checks=CHECK)
    default = preflight(w, card(w, 1))

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_story_run_records_its_task_edits():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), task_edits=EDITS)
    default = preflight(w, card(w, 1))

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_the_plan_levels_and_tips_are_cut_to_the_selected_story():
    w = a_board(story(1), story(2, subtasks=2), story(3))
    selected, s1, s2 = (w.ids[title] for title in ("Story 2", "Story 2 subtask 1", "Story 2 subtask 2"))

    pre = preflight(w, selected)

    assert (
        edges(pre.plan), wave_ids(pre.levels), [each.id for each in remaining_subtasks(pre.levels[0][0].story)],
        pre.tips,
    ) == (
        [(selected, [])], [[selected]], [s1, s2], [{"story": selected, "tip": branch_of(w, "Story 2 subtask 2")}],
    )


def test_a_story_with_no_blockers_roots_its_first_subtask_on_the_base_branch():
    w = a_chained_story()

    pre = preflight(w, card(w, 1))

    bases = pre.levels[0][0].bases
    assert (root_of(pre, card(w, 1)), bases[w.ids["Story 1 subtask 1"]], bases[w.ids["Story 1 subtask 2"]]) == (
        RootPlan("base", "main", ()), "main", branch_of(w, "Story 1 subtask 1"),
    )


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("merged", "merged", id="merged/merged"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards(status, subtask_status):
    w = a_board(story(1, subtasks=2, status=status, subtask_status=subtask_status))
    selected = card(w, 1)
    seeded = w.statuses()

    pre, started = preflighted(w, selected)

    assert (seeded["Story 1"], seeded["Story 1 subtask 2"]) == (status, subtask_status)
    assert (pre.levels, [each.id for each in pre.plan.stories], pre.keys, started) == (
        [], [selected], [card_claim(w.ids[MILESTONE]), card_claim(selected)], REFRESH,
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_story_plans_nothing_and_still_records_its_story(status):
    w = a_board(story(1, status=status), story(2))
    selected = card(w, 1)

    pre, started = preflighted(w, selected)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.config.story_id, started) == (
        Census(MILESTONE, []), [], [], [card_claim(w.ids[MILESTONE]), card_claim(selected)], selected, REFRESH,
    )


def test_the_keys_are_the_story_claims_and_never_the_integration_branch():
    w = a_chained_story()
    milestone, subtasks = w.ids[MILESTONE], ("Story 1 subtask 1", "Story 1 subtask 2")

    pre = preflight(w, card(w, 1))

    assert (
        pre.keys, pre.keys == story_claims(milestone, pre.plan.stories[-1], PREFIX), f"branch:{PREFIX}-integrate" in pre.keys,
    ) == (
        [
            f"card:{milestone}", f"card:{card(w, 1)}", *(f"card:{w.ids[title]}" for title in subtasks),
            *(f"branch:{branch_of(w, title)}" for title in subtasks),
        ],
        True,
        False,
    )


@pytest.mark.parametrize("key_of", [
    pytest.param(lambda w: card_claim(w.ids[MILESTONE]), id="the milestone card"),
    pytest.param(lambda w: card_claim(w.ids["Story 1 subtask 2"]), id="a subtask card"),
    pytest.param(lambda w: branch_claim(branch_of(w, "Story 1 subtask 1")), id="a subtask branch"),
])
def test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder(key_of):
    w = a_chained_story()
    key = key_of(w)
    held(w, key)

    error = refused(w, ClaimedError, card(w, 1), reads=STORE_READS + 1)

    assert (error.key, error.run_id) == (key, OTHER_RUN)


def test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story():
    w = a_board(story(1, subtasks=2), story(2))
    held(w, card_claim(card(w, 2)), card_claim(w.ids["Story 2 subtask 1"]), branch_claim(f"{PREFIX}-integrate"))

    pre, started = preflighted(w, card(w, 1))

    assert (pre.run_id, started) == (mint_run_id(card(w, 1), NOW), REFRESH)
    refused(w, ClaimedError, card(w, 2), reads=STORE_READS + 1)


def test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    w = a_chained_story()

    pre, started = preflighted(w, card(w, 1))

    assert (pre.run_record.started_at, pre.run_record.status, started) == (NOW, "started", REFRESH)


@contextmanager
def a_missing_origin(w: Wired) -> Iterator[None]:
    """`REPO`'s remote `origin` is a repository that is not there."""
    git(w.repository, "remote", "add", "origin", str(SANDBOX / "missing.git"))
    yield


def another_lock_of_this_thread(w: Wired) -> AbstractContextManager[None]:
    """This thread holds another lock of `REPO`, so its git lock is refused at once."""
    return w.app.ports.harness.project_locks.hold(w.repository, "other", None)


@pytest.mark.parametrize("failing, error, text, ran", [
    pytest.param(a_missing_origin, WorkflowStepError, "missing.git", [REFRESH[0], ["-C", str(REPO), "fetch", "origin"]],
                 id="a git failure"),
    pytest.param(another_lock_of_this_thread, RepositoryBusyError, "this thread already holds", [], id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(
    failing: Callable[[Wired], AbstractContextManager[None]], error, text, ran,
):
    w = a_chained_story()

    with failing(w):
        with pytest.raises(error) as refresh:
            w.app.ports.runs.steps.refresh_repository(REPO)
        raised = refused(w, error, card(w, 1), ran=ran, reads=STORE_READS)

    assert (str(raised), text in str(raised)) == (str(refresh.value), True)


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    w = wired(now=NOW)

    assert str(refused(w, BoardError, "Story 1")) == NO_BOARD


def test_a_relative_root_is_refused_before_the_board_is_asked():
    w = wired(now=NOW)

    error = refused(w, ValueError, "Story 1", root=Path("repo"))

    assert (str(error), str(refused(w, BoardError, "Story 1"))) == (
        f"preflight needs an absolute root, got {Path('repo')!r}", NO_BOARD,
    )


def test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked():
    w = a_board(story(1, subtasks=2, status="done"), story(2, blocked_by=[1]), story(3, status="done"))
    blocker, selected = card(w, 1), card(w, 2)
    tip = branched(w, "Story 1 subtask 2")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(blocker, []), (selected, [blocker])], RootPlan("tip", tip, (blocker,)), [lookup(tip), *REFRESH],
    )


def test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base():
    w = a_board(
        story(1, status="done"), story(2, status="done"), story(3, blocked_by=[1, 2]), edges=[("Story 1", "Story 2")],
    )
    later, earlier, selected = card(w, 1), card(w, 2), card(w, 3)
    tip_later, tip_earlier = branched(w, "Story 1 subtask 1"), branched(w, "Story 2 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(earlier, []), (later, []), (selected, [earlier, later])],
        RootPlan("merged", base_branch_name(PREFIX, pre.plan.stories[-1]), (earlier, later)),
        [lookup(tip_earlier), lookup(tip_later), *REFRESH],
    )


def test_a_done_blocker_whose_tip_is_absent_is_dropped():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), [lookup(branch_of(w, "Story 1 subtask 1")), *REFRESH],
    )


def test_a_merged_blocker_is_dropped_without_a_lookup():
    w = a_board(story(1, status="merged"), story(2, blocked_by=[1]))
    selected = card(w, 2)
    branched(w, "Story 1 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


def test_only_kept_blockers_count_toward_a_merged_base():
    w = a_board(story(1, status="done"), story(2, status="done"), story(3, blocked_by=[1, 2]))
    kept, selected = card(w, 1), card(w, 3)
    tip, gone = branched(w, "Story 1 subtask 1"), branch_of(w, "Story 2 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(kept, []), (selected, [kept])], RootPlan("tip", tip, (kept,)), [lookup(tip), lookup(gone), *REFRESH],
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_blocker_is_ignored_without_a_lookup(status):
    w = a_board(story(1, status=status, subtask_status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)
    branched(w, "Story 1 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


@pytest.mark.parametrize("status", [
    pytest.param("todo", id="todo"),
    pytest.param("in_progress", id="started"),
])
def test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind(status):
    w = a_board(story(1, status=status), story(2, blocked_by=[1]))
    blocker, selected, subtask = card(w, 1), card(w, 2), "Story 2 subtask 1"
    held(
        w, *(card_claim(each) for each in (w.ids[MILESTONE], selected, w.ids[subtask])),
        branch_claim(branch_of(w, subtask)),
    )

    error = refused(w, StoryBlockedError, selected)

    assert (error.story_id, error.blockers, str(error)) == (
        selected,
        (blocker,),
        f'story "Story 2" ({selected}) is blocked by "Story 1" ({blocker}) — run them first, or run the milestone',
    )


def test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named():
    w = a_board(story(1), story(2, blocked_by=[1]), story(3, blocked_by=[2]))
    derived = w.statuses()["Story 2"]

    error = refused(w, StoryBlockedError, card(w, 3))

    assert (derived, error.blockers) == ("blocked", (card(w, 2),))


def test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked():
    w = a_board(
        story(1), story(2, status="done"), story(3), story(4, blocked_by=[1, 2, 3]), edges=[("Story 1", "Story 3")],
    )
    later, earlier = card(w, 1), card(w, 3)

    error = refused(w, StoryBlockedError, card(w, 4))

    assert (error.blockers, f'"Story 3" ({earlier}), "Story 1" ({later})' in str(error)) == ((earlier, later), True)


def test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup():
    w = a_board([CardSeed(ELSEWHERE)], story(5, milestone=ELSEWHERE), story(1, blocked_by=[5]))
    selected = card(w, 1)

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_story_with_nothing_to_run_is_not_refused_for_an_open_blocker(status, subtask_status):
    w = a_board(story(1), story(2, status=status, subtask_status=subtask_status, blocked_by=[1]))
    selected = card(w, 2)

    pre, started = preflighted(w, selected)

    assert (pre.levels, edges(pre.plan), started) == ([], [(selected, [])], REFRESH)


def test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup():
    w = a_board(story(1, subtasks=0, status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


def test_a_failed_tip_lookup_propagates_leaving_nothing_behind():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))
    tip = branch_of(w, "Story 1 subtask 1")
    held(w, card_claim(w.ids[MILESTONE]))
    without_git()
    with pytest.raises(WorkflowStepError) as failure:
        w.app.ports.runs.steps.ref_exists(REPO, f"refs/heads/{tip}")

    error = refused(w, WorkflowStepError, card(w, 2), ran=[lookup(tip)])

    assert (str(error), "not a git repository" in str(error)) == (str(failure.value), True)


def test_only_direct_blockers_are_judged():
    w = a_board(story(1), story(2, status="done", blocked_by=[1]), story(3, blocked_by=[2]))
    blocker, selected = card(w, 2), card(w, 3)
    tip = branched(w, "Story 2 subtask 1")

    pre = preflight(w, selected)

    assert (edges(pre.plan), root_of(pre, selected)) == (
        [(blocker, []), (selected, [blocker])], RootPlan("tip", tip, (blocker,)),
    )


def test_the_plan_is_the_story_census_on_a_done_blockers_tip():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]), story(3))
    blocker, selected = card(w, 1), card(w, 2)
    branched(w, "Story 1 subtask 1")

    pre = preflight(w, selected)
    census = census_of(w, 2)

    assert (pre.plan == census, edges(census)) == (True, [(blocker, []), (selected, [blocker])])


def test_the_plan_of_an_out_of_play_story_is_its_story_census():
    w = a_board(story(1, status="canceled"), story(2))

    pre = preflight(w, card(w, 1))
    census = census_of(w, 1)

    assert (pre.plan == census, census) == (True, Census(MILESTONE, []))


def test_a_misshapen_story_is_refused_leaving_nothing_behind():
    w = a_board(story(1), [CardSeed("Story 1 deep card", parent="Story 1 subtask 1")])
    held(w, card_claim(w.ids[MILESTONE]))

    error = refused(w, CardShapeError, card(w, 1))

    assert str(error) == named(
        f'card shape: milestone "{MILESTONE}" (<{MILESTONE}>) has 1 problem(s) — card "Story 1 deep card"'
        ' (<Story 1 deep card>) sits under subtask "Story 1 subtask 1" (<Story 1 subtask 1>) — a run drives the subtasks'
        " of a story, in the one order their blocked_by edges give; fix the board and run again",
        w,
    )


def test_a_cycle_is_refused_before_a_misshapen_story():
    w = a_board(story(1, subtasks=0), story(2), story(3, blocked_by=[2]), edges=[("Story 2", "Story 3")])

    assert "could not be ordered" in str(refused(w, CensusOrderError, card(w, 1)))


def test_a_misshapen_sibling_does_not_refuse_a_story_run():
    w = a_chained_story()
    expected = preflight(w, card(w, 1))
    sibling = added(w, story(2, subtasks=0))["Story 2"]

    pre = preflight(w, card(w, 1))

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record) == (
        expected.plan, expected.levels, expected.tips, expected.keys, expected.run_record,
    )
    assert "has no subtask" in str(refused(w, CardShapeError, sibling))
```

Notes:
- `wired(...)` seeds an edge only to an earlier card, so a blocker listed later is added by `blocked_into_a_cycle`, which
  adds any edge, a cycle or not.
- `unlit update --status` writes one card and rolls nothing up, so a `todo` story with `done` subtasks stays `todo`; the
  finished-story test reads the statuses back to show it.
- The store's `live_claim` needs a located repository; `a_board` locates `REPO`, as a story run's caller does.
- `trail(w)` runs a `git` of its own, so it is always called outside the `traced()` block.

Run: `TMPDIR=/tmp/rc67-tmp timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_story_preflight_service.py`
Expected: `54 passed`, in about 5 to 7 s (about 100 ms each), no test over 1 s.

- [ ] **Step 4: See the tests fail for the right reason**

Make one change at a time, run the named test with `-k`, read the failure, put the line back:

| Test | Change | The failure shows |
|---|---|---|
| `test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | `refused(w, ClaimedError, ...)` | each row's own `StoryNotFoundError` text |
| `test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked` | expect `REFRESH` for `[lookup(tip), *REFRESH]` | the one lookup |
| `test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | `held(w, "branch:other")` | `DID NOT RAISE ClaimedError` |
| `test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind` | `refused(w, ClaimedError, selected)` | `StoryBlockedError` |
| the same | seed `status="merged"` for `status=status` | `ClaimedError`: the claims are live |
| `test_a_failed_tip_lookup_propagates_leaving_nothing_behind` | drop `without_git()` and the direct lookup | `ClaimedError` |
| `test_a_misshapen_story_is_refused_leaving_nothing_behind` | drop the deep card | `ClaimedError` |
| `test_a_cycle_is_refused_before_a_misshapen_story` | drop `edges=` | `CardShapeError` |
| `test_a_failed_refresh_propagates_with_no_clock_read_and_no_record` | drop `with failing(w):` and the direct refresh | `DID NOT RAISE` `WorkflowStepError` and `RepositoryBusyError` |
| `test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked` | expect `(later, earlier)` | Story 3 before Story 1 |
| `test_a_board_that_is_down_is_refused_leaving_nothing_behind` | `refused(w, ValueError, ...)` | the real `BoardError` |

Then change `unlit/` one line at a time, run the file, and put it back with `git checkout unlit/`:
- `story_preflight_service.py`, `self._upkeep.refresh_git(root)` twice: 18 tests fail.
- the same, a `self._upkeep.refresh_git(root)` before `roots = ...`: every refusal test fails.
- `story_census_service.py`, `dict.fromkeys(tips)` to `tips + tips`: the four tests whose done blockers are looked up fail.

Rerun the file: `54 passed`. `git status --short` shows no change under `unlit/`.

- [ ] **Step 5: Update the engine test map**

In `docs/project/engine-test-map/test_orchestrate.md`, 15 notes name what the fakes did and two rows name a test that
moved. Save this patch as `/tmp/rc67-map.patch` and run `git apply --unidiff-zero /tmp/rc67-map.patch`, or edit the rows
by hand to the `+` text:

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index 0e5f3132..bc9b3f57 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -699 +699 @@ Not built here:
-| `test_preflight_story_refuses_a_needle_that_is_not_one_story_before_refreshing_git:8991` | reshaped | `SY::test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | rows `an ambiguous needle`, `a milestone id`, `a subtask id`; "before refreshing git" is `steps.journal == []` |
+| `test_preflight_story_refuses_a_needle_that_is_not_one_story_before_refreshing_git:8991` | reshaped | `SY::test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | rows `an ambiguous needle`, `a milestone id`, `a subtask id`; "before refreshing git" is no `git` in git's own trace |
@@ -706,7 +706,7 @@ Not built here:
-| `test_preflight_story_is_refused_while_a_live_run_claims_one_of_its_keys:9136` | reshaped | `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | `_plant_lease` is `FakeRunRecords(claims=...)`; `_claim_rows` unchanged is the fake keeping its holders; liveness is the adapter's (Finding 15) |
-| `test_a_story_preflight_refreshes_git_once_after_every_refusal:9169` | reshaped | `SY::test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record`, `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | the spied `refuse_claimed` and `refresh_git` are the fakes' journals and `clock.reads` |
-| `test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193` | reshaped | `SY::test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked` | `_branches` monkeypatching is `refs` on `FakeWorkflowSteps`; the lookups are `steps.journal`'s `ref_exists` entries |
-| `test_preflight_story_roots_on_a_merged_base_for_two_done_blockers_with_tips:9224` | reshaped | `SY::test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base` | `_branches` is `refs` on `FakeWorkflowSteps` |
-| `test_preflight_story_drops_a_done_blocker_whose_tip_branch_is_absent:9245` | reshaped | `SY::test_a_done_blocker_whose_tip_is_absent_is_dropped` | `_branches` is `refs` on `FakeWorkflowSteps` |
-| `test_preflight_story_drops_a_merged_blocker_without_a_branch_lookup:9263` | reshaped | `SY::test_a_merged_blocker_is_dropped_without_a_lookup` | no lookup is no `ref_exists` in `steps.journal` |
-| `test_preflight_story_counts_only_kept_blockers_toward_a_merged_base:9280` | reshaped | `SY::test_only_kept_blockers_count_toward_a_merged_base` | `_branches` is `refs` on `FakeWorkflowSteps` |
+| `test_preflight_story_is_refused_while_a_live_run_claims_one_of_its_keys:9136` | reshaped | `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | `_plant_lease` is a live lease in the real store; `_claim_rows` unchanged is the store's events, the same before and after; liveness is the adapter's (Finding 15) |
+| `test_a_story_preflight_refreshes_git_once_after_every_refusal:9169` | reshaped | `SY::test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record`, `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | the spied `refuse_claimed` and `refresh_git` are git's own trace and `clock.reads` |
+| `test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193` | reshaped | `SY::test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked` | `_branches` monkeypatching is a branch made in the repository; the lookups are read from git's own trace |
+| `test_preflight_story_roots_on_a_merged_base_for_two_done_blockers_with_tips:9224` | reshaped | `SY::test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base` | `_branches` is two branches made in the repository |
+| `test_preflight_story_drops_a_done_blocker_whose_tip_branch_is_absent:9245` | reshaped | `SY::test_a_done_blocker_whose_tip_is_absent_is_dropped` | `_branches` is a repository without the branch |
+| `test_preflight_story_drops_a_merged_blocker_without_a_branch_lookup:9263` | reshaped | `SY::test_a_merged_blocker_is_dropped_without_a_lookup` | no lookup is none in git's own trace |
+| `test_preflight_story_counts_only_kept_blockers_toward_a_merged_base:9280` | reshaped | `SY::test_only_kept_blockers_count_toward_a_merged_base` | `_branches` is one branch made in the repository and one not |
@@ -714,4 +714,4 @@ Not built here:
-| `test_preflight_story_refuses_a_story_with_an_open_blocker_before_anything_is_written:9316` | reshaped | `SY::test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind` | rows `todo`, `started`; `_run_dirs() == []` is `records.journal == []`; no claim read is a holder on every key still giving `StoryBlockedError` |
-| `test_preflight_story_refuses_a_blocker_brd_reports_as_blocked:9343` | reshaped | `SY::test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named` | the board is `FakeBoardPort` behind `FakeRunsBoard` |
-| `test_preflight_story_names_every_open_blocker_and_looks_up_no_branch:9363` | reshaped | `SY::test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked` | an unscripted lookup would raise: none is made |
-| `test_preflight_story_ignores_a_blocker_outside_the_milestone:9388` | reshaped | `SY::test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup` | `_branches` is `refs` on `FakeWorkflowSteps` |
+| `test_preflight_story_refuses_a_story_with_an_open_blocker_before_anything_is_written:9316` | reshaped | `SY::test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind` | rows `todo`, `started`; `_run_dirs() == []` is the store's events, the same before and after; no claim read is a holder on every key still giving `StoryBlockedError` |
+| `test_preflight_story_refuses_a_blocker_brd_reports_as_blocked:9343` | reshaped | `SY::test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named` | `unlit`'s own board derives the status |
+| `test_preflight_story_names_every_open_blocker_and_looks_up_no_branch:9363` | reshaped | `SY::test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked` | git's own trace names no lookup |
+| `test_preflight_story_ignores_a_blocker_outside_the_milestone:9388` | reshaped | `SY::test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup` | no lookup is none in git's own trace |
@@ -719,5 +719,5 @@ Not built here:
-| `test_preflight_story_counts_a_blocker_listed_twice_once:9432` | reshaped | `SY::test_a_blocker_listed_twice_counts_once` | the lookup asked once |
-| `test_preflight_story_reads_blocker_statuses_case_insensitively:9450` | reshaped | `SY::test_blocker_statuses_are_read_case_insensitively` | `_branches` is `refs` on `FakeWorkflowSteps` |
-| `test_preflight_story_drops_a_done_blocker_with_no_subtasks_without_a_lookup:9473` | reshaped | `SY::test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup` | no lookup is no `ref_exists` in `steps.journal` |
-| `test_preflight_story_propagates_a_git_error_from_the_done_rule_lookup:9490` | reshaped | `SY::test_a_failed_tip_lookup_propagates_leaving_nothing_behind` | `_local_branch_exists` raising `GitError` is a `WorkflowStepError` scripted in `refs` |
-| `test_preflight_story_judges_only_direct_blockers:9516` | reshaped | `SY::test_only_direct_blockers_are_judged` | `_branches` is `refs` on `FakeWorkflowSteps` |
+| `test_preflight_story_counts_a_blocker_listed_twice_once:9432` | reshaped | `SB::test_a_blocker_named_twice_gives_its_tip_once` | `unlit`'s board keeps one edge per pair, so the stories are given to `blocker_tips` |
+| `test_preflight_story_reads_blocker_statuses_case_insensitively:9450` | reshaped | `SB::test_only_a_done_blocker_with_subtasks_gives_a_tip` | row `a done blocker in any case gives its last subtask's branch`; `unlit`'s board stores a status in lower case only, so the stories are given to `blocker_tips` |
+| `test_preflight_story_drops_a_done_blocker_with_no_subtasks_without_a_lookup:9473` | reshaped | `SY::test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup` | no lookup is none in git's own trace |
+| `test_preflight_story_propagates_a_git_error_from_the_done_rule_lookup:9490` | reshaped | `SY::test_a_failed_tip_lookup_propagates_leaving_nothing_behind` | `_local_branch_exists` raising `GitError` is a repository whose `.git` is gone, the `WorkflowStepError` text the lookup itself gives |
+| `test_preflight_story_judges_only_direct_blockers:9516` | reshaped | `SY::test_only_direct_blockers_are_judged` | `_branches` is a branch made in the repository |
```

Run: `grep '`SY::' docs/project/engine-test-map/test_orchestrate.md | grep -c 'Fake\|journal'`
Expected: `0`.

- [ ] **Step 6: Check that nothing lost its last user**

```bash
for name in FakeRunsBoard FakeRunRecords FakeWorkflowSteps seed_milestone seed_story seed_misshapen_story shape_problem shape_refusal branch_of MILESTONE_TITLE; do
  echo "$name: $(grep -rlw "$name" tests/modules | grep -v test_story_preflight_service | wc -l)"
done
```

Expected: every count above 1 (`story_rig.py`, `test_run.py`, `test_dry_run_service.py`,
`test_milestone_preflight_service.py` and others still use them). Delete nothing; `LEGACY_RUNS` is unchanged.

- [ ] **Step 7: Check the ids and the architecture tests**

```bash
export TMPDIR=/tmp/rc67-tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_story_preflight_service.py | grep :: > /tmp/rc67-after.txt
diff <(sort /tmp/rc67-before.txt) <(sort /tmp/rc67-after.txt)
timeout 300 uv run pytest -q tests/architecture
```

Expected: the only lines are `<` for `test_a_blocker_listed_twice_counts_once` and
`test_blocker_statuses_are_read_case_insensitively`; the architecture tests pass (about 40 s).

- [ ] **Step 8: Gates**

The suite takes about 5 minutes, so give the call a 10-minute timeout:

```bash
export TMPDIR=/tmp/rc67-tmp
timeout 590 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(runs): story_preflight_service runs the real code

Each test runs StoryPreflightService over the wired program: the cards are on the real board, a claim is a live lease the
real store holds, a done blocker's tip is a real git branch, a failing lookup is a repository whose .git is gone, a failing
refresh is an origin that is not there, a busy repository is a git lock the harness refuses because this thread holds
another one, and a board that is down is a board never made. The lookups and the refresh are read from git's own trace;
that nothing is written is the store's events, the cards' statuses and comments and the repository's refs, the same before
and after. No fake or helper loses its last user, so LEGACY_RUNS is unchanged.

The code wins: the store reads the clock once to judge the leases of a claim check, so a preflight that gets that far
reads it once more than the service does; a failing step is compared by its text with the same step made directly, not by
identity; the row `started` is the board's in_progress; the board gives blocked_by by id, so census order is told apart by
an edge between the blockers. Not observable over real code: that the board is read exactly twice.

Dropped: tests/modules/runs/application/services/test_story_preflight_service.py::test_a_blocker_listed_twice_counts_once: moved to tests/modules/runs/application/logic/test_story_blockers.py::test_a_blocker_named_twice_gives_its_tip_once
Dropped: tests/modules/runs/application/services/test_story_preflight_service.py::test_blocker_statuses_are_read_case_insensitively: moved to tests/modules/runs/application/logic/test_story_blockers.py::test_only_a_done_blocker_with_subtasks_gives_a_tip[a done blocker in any case gives its last subtask's branch]

Map: 15 notes of test_orchestrate.md say what the tests assert now in place of the fakes, and two rows name the moved
tests.

Time: 54 tests in about 5.6 s with temporary files in RAM, about 100 ms each, none over 1 s (slowest 0.23 s).

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

Put the times Step 3 measured in the `Time:` line.

---

## Self-review against the card

- The file over `wired(...)`, ids kept or named: Steps 3, 7 and 9; two moved, none lost silently.
- Recipe steps 1 to 9: Steps 1, 2, 3 (wiring, assertions and failures together), 4, 6, 7, 8, 9.
- Map rows: Step 5. Time: Step 3 and the commit body.
- No new fake, no `#` comment in code, no wall clock, no change under `unlit/`.
- Seen, not changed here: `unlit add` with one `--blocked-by` id given twice ends in an uncaught `IntegrityError` (exit 1,
  no JSON). It is the board's command, outside this card; report it.
