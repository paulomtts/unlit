# 6.1 tests: behaviour 1, cards added, canceled and reordered — design spec

Card `aab10d49` (plan card 6.1 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, l.929). Kind: behavior, tests only. Plan-Key `live-board-3/four-added`. Estimate about 170
counted lines. First card of story S6.

## 1. Goal

The owner's first behaviour (design §1, l.152-153: "You add, cancel or reorder cards that have not started: the run
finishes the cards in hand, then plans the rest again from the board. It is the same run: one run id, one lease, no
stop and no restart") is proved over a whole milestone run, wired as `bootstrap/` wires it, by three tests whose
names say so:

1. `test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run`
2. `test_behaviour_1_a_card_canceled_before_it_starts_is_never_built`
3. `test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order`

No file of `unlit/` changes. The only file is
`tests/modules/runs/application/services/test_milestone_run_service.py`; the three tests go at its end.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Behaviour 1: the run finishes the cards in hand, then plans the rest again; one run id, one lease, no stop and no restart. | design `2026-12-28-live-board-3-design.md` §1 l.152-153 |
| `R-ADD`: a subtask added to a running milestone is run by the same run once the cards in hand have ended. | design l.209 |
| `R-CANCEL`: a subtask `canceled` before it starts is never driven. | design l.210 |
| `R-ORDER`: cards that have not started run in the order and on the stack the board gives at the replan. | design l.211 |
| `R-INHAND`: a card in hand is never stopped, paused or restarted because the board changed. | design l.213 |
| `R-CONTROL`: the lease is never interrupted by a replan; the run row stays `started` from start to end. | design l.224 |
| `R-SAME`: no event kind, run status, command, exit code or stored field changes. | design l.228 |
| The notice `board_replan` is a `warning` event with `code`, `text`, `added`, `removed`; it is written once per replan. | design §7 l.747; §6.2 step 6 l.584 |
| §9 "Add a subtask, chained after the last one": cards in hand finish, the run plans again and builds the new card; `unlit watch` shows one `board_replan` warning. | design l.795 |
| §9 "Cancel a card in the middle of a chain": the board is unsound until the next card is blocked by the one before; then the next card is built on the card before. | design l.801 |
| §9 "Reorder cards that have not started": built in the new order, each stacked on the one before. | design l.802 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked; nothing added to `tests/fakes/`; no sleep, no wall clock; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is one story, `a_board(a_story("A", ...))` of
  `tests/modules/runs/application/services/milestone_program.py`, so the run has one lane and the story's tip is the
  only branch Integrate merges.
- The edit of the board is made from inside the implement phase of `a1`, the card in hand:
  `playing(w, calls={("a1", "implement"): effect})`. The effect runs on the lane's thread before the agent answers,
  so the edit lands while `a1` is in hand and before any later card starts. The whole edit is made inside that one
  effect, so the board is sound again before the agent answers (design l.801: the intermediate shape of a cancel is
  unsound).
- The effect uses only the program's own commands: `joined` (milestone_program) and `marked`, `rechained` of
  `tests/modules/runs/application/wired.py`. One card at a time changes the board (they change the working directory).
- The run is `run_milestone(w)` of the test file, which carries the wired `ReplanService` with the unscripted pause.
  None of the three edits leaves the board unsound at a read, so no test injects a pause; a run that waited would
  fail the test with the text of the refusal, which is the defect this test exists to catch.

## 4. Observable behavior the tests pin

Common to all three, after `report = run_milestone(w)`:

| # | Observable | How it is read |
|---|---|---|
| C1 | The run ends `done`. | `report["done"] is True` |
| C2 | The card in hand, `a1`, is launched once and ends `done` on the board (`R-INHAND`). | `phases(w).count(("a1", "implement")) == 1`; `w.app.ports.runs.board.show(w.ids["a1"], repo_dir=w.repository).status == "done"` |
| C3 | Every card built is launched once: no card is built twice. | `phases(w).count((t, "implement")) == 1` for each `t` of `launched(w)` |
| C4 | One run: one run id, one lease token, the run rows `started` then `done` (`R-CONTROL`). | `report["run_id"] == run_id(w)`; `len(tokens(w)) == 1`; `run_rows(w) == ["started", "done"]` |
| C5 | One `board_replan` notice, whose `added` and `removed` name the cards the edit added and took out of the plan (design l.747). | the `warning` payloads of `written(w, "warning")` with `code == "board_replan"`: exactly one, with the expected `added` and `removed` lists of card ids |
| C6 | The launches come in the expected order, each on the recorded base the expected stack gives (`R-ORDER`). | `driven(w)` (test file) equals the expected list of `(title, base_branch)` |
| C7 | The integration holds the story's tip, and only story `A` is merged. | `report["integrated"]["merged"] == [w.ids["A"]]`; `git(REPO, "merge-base", "--is-ancestor", branch(w, <last card driven>), INTEGRATED_BRANCH) == ""` |

C3 to C7 are the same statements in the three tests; they live in one helper of the test file (section 6), so the
`xarch` guard `no-duplicates` does not bite.

### 4.1 A card added (`R-ADD`, design l.795)

- Board: `a_board(a_story("A", "a1", "a2"))` (`a2` blocked by `a1`).
- Effect on `("a1", "implement")`: `joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))`.
- Expected: `report["completed"] == [ids of a1, a2, a3]`; `launched(w) == ["a1", "a2", "a3"]`;
  `driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]`; the notice has
  `added == [w.ids["a3"]]`, `removed == []`; the tip is `branch(w, "a3")`.

### 4.2 A card canceled before it starts (`R-CANCEL`, design l.801)

- Board: `a_board(a_story("A", "a1", "a2", "a3"))` (chain `a1 <- a2 <- a3`).
- Effect on `("a1", "implement")`, in this order: `marked(w, "a2", "canceled")`, then `rechained(w, "a3", "a1")`: the
  middle card canceled and the last card blocked by the first in the same edit.
- Expected: `a2` is never driven: `"a2" not in launched(w)` and no phase of `a2` in `phases(w)`;
  `report["completed"] == [ids of a1, a3]`; `launched(w) == ["a1", "a3"]`;
  `driven(w) == [("a1", "main"), ("a3", branch(w, "a1"))]` (a3 stacked on the first); the notice has `added == []`,
  `removed == [w.ids["a2"]]`; `a2` stays `canceled` on the board; the tip is `branch(w, "a3")`, and
  `branch(w, "a2")` does not exist (`git(REPO, "branch", "--list", branch(w, "a2")) == ""`).

### 4.3 Cards reordered before they start (`R-ORDER`, design l.802)

- Board: `a_board(a_story("A", "a1", "a2", "a3"))` (chain `a1 <- a2 <- a3`).
- Effect on `("a1", "implement")`, in this order so no step makes a cycle: `rechained(w, "a3", "a1")`, then
  `rechained(w, "a2", "a3")`. The new chain is `a1 <- a3 <- a2`.
- Expected: `report["completed"] == [ids of a1, a3, a2]`; `launched(w) == ["a1", "a3", "a2"]`;
  `driven(w) == [("a1", "main"), ("a3", branch(w, "a1")), ("a2", branch(w, "a3"))]`; the notice has `added == []`,
  `removed == []` (the same cards, another order); the tip is `branch(w, "a2")`.

### 4.4 Error paths

No error path is exercised by these tests: each edit leaves a sound board. If the replan refuses any of the three
edits, the run waits, the unscripted pause raises `AssertionError` naming the `board_change_refused` notice, and the
test fails. That is a defect of an earlier card: stop and report it (section 7).

## 5. Tests and their tier

All three tests are in the tier `tests/modules/runs/application/services/` (the application services of `runs`,
wired as `bootstrap/` wires them, over the sandbox repository and the scripted agent): the behaviour is about a whole
milestone run, so it needs `MilestoneRunService` with the real engine, lanes, replan, board and store; only the agent
process, clock, sleep and random ids are faked. A lower tier (a replan or a lane alone) cannot show one run id, one
lease and the integration together; those parts are already pinned there (`test_replan_service.py`,
`test_milestone_engine_service.py`).

| Test | Tier | Why |
|---|---|---|
| `test_behaviour_1_a_card_added_while_the_milestone_runs_is_built_by_the_same_run` | services (`test_milestone_run_service.py`) | `R-ADD` over a whole run: the same run builds the added card after the replan and integrates it |
| `test_behaviour_1_a_card_canceled_before_it_starts_is_never_built` | services | `R-CANCEL` over a whole run: the canceled middle card is never driven and the last card stacks on the first |
| `test_behaviour_1_cards_reordered_before_they_start_are_built_in_the_new_order` | services | `R-ORDER` over a whole run: the new order and stack are the ones built and integrated |

## 6. Handed to the planner

- One task, one file: `tests/modules/runs/application/services/test_milestone_run_service.py`.
- Add to the imports: `marked` and `rechained` from `tests.modules.runs.application.wired` (in the existing
  `from tests.modules.runs.application.wired import ...` line, sorted). `written`, `joined`, `launched`, `phases`,
  `tokens`, `run_rows`, `run_id`, `branch`, `INTEGRATED_BRANCH`, `a_board`, `a_story`, `playing`, `CardSeed`, `git`,
  `REPO` are already imported.
- One helper in the test file, with a contract-only docstring, holds C3 to C7, for example
  `one_run_with_one_replan(w, report, built, added, removed) -> None` where `built` is the expected `driven(w)` list:
  it asserts C3 to C7 for `w` and `report`. It is public in the test file and reached by the three tests, so
  `dead-code.untested` does not bite. It does not go into `milestone_program.py` (card 6.2 may move it there when it
  needs it).
- The model to copy is `test_a_card_renamed_while_it_is_built_keeps_its_branch_for_the_next_card_after_a_replan` of
  the same file (about l.755).
- Steps run only `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k
  behaviour_1`, `uv run ruff check`, `uv run xarch check --strict`; never the whole suite.
- The tests are written against code that already exists, so their first run is expected to pass; there is no
  red-then-green step that edits `unlit/`.

## 7. Stop conditions

- Any of the three tests fails: a defect of an earlier card. Stop, report the test and what it shows (the failing
  assertion, and for a wait the `board_change_refused` text), and do not edit `unlit/`.
- An existing test of the file fails: stop and report it.
- `git diff -M --numstat` shows more than 400 changed lines (plans and specs not counted): stop, and say where it
  would split (one test per card).
- A test seems to need a new fake, a new stored field, event kind, run status, command, option or exit code: stop
  and say so.

## 8. Out of scope

- Behaviours 2, 3 and 4 (a card edited before it starts, the card in hand edited, the card in hand canceled): card
  6.2.
- A story added or canceled, two lanes, an unsound board that waits and goes on, escalation after 30 reads, claims of
  another run, pause and cancel during a replan: covered by stories 4 and 5 and by later cards of S6, not here.
- Any edit of `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The README and ADR (`R-DOCS`).
