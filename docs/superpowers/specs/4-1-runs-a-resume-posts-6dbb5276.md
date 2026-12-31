# 4.1 runs: a resume posts the comments of its run's own cards — design spec

Card `6dbb5276`, plan card 2.1 of `docs/superpowers/plans/2026-12-30-small-faults.md` ("### Card 2.1"). Parent design:
`docs/superpowers/specs/2026-12-30-small-faults-design.md`, section 4 ("## 4. Fault 2: comments queued for a card
that left the plan", lines 198-232), behaviours F2.1, F2.2, F2.3 (section 4.2, lines 207-220) and the README sentence
of section 4.4 (lines 229-232). Where this spec and the card differ, the card is right.

## 1. The fault

A resume posts, at its start, the pending comments of the cards its plan holds (design 4.1, lines 200-204):
`milestone_card_ids(pre.milestone_card.id, pre.plan.stories)` at
`unlit/modules/runs/application/services/milestone_engine_service.py:292`, then one
`CommentOutboxService.flush(pre.root, card_ids=cards)`. A story canceled while one of its cards was being built is
not in the resume's plan. A comment queued for that card before the run was killed stays `pending` for ever, and the
resume still ends `done`.

## 2. Behaviour wanted

### 2.1 The list of cards (F2.1, design line 209)

`milestone_card_ids(milestone_id: str, stories: Sequence[StoryPlan], recorded: Run | None = None) -> list[str]`
(`unlit/modules/runs/application/logic/milestone_card_ids.py`):

1. First, as today: `milestone_id`, then each story's id followed by the ids of all its subtasks, in the order given.
   Done subtasks and closed stories are included.
2. Then, only when `recorded` is a `Run`: for each story row of `recorded.stories`, in row order, except the rows
   whose `card_id` is `INTEGRATE_STORY_ID` (`"integrate"`, `unlit/modules/runs/domain/integration.py:4`) or
   `BASES_STORY_ID` (`"bases"`, `unlit/modules/runs/domain/bases.py:3`): the row's `card_id`, then the `card_id` of
   each of its subtask rows, in row order.
3. A card is listed only once. Its first occurrence keeps its place, so a card of the plan stays where the plan puts
   it, also when a row names it again.
4. The subtask rows of the `integrate` and `bases` rows add nothing either.
5. With `recorded` left out or `None`, the answer is exactly today's answer (F2.2, design line 213).

The docstring states this contract: the plan's cards, then the recorded run's own rows' cards less `integrate` and
`bases`, first occurrence kept.

### 2.2 The start flush (F2.1, F2.2)

- `MilestoneEngineService.run` builds the start flush's list with `milestone_card_ids(pre.milestone_card.id,
  pre.plan.stories, pre.resumed)`. `pre.resumed` is the recorded run as it was loaded on a resume and `None` on a
  fresh run (`unlit/modules/runs/domain/preflight.py:17`). This holds for a milestone run and for a story run: both
  go through `run`.
- It stays **one** call of `flush` at the start (design lines 210, 219-221). Two flushes would count one board failure
  twice, and three failures abandon a comment.
- A fresh run flushes the same cards as today (F2.2).
- The docstring of `run` says which cards the start flush covers: the milestone card, the plan's stories and their
  subtasks, and on a resume the cards of the recorded run's story and subtask rows but `integrate` and `bases`.
- The end flush (`comments.flush_when_writable`, line 377 of the engine) is not touched.

### 2.3 A card deleted since (F2.3, design lines 214-216)

A comment queued for a card that was deleted before the resume fails once on each resume's start flush. Each failure
is one warning in the report's `warnings` and one more `failed_attempts` on its outbox row. At the third failure the
outbox's existing limit makes it `abandoned`. No new code does this: `CommentOutboxService.flush` and the records'
`record_comment_failure` are unchanged.

### 2.4 Error paths

- A board refusal (`BoardError`, `BoardLockError`) of a post in the start flush is a warning and the run goes on, as
  today; any other exception of the start flush propagates unchanged, as the docstring of `run` already says.
- A recorded run with no story rows, or only `integrate` and `bases` rows, adds nothing to the list.

### 2.5 README (design 4.4)

In `README.md`, section "### A running milestone follows its board", under **What shows.**, after the table and the
paragraph that follows it ("A card that was built again and edited again ... gets a comment and no notice."), before
**What was on the board when the run started.**, add one paragraph, lines at most 120 characters:

> A resume also posts the comments its run queued for cards that are no longer in its plan. A comment for a card
> deleted since is abandoned after three resumes.

## 3. Out of scope

- A comment lost before it is queued: a run killed between the row `done` and the queue (design 4.3, lines
  222-227). The README already states this limit.
- `CommentOutboxService.flush`, `flush_when_writable`, the outbox's limit of three, the end flush.
- Any change to what is stored (`runs.db`, the board), any new command, option, event kind or exit code.
- The other faults of the milestone and their cards (design sections 3, 5 onward).
- `tests/recordings/`, `tests/fakes/`, `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `uv.lock`, the files of the slot line milestone.

## 4. Tests

All named by the card. No existing test is edited. Tests use `tmp_path` and the sandbox of `tests/fakes/edges.py`
only; no sleeps, no wall clock.

### 4.1 Logic tier — `tests/modules/runs/application/logic/test_milestone_card_ids.py` (add)

Tier: logic, because `milestone_card_ids` is a pure function of its arguments; the plan side is built with
`a_plan_id`, `a_plan_story`, `a_plan_subtask`, the recorded side with `a_run`, `a_story_run`, `a_subtask_run` of
`tests/modules/runs/builders.py`.

| Test | Given | Then | Today |
|---|---|---|---|
| `test_without_a_recorded_run_the_list_is_the_plan_s` | a plan; no `recorded` and `recorded=None` | both answers equal the two-argument answer | passes (guard, written first) |
| `test_a_recorded_run_adds_the_cards_of_its_rows_after_the_plan_s` | a plan, and a run whose rows name a story and subtasks not in the plan | the plan's cards, then the row story's card, then its subtasks' cards, in row order | fails |
| `test_a_card_of_the_plan_and_of_the_rows_is_listed_once_in_the_plan_s_place` | a row card that the plan also holds | listed once, at the plan's place | fails |
| `test_the_rows_of_integrate_and_of_bases_add_nothing` | rows `integrate` and `bases` with subtask rows | neither they nor their subtasks are listed | fails |

### 4.2 Whole-run tier — `tests/modules/runs/application/services/test_milestone_engine_comments.py` (new)

Tier: whole run through the wired program (`tests/modules/runs/application/wired.py`,
`tests/modules/runs/application/services/milestone_program.py`), because the fault is observable only across a kill
and a resume of the real engine, store and outbox. Run `uv run xarch where` on the path before creating it. The file
does not import `test_milestone_run_service.py` or any other test file; two or three small helpers of its own wrap
`w.milestone_runs().run(...)`.

The shared Given: `a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))`; `playing` calls
`marked(w, "A", "canceled")` as the agent of `("a1", "implement")` starts; `board.comment_add` of
`w.app.ports.runs.board` is replaced, with `monkeypatch`, by one that raises `Killed`
(`tests/modules/runs/graph_works.py`), so the fresh run raises `Killed` as it posts the first comment of `a1`. Then
`comment_add` is set back to the real method and the run is resumed with `resume_run_id=run_id(w)`. The outbox is the
table `board_comments` of `w.app.run_store` (`card_id`, `state`, `failed_attempts`).

| Test | Given, besides the shared one | Then | Today |
|---|---|---|---|
| `test_a_comment_queued_for_a_card_of_a_story_canceled_since_is_posted_by_the_resume` | nothing | after the resume no outbox row is `pending`, and the comments are on `a1` | fails (they stay `pending`) |
| `test_a_comment_queued_for_a_card_deleted_since_is_one_warning_and_one_failed_attempt` | `deleted(w, "a1")` before the resume | for each comment queued for `a1` (the done comment and the one about its canceled story): one warning in the report's `warnings`, and `failed_attempts` 1 on its row | fails (no warning, 0 attempts) |

The card's table rule holds: a use case's test is one Given / When / Then table, every row a `pytest.param` with an
`id`.

### 4.3 Order

Write the guard `test_without_a_recorded_run_the_list_is_the_plan_s` first and see it pass; write the other five and
see them fail; then change the code.

### 4.4 Stop conditions

Stop and report, without adapting anything, if an existing test that counts flushes, warnings or failed attempts
changes its answer, if a guard of `xarch check --strict` asks for a change outside this card, or if the change passes
300 counted lines (`git diff -M --numstat`, README, plans and specs not counted).

## 5. Constraints inherited

- Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (`CLAUDE.md`, "## Gates").
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (`CLAUDE.md`, "## Rules for every card").
- Tests run real code as `bootstrap/` wires it; only an edge is faked; `monkeypatch` replaces one method of a real
  object for one test (the card's Rules).
- In a step run only: `uv run pytest -q tests/modules/runs/application/logic/test_milestone_card_ids.py
  tests/modules/runs/application/services/test_milestone_engine_comments.py
  tests/modules/runs/application/services/test_milestone_engine_service.py
  tests/modules/runs/application/services/test_milestone_run_service.py`, `uv run ruff check`,
  `uv run xarch check --strict`.
- Size: about 105 lines, at most about 300.
