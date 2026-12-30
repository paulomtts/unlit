# 2.2 runs: a run that ends clean catches up the cards it built (plan card 3.2)

Card `e5b510ea-bb6f-402f-bc8a-76c2459a98db`. Parent design: `docs/superpowers/specs/2026-12-30-small-faults-design.md`,
section 5, fault 3 (F3.1 to F3.5, lines 246-262; decisions 5.3, lines 264-279; edge cases 5.4, lines 281-297; tests and
README 5.5, lines 299-308). Plan: `docs/superpowers/plans/2026-12-30-small-faults.md`, "Card 3.2". Where this spec and
the plan or the design differ, the card is right. It stands on card 2.1 (plan card 3.1, commit `aa1c56d9`), which added
`MarkRepairService.finish`.

## 1. Goal

When a milestone run ends clean (before Integrate) and when a story run ends clean, the run:

1. writes the `done` marks the board missed, for the cards **this process** completed, where the board still shows
   `in_progress`; and
2. tries once more to post the queued comments of those cards, unless the board's write lock is refused.

Today such a card and its story stay `in_progress` and its done comment stays `pending` after a `done` run, which
cannot be resumed, so nothing retries (design 5.1, lines 235-240).

## 2. Inherited constraints

- **The cards of this process only**: the `completed` of the lanes' outcomes, over every round (design F3.1, line 248;
  5.3 "This process's cards only", lines 268-269). A card an earlier process of the run built is never read: its claim
  is gone and another run may be building it (design 5.1, lines 242-244).
- **`in_progress` becomes `done`, nothing else does** (design F3.1, F3.2, lines 247-252; 5.3, lines 266-267). That is
  `MarkRepairService.finish`, unchanged by this card. A card a person set back to `todo` stays `todo`.
- **Each write is the warning and notice `mark_repaired` of today**: `re-applied the mark 'done' on <card>: the board
  said 'in_progress'` (design F3.1, lines 250-251). `finish` already gives both.
- **The write lock is tried once first; refused means no flush, no count, no warning** (design F3.3, lines 253-255;
  5.3, lines 274-277; 5.4, line 287).
- **The flush covers only the completed cards**: not the milestone card, not a story card (design F3.3, lines
  254-255; 5.3 "Not the milestone card", lines 270-271).
- **Neither step can fail the run**; texts as in section 3.2 below; a `BaseException` that is not an `Exception`
  propagates (design F3.4, lines 256-259; 5.3 "Every `Exception` of the flush is a warning", lines 272-273).
- **Clean end only, and only when a card was completed** (design F3.5, lines 260-262).
- **Before Integrate** (design 5.3, line 279). **A story run too** (design 5.3, line 278).
- **No lock is held while another is asked for** (design 5.4, lines 290-291).
- **No existing test changes** (design 5.5, lines 301-304).
- Plan "Rules for every card" and the card's rules: gates green with this card alone; at most about 300 changed lines,
  code and tests, by `git diff -M --numstat` (README, plans and specs not counted); no `#` comments; contract-only
  docstrings; real code wired as `bootstrap/` wires it, only edges faked, `monkeypatch` replacing one method or value
  of a real object for one test; nothing added to `tests/fakes/`; no test file imports another test file; no sleep,
  no wall clock; temporary files only through `tmp_path`/`tempfile`; nothing stored changes shape; no new command,
  option, event kind or exit code; no version bump.

## 3. Behaviour

### 3.1 `CommentOutboxService.flush_when_writable`

File: `unlit/modules/runs/application/services/comment_outbox_service.py`.

```
flush_when_writable(self, repo_dir: Path, *, card_ids: Sequence[str]) -> list[str]
```

- Enters `self._board.write_lock(repo_dir)` once and leaves it at once, doing nothing inside.
- When entering raises `BoardLockError`: answers `[]`. No outbox row is read, no comment posted, no failure counted.
- Otherwise: answers exactly `self.flush(repo_dir, card_ids=card_ids)` (no `run_id` filter), so every behaviour of
  `flush` holds: oldest first, each post under its own take of the write lock, a `BoardError` or `BoardLockError` of a
  post counted and answered as a warning, every other exception propagating.
- The lock is free again before `flush` takes it for its first comment: the two takes are never nested.
- An exception other than `BoardLockError` from taking the lock propagates (the caller in 3.2 turns it into a warning).
- `flush` itself does not change.
- The docstring states this contract.

### 3.2 The end pass of `MilestoneEngineService.run`

File: `unlit/modules/runs/application/services/milestone_engine_service.py`, method `run` (today lines 199-349).

**Place.** After the answers for a cancel, a lane escalation, a pause and a refused board (`refused is not None`), and
before the answer of a story run (`pre.run_record.config.story_id is not None`) and before
`self._integrations(pre.run_record)` is called. So both the story run's `done` and the milestone run's Integrate come
after it, and no other end reaches it.

**Skip.** When no lane outcome has a non-empty `completed`, nothing is done: no board read, no lock taken, no outbox
read, no warning.

**Shape.** One call on a worker thread through `_to_completion`, as the start flush is (the stop is not passed: the
pass is short and not cancelled through the run's stop). Inside it, in order:

1. For each lane outcome whose `completed` is not empty, in the order of `outcomes`:
   `self._marks.finish(outcome.story, outcome.completed, pre.root, run_id=pre.run_id)`. An outcome whose `story` is
   `None` carries no completed card in practice; the code skips it (it satisfies the type of `story`). An `Exception`
   raised for one story becomes the warning
   `could not repair the marks of story <story id>: <type name>: <message>` and the next story is still tried.
2. Then exactly one `self._comments.flush_when_writable(pre.root, card_ids=<every card of every outcome's completed, in
   outcome order>)`. The milestone card and the story cards are not in the list. An `Exception` becomes the warning
   `could not post the queued comments of the finished cards: <type name>: <message>`.
3. The warnings of both steps, in that order, are added to the run's `warnings` with `_add_new`: a text the list already
   holds is not added twice.

A `BaseException` that is not an `Exception` (for example `KeyboardInterrupt`) propagates unchanged out of `run`, with
no final run row and no run-end comment, as an exception of Integrate does today.

**Where the warnings land.** `warnings` is the one list handed to `done_payload` and to `integration.integrate`. The
end pass's texts come after the lanes' and before Integrate's and the engine's comments'. The new order of the report's
`warnings` is: the recorded stage's, the start flush's, the re-roll's, each replan's, the lanes' in wave order, **the
end pass's**, Integrate's, the engine's comments'.

**Docstring of `run`.** It states the end pass: its place (clean end only, before the story run's `done` and before
Integrate, skipped when no card was completed), what it does (the `finish` marks per story, then one
`flush_when_writable` over the completed cards only), its two warning texts, that neither can fail the run while a
non-`Exception` `BaseException` propagates, and its place in the order of `warnings`. The sentence "Every board and git
call made here ... runs on a worker thread" names the end pass too. The sentence "one of a record or of a flush that is
not a board refusal propagates unchanged" is narrowed to the start flush, since the end flush's `Exception` is a
warning.

**Not changed:** `CommentOutboxService.flush`; `LaneService._repair` and `MarkRepairService.repair`;
`MarkRepairService.finish`; the start flush; `_board_caught_up`; every end other than the clean one.

### 3.3 README

Section "Changing the board of a paused run", the paragraph that starts "When the board missed the `done` mark of a
built card": add the sentence "A run that ends `done` writes the mark itself before Integrate, for each card it built
that the board still shows `in_progress`, and tries once more to post those cards' comments." Reflow the paragraph so no
line passes 120 characters. Find it by its first words, not by line number.

## 4. Error paths and edge cases

| Condition | Behaviour |
|---|---|
| Board write lock refused at the end | marks still tried; no flush, no failure counted, no flush warning |
| Database still locked at the end, write lock free | each mark warns (`could not re-apply` or the `finish` error as a story warning); the flush counts one more failure per comment and answers its warnings |
| `finish` raises for story A | warning `could not repair the marks of story A: ...`; story B's marks still tried; then the flush |
| `flush_when_writable` raises (e.g. the outbox read raises) | warning `could not post the queued comments of the finished cards: ...`; run ends `done` with Integrate as usual |
| `KeyboardInterrupt` in the pass | propagates; no final run row |
| A built card a person set to `todo` after its lane ended | stays `todo` (`finish` writes only over `in_progress`) |
| A card built by an earlier process of a resumed run | never read (no `show`), never written, even when the board shows it `in_progress` |
| A comment pending on the milestone card | not in the flush; its failures in one run stay at two (start flush, run-end post) |
| Run ends canceled, escalated, paused or refused | no end pass |
| Clean run, no card completed by this process | no end pass, nothing touched |
| Both marks of a card failed (it reads `todo`) | left as it is (design 5.4, lines 283-286); out of scope |

## 5. Tests

Run in a step only:
`uv run pytest -q tests/modules/runs/application/services/test_comment_outbox_service.py
tests/modules/runs/application/services/test_milestone_engine_end.py
tests/modules/runs/application/services/test_milestone_engine_service.py
tests/modules/runs/application/services/test_milestone_run_service.py`, `uv run ruff check`, `uv run xarch check
--strict`. The verify step runs the gate `uv run pytest -q -n 4`.

### 5.1 Outbox, added to `tests/modules/runs/application/services/test_comment_outbox_service.py`

Tier: the file's own (application service over the real run store and board in the sandbox, built by `a_rig`). It is
where `flush` is proven, and these tests use its `a_rig`, `queued`, `lock_refused`, `outcome` and `rows`. All three fail
today (no such method).

- `test_a_refused_write_lock_skips_the_flush_and_counts_nothing`: `a_rig(cards("card-a"), queued(A, 0), lock_refused)`;
  `flush_when_writable(REPO, card_ids=[card-a])` answers `[]`, no board post, and the row stays
  `(A.key, "pending", 0, None)` (contrast: `flush` counts 1 in the `test_flush` row "a refused board lock is a counted
  board failure").
- `test_a_free_write_lock_flushes_as_flush_does`: a Given/When/Then table of `pytest.param` rows with ids, comparing
  `outcome(...)` of `flush_when_writable` with the expected tuple: at least the card filter (only the named card's
  comment posted) and a board that is `down` (one `will retry` warning, failure counted 1).
- `test_the_write_lock_is_free_again_when_the_first_comment_is_posted`: one pending comment; `monkeypatch` wraps the
  real `w.app.ports.runs.board.write_lock` to note each entry and exit; after the call the notes are
  `["enter", "exit", "enter", "exit"]`: entered twice, never one inside the other.

### 5.2 Whole runs, new file `tests/modules/runs/application/services/test_milestone_engine_end.py`

Tier: integration (`uv run xarch where` reports "test, integration tier", test code from `tests/modules/runs/` only):
each test drives a whole run through the wired program (`w.milestone_runs()` / `w.story_runs()`), as `bootstrap/` wires
it, over the sandbox board and store, and asserts the report and what real reads give back. This is the only tier
where the end pass's place among the lanes, the marks, the outbox and Integrate can be seen. The file imports from
`milestone_program.py` and `wired.py` only, never from `test_milestone_run_service.py`; it holds two or three small
helpers of its own around the calls the card shows (a fresh run, a resume, the `board_comments` rows of a card).

The database lock the card describes (another `sqlite3` connection holding `BEGIN IMMEDIATE` on
`DATA / "unlit" / "unlit.db"`, with `unlit.infra.sql.client._BUSY_TIMEOUT` set to `0.05` before the board is made) is
taken and let go only through `playing(..., calls=...)` hooks or a `monkeypatch` wrapper; the test that opens the
connection closes it also when an assertion fails (a `try`/`finally` or a fixture).

Fail today (they need the end pass):

1. `test_a_mark_missed_under_a_locked_board_is_written_before_integrate`: stories A (`a1`) and B (`b1`, blocked by A);
   the lock held from `a1`'s review until `b1` explores. The run ends `done`; `a1` and story A read `done`; the done
   comment of `a1` is `posted` in `board_comments`; the report's warnings hold
   `re-applied the mark 'done' on <a1>: the board said 'in_progress'`; and when Integrate's first git call runs `a1`
   already reads `done` (an integrations factory passed to `w.engine(integrations=...)` that reads `w.statuses()` and
   answers `w.integrations(run)`).
2. `test_a_comment_that_failed_on_a_card_that_is_not_the_last_of_its_story_is_posted_at_the_end`: A holds `a1` and
   `a2`; the lock goes away when `a2` starts. The lane's own repair writes `a1`'s mark; the end pass's flush posts
   `a1`'s done comment: `posted` at the end.
3. `test_an_error_of_the_end_flush_is_a_warning_and_the_run_is_recorded_done`: `monkeypatch` makes the outbox's
   `pending_comments` raise once, at the end only (the start flush and the lanes' posts unaffected); the run row is
   `done` and the report holds `could not post the queued comments of the finished cards: <type>: <message>`.
4. `test_a_story_run_that_ends_clean_writes_its_missed_mark`: a fresh story run of A
   (`asyncio.run(w.story_runs().run(w.ids["A"], ...))`); the lock lasts over the end of A's last card and is let go as
   the lane's own `MarkRepairService.repair` returns (`monkeypatch` wraps it; the end pass calls `finish`, not
   `repair`). The run ends `done`, and the card and story A read `done`.

Guards, pass today and must keep passing (written first, seen green before the code changes):

5. `test_a_built_card_set_back_to_todo_after_its_lane_ended_stays_todo`: a person `marked` the built card `todo` after
   its lane ended (for example in the next story's agent call); at the end it still reads `todo`.
6. `test_a_card_an_earlier_process_of_the_run_built_is_not_touched`: a paused run is resumed; a card with a `done`
   row from before the resume, in a story with no lane in the resumed run, is set `in_progress` during the resumed
   run, as another run building it would leave it. At the end it stays `in_progress`, and no `show` of it is made at
   the end pass (seen by wrapping the board's `show` with `monkeypatch` from the point the end pass may start).
7. `test_the_end_flush_leaves_the_milestone_card_s_comment_alone`: a comment pending on `M` (`a_leftover_comment`);
   posts on `M` fail through the board's `comment_add` (`monkeypatch`, a `BoardError`) while the write lock stays
   free; at the end the row has `failed_attempts` 2 (the start flush and the run-end post) and is still `pending`.
8. `test_a_run_that_ends_escalated_makes_no_end_pass`: a run whose lane escalates after an earlier card was completed
   under the locked database; the card stays `in_progress` and its done comment stays `pending` with the counts of
   today.

A fix that marks or flushes too much breaks 5 to 8.

### 5.3 Existing tests that must keep their answers, unedited

- `test_the_warnings_are_one_list_start_flush_lanes_then_comments` (`test_milestone_engine_service.py`) and
  `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows` (`test_milestone_run_service.py`):
  the write lock is refused to the end of a `done` run, so the end flush is skipped and the exact warnings are
  unchanged (design 5.5, lines 301-304).
- Every other existing test. **Stop and say so** if any changes its answer; do not adapt it.

## 6. Size, and the split

The card counts about 230 lines. When the change would pass 300 changed lines (code and tests, `git diff -M
--numstat`, README and docs not counted), stop there and say so. The split the card names: first the outbox method,
the engine and whole-run tests 1 to 4 (with the three outbox tests); then the four guards 5 to 8 as a second card. Do
not work around the limit.

## 7. Out of scope

- A card whose two marks both failed (reads `todo`): left; its warnings are in the report (design 5.4, lines 283-286).
- The words "will retry" in a comment warning of a `done` run.
- Any change to the lane's repair, the start flush, `_board_caught_up`, `flush`, `finish`, `missing_marks` or
  `unfinished_marks`.
- The sibling cards of the milestone (faults 1, 2, 4, 5 of the design).
- Anything stored, any command, option, event kind or exit code; `tests/recordings/`, `tests/fakes/`, `architecture/`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `uv.lock`, and the slot line's files.

## 8. Stop conditions

Stop and report, changing nothing further, when: an existing test changes its answer; the change would pass 300 lines;
a guard of `xarch check --strict` refuses and its `fix:` asks for a change outside this card; the card contradicts the
code.
