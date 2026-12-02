# 03.1.4.3 workflow: the gates that judge a result — spec

Card `c386b8bf`, milestone 1 (inner rings) of phase 03, third subtask of story S4 (`22e2eb92`, "the model, the result
models and the gates"). Built on `cebc134`. Blocked by 03.1.4.2 (`c21cfc5c`, the result models, done).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>`,
with source paths under `src/agent_manager/` and test paths under `tests/`. Never edit, import or install it.

## Intent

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

## Inherited constraints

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

## Placement (verified with `uv run xarch where`)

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

### Files

- Create `unlit/modules/workflow/application/logic/gates.py`.
- Create `tests/modules/workflow/application/logic/test_gates.py`.
- Create `docs/project/engine-test-map/test_reducers.md`.

No other file changes. In particular `docs/project/engine-test-map/test_results.md` (03.1.4.2's map) is not edited;
this card's map says where its five `left` tests went.

## Behaviour

All public names are importable from `unlit.modules.workflow.application.logic.gates`. Each gate is total over its
content: malformed content gives a verdict, never an exception, with the two exceptions in B1 and B10
(`review_blockers_gate` on an `unresolved_blockers` that is truthy and has no iteration). In the texts below,
`—` is U+2014 (em dash), as in the source; `js(x)` and `json(x)` are the two renderings of B11.

### B1. `verification_gate(suite_cmds: list[str], allow_no_verification: object, caller_provided: object) -> dict[str, str] | None` (`am:steps/reducers.py:30-59`)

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

### B2. `MIN_SUMMARY_LENGTH = 60`, `PLACEHOLDER_SUMMARIES = frozenset({"test", "todo", "tbd", "n/a", "na", "none", "placeholder", "unknown"})` (`:68-71`)

Public module constants, values unchanged.

### B3. `exploration_output_gate(explore: object, provided_verification: object) -> dict[str, str] | None` (`:280-319`)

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

### B4. `count_of(value: object) -> float | int` (`:162-170`)

- A `bool` → `nan`.
- An `int` or `float` → itself (including `nan`, `inf`, negatives and fractions).
- A `str` that is not blank once stripped → parsed with the JavaScript `Number()` decimal grammar
  `[+-]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][+-]?[0-9]+)?` on the stripped text, as a `float`; text outside that
  grammar (`"1_0"`, `"٣"`, `"inf"`, `"Infinity"`, `"nan"`, `"0x10"`, `"1,0"`, `"three"`) → `nan`.
- Anything else (`None`, `""`, blank text, lists, dicts, bytes, complex, any object) → `nan`. Never `0`.

### B5. `review_gate(review: object, branch: object, base_branch: object) -> dict[str, str] | None` (`:181-226`)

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

### B6. `is_plan_hash(value: object) -> bool` (`:232-237`)

`True` only for a `str` that is exactly 8 characters of `[0-9a-f]`, matched in full (`"a1b2c3d4\n"` is `False`).

### B7. `plan_hash_mismatch(recorded: object, reported: object) -> str | None`, `plan_hash_gate(recorded: object, reported: object) -> dict[str, str] | None` (`:247-266`)

- `plan_hash_mismatch`: `None` when either value is not a plan hash (B6) or they are equal; otherwise
  `f"review reported plan_hash {reported}, but docs_commit recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have changed after its trailers were written)."`
- `plan_hash_gate`: `None` when the mismatch is `None`, else `{"warn": <that text>}`. Never blocks.

### B8. `stale_branch_gate(result: object) -> dict[str, str] | None` (`:269-277`)

`None` when the `preserved_ref` field is falsy or absent, or `result` is not a mapping; otherwise
`{"warn": f"branch held only commits of an older plan; preserved at {preserved} and recreated from the base"}`.
(`am` has no test of it; this card adds one, B13 test 20.)

### B9. `verification_passed_gate`, `implement_blocked_gate` (`:330-377`)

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

### B10. `critic_blockers_gate`, `review_blockers_gate`, `plan_hash_gate_adapter` (`:388-468`)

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

### B11. The private helpers (kept private, proved only through public names)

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

### B12. Module text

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

### Error paths

- No other gate raises on content: a non-mapping, an absent key, a wrong type, a value JSON cannot encode, `nan`, a bytes
  value all give a verdict or `None`.
- The only raises are B1's `TypeError` for a `suite_cmds` with no length and B10's `TypeError` for a truthy
  `unresolved_blockers` with no iteration (`5`).

## B13. Tests (`tests/modules/workflow/application/logic/test_gates.py`)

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

### Out of the test file

No test reaches `_is_integer` or `_js_text`; their two `am` tests (313, 325) are `left`, each case proved by a row named
in test 9, 17 or 18.

## The test map (`docs/project/engine-test-map/test_reducers.md`)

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

## Hand-off to the planner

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

## Out of scope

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

## Done when

- `unlit/modules/workflow/application/logic/gates.py` defines B1-B12 and nothing else.
- `tests/modules/workflow/application/logic/test_gates.py` holds tests 1-23, all passing, none skipped or xfailed,
  none importing a private name, none using `monkeypatch`.
- `docs/project/engine-test-map/test_reducers.md` lists all 100 `am` tests, the five carried ones, the added tests,
  and Findings 1-5.
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` are all green.
