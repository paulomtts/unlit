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
