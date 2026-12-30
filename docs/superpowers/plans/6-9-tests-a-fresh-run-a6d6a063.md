# 6.9 tests: a fresh run and what was on its board when it started — design spec

Card `a6d6a063` (plan card 6.9 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`, section `### Card 6.9:`). Kind: behavior, tests only. Plan-Key `live-board-3/known-faults`.
Estimate about 220 counted lines. After card 6.8 (`bc3cf53f`, merged at `6caffd71`: its four tests are the last lines
of the test file, the last one `test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`).

## 1. Goal

An edit does not stop or widen a live run because of something that was on the board when the run started and that the
edit did not touch. Over a whole milestone run, wired as `bootstrap/` wires it, with real git, each run started fresh,
four tests prove it:

1. a story finished by an earlier run whose stack link is broken from the start, while a card is added to another
   story: the run plans again, is not refused, builds the new card, ends `done`, and tells the old fault once, as a
   `board_fault_known` notice and a report warning;
2. a `done` story that holds an open card from the start, while a card is added to another story: the forgotten card is
   never launched and the story stays `done` on the board;
3. the board of test 2, with the card now added to the `done` story itself: the story gained an open card, so it is
   opened again and both the forgotten card and the new one are built, each once, in chain order;
4. a story the run itself closed (its last open card canceled while the other story's card was built, so the re-roll
   wrote it `done`), whose canceled card is then set back to `todo`: the card is launched, and the run does not end
   before it is `done`.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`, in this order:

1. `test_an_edit_elsewhere_does_not_refuse_a_finished_story_whose_link_is_broken_from_the_start`
2. `test_an_edit_elsewhere_does_not_open_a_done_story_that_held_an_open_card_from_the_start`
3. `test_a_card_added_to_that_story_opens_it_again_and_both_cards_are_built`
4. `test_a_story_the_run_closed_whose_canceled_card_is_set_back_is_opened_and_the_card_built`

No file of `unlit/` changes. No file other than the test file changes. Every name the tests need is already imported
(`a_board`, `a_story`, `finished`, `joined`, `launched`, `phases`, `playing`, `run_rows`, `branch`, `Held`,
`HANG_GUARD`, `INTEGRATED_BRANCH`, `CardSeed`, `marked`, `git`, `REPO`) or is a helper of the file (`run_milestone`,
`driven`, `noticed`, `held_by_the_integration`). One module constant is added, before the first new test:

- `KNOWN = "on the board since the run started: "` — the prefix of every `board_fault_known` text
  (`unlit/modules/runs/application/services/milestone_preflight_service.py:35`, `_KNOWN`, private, so it is not
  imported; the engine tests define the same constant at `test_milestone_engine_service.py:1887`).

At most one small helper may be added, only if two of the new tests would otherwise repeat four equal statements
(`no-duplicates`): `edited_elsewhere(w: Wired) -> None`, "while `b1` is implemented, `b2` joins the story `B`, blocked by
`b1`", used by tests 1 and 2. Its docstring states that contract only.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-KNOWN`, `R-LINK`, `R-REOPEN` (the requirements the card names). | card "Spec:" line; design §2 |
| A replan of a fresh run judges by the full rules only the stories an edit touched; the run keeps the tree of its first, fresh preflight and hands it to every replan as `accepted`. | design D14, l.432-445 of the design file |
| A story is touched when the first tree does not hold it, or its in-play subtasks differ from the first tree's: ids, order, or, for a card the run neither built nor began, whether it is finished. | design D14 l.439-441 |
| The links of an untouched story are judged as the start judged them: what the lookup and `before_finished` say of it are warnings (`board_fault_known`, put in the report), never a refusal. | design D14 l.444-446 |
| A story `done` now and `done` in the first tree stays closed unless it gained an open card (open now and not open in the first tree, or built or begun by this run). A story open in the first tree, or not in it, is never closed by this rule: `done` now with an open card, it is opened again. | design D14 l.447-451 |
| Edit one story while another has an old fault (a finished card of an earlier run whose link is broken, a `done` story with a forgotten open card): the run plans again for the edit; the old fault is a warning (`board_fault_known`), the `done` story stays closed. | design §9 l.813 (table row "Edit one story of a run that started fresh …") |
| Add a card to a `done` story that also holds a forgotten open card: the story is opened again and both cards are built. | design §9 l.814 (row "Add a card to a `done` story …") |
| Each `warnings` text the run has not met before is recorded as one `warning` notice `{"code": "board_fault_known", "text": <text>}`, so each text is one notice and one report warning per run however many replans meet it. | `unlit/modules/runs/application/services/milestone_engine_service.py` docstring, l.226-232 |
| A fresh run's first preflight makes no stack lookup and has `warnings == ()`. | `milestone_preflight_service.py` docstring, l.100-127 |
| Text of a broken link, exactly: `branch <branch> of done card <id>, which this run did not build, does not hold <before>, the branch of the card before it; merge <before> into <branch>, or cancel card <id>`; as a known fault it follows `on the board since the run started: `. | `unlit/modules/runs/application/services/story_census_service.py`, `_unlinked_text`; `milestone_preflight_service.py`, `_stack_warnings` |
| The refusal of a touched story with a broken link, and what a kill and `unlit resume` do with these boards, are cases of card 3.2 and need no whole run. | card description |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; changes of the board only from `calls`, one card at a time; never loosen or edit an existing assertion; aim at 300 changed lines, stop above 400; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. Tier

All four tests are service-tier tests of `MilestoneRunService` in `test_milestone_run_service.py`, over
`w.milestone_runs()` (through the file's `run_milestone`, with the wired replan) and the scripted agent. Why this tier:
the behavior is the seam of five parts that only a whole run joins — the first fresh preflight (which keeps the first
tree), the watch of the board (which notices the edit), the replan's preflight (which judges touched stories in full and
the others as the start did), the replan's preparation (which records `board_fault_known` notices and re-rolls stories)
and the report. The pure rules (`judged_stories`, `closed_again`, `before_finished`) and the engine tier already have
their own tests (`test_milestone_engine_service.py:1900-1930`); this card proves the user-visible outcome of a real run.
Real git is needed because a broken link is a fact of real branches (`merge-base --is-ancestor`).

## 4. How every test steers the run

- Boards are built with `a_board(a_story(...), ...)` of `milestone_program.py`. `a_story(..., done=[...])` writes the
  titled cards `done`; `finished(w, *titles)` cuts each titled card's branch from `main` with one commit. So
  `finished(w, "a1", "a2")` makes two branches neither of which holds the other: `a2`'s link is broken.
- A change of the board in the middle of a run is made from inside an agent's phase,
  `playing(w, calls={(title, phase): effect})`; the effect runs on that lane's own thread before the agent answers.
  `calls` is keyed by the titles `w.ids` holds when `playing` is called. Effects use only `joined` (with a `CardSeed`)
  and `marked`; only one effect at a time changes the board.
- Tests 1 to 3 run one lane at a time (the `run_milestone` default). Story `A` is `done` at the start, so `b1` is the
  first card launched.
- Test 4 runs two lanes (`max_concurrent=2`) and orders them with a `Held` on `board.comment_add` of
  `w.app.ports.runs.board` (pytest's `monkeypatch`), as card 6.8's test 4 does: lane `A` is held at the first comment on
  `a1`, which a lane posts only after it recorded `a1` `done`; `b1`'s effect waits for `held.entered` at most
  `HANG_GUARD` and asserts it was set, then changes the board, then sets `held.go`. The test asserts
  `held.released == [True]`.
- Every test runs with the wired replan, whose pause fails the test if the run ever waits for the board: no board in
  these tests is ever refused, so `noticed(w, "board_change_refused") == []` in each.
- `noticed(w, code)` is the file's helper (l.1121): the payloads of the `warning` events of `code`, oldest first.

## 5. The tests

Each expected outcome is observable behavior of the run; every assertion below is one the test makes.

### Test 1 — `test_an_edit_elsewhere_does_not_refuse_a_finished_story_whose_link_is_broken_from_the_start`

Arrange: `w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]), a_story("B", "b1"))`;
`finished(w, "a1", "a2")`;
`playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})`.
Act: `report = run_milestone(w)`.

Expected:
- `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
- Only `B`'s cards are built, the new one once: `launched(w) == ["b1", "b2"]`;
  `phases(w).count(("b2", "implement")) == 1`; `driven(w) == [("b1", "main"), ("b2", branch(w, "b1"))]`.
- The run planned again for the edit and was never refused:
  `[(n["added"], n["removed"]) for n in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]`;
  `noticed(w, "board_change_refused") == []`.
- One notice names `a2`: `[told] = noticed(w, "board_fault_known")` and `told["text"]` equals
  `KNOWN + f"branch {branch(w, 'a2')} of done card {w.ids['a2']}, which this run did not build, does not hold {branch(w, 'a1')}, the branch of the card before it; merge {branch(w, 'a1')} into {branch(w, 'a2')}, or cancel card {w.ids['a2']}"`.
- The report's warnings hold that text once: `report["warnings"].count(told["text"]) == 1`.
- Story `A` is not touched on the board: `(w.statuses()["A"], w.statuses()["a2"]) == ("done", "done")`.
- `B` is integrated: `w.ids["B"] in report["integrated"]["merged"]` and
  `held_by_the_integration([branch(w, "b2")]) == [True]`. Whether `A` is in `merged` is not asserted (not on this card).

### Test 2 — `test_an_edit_elsewhere_does_not_open_a_done_story_that_held_an_open_card_from_the_start`

Arrange: `w = a_board(a_story("A", "a1", "a2", done=["A", "a1"]), a_story("B", "b1"))` (`A` is `done`, `a2` is
`todo`: the forgotten card); `finished(w, "a1")`; the same edit as test 1 (`b2` joins `B` while `b1` is implemented).
Act: `report = run_milestone(w)`.

Expected:
- `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
- The forgotten card is never launched: `launched(w) == ["b1", "b2"]` and
  `[title for title, _ in phases(w) if title == "a2"] == []`.
- Its story stays `done` on the board, the card `todo`:
  `(w.statuses()["A"], w.statuses()["a2"]) == ("done", "todo")`.
- One replan, adding `b2` only: `[(n["added"], n["removed"]) for n in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]`;
  `noticed(w, "board_change_refused") == []`.
- `B`'s new card is built once and integrated: `phases(w).count(("b2", "implement")) == 1`;
  `held_by_the_integration([branch(w, "b2")]) == [True]`.

### Test 3 — `test_a_card_added_to_that_story_opens_it_again_and_both_cards_are_built`

Arrange: the board of test 2 (`w = a_board(a_story("A", "a1", "a2", done=["A", "a1"]), a_story("B", "b1"))`;
`finished(w, "a1")`), but the edit adds the card to the `done` story:
`playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})`.
Act: `report = run_milestone(w)`.

Expected:
- `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
- Both the forgotten card and the new one are launched, in chain order, each once:
  `launched(w) == ["b1", "a2", "a3"]`;
  `[phases(w).count((title, "implement")) for title in ("a2", "a3")] == [1, 1]`.
- Each stacks on the card before it: `driven(w) == [("b1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]`.
- One replan, adding `a2` and `a3` to the plan: the single `board_replan` notice's `added` holds both ids, as
  `sorted(n["added"]) == sorted([w.ids["a2"], w.ids["a3"]])` with `n["removed"] == []`;
  `noticed(w, "board_change_refused") == []`; `noticed(w, "board_fault_known") == []`.
- The story is done again on the board:
  `(w.statuses()["a2"], w.statuses()["a3"], w.statuses()["A"]) == ("done", "done", "done")`.
- Both stories are integrated: `sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])`;
  `held_by_the_integration([branch(w, "a3"), branch(w, "b1")]) == [True, True]`.

If the replan notice reports `added` differently (for example only `a3`, because the notice lists only cards new to the
board), that is not a defect of `unlit/`: the planner checks the notice's documented contract in
`milestone_engine_service.py` / `replan_service.py` and asserts what it states for "cards the new plan takes that the
plan in force did not". The launch, phase, branch, status and merge assertions above do not change.

### Test 4 — `test_a_story_the_run_closed_whose_canceled_card_is_set_back_is_opened_and_the_card_built`

Arrange: `w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2"))` (two independent stories, both open in the
first tree). Lane `A` is held at `a1`'s first comment:
`held = Held(lambda card, *_: card == w.ids["a1"])`;
`monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))` with `board = w.app.ports.runs.board`.
A list `seen: list[str] = []`. Effects:

- `("b1", "implement")`: `assert held.entered.wait(HANG_GUARD)`; `marked(w, "a2", "canceled")`; `held.go.set()`.
  `a1` is built; `a2`, the last open card of `A`, is canceled before it starts; the replan's re-roll writes `A` `done`.
- `("b2", "implement")`: `seen.append(w.statuses()["A"])`; `marked(w, "a2", "todo")`.

Act: `report = run_milestone(w, max_concurrent=2)`.

Expected:
- `held.released == [True]`.
- The run closed `A` before `a2` was set back: `seen == ["done"]`.
- `a2` is launched once, after the set-back, and the run does not end before it is `done`:
  `phases(w).count(("a2", "implement")) == 1`; `launched(w)[-1] == "a2"`;
  `(report["done"], run_rows(w)) == (True, ["started", "done"])`;
  `(w.statuses()["a2"], w.statuses()["A"]) == ("done", "done")`.
- `a2` stacks on `a1`: `("a2", branch(w, "a1")) in driven(w)`.
- Every other card is built once: `[phases(w).count((t, "implement")) for t in ("a1", "b1", "b2")] == [1, 1, 1]`.
- Never refused, and no old fault told (`A` was open in the first tree):
  `noticed(w, "board_change_refused") == []`; `noticed(w, "board_fault_known") == []`.
- Both stories are integrated: `sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])`;
  `held_by_the_integration([branch(w, "a2"), branch(w, "b2")]) == [True, True]`.
- No count of `board_replan` notices is asserted: whether the run plans again once (at the set-back) or twice (also at
  the cancel) is not this card's behavior; the card's claim is the launch and the end.

## 6. Error paths and stops

- A test that fails as written is a defect of an earlier card (the preflight's `accepted` judgment, the watch, the
  replan, the re-roll): stop, report the test and what it shows (the actual launches, statuses, notices and the run's
  end), and do not edit `unlit/`. In particular: a run that ends `escalated` or waits for the board in test 1 (the
  untouched broken link refused), `a2` launched in test 2 (the `done` story opened), `a2` not launched in test 3 or 4, a
  `board_fault_known` notice repeated, or a run that ends `done` in test 4 with `a2` still `todo`.
- A test whose own steering misfires is not a defect of `unlit/`: a `Held` wait that times out, `held.released` not
  `[True]`, or in test 4 `seen` empty (`b2` never implemented after the cancel). Fix the steering only; never weaken an
  expected outcome of section 5 to make it pass. In test 4, `seen == ["todo"]` or `["in_progress"]` means `b2` ran
  before the replan re-rolled `A`: that is a finding about when the run plans again; report it.
- If the diff exceeds 400 changed lines, stop and say where it would split: tests 1 and 2 (edits elsewhere) in one
  card, tests 3 and 4 (a `done` story opened again) in another.

## 7. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `milestone_program.py`, `wired.py`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `tests/recordings/`, `pyproject.toml`, `uv.lock`.
- The refusal of a touched story with a broken link, and the full judgment of a kill and `unlit resume` over these
  boards (`test_without_the_tree_of_the_start_every_story_is_judged_in_full`): card 3.2.
- An open card before a finished one in an untouched story (`before_finished` as a known fault), a finished card of an
  earlier run whose branch is gone, and two faults told in order: already at the engine tier
  (`test_milestone_engine_service.py:1900-1930`).
- A card the run built set back to `todo` (`mark_repaired`, design §9), left-out warnings (card 6.8), resumes after a
  kill (cards 6.6, 6.7), two milestones at once (story S7).

## 8. Checks this card runs in a step

Only these, never the whole suite or a folder:

- `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "edit_elsewhere or card_added_to_that_story or canceled_card_is_set_back"`
- `uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
- `uv run ruff check`
- `uv run xarch check --strict`

The verify step runs the gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.

# 6.9 tests: a fresh run and what was on its board when it started — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Four milestone-run tests that prove an edit neither stops nor widens a fresh run because of something that was on the board when the run started and that the edit did not touch: an old broken stack link is told once as a known fault, a `done` story's forgotten open card stays unbuilt, a card added to that story opens it again and both cards are built, and a story the run itself closed is opened again when its canceled card is set back.

**Architecture:** Tests only. One module constant (`KNOWN`) and four tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after `test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`. Each test builds a board with `a_board(a_story(...))`, changes it from inside one agent phase (`playing(w, calls=...)`), runs a fresh milestone run with the wired replan (`run_milestone(w)`) over real git, and asserts the run's launches, branches, notices, board statuses, report and integration.

**Tech Stack:** Python 3, pytest (`pytest-xdist`), real `git` and the real board and run store (SQLite) in the sandbox, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/6-9-tests-a-fresh-run-a6d6a063.md` (prepended above).

## Global Constraints

- Tests only: no file of `unlit/` changes; no file other than `tests/modules/runs/application/services/test_milestone_run_service.py` changes.
- No import changes: every name is already imported (`a_board`, `a_story`, `finished`, `joined`, `launched`, `phases`, `playing`, `run_rows`, `branch`, `Held`, `HANG_GUARD`, `CardSeed`, `marked`) or is a helper of the file (`run_milestone`, `driven`, `noticed`, `held_by_the_integration`).
- One module constant, before the first new test: `KNOWN = "on the board since the run started: "`. It is not imported from `unlit/` (`_KNOWN` is private).
- At most one helper, `edited_elsewhere(w: Wired) -> None`, and only if `xarch check --strict` reports `no-duplicates` (`min_statements: 4`) on the new lines of tests 1 and 2 (Step 8). Its docstring states the contract only.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only.
- Real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`, `milestone_program.py` or `wired.py`.
- No sleep, no wall clock; the one wait is `held.entered.wait(HANG_GUARD)`, and its result is asserted.
- Changes of the board only from `calls`, one card at a time; effects use only `joined` (with a `CardSeed`) and `marked`.
- Every test runs with the wired replan (the `run_milestone` default); no board is ever refused, so each test asserts `noticed(w, "board_change_refused") == []`.
- Never loosen or edit an existing assertion, test, guard or gate.
- Aim at 300 changed lines, stop above 400 (`git diff -M --numstat`, plans and specs not counted); the split would be tests 1 and 2 (edits elsewhere) in one card, tests 3 and 4 (a `done` story opened again) in another.
- A failing expected outcome is a defect of an earlier card: stop and report the test and what it shows (the actual launches, statuses, notices and the run's end); do not edit `unlit/`. A misfire of the test's own steering (a `Held` wait that times out, `held.released != [True]`, `seen` empty in test 4) is fixed in the steering only; never weaken an expected outcome.
- Steps run only this file's tests (`-k` on the new names, or the whole file), `uv run ruff check`, `uv run xarch check --strict`; never the whole suite. Wrap pytest in `timeout 900`.
- Line length is 140 (`ruff.toml`).

## Review Focus

1. A known fault must not be told again by every replan, or a long run's report fills with one line many times: test 1 pins exactly one `board_fault_known` notice (`[told] = ...`) and `report["warnings"].count(told["text"]) == 1`.
2. A fresh run's first preflight makes no stack lookup, so an untouched broken link must never surface as a refusal or a board wait: every test runs the wired replan and pins `noticed(w, "board_change_refused") == []` and `(report["done"], run_rows(w)) == (True, ["started", "done"])`.
3. The forgotten card of a `done` story must not be built by an edit of another story, and its story must not be rewritten on the board: test 2 pins that `a2` is never in `phases(w)` and that `(A, a2)` stay `("done", "todo")`.
4. When the `done` story is opened again, the forgotten card must stack on the last finished card, and the new card on it, each built once: test 3 pins `driven(w)` exactly and the implement counts `[1, 1]`.
5. A story the run closed must not end the run while a card set back to `todo` is open: test 4 pins `a2` launched last, implemented once, and both `a2` and `A` `done` after the run, with `seen == ["done"]` proving the run had closed `A` first.

Each line is pinned by an assertion the spec's §5 lists; this plan adds no assertion the spec does not name. The one place the plan departs from §5's literal wording is test 3's `added`, which §5 allows (see Step 5).

---

### Task 1: Four tests of a fresh run and what was on its board when it started

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` — append after the last line, l.1864 (end of `test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`).

**Interfaces:**
- Consumes (all exist and are already imported or defined in the file):
  - From `tests.modules.runs.application.services.milestone_program`: `a_board(*stories) -> Wired`; `a_story(title, *subtasks, blocked_by=(), done=()) -> list[CardSeed]` (each subtask blocked by the one before it; titles in `done` are `done`, the others `todo`); `finished(w, *subtasks) -> None` (each subtask's branch cut from `main` with one commit, so two finished branches never hold each other); `playing(w, plays=None, calls=None) -> None` (keys `(title, phase)`; an effect runs on that lane's thread before the agent answers); `joined(w, *seeds) -> None`; `launched(w) -> list[str]` (titles in order of first launch); `phases(w) -> list[tuple[str, str]]`; `branch(w, title) -> str`; `run_rows(w) -> list[str]`; `Held(when)` with `.before(real)`, `.entered`, `.go` (`threading.Event`) and `.released: list[bool]`; `HANG_GUARD = 30.0`.
  - From `tests.modules.runs.application.wired`: `Wired` (`.ids: dict[str, str]`, `.statuses() -> dict[str, str]`, `.app.ports.runs.board` with `comment_add(card_id, ...)`), `CardSeed(title, parent=..., blocked_by=...)`, `marked(w, title, status) -> None`.
  - From this file: `run_milestone(w, supervisors=None, *, replans="wired", **overrides) -> dict` (`max_concurrent` defaults to 1), `noticed(w, code) -> list[dict]` (payloads of `warning` events of `code`, oldest first), `driven(w) -> list[tuple[str, str]]` (each launched subtask with its stored base branch), `held_by_the_integration(branches) -> list[bool]`.
  - `board_replan` payload (`unlit/modules/runs/application/services/replan_service.py:266-271`): `added`, `removed`, the sorted lists of `plan_changes(plan in force, new plan, taken)` (`unlit/modules/runs/application/logic/pending_work.py:42-57`): `added` holds the remaining subtasks of the new plan that the plan in force does not hold **in any status or story**.
  - The broken-link text (`unlit/modules/runs/application/services/story_census_service.py:136-139`): `branch <branch> of done card <id>, which this run did not build, does not hold <before>, the branch of the card before it; merge <before> into <branch>, or cancel card <id>`, prefixed by `on the board since the run started: ` as a known fault (`milestone_preflight_service.py:35`).
- Produces (new, in this file): `KNOWN: str`, used by test 1.

- [ ] **Step 1: Write `KNOWN` and test 1, a broken link of a finished story told once while another story is edited**

Append to the end of the file (two blank lines before `KNOWN` and before each `def`):

```python
KNOWN = "on the board since the run started: "


def test_an_edit_elsewhere_does_not_refuse_a_finished_story_whose_link_is_broken_from_the_start():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]), a_story("B", "b1"))
    finished(w, "a1", "a2")
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = run_milestone(w)

    unlinked = (
        f"branch {branch(w, 'a2')} of done card {w.ids['a2']}, which this run did not build, does not hold "
        f"{branch(w, 'a1')}, the branch of the card before it; merge {branch(w, 'a1')} into {branch(w, 'a2')}, "
        f"or cancel card {w.ids['a2']}"
    )
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), phases(w).count(("b2", "implement"))) == (["b1", "b2"], 1)
    assert driven(w) == [("b1", "main"), ("b2", branch(w, "b1"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert noticed(w, "board_change_refused") == []
    [told] = noticed(w, "board_fault_known")
    assert told["text"] == KNOWN + unlinked
    assert report["warnings"].count(told["text"]) == 1
    assert (w.statuses()["A"], w.statuses()["a2"]) == ("done", "done")
    assert w.ids["B"] in report["integrated"]["merged"]
    assert held_by_the_integration([branch(w, "b2")]) == [True]
```

Whether `A` is in `report["integrated"]["merged"]` is not asserted (spec §5, test 1).

- [ ] **Step 2: Run test 1**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_an_edit_elsewhere_does_not_refuse_a_finished_story_whose_link_is_broken_from_the_start`
Expected: PASS (1 passed). The behavior is built by earlier cards, so this card has no RED step in `unlit/`; the test passes at once. If it fails, stop and report the failing assertion and what the run did: `report["done"]`, `report.get("phase")`, `report.get("detail")`, `launched(w)`, `noticed(w, "board_change_refused")`, `noticed(w, "board_fault_known")`. A run that ends `escalated` or waits for the board means the untouched broken link was refused: a defect of an earlier card; do not edit `unlit/`.

- [ ] **Step 3: Write test 2, a `done` story's forgotten open card left alone while another story is edited**

Append after test 1:

```python
def test_an_edit_elsewhere_does_not_open_a_done_story_that_held_an_open_card_from_the_start():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1"]), a_story("B", "b1"))
    finished(w, "a1", "a2")
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (launched(w), [title for title, _ in phases(w) if title == "a2"]) == (["b1", "b2"], [])
    assert (w.statuses()["A"], w.statuses()["a2"]) == ("done", "todo")
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["b2"]], [])]
    assert noticed(w, "board_change_refused") == []
    assert phases(w).count(("b2", "implement")) == 1
    assert held_by_the_integration([branch(w, "b2")]) == [True]
```

Why `finished(w, "a1", "a2")` and not the spec's `finished(w, "a1")`: the integration merges the tip of every story, and a story's tip is the branch of its last card "whatever its status" (`stack_geometry.story_tip`). With no branch for the forgotten `a2`, the run ends `escalated` at `integrate` ("story tip ... does not exist"), checked by running this test. Cutting `a2`'s branch (the card stays `todo`; `finished` only cuts branches) lets the run end `done`; every expected outcome of spec §5 test 2 is unchanged. Test 3 needs no branch for `a2`: the run builds it.

- [ ] **Step 4: Run test 2**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_an_edit_elsewhere_does_not_open_a_done_story_that_held_an_open_card_from_the_start`
Expected: PASS (1 passed). If it fails, stop and report: `a2` in `phases(w)` or `A` no longer `done` means the edit of `B` opened the untouched `done` story, a defect of an earlier card; report `launched(w)`, `w.statuses()` for `A`, `a2`, and the `board_replan` notices; do not edit `unlit/`.

- [ ] **Step 5: Write test 3, a card added to that `done` story opens it again and both cards are built**

Append after test 2:

```python
def test_a_card_added_to_that_story_opens_it_again_and_both_cards_are_built():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1"]), a_story("B", "b1"))
    finished(w, "a1")
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("a3", parent="A", blocked_by=["a2"]))})

    report = run_milestone(w)

    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert launched(w) == ["b1", "a2", "a3"]
    assert [phases(w).count((title, "implement")) for title in ("a2", "a3")] == [1, 1]
    assert driven(w) == [("b1", "main"), ("a2", branch(w, "a1")), ("a3", branch(w, "a2"))]
    assert [(notice["added"], notice["removed"]) for notice in noticed(w, "board_replan")] == [([w.ids["a3"]], [])]
    assert (noticed(w, "board_change_refused"), noticed(w, "board_fault_known")) == ([], [])
    assert (w.statuses()["a2"], w.statuses()["a3"], w.statuses()["A"]) == ("done", "done", "done")
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, "a3"), branch(w, "b1")]) == [True, True]
```

Why `added` is `[a3]` and not `[a2, a3]`: spec §5 test 3 tells the planner to assert what the notice's documented contract states. `plan_changes` (`pending_work.py:45-46`) puts in `added` only the remaining subtasks of the new plan that the plan in force does not hold "in any status or story". The plan in force is the first plan, the census of `flatten_milestone` (`unlit/modules/runs/application/logic/flatten_milestone.py:10-16`), which keeps every live story, a `done` one included, with all its live subtasks; so it holds `a2` (in `A`, `todo`), and only `a3` is new. If the run shows `added == sorted([w.ids["a2"], w.ids["a3"]])` instead, with `removed == []`, the first plan did not hold the `done` story: that is the other form spec §5 names, so replace only this one assertion with
`assert [(sorted(notice["added"]), notice["removed"]) for notice in noticed(w, "board_replan")] == [(sorted([w.ids["a2"], w.ids["a3"]]), [])]`
and say so in the report. Any other `board_replan` list (two notices, a `removed` id, an `added` without `a3`) is a finding: stop and report it.

- [ ] **Step 6: Run test 3**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_card_added_to_that_story_opens_it_again_and_both_cards_are_built`
Expected: PASS (1 passed). If `a2` is not launched, or `a3` is launched without `a2`, or either is built twice, the `done` story that gained an open card was not opened again correctly: stop and report `launched(w)`, `driven(w)`, `w.statuses()` and the notices; do not edit `unlit/`.

- [ ] **Step 7: Write test 4, a story the run closed is opened again when its canceled card is set back**

Append after test 3:

```python
def test_a_story_the_run_closed_whose_canceled_card_is_set_back_is_opened_and_the_card_built(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", "b2"))
    board = w.app.ports.runs.board
    held = Held(lambda card, *_: card == w.ids["a1"])
    monkeypatch.setattr(board, "comment_add", held.before(board.comment_add))
    seen: list[str] = []

    def canceled_once_a1_is_built() -> None:
        assert held.entered.wait(HANG_GUARD)
        marked(w, "a2", "canceled")
        held.go.set()

    def set_back() -> None:
        seen.append(w.statuses()["A"])
        marked(w, "a2", "todo")

    playing(w, calls={("b1", "implement"): canceled_once_a1_is_built, ("b2", "implement"): set_back})

    report = run_milestone(w, max_concurrent=2)

    assert (held.released, seen) == ([True], ["done"])
    assert (report["done"], run_rows(w)) == (True, ["started", "done"])
    assert (phases(w).count(("a2", "implement")), launched(w)[-1]) == (1, "a2")
    assert (w.statuses()["a2"], w.statuses()["A"]) == ("done", "done")
    assert ("a2", branch(w, "a1")) in driven(w)
    assert [phases(w).count((title, "implement")) for title in ("a1", "b1", "b2")] == [1, 1, 1]
    assert (noticed(w, "board_change_refused"), noticed(w, "board_fault_known")) == ([], [])
    assert sorted(report["integrated"]["merged"]) == sorted([w.ids["A"], w.ids["B"]])
    assert held_by_the_integration([branch(w, "a2"), branch(w, "b2")]) == [True, True]
```

How the steering works: lane `A` posts its first comment on `a1` only after it recorded `a1` `done`; the `Held` stops that comment until `b1`'s implement has canceled `a2` (the last open card of `A`), so `a2` never starts in that round and the replan's re-roll writes `A` `done`. `b2`'s implement then reads `A` (expected `done`) and sets `a2` back to `todo`; `A` was open in the first tree, so the next replan opens it again and `a2` is built. No count of `board_replan` notices is asserted (spec §5 test 4).

- [ ] **Step 8: Run test 4**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k test_a_story_the_run_closed_whose_canceled_card_is_set_back_is_opened_and_the_card_built`
Expected: PASS (1 passed).
Steering misfires, fixed in the steering only: `held.entered.wait` times out (an `AssertionError` inside `b1`'s implement: lane `A` posted no comment on `a1` within `HANG_GUARD`); `held.released != [True]`; `seen == []` (`b2` was never implemented after the cancel). Never change an expected outcome.
Findings, to stop and report (do not edit `unlit/`): `seen == ["todo"]` or `["in_progress"]` (`b2` ran before the replan re-rolled `A`: a finding about when the run plans again); `a2` never launched, or the run ends `done` with `a2` still `todo` (the run ended before the set-back card was built); `a2` built twice.

- [ ] **Step 9: Run the whole test file**

Run: `timeout 900 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: PASS, every test of the file, the four new ones included. If an existing test fails, stop and report it.

- [ ] **Step 10: Lint, architecture and size**

Run: `uv run ruff check` — Expected: `All checks passed!` (fix only line length, import order or formatting in the new lines; never add a `# noqa`).
Run: `uv run xarch check --strict` — Expected: no violations. Never loosen a guard. If `no-duplicates` names the new lines of tests 1 and 2, add this helper just before test 1 (after `KNOWN`) and replace, in tests 1 and 2 only, the `playing(...)` line with `edited_elsewhere(w)`:

```python
def edited_elsewhere(w: Wired) -> None:
    """While `b1` is implemented, `b2` joins the story `B`, blocked by `b1`."""
    playing(w, calls={("b1", "implement"): lambda: joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))})
```

If `no-duplicates` names any other lines, reorder only the new tests' independent `assert` statements (never drop or change one) until it passes, and say so in the report.
Run: `git diff -M --numstat` — Expected: one file, `tests/modules/runs/application/services/test_milestone_run_service.py`, about 85 added lines (about 90 with the helper); well under 400.
Run: `git diff -U0 tests/modules/runs/application/services/test_milestone_run_service.py | grep -n "^+.*#"` — Expected: no output (no `#` comment among the new lines).

- [ ] **Step 11: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -m "test(runs): an edit of a fresh run neither stops nor widens it for what was on the board when it started

Plan-Hash: <the Plan-Hash of this card's docs commit>"
```

The commit message carries the `Plan-Hash` trailer of the docs commit that added this spec and plan: read it with `git log -1 --format=%B -- docs/superpowers/plans/6-9-tests-a-fresh-run-a6d6a063.md` and copy its `Plan-Hash:` line.

---

## Self-review against the spec

- §1: four tests with the exact names, in the given order, appended after `test_a_built_card_deleted_while_the_milestone_runs_is_named_as_left_out`; `KNOWN` before the first; no import change; no file of `unlit/`; the optional `edited_elsewhere` only on a `no-duplicates` report, with its contract-only docstring: Steps 1, 3, 5, 7, 10.
- §2: R-KNOWN (test 1: one notice, one report warning, the exact text), R-LINK (test 1: untouched link a warning, never a refusal), R-REOPEN (tests 2, 3, 4: a `done` story stays closed unless it gained an open card; a story open in the first tree is opened again); design §9 rows l.813 (tests 1, 2) and l.814 (test 3); the card rules: Global Constraints.
- §3 tier: service tier of `MilestoneRunService`, the one file, real git, the wired replan: Task 1 Files, Steps 1-7.
- §4: boards from `a_board(a_story(...))`; `finished(w, "a1", "a2")` for the broken link; effects only `joined` and `marked`; tests 1-3 one lane; test 4 `max_concurrent=2` with a `Held` on `board.comment_add` for `a1`, its wait asserted and `held.released == [True]`; `board_change_refused == []` in every test: Steps 1, 3, 5, 7.
- §5 test 1: done and rows; launched `[b1, b2]`, `b2` implement once; driven; one replan adding `b2`; no refusal; one `board_fault_known` with the exact text; once in the report warnings; `A`, `a2` `done`; `B` merged; `b2` held: Step 1.
- §5 test 2: done and rows; launched `[b1, b2]`, `a2` never in `phases`; `A` `done`, `a2` `todo`; one replan adding `b2`; no refusal; `b2` implement once and held: Step 3.
- §5 test 3: done and rows; launched `[b1, a2, a3]`; implement `[1, 1]`; driven; one replan (its `added` per the documented contract, §5's allowance, Step 5); no refusal, no known fault; statuses `done`; both merged; `a3`, `b1` held: Step 5.
- §5 test 4: `held.released == [True]`; `seen == ["done"]`; `a2` implement once and launched last; done and rows; `a2`, `A` `done`; `a2` on `a1`; `a1`, `b1`, `b2` implement once; no refusal, no known fault; both merged; `a2`, `b2` held; no replan count: Step 7.
- §6 error paths: stop-and-report for defects, steering-only fixes for misfires, the 400-line split: Steps 2, 4, 6, 8 and Global Constraints.
- §7 out of scope untouched. §8 checks: only the listed commands: Steps 2, 4, 6, 8, 9, 10.
- Review Focus: all five lines are pinned by the spec's own assertions (Steps 1, 3, 5, 7); no extra assertion added.
- Placeholder scan: the only `<...>` is the `Plan-Hash` value, which the docs commit creates after this plan; Step 11 says where to read it.
- Names and signatures match the files read: `a_board`, `a_story`, `finished`, `playing`, `joined`, `launched`, `phases`, `branch`, `run_rows`, `Held`, `HANG_GUARD`, `CardSeed`, `marked`, `Wired.ids`, `Wired.statuses`, `Wired.app.ports.runs.board.comment_add`, `run_milestone`, `noticed`, `driven`, `held_by_the_integration`, `plan_changes`, `flatten_milestone`.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 8e40a3fa -->
