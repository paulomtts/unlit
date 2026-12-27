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

---

# D4: runs: a checkpoint of another card text is not continued — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a saved checkpoint is continued only when it was saved for the card's current title and description.

**Architecture:** a new pure reader `checkpoint_card_text` (runs logic) finds the card saved in a checkpoint's agent
state; `stale_fields`, next to `is_continuable`, names which of title and description differ from the board's card.
`LaneService._run_subtask` passes every chosen checkpoint (resume and relaunch alike) through one private helper,
`_unless_stale`, which drops a stale checkpoint (hands on `None`) and records one `warning` notice
`stale_checkpoint_dropped`. Nothing else changes: no constructor, no workflow file, no `TaskResumeService`.

**Tech Stack:** Python 3, pytest (+ `pytest-xdist`), ruff, `xarch`; the real runstore (SQLite) and the real board
wired by `tests/modules/runs/application/wired.py`.

**Spec:** `docs/superpowers/specs/d4-runs-a-checkpoint-of-2fb579e7.md` (prepended above).

## Global Constraints

- Gates green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- While iterating, run only the touched test files (never the whole suite until the final gate step):
  `uv run pytest -q tests/modules/runs/application/logic/test_checkpoint_card_text.py tests/modules/runs/application/services/test_lane_service.py`.
- At most about 300 lines changed and about ten files; this card: 2 files created, 3 modified, about 250 lines.
- `uv run xarch where <path>` before a file is created (already run for both new files; output in Task 1 Step 0).
- Never loosen a guard, a gate or an existing test. No existing test's expectation changes (spec "Carry rule"); if one
  does, update it (never delete or loosen) and name it in the review.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Tests run real code wired by `bootstrap/` with only edges faked (agent, clock, child processes); no wall-clock wait.
- No constructor changes; `tests/modules/runs/application/wired.py` does not change.
- Temporary files only through `tmp_path` or `tempfile`; `tests/recordings/` never edited.
- The runs module may not import the workflow module: the reader walks JSON values itself.
- Notice payload exactly: `{"code": "stale_checkpoint_dropped", "text": "dropped checkpoint <seq> of card <card id>:
  it was saved for another <fields joined by ' and '>; the walk starts afresh", "fields": [<stale fields>]}`, recorded
  with `record_notice("warning", payload, story_id=story_id, card_id=subtask.id)`.
- `TaskResumeService` (`unlit/modules/runs/application/services/task_resume_service.py`) is not changed.

## Review Focus

1. **A person edits the story (the parent card), not the subtask** — the subtask's checkpoint must still be continued
   and no notice recorded: only the subtask's own title and description count. Pinned in Task 2,
   `test_a_checkpoint_of_the_same_text_is_continued_as_before[its story reworded]`.
2. **The board is touched but the text is the same, with a `None` description on the board and `null` saved** — the
   checkpoint is continued (`None` and `null` both read as `""`). Pinned in Task 2,
   `test_a_checkpoint_of_the_same_text_is_continued_as_before[its own title written again]` (seeded cards have no
   description) and in Task 1, `test_stale_fields[board-none-saved-null]`.
3. **A title that differs only by whitespace or case** — it is another text: dropped, `fields == ["title"]`. Pinned in
   Task 1, `test_stale_fields[trailing-space]` and `test_stale_fields[case]`.
4. **A checkpoint whose saved state is malformed or holds no card** (older checkpoints, hand-edited rows) — never a
   crash, continued as today, no notice. Pinned in Task 1 (`None` rows of `test_checkpoint_card_text`) and Task 2,
   `test_a_checkpoint_that_holds_no_card_is_continued_as_before`.
5. **Two `subtask` items, the first without a card** — only the first is read, so the answer is `None` (continued);
   the reader never falls through to a later item. Pinned in Task 1,
   `test_checkpoint_card_text[only-the-first-subtask-item]`.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/checkpoint_card_text.py` | create | `checkpoint_card_text(agent)`: the saved card's `(title, description)` or `None` |
| `unlit/modules/runs/application/logic/continuable_checkpoint.py` | modify | add `stale_fields(agent, title, description)` beside `is_continuable` |
| `tests/modules/runs/application/logic/test_checkpoint_card_text.py` | create | unit tests of both pure functions |
| `unlit/modules/runs/application/services/lane_service.py` | modify | `_run_subtask` passes the checkpoint through `_unless_stale`; class docstring states the rule |
| `tests/modules/runs/application/services/test_lane_service.py` | modify | four lane tests (one parametrized) and two helpers, appended at the end of the file |

Facts the planner checked on the real code (so the engineer need not re-derive them):

- A real checkpoint's `agent["context_pool"]["items"][0]` is the `subtask` item, and its `content["card_details"]`
  is `{"$model": "unlit.modules.workflow.domain.board:Card", "data": {"blocked_by": [], "created_at": "...",
  "description": null, "id": "<card id>", "parent_id": "<story id>", "status": "todo", "title": "s1"}}`.
- After `killed_at(w, launch_at("s1", "implement"))` the card `s1` has 11 checkpoints (seq 0..10), all reason `turn`;
  `open_checkpoint(w, w.ids["s1"])` works outside a hold and answers seq 10.
- Today a relaunch after `unlit update <s1> --description ...` launches `s1` at `("implement", "review")` with
  `(resumed at implement)` — the bug this card fixes.
- With the checkpoints deleted and `s1` reworded, a relaunch launches `phases("s1")` (all seven `TASK_PHASES`: D2's
  `plan_check` discards the plan validated under the old text) then `phases("s2")`, and records no `warning` event.
- `UPDATE checkpoints SET agent = json_remove(agent, '$.context_pool.items[0].content.card_details')` touches all 11
  rows; a walk still continues from such a checkpoint at `implement`.
- A relaunch after `unlit update <S> --description ...` (the story) plus `unlit update <s1> --title s1` (same title)
  continues `s1` at `implement`.

---

### Task 1: `checkpoint_card_text` and `stale_fields`

**Files:**
- Create: `unlit/modules/runs/application/logic/checkpoint_card_text.py`
- Modify: `unlit/modules/runs/application/logic/continuable_checkpoint.py` (append after `is_continuable`, line 16)
- Test: `tests/modules/runs/application/logic/test_checkpoint_card_text.py` (create)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces:
  - `checkpoint_card_text(agent: Mapping[str, Any]) -> tuple[str, str] | None` in
    `unlit.modules.runs.application.logic.checkpoint_card_text`.
  - `stale_fields(agent: Mapping[str, Any], title: str, description: str | None) -> tuple[str, ...]` in
    `unlit.modules.runs.application.logic.continuable_checkpoint`; answers a sub-tuple of `("title", "description")`
    in that order.

- [ ] **Step 0: Confirm the placement (already run by the planner; rerun if in doubt)**

Run: `uv run xarch where unlit/modules/runs/application/logic/checkpoint_card_text.py`
Expected: `part: application/logic/ in module 'runs'`, `tested by: unit tier:
tests/modules/runs/application/logic/test_checkpoint_card_text.py`. The unit tier may touch no port, no fakes, no I/O.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/logic/test_checkpoint_card_text.py` with exactly:

```python
import pytest

from unlit.modules.runs.application.logic.checkpoint_card_text import checkpoint_card_text
from unlit.modules.runs.application.logic.continuable_checkpoint import stale_fields

MODEL = "unlit.modules.workflow.domain.board:Card"


def pooled(*items: object) -> dict[str, object]:
    return {"current_turn": None, "queue": [], "context_pool": {"items": list(items)}}


def subtask(content: object) -> dict[str, object]:
    return {"id": "subtask", "content": content}


def carded(card_details: object) -> dict[str, object]:
    """An agent state whose `subtask` item holds `card_details` beside a suite."""
    return pooled(subtask({"card_details": card_details, "commands": ["true"]}))


def modelled(**data: object) -> dict[str, object]:
    """A card as the context codec stores a pydantic model, with `data` beside its id and status."""
    return {"$model": MODEL, "data": {"id": "c1", "status": "todo", **data}}


@pytest.mark.parametrize("agent, text", [
    pytest.param(carded(modelled(title="t", description="d")), ("t", "d"), id="model-card"),
    pytest.param(carded(modelled(title="t", description=None)), ("t", ""), id="description-null"),
    pytest.param(carded(modelled(title="t")), ("t", ""), id="description-missing"),
    pytest.param(carded({"title": "t", "description": "d"}), ("t", "d"), id="plain-mapping"),
    pytest.param(carded({"$model": "elsewhere:Thing", "data": {"title": "t", "description": "d"}}), ("t", "d"),
                 id="model-path-not-checked"),
    pytest.param(pooled("subtask", subtask({"card_details": modelled(title="t", description="d")})), ("t", "d"),
                 id="item-not-a-mapping-skipped"),
    pytest.param(pooled({"id": "spec", "content": {"card_details": modelled(title="x")}},
                        subtask({"card_details": modelled(title="t", description="d")})), ("t", "d"),
                 id="other-item-first"),
    pytest.param(carded(modelled(title="", description="d")), ("", "d"), id="empty-title"),
    pytest.param(carded(modelled(title=" t ", description=" d\n")), (" t ", " d\n"), id="not-stripped"),
    pytest.param(pooled(subtask({"commands": []}), subtask({"card_details": modelled(title="t", description="d")})),
                 None, id="only-the-first-subtask-item"),
    pytest.param({"current_turn": None, "queue": []}, None, id="no-pool"),
    pytest.param({"context_pool": ["x"]}, None, id="pool-not-a-mapping"),
    pytest.param({"context_pool": {"items": {"id": "subtask"}}}, None, id="items-not-a-list"),
    pytest.param(pooled({"id": "spec", "content": {"card_details": modelled(title="t")}}), None,
                 id="no-subtask-item"),
    pytest.param(pooled(subtask(["x"])), None, id="content-not-a-mapping"),
    pytest.param(pooled(subtask({"commands": []})), None, id="card-details-missing"),
    pytest.param(carded(None), None, id="card-details-none"),
    pytest.param(carded("s1"), None, id="card-details-a-string"),
    pytest.param(carded(["t", "d"]), None, id="card-details-a-list"),
    pytest.param(carded({"$model": MODEL, "data": ["t", "d"]}), None, id="model-data-not-a-mapping"),
    pytest.param(carded(modelled(description="d")), None, id="title-missing"),
    pytest.param(carded(modelled(title=3, description="d")), None, id="title-not-a-str"),
    pytest.param(carded(modelled(title="t", description=4)), None, id="description-an-int"),
])
def test_checkpoint_card_text(agent, text):
    assert checkpoint_card_text(agent) == text


SAVED = carded(modelled(title="s1", description="old"))


@pytest.mark.parametrize("agent, title, description, fields", [
    pytest.param(SAVED, "s1", "old", (), id="same-text"),
    pytest.param(SAVED, "s1", "new", ("description",), id="another-description"),
    pytest.param(SAVED, "s2", "old", ("title",), id="another-title"),
    pytest.param(SAVED, "s2", "new", ("title", "description"), id="both"),
    pytest.param(carded(modelled(title="s1", description=None)), "s1", None, (), id="board-none-saved-null"),
    pytest.param(carded(modelled(title="s1")), "s1", "", (), id="board-empty-saved-missing"),
    pytest.param(SAVED, "s1", None, ("description",), id="board-none-saved-text"),
    pytest.param(SAVED, "s1 ", "old", ("title",), id="trailing-space"),
    pytest.param(SAVED, "S1", "old", ("title",), id="case"),
    pytest.param(pooled(subtask({"commands": []})), "anything", "else", (), id="no-card"),
    pytest.param({"context_pool": ["x"]}, "anything", None, (), id="malformed"),
])
def test_stale_fields(agent, title, description, fields):
    assert stale_fields(agent, title, description) == fields
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_checkpoint_card_text.py`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.runs.application.logic.checkpoint_card_text'`.

- [ ] **Step 3: Write `checkpoint_card_text`**

Create `unlit/modules/runs/application/logic/checkpoint_card_text.py` with exactly:

```python
from collections.abc import Mapping
from typing import Any


def checkpoint_card_text(agent: Mapping[str, Any]) -> tuple[str, str] | None:
    """The title and description of the card saved in the agent state `agent` (as `Agent.to_dict()` gives it): the
    `card_details` of the `content` of the first item of `agent["context_pool"]["items"]` that is a mapping whose `id` is
    `subtask`. An item that is not a mapping is skipped; a later `subtask` item is never read. A `card_details` mapping
    with a `$model` key holds the card's fields in its `data`, any other mapping holds them itself; the `$model` path is
    not checked. The title is the `title` field when it is a `str`; the description is the `description` field when it
    is a `str`, and `""` when it is missing or `None`; neither is stripped. `None` when there is no pool, the pool is not
    a mapping, its `items` is not a list, no item has that id, that item's `content` is not a mapping, `card_details` is
    not a mapping, the `$model` mapping's `data` is not a mapping, or the title or the description is of another type.
    Never raises on a malformed state."""
    pool = agent.get("context_pool")
    items = pool.get("items") if isinstance(pool, Mapping) else None
    if not isinstance(items, list):
        return None
    content = next(
        (item.get("content") for item in items if isinstance(item, Mapping) and item.get("id") == "subtask"), None,
    )
    details = content.get("card_details") if isinstance(content, Mapping) else None
    if not isinstance(details, Mapping):
        return None
    fields = details.get("data") if "$model" in details else details
    if not isinstance(fields, Mapping):
        return None
    title = fields.get("title")
    description = fields.get("description")
    description = "" if description is None else description
    if not isinstance(title, str) or not isinstance(description, str):
        return None
    return title, description
```

- [ ] **Step 4: Write `stale_fields`**

In `unlit/modules/runs/application/logic/continuable_checkpoint.py`, add the import below the existing two imports so
the file's head reads:

```python
from collections.abc import Mapping
from typing import Any

from unlit.modules.runs.application.logic.checkpoint_card_text import checkpoint_card_text
```

and append after `is_continuable` (end of file):

```python


def stale_fields(agent: Mapping[str, Any], title: str, description: str | None) -> tuple[str, ...]:
    """The names, in the order `("title", "description")`, of the fields whose text in the card saved in `agent`
    (`checkpoint_card_text`) differs exactly from `title` and `description`; a `None` description reads as `""`. `()`
    when both are equal or when `agent` holds no card, so such a checkpoint is continued by this rule."""
    saved = checkpoint_card_text(agent)
    if saved is None:
        return ()
    given = (title, "" if description is None else description)
    return tuple(name for name, was, now in zip(("title", "description"), saved, given, strict=True) if was != now)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_checkpoint_card_text.py tests/modules/runs/application/logic/test_continuable_checkpoint.py`
Expected: all PASS (the 23 + 11 new rows and the unchanged `test_continuable_checkpoint.py`).

- [ ] **Step 6: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If ruff reports a line over the limit, wrap it; never add a `# noqa` that hides a real issue.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/checkpoint_card_text.py unlit/modules/runs/application/logic/continuable_checkpoint.py tests/modules/runs/application/logic/test_checkpoint_card_text.py
git commit -m "feat(runs): checkpoint_card_text and stale_fields read the card a checkpoint was saved for"
```

---

### Task 2: the lane drops a checkpoint of another card text

**Files:**
- Modify: `unlit/modules/runs/application/services/lane_service.py` (imports lines 13 and 24-29; class docstring
  lines 39-49; `_run_subtask` line 250; new private method after `_open_checkpoint`, line 276)
- Test: `tests/modules/runs/application/services/test_lane_service.py` (append at the end of the file, after line 1365)

**Interfaces:**
- Consumes: `stale_fields(agent: Mapping[str, Any], title: str, description: str | None) -> tuple[str, ...]` from
  `unlit.modules.runs.application.logic.continuable_checkpoint` (Task 1).
- Existing names used: `RunRecords.record_notice(kind, payload, *, story_id=None, card_id=None) -> None`;
  `RunCheckpoint` (`seq: int`, `agent: Mapping[str, Any]`) from `unlit.modules.runs.domain.resume`; `Card`
  (`id: str`, `title: str`, `description: str | None`) from `unlit.modules.runs.domain.published`.
- Test helpers already in `test_lane_service.py` and used below: `a_board`, `killed_at`, `launch_at`, `playing`,
  `held_lane`, `launched`, `phases`, `resumed_lines`, `open_checkpoint`, `unlit`, `stored_by`, `warning_events`,
  `outcome`, `git`, `HeldLane`, `S`, `Wired`, `RunCheckpoint`, `LaneOutcome`, `StopSignal`, `replace`, `json`, `Any`,
  `pytest`. All are module-level, so tests appended at the end can call helpers defined anywhere in the file.
- Produces: no public name; private `LaneService._unless_stale(checkpoint, card, story_id)`.

- [ ] **Step 1: Write the failing lane tests**

Append to the end of `tests/modules/runs/application/services/test_lane_service.py`:

```python


REWORDED = "the card split off its second half"
"""A description `s1` is given after its first run saved checkpoints for the seeded text (no description)."""
NO_CARD = "UPDATE checkpoints SET agent = json_remove(agent, '$.context_pool.items[0].content.card_details')"
"""Every checkpoint's saved card removed from its `subtask` item, the first item of its pool."""


def stale_notices(lane: HeldLane) -> list[dict[str, Any]]:
    """The payload of each `stale_checkpoint_dropped` warning event of the run of `lane`, in order."""
    with lane.w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT payload FROM events WHERE run_id = ? AND kind = 'warning' ORDER BY seq", (lane.run_id,),
        ).fetchall()
    payloads = [json.loads(row["payload"]) for row in rows]
    return [each for each in payloads if each["code"] == "stale_checkpoint_dropped"]


def dropped(w: Wired, checkpoint: RunCheckpoint, *fields: str) -> dict[str, object]:
    """The payload of the notice that dropped `checkpoint` of `s1`, saved for another text of `fields`."""
    return {
        "code": "stale_checkpoint_dropped",
        "text": f"dropped checkpoint {checkpoint.seq} of card {w.ids['s1']}: it was saved for another"
                f" {' and '.join(fields)}; the walk starts afresh",
        "fields": list(fields),
    }


def branch_recreated(w: Wired) -> str:
    """The warning of the `docs_commit` that set aside the branch of `s1`, which held only the commits of the plan of
    the older text, under its one `refs/unlit/stale/` ref and cut it again from the base."""
    [preserved] = git(w.repository, "for-each-ref", "--format=%(refname)", "refs/unlit/stale").split()
    return (
        "phase 'docs_commit' gate 'stale_branch_gate' warned: branch held only commits of an older plan; preserved at"
        f" {preserved} and recreated from the base"
    )


def test_a_checkpoint_saved_for_another_description_is_not_continued():
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    saved = open_checkpoint(w, w.ids["s1"])
    unlit(w, "update", w.ids["s1"], "--description", REWORDED)
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert resumed_lines(comment) == []
    assert warning_events(lane) == [("stale_checkpoint_dropped", w.ids[S], w.ids["s1"])]
    assert stale_notices(lane) == [dropped(w, saved, "description")]
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"], warnings=(branch_recreated(w),))}


def test_a_resume_starts_a_reworded_card_afresh_and_records_why():
    w = a_board()
    plans: list[RunCheckpoint] = []
    killed_at(w, launch_at("s1", "implement"), calls={
        launch_at("s1", "plan"): lambda: plans.append(open_checkpoint(w, w.ids["s1"])),
    })
    unlit(w, "update", w.ids["s1"], "--title", "s1, its first half")
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: plans[0]}, resuming=True))
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert resumed_lines(comment) == []
    assert stale_notices(lane) == [dropped(w, plans[0], "title")]
    assert warning_events(lane) == [("stale_checkpoint_dropped", w.ids[S], w.ids["s1"])]
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}


@pytest.mark.parametrize("touch", [
    pytest.param(lambda w: unlit(w, "update", w.ids["s1"], "--title", "s1"), id="its own title written again"),
    pytest.param(lambda w: unlit(w, "update", w.ids[S], "--description", "the story grew"), id="its story reworded"),
])
def test_a_checkpoint_of_the_same_text_is_continued_as_before(touch):
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    touch(w)
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", ("implement", "review")), *phases("s2")]
    assert resumed_lines(comment) == ["(resumed at implement)"]
    assert stale_notices(lane) == []
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}


def test_a_checkpoint_that_holds_no_card_is_continued_as_before():
    w = a_board()
    killed_at(w, launch_at("s1", "implement"))
    stored_by(NO_CARD)(w)
    unlit(w, "update", w.ids["s1"], "--description", REWORDED)
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as lane:
        lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", ("implement", "review")), *phases("s2")]
    assert resumed_lines(comment) == ["(resumed at implement)"]
    assert stale_notices(lane) == []
    assert finished == {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
```

Notes for the engineer:
- `phases("s1")` is all seven `TASK_PHASES`. The fresh walk of a reworded card relaunches `spec` and `plan` too,
  because D2's `plan_check` discards the plan validated under the old text. The planner checked this on the real
  code: with the checkpoints deleted and `s1` reworded, the walk launches exactly `phases("s1")`, then `phases("s2")`.
  If a run shows otherwise, pin "the launches of the same scenario with the checkpoint deleted" and say in the review
  which tuple you pinned and why.
- `launched` maps a launch to a title through the seeded ids, so a renamed `s1` is still reported as `"s1"`.
- The relaunch test's outcome carries one walk warning that is not this card's: the fresh walk reaches D3's
  `docs_commit`, which finds `s1`'s branch holding only the first run's commits of the plan for the older text,
  preserves it under one `refs/unlit/stale/m7/task-s1-<short>/<sha8>-<run id>` ref and recreates the branch from the
  base (gate `stale_branch_gate`). The ref's name holds a commit hash, so `branch_recreated` reads it from git instead of
  hard-coding it. The planner ran the test against this plan's code: that is the only warning on the relaunch, and
  the resume test's outcome has none (its walk leaves no `refs/unlit/stale/` ref). Do not drop that warning from the
  expectation; it is the sibling cards' behavior and proves the fresh walk really ran from the start.
- The outcome's `warnings` carry no `stale_checkpoint_dropped` text: the notice is the record (spec §3).
- In the resume test, `plans[0]` is the open checkpoint as it stood when `s1`'s `plan` agent launched (seq 7).
  `dropped` reads its `seq` off the object, so do not hard-code it.

- [ ] **Step 2: Run the new tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_lane_service.py -k "another_description or reworded_card or same_text or holds_no_card"`
Expected: `test_a_checkpoint_saved_for_another_description_is_not_continued` and
`test_a_resume_starts_a_reworded_card_afresh_and_records_why` FAIL (today `s1` is resumed: `launched` starts with
`("s1", "implement")` or `("s1", "validate_plan")`, and `stale_notices(lane) == []`). The two
`..._continued_as_before` tests (three cases) PASS already: they pin the behavior that must not change.

- [ ] **Step 3: Implement the rule in the lane**

In `unlit/modules/runs/application/services/lane_service.py`:

(a) Replace the import on line 13:

```python
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable
```

with:

```python
from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable, stale_fields
```

(b) Add this import, keeping the imports sorted (ruff `I` rule):

```python
from unlit.modules.runs.domain.published import Card
```

Place it after `from unlit.modules.runs.domain.models import StoryRun, SubtaskRun`
(line 28) and before `from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint` (line 29). Run
`uv run ruff check --fix --select I unlit/modules/runs/application/services/lane_service.py` if unsure.

(c) In the class docstring, replace the sentence ending on line 47-48:

```
    last on its outcome. The lane is synchronous and takes no concurrency slot: the caller holds one around `run` when
    the lane runs work. Construction does nothing.
```

with:

```
    last on its outcome. A checkpoint a subtask would be continued from (the plan's when resuming, else its open one) is
    not handed on when it was saved for another title or description of the subtask's card than the board shows: that
    subtask's walk starts afresh, and one `warning` notice `stale_checkpoint_dropped` naming the checkpoint's `seq`, the
    card and the differing `fields` is recorded at the card first. The lane is synchronous and takes no concurrency slot:
    the caller holds one around `run` when the lane runs work. Construction does nothing.
```

(d) In `_run_subtask`, replace line 250:

```python
        checkpoint = plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)
```

with:

```python
        chosen = plan.checkpoints.get(subtask.id) if plan.resuming else self._open_checkpoint(subtask.id, task_digest)
        checkpoint = self._unless_stale(chosen, card, story_id)
```

(e) After `_open_checkpoint` (which ends on line 276 with `return None`), add:

```python

    def _unless_stale(self, checkpoint: RunCheckpoint | None, card: Card, story_id: str) -> RunCheckpoint | None:
        if not isinstance(checkpoint, RunCheckpoint):
            return checkpoint
        fields = stale_fields(checkpoint.agent, card.title, card.description)
        if not fields:
            return checkpoint
        text = (
            f"dropped checkpoint {checkpoint.seq} of card {card.id}: it was saved for another {' and '.join(fields)};"
            " the walk starts afresh"
        )
        self._records.record_notice(
            "warning", {"code": "stale_checkpoint_dropped", "text": text, "fields": list(fields)},
            story_id=story_id, card_id=card.id,
        )
        return None
```

`card` is the card `self._board.show(subtask.id, ...)` read at line 247, so `card.id == subtask.id`. A value of
`plan.checkpoints` that is not a `RunCheckpoint` (the mapping is typed `Mapping[str, Any]`) is handed on unchanged.
`record_notice` already ignores a store refusal and lets `LeaseLostError` propagate; add no `try`.

- [ ] **Step 4: Run the lane and logic tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_checkpoint_card_text.py tests/modules/runs/application/services/test_lane_service.py`
Expected: all PASS, the existing lane tests included (spec "Carry rule": no existing expectation changes). If an
existing test fails, read why before touching it; update it only if its expectation truly depended on continuing a
checkpoint of another card text (none should), never delete or loosen it, and name it in the review.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q -n 4 && uv run ruff check && uv run xarch check --strict`
Expected: all three green (the suite includes the `tests/architecture/` meta-tests).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/lane_service.py tests/modules/runs/application/services/test_lane_service.py
git commit -m "feat(runs): the lane drops a checkpoint saved for another card text and records why"
```

---

## Spec coverage (self-review)

| Spec item | Task |
|---|---|
| §1 `checkpoint_card_text`: first `subtask` mapping item, `$model`/plain `card_details`, `str` title, description `None`/missing -> `""`, every `None` case, `$model` path not checked, never raises | Task 1 Steps 1, 3 |
| §2 `stale_fields`: order, exact comparison, `()` with no card or equal text, `None` -> `""`; `is_continuable`/`pending_phase` unchanged | Task 1 Steps 1, 4 |
| §3 lane: both branches through one helper; `resume_from=None` on stale; one notice before the walk with code/text/fields; same text or no card or no checkpoint -> unchanged; non-`RunCheckpoint` handed on; dropped checkpoint not deleted; outcome warnings and comments unchanged; no constructor change | Task 2 Steps 1, 3 |
| §4 `TaskResumeService` unchanged | Global Constraints (not touched by any task) |
| Error paths: malformed state, `None`/`null`, whitespace/case, store refusal (relies on `record_notice`'s contract), `LeaseLostError` (no `try`), non-`RunCheckpoint` | Task 1 tables; Task 2 Step 3 (e) |
| Tests: the logic file and the four lane test names | Task 1 Step 1; Task 2 Step 1 |
| Carry rule | Task 2 Steps 2, 4 |
| Size: 2 created, 3 modified, about 250 lines | File Structure |
<!-- task-pipeline: validated -->
