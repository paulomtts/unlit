# A5 planning: the rule COVERAGE: design

Card `df7dfdfb` (milestone M10 `unlit plan` v2, story S "sharing and coverage"). It is the parent plan's Task 5 (A5),
blocked by A4 (`482db6d2`, the rules OVERLAP and DOCS-AFTER-CODE, already in this worktree). Story A (cards A1a
`71e535c0`, A1b `59e54484`) made `domain/proposal.py`, `domain/published.py` and `tests/modules/planning/builders.py`;
this card consumes them and changes none of them. Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`,
called **PV2** below. Parent plan: `docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither
file is in this checkout's tree; read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of
those files at that branch head.

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/`, `tests/modules/planning/` or
`tests/modules/planning/application/logic/`. A step has a 30-minute limit, and the whole suite with the run's temp
folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the one test file
this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_coverage_rule.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22, "Gates, all green after every task") or PP Task 5 Step 4 (PP line
304, "Gates") say to run more than that, this section wins.

## 1. Goal

**COVERAGE** (PV2 **V8**, line 51; row at PV2 line 163): every requirement id the planner listed is served by some
subtask, and no subtask claims an id the planner did not list. PV2 section 3, lines 38-39: "A proposal's subtasks name
the ids they cover (`spec_refs`) and the rule COVERAGE checks that every id is covered."

Deliverable (PP Task 5 Interfaces, PP lines 296-297): `coverage_findings(proposal: Proposal) -> list[Finding]`, rule
`"COVERAGE"`.

## 2. Inherited constraints

- PV2 line 163 (COVERAGE): "Every id in `requirements` is in some subtask's `spec_refs`; a `spec_refs` entry that is
  not in `requirements` is a finding too."
- PV2 section 6, lines 151-152: every rule is one pure function in `planning/application/logic/`, one file per rule,
  from a `Proposal` to a list of `Finding(rule, path, message)`.
- PV2 section 6, lines 152-154: `judge_proposal` (Task 7, not this card) runs STRUCTURE first and the other rules only
  when STRUCTURE reports nothing, in the order of the table, COVERAGE last. The function must still answer, without
  raising, on any proposal (PV2 `Proposal` docstring in `domain/proposal.py`: "every method answers for such a
  proposal without raising").
- PV2 section 5, lines 134-137: `spec_refs` (requirement ids) is a subtask field; "a milestone or a story carries none
  of them" (STRUCTURE reports that, PV2 line 158, not this rule).
- PV2 section 5, lines 138-140, and section 11, line 268: `requirements` lists the requirement ids of the spec,
  written by the planner. `unlit` does not parse the spec's Markdown for ids; `requirements` is exactly what the
  planner wrote.
- PV2 section 5, lines 145-147: paths look like `cards[2].files[0]`, `requirements[1]`.
- PV2 section 10, lines 246-248: every file is reached by a test of its tier; `application/logic/` is unit tier.
- PV2 section 10, lines 254-255: a function `no-twins` or `no-duplicates` reports as a copy of one in another module
  is not renamed to pass; the card stops and escalates.
- PP "Global Constraints", lines 19-40: no Pydantic in `unlit/modules/planning/`; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; no test asserts on the wall clock; temporary
  files only under `tmp_path` or the sandbox (none needed here).
- Card text: do not change `tests/modules/planning/builders.py`, a package file (`__init__.py`) or any file of story A.

## 3. Behavior

### 3.1 The file and where it lives

| New file | `uv run xarch where` answer |
|---|---|
| `unlit/modules/planning/application/logic/coverage_rule.py` | `application/logic/ in module 'planning'`: pure functions over the module's domain objects, one file per rule; may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no libraries; no clock and no I/O; unit tier, `tests/modules/planning/application/logic/test_coverage_rule.py` |

The implementer runs `uv run xarch where <path>` before creating the file and confirms that answer. It imports only
`Proposal` (and, if a helper needs it, `CardDraft`) from `planning/domain/proposal.py` and `Finding` from
`planning/domain/published.py`.

### 3.2 `coverage_findings(proposal: Proposal) -> list[Finding]`, rule `"COVERAGE"`

Terms:

- The **subtasks** are `proposal.subtasks` (cards whose level is `"subtask"`, in file order), as the sibling rules
  `overlap_rule.py` and `docs_after_code_rule.py` use them.
- The **named ids** are every entry of `spec_refs` over all subtasks.

Findings, two kinds:

1. **Uncovered id.** For each place `i` in `proposal.requirements` whose id is not a named id, one finding:
   - `rule == "COVERAGE"`;
   - `path == f"requirements[{i}]"`;
   - `message` is exactly `f'requirement "{id}" is named by no subtask in spec_refs'`.
2. **Unlisted ref.** For each subtask `c` and each place `j` in `c.spec_refs` whose entry is not in
   `proposal.requirements`, one finding:
   - `rule == "COVERAGE"`;
   - `path == f"{c.path}.spec_refs[{j}]"` (that is, `cards[<index>].spec_refs[<j>]`);
   - `message` is exactly `f'subtask "{c.key}" names "{ref}" in spec_refs, which is not in requirements'`.

Rules that follow:

- An id is covered when **at least one** subtask names it. One id named by two or more subtasks (even of different
  stories) is no finding.
- An id listed twice in `requirements` and named by no subtask gives a finding at **each** of its places. Listed twice
  and named once: no finding.
- A ref repeated on one subtask and not in `requirements` gives a finding at **each** of its places.
- Ids are compared as exact strings: no trimming, no case folding (`"v1"` does not cover `"V1"`).
- `spec_refs` on a card that is not a subtask (the milestone, a story, a card whose level is `None`) neither covers an
  id nor is reported: STRUCTURE owns that card (PV2 line 158). So an id named only by a story is reported as uncovered.
- `requirements == ()` and no subtask with `spec_refs` gives `[]`. `requirements == ()` with a subtask that names a ref
  reports that ref (kind 2). A proposal with no cards and some requirements reports every requirement (kind 1).
- Order: every uncovered-id finding first, by `i`; then every unlisted-ref finding, by subtask in file order, then `j`.
- Pure and total: it reads nothing, writes nothing, takes no port, clock or disk, and never raises on any `Proposal`
  value (duplicate keys, a second milestone, unknown parents).

The public function carries a docstring in the style of its siblings: the rule, both kinds with path and message,
the order and "It never raises". Private helpers, if any, start with `_`.

## 4. Tests

The file is **unit tier** (PV2 lines 246-248; `xarch where` in 3.1): it tests a pure function of `application/logic/`
on proposals built in memory with `tests/modules/planning/builders.py` (`milestone()`, `story(key, blocked_by)`,
`subtask(key, parent, blocked_by, spec_refs=(...))`, `proposal(*cards, requirements=(...))`). No port, no `wired_app`,
no fake, no mock, no temporary file: the function has no edge. It is not a use-case table (there is no `Result`
union), so plain test functions are used, as in `test_docs_after_code_rule.py`; no `if`/`for`/`while`/`match`/`try`
in a test body. Each test asserts the whole result with `==` on the full list of `Finding` values, so path and message
are pinned. `story(...)` takes no `spec_refs`, so a test that needs a story with refs builds it with
`dataclasses.replace(story("s"), spec_refs=("V2",))` (the builder file stays unchanged).
`proposal(...)` sets each card's `index` by its position, so with `milestone(), story("s"), subtask(...),
...` the first subtask is `cards[2]`.

File `tests/modules/planning/application/logic/test_coverage_rule.py`, the five tests the card names:

| Test | Given | Then (proves) |
|---|---|---|
| `test_every_id_named_by_a_subtask_passes` | `requirements=("V1", "V2")`; subtask `a` with `spec_refs=("V1",)`, subtask `b` (blocked by `a`) with `spec_refs=("V2",)` | `[]` (3.2, covered ids) |
| `test_an_id_no_subtask_names_is_reported_at_its_place` | `requirements=("V1", "V2", "V3")`; subtasks name only `V1` and `V3`; also a **story** with `spec_refs=("V2",)` | `[Finding("COVERAGE", "requirements[1]", 'requirement "V2" is named by no subtask in spec_refs')]`: the place is the id's index, and a story's ref covers nothing (3.2) |
| `test_a_ref_that_is_not_listed_is_reported_at_the_card` | `requirements=("V1",)`; subtask `a` (`cards[2]`) with `spec_refs=("V1",)`, subtask `b` (`cards[3]`) with `spec_refs=("V1", "V9")` | `[Finding("COVERAGE", "cards[3].spec_refs[1]", 'subtask "b" names "V9" in spec_refs, which is not in requirements')]`: card place and entry place both pinned (3.2) |
| `test_a_proposal_without_requirements_and_without_refs_passes` | `requirements=()`; a milestone, a story, a subtask with the builder's default `spec_refs=()` | `[]` (3.2) |
| `test_one_ref_on_two_cards_is_no_finding` | `requirements=("V1",)`; two subtasks in two stories both with `spec_refs=("V1",)` | `[]` (3.2: an id named by several subtasks is covered once, not reported) |

Before Step 3 (implement), the file fails on the import of the missing module. After it, the five tests pass with
`uv run pytest -q tests/modules/planning/application/logic/test_coverage_rule.py`.

## 5. Review focus for the planner

Inputs the spec implies and the five tests above do not pin by themselves. The plan folds a check of each into the
owning test above, as an extra `given`/assertion inside it (no new test name is required; the card names five) or, if
it reads more clearly, one more test function in the same file:

1. **Both kinds in one proposal, order.** An uncovered id and an unlisted ref together: the uncovered-id finding comes
   first (3.2, order).
2. **An id listed twice and named by nobody.** A finding at each place (`requirements[0]` and `requirements[2]` for
   `("V1", "V2", "V1")` with only `V2` named).
3. **Refs with no requirements at all.** `requirements=()` and a subtask naming `V1`: one unlisted-ref finding.
4. **Case.** `"v1"` in `spec_refs` with `"V1"` in `requirements`: two findings, one of each kind.
5. **An unvalidated proposal.** A card with an unknown parent and `spec_refs`: no exception; its refs are ignored.

## 6. Size

About 110 lines (PP line 290): roughly 35 lines of code and 60-80 lines of tests. If the count clearly passes 300
lines, or a step nears 30 minutes, **stop and escalate**; this card has no split point and does not take in work of
another card.

## 7. Guards and order of work

- Order: write `test_coverage_rule.py` (five tests), run it and see it fail on the import, write `coverage_rule.py`,
  run the test file, `uv run ruff check`, `uv run xarch check --strict`. One commit for the card, line:
  `planning: every requirement is covered by a subtask`.
- `dead-code` (strict): the new file is reached by its unit test. No port, no service, no wiring in `bootstrap/`:
  `judge_proposal` (Task 7) is what will call the rule.
- `no-duplicates` / `no-twins`: if a guard reports the function as a copy of one in another module and its `fix:` line
  would change another module, the profile or `tests/architecture/`: **STOP AND ESCALATE**. Never rename, pad or move
  code to pass a guard; never loosen the profile, a guard, a gate or an existing test.
- `no-comments`: no `#` comments in the new files. Docstrings state the contract of 3.2 only.

## 8. Out of scope

- Reading requirement ids out of the spec's Markdown (PV2 section 11, line 268): `requirements` is what the planner
  wrote; `spec` is not opened.
- Checking the form of an id or of `requirements` (strings, uniqueness): the reader (A1b) reads types; no rule here
  refuses a duplicate id.
- `spec_refs` on a milestone or a story as a fault: STRUCTURE (Task 2, story R).
- The other rules (STRUCTURE, FILES, SIZE of story R; OVERLAP, DOCS-AFTER-CODE of A4), the metrics (Task 6),
  `judge_proposal`, the verdict and every use case, port, service, adapter, command and contract (Tasks 7 to 12), the
  documentation (Task 13).
- Any change to `tests/modules/planning/builders.py`, a package file (`__init__.py`), a file of story A
  (`domain/proposal.py`, `domain/published.py`, `domain/errors.py`, `application/logic/read_proposal.py` and its test),
  the files of A4 (`reach.py`, `overlap_rule.py`, `docs_after_code_rule.py` and their tests), the modules `runs`,
  `runstore`, `workflow`, `kernel`, the profile, `tests/architecture/`, or the `am` recordings.
