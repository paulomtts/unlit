# 1.7 resources: a claim that names a place waits its turn

Card `20261df6`, plan card 7 of milestone "slot line" (`ca745332`). Estimated 195 counted lines.

Parent documents (on the local branch `docs/slot-line-spec`, not in this worktree):

- design: `docs/superpowers/specs/2026-12-29-slot-line-design.md`, cited below as "design" with its line numbers;
- plan: `docs/superpowers/plans/2026-12-29-slot-line.md`, cited as "plan"; card 7 is plan lines 297-339, the rules of
  every card plan lines 17-39.

Where the card and those documents differ, the card is right.

## 1. Goal

A slot claim can name its place in the slot line. In `fixed` mode the governor decides every claim with the line:
somebody ahead of the claim means the reason `line`, until the claim's patience runs out. A refused claim answers the
place to name at its next ask. A fault of the line never fails a claim; the governor decides as without a line and
shows the fault at the end of the reason.

Nothing calls the new field yet (cards 2.1 and 2.2 make the step's wait name a place). So after this card every claim
of the code base names no place and is decided exactly as today (design L8, line 34; design 4.8, lines 369-370).

## 2. What is already in place (not built by this card)

- `LineService` in `unlit/modules/resources/application/services/line_service.py` (card 1.5): `standing(kind, place)
  -> (ahead, passes)`, `refused(kind, place, reason) -> int | None`, `leave(place) -> bool`, `fault(kind) -> str |
  None`. None of them raises (design 4.4, lines 227-253).
- `slot_verdict(..., ahead, passes)` in `logic/slot_grant.py` answers `"line"` last, after `limit`, `memory` and
  `project ceiling`, while `passes < min(LINE_PATIENCE * ahead, LINE_PATIENCE_MAX)` (`LINE_PATIENCE = 2`,
  `LINE_PATIENCE_MAX = 12`; design D2, line 53; D3, line 63; D4, lines 67-71).
- `NEW_PLACE = 0` in `contract/commands.py`, exported by `contract/__init__.py`.
- `ResourcesPorts.line: SlotLine` and `FlockSlotLine(settings.data_dir / "governor" / "line", FlockFiles())` built in
  `_resources` of `unlit/bootstrap/app.py`.

## 3. Observable behavior

### 3.1 The contract (design 4.6, lines 305-336)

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

### 3.2 The governor, `fixed` mode (design 4.5, lines 261-301)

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

### 3.3 The governor in process (design 4.5, lines 297-298; L10, line 36; scenario 16)

`_in_process` (reached in `adaptive` mode when the slot locks cannot be taken) decides as today and does not ask the
line. A grant calls `self._line.leave(cmd.place)` (a place held from before is given up). A refusal answers
`SlotWithheld(top, count, "limit" | "project ceiling", changes, place=cmd.place)`, with no suffix. No test of this
card covers it: `adaptive` mode is card 1.9.

### 3.4 The governor off (L10; scenario 27)

With `governed=False`, `claim` answers `SlotGranted(0)` before the line is touched; a claim naming a place makes no
folder `governor/line`.

### 3.5 The `claim` docstring

The docstring of `GovernorService.claim` is extended to state: what `cmd.place` names (`None`, `NEW_PLACE`, a place
answered before); that `SlotWithheld.place` is the place to name next (`NEW_PLACE` kept on `busy`, `None` when none
was named or the line gave it up); the reason `"line"`, checked after the other three; the patience (`LINE_PATIENCE`
asks per place ahead, at most `LINE_PATIENCE_MAX`, counted again from 0 on another reason or when the line moves);
that a grant gives the place up; the suffix `"; line fault: <error>"` for a claim naming a place; that the in-process
decision ignores the line; that no error of the line is raised.

### 3.6 Wiring (design 4.8, lines 365-367)

In `_resources` of `unlit/bootstrap/app.py` one `LineService(ports.line)` is built and passed to `GovernorService` as
`line`. Find `_resources` and the services imports by name: the file was changed after the design was written.
Handing the same `LineService` to the controller is card 1.8, not this card.

## 4. Error paths

| Condition | Answer |
|---|---|
| `governor/line` is a file, or a ticket cannot be opened | Decided as without a line; withheld with `"<reason>; line fault: <error>"` when a place was named; no exception |
| A ticket cannot be made | The place has no ticket, still counted; the suffix shows the fault (from `LineService`, card 1.5) |
| `self._slots.claim` raises after `decide` gave a new place | The new place is left; the error propagates |
| Slots cannot be locked, `fixed` mode | `SlotLocksUnavailable`, as today |
| Gate lock held elsewhere | `busy`, `running` -1, `place=cmd.place` |
| Broken machine file | `MachineConfigError`, as today, before any file of the line is touched |

## 5. Tests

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

### 5.1 Table `test_claim_slot_in_line`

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

### 5.2 Single tests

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

### 5.3 Existing tests

No existing test is edited. Every existing claim test must keep its answers: `test_claim_slot.py`,
`test_claim_slot_adaptive.py`, `test_release_slot.py`, `test_show_resources.py`, and the `workflow` tests. An
existing test that fails means a claim reached the line without a place: stop and report it, do not adapt the test
(card, "Stop, and say so, if").

## 6. Out of scope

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

## 7. Constraints (for the plan's Global Constraints)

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

## 8. Likely failure modes to watch in review

1. Indexing `seen[0]` when `running is None` (`busy`): `decide` was not called and `seen` is empty; the `busy` branch
   must come first.
2. Leaving `cmd.place` in the `except`: the caller still names it; only places that differ from `cmd.place` are left.
3. Leaving the place before the slot is held: a grant must call `leave` only after `claim` answered a hold.
4. A suffix on a claim that names no place, which would change existing answers if the line had a stale fault.
5. Passing the line into `GovernorService` positionally in a way that shifts `governed`: keep `governed=` and add
   `line=` by keyword in `_resources`.
