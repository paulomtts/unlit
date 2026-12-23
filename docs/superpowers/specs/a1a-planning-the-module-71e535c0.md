# A1a planning: the module skeleton and the proposal types: design

Card `71e535c0` (milestone M10 `unlit plan` v2, story A "types"). It is the first half of the parent plan's Task 1
(A1); card A1b, the next card of this story, holds the reader. Parent spec:
`docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>` (branch head `6a8eced4`). Line numbers below are of those
files at that commit.

## 0. Step limit (read first)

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

## 1. Goal

Create the new vertical module `planning` with its full, empty skeleton, the two proposal types `CardDraft` and
`Proposal` with their tree helpers, and the test builders every later card of M10 uses to make proposals and
proposal-file text. Requirement served: PV2 **V2** (PV2 line 44), the shape half only: the types that a read
proposal becomes. Reading and refusing text is A1b.

## 2. Inherited constraints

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

## 3. Files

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

## 4. Observable behavior

### 4.1 `KINDS`

`KINDS == ("behavior", "docs", "config", "refactor")`, a tuple in that order (A1b's message
`must be one of behavior, docs, config, refactor` joins it in this order).

### 4.2 `CardDraft`

A frozen dataclass with fields, in this order:
`index: int, key: str, title: str, description: str, parent: str | None, blocked_by: tuple[str, ...],
files: tuple[str, ...] = (), est_lines: int | None = None, kind: str | None = None, spec_refs: tuple[str, ...] = ()`.

- Frozen: assigning a field raises `dataclasses.FrozenInstanceError`. Equal by value; hashable.
- `path` (property): the string `f"cards[{index}]"`, e.g. `cards[0]`, `cards[12]`. It is the prefix A1b and the rules
  put before a field name (`cards[2].files[0]`).
- It validates nothing: a blank title or an unknown `kind` is the reader's concern (A1b).

### 4.3 `Proposal`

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

### 4.4 `tests/modules/planning/builders.py`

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

## 5. Error paths

This card has no error path of its own: the types refuse nothing and the helpers never raise for a malformed tree
(section 4.3). The only failures are the dataclass ones: a missing required argument raises `TypeError`, assigning a
field raises `FrozenInstanceError`, and `builders.subtask` with an unknown field name raises `TypeError`.

## 6. Tests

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

## 7. Guard wiring and order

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

## 8. Size

About 170 changed lines: `proposal.py` about 70, `builders.py` about 55, `test_proposal.py` about 45, the package
files 0. No split point: if the count clearly passes 300 lines, or a step nears 30 minutes, stop and escalate with
the measured numbers.

## 9. Out of scope

- Card A1b (next in story A): `domain/published.py` (`ProposalProblem`, `Finding`), `domain/errors.py`
  (`ProposalMalformed`), `application/logic/read_proposal.py` and
  `tests/modules/planning/application/logic/test_read_proposal.py`, including the round-trip test of `text`. Also any
  validation: key and slug form, blank titles, `kind` in `KINDS`, negative `est_lines`.
- Story R (A2, A3): the rule STRUCTURE, the rules FILES and SIZE, `domain/limits.py`.
- Story S (A4 to A6): OVERLAP, DOCS-AFTER-CODE, COVERAGE, the metrics.
- Story B and F: ports (`ProposalFiles`, `PlanBoard`), services, the controller's content, the contract, adapters,
  `bootstrap/` wiring, the CLI `unlit plan`, the acceptance test, documentation.
- Any change outside `unlit/modules/planning/` and `tests/modules/planning/`.

## 10. Review focus

Inputs no listed test pins that a later card will meet; the plan adds a check for each to the task that owns the code:

1. **A loop of two or more parents.** `level` must return `None` without recursion or a hang (add the
   `a-loop-of-parents` row).
2. **Duplicate keys.** `card(key)` returns the first; `children` and `level` do not raise.
3. **`text` of a milestone or story** writes no `files`, `est_lines`, `kind` or `spec_refs` key, and never `index`;
   a subtask with `est_lines=0` or `kind=None` keeps the round trip (`0` is written, `None` is omitted).
4. **Non-ASCII text** in a title or description: `text` emits valid JSON that `json.loads` reads back equal.
5. **`subtask(..., index=7)`**: `proposal` still sets `index` by position, so the card's `path` is its place.
