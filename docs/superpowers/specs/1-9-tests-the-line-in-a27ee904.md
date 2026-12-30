# 1.9 tests: the line in adaptive mode — spec

Card `a27ee904` (plan card 9). Parent design: `docs/superpowers/specs/2026-12-29-slot-line-design.md` on the branch
`docs/slot-line-spec` (cited below as "design"). Requirements carried: L1, L2, L3, L10, L14 (design §2, lines 27-40).

## 1. Goal

Prove, with three tests and no change of code, that the slot line behaves as the design says when it sits beside the
three things adaptive mode adds: the memory check, the machine-wide limit read from the ring, and the in-process
fallback when the slot locks cannot be taken.

Tests only. The only file changed is `tests/modules/resources/application/test_claim_slot_adaptive.py`: three test
functions added at its end and `NEW_PLACE` added to its existing import from `unlit.modules.resources.contract`.

## 2. Inherited constraints

- Reasons are checked in the order `limit`, `memory`, `project ceiling`, `line`; `line` comes last, so with memory
  short and nothing running only the first in line can start (design D2, lines 53-61; scenario 14, §5 line ~389).
- The line never grants; it only adds refusals (design D3, lines 63-65; L2, line 28).
- Patience: `min(2 x ahead, 12)` refusals for `line` in a row (design D4, lines 67-76). With one place ahead and
  `passes` 0, the answer is `line`.
- No error of the line reaches the step; the claim is decided as if there were no line, and a withheld claim that
  names a place shows `; line fault: <error>` (L3, line 29; L14, line 40; design §6 row "An unreadable line
  folder, a file in its place …").
- When the slot locks cannot be taken in `adaptive` mode the governor decides inside the process and ignores the
  line; a grant leaves a place held from before; a refusal answers `cmd.place` unchanged, with no suffix (L10,
  line 36; design §4.5, `_in_process` bullet, line 297; scenario 16).
- Card rules (they win over the plan and the design where they differ): no `#` comments in `tests/`; no edit of an
  existing test or helper; nothing added to `tests/fakes/`; no fake or stand-in for the line; no sleep, no wall clock
  (time moves only through `fakes.clock.advance(SAMPLE_SECONDS)`); temporary files only through the sandbox of
  `tests/fakes/edges.py`; no at sign before a name in test text.

## 3. Observable behavior to prove

Shared vocabulary (all already in the file): `governed()` gives `(fakes, resources)` with the `CALM` host on a
16 GiB, 4-core machine in `adaptive` mode; `SAMPLE_SECONDS` is the shortest gap between two samples; a further
controller on the same machine and clock is `wired_app(fakes, governed=True).resources` (another process, one place
numbering of its own). `LOW_MEMORY` leaves 2000 MiB free: above the reserve (1638 MiB) so it is not the `low memory`
that cuts limits, below the reserve plus a `gate`'s cost (1638 + 2048 = 3686 MiB) so memory is short for one more
step. A new controller's first claim carries `changes`; for those answers the tests assert fields (`limit`,
`running`, `reason`, `place`), never the whole object.

A local one-line helper for `gate` claims is allowed (for example `ClaimSlot("gate", ceiling, place)` built inline);
nothing is imported from `test_claim_slot_line.py`.

### 3.1 `test_low_memory_with_nothing_running_starts_the_first_in_line_only` (L1, L2, D2, scenario 14)

All claims are `gate` claims. Controller A is `governed()`; B and C are further controllers.

| # | Given / When | Then |
|---|---|---|
| 1 | A claims a `gate` slot (no place), then three times advances the clock by `SAMPLE_SECONDS` and claims again | first claim granted; the first two later asks withheld for `limit` with limit 1; the third granted (the calm minute raised the `gate` limit to 2). A holds two slots. |
| 2 | B, then C, claim `gate` with `NEW_PLACE` | each: `reason == "limit"`, `limit == 2`, `running == 2`, `place` not `None`. B is first in line, C second. The `limit == 2` is asserted: with limit 1 the rest of the test would pass without the line's rule. |
| 3 | write the `LOW_MEMORY` host files, advance the clock by `SAMPLE_SECONDS`, B asks once with its place (one sample is taken) | `reason == "limit"`, `limit == 2` (not cut to 1), place unchanged. |
| 4 | A releases both its holds; the clock is not moved | both `SlotReleased()`; no new sample. |
| 5 | C asks with its place | `reason == "line"`, `limit == 2`, `running == 0`. |
| 6 | B asks with its place | `SlotGranted` (the floor: memory short but nothing running). |
| 7 | C asks with its place | `reason == "memory"`, `limit == 2`, `running == 1`. |

Stop condition (card): if row 3 answers `limit == 1`, the sample reads as `low memory`. Then choose a free memory
between 1638 and 3686 MiB, as `test_low_memory_withholds_a_second_step_at_any_limit` does, define it in the test
(not by editing `LOW_MEMORY`), and say which value was chosen.

### 3.2 `test_a_line_that_cannot_be_read_keeps_the_machine_wide_limit` (L2, L3, L14)

| Given | When | Then |
|---|---|---|
| a regular file at `GOVERNOR / "line"` (parents made), `CALM` host | A (`governed()`) claims `agent` without a place; B (further controller) claims `ClaimSlot("agent", place=NEW_PLACE)` | A granted. No change in A's or B's answer has a reason starting `locks unavailable` (the slots still lock; the broken line is not a broken slot folder). B withheld with `limit == 1`, `running == 1` and a reason that starts `limit; line fault: `. |

### 3.3 `test_a_folder_that_cannot_be_locked_ignores_the_line_and_a_grant_leaves_the_place` (L10, scenario 16)

| # | Given / When | Then |
|---|---|---|
| 1 | A (`governed()`) claims `agent`; B claims `ClaimSlot("agent", place=NEW_PLACE)` | A granted; B withheld for `limit` with a place `p` not `None`. |
| 2 | the folder `SLOTS` is removed (with its contents) and a regular file is written at `SLOTS`, as `test_a_folder_that_cannot_be_locked_counts_in_this_process_and_says_so_once` does | — |
| 3 | B asks `ClaimSlot("agent", ceiling=0, place=p)` | `reason == "project ceiling"` exactly (no `; line fault` suffix), `place == p`, `running == 0`. Its changes carry one `locks unavailable: ` change. |
| 4 | B asks `ClaimSlot("agent", place=p)` | `SlotGranted` with a negative hold. |
| 5 | the file at `SLOTS` is removed; C (a third controller) claims `ClaimSlot("agent", place=NEW_PLACE)` | `SlotGranted` (not withheld for `line`): B's grant in row 4 left its place. |

## 4. Tests and their tier

All three are use-case tests in `tests/modules/resources/application/test_claim_slot_adaptive.py`: the real
`ResourcesController`, wired by `bootstrap/` through `wired_app`, with only the edges faked (clock, host files, data
folder sandbox). This tier is the one that sees the governor, the sampler, the flock slot files and the line together,
which is what the card proves; a unit test of `slot_verdict` cannot show the ring-read limit or the fallback, and an
acceptance test would not control the clock or the host files.

The card's rule "one Given / When / Then table of `pytest.param` rows" is not followed literally: the three tests are
ordered sequences over shared machine state, the card names each as one function, and the file's existing tests are
plain functions. Each test's tables above are its Given / When / Then.

## 5. Out of scope

- Any change in `unlit/` (the governor, the line, the slot files, the sampler, the control law). A test that exposes
  a defect of the line is reported with the failing test; no code is changed.
- Editing existing tests or helpers of the file, `LOW_MEMORY` included; anything in `tests/fakes/`.
- The line without adaptive mode (cards 1.1-1.8, `test_claim_slot_line.py`, `test_leave_line.py`).
- The workflow side: a claim carrying a place from a step's wait (plan card 10, milestone card 2.1), the waiting text
  (plan card 11, 2.2), docs and the switch (plan cards 12-13, 1.10 and 3.1).
- `UNLIT_RESOURCES=off` (the other half of L10) and fixed mode.

## 6. Size and verification

About 90 lines added, one file. Step checks only:
`uv run pytest -q tests/modules/resources/application/test_claim_slot_adaptive.py`, `uv run ruff check`,
`uv run xarch check --strict`. The verify step runs the full gates.
