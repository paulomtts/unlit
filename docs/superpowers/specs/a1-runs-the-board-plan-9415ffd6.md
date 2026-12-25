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
