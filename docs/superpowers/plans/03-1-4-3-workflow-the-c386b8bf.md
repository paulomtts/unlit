# 03.1.4.3 workflow: the gates that judge a result — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `steps/reducers.py` (the gates that turn an agent phase's result into a verdict) and its 100 tests into `unlit`'s `workflow` module as `application/logic/gates.py`, behaviour and every verdict text unchanged, plus the five tests 03.1.4.2 left for it.

**Architecture:** One new file of pure functions, `unlit/modules/workflow/application/logic/gates.py` (standard library only: `json`, `math`, `re`, `collections.abc.Mapping`), holding every gate and its private helpers, `#` comments removed and docstrings rewritten to the contract (spec B12). One unit-tier test file, `tests/modules/workflow/application/logic/test_gates.py`, of `pytest.param` tables, grown over three tasks. One test-map document records where each of `am`'s 100 tests went.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140; the `PT` rules want a `parametrize` names argument as one comma-separated string and its rows as a list), xarch (`uv run xarch`). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin`: never edit, import or install it. You do not need to open it: every line you need is in this plan.

**Spec:** `docs/superpowers/specs/03-1-4-3-workflow-the-c386b8bf.md` (prepended in full below, under "The spec").

**How this plan was made:** every file of Tasks 1-4 was written into this worktree at `cebc134`, run, and then removed again. After Task 1 alone: `94 passed` for `test_gates.py`, `All checks passed!`, `OK: no violations`. After Task 2: `189 passed`, both gates clean. After Task 3: `263 passed`; the whole suite `uv run pytest -q` gave `3946 passed`, `uv run ruff check` gave `All checks passed!`, `uv run xarch check --strict` gave `OK: no violations`. The two "make it fail" checks of Tasks 2 and 3 were run and each failed exactly the one row named. A script checked that the map has exactly 100 rows, in `am`'s order, and that every `G::test[row id]` it cites is a collected test id.

## Departures from the spec

None in behaviour, placement or test names. Four layout details the spec leaves open, decided here:

- The test file has a few more public helpers than the spec lists, each a verdict that would otherwise be repeated
  row after row: `NO_SUITE_HEAD`, `NO_SUITE_TAIL` (the two halves `NO_SUITE_FROM_EXPLORATION` and
  `NO_SUITE_FROM_CALLER` share), `NO_REASON` and `not_an_implement_result(text)` (test 18), `NO_VALIDATOR` and
  `UNRESOLVABLE` (test 19), `NO_REVIEW` (test 21). None starts with `_`.
- Each helper sits just above the first test that uses it, so each task appends to the file instead of editing its
  top (only the import block is replaced). Test 23 comes before test 22 in the file.
- `clean(**overrides)` is written `{"porcelain": "", "commitCount": 3, "taggedCount": 3, **overrides}`: the same dict as
  "base updated with overrides".
- In the map, the spec's Findings are numbered 1, 2, 3, 4, 5 in that order (the spec lists 5 before 4); each keeps the
  number the spec gives it.

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments; contract-only docstrings as in B12.
- No test imports a name starting with `_`.
- No `monkeypatch`, skip or xfail.
- The test file never imports `pydantic`.
- No edit under `tests/scenario/`, to the profile, to `tests/architecture/test_rules.py` or to `docs/project/engine-test-map/test_results.md`.
- No wiring into `unlit/cli/` or `unlit/bootstrap/`.
- Every verdict text byte for byte as in B1-B10 (the dash is U+2014).
- Tests: unit tier; bare `def test_...`; a table is `pytest.mark.parametrize` with every row a `pytest.param(..., id="<the outcome as a sentence>")`; a table's body has no `if`, `for`, `while`, `try` or `match` and compares with `==` (or `is`).

## Review Focus

The five inputs no `am` test covered that are most likely to bite, most likely first. Each has its rows in the task
that owns it (the spec named them; this plan places them):

1. **A result carrying both spellings** (`commit_count` and `commitCount`, `full_suite` and `fullSuite`). Expected:
   the snake_case value wins unless it is `None`. Task 1, row `the snake case suite wins when both spellings are
   present` of `test_exploration_output_gate`; Task 2, row `the snake case count wins when both spellings are present`
   of `test_review_gate` (Task 2's "make it fail" step proves that row bites).
2. **`verification_gate` given `None` for `suite_cmds`.** Expected: a `TypeError`, not a verdict. Task 1,
   `test_a_suite_with_no_length_is_a_type_error`.
3. **A float count.** Expected: `3.0` is usable and renders as `3`; `-0.0` is zero commits; `inf` warns as `inf`.
   Task 2, rows `a whole float count is usable and renders without a tail`, `negative zero is zero commits`,
   `an infinite count warns as inf` of `test_review_gate`.
4. **`stale_branch_gate`, which `am` never tested.** Expected: `None` for no ref, a warning naming a ref. Task 2,
   `test_stale_branch_gate`.
5. **A dumped model rather than a hand-written dict reaching the gates, in both dump spellings.** Expected: a clean
   dump passes either way; a zero-commit dump blocks; an empty summary the model allowed is stopped. Task 3,
   `test_a_dumped_review_result_is_judged_by_the_review_gate` and
   `test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate`.

---

## The spec (prepended verbatim)

The whole spec follows, its headings moved down two levels so they nest under this one; nothing else differs.

---

### 03.1.4.3 workflow: the gates that judge a result — spec

Card `c386b8bf`, milestone 1 (inner rings) of phase 03, third subtask of story S4 (`22e2eb92`, "the model, the result
models and the gates"). Built on `cebc134`. Blocked by 03.1.4.2 (`c21cfc5c`, the result models, done).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>`,
with source paths under `src/agent_manager/` and test paths under `tests/`. Never edit, import or install it.

#### Intent

`am:steps/reducers.py` (468 lines, standard library only: `json`, `math`, `re`, `collections.abc.Mapping`; no file,
clock, network or environment) comes over with the 100 test functions of `am:tests/steps/test_reducers.py` (891 lines).
These are the gates that turn an agent phase's result into a verdict: `None` to pass, a `{"blocked", "detail"}` dict
(or, for the exploration gate, a `{"detail"}` dict) to stop, or a `{"warn"}` dict to go on with a warning.

Every public name keeps its name, signature, return values and every character of every verdict text. Three things
change, none of them behaviour:

1. **The home.** The file becomes `unlit/modules/workflow/application/logic/gates.py`. Its module name, which
   `plan_hash_gate_adapter.__module__` reports, is therefore `unlit.modules.workflow.application.logic.gates`.
2. **No `#` comments, contract-only docstrings** (card; *design* §3 line 60). `am`'s module docstring and several
   comments cite `task.js`, a sibling plugin, live incidents, `walk.bind_arguments`, `walk.gate_values`, `TASK`'s
   digest and decision labels (O7). They go; the new docstrings are fixed in B12.
3. **The tests are reshaped** to `docs/project/testing.md`: tables of `pytest.param` rows with ids, no private name
   imported, no `monkeypatch` of the module. Two `am` tests that call private helpers (`_is_integer`, `_js_text`) are
   proved through public gates instead; one test that lowered `MIN_SUMMARY_LENGTH` with `monkeypatch` is reshaped and
   leaves a finding (Finding 1).

The card also carries the five tests that 03.1.4.2's test map left for it (`docs/project/engine-test-map/test_results.md`,
Finding 1): the gates judging real dumps of `ReviewResult` and `ExploreResult`.

No text in `am:steps/reducers.py` names `am`, `brd`, `AM_` or `am-key:` (checked with
`grep -nwiE "am|brd|AM_[A-Z_]*|am-key" src/agent_manager/steps/reducers.py`: no match), so nothing is renamed
(*design* §5 lines 112-116). `the orchestrator`, `Ship`, `Review`, `allowNoVerification` and `verification.fullSuite`
stay as written.

#### Inherited constraints

| Constraint | Source |
|---|---|
| Code is brought over largely as it is; a move may reshape layout, never behaviour | card; *design* §6 lines 161-162 |
| `workflow` holds `steps/*` of `am` | *design* §6 line 146 |
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes behind a port | *design* §6 lines 138-140; card |
| Milestone 1 brings the pure parts, "the gates that judge an agent's result (`steps/reducers`)" among them | *design* §7 line 171 |
| The engine speaks as `unlit` in text a person, agent or repository sees | *design* §5 lines 112-116; card |
| No `#` comments; docstrings state the contract only | *design* §3 line 60; card |
| Tests are reshaped to this repository's tiers and shapes; no test reaches a private name; none skipped or xfailed | *design* §7 lines 177-181; card |
| The test map: every `am` test listed against its `unlit` proof, or `left` with a reason; an unproved behaviour is a finding | *design* §7 lines 186-191; card |
| `tests/scenario/` is frozen | *design* §7 line 192; card |
| `pydantic` only where the profile allows it; `pygents` and `grafo` not used | *design* §3 lines 57-59; card |
| No command, nothing wired into `unlit/cli/` or `unlit/bootstrap/` | card |
| Never loosen the profile, a guard, a gate or an existing test | card; `AGENTS.md` |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | card; *design* §3 lines 54-56, §7 lines 201-202 |

#### Placement (verified with `uv run xarch where`)

| Path | Part | What `xarch where` says that matters here |
|---|---|---|
| `unlit/modules/workflow/application/logic/gates.py` (new) | `application/logic/` of `workflow` | pure functions, one file per rule; may import its own `domain/`, `kernel/`, `kernel/logic/`; libraries: none; never the clock, `open`, `print`, `os.environ`, … ; holds functions, never a class |
| `tests/modules/workflow/application/logic/test_gates.py` (new) | unit tier | no I/O, no clock, no fakes; may import `workflow`'s `application/logic/` and `domain/`, `kernel/`, `kernel/logic/` |
| `docs/project/engine-test-map/test_reducers.md` (new) | documentation | named `<am test file name>.md`, as the sibling maps are |

Why one file: the gates are one rule, "what an agent phase's result is worth", and they share private helpers
(`_json`, `_field`, `_either_field`, `_js_text`, `_js_number`, `_is_integer`, `_plan_hash_of`). Splitting them would
force those helpers public or into copies. `domain/` cannot take them: it holds classes only (`parts.domain.holds`).
Nothing goes to `contract/`, `domain/published.py` or `kernel/`: no other module calls a gate in this milestone, and
the callers (`am`'s `bases.py`, `integration.py`, `workflow/integrate.py`, `workflow/task.py`, `steps/docs_commit.py`)
come with later cards.

A trial before writing this spec (the stripped source in `gates.py`, a test importing every public name and
`ReviewResult` from `unlit.modules.workflow.domain.results`, both files then removed) gave `uv run xarch check
--strict`: `OK: no violations`. So the unit test may build `ReviewResult` and `ExploreResult` (it imports
`workflow`'s `domain/`; it never imports `pydantic` itself), and the five carried tests live in `test_gates.py`.

##### Files

- Create `unlit/modules/workflow/application/logic/gates.py`.
- Create `tests/modules/workflow/application/logic/test_gates.py`.
- Create `docs/project/engine-test-map/test_reducers.md`.

No other file changes. In particular `docs/project/engine-test-map/test_results.md` (03.1.4.2's map) is not edited;
this card's map says where its five `left` tests went.

#### Behaviour

All public names are importable from `unlit.modules.workflow.application.logic.gates`. Each gate is total over its
content: malformed content gives a verdict, never an exception, with the two exceptions in B1 and B10
(`review_blockers_gate` on an `unresolved_blockers` that is truthy and has no iteration). In the texts below,
`—` is U+2014 (em dash), as in the source; `js(x)` and `json(x)` are the two renderings of B11.

##### B1. `verification_gate(suite_cmds: list[str], allow_no_verification: object, caller_provided: object) -> dict[str, str] | None` (`am:steps/reducers.py:30-59`)

- `None` when `len(suite_cmds) > 0`, whatever the other two arguments are.
- `None` when the list is empty and `allow_no_verification is True` (identity: `"true"`, `1`, `{}`, `"yes"` do not
  open it).
- Otherwise `{"blocked": "verification", "detail": HEAD + source + TAIL}` with
  - `HEAD` = `"no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run zero commands and still report success. "`
  - `source`, when `caller_provided` is truthy: `"The caller passed an empty verification.fullSuite; the orchestrator discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."`;
    otherwise `"Exploration found none in CLAUDE.md, the CI workflows, or the manifest."`
  - `TAIL` = `" Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed unverified on purpose."`
- The one shape a caller must respect: `suite_cmds` must have a length. `verification_gate(None, True, False)` raises
  `TypeError` (carried as is: `len(None)`).

##### B2. `MIN_SUMMARY_LENGTH = 60`, `PLACEHOLDER_SUMMARIES = frozenset({"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"})` (`:68-71`)

Public module constants, values unchanged.

##### B3. `exploration_output_gate(explore: object, provided_verification: object) -> dict[str, str] | None` (`:280-319`)

In order; the first that applies decides. No verdict of this gate has a `"blocked"` key.

1. `summary` = the `summary` field of `explore` (`None` if `explore` is not a mapping), any falsy value read as `""`,
   else `str(value)`, then stripped. When `len(summary) < 60` or `summary.lower()` is in `PLACEHOLDER_SUMMARIES`:
   `{"detail": "exploration summary is implausibly short/placeholder for real findings on a subtask: " + json(summary[:80])}`.
2. `full_suite` = `verification.full_suite`, or `verification.fullSuite` when the snake_case value is `None` or absent.
   When it is not a `list` (a string, a dict, a number, `None`, absent, or `verification` itself absent):
   `{"detail": "exploration did not return an array for verification.fullSuite"}`.
3. When `provided_verification` is truthy (a non-empty mapping, in practice): `want` = `json(provided.fullSuite or [])`
   (read with the camelCase key only), `got` = `json(full_suite)`. Different strings:
   `{"detail": f"exploration did not return the caller-provided verification.fullSuite unchanged (expected {want}, got {got})"}`;
   equal: `None`, and step 4 is skipped (an implausible list that matches exactly passes). Comparison is of the JSON
   text, so `[True]` and `[1]` differ.
4. When any entry is not a `str` or is shorter than 3 characters once stripped:
   `{"detail": "exploration's verification.fullSuite contains an implausible command: " + json(full_suite)}`.
   An empty list has no such entry and passes. An entry JSON cannot encode is rendered with `str`, never raised on.
5. Otherwise `None`.

An empty `provided_verification` mapping (`{}`) is falsy, so step 4, not step 3, applies (carried from `am`, which
records it as deliberate).

##### B4. `count_of(value: object) -> float | int` (`:162-170`)

- A `bool` → `nan`.
- An `int` or `float` → itself (including `nan`, `inf`, negatives and fractions).
- A `str` that is not blank once stripped → parsed with the JavaScript `Number()` decimal grammar
  `[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?` on the stripped text, as a `float`; text outside that
  grammar (`"1_0"`, `"٣"`, `"inf"`, `"Infinity"`, `"nan"`, `"0x10"`, `"1,0"`, `"three"`) → `nan`.
- Anything else (`None`, `""`, blank text, lists, dicts, bytes, complex, any object) → `nan`. Never `0`.

##### B5. `review_gate(review: object, branch: object, base_branch: object) -> dict[str, str] | None` (`:181-226`)

In order:

1. `porcelain` = the `porcelain` field, any falsy value read as `""`, else `js(value)`, stripped. Non-empty:
   `{"blocked": "tests", "detail": "worktree still dirty after review, so this subtask's commit would not contain this work (nothing was pushed):\n" + porcelain}`.
   This runs before the counts are read.
2. `raw_commit` = `commit_count`, or `commitCount` when the snake_case value is `None` or absent; `raw_tagged` likewise
   from `tagged_count` / `taggedCount`. Both go through `count_of`. When either result is not a whole finite number
   (not a `bool`; an `int`, or a `float` whose `is_integer()` is true):
   `{"warn": f"review did not report usable commit/trailer counts ({js(raw_commit)}/{js(raw_tagged)}) — Plan-Hash gate skipped"}`.
   A review that is not a mapping, or has neither spelling, warns `(null/null)`.
3. Commit count equal to zero (`0`, `0.0`, `-0.0`, `"0"`):
   `{"blocked": "implement", "detail": f"branch {branch} has no commits on top of {base_branch} — implementation produced nothing to ship."}`.
4. Tagged count below commit count:
   `{"blocked": "implement", "detail": f"only {js(tagged)} of {js(commit)} commits on {branch} carry their Plan-Hash trailer, so a future run would read this branch as stale and hard-reset it. Nothing was pushed. Do NOT re-run this subtask until the trailers are added (interactively, by a human) or the work is otherwise preserved."}`
   (counts parsed from `"3"` render as `3`, not `3.0`).
5. Otherwise `None` (more trailers than commits passes).

##### B6. `is_plan_hash(value: object) -> bool` (`:232-237`)

`True` only for a `str` that is exactly 8 characters of `[0-9a-f]`, matched in full (`"a1b2c3d4\n"` is `False`).

##### B7. `plan_hash_mismatch(recorded: object, reported: object) -> str | None`, `plan_hash_gate(recorded: object, reported: object) -> dict[str, str] | None` (`:247-266`)

- `plan_hash_mismatch`: `None` when either value is not a plan hash (B6) or they are equal; otherwise
  `f"review reported plan_hash {reported}, but docs_commit recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have changed after its trailers were written)."`
- `plan_hash_gate`: `None` when the mismatch is `None`, else `{"warn": <that text>}`. Never blocks.

##### B8. `stale_branch_gate(result: object) -> dict[str, str] | None` (`:269-277`)

`None` when the `preserved_ref` field is falsy or absent, or `result` is not a mapping; otherwise
`{"warn": f"branch held only commits of an older plan; preserved at {preserved} and recreated from the base"}`.
(`am` has no test of it; this card adds one, B13 test 20.)

##### B9. `verification_passed_gate`, `implement_blocked_gate` (`:330-377`)

- `verification_passed_gate(result: object) -> dict[str, str] | None`:
  - not a mapping → `{"blocked": "verification", "detail": f"no verification result to judge: the verify step returned {js(result)} instead of a result mapping, so nothing established that this subtask's tests are green."}`;
  - `result["passed"] is True` → `None` (identity: `"yes"` does not pass);
  - otherwise `{"blocked": "verification", "detail": d}` where `d` is `str(result.get("detail") or "").strip()`, or, when
    that is empty, `f"the verification suite did not pass and reported no detail (result: {json(dict(result))})"`.
- `implement_blocked_gate(result: object) -> dict[str, str] | None`:
  - not a mapping → `{"blocked": "implement", "detail": f"no implement result to judge: the implement phase returned {js(result)} instead of a result mapping, so nothing established that the coder finished its work."}`;
  - `result.get("blocked") is not True` → `None` (identity: `"true"`, `1`, `"yes"`, `["x"]` pass);
  - otherwise `{"blocked": "implement", "detail": d}`, `d` = the stripped `blocked_reason`, or
    `"the coder reported blocked: true but gave no reason"` when that is empty, blank or absent.

##### B10. `critic_blockers_gate`, `review_blockers_gate`, `plan_hash_gate_adapter` (`:388-468`)

- `critic_blockers_gate(result: object) -> dict[str, str] | None`:
  - not a mapping (including `None`, `True`, `0`, strings, lists, any object) →
    `{"blocked": "validation", "detail": "the validator returned nothing"}`;
  - `blockers` falsy or absent → `None`;
  - otherwise `{"blocked": "validation", "detail": r or "spec has unresolvable blockers"}`, `r` = the `reason` field,
    any falsy value read as `""`, else `js(value)`, stripped.
- `review_blockers_gate(result: object) -> dict[str, str] | None`:
  - not a mapping → `{"blocked": "review", "detail": "the review stage returned nothing"}`;
  - `unresolved_blockers` empty, `None` or absent → `None` (`findings` never gate);
  - otherwise `{"blocked": "review", "detail": f"review left {n} unresolved blocker(s): " + "; ".join(map(str, blockers))}`.
    Entries are rendered with Python `str`, not `js` (`{'a': 1}`, carried as is; Finding 3).
  - `unresolved_blockers` is read with `list(value or [])`: a string gives one blocker per character, a dict one per key,
    and a truthy value with no iteration (`5`, `True`) raises `TypeError` (carried as is; Finding 5, test 23).
- `plan_hash_gate_adapter(docs_commit: object = None, review: object = None) -> dict[str, str] | None`:
  `plan_hash_gate` of the two results' `plan_hash` fields, each read as `None` when the result is not a mapping. Both
  parameters default to `None`, so a call with no arguments passes. It stays a module-level function (not a closure,
  not a method): `plan_hash_gate_adapter.__module__ == "unlit.modules.workflow.application.logic.gates"` and
  `__qualname__ == "plan_hash_gate_adapter"`, because a later card's declared workflow names it by module and qualname.

##### B11. The private helpers (kept private, proved only through public names)

- `_json(value)`: `json.dumps(value, separators=(",", ":"), default=str)`.
- `_field(mapping, name)`, `_either_field(mapping, snake, camel)`: as in `:83-100`.
- `_js_number(text)`, `_JS_DECIMAL`: as in `:107-115`.
- `_is_integer(value)`: `False` for a `bool`; `True` for an `int`; `value.is_integer()` for a `float` (so `False` for
  `nan` and `inf`); else `False`.
- `_js_text(value)`: `None` → `"null"`, `True` → `"true"`, `False` → `"false"`, a `str` as is, a `float` `nan` →
  `"NaN"`, a whole `float` → its `int` text (`3.0` → `"3"`), another `float` → `str` (`inf` → `"inf"`, Finding 2), an
  `int` → `str`, anything else → `_json`.
- `_PLAN_HASH`, `_plan_hash_of(result)`: as in `:232` and `:444-452`.

No test imports any of them (`private-imports` guard).

##### B12. Module text

- No `#` comment anywhere in `gates.py` or `test_gates.py`.
- Module docstring: `"""The gates that judge an agent phase's result: None to pass, a verdict dict to stop, or a warn dict to go on."""`
- Docstrings, contract only, one per function:

| Name | Docstring |
|---|---|
| `verification_gate` | ``None`` when a suite exists or the opt-out is exactly ``True``, else a blocked verdict. |
| `count_of` | The reported count, or ``nan``, never zero, when it is unusable. |
| `review_gate` | ``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the counts are unusable. |
| `is_plan_hash` | ``True`` only for a ``str`` of exactly 8 lowercase hex characters. |
| `plan_hash_mismatch` | The warning text, or ``None`` when either hash is unusable or they agree. |
| `plan_hash_gate` | ``{"warn": ...}`` when the reported hash differs from the recorded one, else ``None``; it never blocks. |
| `stale_branch_gate` | ``{"warn": ...}`` naming the preserved ref when the result carries one, else ``None``. |
| `exploration_output_gate` | ``None`` when the explore result is plausible, else a verdict with a detail. |
| `verification_passed_gate` | ``None`` when the suite passed, else a blocked verdict. |
| `implement_blocked_gate` | ``None`` when the coder was not blocked, else a blocked verdict. |
| `critic_blockers_gate` | ``None`` when the critic found no blockers, else a blocked verdict; a result that is not a mapping is a block. |
| `review_blockers_gate` | ``None`` when the reviewer left nothing open, else a blocked verdict; a result that is not a mapping is a block. |
| `plan_hash_gate_adapter` | ``plan_hash_gate`` over the ``plan_hash`` of the docs-commit and review results; a missing result passes. |
| `_json`, `_field`, `_either_field`, `_js_number`, `_is_integer`, `_js_text`, `_plan_hash_of` | the first line of `am`'s docstring, with any name of `am`'s other files removed (for `_plan_hash_of`: "The ``plan_hash`` field of a result, or ``None`` when it is not a mapping.") |

##### Error paths

- No other gate raises on content: a non-mapping, an absent key, a wrong type, a value JSON cannot encode, `nan`, a bytes
  value all give a verdict or `None`.
- The only raises are B1's `TypeError` for a `suite_cmds` with no length and B10's `TypeError` for a truthy
  `unresolved_blockers` with no iteration (`5`).

#### B13. Tests (`tests/modules/workflow/application/logic/test_gates.py`)

Every test is **unit tier**: each calls a pure function of `application/logic/` and compares its answer, with no I/O,
clock, fake or port; that is the tier `xarch where` gives this path (testing.md §1, §3.1). The five carried tests
(test 22) also build `ReviewResult` / `ExploreResult` from `workflow`'s `domain/`: still building a value and asking a
pure rule, so still unit.

Shape (testing.md §5.2-5.3, §8.2, and the sibling `test_result_model.py`): bare `def test_...`; a table is
`pytest.mark.parametrize` whose rows are each `pytest.param(..., id="<the outcome as a sentence>")`; a table is named
for its rule (`test_review_gate`), a standalone test for its outcome; a table's body has no `if`, `for`, `while`,
`try` or `match` and compares with `==` (or `is`); imports only from `unlit.modules.workflow.application.logic.gates`
and `unlit.modules.workflow.domain.results`, plus `math` and `pytest`; no private name; no `monkeypatch`.

Module-level helpers in the test file (public names, no leading `_`):

- `REAL_SUMMARY`: `am:tests/steps/test_reducers.py:79-83`, verbatim. `REAL_VERIFICATION = {"fullSuite": ["uv run pytest tests/unit -q", "uv run ruff check ."]}`.
- `SHORT = "exploration summary is implausibly short/placeholder for real findings on a subtask: "`,
  `NOT_AN_ARRAY = {"detail": "exploration did not return an array for verification.fullSuite"}`,
  `IMPLAUSIBLE = "exploration's verification.fullSuite contains an implausible command: "`.
- `NO_SUITE_FROM_EXPLORATION`, `NO_SUITE_FROM_CALLER`: the two full verdict dicts of B1.
- `BRANCH = "task-42"`, `BASE = "main"`, `clean(**overrides)` → `{"porcelain": "", "commitCount": 3, "taggedCount": 3}` updated.
- `NO_COMMITS = {"blocked": "implement", "detail": "branch task-42 has no commits on top of main — implementation produced nothing to ship."}`;
  `untagged(tagged, commits)` → the B5 step 4 verdict for `BRANCH`; `unusable(text)` → `{"warn": f"review did not report usable commit/trailer counts ({text}) — Plan-Hash gate skipped"}`;
  `dirty(text)` → the B5 step 1 verdict.
- `drift(recorded, reported)` → the B7 text. `implement(blocked, blocked_reason=None)` → the dict of
  `am:tests/steps/test_reducers.py:722-730`.
- `CLEAN_REVIEW`: `am:tests/test_results.py:588-596`, verbatim. `CRITIC_SUMMARY`: `am:tests/steps/test_reducers.py:574-577`.

The tests, with their rows. Each row names the `am` test it carries as `am:<line>` (the map is built from these):

1. `test_verification_gate` — table `suite_cmds, allow, caller_provided, verdict`; body `assert verification_gate(suite_cmds, allow, caller_provided) == verdict`. Rows:
   `["npm test"], None, False → None` (30); `[], None, False → NO_SUITE_FROM_EXPLORATION` (34, 65); `[], None, True → NO_SUITE_FROM_CALLER` (40, 65);
   `[], True, False → None` (49); `[], "true" | 1 | {} | "yes", False → NO_SUITE_FROM_EXPLORATION`, four rows (54);
   `["uv run pytest"], False, True → None` and `["uv run pytest"], None, None → None` (59).
2. `test_a_suite_with_no_length_is_a_type_error` — `pytest.raises(TypeError)` on `verification_gate(None, True, False)` (added, B1).
3. `test_exploration_output_gate` — table `explore, provided, verdict`; body `assert exploration_output_gate(explore, provided) == verdict`. Rows:
   - real summary and `REAL_VERIFICATION`, `None` → `None` (87);
   - `{"summary": "test", "verification": {"fullSuite": ["a"]}}` → `{"detail": SHORT + '"test"'}` (92);
   - each of `"todo"`, `"TBD"`, `"n/a"`, `"None"`, `"placeholder"` with `REAL_VERIFICATION` → `SHORT + json(word)`, five rows (99);
   - `"x" * 60` → `None`; `"x" * 59` → `SHORT + json("x" * 59)` (127);
   - `"  todo  "` → `SHORT + '"todo"'` (142); `" " * 100` → `SHORT + '""'` (149);
   - `None`, `{}`, `{"summary": None}` → `SHORT + '""'`; `{"summary": 7}` → `SHORT + '"7"'` (155);
   - real summary, `verification` `{}` → `NOT_AN_ARRAY` (160); real summary, no `verification` key → `NOT_AN_ARRAY` (210);
   - `fullSuite` `"uv run pytest"`, `{"0": "uv run pytest"}`, `3`, `None` → `NOT_AN_ARRAY`, four rows (216); the same four under `full_suite` (700);
   - provided `{"fullSuite": ["make test", "make lint"]}` and the same list returned → `None` (165); `["a"]` returned →
     `{"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged (expected ["make test","make lint"], got ["a"])'}` (171);
   - provided `{"fullSuite": ["a"]}`, `["a"]` returned → `None` (180);
   - provided `{"note": "none found"}`, `[]` returned → `None`; `REAL_VERIFICATION` returned → `(expected [], got ["uv run pytest tests/unit -q","uv run ruff check ."])` (188);
   - provided `{"fullSuite": [1]}`, `[True]` returned → `(expected [1], got [true])` (201);
   - `["a"]`, no provided → `IMPLAUSIBLE + '["a"]'` (225);
   - `["uv run pytest", bad]` for `bad` in `3`, `None`, `["uv run pytest"]`, `"  x  "`, `""` → `IMPLAUSIBLE + json(list)`, five rows (234);
   - `[]` → `None` (248);
   - provided `{}`: `REAL_VERIFICATION` → `None`; `["a"]` → `IMPLAUSIBLE + '["a"]'` (256);
   - `full_suite` `["uv run pytest", "uv run ruff check ."]` → `None` (691); `full_suite` `["a"]` → `IMPLAUSIBLE + '["a"]'` (707);
   - added: `{"full_suite": ["uv run pytest"], "fullSuite": ["a"]}` → `None` (snake_case wins when both are present).
4. `test_an_entry_json_cannot_encode_still_gets_a_verdict` — `fullSuite: [object()]`; asserts the detail starts with
   `IMPLAUSIBLE` and the result has only the key `detail` (241; the rendered object holds an address, so no equality).
5. `test_a_placeholder_word_is_refused_in_any_case_and_padding` — table `word`, eight rows, one per member of
   `PLACEHOLDER_SUMMARIES`; body three asserts: the gate's answer for `word`, `word.upper()` and `f"  {word}  "`
   equals `{"detail": SHORT + json(<the stripped spelling>)}` (106, reshaped; Finding 1).
6. `test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor` — `PLACEHOLDER_SUMMARIES` equals the
   eight-word set of B2, and `max(map(len, PLACEHOLDER_SUMMARIES)) < MIN_SUMMARY_LENGTH == 60` (106, 127; Finding 1).
7. `test_count_of` — table `value, count`; body `assert count_of(value) == count`. Rows: `3 → 3`, `0 → 0`, `-2 → -2`,
   `1.5 → 1.5` (273); `"3"`, `" 3 "`, `"3.0"`, `"+3"`, `"\t3\n"` → `3`, `"1e3" → 1000` (278, 282); added `math.inf → math.inf`, `".5" → 0.5`.
8. `test_an_unusable_count_is_nan_never_zero` — table `value`; body `assert math.isnan(count_of(value))`. Rows: `None`,
   `""`, `"   "`, `"three"`, `[]`, `{}`, `object()`, `b"3"`, `3j` (291); `True`, `False` (299); `"1_0"`, `"٣"`, `"inf"`,
   `"Infinity"`, `"nan"`, `"0x10"`, `"1,0"` (307).
9. `test_review_gate` — table `review, verdict`; body `assert review_gate(review, BRANCH, BASE) == verdict`. Rows:
   - `clean() → None` (352); `porcelain=" M src/a.js" → dirty("M src/a.js")` (356);
   - porcelain `"\n"`, `"   "`, `"\t\n "`, `""` → `None`, four rows (365);
   - `{"porcelain": "?? new.js", "commitCount": 0, "taggedCount": 0} → dirty("?? new.js")` (371);
   - porcelain `0`, `False`, `None` → `None`; `5 → dirty("5")`; `["?? a"] → dirty('["?? a"]')` (380);
   - `commitCount=0, taggedCount=0 → NO_COMMITS` (389); `3/2 → untagged(2, 3)` (395); `3/4 → None` (403);
   - unusable, ten rows (424): `commitCount` `None → unusable("null/3")`, `"" → "/3"`, `"three" → "three/3"`, `1.5 → "1.5/3"`,
     `True → "true/3"`, `"1_0" → "1_0/3"`; `taggedCount` `None → "3/null"`, `nan → "3/NaN"`, `True → "3/true"`, `[] → "3/[]"`;
   - `{"commitCount": None, "taggedCount": True} → unusable("null/true")` (434);
   - `None`, `{}`, `{"porcelain": ""}`, `"x"`, `["x"]`, `7` → `unusable("null/null")`, six rows (440, 685);
   - `"3"/"3" → None`; `"3"/"2" → untagged(2, 3)` (448, 456); `"0"/"0" → NO_COMMITS` (463);
   - snake_case `{"porcelain": "", "commit_count": 3, "tagged_count": 3} → None` (664); `0/0 → NO_COMMITS` (671); `3/2 → untagged(2, 3)` (679);
   - added, for `_is_integer` and `_js_text` (313, 325): `commitCount=3.0, taggedCount=2 → untagged(2, 3)`;
     `commitCount=-0.0, taggedCount=0 → NO_COMMITS`; `commitCount=math.inf → unusable("inf/3")` (Finding 2);
     `commitCount=False → unusable("false/3")`;
   - added: `{"porcelain": "", "commit_count": 3, "commitCount": 0, "tagged_count": 3} → None` (snake_case wins).
10. `test_is_plan_hash` — table `value, answer`; body `assert is_plan_hash(value) is answer`. Rows: `"a1b2c3d4"`,
    `"00000000"`, `"ffffffff"`, `"01234567"` → `True` (476); `"A1B2C3D4"`, `"a1b2c3d"`, `"a1b2c3d4e"`, `"a1b2c3g4"`, `""`,
    `"  a1b2c3d4"`, `"a1b2c3d4 "`, `None`, `12345678`, `b"a1b2c3d4"`, `["a1b2c3d4"]` → `False` (496); `"a1b2c3d4\n" → False` (500).
11. `test_plan_hash_mismatch` — table `recorded, reported, warning`; body `==`. Rows: equal → `None` (507);
    `"a1b2c3d4", "ffffffff" → drift("a1b2c3d4", "ffffffff")` (511); the seven unusable pairs of `am:530` → `None` (530).
12. `test_plan_hash_gate` — table `recorded, reported, verdict`: equal → `None`; `None, "a1b2c3d4" → None`;
    `"a1b2c3d4", "ffffffff" → {"warn": drift(...)}` (536).
13. `test_plan_hash_gate_adapter` — table `docs_commit, review, verdict`; body `==`. Rows:
    `{"plan_hash": "aaaaaaaa", "backfilled": 0}` with review `{"plan_hash": "aaaaaaaa"}` → `None`, with `"bbbbbbbb"` → `{"warn": drift("aaaaaaaa", "bbbbbbbb")}`, `None, None → None` (783);
    `{"plan_hash": "a1b2c3d4"}`, `{"plan_hash": "ffffffff", "porcelain": ""}` → `{"warn": drift("a1b2c3d4", "ffffffff")}` (793);
    each of `None`, `{}`, `"docs_commit"`, `7`, `[{"plan_hash": "a1b2c3d4"}]` as `docs_commit` and, separately, as `review`, the other being `{"plan_hash": "a1b2c3d4"}` → `None`, ten rows (802);
    `{"plan_hash": "c6864f95"}`, `{"porcelain": "", "commitCount": 5, "taggedCount": 5, "plan_hash": "dfcfe3a2"}` → `{"warn": drift("c6864f95", "dfcfe3a2")}` (832).
14. `test_the_plan_hash_adapter_passes_with_no_arguments` — `plan_hash_gate_adapter() is None` (807).
15. `test_the_plan_hash_adapter_is_named_by_its_module_and_qualname` — `__module__ == "unlit.modules.workflow.application.logic.gates"`, `__qualname__ == "plan_hash_gate_adapter"` (783, the `__module__` assertion).
16. `test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed` — the A4 review of `am:813-829`:
    `review_blockers_gate(review) is None`, `review_gate(review, "a4", "main") is None`,
    `plan_hash_gate_adapter({"plan_hash": "c6864f95"}, review) is None` (813); and `review_gate` on the review of
    `am:833` is `None` (832).
17. `test_verification_passed_gate` — table `result, verdict`: `{"passed": True, "verified": [], "detail": ""} → None` (543);
    red with detail `"verification failed: uv run pytest — 1 failed"` → `{"blocked": "verification", "detail": <that>}` (547);
    `{"passed": "yes", "verified": [], "detail": ""}` → `{"blocked": "verification", "detail": 'the verification suite did not pass and reported no detail (result: {"passed":"yes","verified":[],"detail":""})'}` (555);
    `None → {"blocked": "verification", "detail": "no verification result to judge: the verify step returned null instead of a result mapping, so nothing established that this subtask's tests are green."}` (563);
    added: `{"passed": False, "detail": "  red  "} → detail "red"`; `["x"]` → the not-a-mapping detail with `["x"]`.
18. `test_implement_blocked_gate` — table `result, verdict`: `implement(False) → None` (733);
    `implement(True, "the baseline suite was already red: 3 failed")` → that detail (737);
    `implement(True, "  plan hash unavailable \n")` → `"plan hash unavailable"` (747);
    `implement(True, x)` for `None`, `""`, `"   "`, `"\n\t "` → `"the coder reported blocked: true but gave no reason"`, four rows (753);
    `{"blocked": True}` → the same (759); `implement(x, "ignored")` for `"true"`, `1`, `"yes"`, `["x"]` → `None`, four rows (766);
    `implement(False, "was blocked earlier") → None` (772);
    `None`, `"blocked"`, `["blocked"]`, `7`, `True` → the not-a-mapping verdict with `null`, `blocked`, `["blocked"]`, `7`, `true`, five rows (777).
19. `test_critic_blockers_gate` — table `result, verdict`: `{"blockers": False, "reason": None, "summary": CRITIC_SUMMARY} → None` (580);
    blockers with reason `"the spec contradicts section 4 of the design"` → that detail (585);
    reason `None`, `""`, `"   "`, `"\n\t "`, `False`, `0` → `"spec has unresolvable blockers"`, six rows (598); `{"blockers": True}` → the same (607);
    `None` → `"the validator returned nothing"` (612); `"blockers"`, `["blockers"]`, `7`, `0`, `True`, `object()` → the same, six rows (623);
    blockers `1`, `"yes"`, `["one"]`, `{"a": 1}`, `0.5`, `-1` with reason `None` → `"spec has unresolvable blockers"`, six rows (631);
    blockers `False`, `0`, `""`, `None`, `[]`, `{}` with reason `"ignored"` → `None`, six rows (637);
    `{"summary": CRITIC_SUMMARY} → None` (641); reason `{"missing": ["step 4"]}` → `'{"missing":["step 4"]}'` (647); reason `True` → `"true"` (652).
20. `test_stale_branch_gate` (added; `am` has none) — table `result, verdict`: `None`, `{}`, `{"preserved_ref": ""}`,
    `{"preserved_ref": None}`, `"refs/x"` → `None`; `{"preserved_ref": "refs/preserved/task-42"}` →
    `{"warn": "branch held only commits of an older plan; preserved at refs/preserved/task-42 and recreated from the base"}`.
21. `test_review_blockers_gate` — table `result, verdict`: `{"unresolved_blockers": []} → None` (843);
    two blockers → `"review left 2 unresolved blocker(s): tests assert the mock; no error path"` (847);
    `None`, `["x"]`, `"x"`, `7`, `True` → `"the review stage returned nothing"` (857, 865);
    `{}`, `{"unresolved_blockers": None}`, `{"findings": ["x"]}` → `None` (873);
    `["x"]` → `"review left 1 unresolved blocker(s): x"` (879); `[1, {"a": 1}]` → `"review left 2 unresolved blocker(s): 1; {'a': 1}"` (886, Finding 3).
22. The five carried from `am:tests/test_results.py`, as two tables:
    - `test_a_dumped_review_result_is_judged_by_the_review_gate` — table `dumped, verdict`; body
      `assert review_gate(dumped, "m2/task-x", "master") == verdict`. Rows:
      `ReviewResult(**CLEAN_REVIEW).model_dump(by_alias=True) → None` (`test_results.py:599`);
      `ReviewResult(**CLEAN_REVIEW).model_dump() → None` (`:605`; that the plain dump has `commit_count` and not
      `commitCount` is already proved by 03.1.4.2's `test_a_plain_dump_names_every_field_in_snake_case`);
      `ReviewResult(**{**CLEAN_REVIEW, "commit_count": 0}).model_dump(by_alias=True) →
      {"blocked": "implement", "detail": "branch m2/task-x has no commits on top of master — implementation produced nothing to ship."}` (`:615`).
    - `test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate` — table `dumped, verdict`; body
      `assert exploration_output_gate(dumped, None) == verdict`. Rows: an `ExploreResult(refused=False, reason=None,
      summary=REAL_SUMMARY, verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[]))` dumped
      by alias → `None` (`:632`; `REAL_SUMMARY` is over 60 characters); the same with `refused=True`,
      `reason="refused to explore"`, `summary=""` → `{"detail": SHORT + '""'}` (`:645`). Plus a plain (not by alias)
      dump of the first → `None` (added: the snake_case `full_suite` is read too).

23. `test_unresolved_blockers_with_no_iteration_is_a_type_error` (added) — `pytest.raises(TypeError)` on
    `review_blockers_gate({"unresolved_blockers": 5})`; pins the carried raise of B10 (Finding 5).

##### Out of the test file

No test reaches `_is_integer` or `_js_text`; their two `am` tests (313, 325) are `left`, each case proved by a row named
in test 9, 17 or 18.

#### The test map (`docs/project/engine-test-map/test_reducers.md`)

Same format as `docs/project/engine-test-map/test_results.md`: a title (`# Test map: \`am\` \`tests/steps/test_reducers.py\``),
a source line (`am` at `74cc2a0`, `tests/steps/test_reducers.py`, testing `src/agent_manager/steps/reducers.py`, card
`c386b8bf`), then `## Findings`, then `## Where each class went` (every public and private name of
`am:steps/reducers.py` → `unlit/modules/workflow/application/logic/gates.py`), then `## Tests`, a table
`am test | verdict | unlit test | note` with exactly 100 rows, one per `def test_` of `am:tests/steps/test_reducers.py`
(a parametrized `am` test is one row, citing the `unlit` rows that carry it), each named `name:line`. `G` stands for
`tests/modules/workflow/application/logic/test_gates.py`. Verdicts: `moved` (one standalone test), `reshaped` (table
rows, cited as `G::test_x[row id]`), `left` (with the reason and the rows that prove its behaviour). Then a
`## Carried from test_results.py` table with the five `am:tests/test_results.py` tests (599, 605, 615, 632, 645) and
their rows of test 22, and a final `added` block listing the added rows and tests 20 and 23.

Findings (written at the top of the map):

1. **The placeholder words are not reachable at the shipped floor.** Every word of `PLACEHOLDER_SUMMARIES` is shorter
   than `MIN_SUMMARY_LENGTH` (60), so the length half of the check rejects each before the placeholder half is asked.
   `am:106` proved the placeholder half by lowering the floor to 0 with `monkeypatch`; `unlit` does not rewrite the
   module's constants in a test. The reshaped tests (5, 6) prove each word is refused in any case and padding, and pin
   the set and the floor; deleting the placeholder half of the condition would not fail them.
2. **An infinite count renders as `inf`, not JavaScript's `Infinity`**, in the unusable-counts warning
   (`(inf/3)`). Carried as is and pinned by a row of test 9; `am` has no test of it.
3. **`review_blockers_gate` renders non-string blockers with Python `str`** (`{'a': 1}`), unlike
   `critic_blockers_gate`, which renders JSON-style. Carried as is, pinned by `am:886`'s row.
5. **`review_blockers_gate` raises `TypeError` on a truthy `unresolved_blockers` with no iteration** (`5`, `True`),
   unlike every other gate on content. Carried as is, pinned by test 23; `am` has no test of it.
4. **The five tests 03.1.4.2's map left for this card** are carried (test 22). `test_results.md`, Finding 1 and its
   five `left` rows are not edited (another card's file); this map is where they now point.

#### Hand-off to the planner

**Global constraints** (copy verbatim): gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`;
no `#` comments; contract-only docstrings as in B12; no test imports a name starting with `_`; no `monkeypatch`, skip or
xfail; the test file never imports `pydantic`; no edit under `tests/scenario/`, to the profile, to
`tests/architecture/test_rules.py` or to `docs/project/engine-test-map/test_results.md`; no wiring into `unlit/cli/` or
`unlit/bootstrap/`; every verdict text byte for byte as in B1-B10 (the dash is U+2014).

**Suggested tasks** (each ends green on all three gates):

1. `gates.py` with B1-B12, and `test_gates.py` tests 1-8 (verification and exploration gates, `count_of`). Every
   public name must be reached by some test before `xarch check --strict` passes, so this task also adds a first row of
   each of tables 9-21 if the strict check reports the file's other functions unreached; later tasks fill the rest.
2. Tests 9-16 and 20 (review gate, plan hash, stale branch).
3. Tests 17-19, 21, 22 and 23 (the phase gates and the five carried tests).
4. `docs/project/engine-test-map/test_reducers.md`: 100 rows, the carried five, the added block, Findings 1-5. Count
   the rows against `grep -c "^def test_" tests/steps/test_reducers.py` in the `am` checkout (100).

**Review focus** (inputs no `am` test covered, most likely to bite first):

1. A result carrying both spellings (`commit_count` and `commitCount`, `full_suite` and `fullSuite`): the snake_case
   value wins unless it is `None` (rows added to tests 3 and 9).
2. `verification_gate` given `None` for `suite_cmds`: a `TypeError`, not a verdict (test 2).
3. A float count: `3.0` is usable and renders as `3`; `-0.0` is zero commits; `inf` warns as `inf` (rows of test 9).
4. `stale_branch_gate`, which `am` never tested (test 20).
5. A dumped model rather than a hand-written dict reaching the gates, in both dump spellings (test 22).

#### Out of scope

- The callers of the gates: the declared workflows `TASK` and `INTEGRATE`, `walk` (gate binding), `bases.py`,
  `integration.py`, `steps/docs_commit.py` (which records the plan hash and the preserved ref): story S5 (`849b7224`)
  and milestones 4 and 5.
- The result models and `resolve_result_model`: 03.1.4.2 (`c21cfc5c`), done. The workflow model `phases.py`:
  03.1.4.1 (`a7d41c09`), done.
- Any `contract/`, `domain/published.py` or `kernel/` entry; any command; any wiring into `unlit/cli/` or
  `unlit/bootstrap/`.
- Any change to the gates' behaviour, including Findings 2 and 3 (carried as is; a fix, if wanted, is its own change
  after the phase, *design* §3 lines 64-65).
- Any edit under `tests/scenario/`, to the profile, to a guard, or to another card's test map.

#### Done when

- `unlit/modules/workflow/application/logic/gates.py` defines B1-B12 and nothing else.
- `tests/modules/workflow/application/logic/test_gates.py` holds tests 1-23, all passing, none skipped or xfailed,
  none importing a private name, none using `monkeypatch`.
- `docs/project/engine-test-map/test_reducers.md` lists all 100 `am` tests, the five carried ones, the added tests,
  and Findings 1-5.
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are all green.

---

## File structure

| Path | Task | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/logic/gates.py` (new) | 1 | every gate, its two constants and its private helpers (spec B1-B12) |
| `tests/modules/workflow/application/logic/test_gates.py` (new) | 1, 2, 3 | spec tests 1-8 (Task 1), 9-16 and 20 (Task 2), 17-19 and 21-23 (Task 3) |
| `docs/project/engine-test-map/test_reducers.md` (new) | 4 | where each of `am`'s 100 tests went, the five carried, the added tests, Findings 1-5 |

`tests/modules/workflow/application/logic/__init__.py` already exists (03.1.4.2). No other file changes.

`uv run xarch where unlit/modules/workflow/application/logic/gates.py` says: `application/logic/` of `workflow`, pure
functions, may import its own `domain/`, `kernel/`, `kernel/logic/`, no library. `uv run xarch check --strict` fails
with `weak: ... gates.py: a file of logic/ of modules/workflow that no unit test reaches` until `test_gates.py` exists,
which is why Task 1 writes the module and its first tests together.

---

### Task 1: the gates module, and the tests of the verification and exploration gates and `count_of`

**Files:**
- Create: `unlit/modules/workflow/application/logic/gates.py`
- Test: `tests/modules/workflow/application/logic/test_gates.py` (create)

**Interfaces:**
- Consumes: nothing from this plan; the standard library only.
- Produces: from `unlit.modules.workflow.application.logic.gates`:
  `verification_gate(suite_cmds: list[str], allow_no_verification: object, caller_provided: object) -> dict[str, str] | None`;
  `MIN_SUMMARY_LENGTH = 60`; `PLACEHOLDER_SUMMARIES: frozenset[str]` (eight words);
  `count_of(value: object) -> float | int`;
  `review_gate(review: object, branch: object, base_branch: object) -> dict[str, str] | None`;
  `is_plan_hash(value: object) -> bool`;
  `plan_hash_mismatch(recorded: object, reported: object) -> str | None`;
  `plan_hash_gate(recorded: object, reported: object) -> dict[str, str] | None`;
  `stale_branch_gate(result: object) -> dict[str, str] | None`;
  `exploration_output_gate(explore: object, provided_verification: object) -> dict[str, str] | None`;
  `verification_passed_gate(result: object) -> dict[str, str] | None`;
  `implement_blocked_gate(result: object) -> dict[str, str] | None`;
  `critic_blockers_gate(result: object) -> dict[str, str] | None`;
  `review_blockers_gate(result: object) -> dict[str, str] | None`;
  `plan_hash_gate_adapter(docs_commit: object = None, review: object = None) -> dict[str, str] | None`.
  Tasks 2 and 3 test the ones this task's tests do not reach. The test file's module-level names
  `REAL_SUMMARY`, `REAL_VERIFICATION`, `SHORT`, `NOT_AN_ARRAY`, `IMPLAUSIBLE` are used again by Task 3.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_gates.py` with exactly this content (spec tests 1-8, with the
Review Focus row "the snake case suite wins when both spellings are present" at the end of test 3's table):

```python
import math

import pytest

from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    exploration_output_gate,
    verification_gate,
)

REAL_SUMMARY = (
    "graph_canvas.js renderEdges (lines 228-253) needs a transparent hit-path emitted "
    "before the visible path, per issue #1296; graph_shell.css needs the matching "
    "cursor rule."
)
REAL_VERIFICATION = {"fullSuite": ["uv run pytest tests/unit -q", "uv run ruff check ."]}

SHORT = "exploration summary is implausibly short/placeholder for real findings on a subtask: "
NOT_AN_ARRAY = {"detail": "exploration did not return an array for verification.fullSuite"}
IMPLAUSIBLE = "exploration's verification.fullSuite contains an implausible command: "

NO_SUITE_HEAD = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask "
    "— Ship would run zero commands and still report success. "
)
NO_SUITE_TAIL = (
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed unverified on purpose."
)
NO_SUITE_FROM_EXPLORATION = {
    "blocked": "verification",
    "detail": NO_SUITE_HEAD + "Exploration found none in CLAUDE.md, the CI workflows, or the manifest." + NO_SUITE_TAIL,
}
NO_SUITE_FROM_CALLER = {
    "blocked": "verification",
    "detail": NO_SUITE_HEAD
    + "The caller passed an empty verification.fullSuite; the orchestrator discovers these from origin/<baseBranch>, "
    "so check that the base branch actually documents its test commands."
    + NO_SUITE_TAIL,
}


@pytest.mark.parametrize("suite_cmds, allow, caller_provided, verdict", [
    pytest.param(["npm test"], None, False, None, id="a discovered suite proceeds"),
    pytest.param([], None, False, NO_SUITE_FROM_EXPLORATION, id="an empty suite from exploration is a hard stop"),
    pytest.param([], None, True, NO_SUITE_FROM_CALLER, id="an empty suite from the caller names the caller"),
    pytest.param([], True, False, None, id="the opt-out exactly true lets an empty suite through"),
    pytest.param([], "true", False, NO_SUITE_FROM_EXPLORATION, id="the text true does not open the gate"),
    pytest.param([], 1, False, NO_SUITE_FROM_EXPLORATION, id="one does not open the gate"),
    pytest.param([], {}, False, NO_SUITE_FROM_EXPLORATION, id="an empty dict does not open the gate"),
    pytest.param([], "yes", False, NO_SUITE_FROM_EXPLORATION, id="the text yes does not open the gate"),
    pytest.param(["uv run pytest"], False, True, None, id="a suite proceeds though the opt-out is false and the caller provided"),
    pytest.param(["uv run pytest"], None, None, None, id="a suite proceeds though the other two are none"),
])
def test_verification_gate(suite_cmds, allow, caller_provided, verdict):
    assert verification_gate(suite_cmds, allow, caller_provided) == verdict


def test_a_suite_with_no_length_is_a_type_error():
    with pytest.raises(TypeError):
        verification_gate(None, True, False)


@pytest.mark.parametrize("explore, provided, verdict", [
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, None, None,
                 id="a real summary and a plausible suite pass"),
    pytest.param({"summary": "test", "verification": {"fullSuite": ["a"]}}, None, {"detail": SHORT + '"test"'},
                 id="the placeholder output is caught as a short summary"),
    pytest.param({"summary": "todo", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"todo"'},
                 id="todo is caught"),
    pytest.param({"summary": "TBD", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"TBD"'},
                 id="TBD is caught"),
    pytest.param({"summary": "n/a", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"n/a"'},
                 id="n/a is caught"),
    pytest.param({"summary": "None", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"None"'},
                 id="the word None is caught"),
    pytest.param({"summary": "placeholder", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"placeholder"'},
                 id="placeholder is caught"),
    pytest.param({"summary": "x" * 60, "verification": REAL_VERIFICATION}, None, None,
                 id="a summary of sixty characters passes"),
    pytest.param({"summary": "x" * 59, "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"' + "x" * 59 + '"'},
                 id="a summary of fifty-nine characters is short"),
    pytest.param({"summary": "  todo  ", "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '"todo"'},
                 id="a padded word is stripped before it is quoted"),
    pytest.param({"summary": " " * 100, "verification": REAL_VERIFICATION}, None, {"detail": SHORT + '""'},
                 id="a long blank summary is short once stripped"),
    pytest.param(None, None, {"detail": SHORT + '""'}, id="no explore result is a short summary"),
    pytest.param({}, None, {"detail": SHORT + '""'}, id="an empty explore result is a short summary"),
    pytest.param({"summary": None}, None, {"detail": SHORT + '""'}, id="a none summary is a short summary"),
    pytest.param({"summary": 7}, None, {"detail": SHORT + '"7"'}, id="a number summary is rendered as text"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {}}, None, NOT_AN_ARRAY,
                 id="a verification without a suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY}, None, NOT_AN_ARRAY, id="no verification at all is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": "uv run pytest"}}, None, NOT_AN_ARRAY,
                 id="a string suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": {"0": "uv run pytest"}}}, None, NOT_AN_ARRAY,
                 id="a dict suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": 3}}, None, NOT_AN_ARRAY,
                 id="a number suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": None}}, None, NOT_AN_ARRAY,
                 id="a none suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": "uv run pytest"}}, None, NOT_AN_ARRAY,
                 id="a snake case string suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": {"0": "uv run pytest"}}}, None, NOT_AN_ARRAY,
                 id="a snake case dict suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": 3}}, None, NOT_AN_ARRAY,
                 id="a snake case number suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": None}}, None, NOT_AN_ARRAY,
                 id="a snake case none suite is not an array"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["make test", "make lint"]}},
                 {"fullSuite": ["make test", "make lint"]}, None,
                 id="the caller's suite returned unchanged passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {"fullSuite": ["make test", "make lint"]},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected ["make test","make lint"], got ["a"])'},
                 id="any change to the caller's suite is caught"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {"fullSuite": ["a"]}, None,
                 id="an implausible suite that matches the caller's exactly passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": []}}, {"note": "none found"}, None,
                 id="a caller mapping without a suite expects an empty list"),
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, {"note": "none found"},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected [], got ["uv run pytest tests/unit -q","uv run ruff check ."])'},
                 id="a caller mapping without a suite refuses a returned suite"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": [True]}}, {"fullSuite": [1]},
                 {"detail": 'exploration did not return the caller-provided verification.fullSuite unchanged '
                            '(expected [1], got [true])'},
                 id="true and one differ as json text"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, None, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="a single letter command is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", 3]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",3]'}, id="a number entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", None]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",null]'}, id="a none entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", ["uv run pytest"]]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",["uv run pytest"]]'}, id="a list entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", "  x  "]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest","  x  "]'}, id="a padded single letter entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["uv run pytest", ""]}}, None,
                 {"detail": IMPLAUSIBLE + '["uv run pytest",""]'}, id="an empty entry is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": []}}, None, None,
                 id="an empty suite is not an implausible command"),
    pytest.param({"summary": REAL_SUMMARY, "verification": REAL_VERIFICATION}, {}, None,
                 id="an empty caller mapping takes the plausibility branch and passes a real suite"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"fullSuite": ["a"]}}, {}, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="an empty caller mapping takes the plausibility branch and refuses a single letter"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["uv run pytest", "uv run ruff check ."]}}, None, None,
                 id="a snake case suite passes"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["a"]}}, None, {"detail": IMPLAUSIBLE + '["a"]'},
                 id="a snake case single letter command is implausible"),
    pytest.param({"summary": REAL_SUMMARY, "verification": {"full_suite": ["uv run pytest"], "fullSuite": ["a"]}}, None, None,
                 id="the snake case suite wins when both spellings are present"),
])
def test_exploration_output_gate(explore, provided, verdict):
    assert exploration_output_gate(explore, provided) == verdict


def test_an_entry_json_cannot_encode_still_gets_a_verdict():
    verdict = exploration_output_gate({"summary": REAL_SUMMARY, "verification": {"fullSuite": [object()]}}, None)
    assert list(verdict) == ["detail"]
    assert verdict["detail"].startswith(IMPLAUSIBLE)


@pytest.mark.parametrize("word", [
    pytest.param("test", id="test is refused"),
    pytest.param("todo", id="todo is refused"),
    pytest.param("tbd", id="tbd is refused"),
    pytest.param("n/a", id="n/a is refused"),
    pytest.param("na", id="na is refused"),
    pytest.param("none", id="none is refused"),
    pytest.param("placeholder", id="placeholder is refused"),
    pytest.param("unknown", id="unknown is refused"),
])
def test_a_placeholder_word_is_refused_in_any_case_and_padding(word):
    assert exploration_output_gate({"summary": word, "verification": REAL_VERIFICATION}, None) == {"detail": SHORT + f'"{word}"'}
    assert exploration_output_gate({"summary": word.upper(), "verification": REAL_VERIFICATION}, None) == {
        "detail": SHORT + f'"{word.upper()}"'
    }
    assert exploration_output_gate({"summary": f"  {word}  ", "verification": REAL_VERIFICATION}, None) == {
        "detail": SHORT + f'"{word}"'
    }


def test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor():
    assert PLACEHOLDER_SUMMARIES == frozenset({"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"})
    assert max(map(len, PLACEHOLDER_SUMMARIES)) < MIN_SUMMARY_LENGTH == 60


@pytest.mark.parametrize("value, count", [
    pytest.param(3, 3, id="three is three"),
    pytest.param(0, 0, id="zero is zero"),
    pytest.param(-2, -2, id="a negative number is itself"),
    pytest.param(1.5, 1.5, id="a fraction is itself"),
    pytest.param("3", 3, id="the text three is three"),
    pytest.param(" 3 ", 3, id="padded text is stripped"),
    pytest.param("3.0", 3, id="a decimal text is parsed"),
    pytest.param("+3", 3, id="a signed text is parsed"),
    pytest.param("\t3\n", 3, id="tabs and newlines are stripped"),
    pytest.param("1e3", 1000, id="an exponent is parsed"),
    pytest.param(math.inf, math.inf, id="infinity is itself"),
    pytest.param(".5", 0.5, id="a leading point is parsed"),
])
def test_count_of(value, count):
    assert count_of(value) == count


@pytest.mark.parametrize("value", [
    pytest.param(None, id="none is not a count"),
    pytest.param("", id="empty text is not a count"),
    pytest.param("   ", id="blank text is not a count"),
    pytest.param("three", id="a word is not a count"),
    pytest.param([], id="a list is not a count"),
    pytest.param({}, id="a dict is not a count"),
    pytest.param(object(), id="an object is not a count"),
    pytest.param(b"3", id="bytes are not a count"),
    pytest.param(3j, id="a complex number is not a count"),
    pytest.param(True, id="true is not a count"),
    pytest.param(False, id="false is not a count"),
    pytest.param("1_0", id="an underscore number is not a count"),
    pytest.param("٣", id="an arabic-indic digit is not a count"),
    pytest.param("inf", id="the text inf is not a count"),
    pytest.param("Infinity", id="the text Infinity is not a count"),
    pytest.param("nan", id="the text nan is not a count"),
    pytest.param("0x10", id="a hex number is not a count"),
    pytest.param("1,0", id="a comma number is not a count"),
])
def test_an_unusable_count_is_nan_never_zero(value):
    assert math.isnan(count_of(value))
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_gates.py`
Expected: an error while collecting, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.gates'`.

- [ ] **Step 3: Write the module**

Create `unlit/modules/workflow/application/logic/gates.py` with exactly this content. It is `am`'s
`src/agent_manager/steps/reducers.py` with every `#` comment removed and every docstring replaced by the one of spec
B12; no statement differs. Keep the em dashes (`—`, U+2014) in the three texts that carry them.

```python
"""The gates that judge an agent phase's result: None to pass, a verdict dict to stop, or a warn dict to go on."""

import json
import math
import re
from collections.abc import Mapping


def verification_gate(
    suite_cmds: list[str],
    allow_no_verification: object,
    caller_provided: object,
) -> dict[str, str] | None:
    """``None`` when a suite exists or the opt-out is exactly ``True``, else a blocked verdict."""
    if len(suite_cmds) > 0:
        return None
    if allow_no_verification is True:
        return None
    if caller_provided:
        source = (
            "The caller passed an empty verification.fullSuite; the orchestrator "
            "discovers these from origin/<baseBranch>, so check that the base branch "
            "actually documents its test commands."
        )
    else:
        source = "Exploration found none in CLAUDE.md, the CI workflows, or the manifest."
    return {
        "blocked": "verification",
        "detail": (
            "no full-suite command is available for this repo, so nothing downstream "
            "could verify this subtask — Ship would run zero commands and still "
            "report success. "
            + source
            + " Document the command, pass verification.fullSuite explicitly, or set "
            "allowNoVerification: true to proceed unverified on purpose."
        ),
    }


MIN_SUMMARY_LENGTH = 60
PLACEHOLDER_SUMMARIES = frozenset(
    {"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"}
)


def _json(value: object) -> str:
    """Render ``value`` the way ``JSON.stringify`` does: no spaces after separators."""
    return json.dumps(value, separators=(",", ":"), default=str)


def _field(mapping: object, name: str) -> object:
    """Read ``name`` off a mapping, or ``None`` if it is not a mapping at all."""
    return mapping.get(name) if isinstance(mapping, Mapping) else None


def _either_field(mapping: object, snake: str, camel: str) -> object:
    """``snake``'s value if it has one, else ``camel``'s, else ``None``."""
    value = _field(mapping, snake)
    return _field(mapping, camel) if value is None else value


_JS_DECIMAL = re.compile(r"[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")


def _js_number(text: str) -> float:
    """Parse ``text`` the way JS ``Number()`` does, or ``nan`` if it would not."""
    body = text.strip()
    if not _JS_DECIMAL.fullmatch(body):
        return math.nan
    return float(body)


def _is_integer(value: object) -> bool:
    """The ``Number.isInteger`` equivalent: a real, finite, whole number."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        return True
    if isinstance(value, float):
        return value.is_integer()
    return False


def _js_text(value: object) -> str:
    """Render ``value`` as a JS template literal would, not as Python ``repr``."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return value
    if isinstance(value, float):
        if math.isnan(value):
            return "NaN"
        if value.is_integer():
            return str(int(value))
        return str(value)
    if isinstance(value, int):
        return str(value)
    return _json(value)


def count_of(value: object) -> float | int:
    """The reported count, or ``nan``, never zero, when it is unusable."""
    if isinstance(value, bool):
        return math.nan
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str) and value.strip() != "":
        return _js_number(value)
    return math.nan


def review_gate(
    review: object,
    branch: object,
    base_branch: object,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the counts are unusable."""
    raw_porcelain = _field(review, "porcelain")
    porcelain = ("" if not raw_porcelain else _js_text(raw_porcelain)).strip()
    if len(porcelain) > 0:
        return {
            "blocked": "tests",
            "detail": "worktree still dirty after review, so this subtask's commit "
            "would not contain this work (nothing was pushed):\n" + porcelain,
        }

    raw_commit = _either_field(review, "commit_count", "commitCount")
    raw_tagged = _either_field(review, "tagged_count", "taggedCount")
    commit_count = count_of(raw_commit)
    tagged_count = count_of(raw_tagged)
    if not _is_integer(commit_count) or not _is_integer(tagged_count):
        return {
            "warn": "review did not report usable commit/trailer counts "
            f"({_js_text(raw_commit)}/{_js_text(raw_tagged)}) — Plan-Hash gate skipped"
        }
    if commit_count == 0:
        return {
            "blocked": "implement",
            "detail": f"branch {branch} has no commits on top of {base_branch} — "
            "implementation produced nothing to ship.",
        }
    if tagged_count < commit_count:
        return {
            "blocked": "implement",
            "detail": f"only {_js_text(tagged_count)} of {_js_text(commit_count)} "
            f"commits on {branch} carry their Plan-Hash trailer, so a future run "
            "would read this branch as stale and hard-reset it. Nothing was pushed. "
            "Do NOT re-run this subtask until the trailers are added "
            "(interactively, by a human) or the work is otherwise preserved.",
        }
    return None


_PLAN_HASH = re.compile(r"[0-9a-f]{8}")


def is_plan_hash(value: object) -> bool:
    """``True`` only for a ``str`` of exactly 8 lowercase hex characters."""
    return isinstance(value, str) and _PLAN_HASH.fullmatch(value) is not None


def plan_hash_mismatch(recorded: object, reported: object) -> str | None:
    """The warning text, or ``None`` when either hash is unusable or they agree."""
    if not is_plan_hash(recorded) or not is_plan_hash(reported):
        return None
    if recorded == reported:
        return None
    return (
        f"review reported plan_hash {reported}, but docs_commit recorded "
        f"{recorded}; the recorded value is authoritative and the report is "
        "ignored (the plan file may have changed after its trailers were written)."
    )


def plan_hash_gate(recorded: object, reported: object) -> dict[str, str] | None:
    """``{"warn": ...}`` when the reported hash differs from the recorded one, else ``None``; it never blocks."""
    detail = plan_hash_mismatch(recorded, reported)
    return None if detail is None else {"warn": detail}


def stale_branch_gate(result: object) -> dict[str, str] | None:
    """``{"warn": ...}`` naming the preserved ref when the result carries one, else ``None``."""
    preserved = _field(result, "preserved_ref")
    if not preserved:
        return None
    return {
        "warn": f"branch held only commits of an older plan; preserved at {preserved} "
        "and recreated from the base"
    }


def exploration_output_gate(
    explore: object,
    provided_verification: object,
) -> dict[str, str] | None:
    """``None`` when the explore result is plausible, else a verdict with a detail."""
    raw_summary = _field(explore, "summary")
    summary = ("" if not raw_summary else str(raw_summary)).strip()
    if len(summary) < MIN_SUMMARY_LENGTH or summary.lower() in PLACEHOLDER_SUMMARIES:
        return {
            "detail": "exploration summary is implausibly short/placeholder for real "
            f"findings on a subtask: {_json(summary[:80])}"
        }

    full_suite = _either_field(
        _field(explore, "verification"), "full_suite", "fullSuite"
    )
    if not isinstance(full_suite, list):
        return {"detail": "exploration did not return an array for verification.fullSuite"}

    if provided_verification:
        want = _json(_field(provided_verification, "fullSuite") or [])
        got = _json(full_suite)
        if got != want:
            return {
                "detail": "exploration did not return the caller-provided "
                f"verification.fullSuite unchanged (expected {want}, got {got})"
            }
        return None

    if any(not isinstance(cmd, str) or len(cmd.strip()) < 3 for cmd in full_suite):
        return {
            "detail": "exploration's verification.fullSuite contains an implausible "
            f"command: {_json(full_suite)}"
        }
    return None


def verification_passed_gate(result: object) -> dict[str, str] | None:
    """``None`` when the suite passed, else a blocked verdict."""
    if not isinstance(result, Mapping):
        return {
            "blocked": "verification",
            "detail": (
                "no verification result to judge: the verify step returned "
                f"{_js_text(result)} instead of a result mapping, so nothing "
                "established that this subtask's tests are green."
            ),
        }
    if result.get("passed") is True:
        return None
    detail = str(result.get("detail") or "").strip()
    return {
        "blocked": "verification",
        "detail": detail
        or (
            "the verification suite did not pass and reported no detail "
            f"(result: {_json(dict(result))})"
        ),
    }


def implement_blocked_gate(result: object) -> dict[str, str] | None:
    """``None`` when the coder was not blocked, else a blocked verdict."""
    if not isinstance(result, Mapping):
        return {
            "blocked": "implement",
            "detail": (
                "no implement result to judge: the implement phase returned "
                f"{_js_text(result)} instead of a result mapping, so nothing "
                "established that the coder finished its work."
            ),
        }
    if result.get("blocked") is not True:
        return None
    detail = str(result.get("blocked_reason") or "").strip()
    return {
        "blocked": "implement",
        "detail": detail or "the coder reported blocked: true but gave no reason",
    }


def critic_blockers_gate(result: object) -> dict[str, str] | None:
    """``None`` when the critic found no blockers, else a blocked verdict; a result that is not a mapping is a block."""
    if not isinstance(result, Mapping):
        return {"blocked": "validation", "detail": "the validator returned nothing"}
    if not _field(result, "blockers"):
        return None
    raw_reason = _field(result, "reason")
    reason = ("" if not raw_reason else _js_text(raw_reason)).strip()
    return {
        "blocked": "validation",
        "detail": reason or "spec has unresolvable blockers",
    }


def review_blockers_gate(result: object) -> dict[str, str] | None:
    """``None`` when the reviewer left nothing open, else a blocked verdict; a result that is not a mapping is a block."""
    if not isinstance(result, Mapping):
        return {"blocked": "review", "detail": "the review stage returned nothing"}
    blockers = list(_field(result, "unresolved_blockers") or [])
    if not blockers:
        return None
    return {
        "blocked": "review",
        "detail": (
            f"review left {len(blockers)} unresolved blocker(s): "
            f"{'; '.join(map(str, blockers))}"
        ),
    }


def _plan_hash_of(result: object) -> object:
    """The ``plan_hash`` field of a result, or ``None`` when it is not a mapping."""
    return result.get("plan_hash") if isinstance(result, Mapping) else None


def plan_hash_gate_adapter(
    docs_commit: object = None, review: object = None
) -> dict[str, str] | None:
    """``plan_hash_gate`` over the ``plan_hash`` of the docs-commit and review results; a missing result passes."""
    return plan_hash_gate(_plan_hash_of(docs_commit), _plan_hash_of(review))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_gates.py`
Expected: `94 passed`.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict | grep -E "^OK|weak"`
Expected: `All checks passed!` then `OK: no violations`. Then check that no `#` comment crept in:
`grep -nE "^\s*#|  #" unlit/modules/workflow/application/logic/gates.py tests/modules/workflow/application/logic/test_gates.py`
Expected: no output (the `#1296` inside `REAL_SUMMARY` is text in a string and does not match).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/gates.py tests/modules/workflow/application/logic/test_gates.py
git commit -m "workflow: the gates that judge a result, from am's steps/reducers.py, as a rule of application/logic"
```

---

### Task 2: the tests of the review gate, the plan hash and the stale branch

**Files:**
- Modify: `tests/modules/workflow/application/logic/test_gates.py` (replace the gates import block; append at the end)

**Interfaces:**
- Consumes: from Task 1, `review_gate`, `is_plan_hash`, `plan_hash_mismatch`, `plan_hash_gate`,
  `plan_hash_gate_adapter`, `review_blockers_gate`, `stale_branch_gate` (signatures in Task 1's Produces), and the
  test file's existing imports `math` and `pytest`.
- Produces: the test file's module-level names `BRANCH`, `BASE`, `NO_COMMITS`, `clean`, `untagged`, `unusable`,
  `dirty`, `drift`. Nothing outside this file uses them.

The code under test is already in from Task 1, so these tests pass on their first run. Step 3 makes one row fail on
purpose, to prove the table judges the code rather than echoing it.

- [ ] **Step 1: Widen the import of the gates**

In `tests/modules/workflow/application/logic/test_gates.py`, replace this block:

```python
from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    exploration_output_gate,
    verification_gate,
)
```

with:

```python
from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    exploration_output_gate,
    is_plan_hash,
    plan_hash_gate,
    plan_hash_gate_adapter,
    plan_hash_mismatch,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
)
```

- [ ] **Step 2: Append the tests**

Append exactly this to the end of the file, after `test_an_unusable_count_is_nan_never_zero` (two blank lines
before it; spec tests 9-16 and 20, with the Review Focus rows of `test_review_gate` at the end of its table):

```python
BRANCH = "task-42"
BASE = "main"
NO_COMMITS = {"blocked": "implement", "detail": "branch task-42 has no commits on top of main — implementation produced nothing to ship."}


def clean(**overrides: object) -> dict[str, object]:
    return {"porcelain": "", "commitCount": 3, "taggedCount": 3, **overrides}


def untagged(tagged: int, commits: int) -> dict[str, str]:
    return {
        "blocked": "implement",
        "detail": f"only {tagged} of {commits} commits on task-42 carry their Plan-Hash trailer, so a future run would read this "
        "branch as stale and hard-reset it. Nothing was pushed. Do NOT re-run this subtask until the trailers are added "
        "(interactively, by a human) or the work is otherwise preserved.",
    }


def unusable(text: str) -> dict[str, str]:
    return {"warn": f"review did not report usable commit/trailer counts ({text}) — Plan-Hash gate skipped"}


def dirty(text: str) -> dict[str, str]:
    return {
        "blocked": "tests",
        "detail": "worktree still dirty after review, so this subtask's commit would not contain this work (nothing was pushed):\n" + text,
    }


def drift(recorded: str, reported: str) -> str:
    return (
        f"review reported plan_hash {reported}, but docs_commit recorded {recorded}; the recorded value is authoritative and the "
        "report is ignored (the plan file may have changed after its trailers were written)."
    )


@pytest.mark.parametrize("review, verdict", [
    pytest.param(clean(), None, id="a clean tree with tagged commits proceeds"),
    pytest.param(clean(porcelain=" M src/a.js"), dirty("M src/a.js"), id="a dirty tree stops with its evidence"),
    pytest.param(clean(porcelain="\n"), None, id="a lone newline is a clean tree"),
    pytest.param(clean(porcelain="   "), None, id="spaces are a clean tree"),
    pytest.param(clean(porcelain="\t\n "), None, id="mixed whitespace is a clean tree"),
    pytest.param(clean(porcelain=""), None, id="empty porcelain is a clean tree"),
    pytest.param({"porcelain": "?? new.js", "commitCount": 0, "taggedCount": 0}, dirty("?? new.js"),
                 id="the dirty tree is judged before the counts"),
    pytest.param(clean(porcelain=0), None, id="a zero porcelain is a clean tree"),
    pytest.param(clean(porcelain=False), None, id="a false porcelain is a clean tree"),
    pytest.param(clean(porcelain=None), None, id="a none porcelain is a clean tree"),
    pytest.param(clean(porcelain=5), dirty("5"), id="a number porcelain is dirt rendered as text"),
    pytest.param(clean(porcelain=["?? a"]), dirty('["?? a"]'), id="a list porcelain is dirt rendered as json"),
    pytest.param(clean(commitCount=0, taggedCount=0), NO_COMMITS, id="zero commits stop at implement"),
    pytest.param(clean(commitCount=3, taggedCount=2), untagged(2, 3), id="an untagged commit stops at implement"),
    pytest.param(clean(commitCount=3, taggedCount=4), None, id="more trailers than commits proceeds"),
    pytest.param(clean(commitCount=None), unusable("null/3"), id="a none commit count warns"),
    pytest.param(clean(commitCount=""), unusable("/3"), id="an empty commit count warns"),
    pytest.param(clean(commitCount="three"), unusable("three/3"), id="a word commit count warns"),
    pytest.param(clean(commitCount=1.5), unusable("1.5/3"), id="a fractional commit count warns"),
    pytest.param(clean(taggedCount=None), unusable("3/null"), id="a none tagged count warns"),
    pytest.param(clean(taggedCount=math.nan), unusable("3/NaN"), id="a nan tagged count warns"),
    pytest.param(clean(taggedCount=True), unusable("3/true"), id="a true tagged count warns"),
    pytest.param(clean(commitCount=True), unusable("true/3"), id="a true commit count warns"),
    pytest.param(clean(commitCount="1_0"), unusable("1_0/3"), id="an underscore commit count warns"),
    pytest.param(clean(taggedCount=[]), unusable("3/[]"), id="a list tagged count warns"),
    pytest.param({"commitCount": None, "taggedCount": True}, unusable("null/true"), id="the warning names both raw values js style"),
    pytest.param(None, unusable("null/null"), id="no review warns"),
    pytest.param({}, unusable("null/null"), id="an empty review warns"),
    pytest.param({"porcelain": ""}, unusable("null/null"), id="a review with neither spelling warns"),
    pytest.param("x", unusable("null/null"), id="a text review warns"),
    pytest.param(["x"], unusable("null/null"), id="a list review warns"),
    pytest.param(7, unusable("null/null"), id="a number review warns"),
    pytest.param(clean(commitCount="3", taggedCount="3"), None, id="numeric text counts proceed"),
    pytest.param(clean(commitCount="3", taggedCount="2"), untagged(2, 3), id="numeric text counts render without a float tail"),
    pytest.param(clean(commitCount="0", taggedCount="0"), NO_COMMITS, id="a zero from numeric text stops at implement"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 3}, None, id="snake case counts proceed"),
    pytest.param({"porcelain": "", "commit_count": 0, "tagged_count": 0}, NO_COMMITS, id="snake case zero commits stop at implement"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 2}, untagged(2, 3), id="snake case untagged commits stop"),
    pytest.param(clean(commitCount=3.0, taggedCount=2), untagged(2, 3), id="a whole float count is usable and renders without a tail"),
    pytest.param(clean(commitCount=-0.0, taggedCount=0), NO_COMMITS, id="negative zero is zero commits"),
    pytest.param(clean(commitCount=math.inf), unusable("inf/3"), id="an infinite count warns as inf"),
    pytest.param(clean(commitCount=False), unusable("false/3"), id="a false commit count warns as false"),
    pytest.param({"porcelain": "", "commit_count": 3, "commitCount": 0, "tagged_count": 3}, None,
                 id="the snake case count wins when both spellings are present"),
])
def test_review_gate(review, verdict):
    assert review_gate(review, BRANCH, BASE) == verdict


@pytest.mark.parametrize("value, answer", [
    pytest.param("a1b2c3d4", True, id="mixed hex is a plan hash"),
    pytest.param("00000000", True, id="zeros are a plan hash"),
    pytest.param("ffffffff", True, id="fs are a plan hash"),
    pytest.param("01234567", True, id="digits are a plan hash"),
    pytest.param("A1B2C3D4", False, id="upper case is not a plan hash"),
    pytest.param("a1b2c3d", False, id="seven characters are not a plan hash"),
    pytest.param("a1b2c3d4e", False, id="nine characters are not a plan hash"),
    pytest.param("a1b2c3g4", False, id="a non hex letter is not a plan hash"),
    pytest.param("", False, id="empty text is not a plan hash"),
    pytest.param("  a1b2c3d4", False, id="leading spaces are not a plan hash"),
    pytest.param("a1b2c3d4 ", False, id="a trailing space is not a plan hash"),
    pytest.param(None, False, id="none is not a plan hash"),
    pytest.param(12345678, False, id="a number is not a plan hash"),
    pytest.param(b"a1b2c3d4", False, id="bytes are not a plan hash"),
    pytest.param(["a1b2c3d4"], False, id="a list is not a plan hash"),
    pytest.param("a1b2c3d4\n", False, id="a trailing newline is not a plan hash"),
])
def test_is_plan_hash(value, answer):
    assert is_plan_hash(value) is answer


@pytest.mark.parametrize("recorded, reported, warning", [
    pytest.param("a1b2c3d4", "a1b2c3d4", None, id="matching hashes report no drift"),
    pytest.param("a1b2c3d4", "ffffffff", drift("a1b2c3d4", "ffffffff"), id="a differing reported hash is a warning text"),
    pytest.param(None, "a1b2c3d4", None, id="no recorded hash claims no drift"),
    pytest.param("a1b2c3d4", None, None, id="no reported hash claims no drift"),
    pytest.param("a1b2c3d4", "", None, id="an empty reported hash claims no drift"),
    pytest.param("not-a-hash", "a1b2c3d4", None, id="a malformed recorded hash claims no drift"),
    pytest.param("a1b2c3d4", "A1B2C3D4", None, id="an upper case reported hash claims no drift"),
    pytest.param(None, None, None, id="two missing hashes claim no drift"),
    pytest.param(12345678, "a1b2c3d4", None, id="a number recorded hash claims no drift"),
])
def test_plan_hash_mismatch(recorded, reported, warning):
    assert plan_hash_mismatch(recorded, reported) == warning


@pytest.mark.parametrize("recorded, reported, verdict", [
    pytest.param("a1b2c3d4", "a1b2c3d4", None, id="matching hashes pass"),
    pytest.param(None, "a1b2c3d4", None, id="a missing recorded hash passes"),
    pytest.param("a1b2c3d4", "ffffffff", {"warn": drift("a1b2c3d4", "ffffffff")}, id="a drift is a warning never a block"),
])
def test_plan_hash_gate(recorded, reported, verdict):
    assert plan_hash_gate(recorded, reported) == verdict


@pytest.mark.parametrize("docs_commit, review, verdict", [
    pytest.param({"plan_hash": "aaaaaaaa", "backfilled": 0}, {"plan_hash": "aaaaaaaa"}, None, id="the review agrees with the record"),
    pytest.param({"plan_hash": "aaaaaaaa", "backfilled": 0}, {"plan_hash": "bbbbbbbb"}, {"warn": drift("aaaaaaaa", "bbbbbbbb")},
                 id="the review differs from the record"),
    pytest.param(None, None, None, id="two missing results pass"),
    pytest.param({"plan_hash": "a1b2c3d4"}, {"plan_hash": "ffffffff", "porcelain": ""}, {"warn": drift("a1b2c3d4", "ffffffff")},
                 id="a differing review hash warns and never blocks"),
    pytest.param(None, {"plan_hash": "a1b2c3d4"}, None, id="a none docs commit passes"),
    pytest.param({}, {"plan_hash": "a1b2c3d4"}, None, id="an empty docs commit passes"),
    pytest.param("docs_commit", {"plan_hash": "a1b2c3d4"}, None, id="a text docs commit passes"),
    pytest.param(7, {"plan_hash": "a1b2c3d4"}, None, id="a number docs commit passes"),
    pytest.param([{"plan_hash": "a1b2c3d4"}], {"plan_hash": "a1b2c3d4"}, None, id="a list docs commit passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, None, None, id="a none review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, {}, None, id="an empty review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, "docs_commit", None, id="a text review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, 7, None, id="a number review passes"),
    pytest.param({"plan_hash": "a1b2c3d4"}, [{"plan_hash": "a1b2c3d4"}], None, id="a list review passes"),
    pytest.param({"plan_hash": "c6864f95"}, {"porcelain": "", "commitCount": 5, "taggedCount": 5, "plan_hash": "dfcfe3a2"},
                 {"warn": drift("c6864f95", "dfcfe3a2")}, id="a live file hash reported by the review warns"),
])
def test_plan_hash_gate_adapter(docs_commit, review, verdict):
    assert plan_hash_gate_adapter(docs_commit, review) == verdict


def test_the_plan_hash_adapter_passes_with_no_arguments():
    assert plan_hash_gate_adapter() is None


def test_the_plan_hash_adapter_is_named_by_its_module_and_qualname():
    assert plan_hash_gate_adapter.__module__ == "unlit.modules.workflow.application.logic.gates"
    assert plan_hash_gate_adapter.__qualname__ == "plan_hash_gate_adapter"


def test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed():
    review = {"porcelain": "", "commitCount": 5, "taggedCount": 5, "unresolved_blockers": [], "plan_hash": "c6864f95"}
    assert review_blockers_gate(review) is None
    assert review_gate(review, "a4", "main") is None
    assert plan_hash_gate_adapter({"plan_hash": "c6864f95"}, review) is None
    assert review_gate({"porcelain": "", "commitCount": 5, "taggedCount": 5, "plan_hash": "dfcfe3a2"}, "a4", "main") is None


@pytest.mark.parametrize("result, verdict", [
    pytest.param(None, None, id="no result passes"),
    pytest.param({}, None, id="a result without a preserved ref passes"),
    pytest.param({"preserved_ref": ""}, None, id="an empty preserved ref passes"),
    pytest.param({"preserved_ref": None}, None, id="a none preserved ref passes"),
    pytest.param("refs/x", None, id="a result that is not a mapping passes"),
    pytest.param({"preserved_ref": "refs/preserved/task-42"},
                 {"warn": "branch held only commits of an older plan; preserved at refs/preserved/task-42 and recreated from the base"},
                 id="a preserved ref is named in a warning"),
])
def test_stale_branch_gate(result, verdict):
    assert stale_branch_gate(result) == verdict
```

- [ ] **Step 3: Prove the table bites**

Swap the two spellings `review_gate` reads for the commit count, run, and put them back:

```bash
sed -i 's/_either_field(review, "commit_count", "commitCount")/_either_field(review, "commitCount", "commit_count")/' unlit/modules/workflow/application/logic/gates.py
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_gates.py
git checkout unlit/modules/workflow/application/logic/gates.py
```

Expected from the run: `1 failed, 188 passed`, the failure being
`test_review_gate[the snake case count wins when both spellings are present]`. After the `git checkout`,
`git status --short unlit/` prints nothing.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_gates.py`
Expected: `189 passed`.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict | grep -E "^OK|weak"`
Expected: `All checks passed!` then `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/workflow/application/logic/test_gates.py
git commit -m "workflow: the tests of the review gate, the plan hash and the stale branch, from am's test_reducers.py"
```

---

### Task 3: the tests of the phase gates, and the five carried from `test_results.py`

**Files:**
- Modify: `tests/modules/workflow/application/logic/test_gates.py` (replace the gates import block; add the domain import; append at the end)

**Interfaces:**
- Consumes: from Task 1, `verification_passed_gate`, `implement_blocked_gate`, `critic_blockers_gate`,
  `review_blockers_gate`, `review_gate`, `exploration_output_gate`; from the test file, `REAL_SUMMARY` and `SHORT`
  (Task 1); from `unlit.modules.workflow.domain.results` (03.1.4.2, exists): `ReviewResult` (fields `findings`,
  `unresolved_blockers`, `fix_summary`, `porcelain`, `commit_count` dumped by alias as `commitCount`, `tagged_count`
  as `taggedCount`, `plan_hash`), `ExploreResult` (`refused`, `reason`, `summary`, `verification`), `Verification`
  (`full_suite` dumped by alias as `fullSuite`, `typecheck`, `lint`).
- Produces: the test file's module-level names `CLEAN_REVIEW`, `CRITIC_SUMMARY`, `implement`, `NO_REASON`,
  `not_an_implement_result`, `NO_VALIDATOR`, `UNRESOLVABLE`, `NO_REVIEW`. Task 4 cites the test names and row ids of
  Tasks 1-3 exactly as written.

As in Task 2, the code is already in; Step 3 makes one row fail on purpose.

- [ ] **Step 1: Widen the imports**

In `tests/modules/workflow/application/logic/test_gates.py`, replace this block:

```python
from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    exploration_output_gate,
    is_plan_hash,
    plan_hash_gate,
    plan_hash_gate_adapter,
    plan_hash_mismatch,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
)
```

with:

```python
from unlit.modules.workflow.application.logic.gates import (
    MIN_SUMMARY_LENGTH,
    PLACEHOLDER_SUMMARIES,
    count_of,
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    is_plan_hash,
    plan_hash_gate,
    plan_hash_gate_adapter,
    plan_hash_mismatch,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.domain.results import ExploreResult, ReviewResult, Verification
```

- [ ] **Step 2: Append the tests**

Append exactly this to the end of the file, after `test_stale_branch_gate` (two blank lines before it; spec tests 17,
18, 19, 21, 23 and 22, in that order):

```python
CLEAN_REVIEW = {
    "findings": [],
    "unresolved_blockers": [],
    "fix_summary": "nothing to fix",
    "porcelain": "",
    "commit_count": 2,
    "tagged_count": 2,
    "plan_hash": "a1b2c3d4",
}
CRITIC_SUMMARY = (
    "the spec pins the blocked value and the two detail fallbacks, and both "
    "validation phases share this gate."
)


def implement(blocked: object, blocked_reason: object = None) -> dict[str, object]:
    return {
        "blocked": blocked,
        "blocked_reason": blocked_reason,
        "resumed": False,
        "plan_hash": "a1b2c3d4",
        "report": "stopped before writing any code; see blocked_reason",
    }


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"passed": True, "verified": [], "detail": ""}, None, id="a green suite passes"),
    pytest.param({"passed": False, "verified": [], "detail": "verification failed: uv run pytest — 1 failed"},
                 {"blocked": "verification", "detail": "verification failed: uv run pytest — 1 failed"},
                 id="a red suite blocks with its detail"),
    pytest.param({"passed": "yes", "verified": [], "detail": ""},
                 {"blocked": "verification",
                  "detail": "the verification suite did not pass and reported no detail "
                            '(result: {"passed":"yes","verified":[],"detail":""})'},
                 id="a truthy stand-in for passed blocks with the result as json"),
    pytest.param(None,
                 {"blocked": "verification",
                  "detail": "no verification result to judge: the verify step returned null instead of a result mapping, "
                            "so nothing established that this subtask's tests are green."},
                 id="no result blocks"),
    pytest.param({"passed": False, "detail": "  red  "}, {"blocked": "verification", "detail": "red"}, id="the detail is stripped"),
    pytest.param(["x"],
                 {"blocked": "verification",
                  "detail": 'no verification result to judge: the verify step returned ["x"] instead of a result mapping, '
                            "so nothing established that this subtask's tests are green."},
                 id="a list result blocks rendered as json"),
])
def test_verification_passed_gate(result, verdict):
    assert verification_passed_gate(result) == verdict


NO_REASON = {"blocked": "implement", "detail": "the coder reported blocked: true but gave no reason"}


def not_an_implement_result(text: str) -> dict[str, str]:
    return {
        "blocked": "implement",
        "detail": f"no implement result to judge: the implement phase returned {text} instead of a result mapping, "
        "so nothing established that the coder finished its work.",
    }


@pytest.mark.parametrize("result, verdict", [
    pytest.param(implement(False), None, id="a coder that was not blocked passes"),
    pytest.param(implement(True, "the baseline suite was already red: 3 failed"),
                 {"blocked": "implement", "detail": "the baseline suite was already red: 3 failed"},
                 id="a blocked coder stops with its reason"),
    pytest.param(implement(True, "  plan hash unavailable \n"), {"blocked": "implement", "detail": "plan hash unavailable"},
                 id="the reason is stripped"),
    pytest.param(implement(True, None), NO_REASON, id="a none reason still blocks"),
    pytest.param(implement(True, ""), NO_REASON, id="an empty reason still blocks"),
    pytest.param(implement(True, "   "), NO_REASON, id="a blank reason still blocks"),
    pytest.param(implement(True, "\n\t "), NO_REASON, id="a whitespace reason still blocks"),
    pytest.param({"blocked": True}, NO_REASON, id="an absent reason still blocks"),
    pytest.param(implement("true", "ignored"), None, id="the text true is not blocked"),
    pytest.param(implement(1, "ignored"), None, id="one is not blocked"),
    pytest.param(implement("yes", "ignored"), None, id="the text yes is not blocked"),
    pytest.param(implement(["x"], "ignored"), None, id="a list is not blocked"),
    pytest.param(implement(False, "was blocked earlier"), None, id="a reason without blocked is ignored"),
    pytest.param(None, not_an_implement_result("null"), id="no result blocks"),
    pytest.param("blocked", not_an_implement_result("blocked"), id="a text result blocks"),
    pytest.param(["blocked"], not_an_implement_result('["blocked"]'), id="a list result blocks"),
    pytest.param(7, not_an_implement_result("7"), id="a number result blocks"),
    pytest.param(True, not_an_implement_result("true"), id="a true result blocks"),
])
def test_implement_blocked_gate(result, verdict):
    assert implement_blocked_gate(result) == verdict


NO_VALIDATOR = {"blocked": "validation", "detail": "the validator returned nothing"}
UNRESOLVABLE = {"blocked": "validation", "detail": "spec has unresolvable blockers"}


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"blockers": False, "reason": None, "summary": CRITIC_SUMMARY}, None, id="no blockers lets the run continue"),
    pytest.param({"blockers": True, "reason": "the spec contradicts section 4 of the design", "summary": CRITIC_SUMMARY},
                 {"blocked": "validation", "detail": "the spec contradicts section 4 of the design"},
                 id="blockers stop with the critic's reason"),
    pytest.param({"blockers": True, "reason": None}, UNRESOLVABLE, id="a none reason falls back"),
    pytest.param({"blockers": True, "reason": ""}, UNRESOLVABLE, id="an empty reason falls back"),
    pytest.param({"blockers": True, "reason": "   "}, UNRESOLVABLE, id="a blank reason falls back"),
    pytest.param({"blockers": True, "reason": "\n\t "}, UNRESOLVABLE, id="a whitespace reason falls back"),
    pytest.param({"blockers": True, "reason": False}, UNRESOLVABLE, id="a false reason falls back"),
    pytest.param({"blockers": True, "reason": 0}, UNRESOLVABLE, id="a zero reason falls back"),
    pytest.param({"blockers": True}, UNRESOLVABLE, id="an absent reason falls back"),
    pytest.param(None, NO_VALIDATOR, id="a dead validator blocks"),
    pytest.param("blockers", NO_VALIDATOR, id="a text result is a dead validator"),
    pytest.param(["blockers"], NO_VALIDATOR, id="a list result is a dead validator"),
    pytest.param(7, NO_VALIDATOR, id="a number result is a dead validator"),
    pytest.param(0, NO_VALIDATOR, id="a zero result is a dead validator"),
    pytest.param(True, NO_VALIDATOR, id="a true result is a dead validator"),
    pytest.param(object(), NO_VALIDATOR, id="an object result is a dead validator"),
    pytest.param({"blockers": 1, "reason": None}, UNRESOLVABLE, id="one as blockers blocks"),
    pytest.param({"blockers": "yes", "reason": None}, UNRESOLVABLE, id="the text yes as blockers blocks"),
    pytest.param({"blockers": ["one"], "reason": None}, UNRESOLVABLE, id="a list as blockers blocks"),
    pytest.param({"blockers": {"a": 1}, "reason": None}, UNRESOLVABLE, id="a dict as blockers blocks"),
    pytest.param({"blockers": 0.5, "reason": None}, UNRESOLVABLE, id="a fraction as blockers blocks"),
    pytest.param({"blockers": -1, "reason": None}, UNRESOLVABLE, id="a negative as blockers blocks"),
    pytest.param({"blockers": False, "reason": "ignored"}, None, id="false blockers pass"),
    pytest.param({"blockers": 0, "reason": "ignored"}, None, id="zero blockers pass"),
    pytest.param({"blockers": "", "reason": "ignored"}, None, id="empty text blockers pass"),
    pytest.param({"blockers": None, "reason": "ignored"}, None, id="none blockers pass"),
    pytest.param({"blockers": [], "reason": "ignored"}, None, id="an empty list of blockers passes"),
    pytest.param({"blockers": {}, "reason": "ignored"}, None, id="an empty dict of blockers passes"),
    pytest.param({"summary": CRITIC_SUMMARY}, None, id="a missing blockers key passes"),
    pytest.param({"blockers": True, "reason": {"missing": ["step 4"]}}, {"blocked": "validation", "detail": '{"missing":["step 4"]}'},
                 id="a dict reason is rendered as json"),
    pytest.param({"blockers": True, "reason": True}, {"blocked": "validation", "detail": "true"}, id="a true reason is rendered as json"),
])
def test_critic_blockers_gate(result, verdict):
    assert critic_blockers_gate(result) == verdict


NO_REVIEW = {"blocked": "review", "detail": "the review stage returned nothing"}


@pytest.mark.parametrize("result, verdict", [
    pytest.param({"unresolved_blockers": []}, None, id="no unresolved blockers passes"),
    pytest.param({"unresolved_blockers": ["tests assert the mock", "no error path"]},
                 {"blocked": "review", "detail": "review left 2 unresolved blocker(s): tests assert the mock; no error path"},
                 id="unresolved blockers block and are named"),
    pytest.param(None, NO_REVIEW, id="a dead reviewer blocks"),
    pytest.param(["x"], NO_REVIEW, id="a list result is a dead reviewer"),
    pytest.param("x", NO_REVIEW, id="a text result is a dead reviewer"),
    pytest.param(7, NO_REVIEW, id="a number result is a dead reviewer"),
    pytest.param(True, NO_REVIEW, id="a true result is a dead reviewer"),
    pytest.param({}, None, id="a review without the key passes"),
    pytest.param({"unresolved_blockers": None}, None, id="a none list passes"),
    pytest.param({"findings": ["x"]}, None, id="findings never gate"),
    pytest.param({"unresolved_blockers": ["x"]}, {"blocked": "review", "detail": "review left 1 unresolved blocker(s): x"},
                 id="a single blocker is counted and named"),
    pytest.param({"unresolved_blockers": [1, {"a": 1}]},
                 {"blocked": "review", "detail": "review left 2 unresolved blocker(s): 1; {'a': 1}"},
                 id="non-string blockers are rendered with python str"),
])
def test_review_blockers_gate(result, verdict):
    assert review_blockers_gate(result) == verdict


def test_unresolved_blockers_with_no_iteration_is_a_type_error():
    with pytest.raises(TypeError):
        review_blockers_gate({"unresolved_blockers": 5})


@pytest.mark.parametrize("dumped, verdict", [
    pytest.param(ReviewResult(**CLEAN_REVIEW).model_dump(by_alias=True), None, id="a clean review dumped by alias passes"),
    pytest.param(ReviewResult(**CLEAN_REVIEW).model_dump(), None, id="a clean review dumped plain passes"),
    pytest.param(ReviewResult(**{**CLEAN_REVIEW, "commit_count": 0}).model_dump(by_alias=True),
                 {"blocked": "implement",
                  "detail": "branch m2/task-x has no commits on top of master — implementation produced nothing to ship."},
                 id="a dumped review with no commits stops at implement"),
])
def test_a_dumped_review_result_is_judged_by_the_review_gate(dumped, verdict):
    assert review_gate(dumped, "m2/task-x", "master") == verdict


@pytest.mark.parametrize("dumped, verdict", [
    pytest.param(ExploreResult(refused=False, reason=None, summary=REAL_SUMMARY,
                               verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[])).model_dump(by_alias=True),
                 None, id="a real explore result dumped by alias passes"),
    pytest.param(ExploreResult(refused=True, reason="refused to explore", summary="",
                               verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[])).model_dump(by_alias=True),
                 {"detail": SHORT + '""'}, id="an empty summary the model allowed is stopped by the gate"),
    pytest.param(ExploreResult(refused=False, reason=None, summary=REAL_SUMMARY,
                               verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=[])).model_dump(),
                 None, id="a real explore result dumped plain passes"),
])
def test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate(dumped, verdict):
    assert exploration_output_gate(dumped, None) == verdict
```

- [ ] **Step 3: Prove the table bites**

Loosen the identity check of `verification_passed_gate`, run, and put it back:

```bash
sed -i 's/    if result.get("passed") is True:/    if result.get("passed"):/' unlit/modules/workflow/application/logic/gates.py
timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_gates.py
git checkout unlit/modules/workflow/application/logic/gates.py
```

Expected from the run: `1 failed, 262 passed`, the failure being
`test_verification_passed_gate[a truthy stand-in for passed blocks with the result as json]`. After the
`git checkout`, `git status --short unlit/` prints nothing.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_gates.py`
Expected: `263 passed`.

- [ ] **Step 5: Run all three gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict | grep -E "^OK|weak"`
Expected: the suite passes with no failure, skip or xfail (`3946 passed` at `cebc134` plus this card), then
`All checks passed!`, then `OK: no violations`. Then check the test file imports no private name and does not
patch: `grep -nE "import _|, _[a-z]|monkeypatch|pydantic|mark.skip|xfail" tests/modules/workflow/application/logic/test_gates.py`
Expected: no output.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/workflow/application/logic/test_gates.py
git commit -m "workflow: the tests of the phase gates, and the dumped results judged by the gates"
```

---

### Task 4: the test map

**Files:**
- Create: `docs/project/engine-test-map/test_reducers.md`

**Interfaces:**
- Consumes: the test names and row ids of Tasks 1-3, exactly as written there.
- Produces: the map the card asks for: 100 `am` rows, the five carried, the added block, Findings 1-5.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/test_reducers.md` with exactly this content. Its format follows the sibling
`docs/project/engine-test-map/test_results.md`.

````markdown
# Test map: `am` `tests/steps/test_reducers.py`

Source: `am` at `74cc2a0`, `tests/steps/test_reducers.py`, which tests `src/agent_manager/steps/reducers.py`. Card `c386b8bf`.

## Findings

1. **The placeholder words are not reachable at the shipped floor.** Every word of `PLACEHOLDER_SUMMARIES` is shorter
   than `MIN_SUMMARY_LENGTH` (60), so the length half of the check rejects each before the placeholder half is asked.
   `am`'s `test_the_placeholder_set_is_what_rejects_a_placeholder_once_the_floor_is_lowered` proved the placeholder half
   by lowering the floor to 0 with `monkeypatch`; `unlit` does not rewrite the module's constants in a test. The
   reshaped tests (`G::test_a_placeholder_word_is_refused_in_any_case_and_padding`,
   `G::test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor`) prove each word is refused in any case
   and padding, and pin the set and the floor; deleting the placeholder half of the condition would not fail them.
2. **An infinite count renders as `inf`, not JavaScript's `Infinity`**, in the unusable-counts warning (`(inf/3)`).
   Carried as is and pinned by `G::test_review_gate[an infinite count warns as inf]`; `am` has no test of it.
3. **`review_blockers_gate` renders non-string blockers with Python `str`** (`{'a': 1}`), unlike
   `critic_blockers_gate`, which renders them JSON-style. Carried as is, pinned by
   `G::test_review_blockers_gate[non-string blockers are rendered with python str]`.
4. **The five tests 03.1.4.2's map left for this card** are carried (`## Carried from test_results.py` below).
   `docs/project/engine-test-map/test_results.md`, its Finding 1 and its five `left` rows are not edited (another
   card's file); this map is where they now point.
5. **`review_blockers_gate` raises `TypeError` on a truthy `unresolved_blockers` with no iteration** (`5`, `True`),
   unlike every other gate on content. Carried as is, pinned by
   `G::test_unresolved_blockers_with_no_iteration_is_a_type_error`; `am` has no test of it.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `verification_gate`, `MIN_SUMMARY_LENGTH`, `PLACEHOLDER_SUMMARIES`, `count_of`, `review_gate`, `is_plan_hash`, `plan_hash_mismatch`, `plan_hash_gate`, `stale_branch_gate`, `exploration_output_gate`, `verification_passed_gate`, `implement_blocked_gate`, `critic_blockers_gate`, `review_blockers_gate`, `plan_hash_gate_adapter` | `unlit/modules/workflow/application/logic/gates.py` |
| `_json`, `_field`, `_either_field`, `_JS_DECIMAL`, `_js_number`, `_is_integer`, `_js_text`, `_PLAN_HASH`, `_plan_hash_of` | `unlit/modules/workflow/application/logic/gates.py` (private; proved through the public gates) |

## Tests

`G` is `tests/modules/workflow/application/logic/test_gates.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_discovered_suite_proceeds:30` | reshaped | `G::test_verification_gate[a discovered suite proceeds]` | |
| `test_an_empty_suite_is_a_hard_stop_not_a_warning:34` | reshaped | `G::test_verification_gate[an empty suite from exploration is a hard stop]` | the whole verdict, not substrings |
| `test_the_empty_suite_stop_names_the_caller_when_the_caller_supplied_the_empty_list:40` | reshaped | `G::test_verification_gate[an empty suite from the caller names the caller, an empty suite from exploration is a hard stop]` | |
| `test_allow_no_verification_true_is_the_only_way_past_an_empty_suite:49` | reshaped | `G::test_verification_gate[the opt-out exactly true lets an empty suite through]` | |
| `test_a_truthy_stand_in_does_not_open_the_gate:54` | reshaped | `G::test_verification_gate[the text true does not open the gate, one does not open the gate, an empty dict does not open the gate, the text yes does not open the gate]` | |
| `test_a_discovered_suite_proceeds_whatever_the_other_two_arguments_say:59` | reshaped | `G::test_verification_gate[a suite proceeds though the opt-out is false and the caller provided, a suite proceeds though the other two are none]` | |
| `test_the_blocked_detail_always_offers_the_three_remedies:65` | reshaped | `G::test_verification_gate[an empty suite from exploration is a hard stop, an empty suite from the caller names the caller]` | both whole verdicts end with the three remedies |
| `test_a_real_summary_and_plausible_verification_pass_the_gate:87` | reshaped | `G::test_exploration_output_gate[a real summary and a plausible suite pass]` | |
| `test_the_1296_placeholder_output_is_caught_as_a_short_summary:92` | reshaped | `G::test_exploration_output_gate[the placeholder output is caught as a short summary]` | the whole verdict, which has no `blocked` key |
| `test_a_summary_that_is_exactly_a_placeholder_word_is_caught:99` | reshaped | `G::test_exploration_output_gate[todo is caught, TBD is caught, n/a is caught, the word None is caught, placeholder is caught]` | |
| `test_the_placeholder_set_is_what_rejects_a_placeholder_once_the_floor_is_lowered:106` | reshaped | `G::test_a_placeholder_word_is_refused_in_any_case_and_padding` and `G::test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor` | no `monkeypatch`; the placeholder half is not reached at the floor (Finding 1) |
| `test_the_summary_floor_is_exactly_sixty_characters:127` | reshaped | `G::test_exploration_output_gate[a summary of sixty characters passes, a summary of fifty-nine characters is short]` and `G::test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor` | |
| `test_a_padded_placeholder_word_is_stripped_before_the_lookup:142` | reshaped | `G::test_exploration_output_gate[a padded word is stripped before it is quoted]` | |
| `test_a_long_whitespace_only_summary_is_short_once_stripped:149` | reshaped | `G::test_exploration_output_gate[a long blank summary is short once stripped]` | |
| `test_a_missing_or_non_string_summary_returns_a_verdict_instead_of_raising:155` | reshaped | `G::test_exploration_output_gate[no explore result is a short summary, an empty explore result is a short summary, a none summary is a short summary, a number summary is rendered as text]` | |
| `test_a_verification_mapping_without_full_suite_is_caught_not_raised:160` | reshaped | `G::test_exploration_output_gate[a verification without a suite is not an array]` | |
| `test_caller_provided_verification_must_come_back_exactly_unchanged:165` | reshaped | `G::test_exploration_output_gate[the caller's suite returned unchanged passes]` | |
| `test_any_deviation_from_caller_provided_verification_fails:171` | reshaped | `G::test_exploration_output_gate[any change to the caller's suite is caught]` | |
| `test_an_implausible_but_exactly_matching_full_suite_passes:180` | reshaped | `G::test_exploration_output_gate[an implausible suite that matches the caller's exactly passes]` | |
| `test_a_caller_provided_mapping_without_full_suite_expects_an_empty_list:188` | reshaped | `G::test_exploration_output_gate[a caller mapping without a suite expects an empty list, a caller mapping without a suite refuses a returned suite]` | |
| `test_a_python_equal_but_json_different_list_is_still_a_deviation:201` | reshaped | `G::test_exploration_output_gate[true and one differ as json text]` | |
| `test_an_explore_with_no_verification_key_at_all_is_caught_not_raised:210` | reshaped | `G::test_exploration_output_gate[no verification at all is not an array]` | |
| `test_a_non_array_full_suite_is_caught:216` | reshaped | `G::test_exploration_output_gate[a string suite is not an array, a dict suite is not an array, a number suite is not an array, a none suite is not an array]` | |
| `test_a_single_letter_full_suite_command_is_caught:225` | reshaped | `G::test_exploration_output_gate[a single letter command is implausible]` | |
| `test_a_non_string_or_too_short_entry_is_caught_not_raised:234` | reshaped | `G::test_exploration_output_gate[a number entry is implausible, a none entry is implausible, a list entry is implausible, a padded single letter entry is implausible, an empty entry is implausible]` | |
| `test_an_entry_json_cannot_serialise_still_produces_a_verdict:241` | moved | `G::test_an_entry_json_cannot_encode_still_gets_a_verdict` | the rendered object holds an address, so the detail's start and the keys are compared |
| `test_an_empty_full_suite_is_not_an_implausible_command:248` | reshaped | `G::test_exploration_output_gate[an empty suite is not an implausible command]` | |
| `test_an_empty_caller_provided_mapping_takes_the_plausibility_branch:256` | reshaped | `G::test_exploration_output_gate[an empty caller mapping takes the plausibility branch and passes a real suite, an empty caller mapping takes the plausibility branch and refuses a single letter]` | |
| `test_a_real_number_is_returned_as_is:273` | reshaped | `G::test_count_of[three is three, zero is zero, a negative number is itself, a fraction is itself]` | |
| `test_a_numeric_string_is_parsed:278` | reshaped | `G::test_count_of[the text three is three, padded text is stripped, a decimal text is parsed, a signed text is parsed, an exponent is parsed, tabs and newlines are stripped]` | the value itself, not `_is_integer` of it |
| `test_a_numeric_string_parses_to_its_value:282` | reshaped | `G::test_count_of[the text three is three, padded text is stripped, an exponent is parsed]` | |
| `test_an_unusable_value_is_not_a_number_and_not_zero:291` | reshaped | `G::test_an_unusable_count_is_nan_never_zero[none is not a count, empty text is not a count, blank text is not a count, a word is not a count, a list is not a count, a dict is not a count, an object is not a count, bytes are not a count, a complex number is not a count]` | `nan` is never zero and never whole, so `math.isnan` carries all three asserts |
| `test_a_bool_is_not_a_count:299` | reshaped | `G::test_an_unusable_count_is_nan_never_zero[true is not a count, false is not a count]` | |
| `test_a_python_only_numeric_spelling_is_unusable:307` | reshaped | `G::test_an_unusable_count_is_nan_never_zero[an underscore number is not a count, an arabic-indic digit is not a count, the text inf is not a count, the text Infinity is not a count, the text nan is not a count, a hex number is not a count, a comma number is not a count]` | |
| `test_is_integer_matches_number_is_integer:313` | left | — | calls the private `_is_integer`; each case is proved through `review_gate`: `3`, `3.0` by `G::test_review_gate[a clean tree with tagged commits proceeds, a whole float count is usable and renders without a tail]`, `-0.0` by `[negative zero is zero commits]`, `1.5` by `[a fractional commit count warns]`, `nan` by `[a nan tagged count warns]`, `inf` by `[an infinite count warns as inf]`, `True` by `[a true commit count warns]`, `"3"` and `None` by `[numeric text counts proceed, a none commit count warns]` |
| `test_js_text_renders_values_the_way_a_template_literal_does:325` | left | — | calls the private `_js_text`; each case is proved through a public verdict: `None` by `G::test_review_gate[a none commit count warns]`, `True` by `[a true commit count warns]`, `False` by `[a false commit count warns as false]`, `"three"` by `[a word commit count warns]`, `""` by `[an empty commit count warns]`, `3` and `3.0` by `[an untagged commit stops at implement, a whole float count is usable and renders without a tail]`, `1.5` by `[a fractional commit count warns]`, `nan` by `[a nan tagged count warns]`; a list by `G::test_implement_blocked_gate[a list result blocks]` and `G::test_verification_passed_gate[a list result blocks rendered as json]` |
| `test_a_clean_tree_with_tagged_commits_proceeds_to_ship:352` | reshaped | `G::test_review_gate[a clean tree with tagged commits proceeds]` | |
| `test_a_dirty_worktree_stops_the_run_before_anything_is_pushed:356` | reshaped | `G::test_review_gate[a dirty tree stops with its evidence]` | |
| `test_whitespace_only_porcelain_is_a_clean_tree:365` | reshaped | `G::test_review_gate[a lone newline is a clean tree, spaces are a clean tree, mixed whitespace is a clean tree, empty porcelain is a clean tree]` | |
| `test_the_dirty_tree_check_runs_before_the_commit_counts:371` | reshaped | `G::test_review_gate[the dirty tree is judged before the counts]` | |
| `test_a_non_string_porcelain_is_coerced_not_raised_on:380` | reshaped | `G::test_review_gate[a zero porcelain is a clean tree, a false porcelain is a clean tree, a none porcelain is a clean tree, a number porcelain is dirt rendered as text, a list porcelain is dirt rendered as json]` | |
| `test_zero_commits_stops_the_run_as_an_implement_failure:389` | reshaped | `G::test_review_gate[zero commits stop at implement]` | |
| `test_an_untagged_commit_stops_the_run_because_a_later_run_would_hard_reset_it:395` | reshaped | `G::test_review_gate[an untagged commit stops at implement]` | |
| `test_more_trailers_than_commits_is_not_a_failure:403` | reshaped | `G::test_review_gate[more trailers than commits proceeds]` | |
| `test_unusable_counts_warn_and_skip_rather_than_blocking_or_passing:424` | reshaped | `G::test_review_gate[a none commit count warns, an empty commit count warns, a word commit count warns, a fractional commit count warns, a none tagged count warns, a nan tagged count warns, a true tagged count warns, a true commit count warns, an underscore commit count warns, a list tagged count warns]` | the whole warning, naming both raw values |
| `test_the_warn_names_both_raw_reported_values_js_style:434` | reshaped | `G::test_review_gate[the warning names both raw values js style]` | |
| `test_a_missing_or_non_mapping_review_warns_instead_of_raising:440` | reshaped | `G::test_review_gate[no review warns, an empty review warns, a review with neither spelling warns, a text review warns, a list review warns, a number review warns]` | |
| `test_a_numeric_string_count_is_still_usable:448` | reshaped | `G::test_review_gate[numeric text counts proceed, numeric text counts render without a float tail]` | |
| `test_numeric_string_counts_are_rendered_without_a_python_float_tail:456` | reshaped | `G::test_review_gate[numeric text counts render without a float tail]` | |
| `test_a_zero_count_from_a_numeric_string_still_blocks_as_implement:463` | reshaped | `G::test_review_gate[a zero from numeric text stops at implement]` | |
| `test_a_plan_hash_is_exactly_eight_lowercase_hex_characters:476` | reshaped | `G::test_is_plan_hash[mixed hex is a plan hash, zeros are a plan hash, fs are a plan hash, digits are a plan hash]` | |
| `test_anything_else_is_not_a_plan_hash:496` | reshaped | `G::test_is_plan_hash[upper case is not a plan hash, seven characters are not a plan hash, nine characters are not a plan hash, a non hex letter is not a plan hash, empty text is not a plan hash, leading spaces are not a plan hash, a trailing space is not a plan hash, none is not a plan hash, a number is not a plan hash, bytes are not a plan hash, a list is not a plan hash]` | |
| `test_a_trailing_newline_does_not_sneak_a_hash_through:500` | reshaped | `G::test_is_plan_hash[a trailing newline is not a plan hash]` | |
| `test_matching_hashes_report_no_drift:507` | reshaped | `G::test_plan_hash_mismatch[matching hashes report no drift]` | |
| `test_a_reported_hash_that_differs_from_the_recorded_one_is_a_warning_text:511` | reshaped | `G::test_plan_hash_mismatch[a differing reported hash is a warning text]` | the whole text |
| `test_drift_is_not_claimed_when_either_hash_is_unusable:530` | reshaped | `G::test_plan_hash_mismatch[no recorded hash claims no drift, no reported hash claims no drift, an empty reported hash claims no drift, a malformed recorded hash claims no drift, an upper case reported hash claims no drift, two missing hashes claim no drift, a number recorded hash claims no drift]` | |
| `test_the_wrapper_returns_none_or_a_warn_verdict:536` | reshaped | `G::test_plan_hash_gate[matching hashes pass, a missing recorded hash passes, a drift is a warning never a block]` | |
| `test_verification_passed_gate_passes_a_green_suite:543` | reshaped | `G::test_verification_passed_gate[a green suite passes]` | |
| `test_verification_passed_gate_blocks_a_red_suite_and_carries_its_detail:547` | reshaped | `G::test_verification_passed_gate[a red suite blocks with its detail]` | |
| `test_verification_passed_gate_blocks_a_truthy_stand_in_for_passed:555` | reshaped | `G::test_verification_passed_gate[a truthy stand-in for passed blocks with the result as json]` | |
| `test_verification_passed_gate_blocks_anything_that_is_not_a_result_mapping:563` | reshaped | `G::test_verification_passed_gate[no result blocks]` | |
| `test_a_critic_that_found_no_blockers_lets_the_run_continue:580` | reshaped | `G::test_critic_blockers_gate[no blockers lets the run continue]` | |
| `test_blockers_stop_the_run_at_validation_and_carry_the_critics_reason:585` | reshaped | `G::test_critic_blockers_gate[blockers stop with the critic's reason]` | |
| `test_blockers_with_no_usable_reason_fall_back_to_the_js_wording:598` | reshaped | `G::test_critic_blockers_gate[a none reason falls back, an empty reason falls back, a blank reason falls back, a whitespace reason falls back, a false reason falls back, a zero reason falls back]` | |
| `test_a_result_with_no_reason_key_at_all_still_blocks:607` | reshaped | `G::test_critic_blockers_gate[an absent reason falls back]` | |
| `test_a_dead_validator_is_itself_a_block:612` | reshaped | `G::test_critic_blockers_gate[a dead validator blocks]` | |
| `test_a_non_mapping_result_is_the_dead_validator_verdict:623` | reshaped | `G::test_critic_blockers_gate[a text result is a dead validator, a list result is a dead validator, a number result is a dead validator, a zero result is a dead validator, a true result is a dead validator, an object result is a dead validator]` | |
| `test_any_truthy_blockers_value_blocks_without_raising:631` | reshaped | `G::test_critic_blockers_gate[one as blockers blocks, the text yes as blockers blocks, a list as blockers blocks, a dict as blockers blocks, a fraction as blockers blocks, a negative as blockers blocks]` | |
| `test_any_falsy_blockers_value_passes:637` | reshaped | `G::test_critic_blockers_gate[false blockers pass, zero blockers pass, empty text blockers pass, none blockers pass, an empty list of blockers passes, an empty dict of blockers passes]` | |
| `test_a_missing_blockers_key_passes_rather_than_blocking:641` | reshaped | `G::test_critic_blockers_gate[a missing blockers key passes]` | |
| `test_a_non_string_reason_is_rendered_js_style_not_as_a_python_repr:647` | reshaped | `G::test_critic_blockers_gate[a dict reason is rendered as json]` | |
| `test_a_boolean_reason_renders_as_json_not_as_python:652` | reshaped | `G::test_critic_blockers_gate[a true reason is rendered as json]` | |
| `test_review_gate_reads_the_snake_case_counts_a_dumped_result_carries:664` | reshaped | `G::test_review_gate[snake case counts proceed]` | |
| `test_a_snake_case_zero_commit_count_blocks_instead_of_warning:671` | reshaped | `G::test_review_gate[snake case zero commits stop at implement]` | |
| `test_snake_case_untagged_commits_still_block:679` | reshaped | `G::test_review_gate[snake case untagged commits stop]` | |
| `test_a_review_that_reports_neither_spelling_still_warns:685` | reshaped | `G::test_review_gate[a review with neither spelling warns]` | |
| `test_exploration_output_gate_accepts_the_snake_case_suite_a_model_dumps:691` | reshaped | `G::test_exploration_output_gate[a snake case suite passes]` | |
| `test_a_snake_case_suite_that_is_not_a_list_still_returns_the_array_verdict:700` | reshaped | `G::test_exploration_output_gate[a snake case string suite is not an array, a snake case dict suite is not an array, a snake case number suite is not an array, a snake case none suite is not an array]` | |
| `test_an_implausible_snake_case_command_is_still_caught:707` | reshaped | `G::test_exploration_output_gate[a snake case single letter command is implausible]` | |
| `test_implement_blocked_gate_passes_a_coder_that_was_not_blocked:733` | reshaped | `G::test_implement_blocked_gate[a coder that was not blocked passes]` | |
| `test_implement_blocked_gate_blocks_at_implement_with_the_coders_reason:737` | reshaped | `G::test_implement_blocked_gate[a blocked coder stops with its reason]` | |
| `test_implement_blocked_gate_strips_the_reason_it_carries:747` | reshaped | `G::test_implement_blocked_gate[the reason is stripped]` | |
| `test_implement_blocked_gate_still_blocks_when_the_coder_gave_no_reason:753` | reshaped | `G::test_implement_blocked_gate[a none reason still blocks, an empty reason still blocks, a blank reason still blocks, a whitespace reason still blocks]` | |
| `test_implement_blocked_gate_still_blocks_when_the_reason_key_is_absent:759` | reshaped | `G::test_implement_blocked_gate[an absent reason still blocks]` | |
| `test_implement_blocked_gate_passes_a_truthy_stand_in_for_blocked:766` | reshaped | `G::test_implement_blocked_gate[the text true is not blocked, one is not blocked, the text yes is not blocked, a list is not blocked]` | |
| `test_implement_blocked_gate_ignores_a_reason_when_not_blocked:772` | reshaped | `G::test_implement_blocked_gate[a reason without blocked is ignored]` | |
| `test_implement_blocked_gate_blocks_anything_that_is_not_a_result_mapping:777` | reshaped | `G::test_implement_blocked_gate[no result blocks, a text result blocks, a list result blocks, a number result blocks, a true result blocks]` | the whole verdict, each value rendered |
| `test_plan_hash_gate_adapter_compares_the_recorded_hash_to_the_review_result:783` | reshaped | `G::test_plan_hash_gate_adapter[the review agrees with the record, the review differs from the record, two missing results pass]` and `G::test_the_plan_hash_adapter_is_named_by_its_module_and_qualname` | the module is now `unlit.modules.workflow.application.logic.gates`; the qualname is pinned too |
| `test_a_review_hash_that_differs_from_the_recorded_one_warns_and_never_blocks:793` | reshaped | `G::test_plan_hash_gate_adapter[a differing review hash warns and never blocks]` | |
| `test_the_plan_hash_adapter_passes_when_either_result_is_missing:802` | reshaped | `G::test_plan_hash_gate_adapter[a none docs commit passes, an empty docs commit passes, a text docs commit passes, a number docs commit passes, a list docs commit passes, a none review passes, an empty review passes, a text review passes, a number review passes, a list review passes]` | its two asserts per value are two rows |
| `test_the_plan_hash_adapter_binds_with_no_arguments_at_all:807` | moved | `G::test_the_plan_hash_adapter_passes_with_no_arguments` | |
| `test_a4_regression_trailers_counted_by_the_recorded_hash_proceed_though_the_live_file_changed:813` | moved | `G::test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed` | the run id and the `recorded != live` assert on two literals are dropped |
| `test_a4_numbers_with_a_live_file_hash_reported_still_proceed_with_a_warning:832` | reshaped | `G::test_trailers_counted_by_the_recorded_hash_proceed_though_the_live_plan_changed` and `G::test_plan_hash_gate_adapter[a live file hash reported by the review warns]` | the whole warning |
| `test_no_unresolved_blockers_passes:843` | reshaped | `G::test_review_blockers_gate[no unresolved blockers passes]` | |
| `test_unresolved_blockers_block_review:847` | reshaped | `G::test_review_blockers_gate[unresolved blockers block and are named]` | |
| `test_a_dead_reviewer_blocks:857` | reshaped | `G::test_review_blockers_gate[a dead reviewer blocks]` | |
| `test_any_non_mapping_review_result_is_the_dead_reviewer_verdict:865` | reshaped | `G::test_review_blockers_gate[a list result is a dead reviewer, a text result is a dead reviewer, a number result is a dead reviewer, a true result is a dead reviewer]` | |
| `test_a_review_with_no_blockers_key_or_a_null_one_passes:873` | reshaped | `G::test_review_blockers_gate[a review without the key passes, a none list passes, findings never gate]` | |
| `test_a_single_blocker_is_counted_and_named:879` | reshaped | `G::test_review_blockers_gate[a single blocker is counted and named]` | |
| `test_non_string_blockers_are_rendered_not_raised_on:886` | reshaped | `G::test_review_blockers_gate[non-string blockers are rendered with python str]` | Finding 3 |

## Carried from test_results.py

The five tests `docs/project/engine-test-map/test_results.md` left for this card (its Finding 1; Finding 4 here).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_a_dumped_clean_review_passes_the_real_review_gate:599` | reshaped | `G::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped by alias passes]` | |
| `test_a_dump_without_by_alias_is_judged_by_the_real_review_gate_too:605` | reshaped | `G::test_a_dumped_review_result_is_judged_by_the_review_gate[a clean review dumped plain passes]` | that the plain dump has `commit_count` and not `commitCount` is `tests/modules/workflow/domain/test_results.py::test_a_plain_dump_names_every_field_in_snake_case` |
| `test_a_dumped_review_with_no_commits_blocks_on_implement:615` | reshaped | `G::test_a_dumped_review_result_is_judged_by_the_review_gate[a dumped review with no commits stops at implement]` | the whole verdict |
| `test_a_dumped_explore_result_passes_the_real_exploration_output_gate:632` | reshaped | `G::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[a real explore result dumped by alias passes]` | the summary is this file's `REAL_SUMMARY`, over 60 characters |
| `test_the_models_leave_an_empty_summary_for_the_gate_to_judge:645` | reshaped | `G::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[an empty summary the model allowed is stopped by the gate]` | the whole verdict |

## Added

| verdict | `unlit` test | note |
|---|---|---|
| added | `G::test_a_suite_with_no_length_is_a_type_error` | `verification_gate(None, ...)` raises `TypeError`, carried as is |
| added | `G::test_exploration_output_gate[the snake case suite wins when both spellings are present]` | both spellings at once |
| added | `G::test_count_of[infinity is itself, a leading point is parsed]` | |
| added | `G::test_review_gate[a whole float count is usable and renders without a tail, negative zero is zero commits, an infinite count warns as inf, a false commit count warns as false]` | the cases of `_is_integer` and `_js_text` through the public gate; Finding 2 |
| added | `G::test_review_gate[the snake case count wins when both spellings are present]` | both spellings at once |
| added | `G::test_verification_passed_gate[the detail is stripped, a list result blocks rendered as json]` | |
| added | `G::test_stale_branch_gate` | `am` has no test of `stale_branch_gate` |
| added | `G::test_unresolved_blockers_with_no_iteration_is_a_type_error` | Finding 5 |
| added | `G::test_a_dumped_explore_result_is_judged_by_the_exploration_output_gate[a real explore result dumped plain passes]` | the snake_case `full_suite` of a plain dump is read too |
````

- [ ] **Step 2: Check the row count and every cited row**

Run:

```bash
test "$(grep -c '^| `test_' docs/project/engine-test-map/test_reducers.md)" = 105 && echo rows-ok
grep -c "^def test_" /home/mtts/Code/agent-manager-pin/tests/steps/test_reducers.py
timeout 300 uv run pytest -q --co tests/modules/workflow/application/logic/test_gates.py | grep :: | sed 's/^[^:]*:://' > /tmp/gate-ids.txt
python3 - <<'EOF'
import re
ids = set(open("/tmp/gate-ids.txt").read().split("\n"))
funcs = {i.split("[")[0] for i in ids if i}
text = open("docs/project/engine-test-map/test_reducers.md").read()
bad = []
for func, rows in re.findall(r"`G::(test_\w+)(?:\[([^\]]*)\])?`", text):
    if func not in funcs:
        bad.append(func)
    for row in rows.split(", ") if rows else []:
        if f"{func}[{row}]" not in ids:
            bad.append(f"{func}[{row}]")
for rows in re.findall(r"`\[([^\]]*)\]`", text):
    for row in rows.split(", "):
        if not any(i.endswith(f"[{row}]") for i in ids):
            bad.append(row)
print("missing:", bad)
EOF
```

Expected: `rows-ok` (100 `am` rows in `## Tests` plus 5 in `## Carried from test_results.py`), then `100`, then
`missing: []`.

- [ ] **Step 3: Run the gates once more**

Run: `uv run ruff check && uv run xarch check --strict | grep -E "^OK|weak"`
Expected: `All checks passed!` then `OK: no violations`.

- [ ] **Step 4: Commit**

```bash
git add docs/project/engine-test-map/test_reducers.md
git commit -m "docs: the test map for am's tests/steps/test_reducers.py"
```

---

## Self-review against the spec

- **B1** `verification_gate`, identity on `True`, both sources, the `TypeError`: Task 1 (`gates.py`;
  `test_verification_gate`, `test_a_suite_with_no_length_is_a_type_error`).
- **B2** the constants: Task 1 (`test_the_placeholder_words_are_exactly_eight_and_each_under_the_floor`).
- **B3** `exploration_output_gate`, steps 1-5, the empty-mapping case, the unencodable entry: Task 1
  (`test_exploration_output_gate`, `test_an_entry_json_cannot_encode_still_gets_a_verdict`,
  `test_a_placeholder_word_is_refused_in_any_case_and_padding`).
- **B4** `count_of`: Task 1 (`test_count_of`, `test_an_unusable_count_is_nan_never_zero`).
- **B5** `review_gate`, steps 1-5, both spellings, float counts: Task 2 (`test_review_gate`).
- **B6, B7** `is_plan_hash`, `plan_hash_mismatch`, `plan_hash_gate`: Task 2.
- **B8** `stale_branch_gate`: Task 2 (`test_stale_branch_gate`, spec test 20).
- **B9** `verification_passed_gate`, `implement_blocked_gate`: Task 3.
- **B10** `critic_blockers_gate`, `review_blockers_gate` (with its `TypeError`, Finding 5),
  `plan_hash_gate_adapter` (defaults, `__module__`, `__qualname__`): Tasks 2 and 3.
- **B11** private helpers kept private, never imported by a test: Task 1 code; Task 3 Step 5's `grep`.
- **B12** module docstring and every function docstring as the table gives; no `#` comment: Task 1 Steps 3 and 5.
- **B13** tests 1-23 with the rows the spec lists: 1-8 Task 1, 9-16 and 20 Task 2, 17-19 and 21-23 Task 3. Every
  `am:<line>` the spec cites is carried by a row named in the map.
- **The test map**: Task 4, checked by script for 100 rows in order and for every cited row id.
- **Done when**: Task 3 Step 5 and Task 4 Step 3 run the three gates.
- Placeholders: none; every step carries its code or command. Names used across tasks (`REAL_SUMMARY`, `SHORT`,
  `clean`, `drift`, the gate names) are spelled the same in each.
<!-- task-pipeline: validated -->
