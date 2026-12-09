# 07.3.5 docs: the workflow in the profile — design spec

**Card:** `a6693cd0` 07.3.5, subtask of story S3 (`2f457abf`). **Parent design:** the revised M07 design,
`git show docs/repository-roles-spec:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` (commit
`2820681f`), below **D**. **Parent plan:** `docs/superpowers/plans/2026-12-08-phase-07-revised.md` on the same branch,
card 07.3.5 (lines 639-662), below **P**.

## 1. What this card delivers

A documentation-only change in three files. A reader of this repository, after it lands, can:

1. learn from `README.md` how to write a `[workflow]` table, what the engine does with it, and what it cannot do;
2. find in `docs/project/engine-deviations.md` each of the six ways M07 departs from `am`, with the evidence;
3. trust that every row of `docs/project/engine-test-map/` names a test that still exists under the name the row uses.

No code, no test, no file under `tests/scenario/`, nothing under `unlit/` changes (P, line 661; D §11, line 383).

## 2. Source of truth: the landed code

The card text (P, lines 644-646) binds the writer to the code, not to D. The writer reads these and copies names,
keys, limits and messages from them:

| What | Where |
|---|---|
| The built-in steps and the bookkeeping | `unlit/modules/workflow/application/logic/bundled_workflows.py`; `WORK_STEPS`, `BUILT_IN_STEPS`, `MAX_STEPS` (20), `MAX_COMMANDS` (8), `MAX_INSTRUCTIONS` (2000) in `unlit/modules/workflow/domain/declaration.py` |
| A flow's keys, a step's keys, every refusal of form | `unlit/modules/workflow/application/logic/read_flow.py` (the `_`-message constants, `_STEP_KEYS`, `_NAME`) |
| Placement and adaptation (D §7.1, §7.2) | `flow_rules.py` (`STEP_NEEDS`, `INPUT_FALLBACKS`, `ABSENT_NOTES`, `GATE_NEEDS`, `GATE_FALLBACKS`, `VERIFICATION_HOME`, `STEP_FALLBACKS`) and `compose_flow.py` (own-step default 30 minutes, the `LeftOut` records, the no-verification warning) |
| The engine notes | `engine_notes.py`: the section heading `## Engine notes`, its lead sentence, the note names |
| The registry's names | `registry_names.py` (result `step`, gates `step_ok`, `review_commits`) |
| The profile keys | `unlit/modules/profile/domain/settings.py` (the four `workflow.<flow>.*` rows) |
| The prompt-file refusals | `unlit/modules/profile/adapters/toml_profile_file.py`, `unlit/modules/profile/application/logic/prompt_paths.py` |
| `--workflow` and its refusal | `unlit/cli/commands/run.py`, `unlit/modules/runs/domain/errors.py` |
| `unlit workflow show` | `unlit/cli/commands/workflow.py` (`NAME` default `task`, `--path`, `--step`, `--pretty`; the line fields `name, kind, does, prompt, model, minutes, inputs, blocks, on_fail, notes`; `--step` adds `text`; the refusals `UnknownWorkflow`, `UnknownStep`) |
| The done comment | `unlit/modules/runs/application/logic/comments.py` (`advice (<step>): <text>`; `verified: nothing (this flow has no verify step)`) |
| Worked examples that are known to run | `tests/acceptance/test_workflow_profile.py` |

**Where the code and D differ, the code wins, and the text says so** where a reader would otherwise be misled. Known
differences the writer must check and, where they hold, state:

- **`--workflow` is hidden** (`hidden=True` in `unlit/cli/commands/run.py`): it is absent from `unlit run --help`.
  The README documents it anyway and says it is not listed in `--help`.
- **The prompt is a path in `unlit.toml`; the engine receives `{path, text}`.** D §5 point 2 (line 175) says the same;
  the README speaks only of the path and of the time it is read.
- **The unknown-flow refusals** read the same to a user: `unlit run --workflow X` answers a `RunFlagError` on option
  `'--workflow'` with `names no workflow of <root>/unlit.toml; it has: <flows sorted, joined by ", ", or none>`
  (`run_flags_service.py`, which turns `UnknownFlowError` of `errors.py` into it; the `errors.py` text
  `'<name>' names no flow of the profile; it has: …` never reaches the user), and `unlit workflow show` answers
  `UnknownWorkflow` with `'<name>' names no workflow of <path>; it has: …`. The README quotes the one the user sees,
  verbatim from the code, and checks the quoting by running it.
- Any other difference found while writing (a message wording, a default, a limit) is resolved for the code and
  named in the commit message body and the run report (card rule: "Where a card's text, the spec or a plan and the
  code disagree … the code wins … say so in the commit message and in your report").

## 3. `README.md`: the profile's section gains the workflow

**Place.** A new subsection `### A workflow` inside `## Repository profile`, after `### A checker` and before
`## Board`. The `## Runs` section may gain one sentence that points to it (for `--workflow`), nothing more. The
status line (line 6) is not this card's.

**Voice.** Second person and the plain declarative style of `### A checker` (`You …`, key tables with
`| Key | Accepts | Default | Meaning |`), lines wrapped at 120 columns. TOML examples may carry `#` comments (the
no-comment rule covers `unlit/` and `tests/` only; D §3.3 uses them).

**Content, in this order** (P, lines 647-652):

1. **A flow.** Every table under `[workflow]` is a flow; `task` is the one a run uses without `--workflow`. The flow
   keys `steps`, `remove`, `verify`, `step` as a key table (D §3.1, lines 79-94), with: `steps` or `remove`, never
   both; a flow's name rule and that `integrate` and `repair` are refused; a flow takes nothing from another; the
   bookkeeping names are not a repository's to write.
2. **A step.** D's table 3.2 (lines 96-118) with its three columns (built-in, own agent, own command), then the four
   bullets after it (which built-in steps a table may name, `fix` only with `[check]`; an own agent step's default
   inputs; an input may be an earlier step's name; `after`).
3. **Three flows.** The TOML block of D §3.3 (lines 120-138), checked against the acceptance test's documents; if any
   key there is refused by the code, the README's block uses the form the code accepts.
4. **What the engine places for you.** The bookkeeping steps and where each goes (D table 7.1, lines 238-249), as a
   short list; that `validate_spec`/`validate_plan` need their subject (left out with `remove`, refused with
   `steps`, with the exact message from `compose_flow.py`).
5. **What a step reads when another is taken off.** D's input table 7.2 (lines 261-266), the gate table (lines
   272-277), `docs_commit`'s three forms, and the worked example of the quick flow (lines 269-270).
6. **An own step's answer and `blocks`.** `{ok, feedback}`; the `blocks` table of D §4 (lines 150-153); a command
   step's answer; a step named by `on_fail` always reads `feedback`; advice lands in the done comment as
   `advice (<step>): <feedback>`.
7. **A prompt and a run's flow.** A prompt is read once, when the run starts, from the folder of `unlit.toml`; the run
   records its text; `unlit resume` keeps the run's flow and reads no profile; the prompt-file refusals as a table
   (D §5 point 5, lines 183-191, messages copied from the code); `instructions` vs `prompt`; `model`;
   `timeout_minutes` and its precedence (D §5 point 10, line 196); the fixer cannot change a prompt file.
8. **The engine notes**, as a list: one line per note name of `engine_notes.py` (D table 6, lines 214-224), what
   triggers it, and that a step of the built-in flow with its built-in prompt gets none. A repository cannot switch
   a note off.
9. **Choosing a flow.** `unlit run --workflow NAME` (hidden from `--help`, see section 2); a run has one flow, a
   resume and every relaunch command keep it; a milestone whose cards need two flows is run as two runs, the odd
   story first with `--story <id> --workflow quick` (D §8, lines 307-313).
10. **`unlit workflow show`.** The synopsis `unlit workflow show [NAME] [--path PATH] [--step STEP] [--pretty]`, the
    output fields as `workflow.py` renders them, `--step`'s `text`, and the use D §10 gives it (read a built-in prompt,
    then add `instructions` or copy it to a file). `verify = false` shows a warning here and in `unlit profile check`.
11. **What you cannot do.** D §14's table (lines 432-440), reworded in second person, the "Cost" column may be dropped.

**Out of the README:** the engine's grammar (`result`, `gates`, `role`, `writes`, …, D §3.2 line 117-118 may be named
only as "not keys a repository writes"), the module layout (D §9), the digest arithmetic.

## 4. `docs/project/engine-deviations.md`: six sections

Appended at the end of the file, after `## A configured checker adds a check and fix loop`, with the titles of D §11
(lines 385-391) verbatim:

1. `## A repository's profile states the flows of \`task\`, with its own steps and prompts`
2. `## A built-in step adapts to the flow it is in`
3. `## \`verify\` can be left out of a flow`
4. `## An input that names an earlier phase renders its result`
5. `## A card's done comment carries the advice of its own steps`
6. `## A step's time limit is the launcher's`

Each has exactly the five bullets every section of the file has, in this order, in the file's existing shape:

- **`` `am`. ``** What the pinned `am` (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) does, each claim read
  in that checkout and cited by file under `src/agent_manager/`. Starting points, each to be verified before it is
  written: `workflow/task.py` (a fixed phase list, no per-repository declaration; `mark_validated`, `docs_commit`,
  `plan_check` with `skip_to`), `steps/docs_commit.py` (commits a spec and a plan, needs both), `prompt.py` (inputs
  from a fixed table; no phase as an input), `comments.py` (the done comment lists `verified:` commands, no advice),
  `runtime/compile.py` and `dispatch.py` (`timeout_for(phase_name)`: an override or 1800, no declared limit).
- **`` `unlit`. ``** What `unlit` now does, from the landed code.
- **Differs from.** Names the pins by path (and `::test` where one test is the pin), each checked to exist, from:
  `tests/acceptance/test_workflow_profile.py`, the `test_compose_flow*.py`, `test_read_flow*.py`,
  `test_engine_notes*.py` files under `tests/modules/workflow/application/logic/`,
  `tests/modules/workflow/application/logic/test_dispatch.py::test_timeout_for`,
  `tests/modules/runs/application/logic/test_comments.py`. Says there is no recording, as the neighbouring sections do.
- **Commit.** Short shas with a parenthesised gloss, found with `git log` on this branch. Candidates (all resolve):
  (1) `393371ee`, `cacf189e`, `3a50f322`, `872fb020`, `fed981f6`, `73c79f86`, `c8bcc3f0`, `15765e1b`;
  (2) `07d174c3`, `e3540460`, `6b8fbccf`, `8fc5d45c`; (3) `6b8fbccf`, `6fee5d58`; (4) `07d174c3` (the only M07
  commit on `unlit/modules/workflow/application/logic/prompt.py`) and `7f31c962`; (5) `7f31c962`, `15971e4c`,
  `6fee5d58`; (6) `3c482c59`, `e8a6a33b`, `8fc5d45c`. The writer confirms each with `git show --stat` before citing.
- **Milestone 5.** `The replay need expect nothing.` (D §11, line 393: "the replay expects nothing for any of them").

## 5. The test map

The meta-test `tests/architecture/test_map_rows_name_real_tests.py` is green on this branch before the card (128
passed under `uv run pytest -q tests/architecture`, 2026-12-09), because a row names a parametrized test by its
function and the ids it lists still exist. So the turn is in content, not in a red test:

- `docs/project/engine-test-map/test_dispatch.md`, the row of
  `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119`: its `L::test_timeout_for[…]`
  list gains the four ids M07 added (`an override beats the declared limit`, `the declared limit beats the run
  default`, `the declared limit beats 1800`, `another phase's override does not beat it`), and its note says the
  rule now has a declared limit between the override and the run default. The ids are copied byte for byte from
  `tests/modules/workflow/application/logic/test_dispatch.py:148-159`.
- Any other row naming a test whose name or ids M07 changed (found from
  `git diff m06-integrate..HEAD -- tests` removed `def test_` lines and changed `id=` values, grepped in the map) is
  brought to the current name. Known: `test_the_settings_are_these_twelve_in_order` became `…_sixteen_in_order`; no
  row names it. If the search finds nothing else, the card says so in its report.
- No new map section and no new row: the map maps `am` tests, and M07 removed none.

## 6. Error paths

A documentation card has no runtime error paths. Its failure modes, and the behaviour required:

| Failure | Required behaviour |
|---|---|
| A README key, default, limit or message differs from the code | the code's value is written; the difference is named in the commit body |
| A cited `am` file or line does not hold the claim | the claim is rewritten from what the file holds, or dropped |
| A cited commit or test path does not exist | it is not cited; the meta-tests catch a missing test in the map |
| A map row names an id that no longer exists | `test_map_rows_name_real_tests.py` fails; the row is fixed, never the test |
| A finding in the map lacks its closing | `test_findings_name_their_closing.py` fails; the entry is completed |

## 7. Tests

The card adds no test (P, line 660). What proves it:

| Test | Tier | Why |
|---|---|---|
| `tests/architecture/test_map_rows_name_real_tests.py` | architecture (meta), runs under `uv run pytest -q` | every map row this card edits still names tests that exist, with exact ids |
| `tests/architecture/test_findings_name_their_closing.py` | architecture (meta) | no Findings entry of the map is left without its closing |
| `tests/architecture/test_no_wall_clock.py` | architecture (meta) | unchanged; listed because the card must leave all three green |
| `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | gates | nothing outside the docs moved |
| A read-through check by the writer: each README message and default found by `grep` in `unlit/` | manual | there is no test that binds README text to code; the grep is the evidence, reported in the run report |

## 8. Out of scope

- `docs/roadmap.html`; the README's status line; any file under `unlit/`, `tests/` (including `tests/scenario/`),
  `unlit/bootstrap/`; `/home/mtts/Code/agent-manager-pin` (read only).
- A `[workflow]` table in this repository's own `unlit.toml` (card rules; D §16).
- Documenting anything of D §14 as possible, or anything of phases 08 and 09.
- Changing a test so a README sentence becomes true: a code/spec gap found here is reported, not fixed in this card.
- The work of sibling cards: the acceptance tests (07.3.4, landed), the CLI and done comment (07.3.6 to 07.3.8, landed).

## 9. Hand-off to the planner

- One task is right-sized for each file: README (one reviewer can reject it alone), deviations, test map. The test map
  task is small and may fold into the deviations task; the README task must not fold.
- Global Constraints to copy into the plan: code wins over D, say so in the commit message; no code or test changes;
  `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; commit message `docs: the workflow in the profile`
  with the `Plan-Hash` trailer the run's card branches carry (`git log -3 --format=%B`); no `unlit run` or
  `unlit resume` against the real board.
- Review Focus candidates: a README example that the code refuses (run the D §3.3 block through `unlit profile check`
  in a temporary folder with a prompt file); a message quoted with the wrong quoting (`'…'` vs `"…"`); an engine note
  listed that `engine_notes.py` does not have, or one missed; a deviation's `am` citation that does not hold; a map id
  that differs from the parametrize id by one character.
