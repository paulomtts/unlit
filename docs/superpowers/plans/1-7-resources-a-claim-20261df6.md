# 1.7 resources: a claim that names a place waits its turn — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `ClaimSlot` and `SlotWithheld` carry a `place`; in `fixed` mode `GovernorService` decides every claim with
the slot line through the wired `LineService`, so a claim with someone ahead is withheld for `"line"` until its
patience runs out, and a broken line never fails a claim.

**Architecture:** Two defaulted dataclass fields in `resources/contract`; `GovernorService` gets a `line: LineService`
and its `_take` asks `LineService.standing` inside the `decide` callback that `FlockSlotFiles.claim` runs under the
gate lock, records the place `LineService.refused` answers, and gives the place up after a grant; `_resources` in
`unlit/bootstrap/app.py` builds one `LineService(ports.line)`. The tests drive several real apps on one sandbox
(each app stands for one process) through the real `ResourcesController`.

**Tech Stack:** Python 3.13, frozen dataclasses, `fcntl.flock` files (already built), pytest with
`pytest.mark.parametrize`, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/1-7-resources-a-claim-20261df6.md` (prepended in full below, headings one level
down).

---

## The spec (prepended)

## 1.7 resources: a claim that names a place waits its turn

Card `20261df6`, plan card 7 of milestone "slot line" (`ca745332`). Estimated 195 counted lines.

Parent documents (on the local branch `docs/slot-line-spec`, not in this worktree):

- design: `docs/superpowers/specs/2026-12-29-slot-line-design.md`, cited below as "design" with its line numbers;
- plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, cited as "plan"; card 7 is plan lines 297-339, the rules of
  every card plan lines 17-39.

Where the card and those documents differ, the card is right.

### 1. Goal

A slot claim can name its place in the slot line. In `fixed` mode the governor decides every claim with the line:
somebody ahead of the claim means the reason `line`, until the claim's patience runs out. A refused claim answers the
place to name at its next ask. A fault of the line never fails a claim; the governor decides as without a line and
shows the fault at the end of the reason.

Nothing calls the new field yet (cards 2.1 and 2.2 make the step's wait name a place). So after this card every claim
of the code base names no place and is decided exactly as today (design L8, line 34; design 4.8, lines 369-370).

### 2. What is already in place (not built by this card)

- `LineService` in `unlit/modules/resources/application/services/line_service.py` (card 1.5): `standing(kind, place)
  -> (ahead, passes)`, `refused(kind, place, reason) -> int | None`, `leave(place) -> bool`, `fault(kind) -> str |
  None`. None of them raises (design 4.4, lines 227-253).
- `slot_verdict(..., ahead, passes)` in `logic/slot_grant.py` answers `"line"` last, after `limit`, `memory` and
  `project ceiling`, while `passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX)` (`LINE_PATIENCE = 2`,
  `LINE_PATIENCE_MAX = 12`; design D2, line 53; D3, line 63; D4, lines 67-71).
- `NEW_PLACE = 0` in `contract/commands.py`, exported by `contract/__init__.py`.
- `ResourcesPorts.line: SlotLine` and `FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())` built in
  `_resources` of `unlit/bootstrap/app.py`.

### 3. Observable behavior

#### 3.1 The contract (design 4.6, lines 305-336)

- `ClaimSlot.place: int | None = None`, the last field (after `ceiling`). Its values (design D7, lines 90-94):
  - `None`: no place. The claim is decided as today and no file of the line is touched (L8).
  - `NEW_PLACE` (0): "give me a place when you refuse me".
  - a place that an earlier `SlotWithheld` of this process answered.
- `SlotWithheld.place: int | None = None`, the last field (after `changes`): the place to name at the next ask.
  - The place the line gave or kept, after a refusal that was counted.
  - `NEW_PLACE` after a first ask (`place=NEW_PLACE`) that found the class `busy`: nothing was decided (design 4.5,
    line 296; scenario 15, line 392).
  - `None` when the claim named none, or when the line gave the place up after a defect (design 4.4, lines 248-250).
- `SlotWithheld.reason` can now be `"line"`, and can end in `"; line fault: <error>"` (design D12, lines 113-116;
  L11, line 37).
- `SlotGranted`, `ReleaseSlot`, `ShowResources`, `ReleaseSlotResult`: not changed.
- Existing positional and keyword constructions of `ClaimSlot` and `SlotWithheld` keep their meaning: both new fields
  have defaults and come last. `workflow/adapters/resources_step_slots.py` matches `SlotWithheld` by keyword, so it is
  not affected.
- The docstrings of `ClaimSlot` and `SlotWithheld` state the new field and its values.

#### 3.2 The governor, `fixed` mode (design 4.5, lines 261-301)

`GovernorService.__init__(machine, slots, sampler, clock, governed, line: LineService)`. `_take` keeps its signature
and becomes the code of the card (and of design 4.5, lines 265-291), the `except BaseException` and the fault suffix
included. What a caller sees:

The code of `_take` (the card's text, to build as written):

```python
        seen: list[tuple[str, int | None]] = []

        def decide(running: int) -> bool:
            ahead, passes = self._line.standing(cmd.kind, cmd.place)
            reason = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind),
                                  ceiling=cmd.ceiling, ahead=ahead, passes=passes)
            if reason is not None:
                seen.append((reason, self._line.refused(cmd.kind, cmd.place, reason)))
            return reason is None

        try:
            hold, running = self._slots.claim(cmd.kind, limit, decide)
        except BaseException:
            for _, place in seen:
                if place != cmd.place:
                    self._line.leave(place)
            raise
        if hold is not None:
            self._line.leave(cmd.place)
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes, cmd.place)
        reason, place = seen[0]
        fault = None if cmd.place is None else self._line.fault(cmd.kind)
        return SlotWithheld(limit, running, reason if fault is None else f"{reason}; line fault: {fault}", changes, place)
```

Behavior, item by item:

1. **No place named** (`place=None`): `standing` answers `(0, 0)` and `refused` answers `None` without touching a file,
   so the answer is today's answer with `place=None`, and no folder `governor/line` is made (L8; scenario 20).
2. **A refused ask takes a place**: an ask with `NEW_PLACE` refused for any reason but `busy` answers
   `SlotWithheld(limit, running, reason, changes, place)` with the place the line gave, `1` for the first place of a
   process (design D6, line 84; scenario 2).
3. **The place is kept**: an ask that names its place and is refused again answers the same place.
4. **Order**: a claim with places ahead of it that would otherwise be granted is withheld with reason `"line"` and the
   real `running` (L1, line 27; scenarios 3 and 5). `line` is checked last, so `limit`, `memory` and `project
   ceiling` win over it (D2).
5. **The line never grants**: a claim is granted only when `limit`, `memory` and `project ceiling` all pass (L2, line
   28; D3).
6. **Patience** (L4, line 30; D4, lines 67-76): with `a` places ahead, a claim is refused for `line` at most
   `min(2 * a, 12)` asks in a row without the line moving; the next ask ignores the line. A refusal for any other
   reason sets the count back to 0. The number ahead falling sets it back to 0.
7. **A grant gives the place up after the slot is held**, not before: `self._line.leave(cmd.place)` follows a kept
   slot, so the next in line is first at its next ask (D6; scenario 6).
8. **`busy`** (the gate lock held elsewhere): `SlotWithheld(limit, -1, "busy", changes, cmd.place)`; the place and its
   count are unchanged (scenario 15).
9. **The reason reported** is the reason of the first decision of the call (`seen[0]`). `SlotFiles.claim` calls
   `decide` exactly once when it answers `(None, running)` with `running` not `None`.
10. **Fault suffix**: when the claim named a place (`cmd.place is not None`) and `self._line.fault(cmd.kind)` is not
    `None`, the reason is `f"{reason}; line fault: {fault}"`. A claim that names no place never carries the suffix.
    The plain reason is what the patience counts (D12, line 116).
11. **A broken line decides as without one** (L3, line 29; scenario 17): when the line's folder cannot be used, no
    exception reaches the caller; the claim is decided by `limit`, `memory` and `project ceiling` alone, and a
    withheld claim that named a place shows the suffix (L14, line 40).
12. **No leak when the claim fails** (design 4.5, lines 294-295): when `self._slots.claim` raises after `decide` ran,
    every place `refused` answered that differs from `cmd.place` is left, and the error propagates unchanged. A place
    the claim already held (`cmd.place`) is kept: the caller still names it and leaves it (card 1.8's `LeaveLine`).
13. `SlotLocksUnavailable` is still raised in `fixed` mode when the *slots* cannot be locked; an error of the *line*
    never raises it (design 4.5, lines 299-300; D11, lines 110-111).

#### 3.3 The governor in process (design 4.5, lines 297-298; L10, line 36; scenario 16)

`_in_process` (reached in `adaptive` mode when the slot locks cannot be taken) decides as today and does not ask the
line. A grant calls `self._line.leave(cmd.place)` (a place held from before is given up). A refusal answers
`SlotWithheld(top, count, "limit" | "project ceiling", changes, place=cmd.place)`, with no suffix. No test of this
card covers it: `adaptive` mode is card 1.9.

#### 3.4 The governor off (L10; scenario 27)

With `governed=False`, `claim` answers `SlotGranted(0)` before the line is touched; a claim naming a place makes no
folder `governor/line`.

#### 3.5 The `claim` docstring

The docstring of `GovernorService.claim` is extended to state: what `cmd.place` names (`None`, `NEW_PLACE`, a place
answered before); that `SlotWithheld.place` is the place to name next (`NEW_PLACE` kept on `busy`, `None` when none
was named or the line gave it up); the reason `"line"`, checked after the other three; the patience (`LINE_PATIENCE`
asks per place ahead, at most `LINE_PATIENCE_MAX`, counted again from 0 on another reason or when the line moves);
that a grant gives the place up; the suffix `"; line fault: <error>"` for a claim naming a place; that the in-process
decision ignores the line; that no error of the line is raised.

#### 3.6 Wiring (design 4.8, lines 365-367)

In `_resources` of `unlit/bootstrap/app.py` one `LineService(ports.line)` is built and passed to `GovernorService` as
`line`. Find `_resources` and the services imports by name: the file was changed after the design was written.
Handing the same `LineService` to the controller is card 1.8, not this card.

### 4. Error paths

| Condition | Answer |
|---|---|
| `governor/line` is a file, or a ticket cannot be opened | Decided as without a line; withheld with `"<reason>; line fault: <error>"` when a place was named; no exception |
| A ticket cannot be made | The place has no ticket, still counted; the suffix shows the fault (from `LineService`, card 1.5) |
| `self._slots.claim` raises after `decide` gave a new place | The new place is left; the error propagates |
| Slots cannot be locked, `fixed` mode | `SlotLocksUnavailable`, as today |
| Gate lock held elsewhere | `busy`, `running` -1, `place=cmd.place` |
| Broken machine file | `MachineConfigError`, as today, before any file of the line is touched |

### 5. Tests

All in the new file `tests/modules/resources/application/test_claim_slot_line.py`.

**Tier: application (integration) test of the resources use case "claim a slot".** `uv run xarch where` on the path
answers this tier: "one `Result` variant per path, driven through the controller ... the real controller over the
real adapters, as `bootstrap/` wires them; fakes only for the edges". That is what these tests do: the real
`ResourcesController`, the real `GovernorService`, `LineService`, `FlockSlotFiles` and `FlockSlotLine` on the sandbox,
driven with a `ClaimSlot` and asserted on the `ClaimSlotResult`. The line is no edge: no fake, no stand-in, nothing
added to `tests/fakes/` (plan rules, lines 27-31). Several processes on one machine are stood in by several apps on
the one sandbox: each `controller(governed=True)` of `wired.py` builds a new app, so its own `FlockSlotFiles` holds
and its own `LineService` places, while the files under `DATA / "unlit" / "governor"` are shared. Its holds and its
places each start at 1.

Setup common to every test: `fixed` mode through `write_config(fixed(agents, gates))` of `host_files.py`; class
`gate`; `GOVERNOR = DATA / "unlit" / "governor"`; the line's folder is `GOVERNOR / "line"`. No test sleeps, reads the
clock or touches a path outside the sandbox.

#### 5.1 Table `test_claim_slot_in_line`

One Given / When / Then table, `@pytest.mark.parametrize("given, when, then", [...])`, every row a `pytest.param` with
the `id` below. `given` names the machine file and a seed; the seed builds up to three controllers (X, A, B), makes
the asks of the row's history through them, and answers the controller that `when` is asked through. `then` is the
whole result, compared with `==`. Gate limit 1 (`fixed(2, 1)`) unless said otherwise. "X holds" means X claims
`ClaimSlot("gate")` with no place and is granted.

| id | Given (seed) | When | Then |
|---|---|---|---|
| `a first refused ask takes a place` | X holds | A: `ClaimSlot("gate", place=NEW_PLACE)` | `SlotWithheld(1, 1, "limit", (), 1)` |
| `the place is kept from ask to ask` | X holds; A asks `NEW_PLACE`, answered place 1 | A: `place=1` | `SlotWithheld(1, 1, "limit", (), 1)` |
| `a newcomer with a slot free stands behind the one who waits` | X holds; A asks `NEW_PLACE` (place 1); X releases | B: `place=NEW_PLACE` | `SlotWithheld(1, 0, "line", (), 1)` |
| `the first in line takes the freed slot` | X holds; A asks `NEW_PLACE` (place 1); X releases | A: `place=1` | `SlotGranted(1)` |
| `a grant gives the place up and the next is first` | X holds; A asks `NEW_PLACE` (1); B asks `NEW_PLACE` (1); X releases; A asks `place=1`, granted; A releases | B: `place=1` | `SlotGranted(1)` |
| `with two slots free the second in line still waits for the first` | `fixed(2, 2)`; X holds two; A asks `NEW_PLACE` (1); B asks `NEW_PLACE` (1); X releases both | B: `place=1` | `SlotWithheld(2, 0, "line", (), 1)` |
| `the one ahead never asks again and the third ask is granted` | X holds; A asks `NEW_PLACE` (1); B asks `NEW_PLACE` (1, `limit`); X releases; B asks `place=1` twice, both `line` | B: `place=1` | `SlotGranted(1)` |
| `a limit refusal between two line refusals starts the count again` | X holds; A asks `NEW_PLACE` (1); B asks `NEW_PLACE` (1); X releases; B `line`; X holds again; B `limit`; X releases; B `line` | B: `place=1` | `SlotWithheld(1, 0, "line", (), 1)` |
| `an ask that names no place is not held back by the line` | X holds; A asks `NEW_PLACE` (1); X releases | B: `ClaimSlot("gate")` | `SlotGranted(1)` |

Notes for the planner:

- The `then` of the patience row follows from 1 place ahead: `min(2 * 1, 12) = 2` line refusals, then the line is
  ignored. The `limit` row: line (count 1), limit (count 0), line (count 1); the next ask is `line` because 1 < 2.
- The seed's intermediate answers are part of the story; the seed may assert them (for example that B's two asks
  read `line`) so a wrong history fails loudly instead of making the `then` pass by chance.
- The hold numbers (`SlotGranted(1)`) assume each app's `FlockSlotFiles` numbers its holds from 1; confirm it in
  `flock_slot_files.py` (`self._last`) before writing the rows.
- A row's controllers and their places end with the test: the sandbox is new for every test.

#### 5.2 Single tests

Each is one Given / When / Then in its own function; same tier and reasons as 5.1.

1. `test_an_ask_that_names_no_place_makes_no_line_folder`: `fixed(2, 1)`; X holds; A asks `ClaimSlot("gate")`:
   `SlotWithheld(1, 1, "limit")` with `place` `None`, and `GOVERNOR / "line"` does not exist (L8). Proves 3.2 item 1.
2. `test_the_governor_off_makes_no_line_folder_for_a_named_place`: `controller(governed=False)` asks
   `ClaimSlot("gate", place=NEW_PLACE)`: `SlotGranted(0)`, and `GOVERNOR / "line"` does not exist (L10, scenario 27).
3. `test_a_line_that_cannot_be_read_decides_as_without_a_line_and_says_so`: `fixed(2, 1)`; a plain file written at
   `GOVERNOR / "line"` (make `GOVERNOR` first: `GOVERNOR.mkdir(parents=True)`; the sandbox does not have it yet); X asks `place=NEW_PLACE` and is granted; A asks `place=NEW_PLACE`: no exception, a
   `SlotWithheld` with `running` 1 and a `reason` that starts with `"limit; line fault: "`; X releases; A asks again
   with the place it was answered: `SlotGranted`. Proves L3 and L14 (scenario 17).
4. `test_a_claim_that_fails_after_its_refusal_leaves_no_place_behind`: `fixed(2, 1)`; app X from `wired(governed=True)`
   holds through `app.resources`; app A from `wired(governed=True)`; `monkeypatch.setattr` the `claim` of A's
   `app.ports.resources.slots` (the real `FlockSlotFiles` object) with a function that calls the real `claim` and then
   raises an error of the test's own (for example `RuntimeError`); A asks `place=NEW_PLACE`: the error propagates
   (`pytest.raises`); X releases; a third controller B asks `place=NEW_PLACE`: `SlotGranted(1)`, not `line`. Proves
   3.2 item 12. The monkeypatch follows `tests/modules/workflow/application/services/test_slot_wait.py`
   (`released_holds`), replacing one method of the real port object for one test.

#### 5.3 Existing tests

No existing test is edited. Every existing claim test must keep its answers: `test_claim_slot.py`,
`test_claim_slot_adaptive.py`, `test_release_slot.py`, `test_show_resources.py`, and the `workflow` tests. An
existing test that fails means a claim reached the line without a place: stop and report it, do not adapt the test
(card, "Stop, and say so, if").

### 6. Out of scope

- `LeaveLine`, `LineLeft`, `ResourcesController.leave`, and handing the `LineService` to the controller (card 1.8).
- The cases with two project ceilings or two limits in one line (card 1.8).
- `adaptive` mode and tests of `_in_process` with a place (card 1.9).
- Any caller that names a place: `workflow/domain/slots.py`, `StepSlots`, `ResourcesStepSlots`, `SlotWaitService`
  (cards 2.1, 2.2).
- `LineService`, `FlockSlotLine`, `SlotLine`, `slot_verdict`: used as they are (cards 1.1 to 1.6).
- Not changed by any card (plan rules, lines 33-37): `flock_slot_files.py`, `ports/slot_files.py`,
  `logic/control_law.py`, `logic/ceilings.py`, `services/sampler_service.py`, `services/machine_service.py`;
  `GovernorService.view`, `.release`, `._adaptive`; limits, the memory check, the "swapping" cut; anything stored in
  `runs.db`; every command, option, event kind and exit code; `tests/recordings/`; `pyproject.toml`, `uv.lock`.

### 7. Constraints (for the plan's Global Constraints)

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`
  (plan rules, line 19). Inside a step run only the five resources test files named in the card, `uv run ruff check`
  and `uv run xarch check --strict`; never the whole suite or a folder.
- At most about 300 changed lines by `git diff -M --numstat`, plans and specs not counted; past 350, stop and name the
  split: (a) the contract, `_take` without the suffix, the table; (b) the suffix, the `except`, the four single tests
  (plan line 339).
- Files: exactly the five of the card.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of everything
  whose contract changes (`ClaimSlot`, `SlotWithheld`, `GovernorService.claim`).
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; the line is no edge.
- A use case's test is one Given / When / Then table, every row a `pytest.param` with an `id`.
- Files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`; never the real data folder, governor
  folder, board or machine file. No test sleeps or reads the wall clock. Never set `TMPDIR`; nothing in `/tmp` or
  `/dev/shm` by name.
- Run `uv run xarch where <path>` before creating a file; follow the `fix:` line of `xarch check --strict`; a fix
  outside this card's files means stop and say so. Do not touch `architecture/`, `tests/architecture/`, `ruff.toml`.
- Never run `unlit` against the real store; never start, pause, resume, cancel or reset a run; never touch the board.
- No at sign before a name in a comment, commit message or test text.
- Commits on the card branch carry the `Plan-Hash` trailer (the workflow adds it to the docs commit).

### 8. Likely failure modes to watch in review

1. Indexing `seen[0]` when `running is None` (`busy`): `decide` was not called and `seen` is empty; the `busy` branch
   must come first.
2. Leaving `cmd.place` in the `except`: the caller still names it; only places that differ from `cmd.place` are left.
3. Leaving the place before the slot is held: a grant must call `leave` only after `claim` answered a hold.
4. A suffix on a claim that names no place, which would change existing answers if the line had a stale fault.
5. Passing the line into `GovernorService` positionally in a way that shifts `governed`: keep `governed=` and add
   `line=` by keyword in `_resources`.

---

## Global Constraints

- Gates, all green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
  Inside a step run only the five resources test files named below, `uv run ruff check` and
  `uv run xarch check --strict`; never the whole suite or a folder.
- The five test files a step may run: `tests/modules/resources/application/test_claim_slot_line.py`,
  `test_claim_slot.py`, `test_claim_slot_adaptive.py`, `test_release_slot.py`, `test_show_resources.py` (all in
  `tests/modules/resources/application/`).
- At most about 300 changed lines by `git diff -M --numstat`, plans and specs not counted; past 350, stop and name the
  split: (a) the contract, `_take` without the suffix, the table; (b) the suffix, the `except`, the four single tests.
- Files: exactly the five of the card: `unlit/modules/resources/contract/commands.py`,
  `unlit/modules/resources/contract/results.py`, `unlit/modules/resources/application/services/governor_service.py`,
  `unlit/bootstrap/app.py`, `tests/modules/resources/application/test_claim_slot_line.py` (new).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; update the docstring of everything
  whose contract changes (`ClaimSlot`, `SlotWithheld`, `GovernorService.claim`).
- Tests run real code wired as `bootstrap/` wires it; only edges are faked; the line is no edge. Nothing is added to
  `tests/fakes/`.
- A use case's test is one Given / When / Then table, every row a `pytest.param` with an `id`.
- Files only through `tmp_path` or the sandbox of `tests/fakes/edges.py`; never the real data folder, governor
  folder, board or machine file. No test sleeps or reads the wall clock. Never set `TMPDIR`; nothing in `/tmp` or
  `/dev/shm` by name.
- Run `uv run xarch where <path>` before creating a file; follow the `fix:` line of `xarch check --strict`; a fix
  outside this card's files means stop and say so. Do not touch `architecture/`, `tests/architecture/`, `ruff.toml`.
- Never run `unlit` against the real store; never start, pause, resume, cancel or reset a run; never touch the board.
- No at sign before a name in a comment, commit message or test text.
- No existing test is edited. An existing test that fails means a claim reached the line without a place: stop and
  report it, do not adapt the test.
- Commits on the card branch carry the `Plan-Hash` trailer: the value the docs commit of this plan carries (each
  commit step below reads it with `git log`).
- Line length is 140 (`ruff.toml`).

## Review Focus

1. **A `busy` ask** (the gate lock held elsewhere) that names a place: `decide` never ran, so `seen` is empty; the
   answer must be `SlotWithheld(limit, -1, "busy", changes, cmd.place)` (`NEW_PLACE` stays `NEW_PLACE`), never an
   `IndexError`. Pinned by `test_a_busy_ask_keeps_the_place_it_named` (Task 1).
2. **A claim with no place after the same process saw a line fault**: it must answer exactly today's
   `SlotWithheld(1, 1, "limit")`, with no `"; line fault: "` suffix. Pinned inside
   `test_a_line_that_cannot_be_read_decides_as_without_a_line_and_says_so` (Task 2).
3. **A place number this process never gave** (a stale or made-up number, for example 7): it is taken as a new
   place and the answer names the new number (`1`), not 7. Pinned by the table row
   `a place this process never gave is answered with a new one` (Task 1).
4. **A project ceiling with someone ahead in line**: the reason is `"project ceiling"`, not `"line"` (the line is
   checked last). Pinned by the table row `the project ceiling is named before the line` (Task 1).
5. **The slots raising on a claim that named a place it already held**: that place must be kept (the caller still
   names it), so the next newcomer still stands behind it. Pinned by
   `test_a_claim_that_fails_keeps_the_place_it_named` (Task 2).

## Files

- Modify `unlit/modules/resources/contract/commands.py`: `ClaimSlot.place` and its docstring.
- Modify `unlit/modules/resources/contract/results.py`: `SlotWithheld.place` and its docstring.
- Modify `unlit/modules/resources/application/services/governor_service.py`: the `line` parameter, `_take`,
  `_in_process`, the `claim` docstring.
- Modify `unlit/bootstrap/app.py`: import `LineService`; in `_resources` build `LineService(ports.line)` and pass it
  by keyword.
- Create `tests/modules/resources/application/test_claim_slot_line.py`: the table and the single tests.

Facts the steps rely on (read before writing them):

- `FlockSlotFiles.claim` (`unlit/modules/resources/adapters/flock_slot_files.py`) calls `decide(running)` exactly once
  unless it answers `(None, None)` (gate lock held elsewhere); each `FlockSlotFiles` numbers its holds from 1
  (`self._last`), never reusing a number. So each app built by `controller(governed=True)` answers `SlotGranted(1)`
  for its first grant, `SlotGranted(2)` for its second.
- `LineService` (`unlit/modules/resources/application/services/line_service.py`) numbers the places of its process
  from 1; `standing(kind, None)` and `refused(kind, None, reason)` touch no file; `standing` for `NEW_PLACE` or a
  number not held counts every live ticket; `refused` for `NEW_PLACE` or a number not held gives a new place;
  `leave(None)` and `leave(NEW_PLACE)` answer `False` and touch nothing. No method raises.
- `FlockSlotLine` creates `<data>/governor/line/<kind>/` only in `take`; a missing folder counts 0 ahead; a
  `governor/line` that is a plain file makes every call raise `SlotLineUnavailable`, which `LineService` records as
  the fault of the class.
- `tests/modules/resources/application/conftest.py` gives every test an empty sandbox; `controller(governed=True)`
  of `wired.py` builds a new app each call, all on the one sandbox, so several calls stand for several processes on
  one machine.
- `tests/modules/resources/application/test_claim_slot.py` already has `gate_lock_held_elsewhere()`, a context
  manager that holds `governor/slots/gate/gate.lock` through a descriptor of the test's own; the new file imports it.

---

### Task 1: A claim names its place and waits its turn

**Files:**
- Modify: `unlit/modules/resources/contract/commands.py:16-22`
- Modify: `unlit/modules/resources/contract/results.py:68-76`
- Modify: `unlit/modules/resources/application/services/governor_service.py:1-15` (imports), `:33-43` (`__init__`),
  `:43-60` (`claim` docstring), `:122-145` (`_take`, `_in_process`)
- Modify: `unlit/bootstrap/app.py:109-111` (imports), `:356-374` (`_resources`)
- Test: `tests/modules/resources/application/test_claim_slot_line.py` (new)

**Interfaces:**
- Consumes: `LineService(line: SlotLine)` with `standing(kind, place) -> tuple[int, int]`,
  `refused(kind, place, reason: str) -> int | None`, `leave(place) -> bool`, `fault(kind) -> str | None`;
  `slot_verdict(*, running, limit, short, held, ceiling, ahead=0, passes=0) -> str | None`; `NEW_PLACE = 0` from
  `unlit.modules.resources.contract`; `ResourcesPorts.line`.
- Produces: `ClaimSlot(kind, ceiling=None, place=None)`;
  `SlotWithheld(limit, running, reason, changes=(), place=None)`;
  `GovernorService(machine, slots, sampler, clock, governed: bool, line: LineService)`; the test helpers
  `gate(place=None, ceiling=None) -> ClaimSlot`, `a_waits() -> Apps`, the constants `GOVERNOR`, `LINE` and the alias
  `Apps = dict[str, ResourcesController]` in the new test file, used by Task 2.

- [ ] **Step 1: Check the tier of the new file**

Run: `uv run xarch where tests/modules/resources/application/test_claim_slot_line.py`
Expected: `kind: test, integration tier`, `mirrors: application/controller.py in module 'resources'`, test code
`from tests/modules/resources/ only`, fakes `may import tests/fakes/`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/resources/application/test_claim_slot_line.py` with exactly:

```python
"""Use case: claim a slot of a class before a step starts, standing in the slot line of its class."""
import pytest

from tests.fakes.edges import DATA
from tests.modules.resources.application.host_files import fixed, write_config
from tests.modules.resources.application.test_claim_slot import gate_lock_held_elsewhere
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
from unlit.modules.resources.contract import NEW_PLACE, ClaimSlot, ReleaseSlot, SlotGranted, SlotReleased, SlotWithheld

GOVERNOR = DATA / "unlit" / "governor"
"""The governor's folder under the data folder of `wired_app()`."""

LINE = GOVERNOR / "line"
"""The folder of the slot line."""

Apps = dict[str, ResourcesController]
"""The resources controllers of a test by name, each of its own app: one process each, on one machine."""


def gate(place: int | None = None, ceiling: int | None = None) -> ClaimSlot:
    """A claim of a `gate` slot naming `place`, under the project ceiling `ceiling`."""
    return ClaimSlot("gate", ceiling, place)


def x_holds() -> Apps:
    """X holds the one `gate` slot; A has asked nothing yet."""
    x = controller(governed=True)
    assert x.claim(gate()) == SlotGranted(1)
    return {"X": x, "A": controller(governed=True)}


def a_waits() -> Apps:
    """X holds the one `gate` slot; A asked for a new place and was refused for the limit with its place 1."""
    apps = x_holds()
    assert apps["A"].claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    return apps


def a_waits_and_x_releases() -> Apps:
    """A waits with its place 1 and X gave its slot back, so the slot is free; B has asked nothing yet."""
    apps = a_waits()
    assert apps["X"].release(ReleaseSlot(1)) == SlotReleased()
    return {**apps, "B": controller(governed=True)}


def a_and_b_wait_and_x_releases() -> Apps:
    """A, then B, asked for a new place while X held the one `gate` slot, each refused for the limit with its place 1;
    then X gave the slot back."""
    apps = a_waits()
    b = controller(governed=True)
    assert b.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    assert apps["X"].release(ReleaseSlot(1)) == SlotReleased()
    return {**apps, "B": b}


def a_took_the_slot_and_gave_it_back() -> Apps:
    """A and B waited behind X; X gave the slot back, A took it with its place 1 and gave it back."""
    apps = a_and_b_wait_and_x_releases()
    assert apps["A"].claim(gate(1)) == SlotGranted(1)
    assert apps["A"].release(ReleaseSlot(1)) == SlotReleased()
    return apps


def two_slots_freed_with_a_and_b_waiting() -> Apps:
    """X held both `gate` slots of a limit of 2 while A, then B, asked for a new place, each refused for the limit
    with its place 1; then X gave both slots back."""
    x = controller(governed=True)
    assert (x.claim(gate()), x.claim(gate())) == (SlotGranted(1), SlotGranted(2))
    apps = {"X": x, "A": controller(governed=True), "B": controller(governed=True)}
    for name in ("A", "B"):
        assert apps[name].claim(gate(NEW_PLACE)) == SlotWithheld(2, 2, "limit", (), 1)
    assert (x.release(ReleaseSlot(1)), x.release(ReleaseSlot(2))) == (SlotReleased(), SlotReleased())
    return apps


def b_refused_twice_for_the_line() -> Apps:
    """A and B waited behind X, X gave the slot back, and B asked twice with its place 1, refused for the line."""
    apps = a_and_b_wait_and_x_releases()
    for _ in range(2):
        assert apps["B"].claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    return apps


def b_refused_for_the_line_the_limit_and_the_line() -> Apps:
    """A and B waited behind X, X gave the slot back; B was refused for the line, X took a slot again and B was
    refused for the limit, X gave it back and B was refused for the line."""
    apps = a_and_b_wait_and_x_releases()
    x, b = apps["X"], apps["B"]
    assert b.claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    assert x.claim(gate()) == SlotGranted(2)
    assert b.claim(gate(1)) == SlotWithheld(1, 1, "limit", (), 1)
    assert x.release(ReleaseSlot(2)) == SlotReleased()
    assert b.claim(gate(1)) == SlotWithheld(1, 0, "line", (), 1)
    return apps


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"config": fixed(2, 1), "seed": x_holds}, ("A", gate(NEW_PLACE)), SlotWithheld(1, 1, "limit", (), 1),
                 id="a first refused ask takes a place"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits}, ("A", gate(1)), SlotWithheld(1, 1, "limit", (), 1),
                 id="the place is kept from ask to ask"),
    pytest.param({"config": fixed(2, 1), "seed": x_holds}, ("A", gate(7)), SlotWithheld(1, 1, "limit", (), 1),
                 id="a place this process never gave is answered with a new one"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(NEW_PLACE)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a newcomer with a slot free stands behind the one who waits"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("A", gate(1)), SlotGranted(1),
                 id="the first in line takes the freed slot"),
    pytest.param({"config": fixed(2, 1), "seed": a_took_the_slot_and_gave_it_back}, ("B", gate(1)), SlotGranted(1),
                 id="a grant gives the place up and the next is first"),
    pytest.param({"config": fixed(2, 2), "seed": two_slots_freed_with_a_and_b_waiting}, ("B", gate(1)),
                 SlotWithheld(2, 0, "line", (), 1),
                 id="with two slots free the second in line still waits for the first"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_twice_for_the_line}, ("B", gate(1)), SlotGranted(1),
                 id="the one ahead never asks again and the third ask is granted"),
    pytest.param({"config": fixed(2, 1), "seed": b_refused_for_the_line_the_limit_and_the_line}, ("B", gate(1)),
                 SlotWithheld(1, 0, "line", (), 1),
                 id="a limit refusal between two line refusals starts the count again"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate()), SlotGranted(1),
                 id="an ask that names no place is not held back by the line"),
    pytest.param({"config": fixed(2, 1), "seed": a_waits_and_x_releases}, ("B", gate(NEW_PLACE, ceiling=0)),
                 SlotWithheld(1, 0, "project ceiling", (), 1),
                 id="the project ceiling is named before the line"),
])
def test_claim_slot_in_line(given, when, then):
    write_config(given["config"])
    apps = given["seed"]()
    who, claim = when

    claimed = apps[who].claim(claim)

    assert claimed == then


def test_an_ask_that_names_no_place_makes_no_line_folder():
    write_config(fixed(2, 1))
    apps = x_holds()

    withheld = apps["A"].claim(gate())

    assert (withheld, withheld.place) == (SlotWithheld(1, 1, "limit"), None)
    assert not LINE.exists()


def test_the_governor_off_makes_no_line_folder_for_a_named_place():
    claimed = controller(governed=False).claim(gate(NEW_PLACE))

    assert claimed == SlotGranted(0)
    assert not LINE.exists()


def test_a_busy_ask_keeps_the_place_it_named():
    write_config(fixed(2, 1))
    apps = a_waits()

    with gate_lock_held_elsewhere():
        named, new = apps["A"].claim(gate(1)), apps["A"].claim(gate(NEW_PLACE))

    assert (named, new) == (SlotWithheld(1, -1, "busy", (), 1), SlotWithheld(1, -1, "busy", (), NEW_PLACE))
```

Why each row's `then` holds (keep for the reviewer, not in the file): the patience row has 1 place ahead, so
`min(2 * 1, 12) = 2` line refusals, then the third ask ignores the line; the `limit` row counts line (1), limit (0),
line (1), and 1 < 2 refuses the next ask for the line again. X's `gate()` asks name no place, so X is never held back
by the line, which is why X's second grant in `b_refused_for_the_line_the_limit_and_the_line` is `SlotGranted(2)`.

- [ ] **Step 3: Run the new tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot_line.py`
Expected: FAIL; every test errors with `TypeError: ClaimSlot.__init__() takes from 2 to 3 positional arguments but 4
were given` (from `gate`), or the module fails to collect for the same reason, because `ClaimSlot` has no `place`.

- [ ] **Step 4: Add `ClaimSlot.place`**

In `unlit/modules/resources/contract/commands.py` replace the class `ClaimSlot` with:

```python
@dataclass(frozen=True)
class ClaimSlot:
    """Ask for a slot of the class `kind` for one step; `ceiling` is the most slots of the class this process may hold
    at once, `None` for no such ceiling. `place` is the ask's place in the line of its class: `None` for none (the
    claim is decided without the line), `NEW_PLACE` for a place to be given when the claim is refused, or the place an
    earlier `SlotWithheld` of this process answered."""

    kind: SlotKind
    ceiling: int | None = None
    place: int | None = None
```

- [ ] **Step 5: Add `SlotWithheld.place`**

In `unlit/modules/resources/contract/results.py` replace the class `SlotWithheld` with:

```python
@dataclass(frozen=True)
class SlotWithheld:
    """The step must not start now and may ask again later: `running` steps of the class run against its `limit`
    (`-1` when they could not be counted), for `reason`: `"busy"`, `"limit"`, `"memory"`, `"project ceiling"` or
    `"line"`, ending in `"; line fault: <error>"` when the claim named a place and the line of its class has a fault.
    `changes` are the limit changes seen by this claim. `place` is the place to name at the next ask: the place the
    line gave or kept, the claim's own `place` unchanged on `"busy"`, `None` when the claim named none or the line
    gave it up."""

    limit: int
    running: int
    reason: str
    changes: tuple[LimitChanged, ...] = ()
    place: int | None = None
```

- [ ] **Step 6: Give `GovernorService` the line**

In `unlit/modules/resources/application/services/governor_service.py`:

(a) Below the import line `from unlit.modules.resources.application.ports.slot_files import SlotFiles` add, so the
services imports read in this order:

```python
from unlit.modules.resources.application.ports.slot_files import SlotFiles
from unlit.modules.resources.application.services.line_service import LineService
from unlit.modules.resources.application.services.machine_service import MachineService
from unlit.modules.resources.application.services.sampler_service import SamplerService
```

(b) Replace the `__init__` signature and its first lines

```python
    def __init__(self, machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool) -> None:
        self._machine = machine
        self._slots = slots
        self._sampler = sampler
        self._clock = clock
        self._governed = governed
```

with

```python
    def __init__(
        self, machine: MachineService, slots: SlotFiles, sampler: SamplerService, clock: Clock, governed: bool,
        line: LineService,
    ) -> None:
        self._machine = machine
        self._slots = slots
        self._sampler = sampler
        self._clock = clock
        self._governed = governed
        self._line = line
```

(the remaining lines of `__init__`, from `self._lock = threading.Lock()` on, stay as they are).

(c) Replace the whole method `_take` (from `def _take` up to, not including, `def _in_process`) with:

```python
    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        seen: list[tuple[str, int | None]] = []

        def decide(running: int) -> bool:
            ahead, passes = self._line.standing(cmd.kind, cmd.place)
            reason = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind),
                                  ceiling=cmd.ceiling, ahead=ahead, passes=passes)
            if reason is not None:
                seen.append((reason, self._line.refused(cmd.kind, cmd.place, reason)))
            return reason is None

        hold, running = self._slots.claim(cmd.kind, limit, decide)
        if hold is not None:
            self._line.leave(cmd.place)
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes, cmd.place)
        reason, place = seen[0]
        return SlotWithheld(limit, running, reason, changes, place)
```

(d) Replace the whole method `_in_process` with:

```python
    def _in_process(self, cmd: ClaimSlot, top: int, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        hold: int | None = None
        with self._lock:
            count = sum(1 for kind in self._local.values() if kind == cmd.kind)
            if count < top and (cmd.ceiling is None or count < cmd.ceiling):
                hold = self._next_local
                self._next_local -= 1
                self._local[hold] = cmd.kind
        if hold is not None:
            self._line.leave(cmd.place)
            return SlotGranted(hold, changes)
        return SlotWithheld(top, count, "limit" if count >= top else "project ceiling", changes, cmd.place)
```

(e) Replace the docstring of `claim` (the whole `"""..."""` block from `` """`SlotGranted(0)` when the governor is
off`` to `the slots cannot be locked."""`) with:

```python
        """`SlotGranted(0)` when the governor is off, reading and locking nothing and touching no file of the line.
        Otherwise raises the `MachineConfigError` of `machine.config()` before any file is touched. The limit is the
        class's ceiling in `fixed` mode; in `adaptive` mode the machine is first sampled (`SamplerService.refresh`) and
        the limit is `read_limits` of the ring at the clock's now, or the ceiling when no sample counts and the load
        cannot be read. `cmd.place` is the claim's place in the line of its class: `None` for none (the line is neither
        read nor written), `NEW_PLACE` for a place to be given when the claim is refused, or a place an earlier
        `SlotWithheld` of this service answered (a number this service does not hold is taken as `NEW_PLACE`). A slot
        is kept when, under the class's gate lock, fewer slots than the limit are held machine-wide, the admission
        check passes (none held, or the newest counted sample's available memory unknown or at least `reserve(facts)`
        plus the class's cost), this process holds fewer than `cmd.ceiling` (any number for `None`) and the line lets
        the claim pass: `SlotGranted(hold)`, the place given up once the slot is held. The line holds a claim back
        while live places of its class stand ahead of its place, for at most `min(LINE_PATIENCE * ahead,
        LINE_PATIENCE_MAX)` asks in a row; the count starts again from 0 when the claim is refused for another reason
        or when the number ahead falls. Else `SlotWithheld(limit, running, reason, changes, place)`, the reason the
        first that holds of `"busy"` (the gate lock held elsewhere; `running` -1), `"limit"`, `"memory"`, `"project
        ceiling"`, `"line"`, and `place` the place to name at the next ask: the place the line gave or kept,
        `cmd.place` unchanged on `"busy"`, `None` when the claim named none or the line gave it up. A limit below the
        steps running withholds new claims only. In `adaptive` mode `changes` hold, in the ring's order, each change of
        the replay with a `seq` above the highest this service reported (from the start again when the ring's highest
        `seq` is below it), then, once per service, a `"no load reading"` change to the ceiling; `fixed` gives none.
        When a lock of the slots or the ring cannot be taken in `adaptive` mode the claim is decided in this process,
        without the line and raising nothing: granted with a negative hold, the place given up, while this service's
        in-process holds of the class are fewer than its ceiling and than `cmd.ceiling`, else `SlotWithheld(ceiling,
        in-process holds, "limit" | "project ceiling", place=cmd.place)`; the first such claim of this service carries
        one `"locks unavailable: <error>"` change to the ceiling. In `fixed` mode `SlotLocksUnavailable` is raised when
        the slots cannot be locked."""
```

- [ ] **Step 7: Wire the line in `_resources`**

In `unlit/bootstrap/app.py`:

(a) Below `from unlit.modules.resources.application.services.governor_service import GovernorService` add:

```python
from unlit.modules.resources.application.services.line_service import LineService
```

(b) In `_resources`, replace

```python
    governor_service = GovernorService(machine_service, ports.slots, sampler, clock, governed=settings.resources)
```

with

```python
    line_service = LineService(ports.line)
    governor_service = GovernorService(
        machine_service, ports.slots, sampler, clock, governed=settings.resources, line=line_service
    )
```

`governed=` and `line=` stay keywords (Review: a positional `line` must never shift `governed`).

- [ ] **Step 8: Run the new tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot_line.py`
Expected: PASS, 14 passed (11 rows and 3 single tests).

- [ ] **Step 9: Run the existing claim tests unchanged**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_claim_slot_adaptive.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py`
Expected: PASS, no failure. A failure means a claim reached the line without a place: stop and report it; do not
edit the test.

- [ ] **Step 10: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` from ruff and no violation from `xarch`. Follow any `fix:` line only inside the five
files of this card; a fix elsewhere means stop and say so.

- [ ] **Step 11: Commit**

```bash
HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/1-7-resources-a-claim-20261df6.md)
git add unlit/modules/resources/contract/commands.py unlit/modules/resources/contract/results.py \
  unlit/modules/resources/application/services/governor_service.py unlit/bootstrap/app.py \
  tests/modules/resources/application/test_claim_slot_line.py
git commit -m "feat(resources): a claim that names a place waits its turn in the slot line" \
  --trailer "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" --trailer "Plan-Hash: $HASH"
```

Check `echo "$HASH"` prints a short hex value before committing; if it is empty, the docs commit is missing: stop
and say so.

---

### Task 2: A broken line never fails a claim, and a failed claim leaves no place behind

**Files:**
- Modify: `unlit/modules/resources/application/services/governor_service.py` (`_take`, the end of the `claim`
  docstring)
- Test: `tests/modules/resources/application/test_claim_slot_line.py` (imports and three tests appended)

**Interfaces:**
- Consumes: from Task 1 the test helpers `gate(place=None, ceiling=None) -> ClaimSlot`, `GOVERNOR`, `LINE`,
  `controller`; `GovernorService._line: LineService` with `fault(kind) -> str | None` and `leave(place) -> bool`;
  `App.ports.resources.slots` (the real `FlockSlotFiles` of that app), `wired(governed=True) -> App` of
  `tests/modules/resources/application/wired.py`.
- Produces: the final `_take` of spec 3.2; nothing later tasks use.

- [ ] **Step 1: Extend the imports of the test file**

In `tests/modules/resources/application/test_claim_slot_line.py` replace

```python
from tests.modules.resources.application.wired import controller
from unlit.modules.resources.application.controller import ResourcesController
```

with

```python
from tests.modules.resources.application.wired import controller, wired
from unlit.bootstrap.app import App
from unlit.modules.resources.application.controller import ResourcesController
```

- [ ] **Step 2: Write the failing tests**

Append to the end of `tests/modules/resources/application/test_claim_slot_line.py`:

```python
class SlotsBroke(Exception):
    """An error of the test's own, raised by the slots after they decided a claim."""


def slots_that_break_after_deciding(app: App, monkeypatch: pytest.MonkeyPatch) -> SlotsBroke:
    """Make the slots port of `app` decide each claim as it does and then raise the error answered."""
    broken = SlotsBroke("the slots broke after deciding")
    slots = app.ports.resources.slots
    claim = slots.claim

    def decided_then_broke(kind, span, decide):
        claim(kind, span, decide)
        raise broken

    monkeypatch.setattr(slots, "claim", decided_then_broke)
    return broken


def test_a_line_that_cannot_be_read_decides_as_without_a_line_and_says_so():
    write_config(fixed(2, 1))
    GOVERNOR.mkdir(parents=True)
    LINE.write_text("not a folder", encoding="utf-8")
    x, a = controller(governed=True), controller(governed=True)
    assert x.claim(gate(NEW_PLACE)) == SlotGranted(1)

    withheld = a.claim(gate(NEW_PLACE))
    unnamed = a.claim(gate())
    assert x.release(ReleaseSlot(1)) == SlotReleased()
    granted = a.claim(gate(withheld.place))

    assert isinstance(withheld, SlotWithheld)
    assert (withheld.limit, withheld.running, withheld.place) == (1, 1, 1)
    assert withheld.reason.startswith("limit; line fault: ")
    assert unnamed == SlotWithheld(1, 1, "limit")
    assert granted == SlotGranted(1)


def test_a_claim_that_fails_after_its_refusal_leaves_no_place_behind(monkeypatch):
    write_config(fixed(2, 1))
    x, a = wired(governed=True), wired(governed=True)
    assert x.resources.claim(gate()) == SlotGranted(1)
    broken = slots_that_break_after_deciding(a, monkeypatch)

    with pytest.raises(SlotsBroke) as raised:
        a.resources.claim(gate(NEW_PLACE))
    assert x.resources.release(ReleaseSlot(1)) == SlotReleased()
    after = controller(governed=True).claim(gate(NEW_PLACE))

    assert raised.value is broken
    assert after == SlotGranted(1)
```

Why: in the first test every call of the line raises `SlotLineUnavailable` (its folder is a file), so `standing`
answers `(0, 0)` and records the fault, `refused` gives place 1 without a ticket; only the suffix is missing before
Step 4. In the second, before Step 4, A's place 1 keeps its ticket after the raise, so the newcomer is answered
`SlotWithheld(1, 0, "line", (), 1)` instead of `SlotGranted(1)`.

- [ ] **Step 3: Run the new tests to verify they fail**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot_line.py -k "cannot_be_read or leaves_no_place"`
Expected: FAIL, 2 failed: the first on `assert withheld.reason.startswith("limit; line fault: ")` (the reason is
`'limit'`), the second on `assert after == SlotGranted(1)` (got `SlotWithheld(limit=1, running=0, reason='line', ...)`).

- [ ] **Step 4: Write the final `_take`**

In `unlit/modules/resources/application/services/governor_service.py` replace the whole method `_take` (from
`def _take` up to, not including, `def _in_process`) with the card's code:

```python
    def _take(self, cmd: ClaimSlot, limit: int, short: bool, changes: tuple[LimitChanged, ...]) -> SlotGranted | SlotWithheld:
        seen: list[tuple[str, int | None]] = []

        def decide(running: int) -> bool:
            ahead, passes = self._line.standing(cmd.kind, cmd.place)
            reason = slot_verdict(running=running, limit=limit, short=short, held=self._slots.held(cmd.kind),
                                  ceiling=cmd.ceiling, ahead=ahead, passes=passes)
            if reason is not None:
                seen.append((reason, self._line.refused(cmd.kind, cmd.place, reason)))
            return reason is None

        try:
            hold, running = self._slots.claim(cmd.kind, limit, decide)
        except BaseException:
            for _, place in seen:
                if place != cmd.place:
                    self._line.leave(place)
            raise
        if hold is not None:
            self._line.leave(cmd.place)
            return SlotGranted(hold, changes)
        if running is None:
            return SlotWithheld(limit, UNCOUNTED, "busy", changes, cmd.place)
        reason, place = seen[0]
        fault = None if cmd.place is None else self._line.fault(cmd.kind)
        return SlotWithheld(limit, running, reason if fault is None else f"{reason}; line fault: {fault}", changes, place)
```

- [ ] **Step 5: State the fault in the `claim` docstring**

In the docstring of `claim`, replace its last two lines

```python
        one `"locks unavailable: <error>"` change to the ceiling. In `fixed` mode `SlotLocksUnavailable` is raised when
        the slots cannot be locked."""
```

with

```python
        one `"locks unavailable: <error>"` change to the ceiling. In `fixed` mode `SlotLocksUnavailable` is raised when
        the slots cannot be locked. No error of the line is raised: a line that cannot be used decides the claim as
        without it, and the reason of a withheld claim that names a place, while the line of its class has a fault,
        ends in `"; line fault: <error>"` (the line counts the plain reason). When the slots raise after the line gave
        the claim a new place, that place is given up, `cmd.place` is kept, and the error propagates."""
```

- [ ] **Step 6: Run the new tests to verify they pass**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot_line.py`
Expected: PASS, 16 passed.

- [ ] **Step 7: Pin that a failed claim keeps the place it named**

Append to the end of `tests/modules/resources/application/test_claim_slot_line.py`:

```python
def test_a_claim_that_fails_keeps_the_place_it_named(monkeypatch):
    write_config(fixed(2, 1))
    x, a = wired(governed=True), wired(governed=True)
    assert x.resources.claim(gate()) == SlotGranted(1)
    assert a.resources.claim(gate(NEW_PLACE)) == SlotWithheld(1, 1, "limit", (), 1)
    slots_that_break_after_deciding(a, monkeypatch)

    with pytest.raises(SlotsBroke):
        a.resources.claim(gate(1))
    assert x.resources.release(ReleaseSlot(1)) == SlotReleased()
    after = controller(governed=True).claim(gate(NEW_PLACE))

    assert after == SlotWithheld(1, 0, "line", (), 1)
```

This test passes with Step 4's code: it guards against an `except` that leaves `cmd.place` too (that one would let
the newcomer through with `SlotGranted(1)`). To see it guard, change `if place != cmd.place:` to `if True:` for one
run, watch it fail, and change it back.

- [ ] **Step 8: Run every test of the card**

Run: `timeout 600 uv run pytest -q tests/modules/resources/application/test_claim_slot_line.py tests/modules/resources/application/test_claim_slot.py tests/modules/resources/application/test_claim_slot_adaptive.py tests/modules/resources/application/test_release_slot.py tests/modules/resources/application/test_show_resources.py`
Expected: PASS, no failure (17 in the new file).

- [ ] **Step 9: Lint and architecture**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: ruff `All checks passed!`, no `xarch` violation.

- [ ] **Step 10: Commit**

```bash
HASH=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/1-7-resources-a-claim-20261df6.md)
git add unlit/modules/resources/application/services/governor_service.py \
  tests/modules/resources/application/test_claim_slot_line.py
git commit -m "feat(resources): a broken line never fails a claim and a failed claim leaves no new place" \
  --trailer "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" --trailer "Plan-Hash: $HASH"
```

- [ ] **Step 11: Check the size of the card**

Run: `git diff -M --numstat HEAD~2 -- unlit tests`
Expected: the added plus deleted lines of the five files sum to at most about 300. Past 350: stop and name the split
given in Global Constraints.

---

## Self-review against the spec

- 3.1 contract: Task 1 Steps 4-5 (fields last, defaults `None`, docstrings).
- 3.2 items 1-9: Task 1 table, `test_an_ask_that_names_no_place_makes_no_line_folder`,
  `test_a_busy_ask_keeps_the_place_it_named`; items 10-12: Task 2; item 13: `_take` lets `SlotLocksUnavailable` of
  the slots through unchanged (the `except` re-raises), and `LineService` never raises.
- 3.3 `_in_process`: Task 1 Step 6(d), untested by design (card 1.9).
- 3.4 governor off: `test_the_governor_off_makes_no_line_folder_for_a_named_place`.
- 3.5 docstring: Task 1 Step 6(e), Task 2 Step 5.
- 3.6 wiring: Task 1 Step 7, by keyword.
- 4 error paths: broken folder (Task 2 test 1), slots raising (Task 2 tests 2 and 3), `busy` (Task 1), broken machine
  file and `SlotLocksUnavailable` (existing `test_claim_slot.py`, unchanged).
- 5.1: all nine rows, with the spec's ids, plus two Review Focus rows; 5.2: the four single tests, plus the busy and
  keep-place pins; 5.3: Task 1 Step 9 and Task 2 Step 8 run the existing files unedited.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text fcdfdb23 -->
