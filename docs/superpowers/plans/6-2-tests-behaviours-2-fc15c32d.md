# 6.2 tests: behaviours 2, 3 and 4, a card edited or canceled — design spec

Card `fc15c32d` (plan card 6.2 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, l.941). Kind: behavior, tests only. Plan-Key `live-board-3/four-edited`. Estimate about 170
counted lines. After card 6.1 (`aab10d49`, merged: `one_run_with_one_replan` and the three behaviour 1 tests are at the
end of the test file).

## 1. Goal

The owner's behaviours 2, 3 and 4 (design §1 l.154-157) are proved over a whole milestone run, wired as `bootstrap/`
wires it, by three tests whose names say so:

1. `test_behaviour_2_a_card_edited_before_it_starts_is_built_from_the_new_text`
2. `test_behaviour_3_the_card_in_hand_edited_is_not_interrupted_and_gets_a_review_comment`
3. `test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it`

No file of `unlit/` changes. The only file is
`tests/modules/runs/application/services/test_milestone_run_service.py`; the three tests go at its end, after the
behaviour 1 tests.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Behaviour 2: a card edited before it starts is built from the new text. | design §1 l.154 |
| Behaviour 3: the card being built, edited, is not interrupted; when it ends it gets a comment that it needs review. | design §1 l.155 |
| Behaviour 4: the card being built, canceled, is not interrupted; its work stays in the stack; a comment says how to drop it. | design §1 l.156-157 |
| `R-TEXT`: a card that has not started is built from the text the board shows when it starts; a text edit alone asks for no replan. | design §2 l.212 |
| `R-INHAND`: a card in hand is never stopped, paused or restarted because the board changed. | design §2 l.213 |
| `R-EDITED`: a card whose title or description changed while it was built ends `done` and gets one review comment and one `warning` notice naming the fields. | design §2 l.214 |
| `R-KEPT`: a card canceled while it was built stays `canceled`, stays a link of its story's stack in every later plan, and gets one comment naming its branch and how to drop the work. | design §2 l.216 |
| Notices are `warning` events with `code` and `text`; `board_replan` carries `added`, `removed`; `card_edited_while_running` carries `fields`; `card_canceled_while_running` carries `status`, `branch`. | design §7 l.743, l.747, l.750, l.751 |
| §9 rows "Edit the text of a card that has not started", "Edit the text of the card being built", "Cancel the card being built". | design §9 l.803-805 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; no sleep, no wall clock; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is one story: `a_board(a_story("A", "a1", "a2"))` of
  `tests/modules/runs/application/services/milestone_program.py` (`a2` blocked by `a1`). One lane, so no ordering of
  lanes (`Held`) is needed.
- The edit is made from inside the implement phase of `a1`, the card in hand:
  `playing(w, calls={("a1", "implement"): effect})`. The effect runs on the lane's thread before the agent answers, so
  the edit lands while `a1` is in hand and before `a2` starts. One card at a time changes the board.
- A description is edited with the program's own command line, `update <id> --description <text>`, called exactly as
  `finished_by_hand` of the test file calls it (`contextlib.chdir(REPO)`, `CliRunner().invoke(w.app.cli, [...],
  obj=w.app)`, exit code 0 asserted with the output as message). A status is changed with `marked` and a card added with
  `joined`, as card 6.1 does.
- The run is `run_milestone(w)` of the test file. No test injects a pause: none of the three edits leaves the board
  unsound, so a run that waited fails the test with the refusal's text; that would be a defect of an earlier card.
- Texts used as descriptions are plain words with no quote, backslash or line break (the brief inlines the card as
  JSON, so such a character would be escaped there): the old text `the old text of a2`, the new texts
  `the new text of a2` and `the new text of a1`.

## 4. Observable behavior the tests pin

Read after `report = run_milestone(w)`. "Notices of code X" means the payloads of `written(w, "warning")` whose `code`
is X. "Review comments on a1" means the bodies of `posted(w)` on `w.ids["a1"]`.

### 4.1 Behaviour 2: a card edited before it starts (`R-TEXT`, design l.212, l.803)

- Before the run: `a2`'s description set to `the old text of a2` by the command line.
- Effect on `("a1", "implement")`: `a2`'s description set to `the new text of a2`.
- Expected:
  - `report["done"] is True`; `launched(w) == ["a1", "a2"]`.
  - The brief of `a2`'s first launch (the first `AgentLaunch` of `w.fakes.launcher.agent.launches` whose
    `brief.parent.parent.name == w.ids["a2"]`, read with `brief.read_text()`) holds `the new text of a2` and does not
    hold `the old text of a2`.
  - No notice of code `board_replan` (a text edit alone asks for no replan).
  - No notice of code `card_edited_while_running` (the edited card was not in hand when it was edited).

### 4.2 Behaviour 3: the card in hand edited (`R-INHAND`, `R-EDITED`, design l.213-214, l.750, l.804)

- Effect on `("a1", "implement")`: `a1`'s description set to `the new text of a1` (it had none).
- Expected:
  - `report["done"] is True`.
  - `a1` is launched once and every phase of it once: `[phases(w).count(("a1", phase)) for phase in TASK_PHASES] ==
    [1] * len(TASK_PHASES)` (no restart, no interruption).
  - `w.statuses()["a1"] == "done"`.
  - The comments on `a1` posted by `unlit` include exactly one review comment, and it equals
    `compose_edited_while_running(run_id=report["run_id"], card_id=w.ids["a1"], fields=("description",),
    title="a1", description="the new text of a1").body`: first line
    `unlit: review needed, this card was edited while it was built`, then `changed: description`.
    "Review comment" = a body whose first line is that text.
  - Exactly one notice of code `card_edited_while_running`, with `fields == ["description"]` and `text ==
    f"card {w.ids['a1']} was edited while it was built: its description changed; it needs review"`.
  - The next card runs: `launched(w) == ["a1", "a2"]` and `driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]`.

### 4.3 Behaviour 4: the card in hand canceled (`R-INHAND`, `R-KEPT`, design l.213, l.216, l.751, l.805)

- Board: `a_board(a_story("A", "a1", "a2"))`.
- Effect on `("a1", "implement")`, in this order: `marked(w, "a1", "canceled")`, then
  `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`. The added card makes the run plan again, so the test
  shows that the canceled card stays in the stack across a replan.
- Expected:
  - `report["done"] is True`.
  - `a1` launched once: `phases(w).count(("a1", "implement")) == 1`.
  - `w.statuses()["a1"] == "canceled"` at the end (not written back to `done`).
  - The run planned again: exactly one notice of code `board_replan`, and its `added == [w.ids["a3"]]`. Its `removed`
    is not pinned by this card.
  - The next card is based on `a1`'s branch: `launched(w) == ["a1", "a2", "a3"]` and
    `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]`.
  - Its commits are in the integration: `git(REPO, "merge-base", "--is-ancestor", branch(w, "a1"),
    INTEGRATED_BRANCH) == ""`, and `report["integrated"]["merged"] == [w.ids["A"]]`.
  - The comments on `a1` posted by `unlit` include exactly one whose first line is
    `unlit: this card is canceled, but it was already being built, so it was finished`, and it equals
    `compose_canceled_while_running(run_id=report["run_id"], card_id=w.ids["a1"], status="canceled",
    branch=branch(w, "a1")).body`; so it names the branch (`its work is kept on branch <branch>`) and the revert
    (`to drop the work, revert its commits in a later card`).
  - Exactly one notice of code `card_canceled_while_running`, with `status == "canceled"` and
    `branch == branch(w, "a1")`.

### 4.4 Error paths

No error path is exercised: each edit leaves a sound board. A refused replan makes the run wait; the unscripted pause
then fails the test naming the `board_change_refused` notice. That is a defect of an earlier card (section 7).

## 5. Tests and their tier

All three are in the tier `tests/modules/runs/application/services/`: the behaviour spans a whole milestone run
(lane, read-again after the walk, replan, board, comments outbox, integration), so it needs `MilestoneRunService` with
the real engine wired as `bootstrap/` wires it; only the agent process, clock, sleep and random ids are faked. The
pieces are pinned lower already (`in_hand_comments` logic tests, the lane service tests); only this tier shows them
together over one run.

| Test | Tier | Why |
|---|---|---|
| `test_behaviour_2_a_card_edited_before_it_starts_is_built_from_the_new_text` | services (`test_milestone_run_service.py`) | `R-TEXT` over a whole run: the brief the agent receives carries the new text, and no replan happens |
| `test_behaviour_3_the_card_in_hand_edited_is_not_interrupted_and_gets_a_review_comment` | services | `R-INHAND` and `R-EDITED` over a whole run: no phase repeats, the card ends `done`, the comment and notice reach the board and the journal, the next card runs |
| `test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it` | services | `R-INHAND` and `R-KEPT` over a whole run with a replan: the card stays `canceled`, the next card stacks on it, its work is integrated, the comment names branch and revert |

## 6. Handed to the planner

- One task, one file: `tests/modules/runs/application/services/test_milestone_run_service.py`.
- New imports: `compose_canceled_while_running`, `compose_edited_while_running` from
  `unlit.modules.runs.application.logic.in_hand_comments`. Already imported: `a_board`, `a_story`, `playing`, `joined`,
  `launched`, `phases`, `posted`, `written`, `branch`, `INTEGRATED_BRANCH`, `TASK_PHASES`, `CardSeed`, `git`,
  `marked`, `REPO`, `CliRunner`, `contextlib`; `driven` and `run_milestone` are in the file.
- New helpers in the test file, public, each with a contract-only docstring and reached by the new tests:
  - `described(w, title, text) -> None`: the description of `title` set to `text` on the board, as a person does.
    It runs `["update", w.ids[title], "--description", text]` the way `finished_by_hand` runs its command. If
    `no-duplicates` bites, both helpers call one shared `updated_by_hand(w, title, *options)`; `finished_by_hand`'s
    contract stays the same.
  - `first_brief(w, title) -> str`: the text of the brief of the first launch for `title`.
  - `noticed(w, code) -> list[dict[str, Any]]`: the warning payloads of `code`, if the three tests and
    `one_run_with_one_replan` would otherwise repeat the same filter; optional.
  - `comments_on(w, title, first_line) -> list[str]`: the bodies of `posted(w)` on `title` whose first line is
    `first_line`.
- `one_run_with_one_replan` is not reused for behaviour 4: it asserts `a1` is `done`, which behaviour 4 contradicts.
- The model to copy is `test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run` (l.1056).
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k
  behaviour`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite.
- The tests are written against code that exists, so their first run is expected to pass; no step edits `unlit/`.
  Before pinning the brief, print one brief of `a2` once to see that the description is in it.

## 7. Stop conditions

- Any of the three tests fails: a defect of an earlier card. Stop, report the test and the failing assertion (for a
  wait, the `board_change_refused` text), and do not edit `unlit/`.
- An existing test of the file fails: stop and report it.
- `git diff -M --numstat` shows more than 400 changed lines (plans and specs not counted): stop, and say where it would
  split (one test per card).
- A test seems to need a new fake, stored field, event kind, run status, command, option or exit code: stop and say so.

## 8. Out of scope

- Behaviour 1 (card 6.1, done).
- A title edit of the card in hand (`R-EDITED` names title too; the field order is pinned by the logic tests of
  `changed_fields`), a second build edited again (digest key), a card archived rather than canceled, the story of the
  card in hand canceled (`compose_story_canceled_while_running`), two lanes, a story run reading the text: later cards
  of S6 or covered lower.
- A card added under a finished story or before the card in hand: card 6.3.
- Any edit of `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The README and ADR (`R-DOCS`).

---

# 6.2 tests: behaviours 2, 3 and 4, a card edited or canceled — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Prove the owner's behaviours 2, 3 and 4 (a card edited before it starts, the card in hand edited, the card in hand canceled) over one whole milestone run, with three tests at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`.

**Architecture:** Tests only. Each test seeds `a_board(a_story("A", "a1", "a2"))`, makes its board edit from inside `a1`'s `implement` phase through `playing(w, calls=...)`, runs `run_milestone(w)` (the real engine as `bootstrap/` wires it; only agent, clock, sleep and ids are faked) and reads the report, the launches, the store's `warning` events and the board's comments. Four small public helpers are added to the test file; `finished_by_hand` is rewritten over one of them with its contract unchanged.

**Tech Stack:** Python 3, pytest, `typer.testing.CliRunner`, `uv`.

**Spec:** `docs/superpowers/specs/6-2-tests-behaviours-2-fc15c32d.md` (prepended above).

## Global Constraints

- No file of `unlit/` changes. The only file changed is `tests/modules/runs/application/services/test_milestone_run_service.py`.
- Nothing added to or edited in `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`, `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- No sleep, no wall clock. Never loosen or edit an existing assertion.
- Stop above 400 changed lines (`git diff -M --numstat`, plans and specs not counted).
- A failing new test is a defect of an earlier card: stop and report the test and the failing assertion (for a wait, the `board_change_refused` text); do not edit `unlit/`.
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k <filter>`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite or a whole folder.
- Description texts are plain words with no quote, backslash or line break: `the old text of a2`, `the new text of a2`, `the new text of a1`.

## Review Focus

1. The brief of `a2` carrying the old text as well as the new one (for example from a story context or a cached copy) — the test asserts the old text is absent, not only that the new text is present.
2. An edit of the card in hand restarting or repeating a phase — pinned by counting every phase of `TASK_PHASES` for `a1` exactly once.
3. The canceled card in hand written back to `done` at the end of its walk — pinned by `w.statuses()["a1"] == "canceled"` after the run.
4. The canceled card dropped from the stack by the replan its sibling's addition causes, so `a2` would be cut from `main` — pinned by `driven(w)` and by `a1`'s branch being an ancestor of the integration.
5. A review comment or notice posted twice (one per read-again, or once more after the replan) — pinned by "exactly one" on both the comment (by first line) and the notice (by code).

---

### Task 1: Behaviours 2, 3 and 4 over a whole milestone run

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (imports at l.63-64; `finished_by_hand` at l.194-199; append after the last test, l.1092)

**Interfaces:**
- Consumes (all exist already):
  - `a_board`, `a_story`, `playing`, `joined`, `launched`, `phases`, `posted`, `written`, `branch`, `INTEGRATED_BRANCH` from `tests.modules.runs.application.services.milestone_program`
  - `TASK_PHASES`, `CardSeed`, `Wired`, `git`, `marked` from `tests.modules.runs.application.wired`
  - `REPO` from `tests.fakes.edges`; `CliRunner`; `contextlib`; `Any`
  - `run_milestone(w) -> dict[str, Any]` and `driven(w) -> list[tuple[str, str]]` of the test file
  - `w.fakes.launcher.agent.launches`: list of `AgentLaunch(phase, role, cwd, brief: Path)`; `launch.brief.parent.parent.name` is the card id
  - `compose_edited_while_running(*, run_id, card_id, fields, title, description) -> Comment` and `compose_canceled_while_running(*, run_id, card_id, status, branch) -> Comment` from `unlit.modules.runs.application.logic.in_hand_comments`; `Comment.body: str`
- Produces (test-file helpers, public):
  - `updated_by_hand(w: Wired, title: str, *options: str) -> None`
  - `finished_by_hand(w: Wired, *titles: str) -> None` (same contract as today)
  - `described(w: Wired, title: str, text: str) -> None`
  - `first_brief(w: Wired, title: str) -> str`
  - `noticed(w: Wired, code: str) -> list[dict[str, Any]]`
  - `comments_on(w: Wired, title: str, first_line: str) -> list[str]`

- [ ] **Step 1: Add the import**

In `tests/modules/runs/application/services/test_milestone_run_service.py`, after the line

```python
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
```

add

```python
from unlit.modules.runs.application.logic.in_hand_comments import (
    compose_canceled_while_running,
    compose_edited_while_running,
)
```

- [ ] **Step 2: Replace `finished_by_hand` with a shared helper, and add `described`**

Replace the current block

```python
def finished_by_hand(w: Wired, *titles: str) -> None:
    """Each of `titles` set `done` on the board, as a person does."""
    with contextlib.chdir(REPO):
        for title in titles:
            result = CliRunner().invoke(w.app.cli, ["update", w.ids[title], "--status", "done"], obj=w.app)
            assert result.exit_code == 0, result.output
```

with

```python
def updated_by_hand(w: Wired, title: str, *options: str) -> None:
    """The card `title` updated on the board with the `update` options `options`, as a person does; the command
    exits 0."""
    with contextlib.chdir(REPO):
        result = CliRunner().invoke(w.app.cli, ["update", w.ids[title], *options], obj=w.app)
        assert result.exit_code == 0, result.output


def finished_by_hand(w: Wired, *titles: str) -> None:
    """Each of `titles` set `done` on the board, as a person does."""
    for title in titles:
        updated_by_hand(w, title, "--status", "done")


def described(w: Wired, title: str, text: str) -> None:
    """The description of the card `title` set to `text` on the board, as a person does."""
    updated_by_hand(w, title, "--description", text)
```

- [ ] **Step 3: Run the tests that use `finished_by_hand` to see they still pass**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "finished_by_hand or resuming_a_story_run"`
Expected: PASS (`test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven` and the `test_resuming_a_story_run_finishes_only_that_story` cases). If any fails, stop and report it.

- [ ] **Step 4: Add the read helpers at the end of the file**

Append after `test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order`:

```python


def first_brief(w: Wired, title: str) -> str:
    """The text of the brief of the first launch of an agent for the card `title`."""
    agent = w.fakes.launcher.agent
    assert agent is not None
    briefs = [launch.brief for launch in agent.launches if launch.brief.parent.parent.name == w.ids[title]]
    assert briefs, f"no launch for {title}"
    return briefs[0].read_text()


def noticed(w: Wired, code: str) -> list[dict[str, Any]]:
    """The payload of each `warning` event of `code` the store took, oldest first."""
    return [payload for payload in written(w, "warning") if payload.get("code") == code]


def comments_on(w: Wired, title: str, first_line: str) -> list[str]:
    """The body of each comment `unlit` put on the card `title` whose first line is `first_line`, in the order the
    board added them."""
    return [body for card, body in posted(w) if card == w.ids[title] and body.splitlines()[0] == first_line]
```

- [ ] **Step 5: Look once at a brief of `a2`**

Write a throwaway test at the end of the file:

```python


def test_print_a2_brief():
    w = a_board(a_story("A", "a1", "a2"))
    described(w, "a2", "the new text of a2")
    playing(w)
    run_milestone(w)
    print(first_brief(w, "a2"))
```

Run: `timeout 600 uv run pytest -q -s tests/modules/runs/application/services/test_milestone_run_service.py -k test_print_a2_brief`
Expected: PASS, and the printed brief holds `the new text of a2` (the card is inlined as JSON). If it does not, stop: the brief does not carry the description, and behaviour 2 cannot be pinned this way. Then delete `test_print_a2_brief` entirely; it is not committed.

- [ ] **Step 6: Write the behaviour 2 test**

Append at the end of the file:

```python


def test_behaviour_2_a_card_edited_before_it_starts_is_built_from_the_new_text():
    w = a_board(a_story("A", "a1", "a2"))
    described(w, "a2", "the old text of a2")
    playing(w, calls={("a1", "implement"): lambda: described(w, "a2", "the new text of a2")})

    report = run_milestone(w)

    assert (report["done"], launched(w)) == (True, ["a1", "a2"])
    brief = first_brief(w, "a2")
    assert ("the new text of a2" in brief, "the old text of a2" in brief) == (True, False)
    assert (noticed(w, "board_replan"), noticed(w, "card_edited_while_running")) == ([], [])
```

- [ ] **Step 7: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k behaviour_2`
Expected: PASS (written against existing code). If it fails, stop and report the failing assertion; do not edit `unlit/`.

- [ ] **Step 8: Write the behaviour 3 test**

Append:

```python


def test_behaviour_3_the_card_in_hand_edited_is_not_interrupted_and_gets_a_review_comment():
    w = a_board(a_story("A", "a1", "a2"))
    playing(w, calls={("a1", "implement"): lambda: described(w, "a1", "the new text of a1")})

    report = run_milestone(w)

    expected = compose_edited_while_running(
        run_id=report["run_id"], card_id=w.ids["a1"], fields=("description",), title="a1",
        description="the new text of a1",
    )
    assert report["done"] is True
    assert [phases(w).count(("a1", phase)) for phase in TASK_PHASES] == [1] * len(TASK_PHASES)
    assert w.statuses()["a1"] == "done"
    assert comments_on(w, "a1", "unlit: review needed, this card was edited while it was built") == [expected.body]
    assert expected.body.splitlines()[1] == "changed: description"
    assert [(notice["fields"], notice["text"]) for notice in noticed(w, "card_edited_while_running")] == [(
        ["description"], f"card {w.ids['a1']} was edited while it was built: its description changed; it needs review",
    )]
    assert launched(w) == ["a1", "a2"]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1"))]
```

- [ ] **Step 9: Run it**

Run: `timeout 600 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k behaviour_3`
Expected: PASS. If it fails, stop and report the failing assertion; do not edit `unlit/`.

- [ ] **Step 10: Write the behaviour 4 test**

Append:

```python


def test_behaviour_4_the_card_in_hand_canceled_keeps_its_work_in_the_stack_and_says_how_to_drop_it():
    w = a_board(a_story("A", "a1", "a2"))

    def canceled_then_joined() -> None:
        marked(w, "a1", "canceled")
        joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))

    playing(w, calls={("a1", "implement"): canceled_then_joined})

    report = run_milestone(w)

    expected = compose_canceled_while_running(
        run_id=report["run_id"], card_id=w.ids["a1"], status="canceled", branch=branch(w, "a1"),
    )
    assert (report["done"], phases(w).count(("a1", "implement")), w.statuses()["a1"]) == (True, 1, "canceled")
    assert [notice["added"] for notice in noticed(w, "board_replan")] == [[w.ids["a3"]]]
    assert launched(w) == ["a1", "a2", "a3"]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert git(REPO, "merge-base", "--is-ancestor", branch(w, "a1"), INTEGRATED_BRANCH) == ""
    assert report["integrated"]["merged"] == [w.ids["A"]]
    assert comments_on(
        w, "a1", "unlit: this card is canceled, but it was already being built, so it was finished",
    ) == [expected.body]
    assert f"its work is kept on branch {branch(w, 'a1')}" in expected.body
    assert "to drop the work, revert its commits in a later card" in expected.body
    assert [(notice["status"], notice["branch"]) for notice in noticed(w, "card_canceled_while_running")] == [
        ("canceled", branch(w, "a1")),
    ]
```

- [ ] **Step 11: Run all behaviour tests**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k behaviour`
Expected: PASS, 6 tests (three of 6.1, three new). If one fails, stop and report it; do not edit `unlit/`.

- [ ] **Step 12: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!`
Run: `uv run xarch check --strict` — Expected: no violations. If `no-duplicates` names any new helper, fold the repetition into the helpers above; never loosen the guard.
Run: `git diff -M --numstat` — Expected: one file, under 400 changed lines (about 130). Confirm `test_print_a2_brief` is gone: `grep -n test_print_a2_brief tests/modules/runs/application/services/test_milestone_run_service.py` prints nothing.

- [ ] **Step 13: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): behaviours 2, 3 and 4, a card edited before it starts or edited or canceled in hand

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan (`git log -1 --format=%B -- docs/superpowers/plans/6-2-tests-behaviours-2-fc15c32d.md`).

---

## Self-review against the spec

- §1 three tests with the exact names, one file, at its end: Steps 6, 8, 10.
- §3 one story, edits from `("a1", "implement")`, descriptions through `update --description` as `finished_by_hand` calls it, `marked`/`joined` for behaviour 4, `run_milestone(w)`, plain texts: Steps 2, 6, 8, 10.
- §4.1: done, `launched`, brief holds new and not old text, no `board_replan`, no `card_edited_while_running`: Step 6.
- §4.2: done, every phase once, `a1` done, one review comment equal to `compose_edited_while_running(...).body` with `changed: description`, one notice with `fields` and `text`, `launched`, `driven`: Step 8.
- §4.3: done, one implement, `canceled`, one `board_replan` with `added == [a3]`, `launched`, `driven`, ancestor of integration, `merged == [A]`, one canceled comment equal to `compose_canceled_while_running(...).body` naming branch and revert, one notice with `status` and `branch`: Step 10.
- §6 helpers `described`, `first_brief`, `noticed`, `comments_on`, shared `updated_by_hand` with `finished_by_hand`'s contract kept; brief printed once before pinning: Steps 2, 4, 5. `one_run_with_one_replan` untouched.
- §7 stop conditions: Steps 3, 7, 9, 11, 12.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 15306660 -->
