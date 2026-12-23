STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# Spec (prepended verbatim from `docs/superpowers/specs/a2-planning-the-rule-2f5853af.md`)

## A2 planning: the rule STRUCTURE: design

Card `2f5853af` (milestone M10 `unlit plan` v2, story A "types"). It is the parent plan's Task 2 (A2). It consumes
what cards A1a (`fc9b00a8`) and A1b (`764258c4`, `a3733725`) made: `CardDraft`, `Proposal` and `KINDS` in
`unlit/modules/planning/domain/proposal.py`, `Finding` in `unlit/modules/planning/domain/published.py`, and the test
builders `milestone`, `story`, `subtask`, `proposal` in `tests/modules/planning/builders.py`. It changes none of them.
Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch head.

### 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute
limit, and the whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were
killed for this. Run only the test file this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_structure_rule.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22) or PP Task 2 Step 4 (PP line 213, "Gates") say to run more than
that, this section wins.

### 1. Goal

A pure function judges the shape of a read proposal: the tree of milestone, stories and subtasks that its `parent`
and `blocked_by` fields draw, and which level carries the subtask fields. It returns every breach as a `Finding` with
rule `"STRUCTURE"` and the path of the field at fault, and raises nothing. Requirement served: PV2 **V3** (PV2 line
46): "rule STRUCTURE (section 6)".

### 2. Inherited constraints

- PV2 section 6, line 158 (the STRUCTURE row): the full rule; section 3 below turns each sentence into checks.
- PV2 section 6, lines 151-152: a rule is one pure function in `planning/application/logic/`, one file per rule,
  from a `Proposal` to a list of `Finding(rule, path, message)`.
- PV2 section 6, lines 152-155: `judge_proposal` runs STRUCTURE first, and when STRUCTURE reports nothing else runs.
  So no other rule depends on what STRUCTURE leaves out; but every shape STRUCTURE passes must be a tree the other
  rules can walk (one milestone, stories under it, subtasks under stories, chains without cycles).
- PV2 section 6, lines 167-174 ("held twice, not shared"): STRUCTURE is written in `planning` and does not import
  `runs` (a module may not import another module); the shape check of `unlit check` stays in `runs`. Every shape
  `unlit check` refuses on a board (subtasks not chained, a card under a subtask, a story with no subtask) must be a
  STRUCTURE finding as a file. The round trip test that ties the two is V14 (PV2 lines 61-62), Task 12, not this card.
- PV2 section 6, lines 175-177 ("the chain is stricter than `unlit check`"): a story's subtasks must form a plain
  path; an extra edge (the third subtask blocked by the first and the second) that `unlit check` accepts is a
  STRUCTURE finding here.
- PV2 section 5, lines 125-127: a card's level comes from `parent`: `null` is the milestone, a card under the
  milestone is a story, a card under a story is a subtask. Lines 134-137: subtasks carry `files`, `est_lines`, `kind`,
  `spec_refs`; a milestone or a story carries none of them. `Proposal.level` (A1a) already computes the level and
  answers `None` for a parent that names no card, a card under a subtask or a loop of parents.
- PV2 section 10, lines 246-248, 254-255: the file is reached by a unit test of its tier; a function that
  `no-duplicates` reports as a copy of one in another module is not renamed to pass: stop and escalate.
- PP Task 2, lines 175-214: files, interface, paths, guard wiring, the test list, the walk ("depth first from each
  card in file order and reports the first cycle of each sibling group"), split point and commit line.
- PP "Global Constraints", lines 19-40, and the card's M10 constraints: at most about 300 changed lines; `xarch where`
  before each new file; never loosen the profile, a guard, a gate or an existing test; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; no Pydantic in `unlit/modules/planning/`;
  frozen dataclasses and pure functions; table rows are `pytest.param` with an `id`; a table test has no `if`,
  `match`, `try`, `for` or `while`; temporary files only through `tmp_path`/`tempfile` (this card needs none); no test
  asserts on the wall clock; no new `Fake*` class, no fake or mock of a planning port (this card touches no port).

### 3. Behavior

#### 3.1 The files and where they live

`uv run xarch where` answers (checked while writing this spec):

| File | Place | Tier and test |
|---|---|---|
| `unlit/modules/planning/application/logic/structure_rule.py` (new) | `application/logic/` in module `planning`: pure functions over the module's domain objects, one file per rule; may import its own `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; libraries: none; no clock and no I/O | unit, `tests/modules/planning/application/logic/test_structure_rule.py` |
| `tests/modules/planning/application/logic/test_structure_rule.py` (new) | test of the file above; imports from `tests/modules/planning/builders.py` and the planning domain | unit |

#### 3.2 `structure_findings(proposal: Proposal) -> list[Finding]`

Pure: no I/O, no clock, no global state; it never raises for any `Proposal` the A1a types can hold (duplicate keys,
no milestone, unknown parents, loops of parents, an empty `cards`). Every finding has `rule == "STRUCTURE"`. An empty
list means the proposal's shape is accepted.

Terms used below:

- **level**: `proposal.level(card)`: `"milestone"`, `"story"`, `"subtask"` or `None`.
- **placed card**: a card whose level is not `None`.
- **a key resolves** to `proposal.card(key)`, the first card with that key.
- **sibling group**: the placed stories, all together, form one group; the placed subtasks whose `parent` is the same
  key form one group each. Groups are taken in the file order of their first card.
- **sibling edge**: an entry `b` of `card.blocked_by` that drew no finding under 3.4: `b` resolves to another card of
  the same group.

Keys are written in messages with double quotes; `<i>` is a card's index.

#### 3.3 The milestone, keys and parents

**No milestone.** When no card has `parent` `null` (also when `cards` is empty), the result is exactly one finding
and no other check runs, since every other check walks from the milestone:

| Path | Message |
|---|---|
| `cards` | `no card has parent null; a proposal has exactly one milestone` |

Otherwise, for each card in file order:

| Condition | Path | Message |
|---|---|---|
| the key was already used by an earlier card at index `<i0>` (reported at the second and every later card) | `cards[<i>].key` | `"<key>" is already the key of cards[<i0>]` |
| `parent` is `null` and an earlier card at index `<i0>`, key `<k0>`, also has `parent` `null` | `cards[<i>].parent` | `a second milestone: "<k0>" (cards[<i0>]) already has parent null` |
| `parent` is `null` and `blocked_by` is not empty (every milestone, the first included; its entries are not judged further) | `cards[<i>].blocked_by` | `the milestone has no blocker` |
| `parent` names no card | `cards[<i>].parent` | `names no card: "<parent>"` |
| `parent` resolves to a subtask | `cards[<i>].parent` | `"<parent>" is a subtask; no card sits under a subtask` |
| `parent` resolves to a card whose level is `None` (a loop of parents, a card under a card that is itself not placed, a card that is its own parent) | `cards[<i>].parent` | `"<parent>" is not under the milestone` |

A card that is not placed draws only its `parent` finding: none of 3.4 to 3.7 judges it, and it is in no sibling group.
A card with a duplicated key is judged like any other; a key always resolves to its first card.

#### 3.4 Blockers

For each placed card that is not a milestone, each entry `blocked_by[j]` = `b` is judged in order; the first row that
matches gives the entry's one finding, at path `cards[<i>].blocked_by[<j>]`:

| Condition | Message |
|---|---|
| `b` names no card | `names no card: "<b>"` |
| `b` is the card's own key | `a card is not blocked by itself` |
| `b` equals an earlier entry of the same `blocked_by` | `"<b>" is named twice` |
| `b`'s level differs from the card's | `"<b>" is <what>; <suffix>` |
| the card is a subtask and `b` is a subtask under another parent `<other>` | `"<b>" is a subtask of "<other>"; <suffix>` |

`<what>` is `a milestone`, `a story`, `a subtask` or `not under the milestone` (level `None`). `<suffix>` is
`a story is blocked only by stories` for a story and `a subtask is blocked only by subtasks of its story` for a
subtask.

#### 3.5 Cycles

Within each sibling group, over sibling edges only, the walk is depth first from each card of the group in file order,
following `blocked_by` entries in their order. When it reaches a card already on its trail it stops for that group and
reports one finding; the next group is walked afresh. The trail runs from that card along the edges back to itself.

| Path | Message |
|---|---|
| `cards[<i>].blocked_by`, `<i>` the index of the first card of the trail | `cycle: <k1> -> <k2> -> ... -> <k1>` |

Example (PP lines 202-203): stories `a` blocked by `c`, `b` by `a`, `c` by `b`, in that file order: one finding at `a`'s
`blocked_by`, message `cycle: a -> c -> b -> a`. A self-block is not an edge (3.4 reported it), so it is never a
cycle of one.

The walk returns the trail as a finding and raises nothing. It is not shared with
`unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` (PV2 lines 167-168).

#### 3.6 Stories and their chain

For each placed story in file order:

| Condition | Path | Message |
|---|---|---|
| no placed subtask has this story as `parent` | `cards[<i>]` | `the story has no subtask` |

For each story's subtask group with at least one subtask, the chain checks run only when the group drew no finding
under 3.4 and no cycle under 3.5 (those already say what is wrong, and a group with no root always holds a cycle).
Counting sibling edges only, in file order of the subtasks:

| Condition | Path | Message |
|---|---|---|
| the subtask has no blocker and an earlier subtask `<first>` of the group has none either (reported at the second and every later one) | `cards[<i>].blocked_by` | `"<first>" is already the subtask of "<story>" with no blocker; subtasks are one chain` |
| the subtask has two or more blockers | `cards[<i>].blocked_by` | `blocked by <n> siblings; a subtask is blocked by exactly one` |
| the subtask has exactly one blocker `<b>`, and an earlier subtask `<other>` with exactly one blocker has the same one | `cards[<i>].blocked_by` | `"<b>" already blocks "<other>"; a subtask blocks at most one sibling` |

A group that passes is one plain path, whatever the file order of its cards (PV2 lines 175-177; section 12, Q4, lines 286-287). The checks are not
run among stories: stories may form any graph without a cycle.

#### 3.7 The subtask fields

For each placed card, by level:

| Condition | Path | Message |
|---|---|---|
| a subtask with `kind` `None` | `cards[<i>].kind` | `missing; a subtask has a kind` |
| a subtask with `est_lines` `None` | `cards[<i>].est_lines` | `missing; a subtask has est_lines` |
| a milestone or story with `files` not `()` | `cards[<i>].files` | `a <level> has no files` |
| a milestone or story with `est_lines` not `None` | `cards[<i>].est_lines` | `a <level> has no est_lines` |
| a milestone or story with `kind` not `None` | `cards[<i>].kind` | `a <level> has no kind` |
| a milestone or story with `spec_refs` not `()` | `cards[<i>].spec_refs` | `a <level> has no spec_refs` |

The values themselves (a kind out of `KINDS`, a negative number, paths in `files`) are the reader's (A1b) and the
rules FILES and SIZE's (Task 3). PP's path list (PP lines 185-186) names `cards[i].kind` and `cards[i].est_lines`;
`cards[i].files` and `cards[i].spec_refs` follow the same form for the other two of the four fields.

#### 3.8 Order of the findings

The findings come in file order of the card at fault (PP line 185). Within one card, in this order of the path:
`cards[<i>]`, `.key`, `.parent`, `.blocked_by[<j>]` by `j`, `.blocked_by`, `.files`, `.est_lines`, `.kind`,
`.spec_refs`. Two findings at the same path keep the order of the sections above (3.5, then 3.6 rows top to bottom).

### 4. Error paths

There are none to the caller: every breach is a `Finding`. The function does not raise on any value of `Proposal`;
in particular a loop of parents, a cycle of blockers, duplicate keys and an empty `cards` all terminate and give
findings as above.

### 5. Tests

All in `tests/modules/planning/application/logic/test_structure_rule.py`, **unit tier**: `structure_rule.py` is a
pure function in `application/logic/`, which `xarch where` places in the unit tier (3.1); it touches no port, edge or
wiring, so no `wired_app` and no fake. Proposals are built with the builders of `tests/modules/planning/builders.py`
(`dataclasses.replace` or `subtask(..., kind=None)` for the field cases). Each test asserts the whole result list
with `==` against `Finding("STRUCTURE", path, message)` values, so the paths, messages and order of section 3 are
pinned, not only the count. Table tests are `pytest.mark.parametrize` over `pytest.param(..., id=...)` rows with no
`if`, `match`, `try`, `for` or `while`.

From the card and PP lines 194-209:

1. `test_a_well_shaped_proposal_has_no_finding`: a milestone, two stories one blocked by the other, two chained
   subtasks under each: `[]`.
2. `test_a_key_used_twice_is_reported_at_the_second_card`: one finding at the second card's `.key` (3.3).
3. `test_a_proposal_needs_exactly_one_milestone` (table): none (only the `cards` finding, though other cards are
   broken too); two (the second at `.parent`). An empty `cards` is a row too.
4. `test_a_milestone_with_a_blocker_is_reported`.
5. `test_a_parent_that_names_no_card_is_reported`; `test_a_card_under_a_subtask_is_reported`.
6. `test_a_blocker_must_be_a_card_of_the_same_level` (table): a key that names no card, the card itself, a story
   blocked by a subtask, a subtask blocked by a subtask of another story; plus a row for a blocker named twice (3.4).
7. `test_a_cycle_among_stories_is_reported_with_its_trail`: `a` by `c`, `b` by `a`, `c` by `b`; exactly one finding,
   `cycle: a -> c -> b -> a` at `a`'s `.blocked_by`.
8. `test_a_cycle_among_a_story_s_subtasks_is_reported`: one cycle finding and no chain finding for that story.
9. `test_a_story_without_subtasks_is_reported`: at `cards[<i>]`.
10. `test_a_story_s_subtasks_are_one_chain` (table). Reported: two subtasks with no blocker; one subtask blocked by
    two siblings (the third by the first and the second, the PV2 line 176 case: one finding, the "blocked by 2
    siblings" one); two subtasks blocked by the same sibling. Not reported: one subtask; three in a path written in
    file order and in a shuffled order.
11. `test_a_subtask_without_kind_or_est_lines_is_reported`.
12. `test_a_story_or_milestone_with_a_subtask_field_is_reported` (table: each of the four fields on a story, and one
    on the milestone).

Added by this spec, for the inputs section 3 fixes that the list above does not reach:

13. `test_a_loop_of_parents_is_reported`: with a valid milestone, `x` under `y` and `y` under `x`: one `.parent`
    finding each, `is not under the milestone`, and the walk terminates.
14. `test_findings_come_in_the_file_order_of_the_card_at_fault`: a proposal with breaches at several cards and two at
    one card, written so that the order of the checks differs from file order; the list follows 3.8.

### 6. Out of scope

- The rules FILES and SIZE and `domain/limits.py` (Task 3, A3); the other rules, the metrics and `judge_proposal`
  (story S, Task 7a); the commands; the round trip with `unlit check` (V14, Task 12).
- Any change to `builders.py`, a package file (`__init__.py`), `proposal.py`, `published.py`, `read_proposal.py` or
  any other file of story A; any change to the modules `runs`, `runstore`, `workflow`, `kernel`, the profile or
  `tests/architecture/`.
- Sharing the cycle walk with `runs`. If `xarch check --strict` (`no-duplicates`) reports `structure_rule.py` as a copy
  of `runs/application/logic/assert_no_blocker_cycles.py` after the walk is written as 3.5 says, and its `fix:` line
  asks for a function in `kernel/logic/` that `runs` would also use: **stop and escalate**. Do not rename, pad or
  move code to get past it.

### 7. Size and split

About 250 changed lines (PP line 177). If the count clearly passes 300, or a step nears 30 minutes, stop and escalate
with the split point of PP line 177: the chain and cycle checks (3.5, 3.6 chain rows), with tests 7, 8 and 10, as
`application/logic/chain_rule.py`. Do not split without escalating.

### 8. Commit

One commit, message `planning: the structure rule of a proposal`, with the `Co-Authored-By` trailer and the
`Plan-Hash` trailer the run's commit step requires.

# A2 planning: the rule STRUCTURE Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pure function `structure_findings(proposal: Proposal) -> list[Finding]` that judges the shape of a read
proposal (one milestone, stories under it, subtasks under stories, blockers only among siblings, no cycle, each
story's subtasks one plain chain, the four subtask fields only on subtasks) and returns every breach as a
`Finding("STRUCTURE", path, message)`, in file order of the card at fault, raising nothing.

**Architecture:** One file `unlit/modules/planning/application/logic/structure_rule.py`. Every check produces an
entry `(card.index, field rank, blocker entry j, Finding)`; the public function sorts the entries by their first
three items (a stable sort) and returns the findings, which gives the order of spec 3.8 whatever order the checks ran
in. Per-card checks (keys, parents, milestone, fields, story with no subtask) run in one pass over `cards`; then per
sibling group the blockers are judged, the sibling edges (by card index, not by key, so duplicate keys cannot
merge two cards) are walked depth first with an explicit stack (no recursion, so a chain of any length terminates),
and the chain checks run on a subtask group that drew no blocker finding and no cycle. One unit-tier test file.

**Tech Stack:** Python 3.13, frozen dataclasses (A1a/A1b types), pytest, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a2-planning-the-rule-2f5853af.md` (prepended above; card `2f5853af`; parent spec
PV2 and parent plan PP on branch `docs/unlit-plan-v2-spec`, read with `git show docs/unlit-plan-v2-spec:<path>`).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, never run a whole folder (`tests/`, `tests/modules/`,
  `tests/modules/planning/`). Run only
  `uv run pytest -q tests/modules/planning/application/logic/test_structure_rule.py`, `uv run ruff check` and
  `uv run xarch check --strict`. This wins over any "Gates" line elsewhere, PP's included.
- At most about 300 changed lines. Measured on a dry run while planning: `structure_rule.py` 174 lines (147 non-blank),
  `test_structure_rule.py` 207 lines (148 non-blank); about 295 non-blank lines in all. That is the code below; it
  is not a reason to split. If what you write clearly passes this, stop and escalate with the split point of spec
  section 7 (`chain_rule.py`); do not split without escalating, and do not trim tests or docstrings.
- Run `uv run xarch where <path>` before creating each new file (answers are copied in Task 1).
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- No Pydantic in `unlit/modules/planning/`. `application/logic/` may import its own `application/logic/` and
  `domain/`, `kernel/`, `kernel/logic/`, and no third-party library; no clock and no I/O.
- The function is pure and raises nothing for any `Proposal` (duplicate keys, no milestone, unknown parents, loops of
  parents, cycles of blockers, empty `cards`, chains longer than Python's recursion limit).
- Every finding has rule `"STRUCTURE"`. Messages and paths are exact strings, copied from spec 3.3 to 3.7.
- A table test's rows are `pytest.param` with an `id`; a table test body has no `if`/`match`/`try`/`for`/`while`.
  Ruff's `PT` rules want the parametrize names as one comma-separated string and the rows as a list.
- Test code imports only `dataclasses`, `pytest`, `tests.modules.planning.builders` and `unlit.modules.planning.*`.
  No fake, no mock, no temporary files, no assertion on the wall clock.
- Change no other file: not `builders.py`, not any `__init__.py`, not `proposal.py`, `published.py`,
  `read_proposal.py`, not `runs`, `runstore`, `workflow`, `kernel`, the profile or `tests/architecture/`. Never edit
  `tests/recordings/` or `/home/mtts/Code/agent-manager-pin`.
- The cycle walk is not shared with `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py`. If
  `xarch check --strict` (`no-duplicates`) reports `structure_rule.py` as a copy of it and its `fix:` line asks for a
  function in `kernel/logic/` that `runs` would also use: **stop and escalate**; do not rename, pad or move code.
  (On the dry run while planning, `xarch check --strict` printed `OK: no violations` with the code below.)
- Commit line: `planning: the structure rule of a proposal`, with the `Co-Authored-By` trailer and the `Plan-Hash`
  trailer the run's commit step requires.

## Review Focus

1. **A chain longer than Python's recursion limit** (a story with 1500 chained subtasks, as a generated proposal may
   hold): accepted, and the same chain closed into a cycle gives one cycle finding; no `RecursionError`. The walk uses
   an explicit stack. Pinned by `test_a_long_chain_of_subtasks_is_walked_to_its_end` (Task 1, Step 1).
2. **A blocker whose key is duplicated** (stories `a`, `b` blocked by `a`, a second `a` blocked by `b`): only the
   `.key` finding; the edges go to the first `a`, so no false cycle `a -> b -> a`. A walk keyed by key instead of
   by card index would report one. Pinned by `test_a_blocker_with_a_duplicated_key_resolves_to_the_first_card`
   (Task 1, Step 1).
3. **A bad blocker inside a subtask group** (two subtasks with no blocker, one blocked by an unknown key): only the
   `names no card` finding; the chain checks are skipped for that group (spec 3.6). Pinned by
   `test_a_group_with_a_bad_blocker_draws_no_chain_finding` (Task 1, Step 1).
4. **A cycle among stories and cycles in two subtask groups at once**: one cycle finding per group, each with its own
   trail, in file order; the walk starts afresh for each group. Pinned by
   `test_each_sibling_group_reports_its_own_cycle` (Task 1, Step 1).
5. **A card that is its own parent**, next to a loop of two parents: each draws one `is not under the milestone`
   finding and the function terminates. Pinned by the third card of `test_a_loop_of_parents_is_reported` (Task 1,
   Step 1).

---

### Task 1: The rule STRUCTURE

**Files:**
- Create: `unlit/modules/planning/application/logic/structure_rule.py`
- Test: `tests/modules/planning/application/logic/test_structure_rule.py`

The folders `unlit/modules/planning/application/logic/` and `tests/modules/planning/application/logic/` and their
`__init__.py` files already exist (A1a). Do not change them.

`xarch where` answers (verified while planning):
- `unlit/modules/planning/application/logic/structure_rule.py`: part `application/logic/ in module 'planning'`;
  pure functions over the module's domain objects, one file per rule; may import its own module's
  `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; libraries: none; never uses the clock, `open`,
  `print`, `os.environ`, `subprocess` and the like; tested by the unit tier at
  `tests/modules/planning/application/logic/test_structure_rule.py`.

**Interfaces:**
- Consumes (A1a, `unlit/modules/planning/domain/proposal.py`, unchanged): `CardDraft(index, key, title, description,
  parent: str | None, blocked_by: tuple[str, ...], files=(), est_lines=None, kind=None, spec_refs=())` with property
  `path -> "cards[<index>]"`; `Proposal(slug, spec, requirements, cards)` with `card(key) -> CardDraft | None` (first
  card with that key), `level(card) -> "milestone" | "story" | "subtask" | None`, `subtasks -> tuple[CardDraft, ...]`.
  (A1b, `unlit/modules/planning/domain/published.py`, unchanged): `Finding(rule: str, path: str, message: str)`,
  frozen dataclass. (Test builders, `tests/modules/planning/builders.py`, unchanged): `milestone(key="m")`,
  `story(key, blocked_by=(), parent="m")`, `subtask(key, parent, blocked_by=(), **changes)` (defaults
  `files=("unlit/<key>.py",)`, `est_lines=100`, `kind="behavior"`, `spec_refs=()`), `proposal(*cards)` (sets each
  card's `index` to its place).
- Produces: `structure_findings(proposal: Proposal) -> list[Finding]` in
  `unlit.modules.planning.application.logic.structure_rule`. Task 7a's `judge_proposal` will call it first and run
  the other rules only when it returns `[]`.

- [ ] **Step 1: Write the failing tests**

Run first: `uv run xarch where tests/modules/planning/application/logic/test_structure_rule.py` (expected: unit tier,
test of `structure_rule.py`).

Create `tests/modules/planning/application/logic/test_structure_rule.py` with exactly this content:

```python
import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.structure_rule import structure_findings
from unlit.modules.planning.domain.published import Finding

_NO_MILESTONE = "no card has parent null; a proposal has exactly one milestone"


def _finding(path: str, message: str) -> Finding:
    return Finding("STRUCTURE", path, message)


def test_a_well_shaped_proposal_has_no_finding():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), subtask("a2", "a", blocked_by=("a1",)),
                     story("b", blocked_by=("a",)), subtask("b1", "b"), subtask("b2", "b", blocked_by=("b1",)))

    assert structure_findings(given) == []


def test_a_key_used_twice_is_reported_at_the_second_card():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("a"))

    assert structure_findings(given) == [_finding("cards[3].key", '"a" is already the key of cards[1]')]


@pytest.mark.parametrize("given, expected", [
    pytest.param(proposal(story("a"), subtask("a1", "a", kind=None), story("b", parent="zz")),
                 [_finding("cards", _NO_MILESTONE)], id="none"),
    pytest.param(proposal(), [_finding("cards", _NO_MILESTONE)], id="empty"),
    pytest.param(proposal(milestone("m"), story("a"), subtask("a1", "a"), milestone("n")),
                 [_finding("cards[3].parent", 'a second milestone: "m" (cards[0]) already has parent null')], id="two"),
])
def test_a_proposal_needs_exactly_one_milestone(given, expected):
    assert structure_findings(given) == expected


def test_a_milestone_with_a_blocker_is_reported():
    given = proposal(dataclasses.replace(milestone(), blocked_by=("a",)), story("a"), subtask("a1", "a"))

    assert structure_findings(given) == [_finding("cards[0].blocked_by", "the milestone has no blocker")]


def test_a_parent_that_names_no_card_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("b", parent="zz"))

    assert structure_findings(given) == [_finding("cards[3].parent", 'names no card: "zz"')]


def test_a_card_under_a_subtask_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), subtask("deep", "a1"))

    assert structure_findings(given) == [_finding("cards[3].parent", '"a1" is a subtask; no card sits under a subtask')]


@pytest.mark.parametrize("given, expected", [
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a", blocked_by=("zz",)), subtask("a2", "a")),
                 [_finding("cards[2].blocked_by[0]", 'names no card: "zz"')], id="names-no-card"),
    pytest.param(proposal(milestone(), story("a", blocked_by=("a",)), subtask("a1", "a")),
                 [_finding("cards[1].blocked_by[0]", "a card is not blocked by itself")], id="itself"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), story("b", blocked_by=("a", "a")), subtask("b1", "b")),
                 [_finding("cards[3].blocked_by[1]", '"a" is named twice')], id="named-twice"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), story("b", blocked_by=("a1",)), subtask("b1", "b")),
                 [_finding("cards[3].blocked_by[0]", '"a1" is a subtask; a story is blocked only by stories')],
                 id="story-blocked-by-a-subtask"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a", blocked_by=("m",))),
                 [_finding("cards[2].blocked_by[0]", '"m" is a milestone; a subtask is blocked only by subtasks of its story')],
                 id="subtask-blocked-by-the-milestone"),
    pytest.param(proposal(milestone(), story("a", blocked_by=("b",)), subtask("a1", "a"), story("b", parent="zz")),
                 [_finding("cards[1].blocked_by[0]", '"b" is not under the milestone; a story is blocked only by stories'),
                  _finding("cards[3].parent", 'names no card: "zz"')], id="story-blocked-by-a-card-not-placed"),
    pytest.param(proposal(milestone(), story("a"), subtask("a1", "a"), story("b"), subtask("b1", "b", blocked_by=("a1",))),
                 [_finding("cards[4].blocked_by[0]",
                           '"a1" is a subtask of "a"; a subtask is blocked only by subtasks of its story')],
                 id="subtask-blocked-by-a-subtask-of-another-story"),
])
def test_a_blocker_must_be_a_card_of_the_same_level(given, expected):
    assert structure_findings(given) == expected


def test_a_cycle_among_stories_is_reported_with_its_trail():
    given = proposal(milestone(), story("a", blocked_by=("c",)), story("b", blocked_by=("a",)), story("c", blocked_by=("b",)),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"))

    assert structure_findings(given) == [_finding("cards[1].blocked_by", "cycle: a -> c -> b -> a")]


def test_a_cycle_among_a_story_s_subtasks_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a", blocked_by=("a2",)), subtask("a2", "a", blocked_by=("a1",)),
                     subtask("a3", "a"), subtask("a4", "a"))

    assert structure_findings(given) == [_finding("cards[2].blocked_by", "cycle: a1 -> a2 -> a1")]


def test_each_sibling_group_reports_its_own_cycle():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)),
                     subtask("a1", "a", blocked_by=("a2",)), subtask("a2", "a", blocked_by=("a1",)),
                     subtask("b1", "b", blocked_by=("b2",)), subtask("b2", "b", blocked_by=("b1",)))

    assert structure_findings(given) == [_finding("cards[1].blocked_by", "cycle: a -> b -> a"),
                                         _finding("cards[3].blocked_by", "cycle: a1 -> a2 -> a1"),
                                         _finding("cards[5].blocked_by", "cycle: b1 -> b2 -> b1")]


def test_a_story_without_subtasks_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("b"))

    assert structure_findings(given) == [_finding("cards[3]", "the story has no subtask")]


@pytest.mark.parametrize("subtasks, expected", [
    pytest.param((subtask("t1", "s"), subtask("t2", "s")),
                 [_finding("cards[3].blocked_by", '"t1" is already the subtask of "s" with no blocker; subtasks are one chain')],
                 id="two-with-no-blocker"),
    pytest.param((subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",)), subtask("t3", "s", blocked_by=("t1", "t2"))),
                 [_finding("cards[4].blocked_by", "blocked by 2 siblings; a subtask is blocked by exactly one")],
                 id="blocked-by-two-siblings"),
    pytest.param((subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",)), subtask("t3", "s", blocked_by=("t1",))),
                 [_finding("cards[4].blocked_by", '"t1" already blocks "t2"; a subtask blocks at most one sibling')],
                 id="two-blocked-by-the-same-sibling"),
    pytest.param((subtask("t1", "s"),), [], id="one"),
    pytest.param((subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",)), subtask("t3", "s", blocked_by=("t2",))), [],
                 id="a-path-in-file-order"),
    pytest.param((subtask("t3", "s", blocked_by=("t2",)), subtask("t1", "s"), subtask("t2", "s", blocked_by=("t1",))), [],
                 id="a-path-shuffled"),
])
def test_a_story_s_subtasks_are_one_chain(subtasks, expected):
    assert structure_findings(proposal(milestone(), story("s"), *subtasks)) == expected


def test_a_group_with_a_bad_blocker_draws_no_chain_finding():
    given = proposal(milestone(), story("s"), subtask("t1", "s"), subtask("t2", "s", blocked_by=("zz",)), subtask("t3", "s"))

    assert structure_findings(given) == [_finding("cards[3].blocked_by[0]", 'names no card: "zz"')]


def test_a_subtask_without_kind_or_est_lines_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a", kind=None, est_lines=None))

    assert structure_findings(given) == [_finding("cards[2].est_lines", "missing; a subtask has est_lines"),
                                         _finding("cards[2].kind", "missing; a subtask has a kind")]


@pytest.mark.parametrize("card, expected", [
    pytest.param(dataclasses.replace(story("a"), files=("unlit/a.py",)), _finding("cards[1].files", "a story has no files"),
                 id="story-files"),
    pytest.param(dataclasses.replace(story("a"), est_lines=10), _finding("cards[1].est_lines", "a story has no est_lines"),
                 id="story-est-lines"),
    pytest.param(dataclasses.replace(story("a"), kind="docs"), _finding("cards[1].kind", "a story has no kind"), id="story-kind"),
    pytest.param(dataclasses.replace(story("a"), spec_refs=("V3",)), _finding("cards[1].spec_refs", "a story has no spec_refs"),
                 id="story-spec-refs"),
    pytest.param(dataclasses.replace(milestone(), kind="docs"), _finding("cards[0].kind", "a milestone has no kind"),
                 id="milestone-kind"),
])
def test_a_story_or_milestone_with_a_subtask_field_is_reported(card, expected):
    cards = {"m": milestone(), "a": story("a")} | {card.key: card}

    assert structure_findings(proposal(*cards.values(), subtask("a1", "a"))) == [expected]


def test_a_loop_of_parents_is_reported():
    given = proposal(milestone(), story("a"), subtask("a1", "a"), story("x", parent="y"), story("y", parent="x"),
                     story("z", parent="z"))

    assert structure_findings(given) == [_finding("cards[3].parent", '"y" is not under the milestone'),
                                         _finding("cards[4].parent", '"x" is not under the milestone'),
                                         _finding("cards[5].parent", '"z" is not under the milestone')]


def test_a_blocker_with_a_duplicated_key_resolves_to_the_first_card():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("a", blocked_by=("b",)),
                     subtask("a1", "a"), subtask("b1", "b"))

    assert structure_findings(given) == [_finding("cards[3].key", '"a" is already the key of cards[1]')]


def test_a_long_chain_of_subtasks_is_walked_to_its_end():
    keys = [f"t{place}" for place in range(1500)]
    chain = [subtask(keys[0], "s")] + [subtask(key, "s", blocked_by=(before,)) for before, key in zip(keys, keys[1:])]
    closed = [dataclasses.replace(chain[0], blocked_by=(keys[-1],)), *chain[1:]]

    assert structure_findings(proposal(milestone(), story("s"), *chain)) == []
    assert structure_findings(proposal(milestone(), story("s"), *closed)) == [
        _finding("cards[2].blocked_by", "cycle: " + " -> ".join([keys[0], *reversed(keys[1:]), keys[0]]))]


def test_findings_come_in_the_file_order_of_the_card_at_fault():
    given = proposal(dataclasses.replace(milestone(), kind="docs"),
                     dataclasses.replace(story("a", blocked_by=("zz",)), files=("unlit/a.py",)),
                     subtask("a1", "a", est_lines=None),
                     story("a"),
                     dataclasses.replace(story("b"), kind="docs"),
                     story("a", parent="zz"))

    assert structure_findings(given) == [
        _finding("cards[0].kind", "a milestone has no kind"),
        _finding("cards[1].blocked_by[0]", 'names no card: "zz"'),
        _finding("cards[1].files", "a story has no files"),
        _finding("cards[2].est_lines", "missing; a subtask has est_lines"),
        _finding("cards[3].key", '"a" is already the key of cards[1]'),
        _finding("cards[4]", "the story has no subtask"),
        _finding("cards[4].kind", "a story has no kind"),
        _finding("cards[5].key", '"a" is already the key of cards[1]'),
        _finding("cards[5].parent", 'names no card: "zz"'),
    ]
```

Notes for the engineer: every test compares the whole list with `==`, so the paths, the exact messages and the order
are pinned. The table of `test_a_story_or_milestone_with_a_subtask_field_is_reported` builds its cards with a dict
keyed by `card.key`, so the row's card replaces the plain `milestone()` or `story("a")` at the same place; the table
body stays free of `if`/`for`. Keys and indexes in the expectations follow `proposal(...)`'s argument order
(`cards[0]` is the first argument).

- [ ] **Step 2: Run the test file to verify it fails**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_structure_rule.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.structure_rule'`.

- [ ] **Step 3: Write the implementation**

Run first: `uv run xarch where unlit/modules/planning/application/logic/structure_rule.py` (expected: as above).

Create `unlit/modules/planning/application/logic/structure_rule.py` with exactly this content:

```python
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding

_RULE = "STRUCTURE"
_ORDER = ("", ".key", ".parent", ".blocked_by[]", ".blocked_by", ".files", ".est_lines", ".kind", ".spec_refs")
_WHAT = {"milestone": "a milestone", "story": "a story", "subtask": "a subtask", None: "not under the milestone"}
_ONLY = {"story": "a story is blocked only by stories", "subtask": "a subtask is blocked only by subtasks of its story"}
_SUBTASK_FIELDS = {"files": (), "est_lines": None, "kind": None, "spec_refs": ()}

type _Entry = tuple[int, int, int, Finding]


def structure_findings(proposal: Proposal) -> list[Finding]:
    """Every breach of the rule STRUCTURE by `proposal`, in the file order of the card at fault; `[]` when its shape
    is accepted.

    A proposal has one milestone (`parent` null, no blocker), stories under it, and subtasks under the stories; a story
    is blocked only by stories and a subtask only by subtasks of its own story, with no cycle; a story's subtasks form
    one plain chain; only a subtask carries `files`, `est_lines`, `kind` and `spec_refs`, and it has a `kind` and
    `est_lines`. With no milestone the result is the one finding at `cards`. Within one card the findings come in the
    order `cards[i]`, `.key`, `.parent`, `.blocked_by[j]`, `.blocked_by`, `.files`, `.est_lines`, `.kind`, `.spec_refs`.
    A key resolves to its first card. It raises nothing for any `Proposal`.
    """
    if all(card.parent is not None for card in proposal.cards):
        return [Finding(_RULE, "cards", "no card has parent null; a proposal has exactly one milestone")]
    found = _card_findings(proposal)
    for group in _groups(proposal):
        group_found, edges = _blocker_findings(proposal, group)
        cycle = _first_cycle(group, edges)
        found += group_found + ([_cycle_finding(group, cycle)] if cycle else [])
        if proposal.level(group[0]) == "subtask" and not group_found and not cycle:
            found += _chain_findings(group, edges)
    return [finding for *_, finding in sorted(found, key=lambda entry: entry[:3])]


def _at(card: CardDraft, field: str, message: str, entry: int = 0) -> _Entry:
    return card.index, _ORDER.index(field), entry, Finding(_RULE, card.path + field.replace("[]", f"[{entry}]"), message)


def _card_findings(proposal: Proposal) -> list[_Entry]:
    found: list[_Entry] = []
    first_of_key: dict[str, int] = {}
    milestone: CardDraft | None = None
    for card in proposal.cards:
        if card.key in first_of_key:
            found.append(_at(card, ".key", f'"{card.key}" is already the key of cards[{first_of_key[card.key]}]'))
        first_of_key.setdefault(card.key, card.index)
        if card.parent is None:
            found += _milestone_findings(card, milestone)
            milestone = milestone or card
        else:
            found += _parent_findings(proposal, card)
        found += _field_findings(proposal, card)
    return found


def _milestone_findings(card: CardDraft, earlier: CardDraft | None) -> list[_Entry]:
    found: list[_Entry] = []
    if earlier is not None:
        found.append(_at(card, ".parent", f'a second milestone: "{earlier.key}" ({earlier.path}) already has parent null'))
    if card.blocked_by:
        found.append(_at(card, ".blocked_by", "the milestone has no blocker"))
    return found


def _parent_findings(proposal: Proposal, card: CardDraft) -> list[_Entry]:
    parent = proposal.card(card.parent or "")
    if parent is None:
        return [_at(card, ".parent", f'names no card: "{card.parent}"')]
    level = proposal.level(parent)
    if level == "subtask":
        return [_at(card, ".parent", f'"{card.parent}" is a subtask; no card sits under a subtask')]
    if level is None:
        return [_at(card, ".parent", f'"{card.parent}" is not under the milestone')]
    return []


def _field_findings(proposal: Proposal, card: CardDraft) -> list[_Entry]:
    level = proposal.level(card)
    if level == "subtask":
        return ([_at(card, ".est_lines", "missing; a subtask has est_lines")] if card.est_lines is None else []) + (
            [_at(card, ".kind", "missing; a subtask has a kind")] if card.kind is None else [])
    if level is None:
        return []
    found = [_at(card, f".{name}", f"a {level} has no {name}")
             for name, empty in _SUBTASK_FIELDS.items() if getattr(card, name) != empty]
    if level == "story" and not any(each.parent == card.key for each in proposal.subtasks):
        found.append(_at(card, "", "the story has no subtask"))
    return found


def _groups(proposal: Proposal) -> list[tuple[CardDraft, ...]]:
    groups: dict[str | None, list[CardDraft]] = {}
    for card in proposal.cards:
        level = proposal.level(card)
        if level in ("story", "subtask"):
            groups.setdefault(card.parent if level == "subtask" else None, []).append(card)
    return [tuple(group) for group in groups.values()]


def _blocker_findings(proposal: Proposal, group: tuple[CardDraft, ...]) -> tuple[list[_Entry], dict[int, tuple[int, ...]]]:
    found: list[_Entry] = []
    edges: dict[int, tuple[int, ...]] = {}
    for card in group:
        targets: list[int] = []
        for entry, key in enumerate(card.blocked_by):
            target = proposal.card(key)
            message = _blocker_message(proposal, card, entry, key, target)
            if message is not None:
                found.append(_at(card, ".blocked_by[]", message, entry))
            elif target is not None:
                targets.append(target.index)
        edges[card.index] = tuple(targets)
    return found, edges


def _blocker_message(proposal: Proposal, card: CardDraft, entry: int, key: str, target: CardDraft | None) -> str | None:
    if target is None:
        return f'names no card: "{key}"'
    if key == card.key:
        return "a card is not blocked by itself"
    if key in card.blocked_by[:entry]:
        return f'"{key}" is named twice'
    level = proposal.level(card)
    if proposal.level(target) != level:
        return f'"{key}" is {_WHAT[proposal.level(target)]}; {_ONLY[level or "story"]}'
    if level == "subtask" and target.parent != card.parent:
        return f'"{key}" is a subtask of "{target.parent}"; {_ONLY[level]}'
    return None


def _first_cycle(group: tuple[CardDraft, ...], edges: dict[int, tuple[int, ...]]) -> list[int]:
    done: set[int] = set()
    for start in (card for card in group if card.index not in done):
        trail = [start.index]
        pending = [iter(edges[start.index])]
        while pending:
            following = next(pending[-1], None)
            if following is None:
                done.add(trail.pop())
                pending.pop()
            elif following in trail:
                return trail[trail.index(following):] + [following]
            elif following not in done:
                trail.append(following)
                pending.append(iter(edges[following]))
    return []


def _cycle_finding(group: tuple[CardDraft, ...], cycle: list[int]) -> _Entry:
    by_index = {card.index: card for card in group}
    trail = " -> ".join(by_index[index].key for index in cycle)
    return _at(by_index[cycle[0]], ".blocked_by", f"cycle: {trail}")


def _chain_findings(group: tuple[CardDraft, ...], edges: dict[int, tuple[int, ...]]) -> list[_Entry]:
    found: list[_Entry] = []
    root: CardDraft | None = None
    blocks: dict[int, CardDraft] = {}
    for card in group:
        blockers = edges[card.index]
        if not blockers and root is None:
            root = card
        elif not blockers and root is not None:
            found.append(_at(card, ".blocked_by", f'"{root.key}" is already the subtask of "{card.parent}" with no blocker; '
                             "subtasks are one chain"))
        elif len(blockers) > 1:
            found.append(_at(card, ".blocked_by", f"blocked by {len(blockers)} siblings; a subtask is blocked by exactly one"))
        elif blockers[0] in blocks:
            found.append(_at(card, ".blocked_by", f'"{card.blocked_by[0]}" already blocks "{blocks[blockers[0]].key}"; '
                             "a subtask blocks at most one sibling"))
        else:
            blocks[blockers[0]] = card
    return found
```

How it maps to the spec, for review:
- `_ORDER` is the order of paths within one card (spec 3.8); `_at` builds the path (`.blocked_by[]` becomes
  `.blocked_by[<j>]`) and the sort key `(card.index, rank, j)`. `sorted` is stable, so two findings at one path keep
  the order they were added in (3.5 before 3.6).
- No milestone (3.3 first table): the early return, before any other check.
- `_card_findings` (3.3 second table, 3.6 first table, 3.7): one pass in file order. A card that is not placed gets
  its `.parent` finding (and a `.key` finding if its key is a duplicate) and nothing else, because
  `_field_findings` returns `[]` for level `None` and `_groups` leaves it out.
- `_groups` (3.2 "sibling group"): all placed stories form one group, keyed `None`; placed subtasks are grouped by
  `parent`; a `dict` keeps the groups in the file order of their first card.
- `_blocker_message` (3.4): the rows of the table in order; the first match is the entry's one finding. An entry
  with no finding is a sibling edge to `target.index`.
- `_first_cycle` (3.5): depth first from each card of the group in file order, following entries in their order,
  with an explicit stack of iterators; `done` holds cards fully walked without reaching the trail (skipping them never
  hides a cycle). It returns the trail from the card reached twice back to itself, or `[]`.
- `_chain_findings` (3.6 second table): only for a subtask group with no 3.4 finding and no cycle, so every entry is
  a sibling edge and `card.blocked_by[0]` is the key of `blockers[0]`.

- [ ] **Step 4: Run the test file to verify it passes**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_structure_rule.py`
Expected: `36 passed`.

- [ ] **Step 5: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`. If `no-duplicates` names `structure_rule.py` and `assert_no_blocker_cycles.py`, or any
`fix:` line asks for a change outside these two files: stop and escalate (Global Constraints). Do not run
`uv run pytest -q -n 4` or a folder of tests.

- [ ] **Step 6: Check the size**

Run: `git add -N unlit/modules/planning/application/logic/structure_rule.py tests/modules/planning/application/logic/test_structure_rule.py && git diff --stat`
Expected: 381 inserted lines in the two files (295 non-blank), as measured while planning. If it is
clearly more, stop and escalate (Global Constraints).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/planning/application/logic/structure_rule.py tests/modules/planning/application/logic/test_structure_rule.py
git commit -m "planning: the structure rule of a proposal" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -m "Plan-Hash: <the hash the run's commit step gives>"
```

(If the run's commit step writes the commit and its trailers itself, let it; do not commit twice.)

---

## Self-review against the spec

**Spec coverage.**
- 0 (step limit): first line of this file; Global Constraints; Steps 2, 4, 5 run only the named file, ruff, xarch.
- 3.1 (files, places): Task 1 Files and `xarch where` answers.
- 3.2 (signature, pure, never raises, rule `STRUCTURE`): `structure_findings`; iterative walk; Review Focus 1, 5.
- 3.3 no milestone: `test_a_proposal_needs_exactly_one_milestone` rows `none` (other cards broken too, one finding),
  `empty`.
- 3.3 duplicate key: `test_a_key_used_twice_is_reported_at_the_second_card`; also cards 3 and 5 of the order test.
- 3.3 second milestone: row `two`. Milestone with a blocker: `test_a_milestone_with_a_blocker_is_reported`.
- 3.3 parent names no card / is a subtask / not under the milestone: `test_a_parent_that_names_no_card_is_reported`,
  `test_a_card_under_a_subtask_is_reported`, `test_a_loop_of_parents_is_reported` (with the self-parent card).
- 3.4 every row and both `<what>`/`<suffix>` forms: `test_a_blocker_must_be_a_card_of_the_same_level` rows
  `names-no-card`, `itself`, `named-twice`, `story-blocked-by-a-subtask`, `subtask-blocked-by-the-milestone`,
  `story-blocked-by-a-card-not-placed`, `subtask-blocked-by-a-subtask-of-another-story`.
- 3.5 cycles, trail and the PP example: `test_a_cycle_among_stories_is_reported_with_its_trail` (`a -> c -> b -> a`),
  `test_a_cycle_among_a_story_s_subtasks_is_reported`, `test_each_sibling_group_reports_its_own_cycle`; self-block
  is no cycle: row `itself` gives only the 3.4 finding.
- 3.6 story with no subtask: `test_a_story_without_subtasks_is_reported`. Chain rows and the passing shapes:
  `test_a_story_s_subtasks_are_one_chain`; skipped after a 3.4 finding or a cycle:
  `test_a_group_with_a_bad_blocker_draws_no_chain_finding`, `test_a_cycle_among_a_story_s_subtasks_is_reported`
  (`a3`, `a4` both rootless, yet no chain finding). Stories may form any acyclic graph: the well-shaped test and the
  duplicated-key test have stories with zero or one blocker and draw no chain finding; the chain checks are never run
  on the story group (`proposal.level(group[0]) == "subtask"`).
- 3.7 subtask fields: `test_a_subtask_without_kind_or_est_lines_is_reported`,
  `test_a_story_or_milestone_with_a_subtask_field_is_reported` (four fields on a story, one on the milestone).
- 3.8 order: `test_findings_come_in_the_file_order_of_the_card_at_fault` (the blocker finding of card 1 is produced
  after the per-card pass, and `cards[4]` sorts before `cards[4].kind`).
- 4 (no error path): no `raise` in the file; Review Focus 1, 2, 5.
- 5 tests 1 to 14: all present with the spec's names; test 13 also carries the self-parent card (Review Focus 5).
- 6 out of scope: Global Constraints "Change no other file" and the escalation rule for `no-duplicates`.
- 7 size: Global Constraints and Step 6, with the measured count.
- 8 commit: Step 7.

**Placeholder scan.** No "TBD", no "similar to"; both files are given in full. The only angle-bracket text is the
`Plan-Hash` value, which the run's commit step supplies.

**Type consistency.** `structure_findings(proposal: Proposal) -> list[Finding]` in the Interfaces, the test import
and the file agree; `Finding` is imported from `unlit.modules.planning.domain.published`; the builders' names and
keyword `parent=`, `blocked_by=`, `kind=`, `est_lines=` match `builders.py`.

**Dry run.** Both files were written into this worktree while planning, then removed: the test file failed on the
import before the implementation existed, and with it gave `36 passed`, `ruff check` `All checks passed!` and
`xarch check --strict` `OK: no violations`.
<!-- task-pipeline: validated -->
