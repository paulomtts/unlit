# 4.16b runs: the run-end comment counts every card once

Card `f54c602d`, story `dc39f145`. Second half of plan card 4.14 (the plan's 4.13 numbering aside: this card's text
is right where it differs). Card 4.16 (`c82dd64c`, landed as `da510b4d` and `b021ac17`) already has `left_started`
and the story rows written at every end; this card adds `run_total`, switches the run-end `total` to it, and adds the
three whole-run tests 4.16 left.

## Inherited constraints

- `R-REPORT` (design, table line 226 of `docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the branch
  `docs/live-board-3-spec`): a run that planned again reports every completed card once; **its total counts them**;
  when it ends, no row of a story of the board is left `started`.
- `R-SAME` (design line 228): no event kind, run status, command, exit code or stored field changes. A run whose board
  did not change writes the rows and events it writes today, with two exceptions; the second is "a story a kill left
  `started` though every card of it was built is written `done` at the end of the resume".
- D13 (design lines 423-430): at every end of a run with `replans`, each story row the store still shows `started` is
  written `done` or `stopped`; `integrate` and `bases` are left as they are (`bases` stays `started`); a run whose board
  did not change and that no kill interrupted writes nothing more than today.
- 6.1 (design lines 502-503): `L/run_total.py`: `run_total(stories, completed) -> int`, the distinct subtasks of the
  last plan and of `completed`.
- Plan card 4.14 (plan `docs/superpowers/plans/2026-12-28-live-board-3.md`, section "Card 4.14"): the `run_total`
  bullet, the "total at every end" bullet, the `test_run_total.py` cases and the three engine tests named below; its
  stop condition: an existing test that asserts the exact rows of a run sees a new one, other than for a story a kill
  left `started`.
- `CLAUDE.md` and the card's rules: no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; tests
  run real code wired as `bootstrap/` wires it, faking only edges; nothing added to `tests/fakes/`; no sleeps or
  wall-clock assertions; no existing assertion edited; temporary files only through `tmp_path`/`tempfile`.

## Behavior

### B1. `run_total`

New module `unlit/modules/runs/application/logic/run_total.py` (run `uv run xarch where` on the path first), beside
`left_started.py` and in its style: one pure public function.

```
run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int
```

- Returns the number of distinct ids in the union of: the `id` of every `SubtaskPlan` in the `subtasks` of every
  story of `stories` (whatever the subtask's or story's status, `canceled` included), and every id of `completed`.
- An id that appears both in a story and in `completed`, or twice in `completed`, or under two stories, counts once.
- Empty inputs give `0`. Nothing given is changed; nothing is raised. `completed` may be any iterable, a generator
  included, and is read once.
- Its docstring states that contract and nothing else.

### B2. The run-end comment's `total`

In `MilestoneEngineService.run` (`unlit/modules/runs/application/services/milestone_engine_service.py`, today line
299), `total` becomes `run_total(pre.plan.stories, completed)`, where `pre` is the preflight that
`controlled_async(...)` hands back (the last plan) and `completed` is the list built from the outcomes just above it.
It replaces `sum(len(story.subtasks) for story in pre.plan.stories)`.

- It applies at every end: cancel, lane escalation (with or without `control: pause`), pause, refused board, story
  run, Integrate escalation, done. Every `_run_end` call receives this same value.
- Observable effect: the run-end comment's count line `done: <n> of <total>` (`compose_run_end`, `comments.py:311-312`)
  never reads a `total` smaller than the cards it reports done. For a run whose completed cards are all in the last
  plan the value equals today's sum, so every existing `total=` assertion (engine test lines 445, 499, 694, 976, 993,
  1129) stays as is.
- Nothing stored changes: `total` is only in the comment's payload, as today.
- The docstring of `run` gains one clause stating that the run-end comment's total is the number of distinct
  subtasks of the last plan and of the completed cards. No other docstring's contract changes.

### B3. What 4.16 already writes, proved by whole runs

No code change. Two engine tests prove D13 and the second exception of `R-SAME` over whole runs:

- A resume of a milestone run with `replans`, where a kill left a story's row `started` while every subtask row of
  that story is `done` (and the board shows those subtasks done), ends `done`, and that story's row then reads
  `done`; the store never shows it `stopped` (no `story_upsert` event of that story with status `stopped`).
- A milestone run with `replans` whose board has a story on a merged base (a story blocked by two stories, so a
  `bases` row is written) and whose board does not change during the run writes exactly the story rows that the same
  board driven with no `replans` writes, and its `bases` row still reads `started` at the end.

## Error paths

- `run_total` has none: any sequence of `StoryPlan` and any iterable of strings give an `int`.
- The engine's error paths are unchanged: an exception of the supervisor, a lane, a replan, Integrate, a record or a
  flush propagates as today, with no run-end comment, so `run_total` is never reached on those paths.

## Tests

### `tests/modules/runs/application/logic/test_run_total.py` (new) — unit tier

Why unit: `run_total` is a pure rule over domain values; its cases are exhaustive in a table, with no I/O to wire.
Mirror `test_left_started.py`: one parametrized test with ids, builders `a_story_plan` and `a_subtask_plan` of
`tests/modules/runs/builders.py`.

- `the_plan_alone`: two stories of two and one subtasks, `completed` empty → `3`.
- `a_completed_card_of_a_story_that_left`: one story with subtask `t1`; `completed` holds `t1` and `u1` (a card of a
  story the plan no longer holds) → `2`.
- `a_kept_canceled_card_counts_once`: a story whose subtasks are `t1` (`done`) and `t2` (`canceled`); `completed`
  holds `t1` and `t2` → `2`.

The planner may add rows (empty inputs → `0`; a duplicate id within `completed`), but these three ids are required.

### `tests/modules/runs/application/services/test_milestone_engine_service.py` — service tier (whole run)

Why service tier: each claim is about what a whole run writes to the real store and posts on the real board, wired as
`bootstrap/` wires it, with only the agent, the clock and the waits faked; `git` is real in the sandbox. Append after
`test_no_story_is_left_started_in_a_run_that_ended` (line 2355). Use the helpers of `milestone_program.py` and
`wired.py`: `a_board`, `a_story`, `playing`, `finished`, `marked`, `drive`, `of_m`, `resumed`, `stored`, `written`,
`run_rows`, `launched`, `ended`, `tokens`, `w.posts()`, `w.replans(...)`, `raising(Killed())`.

1. `test_a_resume_of_a_run_killed_after_a_storys_last_card_ends_with_that_story_done`
   - Arrange in the style of `killed_at_the_review` (line 999): a board of `A` and of `B` blocked by `A`; a first
     drive of `M` killed by `raising(Killed())` in a phase of `B`'s card, so `A`'s cards were built. Then seed, under
     `records.hold(run.id, ())`: the run row `escalated`, `A`'s story row `started`, every subtask row of `A` `done`
     (each with its recorded branch, as the store already has it). The agents pass from then on (`playing(w)`).
   - Act: `drive(w, resumed(w), replans=w.replans())`.
   - Assert: the run's last run row is `done`; `A`'s story row in `stored(w)` reads `done`; no `story_upsert` event
     for `A` after the seeding has status `stopped`; `A`'s cards were not launched again (count with `phases(w)`
     against the phases before the resume).
   - Expected on the base commit: passes (proves 4.16). If it fails, stop and report: 4.16 does not do what D13 says.
2. `test_the_run_end_total_counts_a_story_that_was_canceled_after_its_cards_were_built`
   - Arrange: a board where story `X`'s cards are built first and story `X` is then marked `canceled` from inside a
     phase of a later card of another story, with `w.replans()` given, so the last plan no longer holds `X`'s cards
     while the run completed them. Recommended: `a_board(a_story("A", "a1"), a_story("B", "b1", blocked_by=["A"]))`
     with `playing(w, calls={("b1", "implement"): lambda: marked(w, "A", "canceled")})`. If a canceled blocker makes
     that board refuse or not run `b1`, use two unblocked stories in two lanes instead, ordered with `Held` or an
     event set by the other lane's phase, waited for at most `HANG_GUARD`, asserting that it was set.
   - Assert: the report's `completed` holds the canceled story's built cards and the other story's; the last post on
     `M` equals `ended(w, report, total=<the number of distinct completed and planned cards>)` (`2` for the
     recommended board); that total is larger than the sum over the last plan, so the test fails on the base commit
     (it reads `done: 2 of 1` there).
3. `test_a_run_on_a_merged_base_whose_board_did_not_change_writes_no_new_row`
   - Arrange: `two_stories_and_their_dependent()` (`C` blocked by `A` and `B`, so `C` runs on a merged base and a
     `bases` row is written), twice: one board driven with `w.replans()`, one identical board driven with no
     `replans`; neither board changes during its run.
   - Assert: the `(title, status)` of every `story_upsert` event of the run (ids mapped to titles through `w.ids`;
     `bases` and `integrate` kept by their ids) is the same list for both runs; the run with `replans` ends `done` and
     its `bases` row reads `started` in `stored(w)`.
   - Expected on the base commit: passes (proves 4.16 writes nothing more). If the two lists differ on the base commit
     for a reason other than this card, stop and report it (the plan's stop condition).

### Existing tests

All existing tests pass unchanged; no existing assertion is edited. In particular the `total=` assertions at lines
445, 499, 694, 976, 993 and 1129 and `test_no_story_is_left_started_in_a_run_that_ended` stay green.

## Out of scope

- `left_started`, `_ended` and the story rows written at every end: card 4.16 (done).
- Any change to which cards `completed` holds, to `carried_outcomes`, `carried_levels` or the report's keys.
- `compose_run_end` and the wording of the count line (`comments.py`).
- Card 4.15/4.17 and later ("every milestone run follows its board", D14 judged stories): sibling cards.
- The files the card forbids: `runs/domain/models.py`, `runstore/domain/`, and in `runs/application/`
  `recorded_work.py`, `built_tree.py`, `built_work.py`, `stack_links.py`, `left_out.py`, `left_out_service.py`,
  `integration_service.py`, `live_board_service.py`, `board_preflight_service.py`, `board_milestone_service.py`,
  `board_run_service.py`, `milestone_preflight_service.py`; `architecture/`, `tests/architecture/`, `ruff.toml`,
  `tests/recordings/`, `tests/fakes/`, `pyproject.toml`, `uv.lock`.
- No new stored field, table, event kind, run status, command, option or exit code.

## Hand-off to the planner

- Two tasks: (1) `run_total` and its unit test; (2) the engine switch, the `run` docstring clause and the three
  engine tests. Task 2 consumes `run_total(stories: Sequence[StoryPlan], completed: Iterable[str]) -> int` from
  `unlit.modules.runs.application.logic.run_total`.
- Step commands only (never the whole suite or a folder):
  `uv run pytest -q tests/modules/runs/application/logic/test_run_total.py tests/modules/runs/application/services/test_milestone_engine_service.py`,
  `uv run ruff check`, `uv run xarch check --strict`.
- Size: about 190 lines; stop and say where it would split above 400 (`git diff -M --numstat`, specs and plans not
  counted); name the count between 300 and 400.
- `xarch` guards to watch: `dead-code.untested` (the new public name is reached by its test), `no-duplicates` (the
  two engine boards of test 3 share a helper rather than four equal statements), `private-imports`.
- Write no `@` before a name in a commit message or a test text.
