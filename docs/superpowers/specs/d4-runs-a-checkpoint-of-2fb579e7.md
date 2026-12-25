# D4: runs: a checkpoint of another card text is not continued

Card `2fb579e7`, plan task D4 of the live board plan (Milestone 1, Story D, stale documents). Blocked by D3; the
story runs D1 -> D2 -> D3 -> D4.

**Goal:** a saved checkpoint is continued only when it was saved for the card's current title and description.

## Parent design

Read with git; the design is only on the local branch `docs/live-board-spec`:

```
git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md
git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md
```

Inherited constraints, by section and line:

- Design spec §4 "Stale plan and spec files", lines 69-71: the trap is a reused plan, spec and checkpoint of an older
  card text (M10 card A1, after a split).
- Design spec §4 rule 2, lines 75-78: "A resume and `LaneService._open_checkpoint` continue a walk *after*
  `plan_check`, so the check must be at the checkpoint: the card saved in the checkpoint's context is compared with the
  card on the board; when title or description differ, the checkpoint is dropped, the walk starts fresh, and a
  `warning` notice `stale_checkpoint_dropped` is recorded."
- Design spec §4, line 87: the `docs_commit` step keeps its name, so the `task` digest and saved checkpoints of
  unchanged cards stay valid. This card must not change that: a checkpoint of an unchanged card is continued as today.
- Plan "Global constraints", lines 19-36: gates green after every task (`uv run pytest -q -n 4`, `uv run ruff check`,
  `uv run xarch check --strict`); at most about 300 lines and about ten files; `uv run xarch where <path>` before a
  file is created; never loosen a guard, a gate or an existing test; no `#` comments in `unlit/` or `tests/`;
  docstrings state the contract only; tests run real code wired by `bootstrap/` with only edges faked; no wall-clock
  wait; a task that changes a constructor also changes `tests/modules/runs/application/wired.py` (this card changes no
  constructor); temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` never edited.
- Plan "Task D4", lines 220-232: the files, the contract of `checkpoint_card_text`, the notice
  `{"code": "stale_checkpoint_dropped", "text", "fields"}` recorded at the card, "`None` continues as today", and the
  four lane test names.
- Plan line 50 and lines 352-353: milestone 1 changes one method of the lane (`_run_subtask`, D4) and no file of the
  milestone engine.

The plan writes `W/domain/context_codec.py`; the real file is `unlit/modules/workflow/domain/context_codec.py`.

## Background: where the card lives in a checkpoint

A checkpoint's `agent` is the agent state as `Agent.to_dict()` gives it. Its `context_pool.items` holds one item
whose `id` is `subtask` (`SUBTASK`, `context_codec.py:15`), seeded by `PoolCodec.seed_item`
(`workflow/adapters/pool_codec.py:16`) with the binding table encoded by `ContextCodec.encode`. The table's
`card_details` is a pydantic `Card` (`workflow/domain/board.py:6`: `title: str`, `description: str | None`), so it is
stored as:

```json
{"id": "subtask", "content": {"card_details": {"$model": "unlit.modules.workflow.domain.board:Card",
                                               "data": {"id": "...", "title": "...", "description": null, "...": "..."}}}}
```

The runs module may not import the workflow module, so the reader walks the JSON values itself, in the same
defensive style as `unlit/modules/runs/application/logic/kept_suite.py:5-22`.

## Behavior

### 1. `checkpoint_card_text(agent) -> tuple[str, str] | None`

New pure function in `unlit/modules/runs/application/logic/checkpoint_card_text.py`. Input: `agent: Mapping[str, Any]`,
the saved agent state. Output: `(title, description)` of the card saved in the checkpoint's context, or `None` when it
holds none. It never raises on a malformed state and does no I/O.

- It reads the first item of `agent["context_pool"]["items"]` that is a mapping whose `id` is `subtask`. Items that
  are not mappings are skipped. Only the first `subtask` item is read.
- From that item's `content`, it reads `card_details`:
  - a mapping with a `$model` key: the card's fields are its `data`;
  - a mapping without `$model`: the card's fields are that mapping itself;
  - anything else (missing, `None`, a string, a list): `None`.
- The title is the fields' `title` when it is a `str` (as given, not stripped; an empty string is a title). Any other
  value, or no `title` key: `None`.
- The description is the fields' `description` when it is a `str` (not stripped); a missing key or `None` reads as
  `""`, matching `card_text_digest` (`workflow/application/logic/plan_check.py:56-61`). Any other type: `None`.
- `None` also when: no `context_pool`; the pool is not a mapping; its `items` is not a list; no item has the id
  `subtask`; that item's `content` is not a mapping; the `$model` mapping's `data` is not a mapping.
- The `$model` tag's class path is not checked: a card is recognised by its fields, not by its module name.

### 2. `stale_fields(agent, title, description) -> tuple[str, ...]`

New pure function in `unlit/modules/runs/application/logic/continuable_checkpoint.py`, next to `is_continuable`,
because it is the second rule of "is this checkpoint continued". Inputs: the saved agent state and the title and
description of the card just read from the board (`description: str | None`, `None` reads as `""`).

- Returns the names, in the order `("title", "description")`, of the fields whose saved text differs from the given
  text; the comparison is exact (no stripping, no case folding).
- Returns `()` when `checkpoint_card_text(agent)` is `None` (a checkpoint that holds no card is continued as today) or
  when both fields are equal.
- `is_continuable` and `pending_phase` keep their contracts unchanged.

### 3. The lane drops a checkpoint of another card text

In `LaneService._run_subtask` (`unlit/modules/runs/application/services/lane_service.py:250`), after the checkpoint
is chosen (`plan.checkpoints.get(subtask.id)` when `plan.resuming`, `_open_checkpoint(subtask.id, task_digest)`
otherwise) and before `self._driver.drive`:

- When the checkpoint is a `RunCheckpoint` and `stale_fields(checkpoint.agent, card.title, card.description)` is not
  empty, `resume_from` is `None`: the walk starts fresh, exactly as a walk of that card with no saved checkpoint does.
  `card` is the card `self._board.show` read at line 245 for this subtask.
- In that case, exactly one notice is recorded, before the walk starts, through the existing `self._records`:
  `record_notice("warning", payload, story_id=story_id, card_id=subtask.id)` with `payload` =
  - `"code"`: `"stale_checkpoint_dropped"`;
  - `"text"`: `"dropped checkpoint <seq> of card <card id>: it was saved for another <fields joined by ' and '>;
    the walk starts afresh"`, e.g. `dropped checkpoint 4 of card 7f3c...: it was saved for another description; the
    walk starts afresh`;
  - `"fields"`: the list of `stale_fields`, e.g. `["description"]` or `["title", "description"]`.
- A refusal of the store is ignored, as `record_notice` already guarantees (`runs/application/ports/run_records.py:92`);
  the walk still starts fresh. `LeaseLostError` propagates unchanged, as for every other record of the lane.
- When `stale_fields` is empty (same text, or no card in the checkpoint), the checkpoint is handed on unchanged and no
  notice is recorded: behavior as today.
- No checkpoint (`None`): unchanged, no notice.
- A value of `plan.checkpoints` that is not a `RunCheckpoint` is handed on unchanged, with no comparison (the mapping
  is typed `Mapping[str, Any]`; real plans hold `RunCheckpoint` values).
- The dropped checkpoint is not deleted or closed in the store; it is only not handed on. The lane outcome's
  `warnings` and the done/escalated comments are unchanged by this card (the notice is the record).
- Both branches (resume and relaunch) go through the same comparison; it is one private helper of `LaneService`
  so the resume branch cannot skip it.
- No constructor changes; `tests/modules/runs/application/wired.py` does not change.

### 4. `TaskResumeService` is not changed

`unlit/modules/runs/application/services/task_resume_service.py:120-152` also hands a checkpoint on
(`latest_checkpoint`, the turn-only fallback, `checkpoint_resume_phase`, then `resume_from=checkpoint`). It is left
unchanged in this card, and the review says so:

- Design spec §4 rule 2 (line 75) names the lane: "A resume and `LaneService._open_checkpoint`"; a board or milestone
  resume reaches the lane through `plan.checkpoints`, which item 3 covers.
- `unlit resume` of a task run is an explicit continuation of one card that refuses with `NotResumableError` when the
  checkpoint does not fit; silently turning it into a fresh walk would change that command's contract, which is
  outside this card and the size budget.

## Error paths

| Condition | Observable result |
|---|---|
| checkpoint's agent state malformed anywhere on the path to `card_details` | `checkpoint_card_text` is `None`; checkpoint continued as today; no notice |
| board card description `None`, saved description `null` or missing | equal (`""` both); continued |
| saved title differs only by whitespace or case | differs; dropped; `fields == ["title"]` |
| store refuses the notice | nothing raised; walk starts fresh |
| lease lost while recording the notice | `LeaseLostError` propagates as from any lane record |
| `plan.checkpoints` value not a `RunCheckpoint` | handed on unchanged |

## Tests

Run in steps (never the whole suite):
`uv run pytest -q tests/modules/runs/application/logic/test_checkpoint_card_text.py tests/modules/runs/application/services/test_lane_service.py`

### Logic tier: `tests/modules/runs/application/logic/test_checkpoint_card_text.py` (new)

Why this tier: `checkpoint_card_text` and `stale_fields` are pure functions over JSON values with no port; the logic
tier tests them directly, like `test_continuable_checkpoint.py`. Run `uv run xarch where` on the path first.

- `test_checkpoint_card_text`: one `pytest.mark.parametrize` table, an `id` per row; each row an agent state and the
  expected answer:
  - a `$model` card with title and description -> `(title, description)`;
  - description `null` -> `(title, "")`; description key missing -> `(title, "")`;
  - a plain mapping `card_details` without `$model` -> its title and description;
  - a non-mapping item before the `subtask` item -> skipped, the card is read;
  - an empty title `""` -> `("", description)`;
  - `None` rows: no `context_pool`; pool a list; `items` not a list; no `subtask` item; `content` not a mapping;
    `card_details` missing; `card_details` `None`; `card_details` a string; `$model` with `data` not a mapping; title
    missing; title not a `str`; description an int.
- `test_stale_fields`: one table, an `id` per row: same text -> `()`; another description -> `("description",)`;
  another title -> `("title",)`; both -> `("title", "description")`; board description `None` vs saved `null` -> `()`;
  saved title with a trailing space -> `("title",)`; an agent with no card -> `()` whatever the board text.

### Application tier: `tests/modules/runs/application/services/test_lane_service.py` (modified)

Why this tier: the rule is observable only through a lane walking a real run: the real store holds the checkpoint
and the notice, the real board holds the card. Wiring is `wired`/`a_board`/`killed_at`/`playing`/`held_lane` as in
`test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` (around line 530) and
`test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` (around line 584); only the agent, the
clock and child processes are faked. The card is reworded through the real CLI,
`unlit(w, "update", w.ids["s1"], "--description", "<new text>")` (or `--title`), after `killed_at` and before
`held_lane`. Notices are read with the existing `warning_events(lane)` helper (around line 1216); the payload's
`text` and `fields` are read the same way from the `events` table.

Expected launches of a reworded card: the first run reached `implement`, so the plan on the branch was validated with
the old card-text digest (D1); after the rewording `plan_check` discards it (D2), so the fresh walk of `s1` launches
every phase, `phases("s1")` (`TASK_PHASES`). If the implementer finds otherwise, the expectation is "the launches of
the same scenario with the checkpoint deleted", and the review says which tuple it pinned and why.

- `test_a_checkpoint_saved_for_another_description_is_not_continued`: relaunch (`resuming` false). `killed_at` s1
  `implement`; description of `s1` reworded; lane run. Then: `s1`'s walk starts fresh (`launched` begins with
  `phases("s1")`, then `phases("s2")`), the done comment of `s1` has no `(resumed at ...)` line, and
  `warning_events(lane)` is exactly `[("stale_checkpoint_dropped", <S id>, <s1 id>)]` with `fields == ["description"]`.
  The story ends `done`.
- `test_a_resume_starts_a_reworded_card_afresh_and_records_why`: resume (`resuming=True`, the plan's checkpoint is the
  open checkpoint captured at `s1`'s `plan` launch, as in the existing resume test). Title of `s1` reworded. Then the
  walk of `s1` starts fresh, no `(resumed at plan)` line, the warning `"phase 'plan' was not dispatched again ..."`
  is absent from the outcome, one `stale_checkpoint_dropped` notice at `s1` with `fields == ["title"]`, and its `text`
  names the checkpoint's `seq`, the card id and `title`.
- `test_a_checkpoint_of_the_same_text_is_continued_as_before`: relaunch with the card text unchanged (the card is
  updated to its own description, so the board is touched but the text is the same). Then `s1` launches
  `("implement", "review")`, the comment has `(resumed at implement)`, and no `stale_checkpoint_dropped` notice.
- `test_a_checkpoint_that_holds_no_card_is_continued_as_before`: relaunch; the saved checkpoint's `card_details` is
  removed with SQL on `w.app.run_store.connect()`
  (`json_remove(agent, '$.context_pool.items[<i>].content.card_details')` on the `subtask` item, or set to `null`),
  and the card is reworded. Then the checkpoint is continued as today (`("implement", "review")`,
  `(resumed at implement)`) and no notice is recorded.

### Carry rule

No existing test's expectation changes: every checkpoint the existing lane tests save is saved for the card text the
board still holds, and the one test that puts a non-`RunCheckpoint` (`PLAN_CHECKPOINT`, a string) in
`plan.checkpoints` does so with `resuming` false, where `plan.checkpoints` is not read. If an existing test does
change, it is updated (never deleted or loosened) and named in the review.

## Out of scope

- `TaskResumeService` (item 4); `unlit resume` of a task run keeps its contract.
- Any other lane change; Phase 2 (watch picks, Stories B and C).
- The milestone engine and the board loop (Story A); the note card (Story E); docs (F1).
- The card-text digest (D1), `plan_check` discards (D2) and `docs_commit` deletions (D3): done by the sibling cards;
  this card only relies on them.
- Deleting or closing a dropped checkpoint in the store.
- Showing the drop in the lane outcome's `warnings` or in the done comment.

## Size

About 250 lines: about 40 of logic (two functions with docstrings), about 30 in the lane, about 80 of logic tests,
about 100 of lane tests. Files: 2 created, 3 modified. No constructor changes.
