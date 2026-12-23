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
