STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# Spec (prepended verbatim from `docs/superpowers/specs/a1a-planning-the-module-71e535c0.md`)

## A1a planning: the module skeleton and the proposal types: design

Card `71e535c0` (milestone M10 `unlit plan` v2, story A "types"). It is the first half of the parent plan's Task 1
(A1); card A1b, the next card of this story, holds the reader. Parent spec:
`docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>` (branch head `6a8eced4`). Line numbers below are of those
files at that commit.

### 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute
limit, and the whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were
killed for this. Run only the test file this card names
(`uv run pytest -q tests/modules/planning/domain/test_proposal.py`), plus `uv run ruff check` and
`uv run xarch check --strict`. The run's own verify step runs the full gate after review. The reviewer does not run
the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22) or PP's closing "Gates" step (PP line 99) say to run
`uv run pytest -q -n 4` after a task, this section wins.

### 1. Goal

Create the new vertical module `planning` with its full, empty skeleton, the two proposal types `CardDraft` and
`Proposal` with their tree helpers, and the test builders every later card of M10 uses to make proposals and
proposal-file text. Requirement served: PV2 **V2** (PV2 line 44), the shape half only: the types that a read
proposal becomes. Reading and refusing text is A1b.

### 2. Inherited constraints

- PV2 section 4, lines 79-84: one new vertical module `planning` at `unlit/modules/planning/`.
- PV2 section 4, lines 99-100, and PP "Global Constraints" line 37: no Pydantic in `unlit/modules/planning/`; the
  types are frozen dataclasses.
- PV2 section 5, lines 126-129: a card's level comes from `parent`: `null` is the milestone, a card under the
  milestone is a story, a card under a story is a subtask.
- PV2 section 5, lines 134-137: subtasks carry four more fields, `files`, `est_lines`, `kind`
  (`behavior`, `docs`, `config`, `refactor`) and `spec_refs`; a milestone or a story carries none of them.
- PV2 section 5, lines 145-146: the types are `CardDraft` and `Proposal` in `planning/domain/proposal.py`; paths look
  like `cards[2]`.
- PV2 section 5, lines 106-121: the JSON shape of a proposal file (top keys `slug`, `spec`, `requirements`, `cards`;
  card keys `key`, `title`, `description`, `parent`, `blocked_by`, and on subtasks `files`, `est_lines`, `kind`,
  `spec_refs`). `builders.text` writes this shape.
- PV2 section 10, last bullet, lines 256-258: a new module needs its full skeleton (`architecture.md`, section 1),
  made by its first card as milestone 1 of phase 03 did for `harness` (commit `48ae9e1b`): the package files and an
  empty `application/controller.py`.
- PP Task 1 "Interfaces (produces)", lines 124-146: the signatures of section 4 below; where PP lists A1b's files,
  tests or commit line, this card's text wins.
- PP Task 1 "Guard wiring", lines 148-152: no port, no service; run `uv run xarch check --strict` right after the
  skeleton exists; follow a `fix:` line for an empty `controller.py` or package file; no placeholder class; escalate
  if its demands contradict.
- PP "Global Constraints", lines 23-39, and the card's M10 constraints: at most about 300 changed lines; `xarch where`
  before each new file; never loosen the profile, a guard, a gate or an existing test; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; table rows are `pytest.param` with an `id` and
  a table test has no `if`/`match`/`try`/`for`/`while`; no new `Fake*` class; temp files only through `tmp_path` or
  `tempfile`; no test asserts on the wall clock; no change to `runs`, `runstore` or `workflow`; never edit
  `tests/recordings/` or `/home/mtts/Code/agent-manager-pin`.
- PP "Global Constraints", lines 39-40: the limits live once in `planning/domain/limits.py`. This card writes no
  limit; it must not introduce the numbers 300 or 10 as constants (`builders.subtask`'s default `est_lines=100` is a
  test default, not a limit).

### 3. Files

`xarch where` answers (from the explore step and PP lines 76-82):

| File | Kind / tier | Content |
|---|---|---|
| `unlit/modules/planning/__init__.py` | package | empty |
| `unlit/modules/planning/domain/__init__.py` | package | empty |
| `unlit/modules/planning/application/__init__.py` | package | empty |
| `unlit/modules/planning/application/logic/__init__.py` | package | empty |
| `unlit/modules/planning/application/ports/__init__.py` | package | empty |
| `unlit/modules/planning/application/services/__init__.py` | package | empty |
| `unlit/modules/planning/application/controller.py` | integration tier | empty |
| `unlit/modules/planning/adapters/__init__.py` | package | empty |
| `unlit/modules/planning/contract/__init__.py` | package | empty |
| `unlit/modules/planning/domain/proposal.py` | `domain/` in module `planning`, unit tier | the types |
| `tests/modules/planning/__init__.py`, `domain/__init__.py`, `application/__init__.py`, `application/logic/__init__.py`, `adapters/__init__.py` | test packages | empty |
| `tests/modules/planning/builders.py` | test support | the builders |
| `tests/modules/planning/domain/test_proposal.py` | unit tier | the tests of section 6 |

`domain/proposal.py` may import only its own module's domain, `kernel` and `kernel/logic`, and the standard library;
no I/O, no clock. The precedent for a domain file of frozen dataclasses with contract-only docstrings is
`unlit/modules/harness/domain/published.py`; for a builders file that uses `dataclasses.replace` for `**changes`,
`tests/modules/runs/builders.py` and `tests/modules/board/builders.py`.

### 4. Observable behavior

#### 4.1 `KINDS`

`KINDS == ("behavior", "docs", "config", "refactor")`, a tuple in that order (A1b's message
`must be one of behavior, docs, config, refactor` joins it in this order).

#### 4.2 `CardDraft`

A frozen dataclass with fields, in this order:
`index: int, key: str, title: str, description: str, parent: str | None, blocked_by: tuple[str, ...],
files: tuple[str, ...] = (), est_lines: int | None = None, kind: str | None = None, spec_refs: tuple[str, ...] = ()`.

- Frozen: assigning a field raises `dataclasses.FrozenInstanceError`. Equal by value; hashable.
- `path` (property): the string `f"cards[{index}]"`, e.g. `cards[0]`, `cards[12]`. It is the prefix A1b and the rules
  put before a field name (`cards[2].files[0]`).
- It validates nothing: a blank title or an unknown `kind` is the reader's concern (A1b).

#### 4.3 `Proposal`

A frozen dataclass `Proposal(slug: str, spec: str, requirements: tuple[str, ...], cards: tuple[CardDraft, ...])`.

- `card(key) -> CardDraft | None`: the first card in `cards` whose `key` equals `key`; `None` when no card has it.
  With two cards of one key (a STRUCTURE finding later, not refused here), the earlier one wins.
- `children(key) -> tuple[CardDraft, ...]`: every card whose `parent == key`, in the order of `cards`; `()` when none.
- `level(card) -> str | None`, with `"milestone"`, `"story"`, `"subtask"` or `None`, decided without recursion so that
  no input loops:
  - `"milestone"` when `card.parent is None`;
  - else let `p = card(card.parent)`; `"story"` when `p` exists and `p.parent is None`;
  - else `"subtask"` when `p` exists, `g = card(p.parent)` exists and `g.parent is None`;
  - else `None`. This covers a parent that names no card, a card under a subtask (its grandparent has a parent), a
    card that is its own parent, and any loop of parents (no card in the loop has `parent is None`).
- `stories -> tuple[CardDraft, ...]` and `subtasks -> tuple[CardDraft, ...]` (properties): the cards whose `level` is
  `"story"`, respectively `"subtask"`, in the order of `cards`.
- It validates nothing: two milestones, duplicate keys, unknown blockers are STRUCTURE findings (card A2), not errors
  here; every helper answers for such a proposal without raising.

#### 4.4 `tests/modules/planning/builders.py`

Complete in this card; A1b, R and S do not change it (PP lines 143-146, card text).

- `milestone(key="m") -> CardDraft`: `parent=None`, `blocked_by=()`, no subtask fields, a non-blank `title` and a
  `description` (any fixed text, e.g. derived from the key), `index=0` (reset by `proposal`).
- `story(key, blocked_by=(), parent="m") -> CardDraft`: same, under `parent`, with `blocked_by` as a tuple.
- `subtask(key, parent, blocked_by=(), **changes) -> CardDraft`: defaults `files=(f"unlit/{key}.py",)`,
  `est_lines=100`, `kind="behavior"`, `spec_refs=()`; `**changes` replaces any field of `CardDraft` by name
  (`dataclasses.replace`), so `subtask("a", "s", kind="docs", files=("docs/x.md",))` works and an unknown name raises
  `TypeError`.
- `proposal(*cards, requirements=(), slug="x", spec="docs/spec.md") -> Proposal`: the cards in the order given, each
  with `index` set to its position (0-based); `requirements` as a tuple.
- `text(proposal) -> str`: the JSON text of the file that holds the proposal, in the shape of PV2 section 5
  (lines 106-121): an object with `slug`, `spec`, `requirements` (a list) and `cards` (a list in `cards` order). Each
  card object has `key`, `title`, `description`, `parent` (`null` for `None`), `blocked_by` (a list), and each of
  `files`, `est_lines`, `kind`, `spec_refs` **only when its value differs from the field's default** (`()`, `None`,
  `None`, `()`), so a milestone or a story is written without subtask fields, as PV2 lines 134-137 require. `index`
  is never written (it is the card's place in the list). The output is valid JSON that `json.loads` reads back, so
  that A1b can assert `read_proposal(text(p)) == p` for every proposal the builders make.

### 5. Error paths

This card has no error path of its own: the types refuse nothing and the helpers never raise for a malformed tree
(section 4.3). The only failures are the dataclass ones: a missing required argument raises `TypeError`, assigning a
field raises `FrozenInstanceError`, and `builders.subtask` with an unknown field name raises `TypeError`.

### 6. Tests

All three live in `tests/modules/planning/domain/test_proposal.py`, **unit tier**: `xarch where` places
`domain/proposal.py` in the unit tier, and the file is reached only by its unit test (PV2 section 10, lines 245-247:
every file needs the test of its tier). They build their inputs with `builders.py` only.

1. `test_a_level_follows_from_the_parent`: one table, rows `pytest.param` with an `id`, columns: a proposal, the key
   of a card, the expected level. Rows:
   - `milestone`: `milestone("m")` -> `"milestone"`;
   - `story`: `story("s")` under `m` -> `"story"`;
   - `subtask`: `subtask("t", "s")` under the story -> `"subtask"`;
   - `under-a-subtask`: `subtask("u", "t")` under the subtask `t` -> `None`;
   - `parent-names-no-card`: `story("s", parent="nobody")` -> `None`;
   - `its-own-parent`: `story("s", parent="s")` -> `None`.
   The body reads `p.level(p.card(key))` and asserts it; no `if`/`for`/`match`/`try`/`while`. A two-card loop
   (`a` under `b`, `b` under `a`) may be added as a seventh row `a-loop-of-parents` -> `None`; it must not hang.
2. `test_children_come_in_file_order`: a proposal whose subtasks of one story are interleaved with cards of another
   story (e.g. `t2` under `s1`, `x` under `s2`, `t1` under `s1`); `children("s1")` equals the two `s1` cards in file
   order (`t2`, `t1`, not sorted by key); `children` of a key with no children is `()`. It also asserts `stories` and
   `subtasks` list their cards in file order.
3. `test_the_path_of_a_card_names_its_place`: in `proposal(milestone(), story("s"), subtask("t", "s"))` the cards'
   `path` values are `("cards[0]", "cards[1]", "cards[2]")`, which also proves `proposal` sets `index` by position.

Run: `uv run pytest -q tests/modules/planning/domain/test_proposal.py`. Before `proposal.py` exists it fails on the
import; after, all pass. The round trip of `text` is proved by A1b's
`test_a_whole_file_reads_into_the_types`; this card adds no test of its own for `text` (the card names three tests
only), but `text` must already satisfy section 4.4.

### 7. Guard wiring and order

1. Create the 9 skeleton files and the 5 empty test package files.
2. Run `uv run xarch check --strict` before any other code. If it reports the empty `controller.py` or an empty
   package file, follow its `fix:` line. Do not add a placeholder class, function or docstring to get past it. If its
   demands contradict each other, or its `fix:` line asks for a change outside this card (another module, the profile
   `architecture/unlit/unlit.yaml`, `tests/architecture/`), stop and escalate.
3. Write `test_proposal.py` and `builders.py`; see the test fail on the import.
4. Write `domain/proposal.py`; run the named test, `uv run ruff check`, `uv run xarch check --strict`.
5. Commit with the line `planning: the module skeleton and the proposal types` (and the `Plan-Hash` trailer the run
   adds by convention).

No port, no service, no contract type. `dead-code` (strict) is satisfied by `test_proposal.py` reaching
`domain/proposal.py`. If `no-twins` or `no-duplicates` reports a type or function here as a copy of one in another
module, do not rename it: stop and escalate (PV2 section 10, lines 254-255).

### 8. Size

About 170 changed lines: `proposal.py` about 70, `builders.py` about 55, `test_proposal.py` about 45, the package
files 0. No split point: if the count clearly passes 300 lines, or a step nears 30 minutes, stop and escalate with
the measured numbers.

### 9. Out of scope

- Card A1b (next in story A): `domain/published.py` (`ProposalProblem`, `Finding`), `domain/errors.py`
  (`ProposalMalformed`), `application/logic/read_proposal.py` and
  `tests/modules/planning/application/logic/test_read_proposal.py`, including the round-trip test of `text`. Also any
  validation: key and slug form, blank titles, `kind` in `KINDS`, negative `est_lines`.
- Story R (A2, A3): the rule STRUCTURE, the rules FILES and SIZE, `domain/limits.py`.
- Story S (A4 to A6): OVERLAP, DOCS-AFTER-CODE, COVERAGE, the metrics.
- Story B and F: ports (`ProposalFiles`, `PlanBoard`), services, the controller's content, the contract, adapters,
  `bootstrap/` wiring, the CLI `unlit plan`, the acceptance test, documentation.
- Any change outside `unlit/modules/planning/` and `tests/modules/planning/`.

### 10. Review focus

Inputs no listed test pins that a later card will meet; the plan adds a check for each to the task that owns the code:

1. **A loop of two or more parents.** `level` must return `None` without recursion or a hang (add the
   `a-loop-of-parents` row).
2. **Duplicate keys.** `card(key)` returns the first; `children` and `level` do not raise.
3. **`text` of a milestone or story** writes no `files`, `est_lines`, `kind` or `spec_refs` key, and never `index`;
   a subtask with `est_lines=0` or `kind=None` keeps the round trip (`0` is written, `None` is omitted).
4. **Non-ASCII text** in a title or description: `text` emits valid JSON that `json.loads` reads back equal.
5. **`subtask(..., index=7)`**: `proposal` still sets `index` by position, so the card's `path` is its place.

---

# A1a planning: the module skeleton and the proposal types Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create the empty skeleton of the new vertical module `planning`, the frozen proposal types `CardDraft` and
`Proposal` with their tree helpers, and the test builders every later M10 card uses.

**Architecture:** Nine empty package/skeleton files under `unlit/modules/planning/` and five empty test packages;
one domain file `unlit/modules/planning/domain/proposal.py` of frozen dataclasses (no Pydantic, no I/O); one test
support file `tests/modules/planning/builders.py`; one unit-tier test file
`tests/modules/planning/domain/test_proposal.py` with three tests.

**Tech Stack:** Python 3.13, frozen `dataclasses`, `json`, pytest, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a1a-planning-the-module-71e535c0.md` (card `71e535c0`; parent spec and plan on
branch `docs/unlit-plan-v2-spec`, read with `git show docs/unlit-plan-v2-spec:<path>`).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, never run a whole folder (`tests/`, `tests/modules/`,
  `tests/modules/planning/`). Run only `uv run pytest -q tests/modules/planning/domain/test_proposal.py`,
  `uv run ruff check` and `uv run xarch check --strict`. This wins over any "run the gates" line elsewhere.
- At most about 300 changed lines (expected about 170). If the count clearly passes 300, stop and escalate with the
  measured numbers.
- Run `uv run xarch where <path>` before creating each new file (answers are copied below).
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- No Pydantic in `unlit/modules/planning/`; the types are frozen dataclasses.
- A table test's rows are `pytest.param` with an `id`; a table test body has no `if`/`match`/`try`/`for`/`while`.
  Ruff's `PT` rules want the parametrize names as one comma-separated string and the rows as a list.
- No new `Fake*` class. Temporary files only through `tmp_path` or `tempfile` (this card writes none). No test
  asserts on the wall clock.
- No change to `runs`, `runstore` or `workflow`, nor anywhere outside `unlit/modules/planning/` and
  `tests/modules/planning/`. Never edit `tests/recordings/` or `/home/mtts/Code/agent-manager-pin`.
- Do not introduce the numbers 300 or 10 as constants (limits are card A2's `domain/limits.py`). `est_lines=100` in
  `builders.subtask` is a test default, not a limit.
- `KINDS == ("behavior", "docs", "config", "refactor")`, in that order.
- If `xarch check` reports the empty `controller.py` or an empty package file, follow its `fix:` line; do not add a
  placeholder class, function or docstring. If its demands contradict, or its `fix:` asks for a change outside this
  card (another module, the profile, `tests/architecture/`), or `no-twins`/`no-duplicates` names a type or function
  here as a copy of another module's: **stop and escalate**; do not rename.

## Review Focus

1. **A loop of two or more parents** (`a` under `b`, `b` under `a`): `level` returns `None` without recursion and
   without hanging. Pinned by the row `a-loop-of-parents` in `test_a_level_follows_from_the_parent` (Task 1, Step 3).
2. **Duplicate keys** (two cards keyed `s`): `card("s")` returns the earlier one; `children` and `level` answer
   without raising. Pinned by the duplicate-key assertions in `test_children_come_in_file_order` (Task 1, Step 3).
3. **`text` of a milestone or story** writes no `files`, `est_lines`, `kind`, `spec_refs`, never `index`; a subtask
   with `est_lines=0` writes `0`, with `kind=None` omits `kind`. The card names no test for `text` (its round trip is
   A1b's `test_a_whole_file_reads_into_the_types`), so Task 1, Step 7 checks it by a one-off command that is not
   committed.
4. **Non-ASCII text** in a title or description: `text` emits valid JSON that `json.loads` reads back equal. Checked
   by the same one-off command (Task 1, Step 7).
5. **`subtask(..., index=7)`**: `proposal` still sets `index` by position, so `path` is the card's place. Pinned by
   `test_the_path_of_a_card_names_its_place` building its subtask with `index=7` (Task 1, Step 3).

---

### Task 1: The `planning` skeleton, the proposal types and the builders

**Files:**
- Create (empty, 0 bytes): `unlit/modules/planning/__init__.py`, `unlit/modules/planning/domain/__init__.py`,
  `unlit/modules/planning/application/__init__.py`, `unlit/modules/planning/application/logic/__init__.py`,
  `unlit/modules/planning/application/ports/__init__.py`, `unlit/modules/planning/application/services/__init__.py`,
  `unlit/modules/planning/application/controller.py`, `unlit/modules/planning/adapters/__init__.py`,
  `unlit/modules/planning/contract/__init__.py`
- Create (empty, 0 bytes): `tests/modules/planning/__init__.py`, `tests/modules/planning/domain/__init__.py`,
  `tests/modules/planning/application/__init__.py`, `tests/modules/planning/application/logic/__init__.py`,
  `tests/modules/planning/adapters/__init__.py`
- Create: `unlit/modules/planning/domain/proposal.py`
- Create: `tests/modules/planning/builders.py`
- Test: `tests/modules/planning/domain/test_proposal.py`

`xarch where` answers (verified while planning):
- `unlit/modules/planning/domain/proposal.py`: part `domain/ in module 'planning'`; may import its own module's
  `domain/`, `kernel/`, `kernel/logic/` (and the standard library); never uses the clock or I/O; tested by the unit
  tier `tests/modules/planning/domain/test_proposal.py`.
- `unlit/modules/planning/application/controller.py`: part `application/controller.py`, integration tier (stays
  empty in this card).
- `tests/modules/planning/builders.py`: kind `support`.
- `tests/modules/planning/domain/test_proposal.py`: test, unit tier; may import `planning`'s `domain/`, `kernel/`,
  `kernel/logic/`, and test code from `tests/modules/planning/` only; no fakes.

**Interfaces:**
- Consumes: nothing (first card of the milestone).
- Produces (later cards A1b, A2-A6, B rely on these exact names):
  - `unlit.modules.planning.domain.proposal.KINDS: tuple[str, ...] = ("behavior", "docs", "config", "refactor")`
  - `unlit.modules.planning.domain.proposal.CardDraft` — frozen dataclass
    `CardDraft(index: int, key: str, title: str, description: str, parent: str | None, blocked_by: tuple[str, ...],
    files: tuple[str, ...] = (), est_lines: int | None = None, kind: str | None = None, spec_refs: tuple[str, ...] = ())`
    with property `path -> str` returning `f"cards[{index}]"`.
  - `unlit.modules.planning.domain.proposal.Proposal` — frozen dataclass
    `Proposal(slug: str, spec: str, requirements: tuple[str, ...], cards: tuple[CardDraft, ...])` with
    `card(key: str) -> CardDraft | None`, `children(key: str) -> tuple[CardDraft, ...]`,
    `level(card: CardDraft) -> str | None` (`"milestone"`, `"story"`, `"subtask"` or `None`), and properties
    `stories -> tuple[CardDraft, ...]`, `subtasks -> tuple[CardDraft, ...]`.
  - `tests.modules.planning.builders`: `milestone(key: str = "m") -> CardDraft`,
    `story(key: str, blocked_by: tuple[str, ...] = (), parent: str = "m") -> CardDraft`,
    `subtask(key: str, parent: str, blocked_by: tuple[str, ...] = (), **changes: object) -> CardDraft`,
    `proposal(*cards: CardDraft, requirements: tuple[str, ...] = (), slug: str = "x", spec: str = "docs/spec.md") -> Proposal`,
    `text(proposal: Proposal) -> str`.

- [ ] **Step 1: Create the skeleton (14 empty files)**

```bash
mkdir -p unlit/modules/planning/domain unlit/modules/planning/application/logic \
  unlit/modules/planning/application/ports unlit/modules/planning/application/services \
  unlit/modules/planning/adapters unlit/modules/planning/contract \
  tests/modules/planning/domain tests/modules/planning/application/logic tests/modules/planning/adapters
touch unlit/modules/planning/__init__.py unlit/modules/planning/domain/__init__.py \
  unlit/modules/planning/application/__init__.py unlit/modules/planning/application/logic/__init__.py \
  unlit/modules/planning/application/ports/__init__.py unlit/modules/planning/application/services/__init__.py \
  unlit/modules/planning/application/controller.py unlit/modules/planning/adapters/__init__.py \
  unlit/modules/planning/contract/__init__.py \
  tests/modules/planning/__init__.py tests/modules/planning/domain/__init__.py \
  tests/modules/planning/application/__init__.py tests/modules/planning/application/logic/__init__.py \
  tests/modules/planning/adapters/__init__.py
```

- [ ] **Step 2: Run the architecture check on the bare skeleton**

Run: `uv run xarch check --strict`
Expected: clean (the harness skeleton of commit `48ae9e1b` had the same empty files). If it reports the empty
`controller.py` or a package file, apply exactly its `fix:` line, without a placeholder class, function or docstring.
If the `fix:` contradicts another rule or points outside `unlit/modules/planning/` and `tests/modules/planning/`,
stop and escalate with the report.

- [ ] **Step 3: Write the failing test `tests/modules/planning/domain/test_proposal.py`**

```python
import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.domain.proposal import CardDraft


@pytest.mark.parametrize("given, key, level", [
    pytest.param(proposal(milestone("m")), "m", "milestone", id="milestone"),
    pytest.param(proposal(milestone(), story("s")), "s", "story", id="story"),
    pytest.param(proposal(milestone(), story("s"), subtask("t", "s")), "t", "subtask", id="subtask"),
    pytest.param(proposal(milestone(), story("s"), subtask("t", "s"), subtask("u", "t")), "u", None,
                 id="under-a-subtask"),
    pytest.param(proposal(milestone(), story("s", parent="nobody")), "s", None, id="parent-names-no-card"),
    pytest.param(proposal(milestone(), story("s", parent="s")), "s", None, id="its-own-parent"),
    pytest.param(proposal(milestone(), story("a", parent="b"), story("b", parent="a")), "a", None,
                 id="a-loop-of-parents"),
])
def test_a_level_follows_from_the_parent(given, key, level):
    assert given.level(given.card(key)) == level


def test_children_come_in_file_order():
    given = proposal(milestone(), story("s1"), story("s2"), subtask("t2", "s1"), subtask("x", "s2"), subtask("t1", "s1"))
    twice = proposal(milestone(), story("s"), story("s", blocked_by=("m",)))

    assert given.children("s1") == (given.cards[3], given.cards[5])
    assert given.children("t1") == ()
    assert given.stories == (given.cards[1], given.cards[2])
    assert given.subtasks == (given.cards[3], given.cards[4], given.cards[5])
    assert given.card("nobody") is None
    assert twice.card("s") == twice.cards[1]
    assert twice.children("m") == (twice.cards[1], twice.cards[2])
    assert twice.level(twice.cards[2]) == "story"


def test_the_path_of_a_card_names_its_place():
    given = proposal(milestone(), story("s"), subtask("t", "s", index=7))

    assert tuple(each.path for each in given.cards) == ("cards[0]", "cards[1]", "cards[2]")
    assert CardDraft(12, "k", "A card", "Text.", None, ()).path == "cards[12]"
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(given.cards[0], "index", 5)
```

- [ ] **Step 4: Write `tests/modules/planning/builders.py`**

```python
import dataclasses
import json

from unlit.modules.planning.domain.proposal import CardDraft, Proposal

_SUBTASK_DEFAULTS = {each.name: each.default for each in dataclasses.fields(CardDraft) if each.default is not dataclasses.MISSING}


def milestone(key: str = "m") -> CardDraft:
    return CardDraft(index=0, key=key, title=f"Milestone {key}", description=f"The milestone {key}.", parent=None,
                     blocked_by=())


def story(key: str, blocked_by: tuple[str, ...] = (), parent: str = "m") -> CardDraft:
    return CardDraft(index=0, key=key, title=f"Story {key}", description=f"The story {key}.", parent=parent,
                     blocked_by=tuple(blocked_by))


def subtask(key: str, parent: str, blocked_by: tuple[str, ...] = (), **changes: object) -> CardDraft:
    card = CardDraft(index=0, key=key, title=f"Subtask {key}", description=f"The subtask {key}.", parent=parent,
                     blocked_by=tuple(blocked_by), files=(f"unlit/{key}.py",), est_lines=100, kind="behavior",
                     spec_refs=())
    return dataclasses.replace(card, **changes)


def proposal(*cards: CardDraft, requirements: tuple[str, ...] = (), slug: str = "x", spec: str = "docs/spec.md") -> Proposal:
    placed = tuple(dataclasses.replace(each, index=place) for place, each in enumerate(cards))
    return Proposal(slug=slug, spec=spec, requirements=tuple(requirements), cards=placed)


def text(proposal: Proposal) -> str:
    document = {
        "slug": proposal.slug,
        "spec": proposal.spec,
        "requirements": list(proposal.requirements),
        "cards": [_card_object(each) for each in proposal.cards],
    }
    return json.dumps(document, ensure_ascii=False, indent=2)


def _card_object(card: CardDraft) -> dict[str, object]:
    written: dict[str, object] = {
        "key": card.key,
        "title": card.title,
        "description": card.description,
        "parent": card.parent,
        "blocked_by": list(card.blocked_by),
    }
    for name, default in _SUBTASK_DEFAULTS.items():
        value = getattr(card, name)
        if value != default:
            written[name] = list(value) if isinstance(value, tuple) else value
    return written
```

Notes for the engineer: `_SUBTASK_DEFAULTS` reads the four defaults (`files=()`, `est_lines=None`, `kind=None`,
`spec_refs=()`) from `CardDraft` itself, so the defaults are written once. `est_lines=0` differs from `None` and is
written; `index` has no default and is never written. `dataclasses.replace` raises `TypeError` for an unknown field
name, which is the contract of `subtask(**changes)`.

- [ ] **Step 5: Run the test to see it fail**

Run: `uv run pytest -q tests/modules/planning/domain/test_proposal.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.domain.proposal'`.

- [ ] **Step 6: Write `unlit/modules/planning/domain/proposal.py`**

```python
from dataclasses import dataclass

KINDS = ("behavior", "docs", "config", "refactor")
"""The kinds a subtask may have, in the order a message lists them."""


@dataclass(frozen=True)
class CardDraft:
    """One card of a proposal file, as written; it validates nothing.

    `index` is the card's place in the file's `cards` list. `parent` is `None` for the milestone and names the key of
    another card otherwise. `files`, `est_lines`, `kind` and `spec_refs` belong to a subtask; a milestone or a story
    keeps their defaults.
    """

    index: int
    key: str
    title: str
    description: str
    parent: str | None
    blocked_by: tuple[str, ...]
    files: tuple[str, ...] = ()
    est_lines: int | None = None
    kind: str | None = None
    spec_refs: tuple[str, ...] = ()

    @property
    def path(self) -> str:
        """`cards[<index>]`: the card's place in the file, the prefix of a path to one of its fields."""
        return f"cards[{self.index}]"


@dataclass(frozen=True)
class Proposal:
    """A milestone proposal as the file holds it: its slug, its spec, the requirement ids it serves and its cards.

    It validates nothing: duplicate keys, a second milestone or an unknown parent are allowed, and every method answers
    for such a proposal without raising.
    """

    slug: str
    spec: str
    requirements: tuple[str, ...]
    cards: tuple[CardDraft, ...]

    def card(self, key: str) -> CardDraft | None:
        """The first card whose key is `key`, or `None` when no card has it."""
        return next((each for each in self.cards if each.key == key), None)

    def children(self, key: str) -> tuple[CardDraft, ...]:
        """Every card whose parent is `key`, in the order of `cards`; `()` when none."""
        return tuple(each for each in self.cards if each.parent == key)

    def level(self, card: CardDraft) -> str | None:
        """`"milestone"` for a card with no parent, `"story"` for a card under a milestone, `"subtask"` for a card
        under a story, and `None` otherwise: a parent that names no card, a card under a subtask, or a loop of parents.
        """
        if card.parent is None:
            return "milestone"
        parent = self.card(card.parent)
        if parent is None:
            return None
        if parent.parent is None:
            return "story"
        grandparent = self.card(parent.parent)
        if grandparent is not None and grandparent.parent is None:
            return "subtask"
        return None

    @property
    def stories(self) -> tuple[CardDraft, ...]:
        """The cards whose level is `"story"`, in the order of `cards`."""
        return tuple(each for each in self.cards if self.level(each) == "story")

    @property
    def subtasks(self) -> tuple[CardDraft, ...]:
        """The cards whose level is `"subtask"`, in the order of `cards`."""
        return tuple(each for each in self.cards if self.level(each) == "subtask")
```

`level` looks at most two parents up and never recurses, so a loop of any length ends: no card in a loop has
`parent is None`.

- [ ] **Step 7: Run the test, ruff, xarch, and the one-off `text` check**

Run: `uv run pytest -q tests/modules/planning/domain/test_proposal.py`
Expected: `9 passed` (seven table rows and two plain tests).

Run: `uv run ruff check`
Expected: `All checks passed!` If only import order is reported, run `uv run ruff check --fix` and re-run.

Run: `uv run xarch check --strict`
Expected: clean. The direct import of `CardDraft` in `test_proposal.py` is what makes the strict `dead-code` guard see
`proposal.py` reached by its unit test (an import through `builders.py` alone is reported as
`guards.dead-code.untested`); keep it. A `no-twins` or `no-duplicates` finding on a name here: stop and escalate, do not rename.

Run the Review Focus 3 and 4 check (not committed; it writes no file):

```bash
uv run python -c '
import json
from tests.modules.planning.builders import milestone, proposal, story, subtask, text
p = proposal(milestone(), story("s"), subtask("t", "s", est_lines=0, kind=None, title="Café ✓"), requirements=("V2",))
d = json.loads(text(p))
assert [sorted(c) for c in d["cards"][:2]] == [sorted(["key", "title", "description", "parent", "blocked_by"])] * 2, d
assert d["cards"][2]["est_lines"] == 0 and "kind" not in d["cards"][2] and "index" not in d["cards"][2], d
assert d["cards"][2]["title"] == "Café ✓" and d["cards"][0]["parent"] is None and d["requirements"] == ["V2"], d
print("text ok")
'
```

Expected: `text ok`.

- [ ] **Step 8: Measure the size**

Run: `git add -N unlit/modules/planning tests/modules/planning && git diff --stat`
Expected: about 175 changed lines in total (measured on a dry run while planning: proposal.py about 75, builders.py about 55, test_proposal.py about 45).
If clearly over 300, stop and escalate with the numbers.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/planning tests/modules/planning
git commit -m "planning: the module skeleton and the proposal types" -m "Plan-Hash: <the hash your brief gives>"
```

Do not run `uv run pytest -q -n 4` or any whole folder: the run's verify step runs the full gate.

---

## Self-review against the spec

- §0 step limit: first line of this plan, Global Constraints, Step 7 and Step 9.
- §1 goal / §3 files: Step 1 (14 empty files), Steps 3, 4, 6.
- §2 constraints: Global Constraints (no Pydantic, frozen dataclasses, no 300/10 constants, comments, tables,
  escalation rules).
- §4.1 `KINDS`: Step 6. §4.2 `CardDraft` (field order, frozen, `path`, no validation): Step 6, pinned by tests 1 and 3.
  §4.3 `Proposal` (`card` first wins, `children` order, non-recursive `level`, `stories`/`subtasks`): Step 6, pinned
  by tests 1 and 2. §4.4 builders (defaults, `**changes` via `replace`, `index` by position, `text` omitting defaults
  and `index`, valid JSON): Step 4, checked by tests 1-3 and Step 7's one-off command.
- §5 error paths: dataclass failures only; frozen pinned in test 3.
- §6 tests: the three named tests, with the optional `a-loop-of-parents` row added.
- §7 order: skeleton, xarch, tests and builders, failing run, proposal.py, checks, commit with the given line.
- §8 size: Step 8. §9 out of scope: nothing of A1b (published.py, errors.py, read_proposal) is created.
- §10 review focus: all five lines in Review Focus, each with its pin.
<!-- task-pipeline: validated -->
