# 07.3.8 runs: the done comment says what was advised and what was not verified

Card `9d40c89e`, story S3 of M07, after 07.3.7. Plan: card 07.3.8 of
`docs/repository-roles-spec:docs/superpowers/plans/2026-12-08-phase-07-revised.md` (lines 580-598), called **the
plan** below. Parent design: `docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`
(commit `2820681f`), called **the revised spec**: section 4 "An own step's answer" (lines 140-165, the advice rule at
lines 162-163), section 7.3 "The documents, and `verify`" (lines 286-296, the done comment at lines 292-294),
section 11 "Contracts that hold" (lines 372-394), section 13 (line 423), sections 14 and 16 (lines 429-440, 461-464).
The plan's "Global Constraints" (lines 40-55) and "Review Focus" (lines 57-72) bind this card.
Commit: `runs: the done comment says what was advised and what was not verified`.

## 0. Stop condition met: a pin turns, and that is the maintainer's call

The plan (line 595-596) says: *"If an existing test builds a done comment from results with no `verify` entry and
pins its body, stop and report it: turning that pin is the maintainer's call."* One does:

- `tests/modules/runs/application/logic/test_comments.py:311-326`,
  `test_agent_reason_and_done_read_attributes_as_well_as_keys`. Its `results` hold `implement`, `review` and `spec`
  (attribute objects, `AResult`), no `verify`. It asserts the exact body:

  ```
  unlit · done · run r1
  branch: m12/task-x-476f1040
  commits: 3
  Plan-Hash: abcd1234
  spec: docs/superpowers/specs/s.md
  review findings fixed: 2
  unlit-key: r1/card-476f1040/done
  ```

  Under rule 3.2 below the body gains `verified: nothing (this flow has no verify step)` between the `spec:` line and
  `review findings fixed: 2`, so this assertion turns red.

The revised spec's section 11 (lines 381-383) names the only tests that turn in this milestone, and this pin is not
among them; the plan's Global Constraints (lines 45-46) say the same. So **the implementer does not turn this pin
on their own.** Until the maintainer records a decision on the card (a comment on card `9d40c89e`, or a resume brief
that states it), the implement phase answers `blocked: true` with the reason above.

**The options, for the maintainer:**

| | Option | What changes | Cost |
|---|---|---|---|
| A (recommended) | Turn the pin: insert `"verified: nothing (this flow has no verify step)",` after the `spec:` line of its expected body | one assertion's expected value; nothing loosened (the body stays pinned whole, one line longer) | the pin now also proves the no-verify line for results read by attribute |
| B | Add `"verify": VERIFY` to the pin's `results` and `"verified: \`uv run pytest\`",` to its expected body | the pin's input and expected value | the pin no longer covers a results mapping without `verify` |
| C | Narrow the rule so that the no-verify line needs something other than a missing `verify` entry | `compose_done`'s signature and its callers (`card_outcome_comment.py:37`, `lane_service.py:238`) | outside the plan's card text; needs a revised plan |

Why A is safe: a walk of the built-in flow that reaches `done` always has a `verify` entry (the built-in `verify`
phase is not skipped, and `Verify.run_suite`, `unlit/modules/workflow/application/services/verify.py:23-73`, always
answers a mapping, also with `--allow-no-verification` and an empty suite), and a resumed walk keeps the results its
checkpoint restored. The pin's input is a unit fixture, not a body a real built-in run can produce. So turning it
changes no body a run of today posts (revised spec 11, lines 374-378, "no declaration, no difference").

Everything below assumes option A. Under B, only test 5.5 changes as that row says; under C, this spec is
re-written.

## 1. What this card makes true

1. **Advice reaches the card.** A done comment gains one line `advice (<step>): <feedback>` for each own step whose
   answer carries a non-blank `feedback` (revised spec 4, lines 162-163). It is the first agent text that comment
   holds (deviation 5, revised spec 11, line 390).
2. **A flow without `verify` says so.** When the walk's results hold no `verify` entry, the done comment says
   `verified: nothing (this flow has no verify step)` where the `verified:` line stands (revised spec 7.3, lines
   292-294).
3. **No declaration, no difference** (revised spec 11, lines 374-378). A done comment of the built-in flow, whose
   results always hold `verify` and never an `{ok, feedback}` answer, is byte for byte what it is today.

## 2. The landed shape (the code wins)

Read on this base (HEAD `15765e1b`, 07.3.7 landed):

- `compose_done(*, run_id, card_id, results, branch, resumed_at) -> Comment`
  (`unlit/modules/runs/application/logic/comments.py:134-174`). Its lines, in order, each present only when its source
  is: `(resumed at <phase>)`, `branch: <branch>`, `commits: <n>`, `Plan-Hash: <h>`, `spec: <path>`, `plan: <path>`,
  `verified: <commands>`, `review findings fixed: <n>`. The header `unlit · done · run <run_id>` and the key line
  `unlit-key: <run_id>/<card_id>/done` frame them; `_render` (`:66-100`, no `quote`) cuts the joined middle lines
  when the body passes `CAP` (1500) and keeps the header and the key line whole, with the marker
  `… (truncated; see \`unlit status <run_id>\`)`.
- `_field(value, name)` (`:29-33`) reads a mapping by key, anything else by attribute. `_unlink(text)` (`:54-58`)
  breaks every `[[` until none is left.
- `results` reaches `compose_done` from `SubtaskDrive.results` (`unlit/modules/runs/domain/steps.py:63`), filled by
  `PygentsEngine._collect` (`unlit/modules/workflow/adapters/pygents_engine.py:125-133`): each phase's result by phase
  name, in the context pool's order, which is the order the phases first answered. Agent results are plain JSON
  values (`dispatch.py:166-176`, `model_dump(mode="json")`), never models; so an own agent step's answer
  (`StepResult`, `unlit/modules/workflow/domain/results.py:111-117`) is the mapping `{"ok": bool, "feedback": str}`,
  and an own command step's answer (`Verify.run_commands`, `verify.py:75-93`) is `{"ok": bool, "feedback": str}`,
  with `feedback` `""` when every command passed.
- No built-in phase answers a mapping with exactly the keys `ok` and `feedback`: their results are `ExploreResult`,
  `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult` dumps, and the bookkeeping and
  `verify` mappings, none of which has that key set.
- The callers, unchanged: `card_outcome_comment.py:37` and `lane_service.py:238`.

## 3. Observable behavior

All of it is in `compose_done`; its signature, its key and its header do not change.

### 3.1 The advice lines

For each entry `(step, value)` of `results`, in the mapping's own iteration order, `compose_done` writes one line

```
advice (<step>): <text>
```

when, and only when, all of these hold:

1. `value` is a `collections.abc.Mapping` (an attribute object is never advice);
2. its keys are exactly `ok` and `feedback`, no more and no fewer (`set(value) == {"ok", "feedback"}`);
3. `value["feedback"]` is a `str` with at least one non-whitespace character.

`ok` is not read: a blocking step that let the card through and an advisory step that answered `false` both advise.

`<text>` is the feedback with every `[[` broken by `_unlink` and every line break turned into one space: each
separator `str.splitlines` recognises (`\n`, `\r\n`, `\r` and the rest) becomes one space, and the text is stripped
of leading and trailing whitespace. Spaces inside a line are kept as written. `<step>` is the results key as it is.
Breaking the line before unlinking or after gives the same text, since neither can make a `[[`: `"[\n["` gives
`"[ ["`.

The advice lines come **after** every line written today, so after `review findings fixed: <n>` when that line is
there, and before the key line.

### 3.2 The `verified:` line

- `results` has an entry whose key is `verify` (whatever its value): the line is what it is today,
  `verified: <commands in backticks, comma-separated>` when at least one verify row is `ok`, and no line otherwise.
- `results` has no `verify` key: the line `verified: nothing (this flow has no verify step)` is written at the
  `verified:` line's place: after `spec:` and `plan:` and before `review findings fixed:`.

### 3.3 Length

The advice and the no-verify line are among the middle lines `_render` already cuts (its `before`), so a body over
`CAP` is cut as today: header and key line whole, the joined middle lines cut, the marker
`… (truncated; see \`unlit status <run_id>\`)` after them, the body at most `CAP` characters. `_render` does not
change.

### 3.4 The docstring

`compose_done`'s docstring states the new contract: the facts it lists today, the no-verify line, and the advice
lines as the one place agent text enters the done comment (the phrase "facts only and never agent text" goes, since
it is no longer true). Contract only: no history, no comparison with `am`.

## 4. Error paths

`compose_done` never raises for any value of `results`; an entry that is not advice by 3.1 is skipped silently:

| Entry | Line |
|---|---|
| `{"ok": True, "feedback": ""}` or `"   \n "` | none |
| `{"ok": True, "feedback": None}` or `7` | none |
| `{"ok": True, "feedback": "x", "extra": 1}` | none |
| `{"feedback": "x"}` (no `ok`) | none |
| an attribute object with `ok` and `feedback` | none |
| a list, a string, `None` | none |

## 5. Tests

All in `tests/modules/runs/application/logic/test_comments.py`, the unit tier: `compose_done` is a pure rule in
`application/logic/`, so it is tested directly in the mirroring folder, with no fakes (AGENTS.md, test shape;
`docs/project/testing.md`). No new file. Use the module's `done(results=...)`, `done_results()`, `VERIFY`, `RUN`,
`CARD`, `BRANCH`, `CAP`. Tests first: each new test is written and run before the code and fails because the line is
missing (5.4 passes on the untouched code, as a pin of today's value).

1. `test_a_done_comment_carries_the_advice_of_its_own_steps`: `done_results()` plus, after it, `"security_review":
   {"ok": True, "feedback": "rotate the key\nbefore release"}` and `"changelog": {"ok": True, "feedback": "  "}`. The
   body is today's golden body (`test_done_fresh_golden_body`'s) with
   `advice (security_review): rotate the key before release` inserted before the key line, and no `changelog` in it.
2. `test_advice_cannot_open_a_board_link`: one step whose feedback is `"see [[4f31e025-aaaa]] and [[[x]]]"`; its
   advice line holds `[ [4f31e025-aaaa]]`, and `"[["` is nowhere in the body.
3. `test_a_done_comment_says_when_nothing_was_verified`: `done_results()` without `verify`; the body is the golden
   body with `verified: \`uv run pytest\`` replaced by `verified: nothing (this flow has no verify step)` at the same
   place.
4. `test_a_done_comment_of_the_built_in_flow_is_unchanged`: `done_results()` as it is, and the
   `plan_check`/`docs_commit` results of `test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash`;
   each body equals the literal golden body that test pins today. Passes before the code changes.
5. **The turned pin** (option A, after the maintainer's decision): in
   `test_agent_reason_and_done_read_attributes_as_well_as_keys` insert
   `"verified: nothing (this flow has no verify step)",` after `"spec: docs/superpowers/specs/s.md",`. No other
   line of that test changes. Under option B: add `"verify": VERIFY` to its results and
   `` "verified: `uv run pytest`", `` after the `spec:` line instead.

From the Review Focus (section 6), same file, same tier:

6. `test_only_an_ok_and_feedback_mapping_is_advice`: parametrized over the rows of section 4's table (each added as
   a `"step"` entry to `done_results()`); the body equals the golden body.
7. `test_a_verify_that_passed_nothing_is_not_called_missing`: `verify` present with every row `ok: False`; no line
   starts with `verified:`.
8. `test_advice_follows_the_order_of_the_results`: two advising steps `b` then `a`; the line of `b` comes before the
   line of `a`, both after `review findings fixed: 2`.
9. `test_an_over_cap_advice_is_cut_and_the_key_line_survives`: one advice of 5000 characters; `len(body) <= CAP`,
   the first line is the header, the last two are the marker `… (truncated; see \`unlit status r1\`)` and
   `unlit-key: r1/card-476f1040/done`.
10. `test_advice_of_a_failed_advisory_step_still_reaches_the_card`: `{"ok": False, "feedback": "x"}` gives
    `advice (step): x`.

Tests that already call `compose_done` with results lacking `verify` and compute their expected body through
`compose_done` itself (`test_milestone_engine_service.py`, `test_lane_service.py`, `test_card_run_service.py`,
`test_card_outcome_comment.py`, `test_task_resume_service.py`) stay green unchanged; if any of them turns red, stop
and report it. Nothing under `tests/scenario/` changes: its recordings always hold `verify`.
The acceptance tests `test_advice_reaches_the_card` and `test_a_flow_without_verify_says_so` belong to 07.3.4.

## 6. Review Focus for the planner

1. A step named `verify` that the repository cannot write is the built-in `verify`; the no-verify line keys on the
   key's presence, not its value (3.2), so a failed suite never reads as "nothing verified" (test 7).
2. Feedback that is whitespace only, or holds only line breaks, gives no line (tests 1, 6).
3. A feedback with `[[` at a line break or in a run of brackets gives no link (test 2).
4. A long advice cannot push the key line out of the body (test 9).
5. An entry with extra keys, or read by attribute, is never advice: only an own step's exact answer shape is (test 6).

## 7. Constraints inherited

- Gates green on this card alone: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (plan,
  line 42-43). `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (plan, line 44).
- The only existing test that changes is the pin of section 0, and only after the maintainer's decision; any other
  red test means something is wrong (revised spec 11, lines 381-383; plan, lines 45-46).
- No file under `unlit/modules/workflow/adapters/bundles/` and nothing in `unlit/bootstrap/` changes; no digest
  changes (revised spec 11, lines 374-378).
- `tests/scenario/` is frozen; the `am` pin is read, never edited.
- No new file: `uv run xarch where` is not needed, since only `comments.py` and `test_comments.py` change.

## 8. Out of scope

- The deviation section "A card's done comment carries the advice of its own steps" in
  `docs/project/engine-deviations.md`, the README and the test map: card 07.3.5 (plan, lines 629-648).
- The acceptance tests through `bootstrap/` (advice in the comment, `verify = false`): card 07.3.4 (plan, lines
  600-620).
- The no-verification warning in `unlit profile check`, `unlit workflow show`, the run's report and the run row:
  cards 07.1.x, 07.3.6 and 07.3.7.
- The escalated, cancelled, base-failed and run-end comments; `agent_reason`; `_render`; the callers of
  `compose_done`.
- Everything of the revised spec's sections 14 and 16 (an own answer shape, phases 08 and 09, `docs/roadmap.html`).

---

# 07.3.8 runs: the done comment says what was advised and what was not verified — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `compose_done` writes one `advice (<step>): <text>` line per own step that advised, and
`verified: nothing (this flow has no verify step)` when the walk's results hold no `verify` entry; a built-in
flow's done comment stays byte for byte what it is today.

**Architecture:** One pure rule changes: `compose_done` in `unlit/modules/runs/application/logic/comments.py`
gains a private helper `_advice(results)` and a branch on `"verify" in results`. Both new kinds of line are middle
lines handed to the unchanged `_render`, so the cap and the truncation marker apply as today. Tests are unit tests
in the mirroring file `tests/modules/runs/application/logic/test_comments.py`.

**Tech Stack:** Python 3, pytest, ruff, xarch, uv.

**Spec:** `docs/superpowers/specs/07-3-8-runs-the-done-9d40c89e.md` (copied in full above this plan).

## Global Constraints

- Gates green on this card alone: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before every test run.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); docstrings state the contract
  only: no history, no implementation notes, no comparison with `am`.
- The only existing test that changes is `test_agent_reason_and_done_read_attributes_as_well_as_keys`, and only
  after the maintainer's decision (see "Gate" below). Any other red test means something is wrong: stop and report.
- No file under `unlit/modules/workflow/adapters/bundles/` and nothing in `unlit/bootstrap/` changes; no digest
  changes.
- `tests/scenario/` is frozen; the pinned `am` checkout is read, never edited.
- No new file: only `unlit/modules/runs/application/logic/comments.py` and
  `tests/modules/runs/application/logic/test_comments.py` change.
- `compose_done`'s signature, key (`<run_id>/<card_id>/done`) and header (`unlit · done · run <run_id>`) do not
  change; `_render`, `agent_reason`, the other composers and the callers (`card_outcome_comment.py:37`,
  `lane_service.py:238`) do not change.
- Commit message of the card: `runs: the done comment says what was advised and what was not verified`.

## Review Focus

1. A `verify` entry whose every row failed is still a `verify` entry: the no-verify line keys on the key's
   presence, never its value, so a failed suite never reads as "nothing verified". Pinned by
   `test_a_verify_that_passed_nothing_is_not_called_missing` (Task 2).
2. Feedback that is whitespace only, or only line breaks, gives no advice line. Pinned by
   `test_a_done_comment_carries_the_advice_of_its_own_steps` and `test_only_an_ok_and_feedback_mapping_is_advice`
   (Task 1).
3. `[[` hidden at a line break or in a run of brackets never becomes a board link. Pinned by
   `test_advice_cannot_open_a_board_link` (Task 1).
4. A very long advice cannot push the key line out of the body or the body over `CAP`. Pinned by
   `test_an_over_cap_advice_is_cut_and_the_key_line_survives` (Task 1).
5. An entry with extra keys, without `ok`, or read by attribute is never advice. Pinned by
   `test_only_an_ok_and_feedback_mapping_is_advice` (Task 1).

## Gate: the maintainer's decision on the turned pin (do this first)

Task 2 turns the expected body of the existing test
`tests/modules/runs/application/logic/test_comments.py::test_agent_reason_and_done_read_attributes_as_well_as_keys`
(its results hold no `verify`, so its body gains the no-verify line). The spec (section 0) says that is the
maintainer's call.

- [ ] **Step G1: Look for the decision**

Read the resume brief you were given, and the card's comments:

```bash
unlit show 9d40c89e-bbc4-423f-9085-9452009b5611 | python3 -c "import json,sys; [print('---', c['author'], c['body']) for c in json.load(sys.stdin)['data']['comments']]"
```

A decision is a comment on the card, or a statement in the resume brief, that names option A, B or C of the
spec's section 0.

- [ ] **Step G2: Act on it**

- No decision found: change no file, and answer the implement phase with `blocked: true` and the reason:
  "07.3.8 turns the pin test_agent_reason_and_done_read_attributes_as_well_as_keys
  (tests/modules/runs/application/logic/test_comments.py:313-328): its results hold no verify, so its body gains
  `verified: nothing (this flow has no verify step)`. The spec, section 0, leaves turning it to the maintainer:
  record option A (recommended), B or C on card 9d40c89e."
- Option A: do Task 1 and Task 2 as written.
- Option B: do Task 1 and Task 2, and in Task 2 Step 5 use the option-B edit shown there instead of the option-A
  edit.
- Option C: change no file; answer `blocked: true` with the reason "option C needs a revised plan and spec".

---

### Task 1: The advice lines

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py:134-174` (`compose_done`, plus a new private helper
  `_advice` placed just above it, after `compose_escalated`)
- Test: `tests/modules/runs/application/logic/test_comments.py` (new helpers and tests after
  `test_agent_reason_and_done_read_attributes_as_well_as_keys`, line 328)

**Interfaces:**
- Consumes: the existing test helpers `done(*, results=None, resumed_at=None)`, `done_results()`, `VERIFY`, `CAP`,
  `AResult`; the existing private `_unlink(text: str) -> str` in `comments.py`.
- Produces: `_advice(results: Mapping[str, Any]) -> list[str]` in `comments.py` (private); the test helpers
  `golden_done_lines() -> list[str]` and the dataclass `AnAnswer(ok: bool, feedback: str)` in `test_comments.py`,
  used again in Task 2.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/runs/application/logic/test_comments.py`, after
`test_agent_reason_and_done_read_attributes_as_well_as_keys` and before `def canceled(`:

```python
def golden_done_lines():
    return [
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "plan: docs/superpowers/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ]


@dataclass(frozen=True)
class AnAnswer:
    ok: bool
    feedback: str


def test_a_done_comment_carries_the_advice_of_its_own_steps():
    results = {
        **done_results(),
        "security_review": {"ok": True, "feedback": "rotate the key\nbefore release"},
        "changelog": {"ok": True, "feedback": "  "},
    }
    expected = golden_done_lines()
    expected.insert(-1, "advice (security_review): rotate the key before release")
    body = done(results=results).body
    assert body == "\n".join(expected)
    assert "changelog" not in body


def test_advice_cannot_open_a_board_link():
    results = {**done_results(), "step": {"ok": True, "feedback": "see [[4f31e025-aaaa]] and [[[x]]]"}}
    body = done(results=results).body
    advice = [line for line in body.split("\n") if line.startswith("advice (step): ")]
    assert len(advice) == 1
    assert "[ [4f31e025-aaaa]]" in advice[0]
    assert "[[" not in body


def test_advice_breaks_no_link_split_by_a_line_break():
    results = {**done_results(), "step": {"ok": True, "feedback": "[\n[x]]"}}
    body = done(results=results).body
    assert "advice (step): [ [x]]" in body.split("\n")
    assert "[[" not in body


@pytest.mark.parametrize(
    "value",
    [
        {"ok": True, "feedback": ""},
        {"ok": True, "feedback": "   \n "},
        {"ok": True, "feedback": "\n\r\n"},
        {"ok": True, "feedback": None},
        {"ok": True, "feedback": 7},
        {"ok": True, "feedback": "x", "extra": 1},
        {"feedback": "x"},
        AnAnswer(ok=True, feedback="x"),
        ["x"],
        "x",
        None,
    ],
    ids=["empty", "blank", "only-breaks", "none", "int", "extra-key", "no-ok", "attributes", "list", "str", "null"],
)
def test_only_an_ok_and_feedback_mapping_is_advice(value):
    results = {**done_results(), "step": value}
    assert done(results=results).body == "\n".join(golden_done_lines())


def test_advice_follows_the_order_of_the_results():
    results = {
        **done_results(),
        "b": {"ok": True, "feedback": "from b"},
        "a": {"ok": True, "feedback": "from a"},
    }
    lines = done(results=results).body.split("\n")
    findings = lines.index("review findings fixed: 2")
    b = lines.index("advice (b): from b")
    a = lines.index("advice (a): from a")
    assert findings < b < a
    assert lines[-1] == "unlit-key: r1/card-476f1040/done"


def test_an_over_cap_advice_is_cut_and_the_key_line_survives():
    results = {**done_results(), "step": {"ok": True, "feedback": "y" * 5000}}
    body = done(results=results).body
    lines = body.split("\n")
    assert len(body) <= CAP
    assert lines[0] == "unlit · done · run r1"
    assert lines[-2] == "… (truncated; see `unlit status r1`)"
    assert lines[-1] == "unlit-key: r1/card-476f1040/done"


def test_advice_of_a_failed_advisory_step_still_reaches_the_card():
    results = {**done_results(), "step": {"ok": False, "feedback": "x"}}
    assert "advice (step): x" in done(results=results).body.split("\n")
```

Note for the engineer: `dataclass` and `pytest` are already imported at the top of the file. The parametrized
test passes on the untouched code (nothing advises yet); it is a guard that the rule stays narrow.

- [ ] **Step 2: Run the tests to see them fail**

Run:
`export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/runs/application/logic/test_comments.py -k "advice or ok_and_feedback"`

Expected: FAIL in `test_a_done_comment_carries_the_advice_of_its_own_steps`,
`test_advice_cannot_open_a_board_link`, `test_advice_breaks_no_link_split_by_a_line_break`,
`test_advice_follows_the_order_of_the_results` (`ValueError: 'advice (b): from b' is not in list`),
`test_an_over_cap_advice_is_cut_and_the_key_line_survives` (the last two lines are `review findings fixed: 2` and
the key line, no marker) and `test_advice_of_a_failed_advisory_step_still_reaches_the_card`; the 11 cases of
`test_only_an_ok_and_feedback_mapping_is_advice` PASS.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/logic/comments.py`, add this helper between `compose_escalated` and
`compose_done`:

```python
def _advice(results: Mapping[str, Any]) -> list[str]:
    """One `advice (<step>): <text>` line per entry of `results`, in its order, whose value is a mapping with exactly
    the keys `ok` and `feedback` and whose `feedback` is a string with a non-whitespace character.

    `<text>` is the feedback with every `[[` broken, each line break turned into one space, and its ends stripped.
    """
    lines: list[str] = []
    for step, value in results.items():
        if not isinstance(value, Mapping) or set(value) != {"ok", "feedback"}:
            continue
        feedback = value["feedback"]
        if not isinstance(feedback, str) or not feedback.strip():
            continue
        text = " ".join(_unlink(feedback).splitlines()).strip()
        lines.append(f"advice ({step}): {text}")
    return lines
```

In `compose_done`, after the `review findings fixed` block:

```python
    findings = _field(review, "findings")
    if findings is not None:
        lines.append(f"review findings fixed: {len(findings)}")
    lines.extend(_advice(results))
    comment_key = key(run_id, card_id, "done")
```

and replace `compose_done`'s docstring with:

```python
    """A subtask's done comment, read from the walk's `results` by phase.

    Each line is present only when its source is: the branch always; the resume point, the review's commit count,
    the Plan-Hash (`implement`'s, else `docs_commit`'s), the spec path, the plan path (`plan`'s, else
    `plan_check`'s), the verify commands that passed, and the number of review findings fixed. Then one
    `advice (<step>): <text>` line per own step that advised, in the order of `results`: an entry whose value is a
    mapping with exactly the keys `ok` and `feedback`, `feedback` a non-blank string, written on one line with
    every `[[` broken. The advice lines are the only agent text the comment holds.
    """
```

(Task 2 adds the no-verify sentence to this docstring.)

- [ ] **Step 4: Run the tests to see them pass**

Run:
`export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/runs/application/logic/test_comments.py`

Expected: all PASS, including every test that was there before (`test_done_carries_no_agent_text` still holds:
`done_results()` has no advising entry).

- [ ] **Step 5: Run the gates**

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. If any test other than the new ones changes outcome, stop and report it.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "runs: the done comment carries the advice of its own steps

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The no-verify line, and the turned pin

Only after Gate G2 chose option A or B.

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py` (`compose_done`'s `verified:` block, lines 165-168
  before Task 1, and its docstring)
- Modify: `tests/modules/runs/application/logic/test_comments.py:313-328`
  (`test_agent_reason_and_done_read_attributes_as_well_as_keys`, one line)
- Test: `tests/modules/runs/application/logic/test_comments.py` (new tests appended after Task 1's tests)

**Interfaces:**
- Consumes: `golden_done_lines()` and `done_results()`, `done(...)`, `a_review()`, `VERIFY` from the test file;
  `_advice` from Task 1 (unchanged).
- Produces: no new names. `compose_done` writes `verified: nothing (this flow has no verify step)` when
  `"verify" not in results`.

- [ ] **Step 1: Write the pin of today's built-in bodies (passes now)**

Append after Task 1's tests:

```python
def test_a_done_comment_of_the_built_in_flow_is_unchanged():
    assert done().body == "\n".join(golden_done_lines())
    found_plan = {
        "plan_check": {"found": True, "path": ".claude/plans/p.md", "validated": True},
        "docs_commit": {"plan_hash": "feedbeef"},
        "review": a_review(),
        "verify": VERIFY,
    }
    assert done(results=found_plan).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: feedbeef",
        "plan: .claude/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])
```

- [ ] **Step 2: Write the failing tests**

Append:

```python
def test_a_done_comment_says_when_nothing_was_verified():
    results = done_results()
    del results["verify"]
    expected = golden_done_lines()
    expected[expected.index("verified: `uv run pytest`")] = "verified: nothing (this flow has no verify step)"
    assert done(results=results).body == "\n".join(expected)


def test_a_verify_that_passed_nothing_is_not_called_missing():
    results = {
        **done_results(),
        "verify": {
            "passed": False,
            "verified": [
                {"command": "uv run pytest", "ok": False, "tail": ""},
                {"command": "uv run ruff check", "ok": False, "tail": ""},
            ],
            "detail": "",
        },
    }
    lines = done(results=results).body.split("\n")
    assert not [line for line in lines if line.startswith("verified:")]


def test_the_no_verify_line_comes_before_the_advice():
    results = done_results()
    del results["verify"]
    results["step"] = {"ok": True, "feedback": "x"}
    lines = done(results=results).body.split("\n")
    assert lines[-4:] == [
        "verified: nothing (this flow has no verify step)",
        "review findings fixed: 2",
        "advice (step): x",
        "unlit-key: r1/card-476f1040/done",
    ]
```

- [ ] **Step 3: Run the tests to see them fail**

Run:
`export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/runs/application/logic/test_comments.py -k "built_in_flow or nothing_was_verified or passed_nothing or no_verify_line"`

Expected: `test_a_done_comment_of_the_built_in_flow_is_unchanged` and
`test_a_verify_that_passed_nothing_is_not_called_missing` PASS; `test_a_done_comment_says_when_nothing_was_verified`
and `test_the_no_verify_line_comes_before_the_advice` FAIL (the `verified: nothing …` line is missing).

- [ ] **Step 4: Write the implementation**

In `compose_done`, replace

```python
    rows = _field(results.get("verify"), "verified") or []
    verified = [str(_field(row, "command")) for row in rows if _field(row, "ok")]
    if verified:
        lines.append("verified: " + ", ".join(_cmd(command) for command in verified))
```

with

```python
    if "verify" in results:
        rows = _field(results["verify"], "verified") or []
        verified = [str(_field(row, "command")) for row in rows if _field(row, "ok")]
        if verified:
            lines.append("verified: " + ", ".join(_cmd(command) for command in verified))
    else:
        lines.append("verified: nothing (this flow has no verify step)")
```

and replace `compose_done`'s docstring (as Task 1 left it) with:

```python
    """A subtask's done comment, read from the walk's `results` by phase.

    Each line is present only when its source is: the branch always; the resume point, the review's commit count,
    the Plan-Hash (`implement`'s, else `docs_commit`'s), the spec path, the plan path (`plan`'s, else
    `plan_check`'s), the verify commands that passed, and the number of review findings fixed. When `results` has
    no `verify` entry, `verified: nothing (this flow has no verify step)` stands where the verify commands would.
    Then one `advice (<step>): <text>` line per own step that advised, in the order of `results`: an entry whose
    value is a mapping with exactly the keys `ok` and `feedback`, `feedback` a non-blank string, written on one
    line with every `[[` broken. The advice lines are the only agent text the comment holds.
    """
```

- [ ] **Step 5: Turn the pin (the maintainer's decision)**

Run the file first and confirm exactly one old test is red:

`export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/runs/application/logic/test_comments.py`

Expected: only `test_agent_reason_and_done_read_attributes_as_well_as_keys` FAILS (its body now has the
`verified: nothing …` line). If any other test fails, stop and report it.

**Option A** (recommended): in that test's expected body, insert one line after the `spec:` line, so the
assertion reads:

```python
    assert done(results=results).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "verified: nothing (this flow has no verify step)",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])
```

No other line of the test changes.

**Option B** (only if the maintainer chose B): instead, the test's `results` gain `"verify": VERIFY` and its
expected body gains `` "verified: `uv run pytest`", `` after the `spec:` line:

```python
    results = {
        "implement": AResult(blocked_reason="plan step 3 contradicts the spec", plan_hash="abcd1234"),
        "review": AResult(commit_count=3, findings=("a", "b")),
        "spec": AResult(path="docs/superpowers/specs/s.md"),
        "verify": VERIFY,
    }
    assert agent_reason(results, "implement") == "plan step 3 contradicts the spec"
    assert done(results=results).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])
```

- [ ] **Step 6: Run the tests to see them pass**

Run:
`export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest -q tests/modules/runs/application/logic/test_comments.py`

Expected: all PASS.

- [ ] **Step 7: Run the gates**

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. The callers' tests that build their expected body through `compose_done`
(`test_milestone_engine_service.py`, `test_lane_service.py`, `test_card_run_service.py`,
`test_card_outcome_comment.py`, `test_task_resume_service.py`) stay green unchanged; if any of them turns red,
stop and report it. `git status` shows only the two files of this card changed.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "runs: the done comment says what was advised and what was not verified

The pin test_agent_reason_and_done_read_attributes_as_well_as_keys turns by the maintainer's decision on card 9d40c89e.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- 1.1 / 3.1 advice lines, order, `ok` ignored, unlink + one line: Task 1 (tests 1, 2, 6, 8, 10 of the spec, plus
  the line-break link test).
- 1.2 / 3.2 no-verify line, keyed on presence, at the `verified:` place: Task 2 (tests 3, 7, and the order test).
- 1.3 no declaration, no difference: Task 2 Step 1 (test 4) and the untouched existing golden tests.
- 3.3 length: Task 1 `test_an_over_cap_advice_is_cut_and_the_key_line_survives` (test 9).
- 3.4 docstring: Task 1 Step 3 and Task 2 Step 4.
- Section 4 error paths: `test_only_an_ok_and_feedback_mapping_is_advice`, every row of the table.
- Section 0 / test 5, the turned pin, only after the decision: the Gate and Task 2 Step 5.
- Section 7 constraints: Global Constraints; no new file; gates in each task.

<!-- task-pipeline: validated -->
