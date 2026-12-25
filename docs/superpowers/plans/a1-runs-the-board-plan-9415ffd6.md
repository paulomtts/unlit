# Spec (prepended verbatim from `docs/superpowers/specs/a1-runs-the-board-plan-9415ffd6.md`)

# A1 runs: the board plan diff (logic)

Card `9415ffd6`, Story A (the board loop), Milestone 1 of the live board. Plan task A1.

Parent documents (on the local branch `docs/live-board-spec`, not in this tree; read them with `git show`):

- design spec `docs/superpowers/specs/2026-12-26-live-board-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-26-live-board.md`, cited as **P (line)**.

## 1. Goal

A pure function that lists the board-level changes between two board plans, so the live board loop (A5) can record
them in the board run's payload as `changes` (D §3 "Records", lines 63-66). This card adds the function and its unit
table, nothing else.

```python
def board_plan_diff(
    old: BoardPreflight, new: BoardPreflight, started: Collection[str]
) -> list[dict[str, str]]: ...
```

`BoardPreflight` is the frozen dataclass in `unlit/modules/runs/domain/preflight.py` (near line 66). The fields
this function reads: `milestones: list[CardNode]` (the open milestones in level order), `bases: dict[str, str]`
(milestone id to the branch it stacks on) and `base_branch: str`. A milestone's blockers are
`CardNode.blocked_by: list[str]` (`unlit/modules/runs/domain/published.py:69`).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| One `{"change", "milestone_id", "detail"}` per difference; `change` here is one of `joined`, `dropped`, `edges`, `base` (`set_aside` and `frozen` belong to A7) | D §3 lines 63-65; P lines 59-62 |
| A started milestone gives nothing: "Any change to a started milestone: not taken" | D §3 table, line 46; P line 62 |
| Order: `new.milestones` order, then the dropped ones in `old.milestones` order | P lines 59-60; card |
| `dropped`: in `old`, not in `new`, not in `started` | D §3 line 43; P line 61 |
| `edges`: `detail` is the new blocker ids | P line 61 |
| `base`: `detail` is `<old> -> <new>`; the motivating case is a blocker marked `merged`, after which the dependent takes the base branch | D §3 line 45; P line 61 |
| Pure: no I/O, no board read, no clock | P line 62; `xarch where` (logic: `never uses` list) |
| Gates green: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` | P lines 21-22; CLAUDE.md "Gates" |
| At most about 300 lines and about ten files; this card is about 180 lines, 2 files | P line 23, line 58 |
| Run `uv run xarch where <path>` before creating a file; never loosen a profile, guard, gate or test | P lines 25-28 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only | P line 29; CLAUDE.md |
| Temporary files only through `tmp_path` or `tempfile` (this card needs none) | P line 36 |

## 3. Files

| File | Action | `xarch where` |
|---|---|---|
| `unlit/modules/runs/application/logic/board_plan_diff.py` | create | logic: may import its own module's `application/logic/` and `domain/`, `kernel/`; no libraries |
| `tests/modules/runs/application/logic/test_board_plan_diff.py` | create | unit tier, the test the profile names for this file |

No other file changes. No existing test pins a contract this card changes, so no test is carried.

## 4. Behavior

Let `old_ids` be the ids of `old.milestones` and `new_ids` those of `new.milestones`.

1. **Walk `new.milestones` in order.** A card id given twice is read once, at its first place. Skip an id in
   `started`. For the others:
   - not in `old_ids`: one `{"change": "joined", "milestone_id": id, "detail": ""}`; nothing else for it;
   - in `old_ids`: compare it with its first card in `old.milestones`:
     - **edges** first: when the *set* of distinct ids in `blocked_by` differs, one
       `{"change": "edges", "milestone_id": id, "detail": <new blockers>}`;
     - **base** second: when the base differs, one
       `{"change": "base", "milestone_id": id, "detail": "<old base> -> <new base>"}`.
2. **Then walk `old.milestones` in order.** Each id, read once, that is not in `new_ids` and not in `started` gives
   `{"change": "dropped", "milestone_id": id, "detail": ""}`.
3. Anything else gives nothing. Two equal plans give `[]`.

**The stable form of `edges` detail** (the plan leaves it open; this spec fixes it): the distinct ids of the new
card's `blocked_by`, sorted ascending, joined by `", "` (comma and one space); `""` when the new card has no blocker.
Reordering or repeating a blocker id is not a change, so `blocked_by` order never shows in `detail`. The docstring
states this form and the table pins it (rows `edge_added`, `edge_removed`, `blockers_reordered_is_silent`).

**The base of a milestone** in a plan is `plan.bases[id]`; an id missing from `bases` reads as that plan's
`base_branch` (the preflight keys every open milestone, so this only makes the function total).

**Inputs.** `started` may hold ids in neither plan; they are ignored. No input is changed. Every value in the result
is a `str`, and every dict has exactly the three keys `change`, `milestone_id`, `detail`.

**Errors.** None of its own. The function raises nothing on well-typed input.

## 5. Tests

One parametrized table `test_board_plan_diff` in `tests/modules/runs/application/logic/test_board_plan_diff.py`,
**unit tier**: the function is pure logic over domain objects, so the profile places it in the unit tier with no
fakes and no `wired`; the plans are built directly. Each row is a `pytest.param(old, new, started, expected, id=...)`.

Builders in the test file (no `#` comments):

- `a_milestone(card_id: str, *blocked_by: str) -> CardNode`: `CardNode(id=card_id, title=f"Milestone {card_id}",
  status="todo", blocked_by=list(blocked_by))`;
- `a_plan(*milestones: CardNode, bases: dict[str, str] | None = None) -> BoardPreflight`: `root=Path(".")`,
  `base_branch="dev"`, `max_concurrent=1`, `levels=[list(milestones)]`, `milestones=list(milestones)`,
  `prefixes={}`, `bases` defaulting to `"dev"` for every milestone, overridden by the given map, `levels_payload=[]`.

Ids `M1`, `M2`, `M3` are short readable strings (`"m1"`, `"m2"`, `"m3"`); the function does not parse ids.

| id | old | new | started | expected |
|---|---|---|---|---|
| `same` | m1, m2 ← m1 (m2 base `m1-integrate`) | the same | `[]` | `[]` |
| `joined` | m1 | m1, m3, m2 | `[]` | `joined m3 ""`, `joined m2 ""` (new order, not id order) |
| `dropped` | m1, m2, m3 | m4, m2 | `[]` | `joined m4 ""`, then `dropped m1 ""`, `dropped m3 ""` (new-order entries first, dropped after in old order) |
| `dropped_but_started` | m1, m2 | m2 | `["m1"]` | `[]` |
| `edge_added` | m1, m2, m3 | m1, m2, m3 ← m2, m1 | `[]` | `edges m3 "m1, m2"` (sorted, `", "`) |
| `edge_removed` | m1, m2 ← m1 | m1, m2 | `[]` | `edges m2 ""` |
| `blockers_reordered_is_silent` | m1, m2, m3 ← m1, m2 | m1, m2, m3 ← m2, m1, m2 | `[]` | `[]` |
| `base_moved_to_the_base_branch` | m2 ← m1, m2 base `m1-integrate` | m2 ← m1, m2 base `dev` (see the note below) | `[]` | `base m2 "m1-integrate -> dev"` |
| `edges_then_base` | m1, m2 (base `dev`) | m1, m2 ← m1 (base `m1-integrate`) | `[]` | `edges m2 "m1"`, `base m2 "dev -> m1-integrate"` |
| `started_is_silent` | m1, m2 ← m1 (base `m1-integrate`) | m2 (no blocker, base `dev`), m5 | `["m2", "m5", "m9"]` | `dropped m1 ""` only: m2's edges and base changes, m5's join and the unknown m9 give nothing |

Note on `base_moved_to_the_base_branch`: both plans hold only `m2`, whose `blocked_by` stays `["m1"]` (a merged
blocker is no longer an open milestone of the plan but stays in the card's `blocked_by`), so the only difference is the
base, and the row proves `edges` stays silent when the blockers are unchanged.

Expected values are written out as full dicts in the table, e.g.
`{"change": "edges", "milestone_id": "m3", "detail": "m1, m2"}`, and compared with `==` against the whole returned
list, so order and exact shape are pinned. The test also asserts `old` and `new` equal fresh copies built the same
way after the call (no input is changed) — one extra assertion in the same test, not a separate row.

Run in steps: `uv run pytest -q tests/modules/runs/application/logic/test_board_plan_diff.py`. The verify step runs
the three gates.

## 6. Out of scope

- `BoardPreflightService.reread`, sound boards and started milestones (A2, A3).
- The `set_aside` and `frozen` changes and the card comments for `joined`, `base`, `set_aside` (A7).
- The loop that calls this function and writes `changes` into the payload (A5); `BoardRunService` and bootstrap
  wiring (A4, A8).
- Any service, port, wiring, bootstrap or `wired.py` change; any change to `BoardPreflight` itself.
- Changes inside a started milestone (Phase 2, D §8).
- Release, tag, version bump, reinstall, push.

## 7. Review focus for the planner

The five inputs the table should not let break, most likely first; each is pinned by the row named:

1. A milestone whose blockers and base both change: `edges` before `base` (`edges_then_base`).
2. Blockers reordered or repeated on the board: no change (`blockers_reordered_is_silent`).
3. A started milestone that joined, dropped or changed, and a started id in neither plan: silent
   (`started_is_silent`, `dropped_but_started`).
4. Joined and dropped in the same diff: joined first in new order, dropped last in old order (`dropped`).
5. A blocker merged: base change only, edges silent (`base_moved_to_the_base_branch`).

---

# A1 runs: the board plan diff Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure function `board_plan_diff(old, new, started)` that lists the board-level changes (`joined`, `dropped`, `edges`, `base`) between two `BoardPreflight` plans, with its unit table.

**Architecture:** One new logic file in `unlit/modules/runs/application/logic/` (pure, no I/O, no clock, imports only the module's `domain/`), and its one unit-tier test file holding a single parametrized table. Nothing else changes; the loop that calls it is card A5.

**Tech Stack:** Python 3.13, pytest (parametrized table), ruff (line length 140), `xarch check --strict`.

**Spec:** `docs/superpowers/specs/a1-runs-the-board-plan-9415ffd6.md` (prepended verbatim above).

## Global Constraints

- Each change is one dict with exactly the keys `change`, `milestone_id`, `detail`, all `str` values; `change` is one of `joined`, `dropped`, `edges`, `base`.
- "Any change to a started milestone: not taken": an id in `started` gives nothing.
- Order: `new.milestones` order, then the dropped ones in `old.milestones` order; for one milestone, `edges` before `base`.
- `edges` detail: the distinct ids of the new card's `blocked_by`, sorted ascending, joined by `", "`; `""` when none.
- `base` detail: `<old base> -> <new base>`; a base missing from `plan.bases` reads as that plan's `base_branch`.
- Pure: no I/O, no board read, no clock (`xarch` logic `never uses` list); no libraries.
- Gates green: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (the run's verify step runs the full suite; in implement and review run only the named test file, ruff and xarch).
- At most about 300 lines and about ten files; this card: 2 files.
- Run `uv run xarch where <path>` before creating a file; never loosen a profile, guard, gate or test.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- Temporary files only through `tmp_path` or `tempfile` (this card needs none).

## Review Focus

1. A milestone whose blockers and base both change: `edges` comes before `base` — pinned by row `edges_then_base`.
2. Blockers reordered or repeated on the board: no change, and `detail` never shows `blocked_by` order — rows `blockers_reordered_is_silent`, `edge_added`.
3. A started milestone that joined, dropped or changed, and a started id in neither plan: silent — rows `started_is_silent`, `dropped_but_started`.
4. A card id given twice in a plan (the spec says it is read once, at its first place, but its table has no row): one entry per id, read from the first card — added row `a_card_given_twice_is_read_once_at_its_first_place`.
5. A plan whose `bases` lacks a milestone (the spec makes the function total by reading the plan's `base_branch`; no row in its table): no `KeyError`, compared as the base branch — added row `a_missing_base_reads_as_the_base_branch`.

Also pinned: joined and dropped in one diff (row `dropped`), a merged blocker giving only `base` (row `base_moved_to_the_base_branch`), two empty plans (added row `empty_plans`), and no input changed (an assertion in the same test).

---

### Task 1: `board_plan_diff` and its unit table

**Files:**
- Create: `unlit/modules/runs/application/logic/board_plan_diff.py`
- Test (create): `tests/modules/runs/application/logic/test_board_plan_diff.py`

Background the engineer needs (already read for you):

- `BoardPreflight` is a frozen dataclass in `unlit/modules/runs/domain/preflight.py` (around line 80) with fields `root: Path`, `base_branch: str`, `max_concurrent: int`, `levels: list[list[CardNode]]`, `milestones: list[CardNode]`, `prefixes: dict[str, str]`, `bases: dict[str, str]`, `levels_payload: list[dict[str, Any]]`, `adopted: dict[str, str] = {}`. Equal by value.
- `CardNode` is a pydantic model in `unlit/modules/runs/domain/published.py` (around line 56): `id: str` (non-empty), `title: str`, `status: str` (non-empty), `blocked_by: list[str] = []`, plus optional fields not used here.
- `uv run xarch where unlit/modules/runs/application/logic/board_plan_diff.py` says: logic part, may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no libraries; no clock or I/O. The test file is unit tier: no fakes, no ports, plans built directly. Run both `xarch where` commands yourself before creating the files.
- Existing tests in this folder are plain functions with `pytest.mark.parametrize`; ruff's `PT` rules want the names as one comma-separated string and the rows as a list.

**Interfaces:**
- Consumes: `BoardPreflight` (`unlit.modules.runs.domain.preflight`), `CardNode` (`unlit.modules.runs.domain.published`).
- Produces: `board_plan_diff(old: BoardPreflight, new: BoardPreflight, started: Collection[str]) -> list[dict[str, str]]` in `unlit.modules.runs.application.logic.board_plan_diff` — card A5 imports this exact name.

- [ ] **Step 1: Check where the files go**

Run:
```bash
uv run xarch where unlit/modules/runs/application/logic/board_plan_diff.py
uv run xarch where tests/modules/runs/application/logic/test_board_plan_diff.py
```
Expected: the first says `part: application/logic/ in module 'runs'`, `tested by: unit tier: tests/modules/runs/application/logic/test_board_plan_diff.py`; the second says `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/application/logic/test_board_plan_diff.py` with exactly this content:

```python
from copy import deepcopy
from dataclasses import replace
from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.board_plan_diff import board_plan_diff
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


def a_milestone(card_id: str, *blocked_by: str) -> CardNode:
    return CardNode(id=card_id, title=f"Milestone {card_id}", status="todo", blocked_by=list(blocked_by))


def a_plan(*milestones: CardNode, bases: dict[str, str] | None = None) -> BoardPreflight:
    return BoardPreflight(
        root=Path("."),
        base_branch="dev",
        max_concurrent=1,
        levels=[list(milestones)],
        milestones=list(milestones),
        prefixes={},
        bases={card.id: "dev" for card in milestones} | (bases or {}),
        levels_payload=[],
    )


def a_change(change: str, milestone_id: str, detail: str = "") -> dict[str, str]:
    return {"change": change, "milestone_id": milestone_id, "detail": detail}


@pytest.mark.parametrize("old, new, started, expected", [
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        [],
        [],
        id="same",
    ),
    pytest.param(
        a_plan(),
        a_plan(),
        [],
        [],
        id="empty_plans",
    ),
    pytest.param(
        a_plan(a_milestone("m1")),
        a_plan(a_milestone("m1"), a_milestone("m3"), a_milestone("m2")),
        [],
        [a_change("joined", "m3"), a_change("joined", "m2")],
        id="joined",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3")),
        a_plan(a_milestone("m4"), a_milestone("m2")),
        [],
        [a_change("joined", "m4"), a_change("dropped", "m1"), a_change("dropped", "m3")],
        id="dropped",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2")),
        a_plan(a_milestone("m2")),
        ["m1"],
        [],
        id="dropped_but_started",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3")),
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3", "m2", "m1")),
        [],
        [a_change("edges", "m3", "m1, m2")],
        id="edge_added",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1")),
        a_plan(a_milestone("m1"), a_milestone("m2")),
        [],
        [a_change("edges", "m2", "")],
        id="edge_removed",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3", "m1", "m2")),
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3", "m2", "m1", "m2")),
        [],
        [],
        id="blockers_reordered_is_silent",
    ),
    pytest.param(
        a_plan(a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        a_plan(a_milestone("m2", "m1")),
        [],
        [a_change("base", "m2", "m1-integrate -> dev")],
        id="base_moved_to_the_base_branch",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2")),
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        [],
        [a_change("edges", "m2", "m1"), a_change("base", "m2", "dev -> m1-integrate")],
        id="edges_then_base",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2", "m1"), bases={"m2": "m1-integrate"}),
        a_plan(a_milestone("m2"), a_milestone("m5")),
        ["m2", "m5", "m9"],
        [a_change("dropped", "m1")],
        id="started_is_silent",
    ),
    pytest.param(
        a_plan(a_milestone("m1"), a_milestone("m2"), a_milestone("m3"), a_milestone("m3")),
        a_plan(a_milestone("m2", "m1"), a_milestone("m2"), a_milestone("m1")),
        [],
        [a_change("edges", "m2", "m1"), a_change("dropped", "m3")],
        id="a_card_given_twice_is_read_once_at_its_first_place",
    ),
    pytest.param(
        replace(a_plan(a_milestone("m1"), a_milestone("m2")), bases={}),
        a_plan(a_milestone("m1"), a_milestone("m2"), bases={"m2": "m1-integrate"}),
        [],
        [a_change("base", "m2", "dev -> m1-integrate")],
        id="a_missing_base_reads_as_the_base_branch",
    ),
])
def test_board_plan_diff(old, new, started, expected):
    old_before, new_before = deepcopy(old), deepcopy(new)

    assert board_plan_diff(old, new, started) == expected
    assert (old, new) == (old_before, new_before)
```

Notes on the rows the spec's table does not have (they pin spec §4 sentences):
- `empty_plans`: "Two equal plans give `[]`" for the empty board.
- `a_card_given_twice_is_read_once_at_its_first_place`: new `m2` appears first with blocker `m1`, then again with none; reading the first place gives `edges m2 "m1"` once (reading the last place would give nothing). Old `m3` appears twice and is dropped once.
- `a_missing_base_reads_as_the_base_branch`: old `bases` is empty, so `m1` and `m2` read as `"dev"`; `m1` stays silent (its new base is `"dev"`) and `m2` gives `base "dev -> m1-integrate"`, never a `KeyError`.
- The `(old, new) == (old_before, new_before)` assertion is the spec's "no input is changed": `deepcopy` taken before the call is a fresh copy equal by value to building the plan again.

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_plan_diff.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.board_plan_diff'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/board_plan_diff.py` with exactly this content:

```python
from collections.abc import Collection, Sequence

from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


def board_plan_diff(old: BoardPreflight, new: BoardPreflight, started: Collection[str]) -> list[dict[str, str]]:
    """The board-level changes from plan `old` to plan `new`, one `{"change", "milestone_id", "detail"}` dict each.

    Every value is a `str`. A card id given twice in a plan is read once, at its first place, and an id in `started`
    gives nothing; ids of `started` in neither plan are ignored. For each other milestone of `new.milestones`, in order:
    one not in `old.milestones` gives `joined` with detail `""`; one in both gives `edges` when the set of distinct ids
    of its `blocked_by` differs, with detail those ids of the new card sorted ascending and joined by `", "` (`""` when
    it has none), then `base` when its base differs, with detail `"<old base> -> <new base>"`. A milestone's base in a
    plan is `plan.bases[id]`, or the plan's `base_branch` when `bases` has no such key. Then each milestone of
    `old.milestones` not in `new.milestones`, in order, gives `dropped` with detail `""`. Two equal plans give `[]`. No
    input is changed and nothing is raised.
    """
    old_cards, new_cards = _first_cards(old.milestones), _first_cards(new.milestones)
    changes: list[dict[str, str]] = []
    for card_id, card in new_cards.items():
        if card_id in started:
            continue
        before = old_cards.get(card_id)
        if before is None:
            changes.append(_change("joined", card_id, ""))
            continue
        if set(before.blocked_by) != set(card.blocked_by):
            changes.append(_change("edges", card_id, ", ".join(sorted(set(card.blocked_by)))))
        old_base, new_base = _base(old, card_id), _base(new, card_id)
        if old_base != new_base:
            changes.append(_change("base", card_id, f"{old_base} -> {new_base}"))
    for card_id in old_cards:
        if card_id not in new_cards and card_id not in started:
            changes.append(_change("dropped", card_id, ""))
    return changes


def _first_cards(milestones: Sequence[CardNode]) -> dict[str, CardNode]:
    cards: dict[str, CardNode] = {}
    for card in milestones:
        cards.setdefault(card.id, card)
    return cards


def _base(plan: BoardPreflight, card_id: str) -> str:
    return plan.bases.get(card_id, plan.base_branch)


def _change(change: str, milestone_id: str, detail: str) -> dict[str, str]:
    return {"change": change, "milestone_id": milestone_id, "detail": detail}
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_plan_diff.py`
Expected: `13 passed`.

- [ ] **Step 6: Run ruff and xarch**

Run:
```bash
uv run ruff check
uv run xarch check --strict
```
Expected: `All checks passed!` from ruff and no violations from xarch. If xarch reports something (for example the `no-comments` guard or a tier rule), fix the new files; never change the profile, a guard or another test. Do not run the whole suite here: the run's verify step runs `uv run pytest -q -n 4`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/board_plan_diff.py tests/modules/runs/application/logic/test_board_plan_diff.py
git commit -m "feat(runs): board_plan_diff lists the board-level changes between two board plans"
```
(The commit message ends with the `Co-Authored-By` line and, for a hand commit on a card branch, the `Plan-Hash` trailer the workflow gives.)

---

## Self-review against the spec

- §1 goal, signature: Task 1 Step 4 defines `board_plan_diff(old: BoardPreflight, new: BoardPreflight, started: Collection[str]) -> list[dict[str, str]]`.
- §2 constraints: change kinds limited to four; started silent (`_first_cards` walk skips `started`); order new then dropped; pure (only `collections.abc` and `domain/` imports); two files; no comments; docstring is the contract.
- §3 files: exactly the two named files.
- §4 behavior: first-place reading (`setdefault`), joined/edges/base/dropped rules, sorted `", "` edges detail, base fallback to `base_branch`, `started` ids in neither plan ignored, inputs unchanged, nothing raised.
- §5 tests: one parametrized `test_board_plan_diff` holding every spec row (`same`, `joined`, `dropped`, `dropped_but_started`, `edge_added`, `edge_removed`, `blockers_reordered_is_silent`, `base_moved_to_the_base_branch`, `edges_then_base`, `started_is_silent`) with the spec's builders, whole-list `==`, plus the no-mutation assertion; three added rows for §4 sentences the table did not pin.
- §6 out of scope: no service, port, wiring, `BoardPreflight` or other file change.
- §7 review focus: each line maps to a row (see Review Focus above).
<!-- task-pipeline: validated -->
