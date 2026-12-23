# A4 planning: the rules OVERLAP and DOCS-AFTER-CODE: design

Card `482db6d2` (milestone M10 `unlit plan` v2, story S "sharing and coverage"). It is the parent plan's Task 4 (A4).
Story A (cards A1a `71e535c0`, A1b `59e54484`) made `domain/proposal.py`, `domain/published.py`,
`application/logic/read_proposal.py` and `tests/modules/planning/builders.py`; this card consumes them and changes
none of them. Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent
plan: `docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's
tree; read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch
head.

## 0. Step limit (read first)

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

## 1. Goal

Two rules about files shared between cards, and the reach helpers they and later cards walk with:

- **OVERLAP** (PV2 **V6**, line 49; row at PV2 line 161): two stories that can run at the same time name no file in
  common, so no conflict waits for the integrate step.
- **DOCS-AFTER-CODE** (PV2 **V7**, line 50; row at PV2 line 162): a `docs` subtask comes after every card of another
  kind that names one of its files, so the documentation describes code that exists.
- **reach** (PP Task 4 Interfaces, PP lines 259-263): `blockers_of` and `in_order`, the dependency walk over
  `blocked_by` that both rules use and that Task 6 (metrics, PP line 316) and Task 9a (the steps of an apply, PP
  line 459) consume.

## 2. Inherited constraints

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

## 3. Behavior

### 3.1 The files and where they live

| New file | `uv run xarch where` answer |
|---|---|
| `unlit/modules/planning/application/logic/reach.py` | `application/logic/ in module 'planning'`; may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no libraries; no clock and no I/O; unit tier, `tests/modules/planning/application/logic/test_reach.py` |
| `unlit/modules/planning/application/logic/overlap_rule.py` | same part and limits; unit tier, `tests/modules/planning/application/logic/test_overlap_rule.py` |
| `unlit/modules/planning/application/logic/docs_after_code_rule.py` | same part and limits; unit tier, `tests/modules/planning/application/logic/test_docs_after_code_rule.py` |

The implementer runs `uv run xarch where <path>` before creating each file and confirms that answer. The standard
library (`collections.abc`, `dataclasses`) is allowed; no third-party import.

### 3.2 `blockers_of(proposal: Proposal) -> dict[str, frozenset[str]]` (reach.py)

- The keys of the result are the distinct keys of `proposal.cards`, every level (milestone, stories, subtasks).
- The value for key `k` is every key reached from `k` over `blocked_by`, directly or through other cards: if `c` is
  blocked by `b` and `b` by `a`, `blockers_of(p)["c"] == frozenset({"b", "a"})`. A card with no `blocked_by` maps to
  `frozenset()`.
- A card does not reach itself unless a cycle leads back to it (STRUCTURE refuses cycles; the function still ends).
- Totality (PV2 `Proposal` docstring: "every method answers for such a proposal without raising"): the function never
  raises and always ends. A `blocked_by` entry that names no card is in the set and is not followed further. When two
  cards share a key, the edges of the first one (`proposal.card(key)`) are followed. A cycle ends the walk.
- Pure: the same proposal gives an equal result; the proposal is not changed.

### 3.3 `in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]` (reach.py)

- The result holds exactly the cards of `cards`, each once, with every card placed after each card of `cards` it is
  blocked by, directly or through others (reach from `blockers_of`, so a blocker reached through a card outside
  `cards` still comes first).
- Among cards whose order the blockers do not decide, the lower `index` (file order) comes first. So for a story's
  subtasks it gives the chain whatever their file order; for the stories it gives a dependency order.
- Totality: it never raises and always ends; cards on a cycle (which STRUCTURE refuses) come last, in file order.
- `cards == ()` gives `()`.

### 3.4 `overlap_findings(proposal: Proposal) -> list[Finding]`, rule `"OVERLAP"` (overlap_rule.py)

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

### 3.5 `docs_after_code_findings(proposal: Proposal) -> list[Finding]`, rule `"DOCS-AFTER-CODE"` (docs_after_code_rule.py)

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

### 3.6 What the three functions share

- No function reads or writes anything; none takes a port, the clock or the disk.
- They depend only on `planning/domain/proposal.py` (`Proposal`, `CardDraft`), `planning/domain/published.py`
  (`Finding`) and, for the two rules, `reach.blockers_of`.

## 4. Tests

All three files are **unit tier** (PV2 lines 246-248; `xarch where` in 3.1): they test pure functions of
`application/logic/` on proposals built in memory with `tests/modules/planning/builders.py` (`milestone`, `story`,
`subtask(..., files=..., kind=...)`, `proposal`). No port, no `wired_app`, no fake, no mock, no temporary file is
needed: the functions have no edge. A test asserts the whole result (`==` on the full list of `Finding` values or on
the full tuple of keys), so the exact path and message are pinned. These are not use-case tables (there is no
`Result` union), so plain test functions are used; a `pytest.param` table with `id`s is allowed where rows share a
shape, with no `if`/`for`/`while`/`match`/`try` in the test body.

### 4.1 `tests/modules/planning/application/logic/test_reach.py`

| Test | Proves |
|---|---|
| `test_blockers_are_followed_through_other_cards` | `c` blocked by `b`, `b` by `a`: `blockers_of` gives `c -> {b, a}`, `b -> {a}`, `a -> {}`, and an entry for every other key of the proposal (the milestone, the stories). (3.2) |
| `test_in_order_puts_blockers_first_and_keeps_file_order_otherwise` | Subtasks written out of chain order (e.g. file order `t3, t1, t2, x` with chain `t1 <- t2 <- t3` and `x` unblocked): the result places every blocker first and keeps file order among the rest; the keys of the result are asserted as one tuple. (3.3) |

### 4.2 `tests/modules/planning/application/logic/test_overlap_rule.py`

| Test | Proves |
|---|---|
| `test_stories_with_disjoint_files_pass` | Two unrelated stories, no common file: `[]`. |
| `test_two_unrelated_stories_sharing_a_file_are_reported_once` | Stories `a`, `b`, no edge, one common file, which the later story names in two of its subtasks: exactly one finding, at the first entry in `b`, with the exact message of 3.4. |
| `test_stories_joined_by_an_edge_may_share_a_file` | `b` blocked by `a`, common file: `[]`. |
| `test_stories_joined_through_a_third_may_share_a_file` | `c` blocked by `b`, `b` by `a`; `a` and `c` share a file: `[]`. |
| `test_siblings_under_one_blocker_sharing_a_file_are_reported` | `b` and `c` both blocked by `a`, no edge between them, common file: one finding, at the entry in `c`, naming `b` and `c`. |
| `test_a_file_shared_inside_one_story_is_not_reported` | Two subtasks of one story name one file: `[]`. |
| `test_the_composition_root_is_not_exempt` | `unlit/bootstrap/app.py` in two unrelated stories: one finding for that path. |

### 4.3 `tests/modules/planning/application/logic/test_docs_after_code_rule.py`

| Test | Proves |
|---|---|
| `test_a_docs_card_after_the_code_in_its_chain_passes` | Story `s`: code `c` then docs `d` blocked by `c`, `d` names `c`'s file and its page: `[]`. |
| `test_a_docs_card_before_the_code_in_its_chain_is_reported` | Story `s`: docs `d` first, code `c` blocked by `d`, both name one file: one finding at `d`'s entry for that file, exact message naming `c`. |
| `test_a_docs_card_in_a_story_blocked_by_the_code_s_story_passes` | Code in story `a`, docs in story `b` blocked by `a`: `[]`; and through a third story (`c` blocked by `b`, `b` by `a`, docs in `c`): `[]`. |
| `test_a_docs_card_in_a_story_beside_the_code_is_reported` | Code in story `a`, docs in story `b`, no path: one finding at the docs card's entry naming the code card. |
| `test_a_docs_card_that_names_only_its_own_pages_passes` | A docs card whose files no code card names, beside unrelated code: `[]`. |
| `test_two_docs_cards_sharing_a_page_are_not_judged` | Two docs cards in unrelated stories (or in either order of one chain) name one page, no code card names it: `[]`. |

### 4.4 Run

Only the three files of section 0, `uv run ruff check` and `uv run xarch check --strict`. Before Step 3 (implement),
the three files fail on the import of the missing modules.

## 5. Size

About 250 lines (PP line 251): roughly 120 lines of code in the three modules and 130-150 lines of tests. If the
count clearly passes 300 lines, or a step nears 30 minutes, **stop and escalate** with the split point
`docs_after_code_rule.py` with its test (PP line 251); do not split on your own and do not take in work of another
card.

## 6. Guards and order of work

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

## 7. Out of scope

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
