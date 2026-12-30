# 4.6b runs: a board, a repository or a store that cannot be read is waited for — design spec

Card `17baa41b`, the second part of plan card 4.6. Card 4.6 (`e6a7b042`, merged on this branch as `fbd2beb6` and
`7f7ad5d0`) already tells each refusal once, as a `board_change_refused` notice and one comment on the milestone card.

**Goal.** A replan that meets a board it cannot read, a git failure of its link lookups, or a store that refuses a
read treats it like a misshapen board: it tells the reason, counts the read and waits. A refusal of work the run
already finished names the card, so a person knows which card to fix.

## Sources and inherited constraints

The design is `docs/superpowers/specs/2026-12-28-live-board-3-design.md` and the plan is
`docs/superpowers/plans/2026-12-28-live-board-3.md`, both on the local branch `docs/live-board-3-spec` (read with
`git show docs/live-board-3-spec:<path>`). Where they differ from the card, the card is right.

- Design D4, lines 368-371: "A refused read is one that raises `BoardError`, …, `WorkflowStepError` (a git error of
  the link lookups), `RecordsRefusedError` (the store is busy) or `BoardLockError` of `runs` … Any other exception
  propagates." This card adds the first three of those that `_REFUSED` lacks. `BoardLockError` belongs to the
  `prepare` step, which this card's `replan` does not have (see Out of scope).
- Design D4, lines 360-366: `BLOCKER_POLL_SECONDS` (60 s) between reads, `BOARD_WAIT_POLLS = 30`, `BOARD_WAIT_LIMIT =
  240`, the text `<error type name>: <message>`. Unchanged.
- Design 6.2, line 578: "when the watch does not ask: `watch.pick(None)`; `True` answers `pre`". Line 586: "A refused
  read (D4), from any of steps 2 to 5: … the next read makes every step again."
- Design 6.2 (`plan_watch_service.py` entry): "A `BoardError` propagates, as the card read that follows would." The
  watch's `pick` docstring (`unlit/modules/runs/application/services/plan_watch_service.py:81-82`) says a `BoardError`
  of the read leaves `asked` as it was.
- Design section 7, line 748: `board_change_refused` is a `warning` with `code` and `text` only. No new event kind.
- Plan card 4.6, lines 605-617: the three errors, "After a refused pick the next read asks the pick again", the test
  names, and the stop condition "the same reason is posted twice on the card" (line 617).
- Plan, Rules for every card (lines 45-80): tests run real code wired by `bootstrap/`, only edges faked, nothing added
  to `tests/fakes/`; only card 3.2 of this milestone (9.2 of the plan) edits `milestone_preflight_service.py`.
- `CLAUDE.md`: no `#` comments, docstrings state the contract only, temporary files only through `tempfile` or
  `tmp_path`.

## Files

- `unlit/modules/runs/application/services/replan_service.py` (change)
- `tests/modules/runs/application/services/test_replan_service.py` (new tests and small helpers only)

No other file changes. No new file, so no `xarch where` is needed.

## Behaviour

`replan(pre, watch, stop, poster: RunCommentService, *, accepted, waited, commands, allow_no_verification)` keeps
its signature.

### Three more refused errors

A read is refused when its pick (`watch.pick(None)`) or its preflight raises any of:

- the six already refused: `CensusOrderError`, `DependencyCycleError`, `CardShapeError`, `StoryBlockedError`,
  `ClaimedError`, `NotResumableError`;
- `BoardError` of `unlit.modules.runs.domain.errors` (the board refused a read: an unknown card, a folder with no
  registered project). It may come from the pick or from the preflight. Never import the `BoardError` of
  `unlit/modules/workflow/domain/errors.py`; the runs board port raises the runs one;
- `WorkflowStepError` of `unlit.modules.runs.domain.errors` (git failed in a lookup of finished cards). Its subclass
  `RepositoryBusyError` is refused too, since it is a `WorkflowStepError`;
- `RecordsRefusedError` of `unlit.modules.runs.domain.errors` (the store refused a read of the preflight).

A refused read of these three is handled exactly as the others: the text is `f"{type(error).__name__}: {error}"`
(so a store refusal reads `RecordsRefusedError: <kind>: <message>`), it is told once per call by the existing
`_tell`, counted toward `BOARD_WAIT_POLLS` and `BOARD_WAIT_LIMIT`, and followed by `pause(BLOCKER_POLL_SECONDS)`.

The `RecordsRefusedError` caught inside `_tell` around `poster.post` stays as it is: that one is the store refusing
to queue the comment (the text stays untold), a different place from a store refusal of the read.

### A refused pick

- A pick that raises leaves `watch.asked` false (the watch's own contract). So the next read makes the pick again
  before any preflight.
- When that next pick finds the board readable and not drifted, it answers `True`, and the replan answers `pre`
  itself: no preflight, no `board_replan` notice, `watch.replanned` not called. A `board_change_refused` notice and
  comment of the refused pick, told earlier in the call, stay as written.
- When that next pick finds drift, the read goes on to the preflight as any other read.

### What does not change

Everything else of `replan` is unchanged: the stop check before every read, the counts and limits, the telling rule
of card 4.6, the `board_replan` notice of a replan that plans again, cancellation. Any exception not in the refused
list still propagates unchanged. The class docstring does not change (no new write).

### Docstring of `replan`

Update the paragraph that starts "A read is refused when its pick or its preflight raises":

- list the nine errors (the six, then `BoardError`, `WorkflowStepError` with its subclasses, `RecordsRefusedError`);
- replace "A refused read leaves `watch` asked." with the true contract: a refused preflight leaves `watch` asked; a
  refused pick leaves `watch` not asked, so the next read makes the pick again, and when that pick answers `True` the
  answer is `pre` itself with nothing more recorded;
- keep the rest of the paragraph (telling, limits, pause) word for word unless a sentence becomes untrue.

Contract only: no history, no card number, no implementation detail.

## Tests

All new tests go in `tests/modules/runs/application/services/test_replan_service.py`, the services tier. Reason:
`ReplanService` is tested there over the real program as `wired` builds it (real board, real SQLite run store, real
`git` in the sandbox repository), and each behaviour needs a real refusal of the board, the repository or the store,
which only this tier has. No test is in a lower tier: the change is the set of caught errors, which only means
something when a real adapter raises them.

Rules for every new test:

- Each refusal comes from a real condition (a card moved, a branch missing, a git config git cannot parse, a store
  stamped by a newer `unlit`, a project registered elsewhere). No monkeypatched raise.
- Each test runs inside `w.engine().recorded(pre)`, which holds the run so notices can be written.
- The wait is a `Pauses` with steps; the step that undoes the condition is the only way the wait ends. No sleep, no
  wall clock.
- Every test asserts the exact pauses (`[60.0]`, one refused read) and the kind of answer.
- Each test proves the refusal type by reproducing it directly in the same state before it is undone (as `refusal`
  does): `pytest.raises(<Error>)` around `resume_of(w, pre)` or the board read, keeping the text.
- No existing test and no existing assertion changes. `test_each_refusal_of_the_board_is_waited_for` keeps its list.

### 1. `test_built_work_that_moved_is_refused_naming_the_card`

- Setup, as `test_a_resumed_run_whose_mark_was_repaired_has_nothing_to_plan`: `w = two_stories()`,
  `marked(w, "a1", "in_progress")`, `an_interrupted_run_that_built_a1(w)`, `pre =
  w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))`.
- Inside `w.engine().recorded(pre)`: move the built card `a1` to story `B` as one chain, so the shape check passes
  and the built-work check refuses: `moved(w, "a1", "B")`, `rechained(w, "a1", "b2")`, `rechained(w, "a2")`.
  Capture `text = f"CardShapeError: {error}"` from `pytest.raises(CardShapeError)` around `resume_of(w, pre)`.
- `Pauses` step 1 puts the board back: `moved(w, "a1", "A")`, `rechained(w, "a1")`, `rechained(w, "a2", "a1")`.
- Asserts: `text.startswith("CardShapeError: built work: ")` and `w.ids["a1"] in text` (the card is named); the
  `board_change_refused` notices' texts are `[text]`; the board-refused comments of `M` are `[refused_body(w, pre,
  text)]`; the answer is a `MilestonePreflight`; pauses `[60.0]`.
- Expected text (design of `built_work_problems`, rule 3): `card <a1>, which this run built under story <A>, is now
  under story <B>; move it back, or cancel it to leave its work out`. The test asserts the prefix and the card id, not
  the whole sentence, so a rule other than 3 that still names `a1` passes. If no text names `a1`, stop and report.

### 2. `test_a_done_card_that_is_no_link_is_refused_naming_its_branch`

- `w = two_stories()`, `pre = fresh(w)`. Inside the hold: `ids = added(w, [CardSeed("d0", parent="B",
  status="done")])`, then `rechained(grown, "b1", "d0")` where `grown = replace(w, ids={**w.ids, **ids})`. `d0` is
  done, this run did not build it, its branch does not exist, and the card after it (`b1`) is open, so its link is
  needed. Capture `text` from `pytest.raises(CardShapeError)` around `resume_of(w, pre)`.
- `Pauses` step 1: `finished(grown, "d0")` (cuts `d0`'s branch from `main`), so the link passes.
- Asserts: `text` is exactly the message of `StoryCensusService._unlinked_text` (`story_census_service.py:121-124`)
  after `stack: `, that is `f"CardShapeError: stack: card {ids['d0']} is done, this run did not build it, and its branch {branch(grown, 'd0')}
  does not exist; cancel the card to leave it out of the stack"`; it names the card and the branch and says to cancel
  the card. The `board_change_refused` texts are `[text]`; one board-refused comment on `M` with that detail; the
  answer is a `MilestonePreflight` whose story `B` holds `d0`, `b1`, `b2` in that order; pauses `[60.0]`.

### 3. `test_a_git_error_of_the_link_check_is_a_refused_read`

- `w = two_stories()`, `pre = fresh(w)`. Inside the hold: the same `d0` as test 2, and `finished(grown, "d0")` before
  the replan, so the link check runs `git rev-parse` on `d0`'s refs.
- Order: make `finished(grown, "d0")` (it runs `git checkout` and `git commit`) first, and break the config only after
  it and before the replan. If another git call of the preflight fails first with an error that is not a
  `WorkflowStepError`, stop and report it (stop conditions).
- Break the repository so git fails with an exit other than 0 or 1: keep the bytes of `REPO / ".git" / "config"`,
  then write a line git cannot parse (for example `"[broken\n"`) into it. Capture `text = f"WorkflowStepError:
  {error}"` from `pytest.raises(WorkflowStepError)` around `resume_of(w, pre)`.
- `Pauses` step 1 writes the kept bytes back. The test restores them in a `finally` as well, so a failure leaves the
  sandbox repository whole.
- Asserts: `text.startswith("WorkflowStepError: ")`; the `board_change_refused` texts are `[text]`; the answer is a
  `MilestonePreflight`; pauses `[60.0]` (a refused read, then a good one).
- Why not the git lock folder of `a_git_lock_that_is_refused` (`tests/modules/runs/application/test_run.py:197`):
  `check_ref` takes no lock, so a lock folder does not make the link check fail.

### 4. `test_a_busy_store_is_a_refused_read`

- `w = two_stories()`, `pre = fresh(w)`. Inside the hold: `with_a3(w)` first (a sound change, so the pick finds drift
  and the preflight reads the store; with no drift no store read is made).
- Make the store refuse reads, as `a_store_of_a_newer_unlit` (`tests/modules/runs/application/test_run.py:190-194`):
  `store = w.app.settings.data_dir / "runs.db"`; with `closing(sqlite3.connect(store))` read `PRAGMA user_version`
  into `old`, then set `PRAGMA user_version = 1000`. Capture `text = f"RecordsRefusedError: {error}"` from
  `pytest.raises(RecordsRefusedError)` around `resume_of(w, pre)`, and assert `error.value.kind ==
  "StoreSchemaError"`.
- `Pauses` step 1 sets `PRAGMA user_version = <old>` again. A `finally` sets it back too.
- Asserts: the answer is a `MilestonePreflight` whose story `A` holds `a1`, `a2`, `a3`; exactly one `board_replan`
  notice; pauses `[60.0]`; `text.startswith("RecordsRefusedError: StoreSchemaError: ")`.
- Not asserted: the `board_change_refused` notice and comment of that read. With the store refusing, the notice may
  be dropped and the comment may not be queued (card 4.6: the text then stays untold); the next read plans, so it is
  never told. This test is about the wait, not the telling.
- A write lock (`BEGIN IMMEDIATE`) is not used: in WAL mode it refuses writes and lets reads through, and this read
  makes no write.

### 5. `test_a_board_that_cannot_be_read_at_the_last_pick_is_a_refused_read`

- `w = two_stories()`, `pre = fresh(w)`. `replan_of` builds a fresh watch, so `asked` is false and the first read
  makes the pick.
- Make the board refuse every read at `REPO` with the program's own command: register the project at another folder
  (`elsewhere = tmp_path / "elsewhere"`, created; not an ancestor of `REPO`) by running `unlit init --relink
  <REPO>` there: `CliRunner().invoke(w.app.cli, ["init", "--relink", str(REPO)], obj=w.app)` inside
  `contextlib.chdir(elsewhere)`, asserting exit code 0. Now no project is registered at or above `REPO`, so
  `board.tree(M, repo_dir=REPO)` raises `BoardError` with `no registered project at or above <REPO>; run \`unlit
  init\` there`. A small helper in the test file, `relinked(w, ref, at)`, runs one such relink (one helper, used
  twice, so no duplicate statements).
- Capture the refusal directly: `pytest.raises(BoardError)` around `w.app.ports.runs.board.tree(w.ids["M"],
  repo_dir=REPO)`, `text = f"BoardError: {error}"`.
- `Pauses` step 1 relinks back from `REPO` (`--relink str(elsewhere)`). A `finally` relinks back too, when the step
  did not run.
- No board change is made: after the relink back the board reads as `pre` holds it, no drift.
- Asserts: `answer is pre`; `replan_notices(w) == []`; the `board_change_refused` texts are `[text]` and `text ==
  f"BoardError: no registered project at or above {REPO}; run \`unlit init\` there"`; pauses `[60.0]`. The comment
  of that refusal is not asserted: its post met the same unreadable board and stays queued in the outbox, which card
  4.6 counts as told.

### Size

Source: about 10 lines (three imports, the tuple, the docstring paragraph). Tests: five tests of about 25 lines and
two small helpers, about 150 lines. About 170 changed lines in all; the stop is at 400 (`git diff -M --numstat`, plans
and specs not counted).

## Errors and edge cases the planner must keep in view

- A refused pick must not make the next read skip the pick: `_reread` already picks while `watch.asked` is false. No
  code change is expected there; test 5 pins it.
- A `RecordsRefusedError` of the read and one of `post` are different: the first is a refused read, the second
  leaves a text untold. Both stay.
- In test 4 the tell runs while the store refuses. If `record_notice` or `post` raises anything other than a store
  refusal there (for example `LeaseLostError`), the test fails with it: stop and report it, do not catch it.
- A `BoardError` of the comment post is not raised to `replan` (the outbox keeps the comment queued); nothing changes
  there.
- Restoring the sandbox in `finally` (git config, `user_version`, project root) keeps a failed test from breaking the
  next one in the same worker.

## Out of scope

- `BoardLockError` as a refused read (design D4, line 370): it comes from `prepare` under the board's write lock,
  which a later card of story 4 adds to `replan`'s signature (plan Rules, "the cards of S4 build that signature up one
  argument at a time").
- The text of a held card, without the holder's pid, host and heartbeat age: card 4.7.
- Any change to `milestone_preflight_service.py` (card 3.2), `story_census_service.py`, `plan_watch_service.py`, the
  outbox, the store, or `tests/fakes/`, `wired.py`, `milestone_program.py`.
- New fields, events, commands, options or exit codes: none.

## Stop conditions

- The same reason is posted twice on the milestone card (plan line 617).
- A refusal in tests 1 to 5 cannot be made with a real condition as described: stop and say which, do not
  monkeypatch a raise.
- An existing test fails.
- More than 400 changed lines.
