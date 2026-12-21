# RC.60 tests(runs): base_only_lane_service, comment_outbox_service run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/runs/application/services/test_base_only_lane_service.py` and
`tests/modules/runs/application/services/test_comment_outbox_service.py` run the real code over `wired(...)` (real
`git` in the sandbox, cards on the real board, the real run store and outbox, `ScriptedAgent`, `FakeCommandRunner`),
every id kept or named under `Dropped:`.

**Architecture:** Each file gets its own small rig over `wired(...)` of `tests/modules/runs/application/wired.py`, as
`test_bases_service.py` and `test_run_comment_service.py` already do: a run recorded and held in the real store, the
services built from `w.app.ports.runs`. Every fake script becomes a real condition (listed per test below). One knob
is added to the `claude` edge (`ScriptedAgent`): a play that triggers a `StopSignal` while the agent runs, as a sibling
lane does in a real run.

**Tech Stack:** Python 3.12+, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`97c87832`, quoted below) is the spec; it binds the parent spec
`docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`,
read with `git show f649c345:<path>` (they are not in this tree).

---

## The card (the spec of this plan)

Card RC.60, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 60;
"The migration recipe".

**Deliverable:** the files below run the real code over `wired(...)`, with their ids kept or named under `Dropped:`;
a fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.

**Files (`tests/modules/runs/application/`), this card only:** `services/test_base_only_lane_service.py`,
`services/test_comment_outbox_service.py` (657 lines).

**Story G rules for each batch:**
- An assertion on `rig.records.calls` or a journal of the walker, the driver, the steps or the detacher becomes an
  assertion on what the store recorded, what the board holds (`Wired.posts()`), what the repository holds (a ref, a
  merge commit), or what an edge recorded (`agent.launches`, `fakes.commands.calls`).
- A scripted exception of `FakeSubtaskWalker` or `FakeWorkflowSteps` becomes the condition that makes the real code
  raise it; where no edge reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe (whole):**
1. Record the ids: `uv run pytest --collect-only -q <files> > /tmp/before.txt`.
2. Read each file: the fakes it reaches, what each row's `given` means as real state, which assertions read a fake.
3. Swap the wiring: `wired` from `tests.modules.runs.application.wired`; paths under `SANDBOX` (`REPO`, `DATA`). A
   missing `wired` keyword is added to `wired.py` in this task.
4. See each test fail for the right reason: flip the expected outcome of one row per `Result` variant (or one
   assertion per standalone test), run it, read the failure; put the expectation back. A row that passes flipped does
   not reach its path: fix its `given`.
5. Move the assertions onto the `Result`, a real read, or an edge fake's record.
6. Failures and cases that do not survive: injected at the edge; else a real condition in the sandbox; a case only a
   fake of own code could produce is deleted, listed as `Dropped: <id>: fake-only` or `Dropped: <id>: moved to <id>`.
7. Delete what nothing names: `grep -rlw <Fake> tests` per fake; a fake with no user left goes with its port test and
   its `LEGACY_RUNS` entry; a helper with no user left goes.
8. Check: `uv run pytest -q --durations=10 <files>`; diff the collected ids; `uv run pytest -q tests/architecture`.
9. Gates and commit: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`, then
   `git add -A tests docs/project/engine-test-map` and `git commit -m "tests(<module>): <files> run the real code" -m "Dropped: ..."`.

**Out of scope:** other Story G batches; other modules' tests; `tests/fakes/edges.py` and
`tests/fakes/scripted_agent.py` except a needed knob as its own small commit with a test; `tests/fakes/fake_board_port.py`;
`tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any behaviour change of `unlit`; `pytest-xdist`.

## Global Constraints

- Tests run real code and fake only the edges: `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, plus
  `Mock(spec=Reexec)` and the `ScriptedAgent` the launcher plays. Disk and SQLite are real, in the sandbox. No fake is
  added for `unlit`'s own code, disk or SQLite.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under
  `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- Run `uv run xarch where <path>` before creating any file. Nothing in `unlit/` changes (no bug found so far).
- No test reads or asserts on the wall clock. `tests/scenario/` and `tests/soak/` are not edited.
- Never loosen the profile, a guard, a gate or `tests/architecture/test_rules.py`.
- Where the card, the spec or this plan and the code disagree, the code wins: use the landed name or text, and say so
  in the commit body.
- Each commit carries the trailer `Plan-Hash: <the hash in your brief's ## plan_hash section>`.
- Gates at the end, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Stop a stuck test with `timeout 600 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. A row that passes over real code for the wrong reason (its `given` no longer reaches the path its id names). Every
   task below has a step-4 "flip one expectation and see it fail" step with the failure it must show.
2. A message the plan writes from reading the code (a board's `Outside` path, the `IsADirectoryError` text, the lease
   lost text) that the real code spells differently: the step-4 run shows the real text; the code wins, copy it.
3. State leaking between tests through the process-wide `ProcessLocks` registry: the board-lock row turns the lock file
   into a folder. The sandbox is emptied before every test; Task 2 step 6 runs the file twice in one process
   to show the next test takes the lock again.
4. A lost lease leaking out of the rig's `with records.hold(...)` exit after another holder's row replaced ours: Task
   2 runs both lost-lease tests and the next test in one process; leaving the hold must not raise.
5. The suite growing slow: both files run over real `git` and SQLite; Task 2 and Task 3 each record `--durations`
   and report any test over 1 s and the file average.

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `tests/fakes/scripted_agent.py` | modify | gains the play `Stops(stop, story)` |
| `tests/modules/harness/application/test_scripted_agent.py` | modify | one test for `Stops` (the agent's tests live here, not in `tests/acceptance/test_edges.py`: the code wins) |
| `tests/modules/runs/application/services/test_comment_outbox_service.py` | rewrite | the outbox over the real store and board |
| `tests/modules/runs/application/services/test_base_only_lane_service.py` | rewrite | the base-only lane over real `git`, walker, store and board |
| `docs/project/engine-test-map/test_comments.md`, `test_orchestrate.md`, `README.md`, `replay.md` | modify | rows naming the tests that change or go |

No fake loses its last user in this card: `FakeOutboxRecords`, `FakeRunsBoard`, `FakeSubtaskWalker`,
`FakeWorkflowSteps` and `FakeRunRecords` are still used by `story_rig.py`, `test_lane_service.py`,
`test_supervise_service.py` and others (checked with `grep -rlw`); `LEGACY_RUNS` stays as it is.

---

### Task 1: `ScriptedAgent` plays `Stops`

**Files:**
- Modify: `tests/fakes/scripted_agent.py` (the play dataclasses near line 52-80, `ScriptedAgent.play` near line 128)
- Test: `tests/modules/harness/application/test_scripted_agent.py`

**Interfaces:**
- Produces: `tests.fakes.scripted_agent.Stops(stop: StopSignal, story: str)`, a member of `Play`. Played on a launch, it
  calls `stop.trigger(story)` first, then acts exactly as `Passes()` (its `stdout_path` line says `passes`).

- [ ] **Step 1: Write the failing test**

Add `Stops` to the import list from `tests.fakes.scripted_agent` and `from unlit.kernel.stop import StopSignal` to
`tests/modules/harness/application/test_scripted_agent.py`, then add after
`test_an_ended_play_writes_nothing_and_answers_its_outcome`:

```python
def test_a_stopping_play_triggers_the_stop_then_passes() -> None:
    argv, _, result = _brief()
    stop = StopSignal()

    outcome = ScriptedAgent({"review": [Stops(stop, "s7")]}).play(argv, CWD, LOG)

    assert (stop.triggered, stop.primary) == (True, "s7")
    assert _read(result) == PASSING
    assert outcome == Outcome(argv, 0, False, 0.0, LOG)
    assert LOG.read_text(encoding="utf-8") == "scripted agent: review passes\n"
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/harness/application/test_scripted_agent.py::test_a_stopping_play_triggers_the_stop_then_passes`
Expected: FAIL at collection with `ImportError: cannot import name 'Stops'`.

- [ ] **Step 3: Implement**

In `tests/fakes/scripted_agent.py` add the import `from unlit.kernel.stop import StopSignal` (after the
`unlit.modules.harness...` imports, sorted as ruff wants), add after the `Ends` dataclass:

```python
@dataclass(frozen=True)
class Stops:
    """Trigger `stop` for `story`, as a sibling lane does while this agent runs, then act as `Passes`."""

    stop: StopSignal
    story: str
```

change the union to

```python
Play = Passes | Answers | Garbles | Ends | Stops
"""What the agent does on one launch."""
```

and in `ScriptedAgent.play`, right after `chosen = _chosen(self.plays.get(phase, ()), launch)`, add:

```python
        if isinstance(chosen, Stops):
            chosen.stop.trigger(chosen.story)
```

(The `else` branch already treats any play that is not `Answers` as passing, with verb `passes`.) In the
`ScriptedAgent.play` docstring, change "`Passes`, `Answers` and `Garbles` write the result file" to "`Passes`,
`Answers`, `Garbles` and `Stops` write the result file", and add the sentence "A `Stops` launch triggers its stop for
its story first, then plays as `Passes`." after the `Ends` sentence.

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run xarch where tests/fakes/scripted_agent.py && uv run pytest -q tests/modules/harness/application/test_scripted_agent.py tests/architecture`
Expected: all PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/fakes/scripted_agent.py tests/modules/harness/application/test_scripted_agent.py
git commit -m "tests(fakes): a scripted agent's play can trigger a stop while it runs" \
  -m "Stops(stop, story) triggers the stop for the story, then passes: the stop a sibling lane triggers while an agent runs. The agent's tests live in tests/modules/harness/application/test_scripted_agent.py, so the knob's test goes there." \
  -m "Plan-Hash: <the hash in your brief's ## plan_hash section>"
```

---

### Task 2: `test_comment_outbox_service.py` runs the real code

**Files:**
- Rewrite: `tests/modules/runs/application/services/test_comment_outbox_service.py`
- Modify: `docs/project/engine-test-map/test_comments.md` (rows near lines 110-125, `## Added` near line 126),
  `docs/project/engine-test-map/README.md` (row of `test_comments.md` near line 1408, sentence near line 1438),
  `docs/project/engine-test-map/replay.md` (line 53)

**Interfaces:**
- Consumes: `wired(cards=..., recorded=..., now=..., initialized=...)`, `CardSeed`, `RunSeed`, `Wired`, `a_lease_row`
  of `tests/modules/runs/application/wired.py`; `w.app.ports.runs.outbox` / `.board` / `.records`;
  `w.app.run_store.connect()` (rows have `sqlite3.Row` access); `DATA`, `REPO`, `SANDBOX` of `tests/fakes/edges.py`.
- Produces: nothing other tasks use.

**Real conditions in place of the fakes' scripts** (read before writing):

| Fake script | Real condition |
|---|---|
| `FakeRunsBoard.board.add_card` | `CardSeed(title)` through `wired`; ids are minted, so rows are written with titles and the rig translates (`Rig.real` / `Rig.named`) |
| `board.add_comment(..., comment_id=)` | `ports.board.comment_add(...)`; the minted id is labelled (`c-prior`, ...) for the rows |
| `runs_board.down = True` | the flush is asked for `ELSEWHERE`, a sandbox folder with no board above it: the board answers `no registered project at or above <path>; run \`unlit init\` there` |
| `lock_error` kind `OSError` | the board's lock file is made a folder: opening it raises `IsADirectoryError` (an `OSError`), refused by the harness as kind `IsADirectoryError` |
| `lock_error` kind `LockTimeoutError` | none: the lock waits 600 s of real time (`ProcessLocks` in `bootstrap/app.py` builds it with `time.monotonic`/`time.sleep`) — fake-only |
| `failing(card)` | none apart from a card the board lacks, which the row `a card gone from the board is a counted failure` already is — moved |
| `records.errors["enqueue_comment"] = [LeaseLost]` | another holder's lease row written over ours (`a_lease_row`): the fenced write raises the store's `LeaseLostError` |
| `records.errors["enqueue_comment"] = [RecordsRefusedError]` | the enqueue made with no run held: `NoRunOpenError` |
| `records.errors["mark_comment_posted"] = [LeaseLost]` | the lease taken over after the enqueue: the post lands, the mark raises `LeaseLostError` |
| `records.errors["mark_comment_posted"] = [RecordsRefusedError]` | the flush made after the hold is left: the post lands, the mark is refused `NoRunOpenError` (a busy store is not used: the store's `BusyRetry` sleeps real time) |
| `records.errors["mark_comment_posted"] = [Crash]` | the state a crash there leaves: the comment on the board, its row pending; the crash itself is not reproducible |
| `records.errors["pending_comments"]` | none (no store condition makes the read refuse; RC.54 dropped the same case) — fake-only |
| `records.calls` with the lock witness | none: the store does not see the board lock — fake-only |
| `clock.reads` | `posted_at` read from the store (the clock's `NOW`, an hour after every enqueue time); `clock.reads` only where nothing else reads the clock |

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_comment_outbox_service.py > /tmp/rc60-outbox-before.txt; wc -l /tmp/rc60-outbox-before.txt`
Expected: 30 test lines (plus the summary lines).

- [ ] **Step 2: Check where the file may import from**

Run: `uv run xarch where tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: may import its module's `application/services/`, `application/logic/`, `domain/`, `kernel/`, `bootstrap/`,
`tests/fakes/`, `tests/modules/runs/`. (So the store's `LeaseLostError` is not imported: it is matched by type name.)

- [ ] **Step 3: Rewrite the file**

Replace the whole of `tests/modules/runs/application/services/test_comment_outbox_service.py` with:

```python
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, RunSeed, Wired, a_lease_row, wired
from tests.modules.runs.builders import a_run
from unlit.modules.runs.application.logic.comments import compose_canceled, key
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.claims import LeaseHolder
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import RecordsRefusedError

RUN = "20261203T120000Z-0000000a"
OTHER_RUN = "20261203T115900Z-0000beef"
CARD = "card-476f1040"
START = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
NOW = datetime(2026, 12, 3, 13, 0, tzinfo=UTC)
BRANCH = "m12/task-x-476f1040"
RELAUNCH = "unlit run --milestone ms-21f4cf06"
ELSEWHERE = SANDBOX / "elsewhere"
BOARD_LOCK = "BOARD_LOCK"
TAKEN_OVER = LeaseHolder(run_id=RUN, pid=1, host="another-host", heartbeat_at=NOW)
LOST = f"this process lost the lease of run {RUN!r}: pid 1 on another-host holds it now"
NO_RUN = (
    "NoRunOpenError: this process holds no run to record into: a run's records are written by the process that runs it"
)


@dataclass
class Rig:
    """One test's program over `wired`, with the outbox service it builds. Rows are written with card titles: `real`
    puts each seeded title's card id in place of the title, `named` puts it back and writes each of `names` (a real
    text) as its label. `labels` names the board comments a step added before the flush; `where` is the folder the
    flush asks for."""

    w: Wired
    service: CommentOutboxService
    where: Path = REPO
    names: dict[str, str] = field(default_factory=dict)
    labels: dict[str, str] = field(default_factory=dict)

    def card(self, title: str) -> str:
        return self.w.ids.get(title, title)

    def real(self, text: str) -> str:
        for title, card_id in self.w.ids.items():
            text = text.replace(title, card_id)
        return text

    def named(self, text: str) -> str:
        for title, card_id in self.w.ids.items():
            text = text.replace(card_id, title)
        for real, name in self.names.items():
            text = text.replace(real, name)
        return text

    def translated(self, written: Comment) -> Comment:
        return Comment(card_id=self.card(written.card_id), key=self.real(written.key), body=self.real(written.body))


@dataclass(frozen=True)
class Cards:
    """The cards a rig seeds on the board, by title."""

    titles: tuple[str, ...]


Step = Callable[[Rig], None]


@contextmanager
def a_rig(*steps: Cards | Step) -> Iterator[Rig]:
    """A board in `REPO` holding the titles of every `Cards`, the runs `RUN` and `OTHER_RUN` recorded, the clock at
    `NOW`, and `RUN` held for the whole `with`; each other step applied in order."""
    titles = [title for step in steps if isinstance(step, Cards) for title in step.titles]
    recorded = [RunSeed(a_run().model_copy(update={"id": run_id, "repo_dir": REPO})) for run_id in (RUN, OTHER_RUN)]
    w = wired(cards=[CardSeed(title) for title in titles], recorded=recorded, now=NOW, initialized=True)
    ports = w.app.ports.runs
    ports.records.locate(REPO)
    each = Rig(w, CommentOutboxService(ports.outbox, ports.board, w.fakes.clock))
    with ports.records.hold(RUN, ()):
        for step in steps:
            if not isinstance(step, Cards):
                step(each)
        yield each


def at(minutes: int) -> datetime:
    return START + timedelta(minutes=minutes)


def comment(card_id: str, event: str, run_id: str = RUN) -> Comment:
    comment_key = key(run_id, card_id, event)
    return Comment(card_id=card_id, key=comment_key, body=f"unlit · {event} · run {run_id}\nunlit-key: {comment_key}")


def legacy_cancel(card_id: str) -> Comment:
    comment_key = key(RUN, card_id, "cancelled")
    body = "\n".join([f"unlit · cancelled · run {RUN}", f"branch: {BRANCH}", f"relaunch: `{RELAUNCH}`",
                      f"unlit-key: {comment_key}"])
    return Comment(card_id=card_id, key=comment_key, body=body)


def current_cancel(card_id: str) -> Comment:
    return compose_canceled(run_id=RUN, card_id=card_id, before_phase=None, branch=BRANCH, relaunch=RELAUNCH)


def cards(*titles: str) -> Cards:
    return Cards(titles)


def queued(queued_comment: Comment, minutes: int, run_id: str = RUN) -> Step:
    def seed(each: Rig) -> None:
        each.service.enqueue(each.translated(queued_comment), run_id=run_id, now=at(minutes))
    return seed


def on_board(title: str, body: str, label: str, author: str = "a person") -> Step:
    def seed(each: Rig) -> None:
        added = each.w.app.ports.runs.board.comment_add(each.card(title), each.real(body), author=author, repo_dir=REPO)
        each.labels[added] = label
    return seed


def down(each: Rig) -> None:
    ELSEWHERE.mkdir(exist_ok=True)
    each.where = ELSEWHERE


def lock_refused(each: Rig) -> None:
    with each.w.app.ports.runs.board.write_lock(REPO):
        pass
    [lock] = DATA.rglob("*.board.lock")
    lock.unlink()
    lock.mkdir()
    each.names[str(lock)] = BOARD_LOCK


def failures(record_key: str, count: int) -> Step:
    def seed(each: Rig) -> None:
        for _ in range(count):
            each.w.app.ports.runs.outbox.record_comment_failure(each.real(record_key))
    return seed


def rows(each: Rig) -> list[tuple]:
    """Each outbox row of the store, in the order queued: its key, state, failures, and comment id, an id a step put
    on the board written as its label and any other as `NEW`."""
    with each.w.app.run_store.connect() as connection:
        found = connection.execute(
            "SELECT key, state, failed_attempts, comment_id FROM board_comments ORDER BY rowid"
        ).fetchall()
    return [
        (each.named(row["key"]), row["state"], row["failed_attempts"],
         None if row["comment_id"] is None else each.labels.get(row["comment_id"], NEW))
        for row in found
    ]


def stored(each: Rig, *columns: str) -> list[tuple]:
    """The named columns of every outbox row, in the order queued; a `*_at` column read as a datetime, text named."""
    with each.w.app.run_store.connect() as connection:
        found = connection.execute(f"SELECT {', '.join(columns)} FROM board_comments ORDER BY rowid").fetchall()
    return [
        tuple(
            datetime.fromisoformat(row[column]) if column.endswith("_at") and row[column] is not None
            else each.named(row[column]) if isinstance(row[column], str) else row[column]
            for column in columns
        )
        for row in found
    ]


def board_posts(each: Rig) -> list[tuple[str, str, str, str]]:
    """Every comment on a seeded card that no step put there, in the order the board added them, as
    `("comment_add", title, body, author)`."""
    board = each.w.app.ports.runs.board
    added = [
        (UUID(found.id), title, found.body, found.author)
        for title, card_id in each.w.ids.items()
        for found in board.comment_list(card_id, repo_dir=REPO)
        if found.id not in each.labels
    ]
    return [("comment_add", title, each.named(body), author) for _, title, body, author in sorted(added)]


def outcome(each: Rig, warnings: list[str]) -> tuple:
    """What a flush left: its warnings, the comments it put on the board, and the outbox rows."""
    return [each.named(warning) for warning in warnings], board_posts(each), rows(each)


def raised_by(call: Callable[[], object]) -> BaseException:
    try:
        call()
    except BaseException as error:
        return error
    raise AssertionError("nothing was raised")


A = comment("card-a", "done")
B = comment("card-b", "done")
C = comment("card-c", "done")
OTHER = comment("card-a", "done", run_id=OTHER_RUN)
DOWN = f"no registered project at or above {ELSEWHERE}; run `unlit init` there"
NEW = "new"


def posted(posted_comment: Comment) -> tuple[str, str, str, str]:
    return ("comment_add", posted_comment.card_id, posted_comment.body, "unlit")


def will_retry(failed: Comment, attempt: int, error: str) -> str:
    return (f"board comment {failed.key} on card {failed.card_id} not posted (attempt {attempt} of 3), will retry:"
            f" {error}")


def abandoned(failed: Comment, attempts: int, error: str) -> str:
    return f"board comment {failed.key} on card {failed.card_id} abandoned after {attempts} failed attempts: {error}"


ROWS = [
    pytest.param((cards("card-a", "card-b", "card-c"), queued(B, 2), queued(C, 3), queued(A, 1)), {},
                 ([], [posted(A), posted(B), posted(C)], [(B.key, "posted", 0, NEW), (C.key, "posted", 0, NEW),
                                                          (A.key, "posted", 0, NEW)]),
                 id="pending comments are posted oldest first as unlit"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1)), {"run_id": RUN, "card_ids": ["card-b"]},
                 ([], [posted(B)], [(A.key, "pending", 0, None), (B.key, "posted", 0, NEW)]),
                 id="the card filter keeps only the cards named"),
    pytest.param((cards("card-a"), queued(A, 0), queued(OTHER, 1, run_id=OTHER_RUN)), {"run_id": OTHER_RUN},
                 ([], [posted(OTHER)], [(A.key, "pending", 0, None), (OTHER.key, "posted", 0, NEW)]),
                 id="the run filter keeps only that run's comments"),
    pytest.param((cards("card-a"), queued(A, 0)), {"card_ids": []},
                 ([], [], [(A.key, "pending", 0, None)]),
                 id="an empty card filter posts nothing"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body + "\n\n  ", "c-prior")), {},
                 ([], [], [(A.key, "posted", 0, "c-prior")]),
                 id="a comment already posted with trailing whitespace is reused"),
    pytest.param((cards(CARD), queued(current_cancel(CARD), 0), on_board(CARD, legacy_cancel(CARD).body, "c-legacy")),
                 {}, ([], [], [(current_cancel(CARD).key, "posted", 0, "c-legacy")]),
                 id="a legacy cancel comment already on the board is reused"),
    pytest.param((cards("card-a"), queued(A, 0),
                  on_board("card-a", A.body + f"\nunlit-key: {RUN}/card-a/other", "c-other"),
                  on_board("card-a", f"see unlit-key: {A.key} quoted\nthanks", "c-quote")), {},
                 ([], [posted(A)], [(A.key, "posted", 0, NEW)]),
                 id="a comment ending in another key or quoting the marker is not a match"),
    pytest.param((cards("card-a"), queued(A, 0), on_board("card-a", A.body, "c-first"),
                  on_board("card-a", A.body, "c-second")), {},
                 ([], [], [(A.key, "posted", 0, "c-first")]),
                 id="the first matching comment wins"),
    pytest.param((cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down), {},
                 ([will_retry(A, 1, DOWN), will_retry(B, 1, DOWN)], [],
                  [(A.key, "pending", 1, None), (B.key, "pending", 1, None)]),
                 id="a board that is down leaves every comment pending with one warning each"),
    pytest.param((cards("card-a"), queued(A, 0), failures(A.key, 2), down), {},
                 ([abandoned(A, 3, DOWN)], [], [(A.key, "abandoned", 3, None)]),
                 id="the third failure abandons the comment with one warning"),
    pytest.param((cards("card-a"), queued(A, 0), failures(A.key, 3)), {},
                 ([], [], [(A.key, "abandoned", 3, None)]),
                 id="an abandoned comment is never posted"),
    pytest.param((cards("card-b"), queued(A, 0), queued(B, 1)), {},
                 ([will_retry(A, 1, "no entity with id card-a")], [posted(B)],
                  [(A.key, "pending", 1, None), (B.key, "posted", 0, NEW)]),
                 id="a card gone from the board is a counted failure"),
    pytest.param((cards("card-a"), queued(A, 0), lock_refused), {},
                 ([will_retry(A, 1, f"[Errno 21] Is a directory: '{BOARD_LOCK}'")], [], [(A.key, "pending", 1, None)]),
                 id="a refused board lock is a counted board failure"),
]


@pytest.mark.parametrize("given, when, then", ROWS)
def test_flush(given, when, then):
    with a_rig(*given) as each:
        asked = dict(when)
        if asked.get("card_ids") is not None:
            asked["card_ids"] = [each.card(title) for title in asked["card_ids"]]
        assert outcome(each, each.service.flush(each.where, **asked)) == then


def test_enqueue_queues_one_pending_row_per_key():
    with a_rig(queued(A, 0)) as each:
        each.service.enqueue(Comment(card_id=A.card_id, key=A.key, body="another body"), run_id=RUN, now=at(1))
        assert stored(each, "key", "body", "state", "created_at") == [(A.key, A.body, "pending", at(0))]


def test_a_legacy_queued_cancel_comment_is_not_queued_again():
    with a_rig(queued(legacy_cancel(CARD), 0)) as each:
        each.service.enqueue(current_cancel(CARD), run_id=RUN, now=at(1))
        assert stored(each, "key", "body") == [(current_cancel(CARD).key, legacy_cancel(CARD).body)]


@pytest.mark.parametrize("held, refused", [
    pytest.param(True, ("LeaseLostError", LOST), id="a lost lease"),
    pytest.param(False, ("RecordsRefusedError", NO_RUN), id="a store refusal"),
])
def test_enqueue_on_a_refusing_store_raises_and_writes_no_row(held, refused):
    def enqueue() -> None:
        each.service.enqueue(A, run_id=RUN, now=at(0))

    with a_rig() as each:
        if held:
            a_lease_row(each.w, TAKEN_OVER)
            error = raised_by(enqueue)
    if not held:
        error = raised_by(enqueue)
    assert ((type(error).__name__, str(error)), rows(each)) == (refused, [])


def test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now():
    with a_rig(cards("card-a", "card-b"), queued(A, 0), queued(B, 1)) as each:
        each.service.flush(REPO)
        board = each.w.app.ports.runs.board
        ids = [found.id for title in ("card-a", "card-b")
               for found in board.comment_list(each.card(title), repo_dir=REPO)]
        assert stored(each, "comment_id", "posted_at") == [(ids[0], NOW), (ids[1], NOW)]


def test_flush_calls_the_board_only_under_its_write_lock_once_per_row():
    with a_rig(cards("card-a", "card-b"), queued(A, 0), queued(B, 1)) as each:
        first = each.service.flush(REPO)
        again = each.service.flush(REPO)
        assert (first, again, board_posts(each), [row[1] for row in rows(each)]) == (
            [], [], [posted(A), posted(B)], ["posted", "posted"],
        )


def test_flush_with_nothing_pending_never_touches_the_board():
    with a_rig(cards("card-a")) as each:
        reads = each.w.fakes.clock.reads
        assert each.service.flush(REPO) == []
        assert (board_posts(each), rows(each), each.w.fakes.clock.reads) == ([], [], reads)


def test_a_crash_between_post_and_mark_never_double_posts():
    with a_rig(cards("card-a"), queued(A, 0), on_board("card-a", A.body, "c-crashed", author="unlit")) as each:
        assert each.service.flush(REPO) == []
        assert (rows(each), board_posts(each), each.w.posts()) == (
            [(A.key, "posted", 0, "c-crashed")], [], {"card-a": [each.real(A.body)]},
        )


def test_board_down_leaves_rows_pending_then_posts_them_later():
    with a_rig(cards("card-a", "card-b"), queued(A, 0), queued(B, 1), down) as each:
        assert len(each.service.flush(each.where)) == 2
        assert each.service.flush(REPO) == []
        assert ([(row[1], row[2]) for row in rows(each)], board_posts(each)) == (
            [("posted", 1), ("posted", 1)], [posted(A), posted(B)],
        )


def test_three_failures_abandon_a_row_with_one_warning_each_flush():
    with a_rig(cards("card-a"), queued(A, 0), down) as each:
        warnings = [[each.named(warning) for warning in each.service.flush(each.where)] for _ in range(3)]
        after = each.service.flush(REPO)
        assert warnings == [[will_retry(A, 1, DOWN)], [will_retry(A, 2, DOWN)], [abandoned(A, 3, DOWN)]]
        assert (after, board_posts(each), rows(each)) == ([], [], [(A.key, "abandoned", 3, None)])


def test_a_lost_lease_while_marking_propagates_and_counts_no_failure():
    with a_rig(cards("card-a"), queued(A, 0)) as each:
        a_lease_row(each.w, TAKEN_OVER)
        error = raised_by(lambda: each.service.flush(REPO))
        assert ((type(error).__name__, str(error)), rows(each), board_posts(each)) == (
            ("LeaseLostError", LOST), [(A.key, "pending", 0, None)], [posted(A)],
        )


def test_a_store_refusal_while_marking_propagates_and_counts_no_failure():
    with a_rig(cards("card-a"), queued(A, 0)) as each:
        pass
    with pytest.raises(RecordsRefusedError) as raised:
        each.service.flush(REPO)
    assert ((raised.value.kind, str(raised.value)), rows(each), board_posts(each)) == (
        ("NoRunOpenError", NO_RUN), [(A.key, "pending", 0, None)], [posted(A)],
    )
```

Notes for the engineer:
- `test_a_store_refusal_while_reading_propagates_before_the_board_is_touched`,
  `test_a_failure_is_counted_after_the_lock_is_left`, `test_a_board_lock_timeout_reaches_no_board_operation` and the
  rows `a board lock timeout is a counted board failure` and `one failing card does not block the others` are gone on
  purpose (see the `Dropped:` lines in step 9).
- `ruff` may flag `f"SELECT {', '.join(columns)} ..."` (`S608`): the columns are literals of this file. If it does,
  replace `stored(...)` with one function per column set, `queued_rows(each)` reading
  `SELECT key, body, state, created_at` and `marked(each)` reading `SELECT comment_id, posted_at`, each mapping as
  `stored` does. Do not add a `noqa`.

- [ ] **Step 4: Run the file; see every test pass**

Run: `timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: 25 passed. Where a message differs from the code's, the code wins — read the failure and copy the real
text: `DOWN` may name `ELSEWHERE` resolved (`ELSEWHERE.resolve()`); the lock row may name the lock with another
spelling (then add that spelling to `each.names` in `lock_refused`); the lease text is the store's
`LeaseLostError` message.

- [ ] **Step 5: See each path fail for the right reason, then put it back**

One at a time, change and run, read the failure, undo:
1. Row `a board that is down ...`: change `DOWN` to `"x"` — the failure must show the real `no registered project at
   or above ...` warnings.
2. Row `a refused board lock ...`: change `"pending", 1` to `"pending", 0` — the failure must show one failure counted
   and the `Is a directory` warning.
3. Row `a card gone from the board ...`: change `[posted(B)]` to `[]` — the failure must show card-b's real comment.
4. Row `the first matching comment wins`: change `"c-first"` to `"c-second"`.
5. `test_enqueue_on_a_refusing_store_raises_and_writes_no_row[a lost lease]`: change `"LeaseLostError"` to `"x"`.
6. `test_a_store_refusal_while_marking_...`: change `"NoRunOpenError"` to `"x"`.
7. `test_a_lost_lease_while_marking_...`: change `[posted(A)]` to `[]` — must show the comment the post left.
8. `test_a_crash_between_post_and_mark_never_double_posts`: delete the `on_board(...)` step — must show a NEW post.
9. `test_each_posted_comment_is_marked_with_its_id_and_the_clock_s_now`: change `NOW` to `at(0)`.

Run each with `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py -k "<id words>"`.
Expected: FAIL with the real outcome shown; after the undo, PASS.

- [ ] **Step 6: Check nothing leaks between tests**

Run the file twice in one process:
`timeout 600 uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py tests/modules/runs/application/services/test_comment_outbox_service.py`
Expected: all pass both times (the board lock folder of one test does not reach the next; leaving a hold whose lease
was taken over raises nothing). If leaving the hold raises after `a_lease_row`, stop and report it: it is a finding of
the store, not something to hide in the rig.

- [ ] **Step 7: Diff the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_comment_outbox_service.py > /tmp/rc60-outbox-after.txt; diff /tmp/rc60-outbox-before.txt /tmp/rc60-outbox-after.txt`
Expected: exactly these lines gone, nothing added (apart from the summary count line):
```
test_flush[a board lock timeout is a counted board failure]
test_flush[one failing card does not block the others]
test_a_board_lock_timeout_reaches_no_board_operation
test_a_failure_is_counted_after_the_lock_is_left
test_a_store_refusal_while_reading_propagates_before_the_board_is_touched
```

- [ ] **Step 8: Update the test map**

In `docs/project/engine-test-map/test_comments.md`, `## Tests`, replace these rows (find each by its first cell):

```
| `test_enqueue_on_a_taken_over_store_raises_and_writes_no_row:870` | reshaped | `F::test_enqueue_on_a_refusing_store_raises_and_writes_no_row` | the lease is taken over by another holder's row in the store; a second row enqueues with no run held |
| `test_flush_calls_the_board_only_under_its_write_lock_once_per_row:989` | reshaped | `F::test_flush_calls_the_board_only_under_its_write_lock_once_per_row` | each row posted once, a second flush posts nothing; the lock itself is not observable over the real board |
| `test_a_crash_between_post_and_mark_never_double_posts:1037` | reshaped | `F::test_a_crash_between_post_and_mark_never_double_posts` | the state the crash leaves: the comment on the board, its row pending |
| `test_a_board_lock_timeout_is_a_counted_board_failure:1141` | reshaped | `F::test_flush` | row `a refused board lock is a counted board failure`; a timeout needs the lock's real 600 s wait, so its own row is dropped |
| `test_one_failing_card_does_not_block_the_others:1182` | reshaped | `F::test_flush` | row `a card gone from the board is a counted failure` |
| `test_a_lost_lease_while_marking_propagates_and_counts_no_failure:1198` | carried | `F::test_a_lost_lease_while_marking_propagates_and_counts_no_failure` | the lease is taken over by another holder's row in the store |
```

and change the last cell of `test_enqueue_queues_one_pending_row_per_key:821` from `over \`FakeOutboxRecords\`` to
`over the real store`. In `## Added`, delete the two bullets that start
`- \`F::test_a_failure_is_counted_after_the_lock_is_left\`` and
`- \`F::test_a_store_refusal_while_reading_propagates_before_the_board_is_touched\`` (each with its continuation
line), and replace the bullet of `F::test_a_store_refusal_while_marking_propagates_and_counts_no_failure` with:

```
- `F::test_a_store_refusal_while_marking_propagates_and_counts_no_failure`: the store refuses `mark_comment_posted`
  (`NoRunOpenError`, no run held), nothing counted, the comment left on the board.
```

and the bullet of `F::test_flush`, row `a refused board lock is a counted board failure` with:

```
- `F::test_flush`, row `a refused board lock is a counted board failure`: a `BoardLockError` of the harness's refusal
  (the lock file is a folder, `IsADirectoryError`) is counted with one warning (the deviation).
```

In `docs/project/engine-test-map/README.md`, the row of `[test_comments.md](test_comments.md)`: count the bullets now
under `## Added` of `test_comments.md` and write that number in the last column (it was 19; expected 17). In the same
file near line 1438 and in `docs/project/engine-test-map/replay.md` line 53, change "proved against `FakeBoardPort` by"
to "proved against the real board by".

Run: `uv run pytest -q tests/architecture`
Expected: PASS.

- [ ] **Step 9: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Then:

```bash
git add -A tests/modules/runs/application/services/test_comment_outbox_service.py docs/project/engine-test-map
git commit -m "tests(runs): comment_outbox_service runs the real code" \
  -m "The outbox is the real store's, the board the real board in the sandbox repository; rows are written with card titles and translated to the minted ids. A board that is down is a flush asked for a folder with no board above it; a refused board lock is the lock file made a folder (IsADirectoryError); a card gone is a card the board lacks; a lost lease is another holder's lease row written over ours; a store refusal is a write with no run held; the crash between post and mark is the state it leaves. Marks read posted_at from the store." \
  -m "Time: <the --durations=10 lines over 1 s, and the file's average per test, from step 4>" \
  -m "Dropped: tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush[a board lock timeout is a counted board failure]: fake-only (the board lock waits 600 s of real time; no edge shortens it)
Dropped: tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush[one failing card does not block the others]: moved to tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush[a card gone from the board is a counted failure]
Dropped: tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_board_lock_timeout_reaches_no_board_operation: moved to tests/modules/runs/application/services/test_comment_outbox_service.py::test_flush[a refused board lock is a counted board failure]
Dropped: tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_failure_is_counted_after_the_lock_is_left: fake-only (the store does not see the board lock)
Dropped: tests/modules/runs/application/services/test_comment_outbox_service.py::test_a_store_refusal_while_reading_propagates_before_the_board_is_touched: fake-only (no store condition makes pending_comments refuse)" \
  -m "Plan-Hash: <the hash in your brief's ## plan_hash section>"
```

---

### Task 3: `test_base_only_lane_service.py` runs the real code

**Files:**
- Rewrite: `tests/modules/runs/application/services/test_base_only_lane_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (rows near lines 896 and 955),
  `docs/project/engine-test-map/README.md` (row of `test_orchestrate.md` near line 1409)

**Interfaces:**
- Consumes: `Stops(stop, story)` from Task 1; `wired`, `CardSeed`, `Wired`, `a_repository`, `git` of `wired.py`;
  `a_run`, `a_story_plan`, `a_card_uuid` of `tests/modules/runs/builders.py`; `a_result` of
  `tests/fakes/fake_command_runner.py`; `worktree_for` of `unlit.modules.runs.application.logic.worktree_path`;
  `resolver_card_id`, `no_tips_message` of `unlit.modules.runs.application.logic.merged_base`.
- Produces: nothing other tasks use.

**Real conditions in place of the fakes' scripts:**

| Fake script | Real condition |
|---|---|
| `refs={B: False}` | a tip `m7/gone` that no branch has |
| `verdict=SuiteVerdict("failed", RED)` | `FakeCommandRunner` answers `pytest` with exit 1 |
| `merges={B: CONFLICT}` | tips `m7/a` and `m7/b`, which change the same lines of `src/app.py` and `README.md` |
| `walker=False` | `BasesService` built with no walker |
| `ends=[PARKED]` | the resolver's `resolve` play is `Stops(stop, OTHER_STORY)`: the stop fires while it runs, the walk stops before `verify` |
| `ends=[DONE]` | the resolver passes (the `ScriptedAgent` keeps both sides and commits the merge) |
| `ensured=WorkflowStepError` | a file where the base's worktree goes |
| `ensured=KeyboardInterrupt` | the suite command raises `KeyboardInterrupt` at the `FakeCommandRunner` edge |
| `resolved={"MERGE_HEAD": None}` + a checkpoint | a first build stopped before its resolver ran, leaving its conflict in `WT` and a parked checkpoint |
| `ends=[SubtaskWalkError]` | none: the real walker raises it only for the workflow's `WalkRefused`, a wiring fault — fake-only (as RC.58 dropped it for `test_bases_service.py`) |
| `outbox.errors["pending_comments"]` | none (RC.54 dropped the same case) — fake-only |
| `rig.board.lock_error` | the story's card is not on the board: `no entity with id <id>` |
| journal | what the build left: the base's worktree, its merge commits, the agent phases launched, the subtasks recorded under the story `bases`, the folders the suite ran in |

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_base_only_lane_service.py > /tmp/rc60-lane-before.txt; wc -l /tmp/rc60-lane-before.txt`
Expected: 17 test lines (plus the summary lines).

- [ ] **Step 2: Check where the file may import from**

Run: `uv run xarch where tests/modules/runs/application/services/test_base_only_lane_service.py`
Expected: as Task 2 step 2.

- [ ] **Step 3: Rewrite the file**

Replace the whole of `tests/modules/runs/application/services/test_base_only_lane_service.py` with:

```python
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass

import pytest

from tests.fakes.edges import REPO
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Play, Stops
from tests.modules.runs.application.wired import CardSeed, Wired, a_repository, git, wired
from tests.modules.runs.builders import a_card_uuid, a_run, a_story_plan
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_base_failed
from unlit.modules.runs.application.logic.merged_base import no_tips_message, resolver_card_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.domain.errors import BaseFailed, WorkflowStepError
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

OTHER_STORY = "k"
STORY_TITLE = "story j"
BRANCH = "m7/base-j"
ROOT = RootPlan(kind="merged", branch=BRANCH, blockers=("a", "b"))
WT = worktree_for(REPO, BRANCH)
A, B, D = "m7/a", "m7/b", "m7/d"
GONE = "m7/gone"
J_TIP = "m7/j-tip"
BRANCHES = {
    A: ["src/app.py=a\n", "README.md=a\n"],
    B: ["src/app.py=b\n", "README.md=b\n"],
    D: ["d.txt=d\n"],
}
SUITE = ("uv run pytest",)
RED = a_result("1 failed", 1)
RED_DETAIL = "verification failed: uv run pytest — exit 1 — 1 failed"
RED_BASE = f"the merged base {BRANCH} failed its verification in {WT}: {RED_DETAIL}"
MISSING = a_card_uuid("ffffffff")
OTHER_CHECKPOINT = RunCheckpoint(
    run_id=a_run().id, card_id="base-other", seq=0, workflow="integrate", digest="0" * 64, reason="parked", agent={},
)
NO_RESOLVER = (
    f"conflict merging {B} into the merged base {BRANCH} (README.md, src/app.py): no resolver is available, so the merge"
    f" is left in progress in {WT} for a human"
)
FAILED_ENSURE = (
    f"WorkflowStepError: Preparing worktree (new branch '{BRANCH}')\nfatal: '{WT}' already exists"
    f" (argv=['-C', '{REPO}', 'worktree', 'add', '{WT}', '-b', '{BRANCH}', '{A}'], exit_code=128)"
)
OTHERS_OUTCOME = LaneOutcome(kind="done", story=OTHER_STORY, level=0)


@dataclass(frozen=True)
class Seen:
    """What the lane left: whether the base's worktree exists, the tips the base's branch holds a merge commit of
    (oldest first), the agent phases launched in order, the subtasks recorded under the story `bases`, and the folders
    the suite ran in."""

    cut: bool
    merges: tuple[str, ...]
    phases: tuple[str, ...]
    recorded: tuple[str, ...]
    suites: tuple[str, ...]


NOTHING = Seen(False, (), (), (), ())
CLEAN = Seen(True, (D,), (), (), (str(WT),))
CUT = Seen(True, (), (), (), ())


def resolved(j: str) -> Seen:
    """A base whose conflict with `B` the resolver finished and the suite verified, twice: the resolver's and the
    base's."""
    return Seen(True, (B,), ("resolve",), (resolver_card_id(j),), (str(WT), str(WT)))


@dataclass(frozen=True)
class Rig:
    w: Wired
    run: Run
    j: str
    bases: BasesService
    lane: BaseOnlyLaneService


@contextmanager
def a_rig(
    *,
    suite: object = None,
    plays: Mapping[str, Sequence[Play]] | None = None,
    walker: bool = True,
    story: str | None = None,
) -> Iterator[Rig]:
    """`REPO` with `BRANCHES`, the story card `STORY_TITLE` on the board, a run recorded and held in the real store,
    the suite answering `suite` (passing when `None`) in the base's worktree, and the agent playing `plays`; the lane's
    story is `story`, or the story card's id when `None`."""
    a_repository(BRANCHES)
    w = wired(
        cards=[CardSeed(STORY_TITLE)], plays=plays,
        commands=[(["pytest"], a_result() if suite is None else suite)], directories=[str(WT)],
    )
    run = a_run().model_copy(update={"repo_dir": REPO})
    ports = w.app.ports.runs
    ports.records.locate(REPO)
    with ports.records.hold(run.id, ()) as token:
        ports.records.record_run(run)
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, run.id, token,
        )
        bases = BasesService(ports.steps, ports.walker(run) if walker else None, ports.records)
        j = w.ids[STORY_TITLE] if story is None else story
        yield Rig(w, run, j, bases, BaseOnlyLaneService(bases, ports.records, poster))


def run(
    rig: Rig,
    stop: StopSignal,
    finished: dict[str, LaneOutcome],
    *,
    tips: Sequence[str] = (A, D),
    checkpoints: Mapping[str, RunCheckpoint] | None = None,
) -> str:
    story = a_story_plan(rig.j, ["a", "b"], "todo", [])
    plan = SupervisorPlan(
        stories=(story,), levels=(), roots={rig.j: ROOT}, tips={rig.j: J_TIP, "a": A, "b": B}, rows={},
        checkpoints=dict(checkpoints or {}),
    )
    return rig.lane.run(
        story, ROOT, tips, plan=plan, repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, stop=stop,
        finished=finished,
    )


def merges() -> tuple[str, ...]:
    """The tips merged into `BRANCH`, oldest first, read from its merge commits; empty when `BRANCH` does not exist."""
    if not git(REPO, "branch", "--list", BRANCH).strip():
        return ()
    subjects = git(REPO, "log", "--merges", "--reverse", "--format=%s", BRANCH).splitlines()
    return tuple(subject.split("'")[1] for subject in subjects)


def seen(rig: Rig) -> Seen:
    loaded = rig.w.app.ports.runs.records.load_run(rig.run.id)
    assert loaded is not None
    bases = [story for story in loaded.stories if story.card_id == "bases"]
    return Seen(
        WT.is_dir(),
        merges(),
        tuple(launch.phase for launch in rig.w.agent.launches),
        tuple(subtask.card_id for story in bases for subtask in story.subtasks),
        tuple(cwd for argv, cwd, _env in rig.w.fakes.commands.calls if "pytest" in argv),
    )


def queued(w: Wired) -> int:
    """How many comments the store's outbox holds, in any state."""
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT count(*) FROM board_comments").fetchone()[0]


def parked(rig: Rig) -> RunCheckpoint:
    """A first build of tips `A`, `B` stopped before its resolver ran: its conflict is left in progress in `WT`.
    Answers the checkpoint it parked, and forgets the launches and suite runs it made."""
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    with pytest.raises(BaseFailed):
        rig.bases.build(
            ROOT, (A, B), repo_dir=REPO, commands=list(SUITE), allow_no_verification=False, story_id=rig.j, stop=stop,
            resume_from=None,
        )
    rig.w.agent.launches.clear()
    rig.w.fakes.commands.calls.clear()
    checkpoint = rig.w.app.ports.runs.records.latest_checkpoint(resolver_card_id(rig.j))
    assert checkpoint is not None
    return checkpoint


def a_file_at_the_worktree() -> None:
    WT.parent.mkdir(parents=True)
    WT.write_text("not a worktree\n", encoding="utf-8")


def done(j: str) -> LaneOutcome:
    return LaneOutcome(kind="done", story=j, level=None, base=ROOT)


def test_a_built_base_answers_the_storys_tip_and_finishes_done_with_its_base():
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig() as rig:
        tip = run(rig, stop, finished)

        assert tip == J_TIP
        assert tip != ROOT.branch
        assert seen(rig) == CLEAN
        assert finished == {OTHER_STORY: OTHERS_OUTCOME, rig.j: done(rig.j)}
        assert finished[OTHER_STORY] is OTHERS_OUTCOME
        assert (stop.triggered, stop.primary) == (False, None)


def test_a_lane_that_finds_the_stop_fired_builds_nothing():
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig() as rig:
        with pytest.raises(LaneStopped) as caught:
            run(rig, stop, finished)

        assert caught.value.outcome == LaneOutcome(kind="stopped", story=rig.j, level=None)
        assert (caught.value.outcome.before_phase, caught.value.outcome.base) == (None, None)
        assert (seen(rig), rig.w.posts()) == (NOTHING, {STORY_TITLE: []})
        assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("given, tips, detail, left", [
    pytest.param({}, (A, GONE), f"cannot build the merged base {BRANCH}: blocker tip {GONE} does not exist in {REPO}",
                 NOTHING, id="a missing tip"),
    pytest.param({"suite": RED}, (A, D), RED_BASE, CLEAN, id="a red suite"),
    pytest.param({"walker": False}, (A, B), NO_RESOLVER, CUT, id="a conflict with no resolver"),
])
def test_a_failed_base_escalates_at_base_and_triggers_the_stop(given, tips, detail, left):
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig(**given) as rig:
        with pytest.raises(LaneEscalated) as caught:
            run(rig, stop, finished, tips=tips)

        assert caught.value.outcome == LaneOutcome(
            kind="escalated", story=rig.j, level=None, failed_phase="base", detail=detail,
        )
        assert (caught.value.outcome.subtask, caught.value.outcome.warnings) == (None, ())
        cause = caught.value.__cause__
        assert isinstance(cause, BaseFailed)
        assert (cause.detail, cause.stopped) == (detail, False)
        assert (stop.triggered, stop.primary) == (True, rig.j)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}
        assert seen(rig) == left


def test_a_parked_resolver_stops_the_lane_without_triggering_the_stop():
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig(plays={"resolve": [Stops(stop, OTHER_STORY)]}) as rig:
        with pytest.raises(LaneStopped) as caught:
            run(rig, stop, finished, tips=(A, B))

        assert caught.value.outcome == LaneOutcome(kind="stopped", story=rig.j, level=None)
        cause = caught.value.__cause__
        assert isinstance(cause, BaseFailed)
        assert cause.stopped is True
        assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
        assert seen(rig) == Seen(True, (B,), ("resolve",), (resolver_card_id(rig.j),), ())
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("before, tips, error, detail", [
    pytest.param(a_file_at_the_worktree, (A, D), WorkflowStepError, FAILED_ENSURE, id="a workflow step failure"),
    pytest.param(None, (), ValueError, "ValueError: " + no_tips_message(BRANCH), id="no tips"),
])
def test_any_other_error_escalates_with_its_type_and_message_and_no_phase(before, tips, error, detail):
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig() as rig:
        if before is not None:
            before()
        with pytest.raises(LaneEscalated) as caught:
            run(rig, stop, finished, tips=tips)

        assert caught.value.outcome == LaneOutcome(kind="escalated", story=rig.j, level=None, detail=detail)
        assert caught.value.outcome.failed_phase is None
        assert type(caught.value.__cause__) is error
        assert detail == f"{error.__name__}: {caught.value.__cause__}"
        assert (stop.triggered, stop.primary) == (True, rig.j)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_keyboard_interrupt_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}
    with a_rig(suite=interrupt) as rig:
        with pytest.raises(KeyboardInterrupt) as caught:
            run(rig, stop, finished)

        assert caught.value is interrupt
        assert seen(rig) == CLEAN
        assert (stop.triggered, stop.primary) == (False, None)
        assert finished == {OTHER_STORY: OTHERS_OUTCOME}


@pytest.mark.parametrize("resumed", [
    pytest.param(True, id="the storys checkpoint"),
    pytest.param(False, id="only another cards checkpoint"),
])
def test_the_plans_resolver_checkpoint_of_the_story_resumes_its_base(resumed):
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}
    with a_rig() as rig:
        checkpoints: dict[str, RunCheckpoint] = {"base-other": OTHER_CHECKPOINT}
        if resumed:
            checkpoints[resolver_card_id(rig.j)] = parked(rig)

        tip = run(rig, stop, finished, tips=(A, B), checkpoints=checkpoints)

        assert seen(rig) == resolved(rig.j)
        assert (tip, finished) == (J_TIP, {rig.j: done(rig.j)})


def test_a_conflicting_tip_is_resolved_through_the_walker_the_bases_were_built_with():
    stop = StopSignal()
    finished: dict[str, LaneOutcome] = {}
    with a_rig() as rig:
        tip = run(rig, stop, finished, tips=(A, B))

        assert seen(rig) == resolved(rig.j)
        assert (tip, finished) == (J_TIP, {rig.j: done(rig.j)})
        assert (stop.triggered, stop.primary) == (False, None)


def test_a_failed_base_posts_a_base_failed_comment_on_the_story():
    with a_rig(suite=RED) as rig:
        with pytest.raises(LaneEscalated) as caught:
            run(rig, StopSignal(), {})

        comment = compose_base_failed(run_id=rig.run.id, story_id=rig.j, base_branch=BRANCH, detail=RED_BASE)
        authors = [found.author for found in rig.w.app.ports.runs.board.comment_list(rig.j, repo_dir=REPO)]
        assert (rig.w.posts(), authors, caught.value.outcome.warnings) == (
            {STORY_TITLE: [comment.body]}, ["unlit"], (),
        )


def test_a_refused_base_failed_comment_is_a_warning_on_the_outcome():
    with a_rig(suite=RED, story=MISSING) as rig:
        with pytest.raises(LaneEscalated) as caught:
            run(rig, StopSignal(), {})

        assert (caught.value.outcome.warnings, rig.w.posts()) == (
            (f"board comment {rig.run.id}/{MISSING}/base-failed on card {MISSING} not posted (attempt 1 of 3), will"
             f" retry: no entity with id {MISSING}",),
            {STORY_TITLE: []},
        )


def test_a_stopped_resolver_posts_no_comment():
    stop = StopSignal()
    with a_rig(plays={"resolve": [Stops(stop, OTHER_STORY)]}) as rig:
        with pytest.raises(LaneStopped):
            run(rig, stop, {}, tips=(A, B))

        assert (rig.w.posts(), queued(rig.w)) == ({STORY_TITLE: []}, 0)
```

Notes for the engineer:
- `test_a_base_failed_comment_whose_flush_fails_escalates_with_no_phase` and the row `a walk the workflow refused` are
  gone on purpose (see `Dropped:` in step 9).
- In `test_the_plans_resolver_checkpoint_of_the_story_resumes_its_base`, the two rows prove different things: with
  the story's checkpoint, the resumed resolver finishes the conflict the parked build left (without it, the build
  would meet that unfinished merge and escalate); with only another card's checkpoint, `OTHER_CHECKPOINT` (a digest
  no workflow has) is not handed on, else the walk would refuse it as a checkpoint mismatch.

- [ ] **Step 4: Run the file; see every test pass**

Run: `timeout 600 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_base_only_lane_service.py`
Expected: 15 passed. Where a message or a `Seen` differs from the code's, read the failure: the code wins only where
the outcome is the one the id names (e.g. `git`'s exact `worktree add` text in `FAILED_ENSURE`, the conflict files'
order); a different outcome kind means the `given` does not reach the path — fix the `given`, not the expectation.

- [ ] **Step 5: See each path fail for the right reason, then put it back**

One at a time, change and run, read the failure, undo:
1. `test_a_failed_base_escalates_...[a red suite]`: change `RED_BASE` to `"x"` — must show the real verification
   detail naming `WT`.
2. `[a conflict with no resolver]`: change `CUT` to `NOTHING` — must show the cut worktree.
3. `[a missing tip]`: change `NOTHING` to `CUT`.
4. `test_a_parked_resolver_stops_the_lane_without_triggering_the_stop`: remove the `plays=` argument — must show the
   lane finishing (no `LaneStopped` raised).
5. `test_the_plans_resolver_checkpoint_...[the storys checkpoint]`: change
   `checkpoints[resolver_card_id(rig.j)] = parked(rig)` to `parked(rig)` — must fail with a `LaneEscalated` whose
   detail names the merge already in progress in `WT`.
6. `[only another cards checkpoint]`: change `{"base-other": OTHER_CHECKPOINT}` to
   `{"base-other": OTHER_CHECKPOINT, resolver_card_id(rig.j): OTHER_CHECKPOINT}` — must fail with a `LaneEscalated`
   whose detail starts `CheckpointMismatchError:`.
7. `test_a_keyboard_interrupt_is_not_swallowed`: change `CLEAN` to `NOTHING`.
8. `test_a_refused_base_failed_comment_is_a_warning_on_the_outcome`: remove `story=MISSING` — must show `()`
   warnings and the comment on the story card.
9. `test_a_stopped_resolver_posts_no_comment`: change `0` to `1`.

Run each with `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_base_only_lane_service.py -k "<id words>"`.
Expected: FAIL with the real outcome shown; after the undo, PASS.

- [ ] **Step 6: Diff the ids**

Run: `uv run pytest --collect-only -q tests/modules/runs/application/services/test_base_only_lane_service.py > /tmp/rc60-lane-after.txt; diff /tmp/rc60-lane-before.txt /tmp/rc60-lane-after.txt`
Expected: exactly these lines gone, nothing added (apart from the summary count line):
```
test_any_other_error_escalates_with_its_type_and_message_and_no_phase[a walk the workflow refused]
test_a_base_failed_comment_whose_flush_fails_escalates_with_no_phase
```

- [ ] **Step 7: Delete what nothing names**

Run: `for f in FakeOutboxRecords FakeRunsBoard FakeSubtaskWalker FakeWorkflowSteps FakeRunRecords FakeClock; do echo "== $f"; grep -rlw $f tests | grep -v "^tests/fakes/\|^tests/architecture/"; done`
Expected: each still has users outside these two files (`story_rig.py`, `test_lane_service.py`,
`test_supervise_service.py`, ...), so nothing is deleted and `LEGACY_RUNS` is unchanged. If one shows no user, delete
it with its port test `tests/modules/runs/application/ports/test_<port>.py` and its `LEGACY_RUNS` entry in
`tests/architecture/test_fakes_are_edges.py`.

- [ ] **Step 8: Update the test map**

In `docs/project/engine-test-map/test_orchestrate.md`, replace the row

```
| `BO::test_any_other_error_escalates_with_its_type_and_message_and_no_phase` | rows `a workflow step failure`, `no tips`, `a walk the workflow refused`: an escalation with no phase, `<type>: <message>`, chained, the stop triggered |
```

with

```
| `BO::test_any_other_error_escalates_with_its_type_and_message_and_no_phase` | rows `a workflow step failure`, `no tips`: an escalation with no phase, `<type>: <message>`, chained, the stop triggered |
```

and delete the row

```
| `BO::test_a_base_failed_comment_whose_flush_fails_escalates_with_no_phase` | the same for the base-only lane |
```

In `docs/project/engine-test-map/README.md`, the row of `[test_orchestrate.md](test_orchestrate.md)`: count the rows
now under `## Added` of `test_orchestrate.md` and write that number in the last column (it was 220; expected 219).

Run: `uv run pytest -q tests/architecture`
Expected: PASS.

- [ ] **Step 9: Gates and commit**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. Then:

```bash
git add -A tests/modules/runs/application/services/test_base_only_lane_service.py docs/project/engine-test-map
git commit -m "tests(runs): base_only_lane_service runs the real code" \
  -m "Each lane runs BaseOnlyLaneService over the wired program's real bases, walker, store, outbox and board: a sandbox repository with real git (m7/a and m7/b conflict on README.md and src/app.py, m7/d adds a file), the story's card on the real board, a run recorded and held in the real store, the ScriptedAgent as the resolver and FakeCommandRunner answering the suite. A test asserts the lane's outcome and what it left: the base's worktree, its merge commits, the agent phases, the subtasks recorded under bases, the suite's folders, the story card's comments." \
  -m "Real conditions in place of the fakes' scripts: a missing tip is a branch no one made; a red suite exits 1; a conflict is the two branches; a parked resolver is a stop a sibling triggers while the resolver runs (the Stops play), so the stop's primary is the sibling's; a resume continues the checkpoint a stopped first build parked; a step failure is a file where the worktree goes; a KeyboardInterrupt is raised by the suite command; a refused comment is a story whose card the board lacks." \
  -m "Time: <the --durations=10 lines over 1 s, and the file's average per test, from step 4>" \
  -m "Dropped: tests/modules/runs/application/services/test_base_only_lane_service.py::test_any_other_error_escalates_with_its_type_and_message_and_no_phase[a walk the workflow refused]: fake-only (SubtaskWalkError comes from the workflow's WalkRefused, a wiring fault; BasesService builds the integrate walk's context itself, so no edge makes the real walker refuse it)
Dropped: tests/modules/runs/application/services/test_base_only_lane_service.py::test_a_base_failed_comment_whose_flush_fails_escalates_with_no_phase: fake-only (no store condition makes pending_comments raise a non-board error, and a refused enqueue queues nothing)" \
  -m "Plan-Hash: <the hash in your brief's ## plan_hash section>"
```

---

## Self-review

- **Card coverage:** both files migrated (Tasks 2, 3); ids kept or dropped by name (steps 7/6 and 9); fakes with no
  user deleted (Task 3 step 7: none this card); map rows updated (Tasks 2, 3 step 8); the needed edge knob as its own
  commit with a test (Task 1); timings reported (steps 4 and 9); gates (step 9).
- **Placeholders:** the only bracketed fill-ins are the `Plan-Hash` value and the measured times, both known only at
  run time.
- **Names:** `Stops(stop, story)` is defined in Task 1 and used in Task 3 with the same fields; `resolver_card_id`,
  `no_tips_message`, `worktree_for`, `a_result`, `a_lease_row`, `LeaseHolder(run_id, pid, host, heartbeat_at)`,
  `RunCheckpoint(run_id, card_id, seq, workflow, digest, reason, agent)` are the landed names.
- **Review Focus:** each line has its check: wrong-reason passes (steps 5), message spelling (steps 4), lock and lease
  leaks (Task 2 step 6), speed (steps 4 and 9).
