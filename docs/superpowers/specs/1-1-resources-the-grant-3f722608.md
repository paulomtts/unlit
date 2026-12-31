# 1.1 resources: the grant of a slot is one pure rule — design spec

Card `3f722608` (plan card 1 of the slot line, Plan-Key `slot-line/rule`).

Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the local branch `docs/slot-line-spec`
(read with `git show docs/slot-line-spec:docs/superpowers/specs/2026-12-29-slot-line-design.md`). Line numbers below
are lines of that file. Parent plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, section `## Card 1:` on the
same branch. Where this spec, the card, the plan and the design differ, the card is right.

## 1. Goal

The decision that `GovernorService._take` makes when a slot is claimed becomes one pure function,
`slot_verdict`, in a new file `unlit/modules/resources/application/logic/slot_grant.py`. No answer of `ClaimSlot`
changes. The function already knows the reason `line` (a step ahead in line), but no caller passes `ahead` or
`passes` in this card, so `line` is never answered by the running software after this card.

## 2. Inherited constraints

| Source | Constraint |
|---|---|
| design D2, L53-61 | The reasons are checked in this order: `limit`, `memory`, `project ceiling`, `line`. The first three are today's, word for word. |
| design D3, L63-65 | The line never grants: the function returns "start" only when the three checks pass. The yield lifts only the `line` veto. |
| design D4, L67-71 | The yield: `LINE_PATIENCE = 2` asks per place ahead, at most `LINE_PATIENCE_MAX = 12`. Both are constants. |
| design 4.2, L142-168 | The body of `slot_verdict`, whole, and its argument meanings. With `ahead == 0` the function is today's expression, bit for bit. |
| design 4.2, L170-187 | The 16-row table of verdicts; every row is one test row. |
| design L2, L28 | Never above the limit: the line only adds refusals. |
| design L1, L27 and L4, L30 | Order, and the bound `min(2 x places ahead, 12)` asks in a row. |
| design L6, L32 | No clock: nothing in the rule reads a time. |
| design L11, L37 | Nothing stored changes: no `runs.db` change, no new event kind, command, option or exit code. |
| design 7 (tests), L450 | The unit test lives in `tests/modules/resources/application/logic/test_slot_grant.py`. |
| `CLAUDE.md`, card rules | No `#` comments; docstrings state the contract only; no existing test is edited; nothing added to `tests/fakes/`; no sleeps, no wall clock; `tmp_path` only. |

## 3. Observable behavior

### 3.1 `slot_grant.py` (new, part `application/logic/` of module `resources`)

Public names, exact:

```python
LINE_PATIENCE = 2
"""<contract docstring: the asks answered `line` that one place ahead buys before the next ask ignores the line>"""

LINE_PATIENCE_MAX = 12
"""<contract docstring: the most asks in a row answered `line`, whatever the number ahead>"""

def slot_verdict(
    *, running: int, limit: int, short: bool, held: int, ceiling: int | None, ahead: int = 0, passes: int = 0,
) -> str | None:
    if running >= limit:
        return "limit"
    if short and running >= 1:
        return "memory"
    if ceiling is not None and held >= ceiling:
        return "project ceiling"
    if ahead > 0 and passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX):
        return "line"
    return None
```

The docstrings say what a caller can rely on (the planner writes the words): `running` is the slots of the class
held machine-wide; `limit` this process's limit; `short` that free memory is below the reserve plus the class's
cost; `held` the slots of the class this process holds; `ceiling` the project's ceiling (`None`: no ceiling);
`ahead` the live places ahead of the asker; `passes` the asks in a row this place was answered `line` since the
number ahead of it last fell. The answer is `None` for "start", else the first reason that holds, in the order
`"limit"`, `"memory"`, `"project ceiling"`, `"line"`. The function is pure: no I/O, no clock, no import outside the
module's `logic/` and `domain/` and `unlit.kernel` (the part rule `xarch where` gives).

Defined results for edge inputs (all follow from the body; the tests pin them):

- `ceiling == 0`: `"project ceiling"` whenever `limit` and `memory` do not refuse first.
- `passes` large (99): changes nothing against `limit`, `memory`, `project ceiling`; it lifts only `line`.
- `ahead >= 6`: the patience is the cap, 12.
- `ahead == 0`: `passes` has no effect at all.

### 3.2 `GovernorService._take` (`unlit/modules/resources/application/services/governor_service.py:121-131`)

- The inner `decide(running)` calls
  `slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind), ceiling=cmd.ceiling)`,
  appends the verdict to a list local to `_take`, and returns `verdict is None`. It passes neither `ahead` nor
  `passes`.
- When the claim grants (`hold is not None`): `SlotGranted(hold, changes)`, as today.
- When the claim answers `running is None` (gate lock held elsewhere, `decide` not called): `SlotWithheld(limit,
  UNCOUNTED, "busy", changes)`, as today, unchanged.
- When the claim answers `(None, running)`: `SlotWithheld(limit, running, reason, changes)`, where `reason` is the
  verdict `decide` recorded. The line at `governor_service.py:130` that computes the reason a second time is removed.
- The one corner where `decide` said "start" yet no hold came back (the adapter found no free file) keeps today's
  answer: the recorded verdict is `None`, and the withheld reason falls back to `"project ceiling"`, which is what
  today's expression at line 130 gives for inputs that `decide` granted. The type of the reason stays `str`.
- The contract docstring of `claim` (lines 43-59) does not change: its contract is unchanged.

### 3.3 What must not change

Every answer of `ClaimSlot`. These pass unedited: `tests/modules/resources/application/test_claim_slot.py`,
`test_claim_slot_adaptive.py`, `test_release_slot.py`, `test_show_resources.py`. If any of them changes its answer,
the work stops and says so (card "Stop, and say so, if").

## 4. Tests

| Test | File | Tier | Why this tier |
|---|---|---|---|
| `test_slot_verdict` | `tests/modules/resources/application/logic/test_slot_grant.py` (new) | unit | `slot_verdict` is a pure function of `logic/`; a table of inputs to outputs is its whole contract. |
| `test_with_nobody_ahead_the_verdict_is_the_three_checks_of_before` | same | unit (property over a small product) | proves design 4.2, L168: with `ahead == 0` the function is today's expression bit for bit, so the refactor of `_take` changes no answer. |
| `test_the_line_never_starts_what_the_three_checks_refuse` | same | unit (property) | L2 / D3: the line only adds refusals. |
| `test_anyone_ahead_means_line_until_the_patience_runs_out` | same | unit (property) | L1, L4 / D4: the exact patience bound. |
| `test_decide_runs_while_the_gate_lock_is_held` | `tests/modules/resources/adapters/test_flock_slot_files.py` (add one test) | adapter (real flock files under `tmp_path`) | the line will stand on `decide` running under the class's gate lock; only the real adapter with real file locks can prove it. |
| existing claim tests, unedited | `tests/modules/resources/application/test_claim_slot*.py`, `test_release_slot.py`, `test_show_resources.py` | use case (wired as `bootstrap/` wires it) | prove `_take` answers as before through the real service. |

Details:

- `test_slot_verdict`: one `@pytest.mark.parametrize` table, each row a `pytest.param` with an `id`, columns
  `running, limit, short, held, ceiling, ahead, passes, expected`. One row for each of the 16 rows of design 4.2
  (L172-187), with the table's "why" as the id. Extra rows: a project ceiling of 0 (`running=0, limit=2,
  short=False, held=0, ceiling=0` → `"project ceiling"`); `passes=99` with `ahead=1` against `limit`
  (`running=2, limit=2`), `memory` (`running=1, limit=2, short=True`) and `project ceiling` (`held=1, ceiling=1`),
  each answering its reason unchanged.
- `test_with_nobody_ahead_the_verdict_is_the_three_checks_of_before`: `itertools.product` of running `range(4)`,
  limit `range(1, 4)`, short `(False, True)`, held `range(3)`, ceiling `(None, 0, 1, 2)`, passes `(0, 5)`; `ahead`
  left at 0. One `assert all(...)` that the verdict is `None` exactly when
  `running < limit and not (short and running >= 1) and (ceiling is None or held < ceiling)`.
- `test_the_line_never_starts_what_the_three_checks_refuse`: the same product with passes `range(14)` in place of
  `(0, 5)`, and ahead `range(8)` added; one `assert all(...)` that a verdict of `None` implies that expression.
- `test_anyone_ahead_means_line_until_the_patience_runs_out`: over the same product, restricted to rows where the
  three checks pass and `ahead > 0`; one `assert all(...)` that the verdict is `"line"` exactly when
  `passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX)` and `None` otherwise. Uses the imported constants.
- `test_decide_runs_while_the_gate_lock_is_held`: `files = _files(tmp_path)`; gate path
  `tmp_path / "slots" / "agent" / "gate.lock"`; a `decide(running)` that appends `_is_held(gate)` to a list and
  returns `True`; `files.claim("agent", 4, decide)`; assert the list is `[True]` and `_is_held(gate)` is `False`
  after the claim. Uses the file's existing helpers `_files` and `_is_held`; no existing test is touched.

Allowed commands inside a step (card step rule):
`uv run pytest -q tests/modules/resources/application/logic/test_slot_grant.py tests/modules/resources/adapters/test_flock_slot_files.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_claim_slot_adaptive.py`,
`uv run ruff check`, `uv run xarch check --strict`. The verify step runs the full gates.

## 5. Error paths

- `slot_verdict` raises nothing for any `int`/`bool`/`None` input; it has no error path.
- `decide` propagates what `self._slots.held` raises, as today's `decide` did; the adapter keeps no file then
  (`flock_slot_files.py` claim contract).
- `SlotLocksUnavailable` from the claim still reaches `_adaptive`, which decides in process (`_in_process`,
  unchanged) — this card does not touch that path.

## 6. Out of scope

- Tickets, places, and any caller that passes `ahead` or `passes`: cards 1.2 to 1.7.
- The waiting text suffix, the `line/` folder, verification waiting in line: later cards (1.8 onwards, 2.x, 3.1).
- Not changed: `unlit/modules/resources/adapters/flock_slot_files.py`; `ports/slot_files.py`,
  `logic/control_law.py`, `logic/ceilings.py`, `services/sampler_service.py`, `services/machine_service.py`; the
  methods `view`, `release`, `_adaptive`, `_in_process` of `GovernorService`; limits and how they move, the memory
  check, the "swapping" cut; `tests/recordings/`, `tests/fakes/`, `architecture/`, `tests/architecture/`,
  `ruff.toml`, `pyproject.toml`, `uv.lock`.
- No stored-format change, no new command, option, event kind or exit code.

## 7. Size

About 140 changed lines (code about 35, tests about 105) over four files, under the 300-line and 10-file limits of
`unlit plan check`. If the change would pass 350 lines, stop and say so; the natural split is the property tests of
`test_slot_grant.py` into a second card.

## 8. Plan handoff notes

- One task suffices or two: (1) `slot_grant.py` with `test_slot_grant.py` (TDD, pure); (2) `_take` uses it, plus
  the adapter test, with the existing claim tests as the regression proof.
- Run `uv run xarch where unlit/modules/resources/application/logic/slot_grant.py` and
  `uv run xarch where tests/modules/resources/application/logic/test_slot_grant.py` before creating them.
- The import in `governor_service.py` goes in alphabetical order after `logic.resources_view` (line 8).
- No at sign before a name in any docstring, commit message or test text.

## Review Focus

1. The fallback reason when `decide` granted but no hold came back: must stay `"project ceiling"`, not `None`, so
   `SlotWithheld.reason` stays a `str`.
2. `decide` called more than once or not at all: `busy` must still come from `running is None`, never from an empty
   list; the reason must be the last verdict recorded.
3. `ceiling == 0` must answer `"project ceiling"`, not be read as "no ceiling" by a truthiness test.
4. `held` must be read at decide time (under the gate lock), as today, not before the claim.
5. `passes` must never lift `limit`, `memory` or `project ceiling` (the 99 rows and the L2 property test pin it).
