# RC.62 tests(runs): card_preflight_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_card_preflight_service.py` runs the real code over `wired(...)`
(cards on the real board in a sandbox repository, real `git`, the real run store, `FakeClock` for time), 31 of its 34
ids kept and three dropped by name.

**Architecture:** `Wired.card_preflights()` already exists (`tests/modules/runs/application/wired.py`), the
`CardPreflightService` exactly as `bootstrap/` builds it; `wired.py` is not changed. The test file stops scripting
`FakeRunsBoard`, `FakeRunRecords`, `FakeWorkflowSteps` and `story_rig.fitting_branches` and writes the state they stood
for: cards seeded through the real CLI (`CardSeed`), a live claim held through the real store (`records.hold` +
`hand_off`), a missing parent written straight into the board's `cards` row (foreign keys off), an unmade board
(`wired()` with no cards), real branches made with `git`. Every assertion on a fake's journal (`records.journal`,
`board.writes`, `board.calls`, `board.call_dirs`, `clock.reads`) becomes an assertion on the raised error or the
returned `CardPreflight`, on what the store and the board hold before and after (`events(w)`, `w.statuses()`,
`w.posts()`, `w.run(run_id)`), or on the `FakeClock`'s own read count.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`e9ac370f`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`,
read with `git show docs/real-code-tests-spec:<path>` or `git show f649c345:<path>` (they are not in this tree).

---

## The card (the spec of this plan)

Card RC.62, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 62; "The
migration recipe".

**Deliverable:** the file below runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a
fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_card_preflight_service.py` (422 lines).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded (`Wired.runs()`, `Wired.timeline(...)`), what the board holds
  (`Wired.statuses()`, `Wired.posts()`), what the repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
   `uv run xarch where <file>` says what the file may import.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword is added to `wired.py` in this task, writing through the real code.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one
   assertion per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does
   not reach its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox (a missing file,
   a held lock, a row that says so); a case only a fake of own code could produce is deleted, listed as
   `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <test id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code" -m "Dropped: ..."`.

**Out of scope:** the other Story G batches (they stay on `story_rig`); other modules' tests; `tests/fakes/edges.py`
and `tests/fakes/scripted_agent.py` (no knob is needed); `tests/fakes/fake_board_port.py`; `tests/scenario/`,
`tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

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
- Run `uv run xarch where <path>` before creating any file. A card starts no run and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. A refusal row that passes for the wrong reason (an earlier real refusal than the one its id names): every refusal
   test asserts the exception type and its exact text (or `key`/`run_id` for `ClaimedError`), so a different refusal
   fails the row. The ordering claims are proven with real state that would raise a *later* refusal: a closed card's
   parent is a card the board does not have (a parent read would be `BoardError`); a misplaced card is also claimed by
   a live run (a claim check would be `ClaimedError`); a relative root runs on an unmade board (a board read would be
   `BoardError`).
2. The real `CardPreflightService` does not locate the repository; the store's `live_claim` needs a located repository
   (else `RecordsRefusedError` `RepoDirError: no repository was located ...`). The helper `preflight(w, ...)` locates
   `REPO` first, as `CardRunService`'s callers do; a test that forgets would fail on the claim check, never pass.
3. "Before the clock is read": the service and the store share the one `FakeClock`. The store's liveness check in
   `live_claim` reads it once, and a `ClaimedError` reads it once more, so the claim and branch-misfit tests do not
   assert a read count (see "Not observable" below); every refusal raised before the claim check asserts `0` reads,
   which is real (a board `show` reads no clock).
4. The board reads happen in `root`, not the working directory: pytest runs from the checkout, which is no project of
   the sandbox's data folder, so a read with `repo_dir=None` would raise `BoardError`; a preflight that succeeds proves
   all three reads went to `REPO`. Nothing else asserts it now that `board.call_dirs` is gone.
5. The suite growing slow: the file runs 31 tests in about 7 s (about 220 ms each, over the 150 ms the plan names; no
   test over 1 s). The time is `wired(...)` seeding the board through the real CLI (`unlit init` and three or more
   `unlit add`, about 100 ms) and the first open of the run store under `locate`/`hold` (migrations, about 100 to
   200 ms; the four tests that hold a claim take about 0.35 to 0.5 s). Named in the commit body; nothing to fix in this
   card.

## Map of the old assertions to real reads

| Old (fake) | New (real) |
|---|---|
| `a_rig()` (`seed_milestone` + `seed_story` on `FakeRunsBoard`) | `a_board()`: `wired(cards=BOARD, now=NOW, uuids=SPREAD_UUIDS)`, the milestone `Milestone 3: orchestration`, `Story 1`, `Story 1 subtask 1` added through the real CLI |
| `ROOT = Path("/w/repo")` | `REPO` (the sandbox repository `wired` makes) |
| card ids `a_plan_id(n)` | `w.ids[title]`, minted by the board from `SPREAD_UUIDS`, each with its own short id |
| `rig.behind() == ([], [], 0)` | `refused(...)` answers `(error, trail unchanged, clock reads)`: `trail(w)` is `(events(w), w.statuses(), w.posts())`, reads are `FakeClock.reads` around the call |
| `rig.shown()`, `rig.board.board.call_dirs` | not observable; see Review Focus 1 and 4 |
| `rig.records.claims = (a_holder(...),)` | `claimed(w, card_id, run_id)`: the real store holds a live lease with the claim `card:<id>`, handed off |
| `del rig.board.board.cards[STORY]` / `[MILESTONE]` | `reparented(w, title, UNKNOWN)`: the card's `cards.parent_id` names an id the board does not have, written with foreign keys off |
| `setattr(rig.board, "down", True)` | `wired(now=NOW)` with no cards: the board is never made (`unlit init` not run); the real message is "no registered project at or above <REPO>; run `unlit init` there", not `the board is down` (the code wins) |
| `rig.board.board.cards[X].status = s` | `CardSeed(X, ..., status=s)`, set through `unlit update --status` |
| `rig.branches = CardBranchService(FakeWorkflowSteps({...}, refs={...}))` | `a_repository({"m3/task-b": ["b1"]})`, then `git branch <card branch> main`: the card's branch exists and does not hold the stack base |
| `pre.run_record` with `ROOT` | the same `Run`, `StoryRun`, `SubtaskRun` with `REPO`, and `w.run(run_id) is None` (nothing recorded) |

**Not observable over real code (kept tests, named in the commit body):**
- the number of board reads and the folder each was made in (`shown`, `call_dirs`): a success proves the reads were in
  `REPO` (Review Focus 4); the ordering claims are proven by later-refusal state (Review Focus 1);
- "before a third card is read" for a story: a story's parent is a root card, so there is no third card to read;
- the clock read count of the claim and branch-misfit refusals: the store's liveness check reads the same `FakeClock`;
  the misfit test asserts instead that no run is recorded under the id the run would mint.

**Dropped:**
- `test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read[a card whose parent id is empty]`: fake-only
  (the real board shows a root card's parent as `None`, never `""`; the row `a root card` covers the refusal).
- `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read[a story whose milestone's parent id is empty]`:
  fake-only (same reason; the row `a story with a subtask` covers it).
- `test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read[Merged]`: moved to
  `tests/modules/runs/application/logic/test_card_status.py::test_is_landed_means_merged_or_out_of_play_in_any_case[merged in upper case is landed]`
  (the real board refuses the status `Merged` with `InvalidStatusError`; it stores statuses lower case).

**Step 7:** no fake or helper loses its last user. `FakeRunsBoard`, `FakeRunRecords`, `FakeWorkflowSteps` and
`fitting_branches` (`tests/modules/runs/application/services/test_card_run_service.py`) and `board_seeds.py`'s names
keep users; `LEGACY_RUNS` does not change. `docs/project/engine-test-map/test_cli.md` names eleven of this file's
functions (`CF::...`); every function keeps its name, so no row changes.

---

### Task 1: `test_card_preflight_service.py` runs the real code

**Files:**
- Modify (rewrite whole): `tests/modules/runs/application/services/test_card_preflight_service.py`
- Read only: `unlit/modules/runs/application/services/card_preflight_service.py` (the contract under test),
  `tests/modules/runs/application/wired.py` (`wired`, `Wired.card_preflights`, `Wired.run`, `events`, `CardSeed`,
  `SPREAD_UUIDS`, `a_repository`, `git`), `tests/fakes/edges.py` (`REPO`, `DATA`),
  `unlit/infra/sql/tables/cards.py` (the `cards` table), `unlit/bootstrap/board_module_runs_board.py`

**Interfaces:**
- Consumes (all exist): `wired(cards=, now=, uuids=) -> Wired`; `Wired.card_preflights() -> CardPreflightService`;
  `Wired.ids: Mapping[str, str]`; `Wired.run(run_id) -> Run | None`; `Wired.statuses()`, `Wired.posts()`;
  `Wired.fakes.clock.reads: int`; `Wired.app.ports.runs.records` (`locate(Path)`, `hold(run_id, claims)`,
  `hand_off(token)`); `Wired.app.ports.runs.board.show(card_id, repo_dir=)`; `events(w) -> list[tuple[str, str]]`;
  `a_repository(branches)`; `git(repository, *args)`; `CardPreflightService.preflight(card_id, *, root, branch_prefix,
  base_branch="master", ...) -> CardPreflight`.
- Produces: nothing other cards use (all helpers are private to the test file).

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_card_preflight_service.py | grep :: > /tmp/before.txt; wc -l /tmp/before.txt`
Expected: `34 /tmp/before.txt`.

- [ ] **Step 2: Check what the file may import**

Run: `uv run xarch where tests/modules/runs/application/services/test_card_preflight_service.py`
Expected: integration tier; may import its own module's `application/services/`, `application/logic/`, `domain/`,
`application/ports/`, `contract/`, `kernel/`, `bootstrap/` and `tests/fakes/`; test code from `tests/modules/runs/`
only.

- [ ] **Step 3: Rewrite the test file over `wired(...)`**

Replace the whole of `tests/modules/runs/application/services/test_card_preflight_service.py` with:

```python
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
            started_at=NOW, config=RunConfig(),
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
        RunConfig(verify=["a", "b"], allow_no_verification=True), RunConfig(),
    )


def test_a_card_run_records_the_launcher_and_its_warning():
    w = a_board()

    fallback = preflight(w, w.ids[SUBTASK], launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = preflight(w, w.ids[SUBTASK], launcher="unshare")
    default = preflight(w, w.ids[SUBTASK])

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(launcher="direct", isolation_warning=FALLBACK_WARNING), RunConfig(launcher="unshare"), RunConfig(),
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

    error, untouched, _reads = refused(w, w.ids[SUBTASK], CardBranchError, base_branch=base)

    assert (str(error), untouched, w.run(mint_run_id(w.ids[SUBTASK], NOW))) == (
        lacks_base(branch, base, worktree_for(REPO, branch)), True, None,
    )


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

```

Notes for the implementer:
- `preflight(w, ...)` calls `records.locate(REPO)` before the preflight: the real store refuses `live_claim` on a
  repository nobody located (`RecordsRefusedError` `RepoDirError`). `test_a_relative_root_is_refused_before_the_board_is_asked`
  and `test_an_omitted_base_branch_is_master_on_the_record_the_subtask_and_the_preflight` call the service directly,
  the first without a locate (the `ValueError` comes first) and the second with one.
- `reparented` opens `DATA / "unlit" / "unlit.db"` with plain `sqlite3`, whose foreign keys are off by default, so the
  `cards.parent_id` may name a card that does not exist. Do not use `w.app.run_store.connect()`: it turns foreign keys
  on and the `UPDATE` would fail.
- `test_a_card_whose_branch_does_not_fit_the_base_is_refused_before_the_clock_is_read` calls `a_repository` before
  `a_board()`, so `wired` finds `REPO` and does not make it again.

- [ ] **Step 4: Run the file**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_card_preflight_service.py`
Expected: `31 passed`, no test over 1 s (the slowest are the four claim-holding tests, about 0.35 to 0.5 s).

- [ ] **Step 5: See each test fail for the right reason**

Flip one expectation at a time, run the one test with `-q`, read the failure, put it back:

| Test | Flip | Failure shows |
|---|---|---|
| `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` | expect `"master"` for `pre.base_branch` | `'main'` != `'master'` |
| `test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read[a root card]` | expect reads `1` | `0` != `1` |
| `test_a_card_another_live_run_claims_is_refused_leaving_nothing_written[another run]` | delete the `claimed(...)` line | `DID NOT RAISE <class '...ClaimedError'>` |
| `test_a_board_refusal_leaves_nothing_behind[a parent the board does not know]` | delete the `reparented(...)` line in `a_parent_the_board_does_not_know` | `DID NOT RAISE <class '...BoardError'>` |
| `test_a_board_refusal_leaves_nothing_behind[the board down]` | expect `f"no card, issue, or document with id {UNKNOWN}"` | the real `no registered project at or above ...` text |
| `test_a_relative_root_is_refused_before_the_board_is_asked` | pass `root=REPO` | `BoardError` `no registered project ...` (the board is reached when the root is absolute) |
| `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read[a story with no subtask]` | expect title `"Story 1"` | the text names `Story 2` |
| `test_a_card_below_a_subtask_is_refused_leaving_nothing_written[a card two levels below a subtask names its own parent]` | expect parent `SUBTASK` | the text names `Deep card` |
| `test_a_parents_parent_the_board_does_not_show_is_a_board_error` | delete the `reparented(...)` line | `DID NOT RAISE <class '...BoardError'>` |
| `test_a_misplaced_card_is_refused_before_a_claim_is_asked[a story]` | expect `ClaimedError` in `refused(...)` | `CardShapeError` raised instead |
| `test_a_closed_story_is_refused_as_closed_before_its_shape_is_judged` | drop `status="merged"` from the story seed | the real `CardShapeError` propagates |
| `test_a_subtask_runs_whatever_status_its_story_and_milestone_show` | expect `"todo"` for `pre.parent.status` | `'merged'` != `'todo'` |
| `test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch` | expect `f"{PREFIX}/task-00000000"` | the real short id branch |
| `test_a_card_whose_branch_does_not_fit_the_base_is_refused_before_the_clock_is_read` | delete the `git(REPO, "branch", ...)` line | `DID NOT RAISE ...CardBranchError` |
| `test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read[merged]` | drop `status=status` from the subtask seed | `BoardError` for `UNKNOWN` propagates (the parent is read) |
| `test_a_done_card_can_be_run_again` | seed the subtask `status="merged"` | `ClosedCardError` propagates |
| `test_a_card_run_records_its_checker` | expect `None` for `pre.run_record.config.check` | `CheckConfig(...)` != `None` |

Put every expectation back; rerun Step 4: `31 passed`.

- [ ] **Step 6: Check nothing loses its last user**

Run: `grep -rlw "FakeRunsBoard\|FakeRunRecords\|FakeWorkflowSteps\|fitting_branches\|seed_story\|seed_milestone" tests | grep -v "tests/fakes/" | sort`
Expected: `tests/modules/runs/application/services/test_card_run_service.py` and `story_rig.py` among others, and not
`test_card_preflight_service.py`. Nothing is deleted; `LEGACY_RUNS` in `tests/architecture/test_fakes_are_edges.py` is
unchanged.

Run: `grep -rn "CF::" docs/project/engine-test-map/ | grep -o "CF::[a-z_0-9]*" | sort -u`
Expected: every name listed is a function of the new file (none is renamed), so no map row changes.

- [ ] **Step 7: Check the ids and the architecture tests**

Run:

```bash
uv run pytest --collect-only -q tests/modules/runs/application/services/test_card_preflight_service.py | grep :: > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt
timeout 300 uv run pytest -q tests/architecture
```

Expected: the diff shows exactly three lines, each `<`:
`...::test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read[a card whose parent id is empty]`,
`...::test_a_story_is_refused_before_a_third_card_or_the_clock_is_read[a story whose milestone's parent id is empty]`,
`...::test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read[Merged]`;
the architecture tests pass.

- [ ] **Step 8: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 9: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(runs): card_preflight_service runs the real code" -m "$(cat <<'MSG'
services/test_card_preflight_service.py runs over wired(...): the cards are on the real board,
a claim is a live lease the real store holds, a missing parent is a cards row whose parent_id
names no card, the board down is a board never made, and a misfit branch is a real git branch
that does not hold the stack base. No fake or helper loses its last user; LEGACY_RUNS is
unchanged; no engine-test-map row changes.

The code wins over the old test: the board-down message is the real one ("no registered
project at or above <repo>; run `unlit init` there"), and a preflight needs its repository
located first (the store's live_claim refuses otherwise), as its callers do.

Not observable over real code: the number of board reads and their folder (a success proves
the reads were in the repository; ordering is proven by state that would raise a later
refusal), "before a third card is read" for a story, and the clock read count of the claim
and misfit refusals (the store's liveness check reads the same clock).

Time: 31 tests in about 7 s, about 220 ms each (over 150 ms): wired(...) seeds the board
through the real CLI (about 100 ms) and the run store opens on locate/hold (about 100 to
200 ms); no test over 1 s.

Dropped: test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read[a card whose parent id is empty]: fake-only
Dropped: test_a_story_is_refused_before_a_third_card_or_the_clock_is_read[a story whose milestone's parent id is empty]: fake-only
Dropped: test_a_card_a_person_has_closed_is_refused_before_its_parent_or_the_clock_is_read[Merged]: moved to tests/modules/runs/application/logic/test_card_status.py::test_is_landed_means_merged_or_out_of_play_in_any_case[merged in upper case is landed]
MSG
)"
```

---

## Self-review against the card

- Deliverable (file over `wired(...)`, ids kept or named): Task 1 Steps 3, 7, 9; 31 kept, 3 under `Dropped:`.
- Recipe steps 1 to 9: Steps 1, 2, 3 (wiring and assertions moved together), 5 (flips), 6 (deletions checked), 7
  (ids and architecture), 8 and 9 (gates and commit).
- A fake or helper with no user left: checked in Step 6; none.
- Engine-test-map rows: checked in Step 6; no function is renamed.
- Time reported: Review Focus 5 and the commit body.
- No new fake of own code, no `#` comment, no wall clock, no edit of `wired.py`, `edges.py`, `unlit/`.
