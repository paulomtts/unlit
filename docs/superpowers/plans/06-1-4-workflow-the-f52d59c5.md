# 06.1.4 workflow: the fixer role and its inputs

Card `f52d59c5`, story S1 (`4dbd9e76`) of milestone M06. Parent design:
`git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as **D**, with
line numbers from that file). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`,
section `## 06.1.4` (lines 112-127, cited as **P**).

## 1. What this card delivers

Three things a later card (06.1.5) declares the phase `fix` from, and nothing that runs it:

1. A shipped role bundle `fixer` (D 159-164).
2. A result model `FixResult` (D 165-166).
3. Three prompt inputs, `findings`, `checks`, `protected` (D 167-168).

After this card no workflow uses any of them. A run with or without a checker behaves exactly as today (D 30-31,
D 320-322): no declared workflow, digest, event, run row or binding changes.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A role is a folder of `system.md`, `policy.toml`, `VENDORED.lock` under `workflow/adapters/bundles/` | D 50 |
| The fixer's policy: the resolver's tools and attempt budget, `claude = "opus"`; an empty `VENDORED.lock` | D 159-160, D 390 (Q10) |
| The fixer's text: the rules listed in section 3.3 below | D 160-164 |
| `FixResult`: `fixed: bool`, `summary: str`; the claim is never trusted, `recheck` decides | D 165-166 |
| `findings` is the `findings` list of the context key `check`, as JSON, produced by `check`; `checks` and `protected` are the context keys of those names, as JSON | D 167-168 |
| The check report is `{"clean", "count", "findings", "detail", "protected"}`; its `protected` is the fingerprint, not the configured list | D 90-97, D 225-228 |
| The engine names no checker: `xarch` is not written under `unlit/` | D 27-28 |
| The tests this milestone turns are the exact pins of a table that grows; any other red test means something is wrong | D 326-331 |
| The fixer does not see the card | D 389 (Q9) |
| A fixer that touches a protected path escalates at once; a fix left uncommitted escalates | D 240-242, D 383 (Q3), D 387 (Q7) |

## 3. Observable behaviour

### 3.1 The bundle is shipped

- `PackagedRoleFiles(LocalFiles()).names()` answers the nine roles, sorted:
  `coder, explorer, fixer, plan_critic, planner, resolver, reviewer, spec_author, spec_critic`.
- `PackagedRoleFiles(LocalFiles()).load("fixer")` returns a `RoleBundle` named `fixer` with a non-blank `system`, no
  methodology (`methodology == {}`, no `methodology/` folder).
- The bundle folder holds exactly three files, so the packaged bundles are thirty files (twenty-seven today).
- `pyproject.toml` builds with `uv_build`, `module-root = ""`, and lists no bundle: the new folder ships with the
  package without a change there. No packaging file is edited.

### 3.2 The policy

`unlit/modules/workflow/adapters/bundles/fixer/policy.toml` is byte for byte the resolver's:

```toml
allowed_tools = ["Bash", "Read", "Edit", "Write", "Grep", "Glob"]
max_attempts = 2
required_capabilities = []

[default_model]
claude = "opus"
```

`VENDORED.lock` is exactly the bytes `vendored = []\n`.

### 3.3 The system text

`system.md` is written in the resolver text's plain style: a `# Fixer` title, one short paragraph, then a bullet
list. It contains no line starting `# phase: `, no `## Process safety`, no methodology file name, and no checker's
name. Its text is pinned here; the plan copies it verbatim:

```markdown
# Fixer

A check found problems in the work on this branch. The brief lists them. Your
job is to fix the code so the check passes, never the check.

- The `findings` section is what the first check found. The `feedback` section,
  when the brief has one, is the newest check: work from it, it is what is
  still wrong.
- Run the commands under `checks` to see the current state, before you change
  anything and again when you are done.
- Never create, change or delete a path listed under `protected`, nor anything
  under a folder listed there. The engine compares those files itself and
  refuses the whole fix if one differs.
- Change nothing the findings do not need.
- Run the commands under `verification` and make them pass.
- Stage your work with `git add` and commit it with `git commit`, and
  leave the tree clean. Uncommitted work is refused.
- Never run `git reset`, `git checkout`, `git rebase`, `git commit --amend`, or
  anything else that rewrites or discards history.
- Then write the result file. Say honestly whether you fixed every finding, and
  summarize what you changed. The check, not your report, decides whether the
  work is fixed.
- You run headless and one-shot: the process exits the moment your turn ends.
  Run every command to completion in the foreground, however long it takes. If
  a command outlasts your shell tool's default timeout, raise the timeout
  rather than backgrounding it. Never background a command and end your turn
  to wait for a notification. No notification ever comes: the process dies
  without writing the result file, and the dispatch is lost.
```

The last bullet is the resolver's closing bullet word for word (`tests/modules/workflow/adapters/test_one_shot_briefs.py`
holds it as `ONE_SHOT_RULE`). The line before it is `  work is fixed.`

### 3.4 `FixResult`

`FixResult(_Result)` in `unlit/modules/workflow/domain/results.py`, after `ResolveResult`:

```python
class FixResult(_Result):
    """The fix phase's result file.

    fixed is the agent's claim; whether the check passes is judged by running the check again.
    """

    fixed: bool
    summary: str
```

It inherits `_Result`'s rules, as `ResolveResult` does:

- `{"fixed": true, "summary": "..."}` is accepted as given; so is `fixed: false`.
- A payload without `fixed` or without `summary` is refused at that field.
- `fixed` given as `"yes"`, `"true"`, `1` or `null` is refused at `fixed` (strict booleans, as `resolved`).
- An unknown key (for example `findings`) is refused at that key.
- The JSON schema requires exactly `{"fixed", "summary"}` and forbids extras.

### 3.5 The three inputs

Three entries join `_TABLE` in `unlit/modules/workflow/application/logic/prompt.py`. `INPUT_NAMES` becomes the
sixteen names; `INPUT_PRODUCERS` becomes `{"plan_hash": "docs_commit", "findings": "check"}`.

**`checks`** renders the context key `checks` as JSON, exactly as `conflict_files` renders its key
(`json.dumps(value, indent=2, ensure_ascii=False, default=str)`). An empty list renders `[]`. A missing key or `None`
is refused with the existing `_required` reasons:

- missing: `is declared as an input, but nothing in the context supplies it (it reads the context key 'checks'; the
  context has: <sorted keys>)`;
- `None`: `is declared as an input, but its context key 'checks' was never populated`.

No producer.

**`protected`** is the same over the context key `protected` (the configured list of protected entries, not the
check's fingerprint). An empty list renders `[]`. No producer.

**`findings`** reads the context key `check` and renders its `findings` list as JSON with the same `json.dumps`
arguments. Its producer is `check`. Each refusal is an `EngineError` with `phase=<the phase>`, `parameter="findings"`
and exactly this reason:

| Context | Reason |
|---|---|
| no key `check` | `is declared as an input, but nothing in the context supplies it (it reads the context key 'check'; the context has: <sorted keys>)` |
| `check` is `None` | `is declared as an input, but its context key 'check' was never populated` |
| `check` is not a mapping (e.g. a list) | `is declared as an input, but the 'check' entry in the context is a list, not a mapping, so it can supply no 'findings'` |
| `check` is a mapping with no `findings` key, or whose `findings` is not a list (e.g. `None`, a string, a mapping) | `is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: <sorted keys of check, or nothing>)` |

The first two are `_required`'s reasons; the third is `_phase_field`'s reason with `check` and `findings`; the fourth
is `_phase_field`'s wording with ` list` added, because an empty list is a valid value here (a report with no
finding renders `[]`), so `_phase_field` itself is not reused. Every row of the list is rendered as given (each a
mapping of the seven keys of D 94-95 in practice; the input does not validate the rows).

The unknown-input refusal keeps its text and lists the sixteen names sorted:
`base_branch, branch, card, checks, conflict_files, explore, feedback, findings, merge_tip, parent_story, plan_hash,
plan_path, protected, repo_docs, spec_path, verification`.

## 4. Where the card and the code disagree

The card says three pins grow and "nothing else of those tests". The code has more exact pins of the same tables in
those files; each fails at once when the table grows, so each grows with it, no assertion is weakened, and each is
reported:

- `tests/modules/workflow/adapters/test_packaged_role_files.py`: `DEFAULT_MODELS` gains `"fixer": "opus"` (its
  parametrised ids read it for every role of `SHIPPED`, so collection fails without it); `SHIPPED_FILES` derives from
  `SHIPPED` and needs no edit; `assert len(found) == 27` becomes `30`.
- The tests named for the old counts are renamed so their names stay true, and the test map rows that cite them are
  updated in the same commit (`tests/architecture/test_map_rows_name_real_tests.py` checks cited names):
  - `test_the_packaged_bundles_are_the_twenty_seven_files_of_am` →
    `test_the_packaged_bundles_are_the_thirty_shipped_files` (`docs/project/engine-test-map/test_loader.md` lines 23
    and 99);
  - `test_the_names_are_exactly_the_eight_shipped_roles` → `test_the_names_are_exactly_the_nine_shipped_roles`
    (`test_loader.md` line 79);
  - `test_the_table_carries_exactly_the_thirteen_names` → `test_the_table_carries_exactly_the_sixteen_names`
    (`docs/project/engine-test-map/test_prompt.md` line 107);
  - `test_input_names_are_exactly_the_thirteen_names_of_the_table` →
    `test_input_names_are_exactly_the_sixteen_names_of_the_table` (`test_prompt.md` line 154).
  The prose of those maps that describes `am` (the 27 files of `am`, the thirteen resolvers of `am`'s card) stays: it
  describes the source, not today's table. The verdict and the `am`-side columns of the rows are unchanged.
- `tests/modules/workflow/application/logic/test_prompt.py`: `THIRTEEN_INPUTS` → `SIXTEEN_INPUTS` with the three
  names appended; the unknown-input reason (lines 148-152) gains the three names; `INPUT_PRODUCERS == {"plan_hash":
  "docs_commit"}` gains `"findings": "check"`; the table test supplies `check={"findings": [...]}`, `checks=[...]` and
  `protected=[...]` in its context. The `context()` helper gains no key: other refusals pin its exact keys.

Two more lists of shipped roles do not turn red but cover what this card adds, so they gain `fixer` (added coverage,
nothing loosened):

- `SHIPPED` in `tests/modules/workflow/adapters/test_shipped_brief_parts.py`: the fixer's text cannot break the brief
  structure.
- `ROLES` and `PRECEDING_LINE` in `tests/modules/workflow/adapters/test_one_shot_briefs.py`: the fixer carries the
  one-shot rule word for word, as its last bullet, after `  work is fixed.`

Not touched: `SHIPPED` in `tests/modules/workflow/application/services/test_declared_workflows_service.py` (it pins
the roles `task()` and `integrate()` declare; neither uses `fixer`, which only the checked `task` and `repair` of
06.1.5 declare), so its test `test_the_declared_roles_are_the_eight_shipped_roles` keeps its name and passes unchanged, and `TASK_AGENT_ROLES` of the
walk rig.

The spec and the card agree otherwise; the card's text rules for `system.md` and section 3.3 are the same list.

## 5. Tests

Every test is written before its code and fails for the right reason first. All are in existing files whose folders
mirror the code they test; no new test file is created.

| # | Test | File | Tier, and why |
|---|---|---|---|
| 1 | `test_the_names_are_exactly_the_nine_shipped_roles` (renamed, `SHIPPED` gains `fixer`) | `tests/modules/workflow/adapters/test_packaged_role_files.py` | integration: reads the packaged files through `LocalFiles`, the adapter's real I/O |
| 2 | `test_the_packaged_bundles_are_the_thirty_shipped_files` (renamed, count 30) | same | integration, as above |
| 3 | `test_every_shipped_bundle_loads[fixer loads]`, `..._pins_its_claude_model[fixer pins opus]`, `..._vendors_only_methodology_its_system_prompt_names[fixer ...]` and the two lock tests (parametrised over `SHIPPED`) | same | integration, as above |
| 4 | `test_the_fixer_policy_allows_editing_and_retries_once_on_opus` | same | integration: the policy as loaded |
| 5 | `test_the_fixer_vendors_no_methodology` (lock bytes `vendored = []\n`, no folder) | same | integration |
| 6 | `test_the_fixer_prompt_states_the_fix_rules`, parametrised over needles (each a substring of one line of the text in 3.3, matched against the raw `system`): `never the check`, `Never create, change or delete a path`, `` `findings` ``, `` `feedback` ``, `` `checks` ``, `` `protected` ``, `refuses the whole fix`, `` `verification` ``, `git add`, `git commit`, `leave the tree clean`, `Uncommitted work is refused`, `rewrites or discards history`, `result file` | same | integration |
| 7 | `test_a_shipped_role_text_cannot_break_the_brief_structure[the fixer text ...]` | `tests/modules/workflow/adapters/test_shipped_brief_parts.py` | integration |
| 8 | the one-shot tests parametrised over `ROLES` for `fixer`, and `test_the_fixers_one_shot_rule_closes_its_list` (the line before the rule is `  work is fixed.` and the rule is the text's last bullet) | `tests/modules/workflow/adapters/test_one_shot_briefs.py` | integration |
| 9 | `FixResult` rows in `test_a_valid_payload_is_accepted_as_given`, `test_a_bad_payload_is_refused_at_the_field` (no `fixed`, no `summary`, `fixed` as `"yes"`/`"true"`/`1`/`None`, unknown key `findings`) and `test_the_schema_requires_every_field_and_forbids_extras` (`{"fixed", "summary"}`) | `tests/modules/workflow/domain/test_results.py` | unit: a pure model, no I/O |
| 10 | `test_checks_inlines_the_commands_as_json`, `test_protected_inlines_the_entries_as_json` (each also: an empty list renders `[]`) | `tests/modules/workflow/application/logic/test_prompt.py` | unit: `application/logic` is pure |
| 11 | `test_checks_or_protected_missing_or_none_is_refused` (four params, exact reasons of 3.5) | same | unit |
| 12 | `test_findings_inlines_the_checks_findings_list_as_json` (two rows, non-ASCII kept; and an empty list renders `[]`) | same | unit |
| 13 | `test_a_check_that_cannot_supply_the_findings_is_refused` (parametrised over the six contexts: no `check`; `None`; a list; a mapping with no `findings`; `findings` `None`; `findings` a string), each with phase, parameter and exact reason | same | unit |
| 14 | `test_the_table_carries_exactly_the_sixteen_names`, `test_input_names_are_exactly_the_sixteen_names_of_the_table`, `test_an_unknown_input_name_names_the_phase_the_input_and_the_table` (sixteen names), `test_the_producer_map_is_derived_from_the_table_it_describes` (`findings: check`) | same | unit |
| 15 | `ROLES` in `declared_workflows.py` gains `fixer` (a helper; the suite under `tests/modules/workflow/application/services/` still passes) | `tests/modules/workflow/application/services/declared_workflows.py` | integration helper, no new test |

## 6. Error paths

- A context that cannot supply an input: `EngineError` with the reasons of 3.5, raised by `render_prompt` before any
  text is returned.
- A result file that does not fit `FixResult`: refused by `_Result`'s validation at the field, as every result is.
- A malformed bundle is the loader's existing `RoleBundleError`; the shipped bundle must load, which tests 1-5 pin.

## 7. Out of scope

- The phase `fix`, the steps `check` and `recheck`, `task(max_fixes)`, `repair`, `describe(max_fixes)` and
  `test_declared_workflows_service.py`'s `SHIPPED`: card 06.1.5.
- `CheckSettings`, `WalkSubtask.checks`, the binding keys `checks` and `protected`: card 06.1.6. This card reads
  those keys; it does not seed them.
- The profile's `check` table and everything in `runs`: stories S2 and S3.
- Any change to `bootstrap/`, `pyproject.toml`, `unlit.toml`, `tests/scenario/`, `docs/roadmap.html`,
  `docs/project/engine-deviations.md` (the milestone's one deviation is written by a later card, D 332-333).
- Any change to the resolver bundle or to the existing inputs.

## 8. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comment is added under
`unlit/` or `tests/`; `system.md` is data under `unlit/`, and its `# Fixer` heading is Markdown in a `.md` file, as
the resolver's `# Resolver` is.

---

# 06.1.4 The fixer role and its inputs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the `fixer` role bundle, the `FixResult` result model and the three prompt inputs `findings`, `checks`, `protected`, with nothing yet using them.

**Architecture:** The bundle is three data files under `unlit/modules/workflow/adapters/bundles/fixer/`, picked up by the existing `PackagedRoleFiles` loader with no code change. `FixResult` is one more `_Result` subclass in `unlit/modules/workflow/domain/results.py`. The inputs are three entries in `_TABLE` of `unlit/modules/workflow/application/logic/prompt.py`: `checks` and `protected` reuse `_inline_json`, `findings` gets its own resolver whose producer is `check`.

**Tech Stack:** Python 3, pydantic v2, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/06-1-4-workflow-the-f52d59c5.md` (prepended above this plan, verbatim).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (Python files); tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. `system.md`'s `# Fixer` heading is Markdown data, allowed.
- Docstrings state the contract only, not history, implementation or a comparison with `am`.
- `tests/scenario/` is frozen. Never edit it. The pinned `am` checkout is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test.
- The engine names no checker: the string `xarch` is not written under `unlit/`.
- No change to `bootstrap/`, `pyproject.toml`, `unlit.toml`, `tests/scenario/`, `docs/roadmap.html`, `docs/project/engine-deviations.md`, the resolver bundle, or the existing inputs' behaviour.
- `test_declared_workflows_service.py`'s `SHIPPED` and `TASK_AGENT_ROLES` of `tests/modules/workflow/walk_rig.py` are not touched.
- No new test file is created; every test goes into the existing file named in its task.
- Every commit message ends with the trailer `Plan-Hash: <hash>` on its own last line, where `<hash>` is exactly the value of the `## plan_hash` section of your brief. Never compute it yourself.

## Review Focus

1. **The fixer text names a checker.** A reader would expect the engine's shipped text to stay checker-agnostic (spec 3.3, D 27-28): `xarch` must not appear in `fixer/system.md`. Pinned in Task 1 by `test_the_fixer_prompt_names_no_checker`.
2. **A finding row carries a value JSON cannot encode** (a `Path` in `file`, say, if a later checker parser hands one through). The input must render it as its string, as `conflict_files` and `verification` do, not crash `render_prompt`. Pinned in Task 3 by a row of `test_findings_inlines_the_checks_findings_list_as_json`.
3. **`protected` arrives as a tuple** (settings models commonly hold tuples). It must render as a JSON array, not be refused. Pinned in Task 3 by a row of `test_protected_inlines_the_entries_as_json`.
4. **A phase that declares none of the three inputs** (every phase today) must not start needing `check`, `checks` or `protected` in its context. Pinned in Task 3 by `test_a_phase_that_does_not_declare_the_fix_inputs_needs_none_of_their_keys`.
5. **A fixer's result file read as JSON text** (how the engine actually reads it) must be held to the same strict rules: `"fixed": "true"` refused, `"fixed": true` accepted. Pinned in Task 2 by `test_a_fix_result_read_as_json_text_is_held_to_the_same_rules`.

---

### Task 1: The `fixer` role bundle

**Files:**
- Create: `unlit/modules/workflow/adapters/bundles/fixer/system.md`
- Create: `unlit/modules/workflow/adapters/bundles/fixer/policy.toml`
- Create: `unlit/modules/workflow/adapters/bundles/fixer/VENDORED.lock`
- Modify: `tests/modules/workflow/adapters/test_packaged_role_files.py` (`SHIPPED` line 20, `DEFAULT_MODELS` lines 22-31, tests at lines 347-355, new tests at the end)
- Modify: `tests/modules/workflow/adapters/test_shipped_brief_parts.py:10` (`SHIPPED`)
- Modify: `tests/modules/workflow/adapters/test_one_shot_briefs.py` (`ROLES` line 16, `PRECEDING_LINE` lines 18-21, a new test after `test_the_resolvers_one_shot_rule_is_its_last_bullet`)
- Modify: `tests/modules/workflow/application/services/declared_workflows.py:31` (`ROLES`)
- Modify: `docs/project/engine-test-map/test_loader.md` (lines 23, 79, 80, 81, 82, 83, 85, 99)
- Modify: `docs/project/engine-test-map/test_prompt.md:130`

**Interfaces:**
- Consumes: `PackagedRoleFiles(LocalFiles()).load(name) -> RoleBundle` and `.names() -> list[str]` (existing, unchanged).
- Produces: a loadable role `fixer` (`RoleBundle(name="fixer", system=<text of step 4>, policy=Policy(allowed_tools=["Bash", "Read", "Edit", "Write", "Grep", "Glob"], max_attempts=2, required_capabilities=[], default_model={"claude": "opus"}), methodology={})`). Card 06.1.5 declares the phase `fix` with `role="fixer"`.

- [ ] **Step 1: Grow the shipped-role tables and rename the count tests in `test_packaged_role_files.py`**

In `tests/modules/workflow/adapters/test_packaged_role_files.py`, replace line 20:

```python
SHIPPED = ["coder", "explorer", "fixer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]
```

Replace the `DEFAULT_MODELS` dict (lines 22-31) with:

```python
DEFAULT_MODELS = {
    "explorer": "sonnet",
    "spec_author": "opus",
    "planner": "opus",
    "spec_critic": "sonnet",
    "plan_critic": "sonnet",
    "coder": "sonnet",
    "reviewer": "opus",
    "resolver": "opus",
    "fixer": "opus",
}
```

`SHIPPED_FILES` derives from `SHIPPED`; leave it as it is.

Replace the two tests at lines 347-355:

```python
def test_the_packaged_bundles_are_the_twenty_seven_files_of_am():
    bundles = PackagedRoleFiles.BUNDLES
    found = sorted(path.relative_to(bundles).as_posix() for path in bundles.rglob("*") if path.is_file())
    assert found == SHIPPED_FILES
    assert len(found) == 27


def test_the_names_are_exactly_the_eight_shipped_roles():
    assert PackagedRoleFiles(LocalFiles()).names() == SHIPPED
```

with:

```python
def test_the_packaged_bundles_are_the_thirty_shipped_files():
    bundles = PackagedRoleFiles.BUNDLES
    found = sorted(path.relative_to(bundles).as_posix() for path in bundles.rglob("*") if path.is_file())
    assert found == SHIPPED_FILES
    assert len(found) == 30


def test_the_names_are_exactly_the_nine_shipped_roles():
    assert PackagedRoleFiles(LocalFiles()).names() == SHIPPED
```

- [ ] **Step 2: Add the fixer's own tests at the end of `test_packaged_role_files.py`**

Append:

```python
def test_the_fixer_policy_allows_editing_and_retries_once_on_opus():
    policy = shipped("fixer").policy
    assert policy.allowed_tools == ["Bash", "Read", "Edit", "Write", "Grep", "Glob"]
    assert policy.max_attempts == 2
    assert policy.default_model == {"claude": "opus"}
    assert policy.required_capabilities == []


def test_the_fixer_policy_file_is_the_resolvers_byte_for_byte():
    bundles = PackagedRoleFiles.BUNDLES
    assert (bundles / "fixer" / "policy.toml").read_bytes() == (bundles / "resolver" / "policy.toml").read_bytes()


def test_the_fixer_vendors_no_methodology():
    folder = PackagedRoleFiles.BUNDLES / "fixer"
    assert shipped("fixer").methodology == {}
    assert not (folder / "methodology").exists()
    assert (folder / "VENDORED.lock").read_bytes() == b"vendored = []\n"


@pytest.mark.parametrize("rule", [
    pytest.param("never the check", id="the prompt fixes the code never the check"),
    pytest.param("Never create, change or delete a path", id="the prompt forbids touching a protected path"),
    pytest.param("`findings`", id="the prompt names the findings section"),
    pytest.param("`feedback`", id="the prompt names the feedback section"),
    pytest.param("`checks`", id="the prompt names the checks section"),
    pytest.param("`protected`", id="the prompt names the protected section"),
    pytest.param("refuses the whole fix", id="the prompt says a touched protected path refuses the fix"),
    pytest.param("`verification`", id="the prompt names the verification section"),
    pytest.param("git add", id="the prompt stages the fix"),
    pytest.param("git commit", id="the prompt commits the fix"),
    pytest.param("leave the tree clean", id="the prompt leaves the tree clean"),
    pytest.param("Uncommitted work is refused", id="the prompt says uncommitted work is refused"),
    pytest.param("rewrites or discards history", id="the prompt forbids rewriting history"),
    pytest.param("result file", id="the prompt asks for the result file"),
])
def test_the_fixer_prompt_states_the_fix_rules(rule):
    assert rule in shipped("fixer").system


def test_the_fixer_prompt_names_no_checker():
    assert "xarch" not in shipped("fixer").system.lower()
```

- [ ] **Step 3: Run the file to see it fail for the right reason**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_packaged_role_files.py`
Expected: FAIL. `test_the_names_are_exactly_the_nine_shipped_roles` fails because `fixer` is missing from `names()`; `test_the_packaged_bundles_are_the_thirty_shipped_files` fails on the file list; every `fixer ...` parametrised row and every new fixer test fails with `RoleBundleError` ("no such role bundle") or `FileNotFoundError`.

- [ ] **Step 4: Create the bundle**

Create `unlit/modules/workflow/adapters/bundles/fixer/system.md` with exactly this text (ending in one newline after `lost.`):

```markdown
# Fixer

A check found problems in the work on this branch. The brief lists them. Your
job is to fix the code so the check passes, never the check.

- The `findings` section is what the first check found. The `feedback` section,
  when the brief has one, is the newest check: work from it, it is what is
  still wrong.
- Run the commands under `checks` to see the current state, before you change
  anything and again when you are done.
- Never create, change or delete a path listed under `protected`, nor anything
  under a folder listed there. The engine compares those files itself and
  refuses the whole fix if one differs.
- Change nothing the findings do not need.
- Run the commands under `verification` and make them pass.
- Stage your work with `git add` and commit it with `git commit`, and
  leave the tree clean. Uncommitted work is refused.
- Never run `git reset`, `git checkout`, `git rebase`, `git commit --amend`, or
  anything else that rewrites or discards history.
- Then write the result file. Say honestly whether you fixed every finding, and
  summarize what you changed. The check, not your report, decides whether the
  work is fixed.
- You run headless and one-shot: the process exits the moment your turn ends.
  Run every command to completion in the foreground, however long it takes. If
  a command outlasts your shell tool's default timeout, raise the timeout
  rather than backgrounding it. Never background a command and end your turn
  to wait for a notification. No notification ever comes: the process dies
  without writing the result file, and the dispatch is lost.
```

Create the other two files by copying, so they are byte-identical to the resolver's:

```bash
cp unlit/modules/workflow/adapters/bundles/resolver/policy.toml unlit/modules/workflow/adapters/bundles/fixer/policy.toml
printf 'vendored = []\n' > unlit/modules/workflow/adapters/bundles/fixer/VENDORED.lock
```

`policy.toml` then reads:

```toml
allowed_tools = ["Bash", "Read", "Edit", "Write", "Grep", "Glob"]
max_attempts = 2
required_capabilities = []

[default_model]
claude = "opus"
```

Do not create a `methodology/` folder. Do not edit `pyproject.toml`: the package builds with `uv_build`, `module-root = ""`, and ships the folder as it is.

Check the bytes:

```bash
tail -c 40 unlit/modules/workflow/adapters/bundles/fixer/system.md | od -c | tail -3
cmp unlit/modules/workflow/adapters/bundles/fixer/policy.toml unlit/modules/workflow/adapters/bundles/resolver/policy.toml && echo same
grep -c "xarch" unlit/modules/workflow/adapters/bundles/fixer/system.md
```

Expected: the text ends `l o s t . \n`; `same`; `0`.

- [ ] **Step 5: Run the file to see it pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_packaged_role_files.py`
Expected: PASS, every row including `fixer loads`, `fixer pins opus`, `fixer matches its lock`, `fixer lock and folder agree`, `fixer vendors only what its prompt names`.

- [ ] **Step 6: Add the fixer to the brief-structure and one-shot tests**

In `tests/modules/workflow/adapters/test_shipped_brief_parts.py`, replace line 10:

```python
SHIPPED = ["coder", "explorer", "fixer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]
```

In `tests/modules/workflow/adapters/test_one_shot_briefs.py`, replace `ROLES` and `PRECEDING_LINE` (lines 16-21):

```python
ROLES = ("coder", "resolver", "fixer")

PRECEDING_LINE = {
    "coder": "  report its real output.",
    "resolver": "  merge is complete.",
    "fixer": "  work is fixed.",
}
```

and add, right after `test_the_resolvers_one_shot_rule_is_its_last_bullet`:

```python
def test_the_fixers_one_shot_rule_closes_its_list():
    lines, start, end = rule_span(shipped("fixer").system)
    assert lines[start - 1] == PRECEDING_LINE["fixer"]
    assert end == len(lines) - 1, "the rule is not the fixer's last bullet"
```

- [ ] **Step 7: Run both files**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_shipped_brief_parts.py tests/modules/workflow/adapters/test_one_shot_briefs.py`
Expected: PASS, including `the fixer text cannot break the brief structure`, `the fixer brief carries the one-shot rule`, the six `the fixer brief says ...` rows, `the fixer rule is one unbroken list item` and `test_the_fixers_one_shot_rule_closes_its_list`.

To prove these new rows can fail, temporarily delete the last line (`  without writing the result file, and the dispatch is lost.`) from `fixer/system.md`, run the same command, see `the fixer brief carries the one-shot rule` and `test_the_fixers_one_shot_rule_closes_its_list` fail, then restore the line exactly as in step 4 and rerun to PASS. Confirm the restore with `tail -n 2 unlit/modules/workflow/adapters/bundles/fixer/system.md`, which prints the last two lines of step 4's text.

- [ ] **Step 8: Add the fixer to the declared-workflows helper's roles**

In `tests/modules/workflow/application/services/declared_workflows.py`, replace line 31:

```python
ROLES = ("coder", "explorer", "fixer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic")
```

Run: `uv run pytest -q tests/modules/workflow/application`
Expected: PASS (no workflow declares `fixer` yet; `test_the_declared_roles_are_the_eight_shipped_roles` is unchanged and still passes).

- [ ] **Step 9: Update the test map rows that cite the renamed tests**

In `docs/project/engine-test-map/test_loader.md`:

- Line 23 and line 99: replace `A::test_the_packaged_bundles_are_the_twenty_seven_files_of_am` with `A::test_the_packaged_bundles_are_the_thirty_shipped_files`. Leave the rest of line 22's prose (`lists the 27 files` of `am`) as it is: it describes the source.
- Line 79: replace `` `A::test_the_names_are_exactly_the_eight_shipped_roles` `` with `` `A::test_the_names_are_exactly_the_nine_shipped_roles` ``. The `am` column (`test_list_roles_returns_exactly_the_eight_shipped_roles:479`) and the verdict `reshaped` stay.
- Lines 80, 81, 82, 83 and 85: in the third column, replace `(8 rows,` with `(9 rows,` (these count today's parametrised rows over `SHIPPED`). Nothing else on those lines changes.

In `docs/project/engine-test-map/test_prompt.md` line 130, in the third column, replace `` `S::test_a_shipped_role_text_cannot_break_the_brief_structure` (8 rows) `` with `` `S::test_a_shipped_role_text_cannot_break_the_brief_structure` (9 rows) ``. The `am` column `[8]` stays.

Do these with exact edits, for example:

```bash
sed -i 's/A::test_the_packaged_bundles_are_the_twenty_seven_files_of_am/A::test_the_packaged_bundles_are_the_thirty_shipped_files/g; s/A::test_the_names_are_exactly_the_eight_shipped_roles/A::test_the_names_are_exactly_the_nine_shipped_roles/; 80,85s/(8 rows,/(9 rows,/' docs/project/engine-test-map/test_loader.md
sed -i '130s/`S::test_a_shipped_role_text_cannot_break_the_brief_structure` (8 rows)/`S::test_a_shipped_role_text_cannot_break_the_brief_structure` (9 rows)/' docs/project/engine-test-map/test_prompt.md
git diff --stat docs/project/engine-test-map
```

Expected diff stat: `test_loader.md` 8 lines changed, `test_prompt.md` 1 line changed. Read `git diff docs/project/engine-test-map` and check that no `am`-side cell (`test_list_roles_returns_exactly_the_eight_shipped_roles:479`) changed.

- [ ] **Step 10: Run the gates**

Run:

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. `tests/architecture/test_map_rows_name_real_tests.py` passes (the renamed tests exist under their new names).

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/workflow/adapters/bundles/fixer \
  tests/modules/workflow/adapters/test_packaged_role_files.py \
  tests/modules/workflow/adapters/test_shipped_brief_parts.py \
  tests/modules/workflow/adapters/test_one_shot_briefs.py \
  tests/modules/workflow/application/services/declared_workflows.py \
  docs/project/engine-test-map/test_loader.md docs/project/engine-test-map/test_prompt.md
git commit -m "workflow: the fixer role bundle" -m "Plan-Hash: <the value of the ## plan_hash section of your brief>"
```

---

### Task 2: `FixResult`

**Files:**
- Modify: `unlit/modules/workflow/domain/results.py` (append after `ResolveResult`, end of file)
- Test: `tests/modules/workflow/domain/test_results.py`

**Interfaces:**
- Consumes: `_Result` (existing: `extra="forbid"`, `strict=True`).
- Produces: `FixResult(fixed: bool, summary: str)` in `unlit.modules.workflow.domain.results`. Card 06.1.5 sets it as the `fix` phase's `result`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_results.py`, add `FixResult` to the import (alphabetical order):

```python
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    FixResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
    Verification,
)
```

After `RESOLVE = {...}` add:

```python
FIX = {"fixed": True, "summary": "removed the two unused imports the check named"}
```

In `test_a_valid_payload_is_accepted_as_given`'s parameter list, after the `a resolve result is accepted` row, add:

```python
    pytest.param(FixResult, FIX, id="a fix result is accepted"),
    pytest.param(FixResult, with_(FIX, fixed=False), id="a fix result that did not fix everything is accepted"),
    pytest.param(FixResult, with_(FIX, summary=""), id="an empty fix summary is left for the check to judge"),
```

In `test_a_bad_payload_is_refused_at_the_field`'s parameter list, after the `a resolve result refuses an unknown key` row, add:

```python
    pytest.param(FixResult, without(FIX, "fixed"), ("fixed",), id="a fix result without fixed is refused"),
    pytest.param(FixResult, without(FIX, "summary"), ("summary",), id="a fix result without a summary is refused"),
    pytest.param(FixResult, with_(FIX, fixed="yes"), ("fixed",), id="the string yes is not read as fixed"),
    pytest.param(FixResult, with_(FIX, fixed="true"), ("fixed",), id="the string true is not read as fixed"),
    pytest.param(FixResult, with_(FIX, fixed=1), ("fixed",), id="one is not read as fixed"),
    pytest.param(FixResult, with_(FIX, fixed=None), ("fixed",), id="none is not read as fixed"),
    pytest.param(FixResult, with_(FIX, findings=[]), ("findings",), id="a fix result refuses an unknown key"),
```

In `test_the_schema_requires_every_field_and_forbids_extras`'s parameter list, after the `resolve` row, add:

```python
    pytest.param(FixResult, {"fixed", "summary"}, id="fix"),
```

After `test_a_result_file_read_as_json_text_is_held_to_the_same_rules`, add:

```python
def test_a_fix_result_read_as_json_text_is_held_to_the_same_rules():
    assert FixResult.model_validate_json(json.dumps(FIX)).model_dump() == FIX
    with pytest.raises(ValidationError) as caught:
        FixResult.model_validate_json(json.dumps(with_(FIX, fixed="true")))
    assert [error["loc"] for error in caught.value.errors()] == [("fixed",)]
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_results.py`
Expected: FAIL at collection with `ImportError: cannot import name 'FixResult'`.

- [ ] **Step 3: Write the model**

Append to `unlit/modules/workflow/domain/results.py`, after `ResolveResult`:

```python


class FixResult(_Result):
    """The fix phase's result file.

    fixed is the agent's claim; whether the check passes is judged by running the check again.
    """

    fixed: bool
    summary: str
```

(Two blank lines before `class`, as between the other classes.)

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_results.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/domain/results.py tests/modules/workflow/domain/test_results.py
git commit -m "workflow: the fix phase's result model" -m "Plan-Hash: <the value of the ## plan_hash section of your brief>"
```

---

### Task 3: The prompt inputs `findings`, `checks`, `protected`

**Files:**
- Modify: `unlit/modules/workflow/application/logic/prompt.py` (new resolver `_findings` after `_feedback`; three entries at the end of `_TABLE`)
- Test: `tests/modules/workflow/application/logic/test_prompt.py`
- Modify: `docs/project/engine-test-map/test_prompt.md` (lines 80, 107, 154)

**Interfaces:**
- Consumes: `_required`, `_inline_json`, `_Entry`, `EngineError(reason, phase=..., parameter=...)` (existing in `prompt.py`).
- Produces: `INPUT_NAMES` gains `"findings"`, `"checks"`, `"protected"`; `INPUT_PRODUCERS == {"plan_hash": "docs_commit", "findings": "check"}`. Card 06.1.5 declares `fix` with inputs `findings`, `checks`, `protected`, `feedback`, `verification`; card 06.1.6 seeds the context keys `checks` and `protected`; the step `check` (06.1.5) writes the context key `check` as `{"clean", "count", "findings", "detail", "protected"}`.

- [ ] **Step 1: Grow the table pins**

In `tests/modules/workflow/application/logic/test_prompt.py`, replace `THIRTEEN_INPUTS = [...]` (lines 40-54) with:

```python
SIXTEEN_INPUTS = [
    "card",
    "parent_story",
    "repo_docs",
    "explore",
    "spec_path",
    "plan_path",
    "branch",
    "base_branch",
    "verification",
    "plan_hash",
    "merge_tip",
    "conflict_files",
    "feedback",
    "findings",
    "checks",
    "protected",
]
```

After `FEEDBACK_PHASE = ...` add:

```python
FINDING = {
    "command": "uv run lint",
    "message": "unused import 'os'",
    "file": "unlit/modules/runs/application/service.py",
    "line": 3,
    "rule": "F401",
    "fix": "remove the import",
    "hint": None,
}
CHECKS = ["uv run lint --json", "uv run typecheck"]
PROTECTED = ["unlit.toml", "tests/scenario/"]
```

Replace the expected reason of `test_an_unknown_input_name_names_the_phase_the_input_and_the_table` with:

```python
    assert error.reason == (
        "'the_whole_repo' is not an input this engine knows how to resolve; the fixed §7 table is: "
        "base_branch, branch, card, checks, conflict_files, explore, feedback, findings, merge_tip, parent_story, "
        "plan_hash, plan_path, protected, repo_docs, spec_path, verification"
    )
```

Replace `test_the_table_carries_exactly_the_thirteen_names` with:

```python
def test_the_table_carries_exactly_the_sixteen_names():
    rendered = render_prompt(
        phase(SIXTEEN_INPUTS),
        context(
            merge_tip=MERGE_TIP,
            conflict_files=list(CONFLICT_FILES),
            feedback=[dict(FEEDBACK_ITEM)],
            check={"findings": [dict(FINDING)]},
            checks=list(CHECKS),
            protected=list(PROTECTED),
        ),
    )

    assert rendered.inputs == tuple(SIXTEEN_INPUTS)
    assert INPUT_NAMES == frozenset(rendered.inputs)
```

Replace `test_the_producer_map_is_derived_from_the_table_it_describes` with:

```python
def test_the_producer_map_is_derived_from_the_table_it_describes():
    assert INPUT_PRODUCERS == {"plan_hash": "docs_commit", "findings": "check"}
    assert set(INPUT_PRODUCERS) <= INPUT_NAMES
```

Replace `test_input_names_are_exactly_the_thirteen_names_of_the_table` with:

```python
def test_input_names_are_exactly_the_sixteen_names_of_the_table():
    assert isinstance(INPUT_NAMES, frozenset)
    assert INPUT_NAMES == frozenset(SIXTEEN_INPUTS)
```

Do not add any key to the `context()` helper: other refusals pin its exact keys.

- [ ] **Step 2: Add the behaviour tests of the three inputs**

Append to the end of `tests/modules/workflow/application/logic/test_prompt.py`:

```python
def fix_phase(inputs) -> AgentPhase:
    return phase(inputs, name="fix", role="fixer")


@pytest.mark.parametrize("checks, expected", [
    pytest.param(list(CHECKS), CHECKS, id="the check commands inline as a json list"),
    pytest.param([], [], id="an empty check command list inlines as an empty json array"),
])
def test_checks_inlines_the_commands_as_json(checks, expected):
    body = section(render_prompt(fix_phase(["checks"]), context(checks=checks)), "checks")

    assert body == json.dumps(expected, indent=2, ensure_ascii=False)
    assert json.loads(body) == expected


@pytest.mark.parametrize("protected, expected", [
    pytest.param(list(PROTECTED), PROTECTED, id="the protected entries inline as a json list"),
    pytest.param([], [], id="an empty protected list inlines as an empty json array"),
    pytest.param(tuple(PROTECTED), PROTECTED, id="a tuple of protected entries inlines as a json list"),
])
def test_protected_inlines_the_entries_as_json(protected, expected):
    body = section(render_prompt(fix_phase(["protected"]), context(protected=protected)), "protected")

    assert body == json.dumps(expected, indent=2, ensure_ascii=False)
    assert json.loads(body) == expected


@pytest.mark.parametrize("key, given, reason", [
    pytest.param("checks", context(),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'checks'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="a context without checks names the key it reads"),
    pytest.param("checks", context(checks=None),
                 "is declared as an input, but its context key 'checks' was never populated",
                 id="checks that were never populated are named as such"),
    pytest.param("protected", context(),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'protected'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="a context without protected names the key it reads"),
    pytest.param("protected", context(protected=None),
                 "is declared as an input, but its context key 'protected' was never populated",
                 id="protected entries that were never populated are named as such"),
])
def test_checks_or_protected_missing_or_none_is_refused(key, given, reason):
    error = refusal(fix_phase([key]), given)

    assert (error.phase, error.parameter, error.reason) == ("fix", key, reason)


@pytest.mark.parametrize("findings", [
    pytest.param([dict(FINDING), {**FINDING, "message": "ligne trop longue: café", "line": None, "rule": None}],
                 id="two rows inline in order with non ascii kept"),
    pytest.param([], id="a report with no finding inlines as an empty json array"),
])
def test_findings_inlines_the_checks_findings_list_as_json(findings):
    report = {"clean": not findings, "count": len(findings), "findings": findings, "detail": "", "protected": {"unlit.toml": "ab12"}}

    body = section(render_prompt(fix_phase(["findings"]), context(check=report)), "findings")

    assert body == json.dumps(findings, indent=2, ensure_ascii=False)
    assert json.loads(body) == findings


def test_a_finding_value_json_cannot_encode_inlines_as_its_string():
    row = {**FINDING, "file": Path("unlit/modules/runs/application/service.py")}

    body = section(render_prompt(fix_phase(["findings"]), context(check={"findings": [row]})), "findings")

    assert json.loads(body) == [{**FINDING, "file": "unlit/modules/runs/application/service.py"}]


def test_findings_renders_the_findings_alone_not_the_whole_report():
    report = {"clean": False, "count": 1, "findings": [dict(FINDING)], "detail": "1 finding", "protected": {"unlit.toml": "ab12"}}

    body = section(render_prompt(fix_phase(["findings"]), context(check=report)), "findings")

    assert json.loads(body) == [FINDING]
    assert "ab12" not in body


@pytest.mark.parametrize("given, reason", [
    pytest.param(context(),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'check'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="no check result names the context key"),
    pytest.param(context(check=None),
                 "is declared as an input, but its context key 'check' was never populated",
                 id="a check result of None is named as never populated"),
    pytest.param(context(check=[dict(FINDING)]),
                 "is declared as an input, but the 'check' entry in the context is a list, not a mapping, so it can "
                 "supply no 'findings'",
                 id="a check result that is not a mapping is refused as not a mapping"),
    pytest.param(context(check={"clean": True, "count": 0, "detail": ""}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: "
                 "clean, count, detail)",
                 id="a check result without findings supplied no findings list"),
    pytest.param(context(check={}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: nothing)",
                 id="an empty check result supplied no findings list"),
    pytest.param(context(check={"findings": None}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: findings)",
                 id="findings of None are not a findings list"),
    pytest.param(context(check={"findings": "unused import 'os'"}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: findings)",
                 id="a string is not a findings list"),
    pytest.param(context(check={"findings": dict(FINDING)}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: findings)",
                 id="a single mapping is not a findings list"),
])
def test_a_check_that_cannot_supply_the_findings_is_refused(given, reason):
    error = refusal(fix_phase(["findings"]), given)

    assert (error.phase, error.parameter, error.reason) == ("fix", "findings", reason)


def test_a_phase_that_does_not_declare_the_fix_inputs_needs_none_of_their_keys():
    rendered = render_prompt(phase(["branch", "plan_hash"]), context())

    assert rendered.inputs == ("branch", "plan_hash")
    assert not {"check", "checks", "protected"} & set(context())


def test_checks_and_protected_are_input_names_but_not_producer_inputs():
    assert {"checks", "protected"} <= INPUT_NAMES
    assert not {"checks", "protected"} & set(INPUT_PRODUCERS)
```

- [ ] **Step 3: Run the file to see it fail for the right reason**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_prompt.py`
Expected: FAIL. The new behaviour tests fail with `EngineError: 'checks' is not an input this engine knows how to resolve ...` (and the same for `protected`, `findings`); `test_the_table_carries_exactly_the_sixteen_names`, `test_input_names_are_exactly_the_sixteen_names_of_the_table`, `test_the_producer_map_is_derived_from_the_table_it_describes` and the unknown-input reason test fail on the old thirteen-name table. `test_a_phase_that_does_not_declare_the_fix_inputs_needs_none_of_their_keys` passes already (it guards behaviour that must not change).

- [ ] **Step 4: Write the resolver and the three table entries**

In `unlit/modules/workflow/application/logic/prompt.py`, after `_feedback` (before `_TABLE`), add:

```python
def _findings(phase: str, name: str, context: Mapping[str, Any]) -> str:
    report = _required(phase, name, context, "check")
    if not isinstance(report, Mapping):
        raise EngineError(
            f"is declared as an input, but the 'check' entry in the context is a "
            f"{type(report).__name__}, not a mapping, so it can supply no 'findings'",
            phase=phase,
            parameter=name,
        )
    found = report.get("findings")
    if not isinstance(found, list):
        raise EngineError(
            f"is declared as an input, but the 'check' result supplied no 'findings' list "
            f"(that result carries: {', '.join(sorted(str(key) for key in report)) or 'nothing'})",
            phase=phase,
            parameter=name,
        )
    return json.dumps(found, indent=2, ensure_ascii=False, default=str)
```

Replace `_TABLE` with:

```python
_TABLE: dict[str, _Entry] = {
    "card": _inline_json("card_details"),
    "parent_story": _inline_json("parent_story_details", allow_empty=True),
    "repo_docs": _Entry(_repo_docs),
    "explore": _inline_json("explore"),
    "verification": _inline_json("commands"),
    "spec_path": _verbatim("spec_path"),
    "plan_path": _verbatim("plan_path"),
    "branch": _verbatim("branch"),
    "base_branch": _verbatim("base"),
    "plan_hash": _phase_field("docs_commit", "plan_hash"),
    "merge_tip": _verbatim("merge_tip"),
    "conflict_files": _inline_json("conflict_files"),
    "feedback": _Entry(_feedback),
    "findings": _Entry(_findings, producer="check"),
    "checks": _inline_json("checks"),
    "protected": _inline_json("protected"),
}
```

`INPUT_NAMES` and `INPUT_PRODUCERS` derive from `_TABLE`; do not edit them. Do not write the string `xarch` anywhere.

- [ ] **Step 5: Run the file to see it pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_prompt.py`
Expected: PASS.

- [ ] **Step 6: Run the rest of the workflow suite**

Run: `uv run pytest -q tests/modules/workflow`
Expected: PASS. `DeclaredWorkflowsService` validates declared inputs against `INPUT_NAMES`; no declared workflow names the three new inputs, so nothing else changes (the digest of `task()`/`integrate()` does not depend on `INPUT_NAMES`). If a digest or declared-workflow test fails here, stop: the spec says no digest changes, so that failure means something is wrong, not that a pin should grow.

- [ ] **Step 7: Update the test map rows that cite the renamed tests**

In `docs/project/engine-test-map/test_prompt.md`:

- Line 107: replace `` `L::test_the_table_carries_exactly_the_thirteen_names` `` with `` `L::test_the_table_carries_exactly_the_sixteen_names` ``. The `am` column (`test_the_table_carries_exactly_the_thirteen_names_section_7_integrate_and_feedback:443`) and the verdict stay.
- Line 154: replace `` `L::test_input_names_are_exactly_the_thirteen_names_of_the_table` `` with `` `L::test_input_names_are_exactly_the_sixteen_names_of_the_table` ``, and in that row's note replace `compared with the thirteen names, not` with `compared with the sixteen names, not`.
- Line 80: in the note, replace `the whole reason, with the thirteen names sorted` with `the whole reason, with the sixteen names sorted`.
- Line 4's prose (`fixed table of thirteen input resolvers` of `am`'s card) stays: it describes the source.

```bash
sed -i '107s/L::test_the_table_carries_exactly_the_thirteen_names`/L::test_the_table_carries_exactly_the_sixteen_names`/; 154s/L::test_input_names_are_exactly_the_thirteen_names_of_the_table/L::test_input_names_are_exactly_the_sixteen_names_of_the_table/; 154s/compared with the thirteen names, not/compared with the sixteen names, not/; 80s/with the thirteen names sorted/with the sixteen names sorted/' docs/project/engine-test-map/test_prompt.md
git diff docs/project/engine-test-map/test_prompt.md
```

Expected: exactly lines 80, 107 and 154 change; the `am` cells (`..._section_7_integrate_and_feedback:443`, `test_input_names_are_exactly_the_resolver_table:1104`) are unchanged.

- [ ] **Step 8: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
grep -rn "xarch" unlit/ || echo "no checker named under unlit/"
```

Expected: all green; `tests/architecture/test_map_rows_name_real_tests.py` passes; the grep prints `no checker named under unlit/`.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/logic/prompt.py tests/modules/workflow/application/logic/test_prompt.py \
  docs/project/engine-test-map/test_prompt.md
git commit -m "workflow: the fix phase's inputs findings, checks and protected" -m "Plan-Hash: <the value of the ## plan_hash section of your brief>"
```

---

## Self-review against the spec

- 3.1 names, bundle load, thirty files, no packaging edit: Task 1 steps 1, 4, 5.
- 3.2 policy byte for byte, lock bytes: Task 1 steps 2, 4 (`test_the_fixer_policy_file_is_the_resolvers_byte_for_byte`, `test_the_fixer_vendors_no_methodology`).
- 3.3 system text verbatim, no `# phase: `, no `## Process safety`, no methodology name, no checker name, last bullet is the one-shot rule after `  work is fixed.`: Task 1 steps 4, 6, 7, and `test_the_fixer_prompt_names_no_checker`.
- 3.4 `FixResult` accepted/refused/schema: Task 2.
- 3.5 the three inputs, their reasons, `INPUT_NAMES`, `INPUT_PRODUCERS`, unknown-input text: Task 3.
- Section 4 pins grown and renamed, map rows updated, `SHIPPED` of the brief-parts test, `ROLES`/`PRECEDING_LINE` of the one-shot test, `ROLES` of `declared_workflows.py`; `test_declared_workflows_service.py` and `TASK_AGENT_ROLES` untouched: Tasks 1 and 3. Beyond the spec's list, the `(8 rows` counts of `test_loader.md` lines 80-85 and `test_prompt.md` line 130, and the "thirteen names" notes of `test_prompt.md` lines 80 and 154, are updated because they describe today's tests and would otherwise be false; `am`-side cells are unchanged.
- Section 5 tests 1-15: all present (13 has eight rows, the six of the spec plus `{}` and a single mapping).
- Section 7 out of scope: no phase `fix`, no `check` step, no settings, no change to `pyproject.toml`, `engine-deviations.md` or `tests/scenario/`.
<!-- task-pipeline: validated -->
