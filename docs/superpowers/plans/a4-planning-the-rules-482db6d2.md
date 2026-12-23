STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# Spec (prepended verbatim from `docs/superpowers/specs/a4-planning-the-rules-482db6d2.md`)

## A4 planning: the rules OVERLAP and DOCS-AFTER-CODE: design

Card `482db6d2` (milestone M10 `unlit plan` v2, story S "sharing and coverage"). It is the parent plan's Task 4 (A4).
Story A (cards A1a `71e535c0`, A1b `59e54484`) made `domain/proposal.py`, `domain/published.py`,
`application/logic/read_proposal.py` and `tests/modules/planning/builders.py`; this card consumes them and changes
none of them. Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent
plan: `docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's
tree; read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch
head.

### 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/`, `tests/modules/planning/` or
`tests/modules/planning/application/logic/`. A step has a 30-minute limit, and the whole suite with the run's temp
folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the three test files
this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_reach.py tests/modules/planning/application/logic/test_overlap_rule.py tests/modules/planning/application/logic/test_docs_after_code_rule.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22) or the closing steps of every task (PP lines 98-100, "Gates:
`uv run pytest -q -n 4` ...") or PP Task 4 Step 4 (PP line 285, "Gates") say to run more than that, this section wins.

### 1. Goal

Two rules about files shared between cards, and the reach helpers they and later cards walk with:

- **OVERLAP** (PV2 **V6**, line 49; row at PV2 line 161): two stories that can run at the same time name no file in
  common, so no conflict waits for the integrate step.
- **DOCS-AFTER-CODE** (PV2 **V7**, line 50; row at PV2 line 162): a `docs` subtask comes after every card of another
  kind that names one of its files, so the documentation describes code that exists.
- **reach** (PP Task 4 Interfaces, PP lines 259-263): `blockers_of` and `in_order`, the dependency walk over
  `blocked_by` that both rules use and that Task 6 (metrics, PP line 316) and Task 9a (the steps of an apply, PP
  line 459) consume.

### 2. Inherited constraints

- PV2 section 6, lines 151-152: every rule is one pure function in `planning/application/logic/`, one file per rule,
  from a `Proposal` to a list of `Finding(rule, path, message)`.
- PV2 section 6, lines 152-154: `judge_proposal` (Task 7, not this card) runs STRUCTURE first and runs the other rules
  only when STRUCTURE reports nothing. So these functions are called only on a proposal STRUCTURE accepted (PP line
  263). STRUCTURE (Task 2, story R) runs beside this card and does not exist in this worktree; see 3.5.
- PV2 line 161 (OVERLAP): "Two stories with no dependency path between them (neither is reached from the other over
  `blocked_by`) name no file in common. The finding names the two stories and the file and says: add a `blocked_by`
  edge between the stories or merge them. The composition root is not exempt."
- PV2 line 162 (DOCS-AFTER-CODE): "A `docs` subtask comes after the code it names: for each file it names that a
  subtask of another kind also names, that subtask is earlier in the same chain or in a story the `docs` card's story
  is blocked by, directly or through others."
- PV2 section 6 decision, lines 178-182: OVERLAP contradicts today's `setup-milestone` prose on purpose; stories that
  touch `unlit/bootstrap/app.py` are serialized by the rule, and that is accepted. This card implements the rule; the
  handover note that states the contradiction is Task 13 (V15, PV2 lines 63-64), not this card.
- PV2 section 12 **Q3**, lines 282-285: DOCS-AFTER-CODE reads `files`. A `docs` card lists the code files it documents
  beside the pages it writes; a `docs` card that names only its pages is not held back by this rule. The old
  `spec_refs` reading is not used.
- PV2 section 5, lines 134-137: a story's level comes from `parent`; subtasks carry `files`, `est_lines`, `kind`
  (`behavior`, `docs`, `config`, `refactor`), `spec_refs`; a milestone or a story carries none of them. PV2 lines
  129-131: a story's subtasks are ordered by their `blocked_by` (no implicit chain by position).
- PV2 section 5, line 147: paths look like `cards[2].files[0]`.
- PV2 section 10, lines 246-248: every file is reached by a test of its tier; `application/logic/` is unit tier.
- PV2 section 10, lines 254-255, and PP Task 4 guard wiring: a function `no-twins` or `no-duplicates` reports as a copy
  of one in another module is not renamed to pass; the card stops and escalates.
- PP "Global Constraints", lines 19-40: no Pydantic in `unlit/modules/planning/`; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; temporary files only under `tmp_path` or the
  sandbox; no test asserts on the wall clock; the limits live once in `planning/domain/limits.py` (not used here).
- PP lines 94-96: stories R and S share no file; neither changes `tests/modules/planning/builders.py`, a package file
  (`__init__.py`) or a file of story A. This card changes none of them.

### 3. Behavior

#### 3.1 The files and where they live

| New file | `uv run xarch where` answer |
|---|---|
| `unlit/modules/planning/application/logic/reach.py` | `application/logic/ in module 'planning'`; may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no libraries; no clock and no I/O; unit tier, `tests/modules/planning/application/logic/test_reach.py` |
| `unlit/modules/planning/application/logic/overlap_rule.py` | same part and limits; unit tier, `tests/modules/planning/application/logic/test_overlap_rule.py` |
| `unlit/modules/planning/application/logic/docs_after_code_rule.py` | same part and limits; unit tier, `tests/modules/planning/application/logic/test_docs_after_code_rule.py` |

The implementer runs `uv run xarch where <path>` before creating each file and confirms that answer. The standard
library (`collections.abc`, `dataclasses`) is allowed; no third-party import.

#### 3.2 `blockers_of(proposal: Proposal) -> dict[str, frozenset[str]]` (reach.py)

- The keys of the result are the distinct keys of `proposal.cards`, every level (milestone, stories, subtasks).
- The value for key `k` is every key reached from `k` over `blocked_by`, directly or through other cards: if `c` is
  blocked by `b` and `b` by `a`, `blockers_of(p)["c"] == frozenset({"b", "a"})`. A card with no `blocked_by` maps to
  `frozenset()`.
- A card does not reach itself unless a cycle leads back to it (STRUCTURE refuses cycles; the function still ends).
- Totality (PV2 `Proposal` docstring: "every method answers for such a proposal without raising"): the function never
  raises and always ends. A `blocked_by` entry that names no card is in the set and is not followed further. When two
  cards share a key, the edges of the first one (`proposal.card(key)`) are followed. A cycle ends the walk.
- Pure: the same proposal gives an equal result; the proposal is not changed.

#### 3.3 `in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]` (reach.py)

- The result holds exactly the cards of `cards`, each once, with every card placed after each card of `cards` it is
  blocked by, directly or through others (reach from `blockers_of`, so a blocker reached through a card outside
  `cards` still comes first).
- Among cards whose order the blockers do not decide, the lower `index` (file order) comes first. So for a story's
  subtasks it gives the chain whatever their file order; for the stories it gives a dependency order.
- Totality: it never raises and always ends; cards on a cycle (which STRUCTURE refuses) come last, in file order.
- `cards == ()` gives `()`.

#### 3.4 `overlap_findings(proposal: Proposal) -> list[Finding]`, rule `"OVERLAP"` (overlap_rule.py)

- The stories are `proposal.stories`. A story names a file when one of its subtasks (`proposal.children(story.key)`)
  has it in `files`.
- Two stories are **joined** when one key is in the other's `blockers_of` set: a direct edge or a path through other
  stories. Two stories under one common blocker, with no edge between them, are **not** joined (siblings).
- For every pair of stories that are not joined and every file both name, there is exactly one finding:
  - `rule == "OVERLAP"`;
  - `path` is the place of the file entry in the **later** story (the story with the higher `index`):
    `f"{subtask.path}.files[{j}]"`, where `subtask` is the first subtask of that story in file order that names the
    file and `j` is the first place of the file in that subtask's `files`. So a file named by two subtasks of the later
    story is still one finding;
  - `message` is exactly
    `f'stories "{earlier.key}" and "{later.key}" both name {file} with no blocked_by path between them; add a blocked_by edge between the stories or merge them'`.
    It names both stories and the file and ends with `add a blocked_by edge between the stories or merge them`
    (PV2 line 161).
- A file named by several subtasks of one story is never a finding. Stories that are joined may share any file.
- `unlit/bootstrap/app.py` (the composition root) and every other path are judged alike: no exemption (PV2 line 161).
- Order of the findings: by later story in file order, then by earlier story in file order, then by the place of the
  file's first entry in the later story (subtask in file order, then `j`). With three unrelated stories naming one file,
  three findings (one per pair).
- No story or no shared file gives `[]`. The function never raises.

#### 3.5 `docs_after_code_findings(proposal: Proposal) -> list[Finding]`, rule `"DOCS-AFTER-CODE"` (docs_after_code_rule.py)

- A **docs card** is a subtask (`proposal.subtasks`) with `kind == "docs"`. A **code card** is any other subtask
  (`kind != "docs"`).
- For each docs card `d`, each place `j` in `d.files` and each code card `c` (other than `d`) whose `files` contain
  `d.files[j]`, `d` **follows** `c` when either:
  - `c` is earlier in the same chain: `c.parent == d.parent` and `c.key in blockers_of(p)[d.key]`; or
  - `c`'s story is a story `d`'s story is blocked by, directly or through others:
    `c.parent in blockers_of(p)[d.parent]`.
- When `d` does not follow `c`, there is one finding:
  - `rule == "DOCS-AFTER-CODE"`;
  - `path == f"{d.path}.files[{j}]"` (the docs card's entry);
  - `message` is exactly `f'docs card "{d.key}" names {file}, which "{c.key}" also names, and does not follow it; it must follow "{c.key}"'`.
- So one finding per (docs card entry, code card it fails to follow). Reported: a code card later in the same chain; a
  code card in a story beside the docs card's story (no path); a code card in a story that the docs card's story
  blocks.
- Two docs cards that share a page are not judged against each other (PV2 line 162: "a subtask of another kind").
- A docs card whose files no code card names ("names only its own pages", PV2 Q3) gives no finding.
- Order of the findings: docs cards in file order, then `j`, then code cards in file order.
- Never raises: a parent or key missing from the `blockers_of` map counts as an empty set.

#### 3.6 What the three functions share

- No function reads or writes anything; none takes a port, the clock or the disk.
- They depend only on `planning/domain/proposal.py` (`Proposal`, `CardDraft`), `planning/domain/published.py`
  (`Finding`) and, for the two rules, `reach.blockers_of`.

### 4. Tests

All three files are **unit tier** (PV2 lines 246-248; `xarch where` in 3.1): they test pure functions of
`application/logic/` on proposals built in memory with `tests/modules/planning/builders.py` (`milestone`, `story`,
`subtask(..., files=..., kind=...)`, `proposal`). No port, no `wired_app`, no fake, no mock, no temporary file is
needed: the functions have no edge. A test asserts the whole result (`==` on the full list of `Finding` values or on
the full tuple of keys), so the exact path and message are pinned. These are not use-case tables (there is no
`Result` union), so plain test functions are used; a `pytest.param` table with `id`s is allowed where rows share a
shape, with no `if`/`for`/`while`/`match`/`try` in the test body.

#### 4.1 `tests/modules/planning/application/logic/test_reach.py`

| Test | Proves |
|---|---|
| `test_blockers_are_followed_through_other_cards` | `c` blocked by `b`, `b` by `a`: `blockers_of` gives `c -> {b, a}`, `b -> {a}`, `a -> {}`, and an entry for every other key of the proposal (the milestone, the stories). (3.2) |
| `test_in_order_puts_blockers_first_and_keeps_file_order_otherwise` | Subtasks written out of chain order (e.g. file order `t3, t1, t2, x` with chain `t1 <- t2 <- t3` and `x` unblocked): the result places every blocker first and keeps file order among the rest; the keys of the result are asserted as one tuple. (3.3) |

#### 4.2 `tests/modules/planning/application/logic/test_overlap_rule.py`

| Test | Proves |
|---|---|
| `test_stories_with_disjoint_files_pass` | Two unrelated stories, no common file: `[]`. |
| `test_two_unrelated_stories_sharing_a_file_are_reported_once` | Stories `a`, `b`, no edge, one common file, which the later story names in two of its subtasks: exactly one finding, at the first entry in `b`, with the exact message of 3.4. |
| `test_stories_joined_by_an_edge_may_share_a_file` | `b` blocked by `a`, common file: `[]`. |
| `test_stories_joined_through_a_third_may_share_a_file` | `c` blocked by `b`, `b` by `a`; `a` and `c` share a file: `[]`. |
| `test_siblings_under_one_blocker_sharing_a_file_are_reported` | `b` and `c` both blocked by `a`, no edge between them, common file: one finding, at the entry in `c`, naming `b` and `c`. |
| `test_a_file_shared_inside_one_story_is_not_reported` | Two subtasks of one story name one file: `[]`. |
| `test_the_composition_root_is_not_exempt` | `unlit/bootstrap/app.py` in two unrelated stories: one finding for that path. |

#### 4.3 `tests/modules/planning/application/logic/test_docs_after_code_rule.py`

| Test | Proves |
|---|---|
| `test_a_docs_card_after_the_code_in_its_chain_passes` | Story `s`: code `c` then docs `d` blocked by `c`, `d` names `c`'s file and its page: `[]`. |
| `test_a_docs_card_before_the_code_in_its_chain_is_reported` | Story `s`: docs `d` first, code `c` blocked by `d`, both name one file: one finding at `d`'s entry for that file, exact message naming `c`. |
| `test_a_docs_card_in_a_story_blocked_by_the_code_s_story_passes` | Code in story `a`, docs in story `b` blocked by `a`: `[]`; and through a third story (`c` blocked by `b`, `b` by `a`, docs in `c`): `[]`. |
| `test_a_docs_card_in_a_story_beside_the_code_is_reported` | Code in story `a`, docs in story `b`, no path: one finding at the docs card's entry naming the code card. |
| `test_a_docs_card_that_names_only_its_own_pages_passes` | A docs card whose files no code card names, beside unrelated code: `[]`. |
| `test_two_docs_cards_sharing_a_page_are_not_judged` | Two docs cards in unrelated stories (or in either order of one chain) name one page, no code card names it: `[]`. |

#### 4.4 Run

Only the three files of section 0, `uv run ruff check` and `uv run xarch check --strict`. Before Step 3 (implement),
the three files fail on the import of the missing modules.

### 5. Size

About 250 lines (PP line 251): roughly 120 lines of code in the three modules and 130-150 lines of tests. If the
count clearly passes 300 lines, or a step nears 30 minutes, **stop and escalate** with the split point
`docs_after_code_rule.py` with its test (PP line 251); do not split on your own and do not take in work of another
card.

### 6. Guards and order of work

- Order: `reach.py` with `test_reach.py` first (the rules import it), then `overlap_rule.py` with its test, then
  `docs_after_code_rule.py` with its test. One commit for the card, line:
  `planning: stories that can run together share no file, docs cards follow their code`.
- `dead-code` (strict): each new file is reached by its unit test (3.1). No port, no service, no wiring in
  `bootstrap/`: `judge_proposal` (Task 7) is what will call the rules.
- `no-duplicates` (`architecture/unlit/unlit.yaml` line 376, `min_statements: 4`) may compare the reach walk with
  `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` (a depth-first walk with a visiting/done state)
  or `_blockers` in `runs/application/logic/story_blockers.py`. Write a plain iterative closure over `blocked_by`
  (a work list and a seen set), not a recursive visiting/done walk. If the guard still reports a copy and its `fix:`
  line would change `runs` or `kernel`: **STOP AND ESCALATE** (card text; PV2 lines 254-255). Never rename, pad or move
  code to pass a guard; never loosen the profile, a guard, a gate or an existing test.
- `no-comments`: no `#` comments in the new files. Docstrings state the contract of 3.2-3.5 only.

### 7. Out of scope

- The rule COVERAGE (Task 5, the next card of story S) and the metrics `critical_path`, `story_levels`, `lanes` and
  `PlanMetrics` (Task 6). Task 6 and Task 9a consume `in_order`; this card does not write their code or tests.
- The rules of story R: STRUCTURE (Task 2), FILES and SIZE (Task 3), and `planning/domain/limits.py`. This card does
  not check keys, parents, chains, kinds or paths; it assumes STRUCTURE accepted the proposal and only stays total
  otherwise.
- `judge_proposal`, the verdict and every use case, port, service, adapter, command and contract (Tasks 7 to 12).
- The handover note and the project documentation that state the contradiction with `setup-milestone` (Task 13, V15).
- Any change to `tests/modules/planning/builders.py`, a package file (`__init__.py`), a file of story A
  (`domain/proposal.py`, `domain/published.py`, `domain/errors.py`, `application/logic/read_proposal.py` and its test),
  the modules `runs`, `runstore`, `workflow`, `kernel`, the profile, `tests/architecture/`, or the `am` recordings.

---

# A4 planning: the rules OVERLAP and DOCS-AFTER-CODE Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two pure rules over a `Proposal`, `overlap_findings` (OVERLAP, PV2 V6) and `docs_after_code_findings`
(DOCS-AFTER-CODE, PV2 V7), plus the reach helpers `blockers_of` and `in_order` they and later cards walk with.

**Architecture:** Three files in `unlit/modules/planning/application/logic/`, one pure function per rule. `reach.py`
computes, for every card key, the set of keys it reaches over `blocked_by` with an iterative work list and a seen set
(no recursion, so it always ends and never raises), and orders cards with a greedy "lowest index that waits on nobody
left" loop. The two rules call `blockers_of` once each and return `list[Finding]`. Three unit-tier test files build
proposals in memory with `tests/modules/planning/builders.py`; no port, no fake, no file.

**Tech Stack:** Python 3.13, `collections.abc`, frozen `dataclasses` (A1a's `CardDraft`, `Proposal`; A1b's
`Finding`), pytest, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a4-planning-the-rules-482db6d2.md` (prepended above; card `482db6d2`; parent spec
and plan on branch `docs/unlit-plan-v2-spec`, read with `git show docs/unlit-plan-v2-spec:<path>`).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, never run a whole folder (`tests/`, `tests/modules/`,
  `tests/modules/planning/`, `tests/modules/planning/application/logic/`). Run only
  `uv run pytest -q tests/modules/planning/application/logic/test_reach.py tests/modules/planning/application/logic/test_overlap_rule.py tests/modules/planning/application/logic/test_docs_after_code_rule.py`
  (or a subset of these three files), `uv run ruff check` and `uv run xarch check --strict`. This wins over any "run
  the gates" line elsewhere, PP's included.
- At most about 300 changed lines. Measured on a dry run while planning: 304 (127 code, 177 tests), all three tests
  files green, ruff and `xarch check --strict` clean. If the count clearly passes 300 (say over 330), stop and escalate
  with the split point `docs_after_code_rule.py` with its test; do not split on your own, do not trim tests.
- Run `uv run xarch where <path>` before creating each new file; the expected answer for all three is
  `part: application/logic/ in module 'planning'`, `may import: its own module's application/logic/ and domain/,
  kernel/, kernel/logic/`, `libraries: none`, `tested by: unit tier: tests/modules/planning/application/logic/test_<file>.py`.
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- No Pydantic and no third-party import in `unlit/modules/planning/`; only the standard library and
  `unlit.modules.planning.*`.
- The functions are pure: no I/O, no clock, no port; they never raise for any `Proposal`, valid or not.
- Test code imports only `tests.modules.planning.builders`, `unlit.modules.planning.*`. No fakes, no mocks, no
  temporary files, no wall clock. Each test asserts the whole result with one `==`.
- Change nothing but the six new files: not `tests/modules/planning/builders.py`, no `__init__.py`, no file of story
  A (`domain/proposal.py`, `domain/published.py`, `domain/errors.py`, `application/logic/read_proposal.py` and its
  test), not `runs`, `runstore`, `workflow`, `kernel`, the profile, `tests/architecture/`, `tests/recordings/`.
- If `no-duplicates` or `no-twins` reports a function here as a copy of one in another module (for example
  `runs/application/logic/assert_no_blocker_cycles.py` or `story_blockers.py`), or any guard's `fix:` line asks for a
  change outside these six files: **stop and escalate**. Never rename, pad or move code to pass a guard.
- Exact messages:
  - OVERLAP: `stories "<earlier>" and "<later>" both name <file> with no blocked_by path between them; add a blocked_by edge between the stories or merge them`
  - DOCS-AFTER-CODE: `docs card "<docs>" names <file>, which "<code>" also names, and does not follow it; it must follow "<code>"`
- One commit for the card: `planning: stories that can run together share no file, docs cards follow their code`.

## Review Focus

1. **A proposal STRUCTURE did not clean** (a `blocked_by` cycle, a blocker key that names no card), reaching these
   functions through a future bug in `judge_proposal`: `blockers_of` must end and keep the unknown key in the set, not
   loop or raise. Pinned by `test_reach.py::test_blockers_of_ends_on_a_cycle_and_keeps_a_key_that_names_no_card`
   (Step 2).
2. **`in_order` given a subset of cards whose blocker sits outside the subset** (stories `c <- b <- a`, given only
   `c, a`): `a` must still come before `c`. Pinned by
   `test_reach.py::test_in_order_counts_a_blocker_reached_through_a_card_it_was_not_given` (Step 2).
3. **A cycle or an empty list given to `in_order`**: cycle members last, in file order; `()` gives `()`. Pinned by
   `test_reach.py::test_in_order_puts_cards_on_a_cycle_last_in_file_order` (Step 2).
4. **Three unrelated stories naming one file** (a shared config or the composition root): one finding per pair, in
   the order of spec 3.4. Pinned by
   `test_overlap_rule.py::test_three_unrelated_stories_sharing_a_file_give_one_finding_per_pair` (Step 6).
5. **A docs card in a story that *blocks* the code's story, the code card of kind `config`**: the docs run first, so
   it is reported, and every non-`docs` kind counts as code. Pinned by
   `test_docs_after_code_rule.py::test_a_docs_card_in_a_story_that_blocks_the_code_s_story_is_reported` (Step 10).

---

### Task 1: reach, OVERLAP and DOCS-AFTER-CODE

**Files:**
- Create: `unlit/modules/planning/application/logic/reach.py`
- Create: `unlit/modules/planning/application/logic/overlap_rule.py`
- Create: `unlit/modules/planning/application/logic/docs_after_code_rule.py`
- Test: `tests/modules/planning/application/logic/test_reach.py`
- Test: `tests/modules/planning/application/logic/test_overlap_rule.py`
- Test: `tests/modules/planning/application/logic/test_docs_after_code_rule.py`

**Interfaces:**
- Consumes (story A, unchanged):
  - `unlit.modules.planning.domain.proposal.CardDraft` (frozen dataclass: `index: int`, `key: str`, `parent: str | None`,
    `blocked_by: tuple[str, ...]`, `files: tuple[str, ...]`, `kind: str | None`, property `path -> "cards[<index>]"`).
  - `unlit.modules.planning.domain.proposal.Proposal` (`cards: tuple[CardDraft, ...]`, `card(key) -> CardDraft | None`
    (first with that key), `children(key) -> tuple[CardDraft, ...]` (file order), properties `stories` and `subtasks`
    (file order)).
  - `unlit.modules.planning.domain.published.Finding(rule: str, path: str, message: str)`.
  - Test builders in `tests/modules/planning/builders.py`: `milestone(key="m")`, `story(key, blocked_by=(), parent="m")`,
    `subtask(key, parent, blocked_by=(), **changes)` (defaults `files=(f"unlit/{key}.py",)`, `kind="behavior"`),
    `proposal(*cards, ...)` (sets each card's `index` to its place).
- Produces (Task 6 metrics and Task 9a apply consume these):
  - `reach.blockers_of(proposal: Proposal) -> dict[str, frozenset[str]]`
  - `reach.in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]`
  - `overlap_rule.overlap_findings(proposal: Proposal) -> list[Finding]` (rule `"OVERLAP"`)
  - `docs_after_code_rule.docs_after_code_findings(proposal: Proposal) -> list[Finding]` (rule `"DOCS-AFTER-CODE"`)

- [ ] **Step 1: Confirm where the files go**

Run:
```
uv run xarch where unlit/modules/planning/application/logic/reach.py
uv run xarch where unlit/modules/planning/application/logic/overlap_rule.py
uv run xarch where unlit/modules/planning/application/logic/docs_after_code_rule.py
```
Expected for each: `part: application/logic/ in module 'planning'`, `libraries: none`, `tested by: unit tier:
tests/modules/planning/application/logic/test_<file>.py`. If an answer differs, stop and escalate.

- [ ] **Step 2: Write the failing reach tests**

Create `tests/modules/planning/application/logic/test_reach.py`:

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.reach import blockers_of, in_order


def _keys(cards):
    return tuple(card.key for card in cards)


def test_blockers_are_followed_through_other_cards():
    given = proposal(milestone(), story("s"), subtask("a", "s"), subtask("b", "s", blocked_by=("a",)),
                     subtask("c", "s", blocked_by=("b",)))

    assert blockers_of(given) == {
        "m": frozenset(), "s": frozenset(), "a": frozenset(), "b": frozenset({"a"}), "c": frozenset({"b", "a"}),
    }


def test_blockers_of_ends_on_a_cycle_and_keeps_a_key_that_names_no_card():
    given = proposal(milestone(), story("s"), subtask("a", "s", blocked_by=("b",)),
                     subtask("b", "s", blocked_by=("a", "ghost")))

    assert blockers_of(given) == {
        "m": frozenset(), "s": frozenset(), "a": frozenset({"a", "b", "ghost"}), "b": frozenset({"a", "b", "ghost"}),
    }


def test_in_order_puts_blockers_first_and_keeps_file_order_otherwise():
    given = proposal(milestone(), story("s"), subtask("t3", "s", blocked_by=("t2",)), subtask("t1", "s"),
                     subtask("t2", "s", blocked_by=("t1",)), subtask("x", "s"))

    assert _keys(in_order(given, given.children("s"))) == ("t1", "t2", "t3", "x")


def test_in_order_counts_a_blocker_reached_through_a_card_it_was_not_given():
    given = proposal(milestone(), story("c", blocked_by=("b",)), story("a"), story("b", blocked_by=("a",)))

    assert _keys(in_order(given, (given.cards[1], given.cards[2]))) == ("a", "c")


def test_in_order_puts_cards_on_a_cycle_last_in_file_order():
    given = proposal(milestone(), story("s"), subtask("p", "s", blocked_by=("q",)), subtask("q", "s", blocked_by=("p",)),
                     subtask("r", "s"))

    assert (_keys(in_order(given, given.children("s"))), in_order(given, ())) == (("r", "p", "q"), ())
```

Notes: in the first test the result has an entry for the milestone `m` and the story `s` too (every key, every
level). In the cycle test, `a` reaches `b`, then `b` reaches `a` and `ghost`; `ghost` names no card and is not
followed. `given.children("s")` in the in-order test is in file order `t3, t1, t2, x`.

- [ ] **Step 3: Run the reach tests to see them fail**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_reach.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.reach'`.

- [ ] **Step 4: Write `reach.py`**

Create `unlit/modules/planning/application/logic/reach.py`:

```python
from collections.abc import Sequence

from unlit.modules.planning.domain.proposal import CardDraft, Proposal


def blockers_of(proposal: Proposal) -> dict[str, frozenset[str]]:
    """Every distinct key of `proposal.cards` mapped to every key it reaches over `blocked_by`, directly or through
    other cards; `frozenset()` for a card with no `blocked_by`.

    A card reaches itself only through a cycle. A `blocked_by` entry that names no card is in the set and is not
    followed further; when two cards share a key, the edges of the first one are followed. It never raises, always
    ends and does not change `proposal`.
    """
    return {key: _reached(proposal, key) for key in dict.fromkeys(card.key for card in proposal.cards)}


def in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]:
    """The cards of `cards`, each once, every one after each card of `cards` it reaches over `blocked_by` in
    `proposal` (through cards outside `cards` too), the lower `index` first where that does not decide.

    Cards whose blockers never all come first (a cycle) come last, by `index`. `()` gives `()`. It never raises.
    """
    reach = blockers_of(proposal)
    waiting = sorted(cards, key=lambda card: card.index)
    placed: list[CardDraft] = []
    while (ready := next((card for card in waiting if not _waits(card, waiting, reach)), None)) is not None:
        placed.append(ready)
        waiting.remove(ready)
    return (*placed, *waiting)


def _reached(proposal: Proposal, start: str) -> frozenset[str]:
    seen: set[str] = set()
    pending = [start]
    while pending:
        card = proposal.card(pending.pop())
        if card is None:
            continue
        fresh = [key for key in card.blocked_by if key not in seen]
        seen.update(fresh)
        pending.extend(fresh)
    return frozenset(seen)


def _waits(card: CardDraft, waiting: list[CardDraft], reach: dict[str, frozenset[str]]) -> bool:
    blockers = reach.get(card.key, frozenset())
    return any(other is not card and other.key in blockers for other in waiting)
```

Why this shape: `_reached` is a plain work list plus seen set over `blocked_by` (not a recursive visiting/done walk),
so it does not mirror `runs/application/logic/assert_no_blocker_cycles.py` (spec 6). A key is added to `seen` before
it is pushed, so each key is popped at most once: the loop always ends, cycles included. `dict.fromkeys` keeps each
distinct key once, in file order. In `in_order`, `waiting` starts sorted by `index`, and each round takes the first
card that waits on no other card still waiting; when none qualifies (a cycle, or cards behind one), the rest are
appended in `index` order. `other is not card` keeps a card from waiting on itself.

- [ ] **Step 5: Run the reach tests to see them pass**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_reach.py`
Expected: `5 passed`.

- [ ] **Step 6: Write the failing OVERLAP tests**

Create `tests/modules/planning/application/logic/test_overlap_rule.py`:

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.overlap_rule import overlap_findings
from unlit.modules.planning.domain.published import Finding

_ADVICE = "with no blocked_by path between them; add a blocked_by edge between the stories or merge them"


def test_stories_with_disjoint_files_pass():
    given = proposal(milestone(), story("a"), story("b"), subtask("t1", "a"), subtask("t2", "b"))

    assert overlap_findings(given) == []


def test_two_unrelated_stories_sharing_a_file_are_reported_once():
    given = proposal(milestone(), story("a"), story("b"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/y.py", "unlit/x.py")), subtask("t3", "b", files=("unlit/x.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[4].files[1]", f'stories "a" and "b" both name unlit/x.py {_ADVICE}'),
    ]


def test_stories_joined_by_an_edge_may_share_a_file():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/x.py",)))

    assert overlap_findings(given) == []


def test_stories_joined_through_a_third_may_share_a_file():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("c", blocked_by=("b",)),
                     subtask("t1", "a", files=("unlit/x.py",)), subtask("t2", "b"), subtask("t3", "c", files=("unlit/x.py",)))

    assert overlap_findings(given) == []


def test_siblings_under_one_blocker_sharing_a_file_are_reported():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("c", blocked_by=("a",)),
                     subtask("t1", "a"), subtask("t2", "b", files=("unlit/x.py",)), subtask("t3", "c", files=("unlit/x.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[6].files[0]", f'stories "b" and "c" both name unlit/x.py {_ADVICE}'),
    ]


def test_a_file_shared_inside_one_story_is_not_reported():
    given = proposal(milestone(), story("a"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "a", blocked_by=("t1",), files=("unlit/x.py",)))

    assert overlap_findings(given) == []


def test_the_composition_root_is_not_exempt():
    given = proposal(milestone(), story("a"), story("b"), subtask("t1", "a", files=("unlit/bootstrap/app.py",)),
                     subtask("t2", "b", files=("unlit/bootstrap/app.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[4].files[0]", f'stories "a" and "b" both name unlit/bootstrap/app.py {_ADVICE}'),
    ]


def test_three_unrelated_stories_sharing_a_file_give_one_finding_per_pair():
    given = proposal(milestone(), story("a"), story("b"), story("c"), subtask("t1", "a", files=("unlit/x.py",)),
                     subtask("t2", "b", files=("unlit/x.py",)), subtask("t3", "c", files=("unlit/x.py",)))

    assert overlap_findings(given) == [
        Finding("OVERLAP", "cards[5].files[0]", f'stories "a" and "b" both name unlit/x.py {_ADVICE}'),
        Finding("OVERLAP", "cards[6].files[0]", f'stories "a" and "c" both name unlit/x.py {_ADVICE}'),
        Finding("OVERLAP", "cards[6].files[0]", f'stories "b" and "c" both name unlit/x.py {_ADVICE}'),
    ]
```

Index notes (the builder `proposal` numbers cards from 0 in the order given): in
`test_two_unrelated_stories_sharing_a_file_are_reported_once` the cards are `m`0 `a`1 `b`2 `t1`3 `t2`4 `t3`5; the
later story is `b`, its first subtask naming `unlit/x.py` is `t2`, at its place 1, so the path is `cards[4].files[1]`
and `t3` adds nothing. In the siblings test `t3` is card 6. In the three-stories test the pairs come as (a, b) at
`t2`=card 5, then (a, c) and (b, c) at `t3`=card 6.

- [ ] **Step 7: Run the OVERLAP tests to see them fail**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_overlap_rule.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.overlap_rule'`.

- [ ] **Step 8: Write `overlap_rule.py`**

Create `unlit/modules/planning/application/logic/overlap_rule.py`:

```python
from unlit.modules.planning.application.logic.reach import blockers_of
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding


def overlap_findings(proposal: Proposal) -> list[Finding]:
    """Rule `OVERLAP`: one finding for every pair of stories with no `blocked_by` path between them, either way, and
    every file a subtask of each names.

    The finding's path is the file's first entry in the later story (`cards[i].files[j]`, its first subtask in file
    order that names the file); its message names both stories and the file and ends `add a blocked_by edge between
    the stories or merge them`. Findings come by later story, then earlier story, then entry, each in file order. No
    path is exempt. It never raises.
    """
    reach = blockers_of(proposal)
    stories = proposal.stories
    entries = [_first_entries(proposal, story) for story in stories]
    findings: list[Finding] = []
    for place, later in enumerate(stories):
        for earlier, named in zip(stories[:place], entries[:place]):
            if not _joined(reach, earlier, later):
                findings.extend(
                    Finding("OVERLAP", path, _message(earlier, later, file)) for file, path in entries[place].items() if file in named
                )
    return findings


def _first_entries(proposal: Proposal, story: CardDraft) -> dict[str, str]:
    entries: dict[str, str] = {}
    for subtask in proposal.children(story.key):
        for place, file in enumerate(subtask.files):
            entries.setdefault(file, f"{subtask.path}.files[{place}]")
    return entries


def _joined(reach: dict[str, frozenset[str]], earlier: CardDraft, later: CardDraft) -> bool:
    return earlier.key in reach.get(later.key, frozenset()) or later.key in reach.get(earlier.key, frozenset())


def _message(earlier: CardDraft, later: CardDraft, file: str) -> str:
    return (
        f'stories "{earlier.key}" and "{later.key}" both name {file} with no blocked_by path between them; '
        "add a blocked_by edge between the stories or merge them"
    )
```

Why this shape: `_first_entries` maps each file a story names to the path of its first entry (subtasks in file order,
then place `j`), so a file named twice in one story is one key and one finding, and a file shared inside one story is
never compared with itself. `entries` is a list beside `stories` (not a dict by key), so it stays total when two
stories share a key. Iterating `later` over the stories and `earlier` over those before it gives the finding order of
spec 3.4. `_joined` checks both directions over the transitive reach, so a path through a third story joins; two
siblings of one blocker are not joined.

- [ ] **Step 9: Run the OVERLAP tests to see them pass**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_overlap_rule.py`
Expected: `8 passed`.

- [ ] **Step 10: Write the failing DOCS-AFTER-CODE tests**

Create `tests/modules/planning/application/logic/test_docs_after_code_rule.py`:

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.docs_after_code_rule import docs_after_code_findings
from unlit.modules.planning.domain.published import Finding

_DOCS_FILES = ("docs/x.md", "unlit/x.py")


def _must_follow(code: str) -> str:
    return f'docs card "doc" names unlit/x.py, which "{code}" also names, and does not follow it; it must follow "{code}"'


def test_a_docs_card_after_the_code_in_its_chain_passes():
    given = proposal(milestone(), story("s"), subtask("code", "s", files=("unlit/x.py",)),
                     subtask("doc", "s", blocked_by=("code",), kind="docs", files=_DOCS_FILES))

    assert docs_after_code_findings(given) == []


def test_a_docs_card_before_the_code_in_its_chain_is_reported():
    given = proposal(milestone(), story("s"), subtask("doc", "s", kind="docs", files=_DOCS_FILES),
                     subtask("code", "s", blocked_by=("doc",), files=("unlit/x.py",)))

    assert docs_after_code_findings(given) == [Finding("DOCS-AFTER-CODE", "cards[2].files[1]", _must_follow("code"))]


def test_a_docs_card_in_a_story_blocked_by_the_code_s_story_passes():
    direct = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("code", "a", files=("unlit/x.py",)),
                      subtask("doc", "b", kind="docs", files=_DOCS_FILES))
    through_a_third = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("c", blocked_by=("b",)),
                               subtask("code", "a", files=("unlit/x.py",)), subtask("other", "b"),
                               subtask("doc", "c", kind="docs", files=_DOCS_FILES))

    assert (docs_after_code_findings(direct), docs_after_code_findings(through_a_third)) == ([], [])


def test_a_docs_card_in_a_story_beside_the_code_is_reported():
    given = proposal(milestone(), story("a"), story("b"), subtask("code", "a", files=("unlit/x.py",)),
                     subtask("doc", "b", kind="docs", files=_DOCS_FILES))

    assert docs_after_code_findings(given) == [Finding("DOCS-AFTER-CODE", "cards[4].files[1]", _must_follow("code"))]


def test_a_docs_card_in_a_story_that_blocks_the_code_s_story_is_reported():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("doc", "a", kind="docs", files=_DOCS_FILES),
                     subtask("conf", "b", kind="config", files=("unlit/x.py",)))

    assert docs_after_code_findings(given) == [Finding("DOCS-AFTER-CODE", "cards[3].files[1]", _must_follow("conf"))]


def test_a_docs_card_that_names_only_its_own_pages_passes():
    given = proposal(milestone(), story("a"), story("b"), subtask("code", "a", files=("unlit/x.py",)),
                     subtask("doc", "b", kind="docs", files=("docs/x.md",)))

    assert docs_after_code_findings(given) == []


def test_two_docs_cards_sharing_a_page_are_not_judged():
    given = proposal(milestone(), story("a"), story("b"), story("s"),
                     subtask("d1", "a", kind="docs", files=("docs/x.md",)), subtask("d2", "b", kind="docs", files=("docs/x.md",)),
                     subtask("d4", "s", blocked_by=("d3",), kind="docs", files=("docs/x.md",)),
                     subtask("d3", "s", kind="docs", files=("docs/x.md",)))

    assert docs_after_code_findings(given) == []
```

Index notes: in the "before the code" test the cards are `m`0 `s`1 `doc`2 `code`3, and `unlit/x.py` is `doc`'s entry
1, so the path is `cards[2].files[1]`. In the "beside" test `doc` is card 4; in the "blocks" test `doc` is card 3.
The last test lists `d4` before `d3` in the file on purpose (a chain in either order).

- [ ] **Step 11: Run the DOCS-AFTER-CODE tests to see them fail**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_docs_after_code_rule.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.docs_after_code_rule'`.

- [ ] **Step 12: Write `docs_after_code_rule.py`**

Create `unlit/modules/planning/application/logic/docs_after_code_rule.py`:

```python
from unlit.modules.planning.application.logic.reach import blockers_of
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import Finding


def docs_after_code_findings(proposal: Proposal) -> list[Finding]:
    """Rule `DOCS-AFTER-CODE`: one finding for every entry of a `docs` subtask's `files` and every subtask of another
    kind that names the same file and that the `docs` subtask does not follow.

    A `docs` subtask follows another subtask when that one is earlier in its chain (same parent, reached over
    `blocked_by`) or sits in a story the `docs` subtask's story reaches over `blocked_by`. The finding's path is the
    `docs` subtask's entry (`cards[i].files[j]`); its message names the subtask it must follow. Two `docs` subtasks are
    never judged against each other. Findings come by `docs` subtask, then entry, then the other subtask, each in file
    order. It never raises.
    """
    reach = blockers_of(proposal)
    subtasks = proposal.subtasks
    code = [card for card in subtasks if card.kind != "docs"]
    findings: list[Finding] = []
    for docs in (card for card in subtasks if card.kind == "docs"):
        for place, file in enumerate(docs.files):
            findings.extend(
                Finding("DOCS-AFTER-CODE", f"{docs.path}.files[{place}]", _message(docs, file, card))
                for card in code
                if file in card.files and not _follows(reach, docs, card)
            )
    return findings


def _follows(reach: dict[str, frozenset[str]], docs: CardDraft, code: CardDraft) -> bool:
    earlier_in_chain = code.parent == docs.parent and code.key in reach.get(docs.key, frozenset())
    return earlier_in_chain or code.parent in reach.get(docs.parent or "", frozenset())


def _message(docs: CardDraft, file: str, code: CardDraft) -> str:
    return f'docs card "{docs.key}" names {file}, which "{code.key}" also names, and does not follow it; it must follow "{code.key}"'
```

Why this shape: `code` holds every subtask whose kind is not `docs` (so a `docs` card is never judged against itself
or another `docs` card). `_follows` is the two conditions of spec 3.5: same parent and reached in the docs card's own
reach, or the code card's parent in the reach of the docs card's story. `reach.get(..., frozenset())` makes a missing
key an empty set, and `docs.parent or ""` keeps the lookup a `str` (a subtask always has a parent; the fallback only
keeps the function total).

- [ ] **Step 13: Run the three test files**

Run:
```
uv run pytest -q tests/modules/planning/application/logic/test_reach.py tests/modules/planning/application/logic/test_overlap_rule.py tests/modules/planning/application/logic/test_docs_after_code_rule.py
```
Expected: `20 passed`.

- [ ] **Step 14: Lint and architecture**

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: `OK: no violations`. If `no-duplicates` or `no-twins` names one of these functions, or any `fix:` line points
outside the six files: stop and escalate (Global Constraints); do not rename or move code.

- [ ] **Step 15: Count the lines**

Run: `git add -N unlit/modules/planning/application/logic tests/modules/planning/application/logic && git diff --stat`
Expected: six new files, about 304 lines in all. Over about 330: stop and escalate with the numbers and the split
point `docs_after_code_rule.py` with its test.

- [ ] **Step 16: Commit**

```bash
git add unlit/modules/planning/application/logic/reach.py unlit/modules/planning/application/logic/overlap_rule.py unlit/modules/planning/application/logic/docs_after_code_rule.py tests/modules/planning/application/logic/test_reach.py tests/modules/planning/application/logic/test_overlap_rule.py tests/modules/planning/application/logic/test_docs_after_code_rule.py
git commit -m "planning: stories that can run together share no file, docs cards follow their code"
```

If the branch requires a `Plan-Hash` trailer on hand commits, keep the trailer the workflow gives; add nothing else.

---

## Self-review against the spec

1. **Coverage.**
   - Spec 0 (step limit, first line): the plan's first line and Global Constraints.
   - 3.1 (files, `xarch where`): Step 1, Files block.
   - 3.2 `blockers_of` (every key, transitive, self only on a cycle, unknown key kept and not followed, first card of
     a shared key, total, pure): Step 4; tests `test_blockers_are_followed_through_other_cards`,
     `test_blockers_of_ends_on_a_cycle_and_keeps_a_key_that_names_no_card`. The "first card of a shared key" clause
     comes from `Proposal.card` and is not separately tested (STRUCTURE refuses duplicate keys).
   - 3.3 `in_order` (each card once, blockers first through outside cards, file order otherwise, cycles last, `()`):
     Step 4; three `in_order` tests.
   - 3.4 OVERLAP (joined over reach both ways, siblings not joined, one finding per pair and file at the later
     story's first entry, exact message, no exemption, order, `[]`): Step 8; all eight tests.
   - 3.5 DOCS-AFTER-CODE (docs vs code kinds, same chain or blocking story, finding at the docs entry, exact message,
     reported cases: later in chain / beside / blocked story, docs vs docs not judged, pages only pass, order, total):
     Step 12; all seven tests.
   - 3.6 (no I/O, depends only on proposal, published, reach): the imports in Steps 4, 8, 12.
   - 4 (tests, unit tier, whole-result asserts): Steps 2, 6, 10; each spec test name is present, plus the five Review
     Focus tests.
   - 5 (size): Step 15. 6 (order of work, one commit, guards): Steps 2-16 in the order reach, overlap, docs; Step 14.
   - 7 (out of scope): Global Constraints "Change nothing but the six new files".
2. **Placeholders:** none; every code step has the full file.
3. **Types:** `blockers_of` returns `dict[str, frozenset[str]]` everywhere; both rules call it with one `Proposal`;
   `Finding(rule, path, message)` positional order matches `published.py`.
4. **Review Focus:** five lines, each with its test in Task 1 (Steps 2, 6, 10).
<!-- task-pipeline: validated -->
