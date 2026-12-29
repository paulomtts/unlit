# 6.6 tests: a run killed around a replan resumes — design spec

Card `22c7eea5` (plan card 6.6 of `docs/superpowers/plans/2026-12-28-live-board-3.md` on the local branch
`docs/live-board-3-spec`). Kind: behavior, tests only. Plan-Key `live-board-3/kill-resume`. Estimate about 170
counted lines; the shapes below need about 120. After card 6.5 (`83d13959`, merged at `6326831a`: its four tests and
their helpers are the last lines of the test file).

## 1. Goal

`unlit resume` goes on from wherever a run that follows its board was killed or escalated around a replan. Over a
whole milestone run, wired as `bootstrap/` wires it, three tests prove that:

1. a run killed while it waits for a board it cannot plan leaves its row `started` and no lease; once the board is
   fixed, the resume plans from the board and ends `done`, each card launched once over both lives;
2. a run killed at the first launch after an accepted replan that added a card under a finished story leaves that
   story open on the board; the resume builds the added card and ends `done`;
3. a run that escalated after waiting for a refused board, resumed while nobody fixed the board, is refused by the
   resume with the very text the run recorded as its `detail`, and the resume changes nothing stored.

The tests are appended at the end of `tests/modules/runs/application/services/test_milestone_run_service.py`, after
`test_a_card_whose_done_mark_was_missed_is_built_once`, in this order:

1. `test_a_run_killed_while_it_waits_for_the_board_resumes_from_the_board`
2. `test_a_run_killed_right_after_a_replan_recorded_its_plan_resumes_and_builds_the_added_card`
3. `test_a_resume_after_a_refused_board_that_nobody_fixed_refuses_with_the_same_text`

with the two helpers of section 6, placed just before the first of them. No file of `unlit/` changes. No other file
changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-CONTROL`: the lease, the heartbeat and the control window are never interrupted by a replan; the run row stays `started` from start to end. | design §2 l.224 |
| `R-REOPEN`: a card added under a `done` story is run; the story is opened on the board when the plan is accepted. | design §2 l.218 |
| One plan function: a board the replan refuses is a board `unlit resume` refuses, with the same text. | design D3 l.347-358 (l.350) |
| A refused read waits `BLOCKER_POLL_SECONDS` (60 s); `BOARD_WAIT_POLLS = 30` reads with the same refusal end the run `escalated`, which can be resumed; the refusal text is `<error type name>: <message>`. | design D4 l.360-368, §2 `R-WAIT` |
| A kill at any point: the run row stays `started`, the lease goes stale, `unlit resume` plans from the board by the same rules. During the wait: the resume refuses the same board with the same text until it is fixed. After `_board_caught_up` and before the rows: the story is open on the board, which is what the next plan reads. | design §6.3 l.709-712 |
| The built-work text, rule 4: `card <open id> is open and stands before card <id>, which this run already built; set it done again, or move it after the built cards`. | `unlit/modules/runs/application/logic/built_work.py`, already pinned by `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` |
| `Killed` of `tests/modules/runs/graph_works.py:9` is a `BaseException` that is neither an `Exception`, a `KeyboardInterrupt` nor a cancellation: it stands for a kill of the process. | test file import l.64 |
| Card rules: tests only; no `#` comments; docstrings state the contract only; real code wired as `bootstrap/` wires it, only edges faked, `git` real in the sandbox repository; nothing added to `tests/fakes/`; no sleep, no wall clock; one card at a time changes the board; never loosen or edit an existing assertion; stop above 400 changed lines; a failing test is a defect of an earlier card: stop and report it, do not edit `unlit/`. | card description, "Rules", "Safety", "Stop" |

Where the card differs from the plan or the design, the card is right.

## 3. How every test steers the run

- The board is `a_board(...)` of `tests/modules/runs/application/services/milestone_program.py`. Tests 1 and 3 have one
  story `A` (`a1`, `a2`). Test 2 has `A` (`a1`) and `B` (`b1`) with `done=["B", "b1"]` and `finished(w, "b1")`: `B`
  is finished before the run, `b1`'s branch exists, as in `test_a_card_under_a_story_finished_before_the_run_is_built`.
- A board change in the middle of a run is made from inside an agent's phase: `playing(w, calls={(title, phase):
  effect})`, on that lane's own thread before the agent answers. Effects use only `joined` (milestone program) and
  `rechained` (`tests/modules/runs/application/wired.py`).
- A kill is `raise Killed()` from a scripted point: the injected pause of `w.replans(pause)` (test 1), or a call of
  the playing agent (test 2). `Killed` passes through every `except Exception` of the run and out of
  `run_milestone`, which the test catches with `pytest.raises(Killed)`.
- A call keyed by a card added during the run (test 2: `b2`) cannot be given to `playing`, whose keys are the titles
  `w.ids` holds when it is called. The effect that adds `b2` puts the call into the playing agent's own `calls`, keyed
  by `(w.ids["b2"], "explore")`, after `joined`: `agent = w.fakes.launcher.agent`, `assert isinstance(agent,
  CallingAgent)`, `agent.calls[...] = ...`, as test 3 of card 6.5 does. `explore` is the first phase of a card, so the
  kill is at the first launch after the replan. Before the resume the test removes that call again
  (`agent.calls.pop(...)`), so the resume's launch of `b2` is not killed.
- `playing` is called once per test. The same agent serves the first life and the resume, so `launched(w)` and
  `phases(w)` (which read that agent's launches) cover both lives: that is how "launched once over both lives" is
  read. No second `playing(w)` before a resume.
- Test 1's first life runs with `w.replans(killing)`; its resume and test 2 (both lives) run with the wired replan
  (the default), whose pause fails the test if the run ever waits. Test 3 runs both lives with `w.replans(pause)`, a
  pause that only appends.
- All three shapes were tried against the code at `6326831a` in lines appended to the test file and removed again;
  each passed with the run rows, statuses, leases, launches, phases, notices and texts below (the trial did not
  re-read `waited` and the refused-notice count after the two resumes; both follow from a resume that did not wait). The first run of each test in the plan is therefore expected to pass.

## 4. Observable behavior the tests pin

`refusal` is `built_work_refusal(w)` of section 6. "Notices of code X" means `noticed(w, "X")` (the existing helper).
"Launched once each" for titles `t` means `[phases(w).count((title, phase)) for title in t for phase in TASK_PHASES]
== [1] * (len(t) * len(TASK_PHASES))`.

### 4.1 Test 1: killed while it waits for the board (`R-CONTROL`, §6.3 l.709-710)

- Board: `a_board(a_story("A", "a1", "a2"))`, then `put_before_a1_while_it_is_built(w)`: at `("a1", "implement")`
  the card `a0` is added under `A` and `a1` is chained after it, so the next replan is refused with `refusal`.
- Pause `killing(seconds)`: appends `seconds` to `waited`, then raises `Killed()`.
- First life: `run_milestone(w, replans=w.replans(killing))` raises `Killed`. Then:
  - `waited == [60.0]`;
  - `(run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])`: the row stays `started`, no
    lease is left;
  - notices of code `board_change_refused`, as `text`: `[refusal]`; notices of code `board_replan`: `[]`;
  - `launched(w) == ["a1"]`.
- The board is fixed as the existing test of the same refusal fixes it: `rechained(w, "a1")`,
  `rechained(w, "a0", "a1")`, `rechained(w, "a2", "a0")`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `(report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])`;
  - `report["completed"] == [w.ids["a0"], w.ids["a2"]]`;
  - `launched(w) == ["a1", "a0", "a2"]`; launched once each for `("a1", "a0", "a2")`: `a1` is not built again;
  - `driven(w) == [("a1", "main"), ("a0", branch(w, "a1")), ("a2", branch(w, "a0"))]`;
  - `lease_rows(w) == []`; `noticed(w, "board_change_refused")` still holds the one notice;
  - `a2` in the integration (`git(REPO, "merge-base", "--is-ancestor", branch(w, "a2"), INTEGRATED_BRANCH) == ""`);
    `report["integrated"]["merged"] == [w.ids["A"]]`.

### 4.2 Test 2: killed right after a replan recorded its plan (`R-REOPEN`, `R-CONTROL`, §6.3 l.710-712)

- Board: `a_board(a_story("A", "a1"), a_story("B", "b1", done=["B", "b1"]))`, `finished(w, "b1")`.
- Effect on `("a1", "implement")`: `joined(w, CardSeed("b2", parent="B", blocked_by=["b1"]))`, then the call
  `killed` (a local `def killed() -> None: raise Killed()`) put into the agent's `calls` at `(w.ids["b2"],
  "explore")` (section 3).
- First life: `run_milestone(w)` raises `Killed`. Then:
  - `(run_rows(w), stored(w).status, lease_rows(w)) == (["started"], "started", [])`;
  - notices of code `board_replan`, as `(added, removed)`: `[([w.ids["b2"]], [])]`: the replan was accepted;
  - `launched(w) == ["a1"]`: the kill came before `b2`'s first launch was recorded;
  - `(w.statuses()["B"], w.statuses()["b2"]) == ("in_progress", "todo")`: the story is open on the board.
- `agent.calls.pop((w.ids["b2"], "explore"))`.
- Resume: `report = resume_milestone(w)` (wired replan). Then:
  - `(report["done"], report["resumed"], run_rows(w)) == (True, True, ["started", "started", "done"])`;
  - `report["completed"] == [w.ids["b2"]]`;
  - `launched(w) == ["a1", "b2"]`; launched once each for `("a1", "b2")`;
  - `driven(w) == [("a1", "main"), ("b2", branch(w, "b1"))]`;
  - `(w.statuses()["b2"], w.statuses()["B"]) == ("done", "done")`;
  - notices of code `board_replan` still the one of the first life;
  - `b2` in the integration; `report["integrated"]["merged"] == [w.ids["A"], w.ids["B"]]`.

### 4.3 Test 3: a refused board nobody fixed (D3 l.350, §6.3 l.710)

- Board and effect as test 1 (`put_before_a1_while_it_is_built(w)`).
- Pause `pause(seconds)`: appends `seconds` to `waited` and returns.
- First life: `first = run_milestone(w, replans=w.replans(pause))`. Then:
  - `(first["escalated"], first["phase"], first["detail"]) == (True, "replan", refusal)`;
  - `run_rows(w) == ["started", "escalated"]`; `waited == [60.0] * (BOARD_WAIT_POLLS - 1)`.
- Resume, the board unchanged: `with pytest.raises(CardShapeError) as refused_again:
  resume_milestone(w, replans=w.replans(pause))`. Then:
  - `f"CardShapeError: {refused_again.value}" == first["detail"]`: the same text;
  - `waited` unchanged (the resume refused at its first plan; it did not wait);
  - `(run_rows(w), stored(w).status, lease_rows(w)) == (["started", "escalated"], "escalated", [])`: the resume
    wrote no row and left no lease;
  - notices of code `board_change_refused`, as `text`: `[refusal]`; `launched(w) == ["a1"]`.
- `CardShapeError` is imported from `unlit.modules.runs.domain.errors` (the import line that already brings
  `CheckpointMismatchError` and `WorkflowStepError`); `pytest.raises(CardShapeError)` also fails the test if the
  resume raises another error type.

## 5. Error paths

- A run that waits for its board where the test scripted no wait (test 1's resume, test 2) fails the test through
  `w.replans()`'s `unscripted` pause; it does not hang.
- A resume that builds a built card again fails "launched once each".
- A kill that leaves a lease fails `lease_rows(w) == []`; a kill that writes a run status fails `run_rows`.
- If any expectation fails on the first run, that is a defect of an earlier card: the executor stops and reports the
  test and what it shows, and edits no file of `unlit/`.

## 6. Helpers in the test file

Public names, each reached by tests 1 and 3, so `dead-code.untested` does not bite and the two tests do not repeat
four equal statements (`no-duplicates`).

- `def put_before_a1_while_it_is_built(w: Wired) -> None`: `playing(w, calls={("a1", "implement"): effect})` where
  `effect` runs `joined(w, CardSeed("a0", parent="A"))` then `rechained(w, "a1", "a0")`. Docstring: from now on `w`
  launches an agent that, while `a1`'s `implement` runs, adds `a0` under `A` and chains `a1` after it.
- `def built_work_refusal(w: Wired) -> str`: the text `f"CardShapeError: built work: card {w.ids['a0']} is open and
  stands before card {w.ids['a1']}, which this run already built; set it done again, or move it after the built
  cards"`. Docstring: the refusal text of a plan in which the open `a0` stands before the built `a1`.

The existing `test_a_new_card_put_before_the_card_in_hand_is_refused_until_it_is_moved_after_it` keeps its own
copies: no existing test is edited. Imports: `CardShapeError` added to the `unlit.modules.runs.domain.errors` line.
`lease_rows`, `CallingAgent`, `finished`, `BOARD_WAIT_POLLS`, `Killed` are already imported.

## 7. Tests and their tier

All three are in the service tier, `tests/modules/runs/application/services/test_milestone_run_service.py`: a kill and
a resume span the milestone run service, the engine, the replan and its wait, the resume preflight, the lease and the
store, over the real board and store wired as `bootstrap/` wires them, with only the agent, the command runner, the
clock and the pause faked. That is the file the card names, where `resume_milestone` lives and where the sibling
cards 6.3 to 6.5 put their tests. No unit test: no function of `unlit/` changes. No acceptance test: the CLI's
`unlit resume` adds nothing to what `MilestoneRunService.run(None, resume_run_id=...)` does here.

| Test | Proves |
|---|---|
| 1 | §6.3 l.709-710 and `R-CONTROL`: a kill in the wait leaves `started` and no lease; the resume plans from the fixed board and builds nothing twice. |
| 2 | §6.3 l.710-712 and `R-REOPEN`: a kill after the plan was accepted leaves the story open; the resume builds the added card. |
| 3 | D3 l.350 and §6.3 l.710: the resume refuses an unfixed board with the run's recorded text, and changes nothing stored. |

## 8. Out of scope

- Any change to `unlit/`, `tests/fakes/`, `tests/architecture/`, `architecture/`, `ruff.toml` or `tests/recordings/`.
- A kill between the claim swap and the new rows (§6.3 l.687-689) and claims across two runs: other cards of this
  milestone. Resumed runs that plan again in their own life: card 6.7.
- A pause or a cancel while the run waits for the board: not this card.
- A kill of the resume itself, and a resume of a killed run whose board stays refused (test 3 resumes an escalated
  run, as the card asks; the preflight is the same for both, D3).

## 9. Size

Three tests of about 30, 30 and 22 lines, helpers about 15 lines, one import word: about 100 to 120 counted lines,
under the 300 aim.
