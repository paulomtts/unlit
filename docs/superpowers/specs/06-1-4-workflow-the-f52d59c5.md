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
