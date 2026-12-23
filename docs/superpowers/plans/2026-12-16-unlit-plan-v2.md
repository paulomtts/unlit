# `unlit plan` v2 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> In an `unlit` run, one task is one subtask card at most; Tasks 7 and 9 are two cards each (parts a and b).

**Goal:** `unlit plan check <proposal.json>` judges a milestone proposal by deterministic rules, and
`unlit plan apply <proposal.json>` turns the accepted file into cards, each card once.

**Architecture:** One new vertical module, `planning`. Its domain is frozen dataclasses; a pure reader and one pure
function per rule live in `application/logic/`; two ports (`ProposalFiles`, `PlanBoard`) reach the disk and the
`board` controller. The command sequences `planning.apply` and `runs.check` in `cli/`. No agent, no PyGents, no
Pydantic, no change to `runs`, `runstore` or `workflow`.

**Tech Stack:** Python 3.13, Typer, frozen dataclasses, pytest with `pytest-xdist`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (requirement ids V1 to V15).

## Global Constraints

- Gates, all green after every task and after each part of Tasks 7 and 9:
  `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- A card changes at most about 300 lines of code and tests (plans, docs and `uv.lock` not counted). Each task names
  where it splits if the count passes that.
- Before creating a file run `uv run xarch where <path>`; this plan states the answer for every new file. Fix what
  `xarch check` reports by its `fix:` line. Never loosen the profile, a guard, a gate or an existing test. When a
  guard still refuses after its `fix:` line was followed, or its `fix:` line asks for a change outside the card
  (another module, the profile), **stop and escalate**; do not rename, pad or move code to get past it.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code, wired by `bootstrap/` (`wired_app` in `tests/fakes/edges.py`); only the edges are faked (the
  `claude` CLI and every child process, `git`, the clock and sleeping, ids). The two ports of `planning` are no edge:
  they get no fake and no mock. Temporary files only under the sandbox (`tests/fakes/edges.py`) or `tmp_path`. No
  test asserts on the wall clock.
- A use case's test is one Given / When / Then table (`given, when, then`), every row a `pytest.param` with an `id`,
  one row per `Result` variant, in `tests/modules/planning/application/test_<name>.py` where `<Name>Result` is the
  union. A table test has no `if`, `match`, `try`, `for` or `while`.
- Pydantic is not imported in `unlit/modules/planning/`.
- `tests/scenario/` is frozen. `/home/mtts/Code/agent-manager-pin` is read, never edited.
- The limits are written once, in `planning/domain/limits.py` (`MAX_LINES = 300`, `MAX_FILES = 10`), and named
  everywhere else.

## Review Focus

1. **A file edited by hand.** A trailing comma, an unknown key, a key renamed after an apply. Expected: the path of
   each problem; nothing created for a file that is not accepted; a renamed key creates one new card and reports the
   old one as `unplanned` (Tasks 1, 12).
2. **An apply that stops half-way** (the board refuses an edge after some cards exist). Expected: the refusal names
   what was created; the next apply creates only the rest, no card twice (Task 10,
   `test_an_apply_after_a_refusal_half_way_creates_only_the_rest`).
3. **The file and the board agree on shape.** Expected: a file `plan check` accepts passes `unlit check` once
   applied; a shape `unlit check` refuses is a STRUCTURE finding as a file (Task 12).
4. **`check` writes nothing and reads no board.** Expected: it works in a folder with no project (Tasks 7, 8).

## File Structure

```
unlit/modules/planning/
  domain/        proposal.py  published.py  errors.py  limits.py  verdict.py  board_card.py
  application/
    logic/       read_proposal.py  structure_rule.py  files_rule.py  size_rule.py  reach.py  overlap_rule.py
                 docs_after_code_rule.py  coverage_rule.py  critical_path.py  story_lanes.py  judge_proposal.py
                 plan_key.py  card_text.py  apply_plan.py
    ports/       proposal_files.py  plan_board.py
    services/    check_service.py  apply_service.py
    controller.py
  adapters/      local_proposal_files.py  board_plan_board.py
  contract/      commands.py  results.py  __init__.py
unlit/cli/commands/plan.py
unlit/bootstrap/app.py (+ _planning, App.planning)   unlit/bootstrap/ports.py (+ PlanningPorts)
unlit/cli/dependencies.py (+ planning_controller)
tests/modules/planning/   builders.py  domain/  application/logic/  application/  adapters/
tests/cli/commands/test_plan.py   tests/acceptance/test_plan.py
```

`xarch where` answers, stated once: `planning/domain/*.py` is `domain/ in module 'planning'`, unit tier,
`tests/modules/planning/domain/test_<file>.py`; `planning/application/logic/*.py` is `application/logic/`, unit tier,
`tests/modules/planning/application/logic/test_<file>.py`; `application/ports/*.py`, `application/services/*.py`,
`application/controller.py` and `contract/*.py` are integration tier, reached through
`tests/modules/planning/application/test_<use case>.py`; `adapters/*.py` is `adapters/`, unit tier,
`tests/modules/planning/adapters/test_<file>.py`; `unlit/cli/commands/plan.py` is `cli/`, rendering tier,
`tests/cli/commands/test_plan.py`; `tests/acceptance/test_plan.py` is the acceptance tier;
`tests/modules/planning/builders.py` is test support.

## Stories and order

| Story | Tasks | Blocked by |
|---|---|---|
| A, types | 1 | none |
| R, structure and size | 2, 3 | A |
| S, sharing and coverage | 4, 5, 6 | A |
| B, check and apply | 7a, 7b, 8, 9a, 9b, 10, 11, 12 | R, S |
| F, docs | 13 | B |

R and S run side by side and share no file: neither changes `tests/modules/planning/builders.py`, a package file or
a file of story A but `domain/published.py`, which only S changes (Task 6). Inside a story the tasks are a chain in
the order given. Critical path: 1, then S (3), then B (8), then 13: 13 cards.

Every task closes with the same two steps, written once here:

- **Gates:** `uv run pytest -q -n 4 && uv run ruff check && uv run xarch check --strict`, all green.
- **Commit:** `git add` the task's files, `git commit -m "<the task's commit line>"`.

---

## Story A: types

### Task 1 (A1): The proposal types, the reader and the finding type

**Size:** about 300 lines. **Spec:** V2. **Splits at:** the tree helpers of `Proposal` with `test_proposal.py`
become a second card of story A, after this one and before R and S.

**Files:**
- Create (the skeleton, all empty): `unlit/modules/planning/__init__.py`, `domain/__init__.py`,
  `application/__init__.py`, `application/logic/__init__.py`, `application/ports/__init__.py`,
  `application/services/__init__.py`, `application/controller.py`, `adapters/__init__.py`, `contract/__init__.py`
- Create: `domain/proposal.py`, `domain/published.py`, `domain/errors.py`, `application/logic/read_proposal.py`
- Test: `tests/modules/planning/__init__.py`, `domain/__init__.py`, `application/__init__.py`,
  `application/logic/__init__.py`, `adapters/__init__.py` (empty); `tests/modules/planning/builders.py`;
  `tests/modules/planning/domain/test_proposal.py`; `tests/modules/planning/application/logic/test_read_proposal.py`

**Interfaces (produces):**
- `domain/proposal.py`: `KINDS = ("behavior", "docs", "config", "refactor")`. Frozen dataclasses
  `CardDraft(index: int, key: str, title: str, description: str, parent: str | None, blocked_by: tuple[str, ...],
  files: tuple[str, ...] = (), est_lines: int | None = None, kind: str | None = None, spec_refs: tuple[str, ...] =
  ())` with the property `path` (`cards[<index>]`), and `Proposal(slug: str, spec: str, requirements: tuple[str,
  ...], cards: tuple[CardDraft, ...])` with:
  - `card(key) -> CardDraft | None`: the first card with that key;
  - `children(key) -> tuple[CardDraft, ...]`: the cards whose `parent` is `key`, in file order;
  - `level(card) -> str | None`: `"milestone"` when `parent` is `None`; `"story"` when its parent is a milestone;
    `"subtask"` when its parent is a story; `None` otherwise (a parent that names no card, a card under a subtask, a
    parent loop);
  - `stories` and `subtasks`: the cards of that level, in file order.
- `domain/published.py`: frozen `ProposalProblem(path: str, message: str)` and `Finding(rule: str, path: str,
  message: str)`.
- `domain/errors.py`: `ProposalMalformed(Exception)` with `problems: tuple[ProposalProblem, ...]`.
- `read_proposal(text: str) -> Proposal`. Text that is not JSON raises with one problem `$: not JSON: <reason>`; a
  document that is no object, `$: must be an object`. The top keys are exactly `slug`, `spec`, `requirements`,
  `cards`. A card's keys are `key`, `title`, `description`, `parent`, `blocked_by` (all required) and `files`,
  `est_lines`, `kind`, `spec_refs` (optional). An unknown key, a missing key, a wrong type (`bool` is not an `int`),
  a blank `title`, a `slug` or `key` that does not match `[a-z][a-z0-9-]{0,39}`, a `kind` outside `KINDS`, a negative
  `est_lines` is a problem. Every problem is collected before raising; lists become tuples; `index` is the card's
  place in `cards`.
- `tests/modules/planning/builders.py`, complete here (R and S do not change it): `milestone(key="m")`,
  `story(key, blocked_by=(), parent="m")`, `subtask(key, parent, blocked_by=(), **changes)` (defaults: one file
  `unlit/<key>.py`, `est_lines=100`, `kind="behavior"`), `proposal(*cards, requirements=(), slug="x",
  spec="docs/spec.md")` (sets each card's `index`), `text(proposal) -> str` (the JSON the file holds).

**Guard wiring:** no port, no service. `domain/proposal.py` is reached by `test_proposal.py`; `domain/published.py`
and `domain/errors.py` by `test_read_proposal.py` through `read_proposal.py` (unit tier, same tier). Run
`uv run xarch check --strict` right after the skeleton exists, before any other code. If it reports the empty
`controller.py` or an empty package file, follow its `fix:` line; do not add a placeholder class. If its demands
contradict each other, stop and escalate.

- [ ] **Step 1: Create the skeleton** and run `uv run xarch check --strict`.
- [ ] **Step 2: Write the failing tests:**
  - `test_proposal.py::test_a_level_follows_from_the_parent` (table: the milestone, a story, a subtask, a card under
    a subtask, a parent that names no card, a card that is its own parent);
    `test_children_come_in_file_order`; `test_the_path_of_a_card_names_its_place`.
  - `test_read_proposal.py::test_a_whole_file_reads_into_the_types`: `read_proposal(text(p)) == p`;
    `test_text_that_is_not_json_is_one_problem_at_the_root`; `test_a_document_that_is_no_object_is_refused`;
    `test_every_problem_is_reported_with_its_path`: an unknown top key, `cards[1].kind` of `"chore"`,
    `cards[2].est_lines` of `True` and a missing `cards[0].title` raise once with four problems, among them
    `ProposalProblem("cards[1].kind", "must be one of behavior, docs, config, refactor")`;
    `test_a_key_or_slug_of_the_wrong_form_is_reported` (table: `"Rules"`, `"1a"`, 41 characters);
    `test_the_subtask_fields_are_optional`.
- [ ] **Step 3: Run** `uv run pytest -q tests/modules/planning`, expected: fails on the import.
- [ ] **Step 4: Implement** the types and `read_proposal`.
- [ ] **Step 5: Gates.**
- [ ] **Step 6: Commit** `planning: the proposal types, the reader of a proposal file and the finding type`.

---

## Story R: structure and size (after A)

### Task 2 (A2): The rule STRUCTURE

**Size:** about 250 lines. **Spec:** V3. **Splits at:** the chain and cycle checks, with their tests, as
`chain_rule.py`.

**Files:**
- Create: `unlit/modules/planning/application/logic/structure_rule.py`
- Test: `tests/modules/planning/application/logic/test_structure_rule.py`

**Interfaces:** consumes Task 1. Produces `structure_findings(proposal: Proposal) -> list[Finding]`, rule
`"STRUCTURE"`, the findings in file order of the card at fault. Paths: `cards[i].key`, `cards[i].parent`,
`cards[i].blocked_by[j]`, `cards[i].blocked_by` (a chain or cycle finding), `cards[i].kind`, `cards[i].est_lines`,
`cards[i]` (a story with no subtask), `cards` (no milestone).

**Guard wiring:** no port. The file is reached by its unit test. `no-duplicates` compares the cycle walk with
`runs/application/logic/assert_no_blocker_cycles.py`: this walk returns the trail as a finding and raises nothing. If
the guard still reports it, its `fix:` line asks for a function in `kernel/logic/` that `runs` would also use: that
changes `runs`, so stop and escalate.

- [ ] **Step 1: Write the failing tests:**
  - `test_a_well_shaped_proposal_has_no_finding` (two stories, one blocked by the other, two chained subtasks each).
  - `test_a_key_used_twice_is_reported_at_the_second_card`.
  - `test_a_proposal_needs_exactly_one_milestone` (none; two).
  - `test_a_milestone_with_a_blocker_is_reported`.
  - `test_a_parent_that_names_no_card_is_reported`; `test_a_card_under_a_subtask_is_reported`.
  - `test_a_blocker_must_be_a_card_of_the_same_level` (table: a key that names no card, the card itself, a story
    blocked by a subtask, a subtask blocked by a subtask of another story).
  - `test_a_cycle_among_stories_is_reported_with_its_trail`: `a` blocked by `c`, `b` by `a`, `c` by `b` gives one
    finding whose message holds `a -> c -> b -> a`; `test_a_cycle_among_a_story_s_subtasks_is_reported`.
  - `test_a_story_without_subtasks_is_reported`.
  - `test_a_story_s_subtasks_are_one_chain` (table, reported: two subtasks with no blocker; one subtask blocked by
    two siblings; two subtasks blocked by the same sibling. Not reported: one subtask; three in a path, written in
    any file order).
  - `test_a_subtask_without_kind_or_est_lines_is_reported`;
    `test_a_story_or_milestone_with_a_subtask_field_is_reported`.
- [ ] **Step 2: Run** the file, expected: fails on the import.
- [ ] **Step 3: Implement.** The cycle walk is depth first from each card in file order and reports the first cycle
  of each sibling group.
- [ ] **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the structure rule of a proposal`.

### Task 3 (A3): The rules FILES and SIZE

**Size:** about 170 lines. **Spec:** V4, V5.

**Files:**
- Create: `unlit/modules/planning/domain/limits.py`, `application/logic/files_rule.py`,
  `application/logic/size_rule.py`
- Test: `tests/modules/planning/application/logic/test_files_rule.py`, `test_size_rule.py`

**Interfaces (produces):** `domain/limits.py`: `MAX_LINES = 300`, `MAX_FILES = 10`.
`files_findings(proposal) -> list[Finding]` (rule `"FILES"`, paths `cards[i].files` and `cards[i].files[j]`).
`counted_files(card: CardDraft) -> tuple[str, ...]` in `size_rule.py`: the card's files without those named
`__init__.py` and those under `tests/`. `size_findings(proposal) -> list[Finding]` (rule `"SIZE"`, paths
`cards[i].est_lines` and `cards[i].files`), each message naming the number found and the limit. Both rules judge
subtasks only and are called only on a proposal STRUCTURE accepted.

**Guard wiring:** no port. `domain/limits.py` is reached by `test_size_rule.py` through `size_rule.py`.

- [ ] **Step 1: Write the failing tests:**
  - `test_files_rule.py::test_each_named_path_is_repository_relative` (table, reported: `""`, `"/abs/x.py"`,
    `"../x.py"`, `"a/./x.py"`, `"a\\x.py"`. Not reported: `"unlit/modules/planning/domain/proposal.py"`,
    `"README.md"`); `test_a_subtask_with_no_file_is_reported`; `test_a_file_named_twice_in_one_card_is_reported`;
    `test_a_story_is_not_judged`.
  - `test_size_rule.py::test_a_card_at_the_limits_passes` (300 lines, 10 counted files);
    `test_a_card_over_300_lines_is_reported`; `test_a_card_over_ten_counted_files_is_reported`;
    `test_package_files_and_test_files_are_not_counted` (10 app files, 6 test files and 3 `__init__.py` pass).
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the files rule and the size rule`.

---

## Story S: sharing and coverage (after A, beside R)

### Task 4 (A4): The rules OVERLAP and DOCS-AFTER-CODE

**Size:** about 250 lines. **Spec:** V6, V7. **Splits at:** `docs_after_code_rule.py` with its test.

**Files:**
- Create: `unlit/modules/planning/application/logic/reach.py`, `overlap_rule.py`, `docs_after_code_rule.py`
- Test: `tests/modules/planning/application/logic/test_reach.py`, `test_overlap_rule.py`,
  `test_docs_after_code_rule.py`

**Interfaces:**
- Produces `blockers_of(proposal) -> dict[str, frozenset[str]]`: for each card key, every card it is blocked by,
  directly or through others. `in_order(proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]`: `cards`
  with every blocker before what it blocks, file order otherwise (for a story's subtasks: the chain; for stories: a
  dependency order). Both are called only on a proposal STRUCTURE accepted.
- `overlap_findings(proposal) -> list[Finding]`, rule `"OVERLAP"`: one finding per file and pair of stories, at the
  path of the file entry in the later story (`cards[i].files[j]`), the message naming both stories and ending
  `add a blocked_by edge between the stories or merge them`.
- `docs_after_code_findings(proposal) -> list[Finding]`, rule `"DOCS-AFTER-CODE"`, at `cards[i].files[j]` of the
  `docs` card, naming the card it must follow.

**Guard wiring:** no port. Each file has its unit test.

- [ ] **Step 1: Write the failing tests:**
  - `test_reach.py::test_blockers_are_followed_through_other_cards` (`c` blocked by `b`, `b` by `a`);
    `test_in_order_puts_blockers_first_and_keeps_file_order_otherwise`.
  - `test_overlap_rule.py::test_stories_with_disjoint_files_pass`;
    `test_two_unrelated_stories_sharing_a_file_are_reported_once`;
    `test_stories_joined_by_an_edge_may_share_a_file`; `test_stories_joined_through_a_third_may_share_a_file`;
    `test_siblings_under_one_blocker_sharing_a_file_are_reported`;
    `test_a_file_shared_inside_one_story_is_not_reported`;
    `test_the_composition_root_is_not_exempt` (`unlit/bootstrap/app.py` in two unrelated stories).
  - `test_docs_after_code_rule.py::test_a_docs_card_after_the_code_in_its_chain_passes`;
    `test_a_docs_card_before_the_code_in_its_chain_is_reported`;
    `test_a_docs_card_in_a_story_blocked_by_the_code_s_story_passes` (also through a third story);
    `test_a_docs_card_in_a_story_beside_the_code_is_reported`;
    `test_a_docs_card_that_names_only_its_own_pages_passes`; `test_two_docs_cards_sharing_a_page_are_not_judged`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: stories that can run together share no file, docs cards follow their code`.

### Task 5 (A5): The rule COVERAGE

**Size:** about 110 lines. **Spec:** V8.

**Files:**
- Create: `unlit/modules/planning/application/logic/coverage_rule.py`
- Test: `tests/modules/planning/application/logic/test_coverage_rule.py`

**Interfaces (produces):** `coverage_findings(proposal) -> list[Finding]`, rule `"COVERAGE"`: an id no subtask
names, at `requirements[i]`; a `spec_refs` entry that is not in `requirements`, at `cards[i].spec_refs[j]`.

**Guard wiring:** no port. The file has its unit test.

- [ ] **Step 1: Write the failing tests:** `test_every_id_named_by_a_subtask_passes`;
  `test_an_id_no_subtask_names_is_reported_at_its_place`; `test_a_ref_that_is_not_listed_is_reported_at_the_card`;
  `test_a_proposal_without_requirements_and_without_refs_passes`; `test_one_ref_on_two_cards_is_no_finding`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: every requirement is covered by a subtask`.

### Task 6 (A6): The metrics, in cards

**Size:** about 180 lines. **Spec:** V9.

**Files:**
- Create: `unlit/modules/planning/application/logic/critical_path.py`, `story_lanes.py`
- Modify: `unlit/modules/planning/domain/published.py` (add `PlanMetrics`)
- Test: `tests/modules/planning/application/logic/test_critical_path.py`, `test_story_lanes.py`

**Interfaces:** consumes `in_order` (Task 4). Produces frozen `PlanMetrics(critical_path: tuple[str, ...], lanes:
tuple[str, ...])` (subtask keys; story keys). `critical_path(proposal) -> tuple[str, ...]`: the subtask keys of the
heaviest chain of stories, each story's subtasks in chain order; a tie keeps the chain found first in file order.
`story_levels(proposal) -> tuple[tuple[str, ...], ...]` (a story is in the first level where all its blockers are
placed) and `lanes(proposal) -> tuple[str, ...]` (the widest level; the first on a tie).

**Guard wiring:** no port. `no-duplicates` compares `story_levels` with `runs/application/logic/story_levels.py`
(`topological_levels`): this one answers keys from a `Proposal` and raises nothing, since STRUCTURE already refused
a cycle. If the guard reports it, stop and escalate (the `fix:` would move a function of `runs`).

- [ ] **Step 1: Write the failing tests**, on the diamond `a` (3 subtasks), `b` (1), `c` (2) blocked by `a` and
  `b`, `d` (1) blocked by `c`:
  - `test_the_critical_path_is_the_chain_with_the_most_subtasks`: the keys of `a`, `c`, `d`, six in all, in chain
    order; `test_one_story_is_its_own_path`; `test_a_tie_keeps_the_first_chain_in_file_order`;
    `test_subtasks_come_in_chain_order_whatever_the_file_order`.
  - `test_levels_place_a_story_after_all_its_blockers`: `(("a", "b"), ("c",), ("d",))`;
    `test_the_lanes_are_the_widest_level`: `("a", "b")`; `test_unrelated_stories_are_one_level`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the critical path and the lanes of a proposal, in cards`.

---

## Story B: check and apply (after R and S)

### Task 7 (B1): The `check` use case, wired

**Size:** about 360 lines as one card: over the limit. **It is cut as two cards**, part a (about 80 lines, pure) and
part b (about 280 lines), each green on its own. **Spec:** V1, V2.

#### Part a: the verdict

**Files:**
- Create: `unlit/modules/planning/domain/verdict.py`, `application/logic/judge_proposal.py`
- Test: `tests/modules/planning/application/logic/test_judge_proposal.py`

**Interfaces:** consumes every rule of Tasks 2 to 5 and the metrics of Task 6. Produces frozen
`Verdict(findings: tuple[Finding, ...], metrics: PlanMetrics | None)`. `judge_proposal(proposal) -> Verdict`:
STRUCTURE first; when it reports, its findings alone and `metrics` `None`; else FILES, SIZE, OVERLAP,
DOCS-AFTER-CODE, COVERAGE in that order, and the metrics.

**Guard wiring:** no port. Both files are reached by the unit test.

- [ ] **Step 1: Write the failing tests:** `test_a_clean_proposal_has_no_finding_and_has_metrics`;
  `test_a_structure_finding_stops_every_other_rule` (a cycle and a card of 400 lines: STRUCTURE only, `metrics is
  None`); `test_findings_come_in_rule_order` (one of each of the five other rules).
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the verdict on a proposal`.

#### Part b: the use case

**Files:**
- Create: `unlit/modules/planning/application/ports/proposal_files.py`, `adapters/local_proposal_files.py`,
  `application/services/check_service.py`, `contract/commands.py`, `contract/results.py`
- Modify: `application/controller.py`, `contract/__init__.py`, `domain/errors.py`, `domain/published.py`,
  `unlit/bootstrap/app.py`, `unlit/bootstrap/ports.py`
- Test: `tests/modules/planning/application/conftest.py`, `wired.py`, `test_check_proposal.py`;
  `tests/modules/planning/adapters/test_local_proposal_files.py`

**Interfaces (produces):**
- `domain/errors.py`: `ProposalUnreadable(reason: str)`, `ProposalRejected(verdict: Verdict)`.
- `ProposalFiles(Protocol).read(path: Path) -> str`: the text of the file; `ProposalUnreadable` when there is no
  such file, it cannot be read or it is not UTF-8.
- `LocalProposalFiles(files: LocalFiles)`: `LocalFiles.read_text`; `None`, `OSError` and `UnicodeDecodeError` become
  `ProposalUnreadable`.
- `CheckService(files: ProposalFiles)`: `accepted(path) -> tuple[Proposal, PlanMetrics]` reads, `read_proposal`,
  `judge_proposal`, raises `ProposalRejected` on a finding; `check(path) -> PlanMetrics`.
- `contract/`: `CheckProposal(path: Path)`; `Checked(metrics: PlanMetrics)`, `Invalid(findings: tuple[Finding, ...],
  metrics: PlanMetrics | None)`, `Malformed(problems: tuple[ProposalProblem, ...])`, `Unreadable(reason: str)`;
  `CheckProposalResult = Checked | Invalid | Malformed | Unreadable`. `domain/published.py` keeps `Finding`,
  `ProposalProblem` and `PlanMetrics`; `contract/__init__.py` re-exports them with the commands and results.
- `PlanningController(checks: CheckService).check(cmd: CheckProposal) -> CheckProposalResult`.

**Guard wiring:**
- `dead-code` (port): `ProposalFiles` is named by `check_service.py` (the type of `CheckService`'s argument) and by
  `local_proposal_files.py` (`class LocalProposalFiles(ProposalFiles)`), both in this card.
- Built in `bootstrap/app.py`: a new `_planning(*, files: LocalFiles) -> tuple[PlanningPorts, PlanningController]`,
  called in `build_app` after `_board`: `ports = PlanningPorts(files=LocalProposalFiles(files))`, `checks =
  CheckService(ports.files)`, `PlanningController(checks)`. `App` gains `planning: PlanningController`;
  `bootstrap/ports.py` gains `PlanningPorts(files: ProposalFiles)` and `Ports.planning`.
- `scenario-coverage`: `CheckProposalResult` is covered by `tests/modules/planning/application/test_check_proposal.py`.
- `dead-code` (untested): the port, the service, the controller and `contract/` are reached by that table through
  the real controller; the adapter by `test_local_proposal_files.py` (unit tier, a `LocalFiles` over the sandbox).
- `pass-through`: `CheckService.check` reads, judges and raises; it does not forward one call. If the guard lists
  `PlanningController.check` or `CheckService.check`, follow the `fix:` line; if that would remove the service or
  the controller, stop and escalate.
- If a test of the composition (`tests/acceptance/test_composition.py`, `test_app.py`) lists the modules of `App` or
  `Ports`, add `planning` to its list; that adds a case, it loosens nothing.

- [ ] **Step 1: Write the failing tests:**
  - `wired.py`: `controller(files: Mapping[Path, str] | None = None) -> PlanningController`: writes each file under
    the sandbox and answers `wired_app().planning`. `conftest.py`: the autouse `fresh_sandbox()` fixture, as
    `tests/modules/profile/application/conftest.py`.
  - `test_check_proposal.py`, one table: `checked` (a clean file: `Checked` with the metrics of the proposal),
    `invalid` (a subtask of 400 lines: `Invalid` holding one `SIZE` finding and the metrics), `invalid-structure`
    (two unchained subtasks: `Invalid` with `metrics` `None`), `malformed` (`"{,"`: `Malformed` with `$: not JSON`
    as the start of its one message, asserted in a standalone test if the reason's text is not stable),
    `unreadable` (no such file).
  - `test_local_proposal_files.py::test_the_text_of_a_file_is_read`; `test_a_missing_file_is_unreadable`;
    `test_bytes_that_are_not_utf8_are_unreadable`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the check use case, wired into the app`.

### Task 8 (B2): The command `unlit plan check`

**Size:** about 160 lines. **Spec:** V1.

**Files:**
- Create: `unlit/cli/commands/plan.py`
- Modify: `unlit/cli/dependencies.py` (`planning_controller`), `unlit/bootstrap/app.py` (`_cli`:
  `cli.add_typer(plan_commands.app, name="plan")`), `tests/cli/conftest.py` (the `client` fixture takes `planning`
  and registers the group)
- Test: `tests/cli/commands/test_plan.py`

**Interfaces:** consumes `CheckProposal` and its results. Produces `unlit plan check PROPOSAL [--pretty]`, with the
envelopes of the spec's section 8 through `show` and `fail` of `cli/terminal.py`: `Checked` gives `{"proposal",
"findings": [], "metrics"}`; `Invalid` fails with `ProposalInvalid`, `findings` and `metrics`; `Malformed` with
`ProposalMalformed` and `problems`; `Unreadable` with `ProposalUnreadable`. `metrics` is `{"critical_path",
"critical_cards", "lanes", "lane_count"}`, or `null`.

**Guard wiring:** no port, no service. `plan.py` is reached by the rendering test with a `Mock` controller, as
`tests/cli/commands/test_check.py` does.

- [ ] **Step 1: Write the failing tests** (a table of the controller's answer, the arguments, the exit code and what
  is printed): `checked`, `checked-pretty`, `invalid` (each finding with `rule`, `path`, `message`),
  `invalid-without-metrics` (`"metrics": null`), `malformed`, `unreadable`;
  `test_plan_check_help_names_its_argument`.
- [ ] **Step 2: Run**, expected: fails (no such command). **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `cli: unlit plan check judges a proposal file`.

### Task 9 (B3): The apply, read side

**Size:** about 480 lines as one card: over the limit. **It is cut as two cards**, part a (about 240 lines, pure)
and part b (about 240 lines), each green on its own. **Spec:** V11, V13.

#### Part a: the plan key, the card text and the steps of an apply

**Files:**
- Create: `unlit/modules/planning/domain/board_card.py`, `application/logic/plan_key.py`,
  `application/logic/card_text.py`, `application/logic/apply_plan.py`
- Modify: `unlit/modules/planning/domain/published.py` (add `PlannedCard`, `PlannedEdge`, `ApplyPlan`)
- Test: `tests/modules/planning/application/logic/test_plan_key.py`, `test_card_text.py`, `test_apply_plan.py`

**Interfaces:**
- Consumes `in_order` (Task 4).
- `domain/board_card.py`: frozen `BoardCard(card_id: str, description: str | None, blocked_by: tuple[str, ...])`
  (`blocked_by` holds card ids).
- `domain/published.py`: frozen `PlannedCard(key: str, title: str, text: str, parent: str | None, blocked_by:
  tuple[str, ...])`, `PlannedEdge(key: str, by: str)` (proposal keys), `ApplyPlan(steps: tuple[PlannedCard |
  PlannedEdge, ...], kept: tuple[str, ...], unplanned: tuple[str, ...])` (`unplanned` holds full plan keys).
- `plan_key.py`: `TRAILER = "Plan-Key"`; `plan_key(slug, key) -> str` (`<slug>/<key>`); `with_plan_key(text, key) ->
  str` (the text without trailing blank lines, a blank line, `Plan-Key: <key>`); `plan_key_of(description: str |
  None) -> str | None` (the value of the last line that is exactly a `Plan-Key:` trailer); `keyed(cards:
  Sequence[BoardCard]) -> dict[str, BoardCard]` (by plan key; a card without one is left out; a key on two cards
  keeps the first).
- `card_text(proposal, card) -> str`: the description; for a subtask then `Kind:`, `Files:` with one path per line,
  `Est-Lines:` and `Spec: <spec> (<ids>)`; the trailer last.
- `apply_plan(proposal, existing: Mapping[str, BoardCard]) -> ApplyPlan`: the steps in order: the milestone, the
  stories `in_order`, then each story's subtasks in chain order. A card whose plan key is in `existing` is kept and
  gives a `PlannedEdge` for each blocker of the file that its `blocked_by` lacks (a blocker that is itself new
  counts as lacking); a card whose key is not there gives a `PlannedCard`. `unplanned`: the keys of `existing` under
  `<slug>/` that the file does not have.

**Guard wiring:** no port. `board_card.py` and the new types of `published.py` are reached by `test_apply_plan.py`.
`no-twins` may compare `PlannedCard` with the board's `AddCard` or `BoardCard` with a card type of `runs` or
`workflow`; the field names differ. If it reports one, stop and escalate.

- [ ] **Step 1: Write the failing tests:**
  - `test_plan_key.py::test_a_key_written_is_the_key_read`; `test_a_description_without_a_trailer_has_no_key` (also
    `None`, `""`); `test_a_trailer_inside_the_text_is_not_the_key`; `test_the_last_trailer_wins`;
    `test_cards_are_keyed_and_the_first_of_two_wins`.
  - `test_card_text.py::test_a_subtask_s_text_stands_alone` (the description, `Kind: behavior`, each file on its
    line, `Est-Lines: 100`, `Spec: docs/spec.md (V2, V3)`, the last line `Plan-Key: x/a1`);
    `test_a_story_s_text_is_its_description_and_the_trailer`.
  - `test_apply_plan.py::test_an_empty_board_gets_every_card_blockers_first`;
    `test_a_board_that_has_every_card_gets_no_step`; `test_only_the_missing_cards_are_planned`;
    `test_a_kept_card_missing_an_edge_gets_the_edge`; `test_a_kept_card_is_never_planned_again_whatever_its_title`;
    `test_a_card_the_file_no_longer_has_is_unplanned`; `test_another_proposal_s_cards_are_ignored`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the plan key of a card and the steps of an apply`.

#### Part b: the preview of an apply

**Files:**
- Create: `unlit/modules/planning/application/ports/plan_board.py`, `adapters/board_plan_board.py`,
  `application/services/apply_service.py`
- Modify: `application/controller.py`, `contract/commands.py`, `contract/results.py`, `contract/__init__.py`,
  `domain/errors.py`, `unlit/bootstrap/app.py`, `unlit/bootstrap/ports.py`,
  `tests/modules/planning/application/wired.py`
- Test: `tests/modules/planning/adapters/test_board_plan_board.py`,
  `tests/modules/planning/application/test_preview_apply.py`

**Interfaces (produces):**
- `domain/errors.py`: `PlanBoardRefused(message: str)`.
- `PlanBoard(Protocol).cards(repo_dir: Path) -> tuple[BoardCard, ...]`: every card of the repository's board, each
  card before the cards below it; `PlanBoardRefused` with the board's reason otherwise.
- `BoardPlanBoard(board: _Board)`, the private `_Board` protocol naming `tree`: `ShowTree(repo_dir, None)`; `Grown`
  is flattened depth first, a card's `blocked_by` the ids of its blockers; `Outside(start)` becomes
  `PlanBoardRefused("no registered project at or above <start>; run `unlit init` there")`; `Missing` and `Foreign`
  become `PlanBoardRefused` naming the card.
- `ApplyService(checks: CheckService, board: PlanBoard).preview(repo_dir, path) -> ApplyPlan`:
  `checks.accepted(path)`, `board.cards`, `keyed`, `apply_plan`. It writes nothing.
- `contract/`: `PreviewApply(repo_dir: Path, path: Path)`; `Previewed(plan: ApplyPlan)`, `Refused(message: str,
  created: tuple[str, ...] = ())`; `PreviewApplyResult = Previewed | Invalid | Malformed | Unreadable | Refused`.
  `PlanningController.preview(cmd) -> PreviewApplyResult`.

**Guard wiring:**
- `dead-code` (port): `PlanBoard` is named by `apply_service.py` and by `board_plan_board.py`
  (`class BoardPlanBoard(PlanBoard)`), both in this card.
- Built in `bootstrap/app.py`: `_planning` gains `board: BoardController`; `PlanningPorts` gains `board: PlanBoard`,
  filled with `BoardPlanBoard(board)`; `ApplyService(checks, ports.board)` is handed to
  `PlanningController(checks, applies)`.
- `must-import`: the adapter imports `unlit.modules.board.contract`.
- `scenario-coverage`: `PreviewApplyResult` is covered by `test_preview_apply.py`.
- `dead-code` (untested): the port, the service and the new contract types through that table; the adapter by
  `test_board_plan_board.py`, a unit test that hands it a stub with one `tree` method answering board contract
  values, as `tests/modules/runs/adapters/test_profile_run_settings.py` does for `profile`.
- `pass-through`: `ApplyService.preview` makes four calls. If the guard lists `PlanningController.preview`, follow
  its `fix:` line; if that would remove the controller method, stop and escalate.

- [ ] **Step 1: Write the failing tests:**
  - `wired.py` gains `board(*commands: Sequence[str])`: runs each command through the real CLI of the wired app with
    the working directory set to `REPO` (`contextlib.chdir`), `init` first, as
    `tests/modules/runs/application/wired.py` seeds its board; and `tree() -> list` that reads the board back
    through `unlit tree`.
  - `test_board_plan_board.py::test_every_card_is_listed_a_card_before_those_below_it`;
    `test_a_card_s_blockers_are_listed_by_id`; `test_a_folder_outside_every_project_is_refused`.
  - `test_preview_apply.py`, one table: `empty-board` (every card a step), `all-applied` (the cards made through the
    CLI with their trailers: no step, all `kept`), `invalid`, `malformed`, `unreadable`, `no-project` (`Refused`).
    Standalone: `test_a_preview_leaves_the_board_as_it_was`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: the preview of an apply reads the board and writes nothing`.

### Task 10 (B4): The apply creates the cards and the edges

**Size:** about 290 lines. **Spec:** V10, V11. **Splits at:** the port's `add` and `block` with the adapter and its
unit tests (about 95 lines) first, the use case second.

**Files:**
- Modify: `unlit/modules/planning/application/ports/plan_board.py`, `adapters/board_plan_board.py`,
  `application/services/apply_service.py`, `application/controller.py`, `contract/commands.py`,
  `contract/results.py`, `contract/__init__.py`, `domain/errors.py`
- Test: `tests/modules/planning/adapters/test_board_plan_board.py` (add),
  `tests/modules/planning/application/test_apply_proposal.py`

**Interfaces (produces):**
- `PlanBoard.add(repo_dir, title: str, text: str, parent_id: str | None, blocked_by: tuple[str, ...]) -> str`
  (`AddCard`; the new card's id) and `PlanBoard.block(repo_dir, card_id: str, blocker_id: str) -> None`
  (`BlockCard`); every other answer of the board is `PlanBoardRefused` saying it (`Looped`: `<card> blocked by
  <blocker> would close a loop`).
- `domain/errors.py`: `ApplyStopped(message: str, created: tuple[str, ...])`.
- `ApplyService.apply(repo_dir, path) -> Applied`: the preview's plan, performed step by step; the card id of each
  key is known from the kept cards and from each card as it is created. A `PlanBoardRefused` stops it as
  `ApplyStopped` with the plan keys created so far.
- `contract/`: `ApplyProposal(repo_dir: Path, path: Path)`; `Applied(milestone_id: str, created: tuple[str, ...],
  blocked: tuple[tuple[str, str], ...], kept: tuple[str, ...], unplanned: tuple[str, ...])`;
  `ApplyProposalResult = Applied | Invalid | Malformed | Unreadable | Refused`.
  `PlanningController.apply(cmd) -> ApplyProposalResult`; `ApplyStopped` and `PlanBoardRefused` become `Refused`.

**Guard wiring:**
- No new port and no new adapter: `PlanBoard` and `BoardPlanBoard` grow; `bootstrap/app.py` does not change.
- `scenario-coverage`: `ApplyProposalResult` is covered by `test_apply_proposal.py`.
- `stand-ins`: `PlanBoard` stays a read port (`cards` and `add` answer values) and no edge: no fake, no mock.
- `no-twins`: `Applied` and `ApplyPlan` share `kept` and `unplanned` only; if the guard reports them, stop and
  escalate.

- [ ] **Step 1: Write the failing tests:**
  - `test_board_plan_board.py::test_add_answers_the_new_card_s_id`; `test_add_sends_the_parent_and_the_blockers`;
    `test_block_adds_an_edge`; `test_a_refused_add_is_raised_with_the_board_s_reason`;
    `test_a_loop_is_refused_naming_both_cards`.
  - `test_apply_proposal.py`, one table: `applied` (the board's tree is the proposal: the levels, each subtask
    blocked by the one before, each story by its blockers, every description ending in its trailer), `applied-twice`
    (`created == ()`, the tree unchanged), `invalid` and `malformed` (the board is empty), `unreadable`,
    `no-project` (`Refused`).
  - Standalone: `test_an_apply_after_a_refusal_half_way_creates_only_the_rest`: a file with stories `a` and `b` is
    applied; `a` is blocked by `b` by hand (`unlit block`); the file gains a story `c` with one subtask, written
    before `b`, and the edge `b` blocked by `a`. The apply answers `Refused` (the board's loop) with `created ==
    ("x/c",)`. The hand edge is removed (`unlit unblock`); the next apply answers `Applied` with `created ==
    ("x/c1",)` and the edge, and the tree holds every card once.
  - Standalone: `test_a_card_removed_from_the_file_is_unplanned_and_stays`.
- [ ] **Step 2: Run**, expected: fails on the import. **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `planning: an apply creates the cards a proposal lacks, once`.

### Task 11 (B5): The command `unlit plan apply`

**Size:** about 190 lines. **Spec:** V10, V12, V13.

**Files:**
- Modify: `unlit/cli/commands/plan.py`
- Test: `tests/cli/commands/test_plan.py` (add)

**Interfaces:** consumes `PreviewApply`, `ApplyProposal` and their results; `CheckShape`, `ShapeChecked`,
`CheckRefused` of `runs`. Produces `unlit plan apply PROPOSAL [--repo-dir DIR] [--dry-run] [--pretty]` with the
envelopes of the spec's section 8. `--repo-dir` defaults to the working directory, resolved as the board commands
resolve it. With `--dry-run`: the preview only. Without: the apply, then
`runs_controller(ctx).check(CheckShape(repo_dir, milestone_id))`; `ShapeChecked` gives `"check": "passed"`;
`CheckRefused(kind, message)` fails with that kind and message, `milestone_id` and `created`. `Invalid`,
`Malformed` and `Unreadable` are shown as `plan check` shows them (one helper in `plan.py`); `Refused` fails with
`PlanBoardRefused`, the message and `created`.

**Guard wiring:** no port, no service. The command names two controllers, as `cli/commands/profile.py` does.

- [ ] **Step 1: Write the failing tests** (the same table shape as Task 8, two `Mock` controllers): `dry-run`,
  `applied-and-checked`, `applied-but-the-check-refused` (the check was asked with the applied milestone's id),
  `invalid`, `malformed`, `unreadable`, `refused-half-way` (`created` is shown);
  `test_a_dry_run_never_asks_for_the_apply_or_the_check`; `test_a_refused_apply_never_asks_for_the_check`.
- [ ] **Step 2: Run**, expected: fails (no such command). **Step 3: Implement.** **Step 4: Gates.**
- [ ] **Step 5: Commit** `cli: unlit plan apply creates the cards and runs the shape check`.

### Task 12 (B6): The round trip: check, apply, `unlit check`

**Size:** about 200 lines, tests only. **Spec:** V14, V11.

**Files:**
- Test: `tests/acceptance/test_plan.py`

**Guard wiring:** no app code. The tier is acceptance (`xarch where tests/acceptance/test_plan.py`): the app built
by `bootstrap/`, a repository and a board in `tmp_path`, the proposal written by the test; test code only from
`tests/acceptance/` (the `repo`, `app`, `invoke`, `init` helpers of `tests/acceptance/test_check.py` move to
`tests/acceptance/conftest.py` only if they are already shared; else this file writes its own).

- [ ] **Step 1: Write the tests:**
  - `test_a_file_the_check_accepts_passes_unlit_check_once_applied`, a table of files (one story of three chained
    subtasks; stories `a`, `b` blocked by `a`, `c` beside them, two subtasks each; a diamond of four stories): `plan
    check` exits 0, `plan apply` exits 0 with `"check": "passed"`, and `check <milestone id>` exits 0 and names the
    milestone.
  - `test_a_shape_unlit_check_refuses_is_a_structure_finding_as_a_file`, a table of shapes (two subtasks not chained;
    a card under a subtask; a story with no subtask): the board made by hand with `add` and `block` makes `check`
    exit 3 with `CardShapeError`; the same shape as a file makes `plan check` exit 1 with a `STRUCTURE` finding, and
    `plan apply` creates nothing.
  - `test_the_same_file_twice_creates_nothing_the_second_time`: `"created": []`, `tree` unchanged.
  - `test_a_dry_run_leaves_the_board_empty`.
  - `test_a_file_edited_by_hand`: a trailing comma gives `ProposalMalformed` at `$` and an empty board; after an
    apply, a subtask's key renamed in the file gives one created card on the next apply, the old key under
    `unplanned`, and no card deleted.
  - `test_plan_check_needs_no_project`: in a folder with no board it exits 0.
- [ ] **Step 2: Run** `uv run pytest -q tests/acceptance/test_plan.py`, expected: green on Tasks 7 to 11. A failure
  is a finding in those tasks' code: fix it there, with a test in the module's own tier.
- [ ] **Step 3: Gates.**
- [ ] **Step 4: Commit** `tests: a proposal the check accepts, applied, passes unlit check`.

---

## Story F: docs (after B)

### Task 13 (F1): The project documentation and the handover note

**Size:** docs only. **Spec:** V15.

**Files:**
- Modify: `README.md` (a section "Planning a milestone": the two commands, the file, the rules, the exit codes),
  `CLAUDE.md` (the module list names `planning`; "Cutting cards" says `unlit plan check` enforces the 300 lines and
  the 10 files), `docs/project/design.md` and `docs/project/domain.md` (the module, the proposal, the two ports),
  `docs/project/board-contract.md` (the `Plan-Key` trailer), `docs/project/engine-test-map/` (the rows of the new
  tests, see below), `docs/roadmap.html` (the milestone's state)
- Create: `docs/project/plugin-handover-unlit-plan.md`

- [ ] **Step 1: Read the code, not the spec.** Every statement is checked against the file it describes: the rule
  table against `planning/application/logic/*_rule.py`, the limits against `planning/domain/limits.py`, the output
  against `cli/commands/plan.py`, the file format against `read_proposal.py`, the trailer against `plan_key.py`.
- [ ] **Step 2: Write the pages.** Say that `check` writes nothing; that approval is on the file; that the apply
  never updates or deletes; that one apply runs at a time.
- [ ] **Step 3: The test map.** Read `tests/architecture/test_map_rows_name_real_tests.py` and
  `test_findings_name_their_closing.py` first. Add one file `planning.md` with an `## Added` table (verdict `added`)
  naming the tests of Tasks 1 to 12, if the map's layout and those meta-tests accept a file with no `am` source;
  else a section of the map's `README.md`. Never change a meta-test.
- [ ] **Step 4: Write the handover note** after reading the two skills as installed (`leave-me-alone`,
  `skills/setup-milestone/SKILL.md` and `skills/feature/SKILL.md`). It says, per skill, what stays prose, what
  `unlit plan check` now enforces (with the rule id) and what changes:
  - `setup-milestone`, "Sequence": steps 1 to 5 (the `unlit add` and `unlit block` loop) are replaced by: write
    `proposal.json` beside the plan, run `unlit plan check`, fix the findings, show the tree, and after the user
    approves run `unlit plan apply`. Step 6's `unlit check` is run by the apply; reading the tree back and step 7
    (the dry run of `unlit run`) stay.
  - `setup-milestone`, "What `blocked_by` means" and "Same-level stories run in parallel lanes": the lines that
    overlapping files are a merge-time concern and never a reason for an edge are **replaced by OVERLAP**: two
    stories with no dependency path between them may not share a file; add a story edge or merge them. The
    composition root is not exempt in this version.
  - The sizing prose stays and names the two limits `unlit` enforces. "No `and` in a title" and "name the tests
    first" stay prose: `unlit` does not check them.
  - A `docs` card lists in `files` the code files it documents, so DOCS-AFTER-CODE can hold it behind them.
  - `/feature`, step 2: the Opus agent writes the proposal and runs `unlit plan check`; the session shows the tree
    and asks before `unlit plan apply`.
  - The plugin is changed in its own repository, in a later step.
- [ ] **Step 5: Gates** (the meta-tests of `tests/architecture/` read the test map).
- [ ] **Step 6: Commit** `docs: unlit plan check, unlit plan apply, the planning module and the skills' handover`.

---

## Self-Review

- **Spec coverage:** V1 (7, 8), V2 (1, 7), V3 (2), V4 and V5 (3), V6 and V7 (4), V8 (5), V9 (6, 8), V10 (10, 11),
  V11 (9, 10, 12), V12 (11, 12), V13 (9, 11), V14 (12), V15 (13).
- **Names across tasks:** `CardDraft`, `Proposal`, `ProposalProblem`, `Finding`, `PlanMetrics`, `Verdict`,
  `BoardCard`, `PlannedCard`, `PlannedEdge`, `ApplyPlan`, `ProposalFiles`, `PlanBoard`, `CheckService`,
  `ApplyService`, `PlanningController` are each defined in one task and used under that name afterwards.
- **This plan under its own rules:** R (Tasks 2, 3) and S (Tasks 4 to 6) share no file, so OVERLAP passes without an
  edge between them. Task 13 names code files of story B, so DOCS-AFTER-CODE holds it behind B. Tasks 7 and 9 pass
  SIZE only as two cards each. By the count of SIZE (no `__init__.py`, no file under `tests/`) every card names at
  most 10 files.
- **Known risks an implementer must not work around:** the empty `application/controller.py` of the skeleton
  (Task 1); `no-duplicates` on the cycle walk and on `story_levels` (Tasks 2, 6); `no-twins` on the new card types
  (Tasks 9, 10); `pass-through` on a thin controller method (Tasks 7, 9). In each case the card stops and
  escalates; none is fixed by loosening the profile or a guard.
