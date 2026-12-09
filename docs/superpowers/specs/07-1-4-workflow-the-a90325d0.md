# 07.1.4 workflow: the check phases as a bundled declaration

Card `a90325d0`, subtask of story S1 (`0a652892`). Plan Task 4 of the first design's plan
(`git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`, lines 289-327). The revised
plan marks this card **stands** (`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, line 95).

## 1. What it delivers

Phase 06's three check phases, `check`, `fix` and `recheck`, are no longer Python literals in
`DeclaredWorkflowsService`. They become data: a constant `CHECK_PHASES` of three phase tables in
`unlit/modules/workflow/application/logic/bundled_workflows.py`, beside `TASK` and `INTEGRATE`. `task(max_fixes)` and
`repair(max_fixes)` are read from it. **Nothing observable changes.** Every checked workflow equals the one 06 builds
and keeps 06's digest. That is the whole proof.

Inherited constraints:

- First design, section 5, fourth paragraph (lines 171-176): `CHECK_PHASES` holds `check`, `fix`, `recheck` as phase
  tables, `recheck` with `on_fail = {phase = "fix", max_loops = 1}`. `task(max_fixes)` is the bundled `task` with the
  three before `verify`, read with `registry(checked=True)`. `recheck`'s `on_fail` is `Goto("fix", max_fixes - 1)`
  when `max_fixes > 1`, else none. `repair(max_fixes)` is `repair` of `fix` and `recheck`, capped the same way. Both
  equal 06's and keep 06's digests, and 06's tests stay as they are.
- First design, section 5, line 178: the bundled declarations are data in the package, not files.
- First design, section 12, rows b and c (lines 420-421): `CHECK_PHASES` copies the landed phases key for key, the
  digests are pinned from the landed code, and the registry uses the landed names.
- First design, section 4 (lines 150-153): bundled tables are read by `read_phase(..., bundled=True)` and held to the
  same rules as any table.
- Revised design, section 7.1 (line 245): `check`, `fix`, `recheck` come after the last work step and before `verify`.
  A later card (`compose_flow`) relies on `CHECK_PHASES` existing as data (revised design, line 331).
- Revised design, section 11, from the card's footer: **no declaration, no difference**. These digests stay as they are (`task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`,
  `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`), and so do 06's checked digests. No
  file under `unlit/modules/workflow/adapters/bundles/` changes.

## 2. Observable behavior

### 2.1 `CHECK_PHASES`

`CHECK_PHASES` is a module-level constant in `bundled_workflows.py`: a list of exactly three phase tables, in this
order. The keys come from 06's `task()` (lines 68-71) and `_fix_and_recheck` (lines 127-143) in
`declared_workflows_service.py`:

| # | Table |
|---|---|
| 0 | `{"name": "check", "step": "run_check", "when": "check_is_clean", "skip_to": "verify"}` |
| 1 | `{"name": "fix", "role": "fixer", "inputs": ["branch", "base_branch", "findings", "checks", "protected", "verification", "feedback"], "result": "fix", "gates": ["protected_untouched", "fix_committed"], "retry": {"max_attempts": 2, "on": ["schema_invalid"]}, "timeout_minutes": 30}` |
| 2 | `{"name": "recheck", "step": "run_check", "gates": ["no_findings"], "on_fail": {"phase": "fix", "max_loops": 1}}` |

- The order of the inputs, the gates and `retry.on` is part of the contract. They decide equality and the digest.
- No table has `fixed`. No table names a word outside `registry(checked=True)`. All three read with no problem
  through `read_phase(table, registry, key=..., bundled=True)` over a registry that holds the checked words.
- `timeout_minutes = 30` becomes `agent_timeout(30)`, the value 06 sets.
- The constant has a contract docstring in the style of `TASK` and `INTEGRATE`: three tables, `check`, `fix`,
  `recheck`, naming words of the checked registry only. The module docstring (lines 1-2) also mentions the check
  phases.
- Reading `CHECK_PHASES` must never change it, and must never change `TASK`.

### 2.2 `task(max_fixes)`

- `task()` and `task(None)` are unchanged: `read_bundled(TASK, self.registry()).workflow`, over the unchecked
  registry.
- For `max_fixes = n >= 1`, the workflow is named `task`. Its phases are the bundled `task` phases, with the three
  phases read from `CHECK_PHASES` over `self.registry(checked=True)` placed directly before `verify`. That gives
  seventeen phases: `… review, check, fix, recheck, verify, mark_done`.
- `recheck.on_fail` is `Goto("fix", n - 1)` when `n > 1`, else `None`. This applies for `n == 1` as well, even though
  the table says `max_loops = 1`: the cap overrides the table.
- `task(n) == 06's task(n)`, and `task(n).digest()` is 06's digest.

### 2.3 `repair(max_fixes)`

- `repair(n)` is `Workflow("repair", (fix, recheck))`, the last two phases of `CHECK_PHASES`, read over
  `registry(checked=True)`.
- `recheck` is capped as in 2.2. `repair(n).phases == (task(n).phase("fix"), task(n).phase("recheck"))`.

### 2.4 Values outside the domain

The cap rule is copied exactly from 06: `n > 1` loops, anything else does not. For `n <= 0`, `repair(n)` and `task(n)`
give `recheck` no loop, as 06 does today. This card adds no refusal. Whether 0 is valid belongs to `runs` and
`profile`, which already decide it.

### 2.5 Error path

`CHECK_PHASES` is part of the package. If a table had a problem, that would be a defect of the package, and reading
it raises `WorkflowDeclarationError` with every problem (the `read_bundled` contract, first design section 5,
line 163). The service never builds a checked workflow without one of the three phases. The unit test in 3.2 is what
proves the constant has no problem.

### 2.6 Service internals that go away

The `check` `Step` literal (service lines 68-71) and `_fix_and_recheck` (lines 127-143) are deleted. So are the
imports that become unused: `Step`, `Retry`, `agent_timeout` and `FixResult` if the registry no longer needs it there.
Keep `LAUNCHER_TIMEOUT`, `check_is_clean`, `no_findings_gate` and anything else still in use, as ruff decides.
`Goto` stays for the cap. Replacing `on_fail` on the frozen `Step` uses `dataclasses.replace`.

How the three are read (through `read_bundled` over a `{name, phases}` document, or through `read_phase` directly) is
the planner's choice. Either way, every problem must raise `WorkflowDeclarationError`, nothing may be mutated, and the
result must equal 06's workflow. `read_bundled` is preferred because it already raises.

## 3. Tests

Set `export TMPDIR=/home/mtts/.cache/ur-tmp` before every run.

### 3.1 The pin, first, on the untouched code (integration tier)

In `tests/modules/workflow/application/services/test_checked_declared.py`, add one test and edit nothing else:

```python
def test_the_checked_digests_are_pinned():
    service = BUILT.service
    assert service.task(1).digest() == "25bc765ebe08eb61301acc101955ed2de022782946f2e59827a2f2b94817ddea"
    assert service.task(2).digest() == "9beadbbbf271478044d3861d26b96d05b4caac3d4f8bbeadefa03d1568975020"
    assert service.repair(1).digest() == "1bb811e1e8070097bd30978496a4d026c588ffe2ccba0bc3cc097a1f31e9d380"
    assert service.repair(2).digest() == "90202a225c0c83f1e1ab09e7d32b3af707fff7297f04d2b548f2f2146343e2be"
```

(`BUILT` is the module's existing `declared()` result. If the file names it otherwise, use the landed name.)

Integration tier: it drives the service through the fakes in `tests/fakes/` (via `declared()`), where the
service tests live. It must **pass before any source change**. The literals were printed from the landed code with:

```
uv run python -c "from tests.modules.workflow.application.services.declared_workflows import declared; s = declared().service; print(s.task(1).digest(), s.task(2).digest(), s.repair(1).digest(), s.repair(2).digest())"
```

The first plan's one-liner imports `declared` from `tests.modules.workflow.application.helpers`, which re-exports the
one defined in `tests/modules/workflow/application/services/declared_workflows.py`; both forms work.
`task(1)` and `task(2)` are also pinned in
`test_declared_workflows_service.py:308-319`, with the same values. The repair digests were not pinned anywhere until
now.

### 3.2 `test_the_check_phases_are_check_fix_recheck` (unit tier)

In `tests/modules/workflow/application/logic/test_bundled_workflows.py`. Unit tier: `CHECK_PHASES` is pure data in
`application/logic/`, and `xarch where` names this file as its unit test. Over a **separate** checked stand-in
registry (the existing `REGISTRY` plus `run_check`, the gates `no_findings`, `protected_untouched`, `fix_committed`,
the predicate `check_is_clean` and the result `fix` → `FixResult`; every callable raises if called), it asserts:

- the names of `CHECK_PHASES`, in order, are `("check", "fix", "recheck")`;
- each table reads with no problem (`read_phase(..., bundled=True)` returns a phase and `()`), or reading
  `{"name": "check", "phases": CHECK_PHASES}` through `read_bundled` gives those three names;
- `recheck`'s `on_fail` reads as `Goto("fix", 1)`;
- `CHECK_PHASES` and `TASK` are deep-equal to copies taken before the read (the file already imports `copy`).

The existing `REGISTRY` stays unedited, because existing expected messages are derived from it. The test fails first
on the `ImportError` of `CHECK_PHASES`.

### 3.3 Guards that stay green unedited (integration tier, existing)

- `tests/modules/workflow/application/services/test_checked_declared.py`: all of 06's tests (the three phases between
  `review` and `verify`, the skip to `verify`, the fixer and its two gates, the loop below the cap, a cap of one with
  no loop, `check` passing, the missing fixer bundle, `repair` being fix then recheck, the distinct digests).
- `test_declared_workflows_service.py`, including the `task(1)`/`task(2)` pins and the unchecked `task`/`integrate`
  digests; `test_task_declared.py`; `tests/modules/workflow/application/test_describe_workflows.py`.
- No existing test turns red. A red test means a transcription error; stop and read it, never edit it.

### 3.4 Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Out of scope

- **Edits**: a repository's `remove`/`add` and flows (cards 07.1.5 onward, and 07.1.9/07.1.10 of the revised plan).
- `compose_flow` placing the check phases (revised design section 7.1, a later card).
- Anything outside `unlit/modules/workflow/`: `runs`, `profile`, `cli`, `bootstrap/`, the walk.
- Changing `registry(checked)`, `describe`, `check`, `integrate()`, `TASK`, `INTEGRATE`, `read_phase` or
  `read_bundled`.
- Validating `max_fixes`, and Integrate's post-merge check as declared phases (first design, section 13, question 4).
- `tests/scenario/`, `adapters/bundles/`, `/home/mtts/Code/agent-manager-pin`.

## 5. Plan handoff

One task, because the pin, the constant and the rebuild do not make sense apart. In order:

1. Pin (3.1), see it pass.
2. Failing unit test (3.2), see it fail on the import.
3. Write `CHECK_PHASES`, then rebuild `task(n)` and `repair(n)` on it and delete 06's literals and the unused imports.
4. Run `uv run pytest tests/modules/workflow -q`; all pass, the pin included.
5. Run the three gates.
6. Commit: `workflow: the check phases as a bundled declaration`. Hand commits carry the `Plan-Hash` trailer.

Review focus:

1. A transcription slip in a table: the order of the inputs or gates, `retry.on`, or the timeout. The four-digest pin
   catches it.
2. `n == 1` keeping the table's `Goto("fix", 1)` instead of `None`. Pinned by `repair(1)`/`task(1)` and 06's
   cap-of-one tests.
3. Mutating `TASK`'s phase list or `CHECK_PHASES` while splicing. Caught by the deep-equal check in 3.2.
4. Reading the checked tables over the unchecked registry, which would raise on `run_check`. Covered by every 06 test.
5. `task(None)` picking up the checked registry or the three phases. Covered by the unchecked `task` digest pin in
   `test_declared_workflows_service.py`.
