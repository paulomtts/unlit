STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

<!-- The spec, prepended verbatim; the plan starts at the next level-1 heading. -->

# B1a planning: the verdict on a proposal — spec

Card `4622f8ca`, milestone M10 (`unlit plan`, version 2), plan Task 7 part a. Parent design:
`docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` on branch `docs/unlit-plan-v2-spec` (cited as *design*,
by line). Parent plan: `docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` on the same branch (cited as *plan*, by
line).

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder (`tests/`, `tests/modules`, `tests/modules/planning`, ...). A step has a 30-minute limit and the whole
suite, with the run's temp folder on disk, does not fit in it; steps of two earlier milestones were killed for this.
Run only the test file this card names
(`uv run pytest -q tests/modules/planning/application/logic/test_judge_proposal.py`), plus `uv run ruff check` and
`uv run xarch check --strict`. The run's own verify step runs the full gate after review. A reviewer does not run the
suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where the plan's "Global Constraints" (or any methodology text) says to run the gates after every task, this section
wins.

## 1. Intent

One pure function, `judge_proposal(proposal) -> Verdict`, runs every rule of the design's section 6 and the metrics of
section 7 over a `Proposal` that has already been read, in the fixed order the design sets, and returns everything it
found as one frozen value. It is the single place that decides the order of the rules and the "STRUCTURE first, then
stop" behavior; the `check` use case (part b, card B1b) and the apply (Tasks 9 and 10) call it and never call a rule
one by one.

The card covers the deliverable of V1 that does not need a file or a port: "judges the file and prints every finding
with its rule id, the path of the field at fault and a message, and the metrics" (*design* l. 41-43), the judging half.
V2 (*design* l. 44-45, strict reading) is already delivered by `read_proposal` (Task 1); this card only takes its
output, a `Proposal`.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| STRUCTURE runs first; when it reports, nothing else runs and there are no metrics | *design* l. 151-154 (section 6, paragraph before the table) |
| Otherwise the other rules run in the order of the table: FILES, SIZE, OVERLAP, DOCS-AFTER-CODE, COVERAGE; then the metrics are computed | *design* l. 153-154 and the table l. 156-163 |
| Every rule is a pure function from a `Proposal` to a list of `Finding(rule, path, message)` | *design* l. 151-152 |
| The metrics are pure functions over a proposal STRUCTURE accepted: critical path and lanes, in cards | *design* l. 186-197 (section 7) |
| `Verdict(findings: tuple[Finding, ...], metrics: PlanMetrics \| None)`, frozen | *plan* l. 351-354 (Task 7, part a, Interfaces) |
| Files: `domain/verdict.py`, `application/logic/judge_proposal.py`; test `tests/modules/planning/application/logic/test_judge_proposal.py` | *plan* l. 347-350 |
| No port; both files reached by the unit test | *plan* l. 356 |
| Commit line `planning: the verdict on a proposal` | *plan* l. 362 |
| Pydantic is not imported in `unlit/modules/planning/`; frozen dataclasses and pure functions | *plan* l. 37; card |
| No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only | *plan* l. 28; `CLAUDE.md` |
| The limits live once in `planning/domain/limits.py` (`MAX_LINES = 300`, `MAX_FILES = 10`) and are named everywhere else | *plan* l. 39-40 |
| Before creating a file run `uv run xarch where <path>`; fix what `xarch check` reports by its `fix:` line; escalate when a fix would leave the card or loosen a guard | *plan* l. 24-27 |
| At most about 300 changed lines; this card is about 80 | *plan* l. 342-343; card |
| No change to the modules `runs`, `runstore`, `workflow`; recordings and the `am` pin are never edited | card; `CLAUDE.md` |

## 3. Behavior

### B1. The type `Verdict` (`unlit/modules/planning/domain/verdict.py`)

- A frozen dataclass with exactly two fields, in this order: `findings: tuple[Finding, ...]` and
  `metrics: PlanMetrics | None`. `Finding` and `PlanMetrics` are the existing types of
  `unlit/modules/planning/domain/published.py`; they are imported, not redefined.
- Equality and hashing are those of a frozen dataclass (two verdicts with equal fields are equal).
- Its docstring states the contract: `findings` is every finding in rule order; `metrics` is `None` exactly when a
  STRUCTURE finding is present.

### B2. The function `judge_proposal` (`unlit/modules/planning/application/logic/judge_proposal.py`)

`judge_proposal(proposal: Proposal) -> Verdict`. For any `Proposal`:

1. It calls `structure_findings(proposal)`. When that list is not empty, the result is
   `Verdict(findings=tuple(those findings), metrics=None)`; no other rule and no metric is computed (the other rules
   and the metrics assume the tree STRUCTURE proves, *design* l. 152-153, 188).
2. Otherwise `findings` is the concatenation, in this order and each rule's list kept in its own order, of
   `files_findings`, `size_findings`, `overlap_findings`, `docs_after_code_findings`, `coverage_findings`; and
   `metrics` is `PlanMetrics(critical_path=critical_path(proposal), lanes=lanes(proposal))`.
3. The metrics are present whenever STRUCTURE is clean, **also when other rules report** (part b's
   `Invalid(findings, metrics: PlanMetrics | None)` carries them, *plan* l. 382-383; the `invalid` row of part b (l. 409)
   expects "one `SIZE` finding and the metrics").
4. It is pure: it reads no file, no clock, no board; it does not modify `proposal`; called twice on one proposal it
   returns equal verdicts. It raises nothing that the rules and metrics do not raise (each of them documents "it never
   raises").
5. It does not filter, deduplicate or re-sort findings: a rule's findings appear exactly as the rule returned them.

Error paths: there are none of its own. A proposal that is "wrong" is expressed as findings, never as an exception;
the STRUCTURE short-circuit is the only branch.

### B3. Where the inputs come from (existing, unchanged)

| Name | Location |
|---|---|
| `structure_findings` | `unlit/modules/planning/application/logic/structure_rule.py` |
| `files_findings` | `.../logic/files_rule.py` |
| `size_findings` | `.../logic/size_rule.py` |
| `overlap_findings` | `.../logic/overlap_rule.py` |
| `docs_after_code_findings` | `.../logic/docs_after_code_rule.py` |
| `coverage_findings` | `.../logic/coverage_rule.py` |
| `critical_path` | `.../logic/critical_path.py` |
| `lanes` | `.../logic/story_lanes.py` |
| `Finding`, `PlanMetrics` | `unlit/modules/planning/domain/published.py` |
| `Proposal` | `unlit/modules/planning/domain/proposal.py` |

None of these files is modified by this card.

## 4. Tests (all unit tier)

All in `tests/modules/planning/application/logic/test_judge_proposal.py`. **Tier: unit**, because
`judge_proposal` and `Verdict` are pure (`application/logic/` and `domain/` are the unit tier by `xarch where`,
*plan* l. 78-80) and need no wiring, no port, no edge. They are plain test functions in the style of the sibling rule
tests (`test_overlap_rule.py`, `test_critical_path.py`): `given = proposal(...)`, one `assert`. They build proposals
with `tests/modules/planning/builders.py` (`milestone`, `story`, `subtask`, `proposal`). The Given/When/Then table rule
is for use-case tests of a `Result` union (*plan* l. 34-36); this card has no use case and no `Result`.

1. `test_a_clean_proposal_has_no_finding_and_has_metrics`
   Given a proposal every rule accepts (for example `milestone()`, `story("s")`, `subtask("s1", "s",
   spec_refs=("V1",))` with `requirements=("V1",)`), the verdict equals
   `Verdict(findings=(), metrics=PlanMetrics(critical_path=("s1",), lanes=("s",)))`. The expected metrics are
   written as literals, not computed by calling `critical_path`/`lanes` in the test.
2. `test_a_structure_finding_stops_every_other_rule`
   Given a proposal with a STRUCTURE breach (two stories blocked by each other: a cycle) **and** a subtask of
   `est_lines=400` (which SIZE would report), the verdict's `metrics is None` and every finding's `rule` is
   `"STRUCTURE"` (and there is at least one). Asserted as one comparison, for example
   `({f.rule for f in verdict.findings}, verdict.metrics) == ({"STRUCTURE"}, None)`. This pins both halves of the
   short-circuit: no SIZE finding and no metrics.
3. `test_findings_come_in_rule_order`
   Given a STRUCTURE-clean proposal that breaks each of the five other rules exactly once, the list
   `[f.rule for f in verdict.findings]` equals `["FILES", "SIZE", "OVERLAP", "DOCS-AFTER-CODE", "COVERAGE"]`, and
   `verdict.metrics is not None`. The cards must be placed so the file order of the cards at fault does **not** match
   the rule order (for example the COVERAGE and DOCS-AFTER-CODE culprits early in the file, the FILES culprit last),
   so the test fails if `judge_proposal` sorts by path or card instead of by rule.
   Each input must trip exactly one rule. A working shape (the planner checks it against the sibling rule tests):
   - COVERAGE: `requirements=("V9",)` and no subtask names `V9`; no subtask has a `spec_refs` entry.
   - DOCS-AFTER-CODE: one story whose chain is a `kind="docs"` subtask naming `("docs/d.md", "unlit/d.py")`, then a
     code subtask blocked by it naming `("unlit/d.py",)` (both in one story, so no OVERLAP).
   - OVERLAP: two stories with no `blocked_by` path, each with one subtask naming `unlit/shared.py`.
   - SIZE: a subtask with `est_lines=400` and its own single file.
   - FILES: a subtask naming the same entry twice, for example `("unlit/f.py", "unlit/f.py")`, in a story of its own.
   - Every story is otherwise unrelated and every other file name is unique to its card, so no second OVERLAP or
     FILES finding appears; every story has one chain of subtasks, so STRUCTURE is clean.

No test asserts on the wall clock, writes a file, or uses a fake or mock.

Expected failure before implementation: the three tests fail on the import of
`unlit.modules.planning.application.logic.judge_proposal` (module not found).

## 5. `xarch` answers and guard risk

- `uv run xarch where unlit/modules/planning/domain/verdict.py`: `domain/ in module 'planning'`, unit tier, test file
  named `tests/modules/planning/domain/test_verdict.py`.
- `uv run xarch where unlit/modules/planning/application/logic/judge_proposal.py`: `application/logic/`, unit tier,
  `tests/modules/planning/application/logic/test_judge_proposal.py`.
- `uv run xarch where tests/modules/planning/application/logic/test_judge_proposal.py`: unit tier.

The plan states `verdict.py` is reached by `test_judge_proposal.py` (*plan* l. 356). If `xarch check --strict` reports
`verdict.py` as untested or weakly tested and its `fix:` line asks for `tests/modules/planning/domain/test_verdict.py`,
that file is outside this card's list: **stop and escalate** with that finding; do not pad, move or rename code to pass
the guard.

## 6. Out of scope

- Reading a file, the port `ProposalFiles`, its adapter, `CheckService`, the controller, `contract/` (commands,
  results, `CheckProposalResult`), `domain/errors.py` (`ProposalUnreadable`, `ProposalRejected`), and the wiring in
  `unlit/bootstrap/`: card B1b (plan Task 7, part b, *plan* l. 364-416).
- The CLI command `unlit plan check`, its exit codes and its printed JSON (`critical_cards`, `lane_count`): Task 8
  (*plan* l. 418).
- The apply and its dry run: Tasks 9 to 11. The round trip with `unlit check`: Task 12. Docs: Task 13.
- Any change to the rules, the metrics, `read_proposal`, `published.py`, `limits.py` or `builders.py`.
- Any change to the modules `runs`, `runstore`, `workflow`, `kernel`, the profile `architecture/unlit/unlit.yaml`, or
  `tests/architecture/`.

## 7. Done when

- The two source files and the one test file exist as above; about 80 changed lines in all.
- `uv run pytest -q tests/modules/planning/application/logic/test_judge_proposal.py`, `uv run ruff check` and
  `uv run xarch check --strict` are green (and nothing broader is run in implement or review, section 0).
- One commit, `planning: the verdict on a proposal`, with the session's attribution trailer.

---

# B1a planning: the verdict on a proposal Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the frozen value `Verdict` and the pure function `judge_proposal(proposal) -> Verdict`, which runs STRUCTURE first (and stops there when it reports), otherwise the five other rules in table order and the two metrics.

**Architecture:** `Verdict` is a frozen dataclass in `unlit/modules/planning/domain/verdict.py` built from the existing `Finding` and `PlanMetrics` of `domain/published.py`. `judge_proposal` lives in `unlit/modules/planning/application/logic/judge_proposal.py` and only calls the existing rule and metric functions; it adds no rule of its own. One unit-tier test file reaches both source files.

**Tech Stack:** Python 3.13, frozen `dataclasses`, pytest, ruff, xarch (architecture guard).

**Spec:** `docs/superpowers/specs/b1a-planning-the-4622f8ca.md` (prepended in full above this plan).

## Global Constraints

- STEP LIMIT (spec section 0): never run `uv run pytest -q -n 4` or any whole folder. Run only `uv run pytest -q tests/modules/planning/application/logic/test_judge_proposal.py`, `uv run ruff check`, `uv run xarch check --strict`. This wins over any "run the gates" text.
- Pydantic is not imported in `unlit/modules/planning/`; frozen dataclasses and pure functions.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- The limits live once in `unlit/modules/planning/domain/limits.py` (`MAX_LINES = 300`, `MAX_FILES = 10`) and are named everywhere else, tests included.
- Before creating a file run `uv run xarch where <path>`; fix what `xarch check` reports by its `fix:` line; escalate when a fix would leave the card or loosen a guard.
- At most about 300 changed lines (this plan is about 140).
- Do not modify: any rule or metric file, `read_proposal.py`, `reach.py`, `published.py`, `proposal.py`, `limits.py`, `tests/modules/planning/builders.py`, the modules `runs`, `runstore`, `workflow`, `kernel`, the profile, `tests/architecture/`, `tests/recordings/`.
- Tests write no files, use no fake or mock, and never assert on the wall clock.
- Commit line: `planning: the verdict on a proposal`, with the session's attribution trailer.

## Review Focus

1. A proposal with no cards at all (or no milestone): STRUCTURE's single `cards` finding is the whole verdict and metrics are `None`; nothing crashes. Pinned by `test_an_empty_proposal_is_one_structure_finding`.
2. A STRUCTURE-clean proposal where only one other rule reports: the metrics are still present and exact (part b's `invalid` row relies on it). Pinned by `test_metrics_are_present_when_another_rule_reports`.
3. One rule returning several findings, two of them on the same card: all are kept, in the rule's own order, none dropped or re-sorted. Pinned by `test_a_rule_s_findings_keep_their_own_order`.
4. Judging the same proposal twice: equal verdicts, the proposal unchanged. Pinned by `test_judging_twice_gives_equal_verdicts`.
5. `Verdict` used as a value (dict key, set member, compared): equal fields give equal verdicts with equal hashes, and a field cannot be reassigned. Pinned by `test_a_verdict_is_a_frozen_value`.

---

## File Structure

- Create `unlit/modules/planning/domain/verdict.py`: the frozen value `Verdict(findings, metrics)`. Nothing else.
- Create `unlit/modules/planning/application/logic/judge_proposal.py`: `judge_proposal`, the single place that orders the rules and short-circuits on STRUCTURE.
- Create `tests/modules/planning/application/logic/test_judge_proposal.py`: unit tests for both.

All inputs are existing and unchanged:

| Name | Import from |
|---|---|
| `structure_findings` | `unlit.modules.planning.application.logic.structure_rule` |
| `files_findings` | `unlit.modules.planning.application.logic.files_rule` |
| `size_findings` | `unlit.modules.planning.application.logic.size_rule` |
| `overlap_findings` | `unlit.modules.planning.application.logic.overlap_rule` |
| `docs_after_code_findings` | `unlit.modules.planning.application.logic.docs_after_code_rule` |
| `coverage_findings` | `unlit.modules.planning.application.logic.coverage_rule` |
| `critical_path` | `unlit.modules.planning.application.logic.critical_path` |
| `lanes` | `unlit.modules.planning.application.logic.story_lanes` |
| `Finding`, `PlanMetrics` | `unlit.modules.planning.domain.published` |
| `Proposal` | `unlit.modules.planning.domain.proposal` |
| `milestone`, `story`, `subtask`, `proposal` | `tests.modules.planning.builders` |

Builder facts the tests rely on (from `tests/modules/planning/builders.py`): `proposal(*cards, requirements=())` sets each card's `index` to its place in the argument list (milestone is `cards[0]`); `subtask(key, parent, blocked_by=(), **changes)` defaults to `files=(f"unlit/{key}.py",)`, `est_lines=100`, `kind="behavior"`, `spec_refs=()`.

The expected findings below were checked by running the real rules on these exact proposals before this plan was written.

---

### Task 1: `Verdict` and `judge_proposal`

This is one task: `Verdict` has no behavior of its own and no test file of its own (spec section 5 says `verdict.py` is reached by `test_judge_proposal.py`), so a reviewer could not approve one without the other.

**Files:**
- Create: `unlit/modules/planning/domain/verdict.py`
- Create: `unlit/modules/planning/application/logic/judge_proposal.py`
- Test: `tests/modules/planning/application/logic/test_judge_proposal.py`

**Interfaces:**
- Consumes: the functions and types in the table above, unchanged. Each rule is `(Proposal) -> list[Finding]`; `critical_path(Proposal) -> tuple[str, ...]`; `lanes(Proposal) -> tuple[str, ...]`; `PlanMetrics(critical_path: tuple[str, ...], lanes: tuple[str, ...])`; `Finding(rule: str, path: str, message: str)`.
- Produces (used by card B1b and Tasks 9 and 10):
  - `unlit.modules.planning.domain.verdict.Verdict`: `@dataclass(frozen=True)` with fields `findings: tuple[Finding, ...]` then `metrics: PlanMetrics | None`.
  - `unlit.modules.planning.application.logic.judge_proposal.judge_proposal(proposal: Proposal) -> Verdict`.

- [ ] **Step 1: Ask xarch where the three files go**

Run:
```bash
uv run xarch where unlit/modules/planning/domain/verdict.py
uv run xarch where unlit/modules/planning/application/logic/judge_proposal.py
uv run xarch where tests/modules/planning/application/logic/test_judge_proposal.py
```
Expected: `domain/ in module 'planning'` (unit tier); `application/logic/ in module 'planning'` (unit tier, tested by `tests/modules/planning/application/logic/test_judge_proposal.py`); the test path is unit tier. `domain/` may import its own module's `domain/`; `application/logic/` may import its own module's `application/logic/` and `domain/`, and no outside library.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/planning/application/logic/test_judge_proposal.py` with exactly this content:

```python
import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.judge_proposal import judge_proposal
from unlit.modules.planning.domain.limits import MAX_FILES, MAX_LINES
from unlit.modules.planning.domain.published import Finding, PlanMetrics
from unlit.modules.planning.domain.verdict import Verdict

_TOO_MANY_LINES = f"est_lines is {MAX_LINES + 1}; at most {MAX_LINES}"
_TOO_MANY_FILES = f"names {MAX_FILES + 1} counted files; at most {MAX_FILES}, not counting __init__.py and tests/"


def _clean():
    return proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)), requirements=("V1",))


def test_a_clean_proposal_has_no_finding_and_has_metrics():
    given = _clean()

    assert judge_proposal(given) == Verdict(findings=(), metrics=PlanMetrics(critical_path=("s1",), lanes=("s",)))


def test_a_structure_finding_stops_every_other_rule():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)),
                     subtask("a1", "a", est_lines=MAX_LINES + 1), subtask("b1", "b"))

    verdict = judge_proposal(given)

    assert ({finding.rule for finding in verdict.findings}, verdict.metrics) == ({"STRUCTURE"}, None)


def test_an_empty_proposal_is_one_structure_finding():
    given = proposal()

    assert judge_proposal(given) == Verdict(
        findings=(Finding("STRUCTURE", "cards", "no card has parent null; a proposal has exactly one milestone"),),
        metrics=None)


def test_findings_come_in_rule_order():
    given = proposal(
        milestone(),
        story("d"),
        subtask("d1", "d", kind="docs", files=("docs/d.md", "unlit/d.py")),
        subtask("d2", "d", blocked_by=("d1",), files=("unlit/d.py",)),
        story("z"), subtask("z1", "z", est_lines=MAX_LINES + 1),
        story("o1"), subtask("o1a", "o1", files=("unlit/shared.py",)),
        story("o2"), subtask("o2a", "o2", files=("unlit/shared.py",)),
        story("f"), subtask("f1", "f", files=("unlit/f.py", "unlit/f.py")),
        requirements=("V9",),
    )

    verdict = judge_proposal(given)

    assert ([finding.rule for finding in verdict.findings], verdict.metrics is not None) == (
        ["FILES", "SIZE", "OVERLAP", "DOCS-AFTER-CODE", "COVERAGE"], True)


def test_metrics_are_present_when_another_rule_reports():
    given = proposal(milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1),
                     subtask("a2", "a", blocked_by=("a1",)))

    assert judge_proposal(given) == Verdict(
        findings=(Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES),),
        metrics=PlanMetrics(critical_path=("a1", "a2"), lanes=("a",)))


def test_a_rule_s_findings_keep_their_own_order():
    many = tuple(f"unlit/app_{place}.py" for place in range(MAX_FILES + 1))
    given = proposal(milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1, files=many),
                     story("b"), subtask("b1", "b", est_lines=MAX_LINES + 1))

    assert judge_proposal(given).findings == (
        Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES),
        Finding("SIZE", "cards[2].files", _TOO_MANY_FILES),
        Finding("SIZE", "cards[4].est_lines", _TOO_MANY_LINES),
    )


def test_judging_twice_gives_equal_verdicts():
    given = proposal(milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1))

    assert (judge_proposal(given), given) == (judge_proposal(given), proposal(
        milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1)))


def test_a_verdict_is_a_frozen_value():
    given = judge_proposal(_clean())

    with pytest.raises(dataclasses.FrozenInstanceError):
        given.metrics = None  # type: ignore[misc]
    assert (given, hash(given)) == (judge_proposal(_clean()), hash(judge_proposal(_clean())))
```

Why each input trips exactly one rule in `test_findings_come_in_rule_order` (checked by running the rules): DOCS-AFTER-CODE at `cards[2].files[1]` (docs `d1` names `unlit/d.py`, which `d2` names later in the same chain); SIZE at `cards[5].est_lines`; OVERLAP at `cards[9].files[0]` (stories `o1` and `o2` share `unlit/shared.py` with no `blocked_by` path); FILES at `cards[11].files[1]` (repeat); COVERAGE at `requirements[0]` (`V9` named by no subtask). File order of the culprits is DOCS, SIZE, OVERLAP, FILES; string order of the paths is FILES, DOCS, SIZE, OVERLAP, COVERAGE; neither equals the rule order, so sorting by card or by path fails the test. STRUCTURE is clean: one milestone, every story has one chain.

`test_a_structure_finding_stops_every_other_rule`: STRUCTURE reports `cards[1].blocked_by` "cycle: a -> b -> a"; SIZE alone would report `cards[3].est_lines`, and the metrics alone would be `("a1", "b1")` / `("a", "b")`, so both halves of the short-circuit are pinned.

If ruff reports the `# type: ignore[misc]` directive as unused or unneeded, delete only that directive (it is a tool directive, not a comment; the line stays).

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_judge_proposal.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.judge_proposal'`.

- [ ] **Step 4: Write `Verdict`**

Create `unlit/modules/planning/domain/verdict.py` with exactly this content:

```python
from dataclasses import dataclass

from unlit.modules.planning.domain.published import Finding, PlanMetrics


@dataclass(frozen=True)
class Verdict:
    """The judgement of one proposal: `findings` is every finding, in rule order and each rule's findings in that
    rule's own order; `metrics` is `None` exactly when a STRUCTURE finding is present, and the proposal's metrics
    otherwise."""

    findings: tuple[Finding, ...]
    metrics: PlanMetrics | None
```

- [ ] **Step 5: Write `judge_proposal`**

Create `unlit/modules/planning/application/logic/judge_proposal.py` with exactly this content:

```python
from unlit.modules.planning.application.logic.coverage_rule import coverage_findings
from unlit.modules.planning.application.logic.critical_path import critical_path
from unlit.modules.planning.application.logic.docs_after_code_rule import docs_after_code_findings
from unlit.modules.planning.application.logic.files_rule import files_findings
from unlit.modules.planning.application.logic.overlap_rule import overlap_findings
from unlit.modules.planning.application.logic.size_rule import size_findings
from unlit.modules.planning.application.logic.story_lanes import lanes
from unlit.modules.planning.application.logic.structure_rule import structure_findings
from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import PlanMetrics
from unlit.modules.planning.domain.verdict import Verdict

_AFTER_STRUCTURE = (files_findings, size_findings, overlap_findings, docs_after_code_findings, coverage_findings)


def judge_proposal(proposal: Proposal) -> Verdict:
    """Every finding of the rules over `proposal`, and its metrics when its shape is accepted.

    When STRUCTURE reports, the verdict is its findings and `metrics` is `None`; no other rule runs. Otherwise the
    findings are those of FILES, SIZE, OVERLAP, DOCS-AFTER-CODE and COVERAGE in that order, each rule's as it returned
    them, and `metrics` holds the critical path and the lanes, also when a rule reports. It reads nothing, does not
    change `proposal`, gives equal verdicts for one proposal and raises nothing for any `Proposal`.
    """
    structure = structure_findings(proposal)
    if structure:
        return Verdict(findings=tuple(structure), metrics=None)
    findings = tuple(finding for rule in _AFTER_STRUCTURE for finding in rule(proposal))
    return Verdict(findings=findings, metrics=PlanMetrics(critical_path=critical_path(proposal), lanes=lanes(proposal)))
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_judge_proposal.py`
Expected: `8 passed`.

- [ ] **Step 7: Run ruff and xarch**

Run:
```bash
uv run ruff check
uv run xarch check --strict
```
Expected: both clean. If `xarch check --strict` reports `unlit/modules/planning/domain/verdict.py` as untested or weakly tested and its `fix:` line asks for `tests/modules/planning/domain/test_verdict.py`, **stop and escalate** with that finding (spec section 5); do not pad, move or rename code. For any other violation, fix the code by its `fix:` line. Do not run the whole suite or any folder (STEP LIMIT).

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/planning/domain/verdict.py unlit/modules/planning/application/logic/judge_proposal.py tests/modules/planning/application/logic/test_judge_proposal.py
git commit -m "planning: the verdict on a proposal" -m "Co-Authored-By: Claude <noreply@anthropic.com>"
```
Use the attribution trailer the session gives you if it differs; keep any `Plan-Hash` trailer the run requires on card branches.

---

## Self-review (done by the planner)

- Spec coverage: B1 (`Verdict`, two fields in order, frozen equality/hash, docstring contract) → Step 4 and `test_a_verdict_is_a_frozen_value`. B2.1 (STRUCTURE short-circuit) → Step 5, `test_a_structure_finding_stops_every_other_rule`, `test_an_empty_proposal_is_one_structure_finding`. B2.2 (rule order, metrics) → `test_findings_come_in_rule_order`, `test_a_clean_proposal_has_no_finding_and_has_metrics`. B2.3 (metrics also when other rules report) → `test_metrics_are_present_when_another_rule_reports`. B2.4 (pure, twice equal) → `test_judging_twice_gives_equal_verdicts`. B2.5 (no filter/dedupe/re-sort) → `test_a_rule_s_findings_keep_their_own_order`. Section 4 tests 1-3 → present with the names the spec gives. Section 5 escalation → Step 7. Section 7 (one commit, the named checks only) → Steps 6-8.
- Deviation from the spec's example values: the spec writes `est_lines=400`; the plan writes `MAX_LINES + 1` because the limits are named everywhere else (Global Constraints). Both trip SIZE identically.
- Placeholder scan: none. Type consistency: `Verdict(findings=..., metrics=...)`, `judge_proposal(proposal)` and `PlanMetrics(critical_path=..., lanes=...)` are spelled the same in every step.
<!-- task-pipeline: validated -->
