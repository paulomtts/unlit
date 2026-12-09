# 07.3.5 docs: the workflow in the profile — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Document the `[workflow]` table of `unlit.toml` in `README.md`, add M07's six deviations to
`docs/project/engine-deviations.md`, and bring the one test-map row whose test M07 turned up to date.

**Architecture:** A documentation-only card. Every key, default, limit and message is copied from the landed code
(listed per task, with the file it comes from); where the parent design (D) and the code differ, the code is written and
the difference is named in the commit body. The "failing test" of each task is a check command that fails before the
text is written and passes after; the three meta-tests under `tests/architecture/` and the three gates prove nothing
else moved.

**Tech Stack:** Markdown; `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; `uv run unlit` from
this worktree for the read-through checks.

**Spec:** `docs/superpowers/specs/07-3-5-docs-the-a6693cd0.md` (prepended below, verbatim in substance; read it whole
before Task 1).

---

## The spec (prepended)

The spec is `docs/superpowers/specs/07-3-5-docs-the-a6693cd0.md` on this branch. Its requirements, in brief, each
mapped to the task that meets it:

| Spec | Requirement | Task |
|---|---|---|
| §1.1, §3 | `README.md` gains `### A workflow` inside `## Repository profile`, after `### A checker`, before `## Board`; 11 parts in order; `## Runs` may gain one pointing sentence | 1 |
| §2 | the code wins over D; known differences stated; others named in the commit body | 1, 2 |
| §1.2, §4 | six deviation sections appended after `## A configured checker adds a check and fix loop`, D §11's titles verbatim, five bullets each | 2 |
| §1.3, §5 | the `test_timeout_for` row of `test_dispatch.md` gains M07's four ids; any other turned row fixed (search done: none other) | 3 |
| §6 | failure modes: code value written; bad citation dropped; meta-tests green | 1, 2, 3 |
| §7 | no new test; three meta-tests and three gates green; grep read-through reported | 1, 2, 3 |
| §8 | nothing under `unlit/`, `tests/`, `docs/roadmap.html`, README status line, the `am` pin | all |

## Global Constraints

- The code wins over D (the parent design): where they differ, write the code's value and say so in the commit message
  body.
- No code or test changes: nothing under `unlit/` or `tests/` (including `tests/scenario/`) is edited.
- `docs/roadmap.html`, the README status line (line 6), `unlit/bootstrap/` and `/home/mtts/Code/agent-manager-pin` are
  not touched (the pin is read only).
- No `[workflow]` table is added to this repository's own `unlit.toml`.
- Before every test run: `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- Commit subject starts `docs: the workflow in the profile`; every commit ends with the `Plan-Hash` trailer the card
  branch carries (read it with `git log -3 --format=%B | grep Plan-Hash`; after this card's docs commit it is that
  commit's hash value). Never compute it.
- No `unlit run` or `unlit resume` against the real board. The one `unlit run` this plan runs is refused before any
  board read, in a temporary folder, with `XDG_DATA_HOME` pointed at another temporary folder.
- README lines wrap at 120 columns (tables excepted), second person, the plain declarative style of `### A checker`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.

## Review Focus

1. **A README example the code refuses.** The `### A workflow` TOML block must pass `unlit profile check` and
   `unlit workflow show` with a real prompt file. Task 1, Step 5 runs it in a temporary folder.
2. **`unlit profile check` and `verify = false`.** D §7.3 and spec §3.10 say `profile check` warns; the landed
   `unlit profile check` prints no `warnings` for `verify = false` (checked 2026-12-09: the envelope has `path`,
   `found`, `profile` only). The README must not promise it. Task 1, Step 5 checks it, and the commit body names it.
3. **A message quoted with the wrong text or quoting.** Every message the README quotes is grepped in `unlit/` by
   Task 1, Step 6 (fixed strings, so `'…'` vs `"…"` and `;` vs `:` show), and the two unknown-flow refusals are run.
4. **An engine note listed that `engine_notes.py` lacks, or one missed.** Task 1, Step 6 compares the README's note
   names with the keys of `NOTES` by script.
5. **A deviation or map citation that does not hold.** Task 2, Step 4 checks every cited test path and `::test` with a
   script, every commit with `git show --stat`; Task 3, Step 3 compares the map ids with the parametrize ids byte for
   byte.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `README.md` | Modify: insert `### A workflow` between the end of `### A checker` (line 58, `What a run does with a checker is under …`) and `## Board` (line 60); one sentence after `## Runs` (line 236) | how a reader writes a `[workflow]` table |
| `docs/project/engine-deviations.md` | Modify: append six sections after the last line (1439) | M07's departures from `am`, with evidence |
| `docs/project/engine-test-map/test_dispatch.md` | Modify: line 142 | the `test_timeout_for` row names M07's ids |

---

### Task 1: `README.md` — `### A workflow`

**Files:**
- Modify: `README.md:58-60` (insert after line 58 `What a run does with a checker is under [The checker loop](#the-checker-loop).`)
- Modify: `README.md:236` (one sentence after `## Runs`)
- Test: none added; checks in Steps 1, 5, 6, 7.

**Interfaces:**
- Consumes: the landed code (read-only):
  `unlit/modules/workflow/domain/declaration.py` (`WORK_STEPS`, `BUILT_IN_STEPS`, `BOOKKEEPING`, `MAX_STEPS` 20,
  `MAX_COMMANDS` 8, `MAX_INSTRUCTIONS` 2000);
  `unlit/modules/workflow/application/logic/read_flow.py` (the `_` messages, `_STEP_KEYS`, `_REFUSED`, `_LOOPS` 1-5,
  `_MINUTES` 1-1440);
  `unlit/modules/workflow/application/logic/compose_flow.py` (`_OWN_MINUTES` 30, `_NEEDS`, `_NO_VERIFY`,
  `_ADVISORY_ON_FAIL`, `_NO_ON_FAIL`, `_NOT_BEFORE`, placement);
  `unlit/modules/workflow/application/logic/flow_rules.py`; `engine_notes.py` (`NOTES_HEADING`, `NOTES_LEAD`, `NOTES`);
  `unlit/modules/profile/application/logic/read_profile.py` (`_NOT_A_FLOW_NAME`, `is the engine's own workflow`);
  `unlit/modules/profile/application/logic/prompt_paths.py`, `unlit/modules/profile/adapters/toml_profile_file.py`,
  `unlit/modules/profile/domain/settings.py` (`PROMPT_BYTES` 32768);
  `unlit/cli/commands/run.py` (`--workflow`, `hidden=True`); `unlit/cli/commands/workflow.py`;
  `unlit/modules/runs/application/services/run_flags_service.py`; `unlit/modules/runs/application/logic/comments.py`;
  `unlit/modules/workflow/application/logic/dispatch.py` (`timeout_for`), `phase_role.py` (`BASE_ROLE` `reviewer`).
- Produces: the anchor `#a-workflow`, which Task 2's text does not need but the `## Runs` sentence links to.

**Differences from D found while planning (write the code's; name each in the commit body):**
- `unlit profile check` shows no warning for `verify = false`; the warning is in `unlit workflow show`'s `warnings`,
  each subtask's `warnings` in the run's report (`no verification: this flow has no verify step, so no suite ran on
  <branch>`, `walk_service.py`), and the done comment.
- An own agent step's launcher limit, with no `timeout_minutes` written, is the run's default
  (`--harness-timeout SECONDS` or `harness.timeout`) and only then 1800 seconds (30 minutes): `compose_flow._own`
  sets `limit_minutes` only when `timeout_minutes` is written. D's table says "default 30".
- An own step with `blocks = false` refuses `on_fail` (`does nothing on a step with blocks = false`); D's table says
  "the same".
- `max_loops` with no `on_fail` (written or built-in) is refused (`needs on_fail: say which step a failure goes back
  to`).
- `--workflow` is hidden from `unlit run --help`.
- The unknown-flow refusal of `unlit run` is a usage error on `'--workflow'` reading `names no workflow of
  <root>/unlit.toml; it has: …`, exit 2.

- [ ] **Step 1: Write the failing check**

Run:

```bash
grep -c '^### A workflow$' README.md
```

Expected: `0` (exit 1): the section does not exist yet.

- [ ] **Step 2: Insert the section**

Insert the following block into `README.md` directly after line 58
(`What a run does with a checker is under [The checker loop](#the-checker-loop).`) and its following blank line, so
that it ends with one blank line before `## Board`. Copy it byte for byte.

````markdown
### A workflow

The `[workflow]` table is optional. Without it, a run does a card the built-in way: the fourteen phases of `task`
(seventeen with a checker). Every table under `[workflow]` is a **flow**, one way of doing a card. `task` is the flow a
run uses unless you choose another with `--workflow` (see [Choosing a flow](#choosing-a-flow)).

**A flow.**

| Key | Accepts | Default | Meaning |
|---|---|---|---|
| `workflow.<flow>.steps` | a list of 1 to 20 step names, each once | the seven built-in ones | the steps that do the work, in order |
| `workflow.<flow>.remove` | a list of built-in step names, each once | `[]` | the built-in steps this flow does not run |
| `workflow.<flow>.verify` | `true` or `false` | `true` | `false`: no suite runs on a subtask |
| `workflow.<flow>.step` | a table of step tables | none | what an own step is; what changes of a built-in one |

- The seven built-in steps are `explore`, `spec`, `validate_spec`, `plan`, `validate_plan`, `implement` and `review`,
  in that order. `remove` takes only these.
- You write `steps` or `remove`, never both: `cannot be combined with remove: list the steps, or remove from the
  built-in ones`.
- A name of `steps` is a built-in step, or the name of an own step that has a table under `step`.
- A flow's name is 1 to 40 characters of `a-z`, `0-9` and `_`, starting with a letter. `integrate` and `repair` are
  refused: they are the engine's own workflows.
- A flow stands alone: `[workflow.quick]` takes nothing from `[workflow.task]`.
- The engine's steps (`worktree`, `mark_in_progress`, `plan_check`, `mark_validated`, `docs_commit`, `check`,
  `recheck`, `verify`, `mark_done`) are not yours to write, in `steps`, in `remove` or as a step's name: the engine
  places them (see [What the engine places for you](#what-the-engine-places-for-you)).

**A step.** A table `[workflow.<flow>.step.<name>]` changes a built-in step, or describes an own step: an **own agent
step** has a `prompt`, an **own command step** has `run`.

| Key | A built-in step | An own agent step | An own command step |
|---|---|---|---|
| `prompt`: a path of a file inside the repository | replaces the built-in prompt | **required** | refused |
| `run`: a list of 1 to 8 commands | refused | refused | **required** |
| `instructions`: at most 2000 characters | appended to the built-in prompt; refused with `prompt` | refused | refused |
| `model`: a non-empty string | the model on the default harness | the same; default: the built-in reviewer's | refused |
| `inputs`: a list of input names | replaces the built-in list | default below | refused |
| `blocks`: `true` or `false` | refused: a built-in step has its own gates | default `true` | default `true` |
| `on_fail`: a step name | where a failure sends the work | the same, only with `blocks = true` | the same, only with `blocks = true` |
| `max_loops`: 1 to 5, default 1 | how often `on_fail` may send it back | the same | the same |
| `timeout_minutes`: 1 to 1440 | the step's time limit | the same | refused |
| `after`: a step name | refused | where it goes, in a flow with no `steps` | the same |

- The built-in steps a table may name are the seven, and `fix` when the repository has a [checker](#a-checker).
- An own step's name follows a flow's name rule. An own step needs `after` in a flow with no `steps`, and refuses
  it in a flow with `steps` (list it in `steps` instead).
- An own agent step that writes no `inputs` reads `card`, `parent_story`, `branch`, `base_branch`, then `spec_path` and
  `plan_path` when `spec` and `plan` come before it, then `feedback`.
- An input is a name of the engine's inputs (`card`, `parent_story`, `branch`, `base_branch`, `explore`, `spec_path`,
  `plan_path`, `plan_hash`, `feedback`, `repo_docs`, `verification`, …; an unknown one is refused with the full list),
  or the name of an earlier step, which gives that step's answer. An input that no step before it produces is refused:
  `'<input>' is produced by no step before '<step>'`.
- `on_fail` names a step that comes before this one (any step of the flow, for `fix`).
- `after` places one step directly after the named step of the flow, without listing the flow. Two own steps with the
  same `after` go in the order of their tables.
- `result`, `gates`, `role`, `writes`, `retry`, `args`, `when`, `skip_to` and `best_effort` are not keys you write:
  they are the engine's own grammar.

**Three flows you might write first.** Each table is independent of the others; the prompt file must exist.

```toml
[workflow.quick]                                   # a quick fix: no spec, no plan
remove = ["spec", "validate_spec", "plan", "validate_plan"]

[workflow.task.step.review]                        # one more rule for the built-in reviewer
instructions = "Reject any new dependency that is not in pyproject.toml already."

[workflow.task.step.build]                         # a command, after the coder, that must pass
after   = "implement"
run     = ["cargo build --locked"]
on_fail = "implement"

[workflow.task.step.changelog]                     # advice that never stops the card
after  = "review"
prompt = ".unlit/prompts/changelog.md"
blocks = false
```

#### What the engine places for you

You write the steps that do the work; the engine places its own steps around them:

- `worktree` first, always: every step runs in the folder it makes.
- `mark_in_progress` directly after `explore`; with no `explore`, directly after `worktree`.
- `plan_check` directly before the first of `spec`, `validate_spec` and `plan`, and `mark_validated` directly after
  `validate_plan`: both only when the flow has `validate_plan`, so a plan nobody validated is never stamped.
- `docs_commit` whenever the flow has `spec` or `plan`: directly before `implement` when that comes after the last
  document step, else directly after the last of `spec`, `validate_spec`, `plan` and `validate_plan` (after
  `mark_validated` when that follows it).
- `check`, `fix` and `recheck` after the last work step, when the repository has a checker.
- `verify` after them, unless the flow has `verify = false`.
- `mark_done` last, always: it closes the card on the board.

`validate_spec` needs `spec` before it, and `validate_plan` needs `plan`. With `remove`, a validator whose subject you
removed is left out with it, and `unlit workflow show` lists it under `left_out`. With `steps`, such a list is refused:
`'validate_plan' needs the step 'plan' before it`.

#### What a step reads when another is taken off

For each built-in step whose `inputs` you did not write, an input whose step is not in the flow before it is left
out, and the step reads this in its place:

| Input | Comes from | In its place |
|---|---|---|
| `explore` | `explore` | nothing |
| `spec_path` | `spec` | `card`, `parent_story` |
| `plan_path` | `plan` | `spec_path` when `spec` comes earlier, else `card`, `parent_story` |
| `plan_hash` | `docs_commit` | nothing |

The replacement stands where the input stood, and no name is read twice. The step is told what it lost by an
[engine note](#the-engine-notes). In the `quick` flow above, `implement` reads `card`, `parent_story`, `branch`,
`base_branch`, and `review` reads `branch`, `base_branch`, `card`, `parent_story`.

Three gates read what another step produces:

| Gate | On | While the flow has | Otherwise |
|---|---|---|---|
| `plan_hash` | `review` | `docs_commit` | does not apply |
| `review` | `review` | `docs_commit` | `review_commits`: a dirty tree or no commits stops the card; tagged commits are not counted |
| `verification` | `explore` | `verify` | does not apply |

While the flow has `verify`, the `verification` gate is never lost: with no `explore`, `worktree` carries it, so a run
with no suite stops before any agent runs. No other gate changes.

`docs_commit` commits the documents the flow writes: a spec and a plan; a plan alone; or a spec alone. Its hash is the
plan's, or the spec's when there is no plan, and the trailer is `Plan-Hash` either way, so a flow with a spec and no
plan still tags every code commit. A flow with neither `spec` nor `plan` has no `docs_commit` and writes no document.

#### An own step's answer, and `blocks`

An own agent step answers `{ok, feedback}`: `ok` is false when something must change before the card can go on;
`feedback` says what, for whoever will change it, or, with `ok` true, gives advice or is empty. An own command step
answers the same: `ok` is whether every command exited 0, `feedback` the failing command, its exit code and the end of
its output. Its commands run in the worktree as the suite's do: split into words, no shell.

| `blocks` | `ok` is false | the step itself fails (a bad answer, a harness error) |
|---|---|---|
| `true` | the step stops with `feedback`: with `on_fail`, the named step runs again with that text as its `feedback`, at most `max_loops` times; without it, the card escalates | the card escalates |
| `false` | nothing stops | a warning, and the card goes on |

- A step that another step's `on_fail` names always reads `feedback`: `on_fail = "implement"` reaches the built-in
  coder.
- Advice reaches the card: the card's done comment gains one line `advice (<step>): <feedback>` for each own step whose
  `feedback` is not blank, on one line.

#### A prompt, a model, a time limit

- A prompt is a relative path from the folder of `unlit.toml`, inside the repository. It is read once, when the run
  starts, and the run records its text: editing the file later changes nothing for that run. `unlit resume` keeps the
  run's flow, prompts included, and reads no profile.
- A prompt that cannot be read refuses the run before any git call, from `unlit profile check` and `unlit run` alike,
  as a problem under `workflow.<flow>.step.<step>.prompt`:

  | Case | Message |
  |---|---|
  | not a string, or blank | `must be a path` |
  | starts with `/`, or a part is `..` | `must be a relative path with no '..' part` |
  | no such file, or a folder | `names no file: <path>` |
  | resolves outside the repository | `resolves outside the repository: <path>` |
  | more than 32768 bytes | `is <n> bytes; a prompt is at most 32768` |
  | not UTF-8 | `is not valid UTF-8: <path>` |
  | blank | `is empty: <path>` |

- `unlit profile check` shows each prompt as `{path, sha256, bytes}`, never its text.
- `prompt` replaces the built-in prompt and its method. `instructions` keeps both and adds your text after them; use it
  for a rule or two.
- `model` is the model on the run's default harness. An own agent step with none runs on the built-in reviewer's.
- `timeout_minutes` is the step's real time limit. The first that is set wins: `--harness-timeout PHASE=SECONDS` or
  `harness.timeouts.<phase>` (built-in step names only), then `timeout_minutes`, then the run's
  `--harness-timeout SECONDS` or `harness.timeout`, then 1800 seconds.
- The [checker](#a-checker)'s fixer cannot change a prompt file of the run's flow, as it cannot change `unlit.toml`.

#### The engine notes

A step whose prompt is yours may lose an instruction a gate or a later step depends on, and a built-in prompt may
speak of a plan the flow does not have. So the engine adds a section `## Engine notes` to such a step's brief, after
its inputs, opening with `The engine that runs you adds these. Where they differ from the instructions above, these
win.` A step of the built-in flow with its built-in prompt gets none. You cannot switch a note off.

- `one_shot`: your prompt; run every command in the foreground to its end.
- `no_commit`: your prompt, and `docs_commit` comes later; never run `git commit`.
- `writes_spec`, `writes_plan`: your prompt on `spec` or `plan`; write the document to the path in `## spec_path`
  (`## plan_path`).
- `trailer`: your prompt, and `docs_commit` comes earlier; end every commit message with `Plan-Hash: <hash>` from
  `## plan_hash`. Such a step always reads `plan_hash`.
- `answer_explore`, `answer_spec`, `answer_plan`, `answer_critic` (both validators), `answer_implement`: your prompt on
  that built-in step; what each field of its answer means and what the gate reads of it.
- `review_facts_tagged`: your prompt on `review`, and `docs_commit` comes earlier; commit every change, run three git
  commands and report `porcelain`, `commit_count`, `tagged_count` and `plan_hash`.
- `review_facts`: your prompt on `review`, in a flow with no `docs_commit`; the same with two commands, `tagged_count`
  0 and `plan_hash` `""`.
- `fix_rules`: your prompt on `fix`; change no path of `## protected`, commit the work, leave the tree clean.
- `no_explore`, `no_spec`, `no_plan`, `no_plan_hash`: a built-in prompt whose input was left out; work from the
  sections the brief has.

#### Choosing a flow

```bash
unlit run --story <id> --branch-prefix <prefix> --workflow quick
```

- `--workflow NAME` names a flow of `unlit.toml`, on a card, a story, a milestone or the board; it is not listed in
  `unlit run --help`. Without it the run uses `task`. Another name is refused before anything is read but the profile:
  `Invalid value for '--workflow': names no workflow of <root>/unlit.toml; it has: <the flows, sorted>` (exit 2).
- A run has one flow. It is recorded with the run, `unlit resume` keeps it, and every relaunch command the run prints
  carries `--workflow NAME` (none for `task`).
- A milestone whose cards need different flows is run as more than one run. The cards of one story share a flow: run
  the story that needs another flow first, on its own (`unlit run --story <id> --workflow quick`), then the milestone,
  which does the rest with `task`.

#### Seeing a flow: `unlit workflow show`

```bash
unlit workflow show [NAME] [--path PATH] [--step STEP] [--pretty]
```

It reads the profile at `PATH` (default the current folder) and prints the flow `NAME` (default `task`; the built-in
flow when the file has no `[workflow]` table) phase by phase, as JSON: `workflow`, `digest`, `flow` (one entry per
phase: `name`, `kind`, `does`, `prompt`, `model`, `minutes`, `inputs`, `blocks`, `on_fail`, `notes`), `left_out` (each
`{step, needs}`) and `warnings`. `kind` is `agent`, `command` or `engine`; `prompt` is `built-in` or your path.

- `--step STEP` prints that one phase, with `text`: what its brief holds before the inputs (the built-in role's text
  and method, or your file), then its instructions and engine notes.
- To change one sentence of a built-in prompt, read it with `--step`, then add `instructions`, or copy the text into a
  file and name it as `prompt`.
- A flow with `verify = false` shows the warning `no verification: this flow has no verify step, so no suite runs on a
  subtask`. Each subtask of such a run carries a like warning in the run's report, and its done comment says
  `verified: nothing (this flow has no verify step)`. Merged bases and Integrate still verify with `verify.commands`.
  `unlit profile check` validates the flow but prints no warning.
- A name the profile does not hold: `UnknownWorkflow`, `'<name>' names no workflow of <path>; it has: <flows>`. A
  step the flow does not have: `UnknownStep`, `'<step>' names no step of the workflow <name>; it has: <steps>`.

#### What you cannot do

| You cannot | Why |
|---|---|
| give each card of one milestone run its own flow | a run has one flow; run the odd story first, on its own |
| change the prompt of `resolve`, the agent step of `integrate` | a flow is a flow of `task` |
| give a step its own answer shape or its own gate | `{ok, feedback}` covers stop, loop and advise |
| give a step a list of tools | no harness enforces one |
| give a model per harness, or `harness.timeouts` for an own step's name | `model` is the default harness's; use `timeout_minutes` |
| run steps in parallel, or a step under a condition | a run takes one step after another |
| remove `mark_in_progress`, `mark_done` or the checker's steps | they are the engine's; remove the `[check]` table to have no checker |
````

- [ ] **Step 3: Add the pointer sentence in `## Runs`**

Replace, in `README.md`, the two lines

```markdown
## Runs

### The shape a run accepts
```

with

```markdown
## Runs

A run does each card with the flow `task`, or the flow `--workflow NAME` names; see [A workflow](#a-workflow).

### The shape a run accepts
```

- [ ] **Step 4: Run the Step 1 check and the anchors check**

Run:

```bash
grep -c '^### A workflow$' README.md
for a in a-workflow a-checker what-the-engine-places-for-you the-engine-notes choosing-a-flow; do
  grep -qiE "^#+ $(echo $a | sed 's/-/ /g')\$" README.md && echo "ok $a" || echo "MISSING $a"; done
awk '/^### A workflow$/{f=1} /^## Board$/{f=0} f && length > 120 && !/^\|/ {print FILENAME":"NR": "length}' README.md
```

Expected: `1`; five `ok` lines; the `awk` prints nothing (no non-table line of the new section over 120 columns; older README lines are not this card's).

- [ ] **Step 5: Run the README's example and the refusals through the code**

Run:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
D=$(mktemp -d); X=$(mktemp -d); mkdir -p "$D/.unlit/prompts"
echo "Read the branch's diff and say what the changelog should gain." > "$D/.unlit/prompts/changelog.md"
{ printf 'version = 1\n\n[verify]\ncommands = ["true"]\n\n'
  awk '/^\[workflow.quick\]/{f=1} f&&/^```$/{exit} f' README.md; } > "$D/unlit.toml"
cat "$D/unlit.toml"
uv run unlit profile check "$D" | python -c "import json,sys; d=json.load(sys.stdin); print(d['ok'], sorted(d['data']))"
uv run unlit workflow show --path "$D" | python -c "import json,sys; d=json.load(sys.stdin)['data']; print([l['name'] for l in d['flow']])"
uv run unlit workflow show quick --path "$D" | python -c "import json,sys; d=json.load(sys.stdin)['data']; [print(l['name'], l['inputs']) for l in d['flow'] if l['name'] in ('implement','review')]"
uv run unlit workflow show nope --path "$D"; echo "exit $?"
(cd "$D" && XDG_DATA_HOME="$X" timeout 60 uv run --project "$OLDPWD" unlit run --card 00000000-0000-0000-0000-000000000000 --branch-prefix x --workflow nope; echo "exit $?")
ls -A "$X"
printf 'version = 1\n\n[workflow.task]\nverify = false\n' > "$D/unlit.toml"
uv run unlit profile check "$D" | python -c "import json,sys; d=json.load(sys.stdin)['data']; print('warnings' in d)"
uv run unlit workflow show --path "$D" | python -c "import json,sys; print(json.load(sys.stdin)['data']['warnings'])"
```

(The `awk` extracts the TOML block that holds `[workflow.quick]`; if it prints an empty file, copy the block from
README by hand into `$D/unlit.toml` after the `[verify]` lines.)

Expected, as observed while planning on this branch:
- `profile check`: `True ['found', 'path', 'profile']`.
- `workflow show` (task): `['worktree', 'explore', 'mark_in_progress', 'plan_check', 'spec', 'validate_spec', 'plan',
  'validate_plan', 'mark_validated', 'docs_commit', 'implement', 'build', 'review', 'changelog', 'verify',
  'mark_done']`.
- `workflow show quick`: `implement ['card', 'parent_story', 'branch', 'base_branch']` and
  `review ['branch', 'base_branch', 'card', 'parent_story']` — the README's worked example.
- `workflow show nope`: `{"ok": false, "error": {"type": "UnknownWorkflow", "message": "'nope' names no workflow of
  <D>/unlit.toml; it has: quick, task"}}`, `exit 1`.
- `unlit run … --workflow nope`: a usage box reading `Invalid value for '--workflow': names no workflow of
  <D>/unlit.toml; it has: quick, task`, `exit 2`; `ls -A "$X"` prints nothing (nothing written).
- `verify = false`: `False` (no warnings in `profile check`), then
  `['no verification: this flow has no verify step, so no suite runs on a subtask']`.

If any line differs, the code wins: change the README text to what the command printed and name it in the commit body.

- [ ] **Step 6: The read-through: every quoted message and note is in the code**

Run (fixed-string greps; every line must print `ok`):

```bash
check() { grep -rqF -- "$1" unlit/ && echo "ok   $1" || echo "MISS $1"; }
check "cannot be combined with remove: list the steps, or remove from the built-in ones"
check "is the engine's own workflow"
check "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
check "needs the step {need!r} before it"
check "is produced by no step before {name!r}"
check "does nothing on a step with blocks = false"
check "must be a path"
check "must be a relative path with no '..' part"
check "names no file: "
check "resolves outside the repository: "
check "bytes; a prompt is at most "
check "is not valid UTF-8: "
check "is empty: "
check "PROMPT_BYTES = 32768"
check "MAX_STEPS = 20"
check "MAX_COMMANDS = 8"
check "MAX_INSTRUCTIONS = 2000"
check "_OWN_MINUTES = 30"
check "DEFAULT_TIMEOUT = 1800.0"
check 'BASE_ROLE = "reviewer"'
check "range(1, 6)"
check "range(1, 1441)"
check 'NOTES_HEADING = "## Engine notes"'
check "The engine that runs you adds these. Where they differ from the instructions above, these win."
check "advice ({step}): {text}"
check "verified: nothing (this flow has no verify step)"
check "no verification: this flow has no verify step, so no suite runs on a subtask"
check "names no workflow of "
check "names no step of the workflow {name}; it has: "
check 'hidden=True,'
check '_BUILT_IN = "task"'
uv run python - <<'EOF'
import re
from unlit.modules.workflow.application.logic.engine_notes import NOTES
text = open("README.md").read().split("#### The engine notes", 1)[1].split("#### Choosing a flow", 1)[0]
heads = re.findall(r"^- (.+?):", text, re.M)
listed = {name for head in heads for name in re.findall(r"`([a-z_]+)`", head)}
print("missing from README:", sorted(set(NOTES) - listed))
print("not in NOTES:", sorted(listed - set(NOTES)))
EOF
```

Expected: every line `ok`; then `missing from README: []` and `not in NOTES: []`. A `MISS` means the README quotes
something the code does not hold: re-read the file named in this task's Interfaces and write the code's text.

- [ ] **Step 7: Run the gates**

Run:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q && uv run ruff check && uv run xarch check --strict
git status --porcelain
```

Expected: all three pass; `git status --porcelain` lists only ` M README.md` (and the untracked plan/spec if the docs
commit has not run).

- [ ] **Step 8: Commit**

```bash
git add README.md
git commit -F - <<'EOF'
docs: the workflow in the profile: the README

README.md gains "### A workflow" in "## Repository profile", written from the landed code.

Where the code and the design (2026-12-08-phase-07-revised-design.md) differ, the code is written:
- unlit profile check prints no warning for verify = false; the warning is in unlit workflow show,
  each subtask's warnings in the run's report, and the done comment.
- An own agent step with no timeout_minutes runs under the run's default timeout, then 1800 s;
  the design's table says "default 30".
- An own step with blocks = false refuses on_fail; max_loops with no on_fail is refused.
- --workflow is hidden from unlit run --help; its unknown-flow refusal is a usage error on
  '--workflow': names no workflow of <root>/unlit.toml; it has: ...

Plan-Hash: <the value from git log -3 --format=%B | grep Plan-Hash>
EOF
```

Replace the last line's placeholder with the actual trailer value before running (copy it from the command; never
compute it). Add to the body any further difference Step 5 or Step 6 found.

---

### Task 2: `docs/project/engine-deviations.md` — six sections

**Files:**
- Modify: `docs/project/engine-deviations.md` (append after line 1439, `- **Milestone 5.** The replay need expect
  nothing.` of `## A configured checker adds a check and fix loop`)
- Test: none added; checks in Steps 1, 4, 5.

**Interfaces:**
- Consumes: the pinned `am` at `/home/mtts/Code/agent-manager-pin` (`74cc2a0`), read only:
  `src/agent_manager/workflow/task.py` (`TASK = Workflow("task", (…))`, a fixed tuple; `plan_check` `Step` with
  `when=plan_check.has_validated_plan`, `skip_to="docs_commit"`; `Step("mark_validated", …)`;
  `Step("docs_commit", docs_commit.commit_documents, …)`; `Step("verify", verify.run_suite, …)`; `agent_timeout(minutes)`
  raising each turn's timeout to `AGENT_TIMEOUT_FLOOR`),
  `src/agent_manager/steps/docs_commit.py` (module docstring "Commit the spec and the plan, tagged with the plan's
  Plan-Hash trailer"; `_document_paths(worktree_path, spec_path, plan_path)`),
  `src/agent_manager/prompt.py` (`render_prompt` raises `EngineError` for a name not in `_TABLE`, lines 390-394;
  `INPUT_PRODUCERS` derived from `_TABLE`),
  `src/agent_manager/comments.py` (`compose_done`: "The subtask's done comment: facts only, no agent text (B2).",
  line 181; the `verified:` line, lines 207-210),
  `src/agent_manager/dispatch.py` (`DEFAULT_TIMEOUT = 1800.0`, line 136; `AgentRunner.timeout_for(phase_name)`, lines
  438-451: the phase's override, else the run default, else `DEFAULT_TIMEOUT`; called at line 650).
- Consumes: the commits below (all resolve on this branch, checked 2026-12-09) and the test paths below (all exist).
- Produces: six sections the README does not link to; no interface for Task 3.

- [ ] **Step 1: Write the failing check**

Run:

```bash
grep -c "^## A repository's profile states the flows of \`task\`, with its own steps and prompts$" docs/project/engine-deviations.md
```

Expected: `0` (exit 1).

- [ ] **Step 2: Re-read each `am` claim in the pin before writing it**

Run:

```bash
P=/home/mtts/Code/agent-manager-pin/src/agent_manager
sed -n 41,60p $P/workflow/task.py; sed -n 95,118p $P/workflow/task.py
sed -n 1,10p $P/steps/docs_commit.py; sed -n 229,233p $P/steps/docs_commit.py
sed -n 386,396p $P/prompt.py
sed -n 173,212p $P/comments.py
sed -n 136,136p $P/dispatch.py; sed -n 438,452p $P/dispatch.py; sed -n 648,652p $P/dispatch.py
grep -n "allow_no_verification" $P/cli.py | head -3
```

Expected: each excerpt holds what the Interfaces block says. If one does not, rewrite that `am` claim in Step 3's text
from what the file holds, or drop it.

- [ ] **Step 3: Append the six sections**

Append to the end of `docs/project/engine-deviations.md`, after one blank line, exactly:

````markdown
## A repository's profile states the flows of `task`, with its own steps and prompts

- **`am`.** `task` is one fixed tuple of phases (`TASK` in `src/agent_manager/workflow/task.py`), each with its role's
  bundled prompt and model. A repository cannot remove a phase, add one, change a prompt, a model or an input list,
  or name another flow for a run.
- **`unlit`.** Every table under `[workflow]` of `unlit.toml` is a flow; `task` is the one a run uses unless
  `unlit run --workflow NAME` names another, and the run records it, so a resume keeps it. A flow lists its work steps
  (`steps`) or removes built-in ones (`remove`), and a step table changes a built-in step (`prompt`, `instructions`,
  `model`, `inputs`, `on_fail`, `max_loops`, `timeout_minutes`) or describes an own step: an agent step with a prompt
  file, or a command step with `run`, answering `{ok, feedback}` and blocking or advising. A prompt file is read once,
  when the run starts, and its text is recorded with the run. `unlit workflow show` prints a flow phase by phase.
  With no `[workflow]` table, a run is the fourteen phases of `task`, digests and briefs unchanged.
- **Differs from.** No `am` test and no recording: no recorded run has a `[workflow]` table. The pins are
  `tests/acceptance/test_workflow_profile.py`, `tests/modules/workflow/application/logic/test_read_flow.py`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_an_empty_flow_is_the_bundled_tables`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_an_own_agent_step_becomes_a_phase_table` and
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_a_command_step_becomes_a_step_table`.
- **Commit.** `393371ee` (the workflow table), `cacf189e` (a table of flows), `3a50f322` (the prompt files),
  `872fb020` (a flow's document is read), `fed981f6` (the run's task from a flow), `73c79f86` (a run chooses its
  flow), `c8bcc3f0` (profile check judges the table), `15765e1b` (`unlit workflow show`).
- **Milestone 5.** The replay need expect nothing.

## A built-in step adapts to the flow it is in

- **`am`.** Every phase of `TASK` (`src/agent_manager/workflow/task.py`) reads a fixed input list and holds fixed
  gates. `plan_check` skips to `docs_commit` when a validated plan is found, `mark_validated` stamps the plan, and
  `docs_commit` (`src/agent_manager/steps/docs_commit.py`) commits a spec and a plan, both required, tagged with the
  plan's `Plan-Hash`.
- **`unlit`.** The engine places its own steps around the work steps a flow keeps: `plan_check` and `mark_validated`
  only when the flow has `validate_plan`, `docs_commit` whenever it has `spec` or `plan`. A built-in step whose input
  comes from a step not before it reads a stand-in (`card` and `parent_story` for `spec_path`; `spec_path`, or those
  two, for `plan_path`) or nothing, and is told so by an engine note (`no_explore`, `no_spec`, `no_plan`,
  `no_plan_hash`). The `plan_hash` gate does not apply without `docs_commit`, the `review` gate becomes
  `review_commits`, and `verification` moves to `worktree` without `explore`. `docs_commit` commits a plan alone
  (`commit_plan`) or a spec alone (`commit_spec`), the spec's hash being the `Plan-Hash` when there is no plan. A
  validator whose subject is removed is left out with it. A step with the repository's prompt gets the engine notes
  its place in the flow needs.
- **Differs from.** No `am` test and no recording: the built-in flow is unchanged and no recorded run has another. The
  pins are `tests/modules/workflow/application/logic/test_compose_flow.py::test_the_quick_flow`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_without_explore_spec_loses_the_input_and_is_told`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_without_plan_the_spec_is_committed_and_the_tags_stay`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_a_removed_subject_takes_its_validator_with_it`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_the_notes_of_an_own_prompt`,
  `tests/modules/workflow/application/logic/test_engine_notes.py` and
  `tests/acceptance/test_workflow_profile.py::test_a_spec_without_a_plan_lands_on_the_branch`.
- **Commit.** `07d174c3` (the steps and gates a shortened flow needs), `e3540460` (a built-in step adapts to its flow),
  `6b8fbccf` (the work steps ordered, the bookkeeping placed), `8fc5d45c` (the engine notes).
- **Milestone 5.** The replay need expect nothing.

## `verify` can be left out of a flow

- **`am`.** `Step("verify", verify.run_suite, …)` is a fixed phase of `TASK` (`src/agent_manager/workflow/task.py`):
  every subtask runs the suite, and only `allow_no_verification` (`src/agent_manager/cli.py`) runs without one.
- **`unlit`.** A flow with `verify = false` has no `verify` step: no suite runs on its subtasks, `check` skips to
  `mark_done`, and the `verification` gate does not apply. It says so in `unlit workflow show`'s `warnings`, in each
  subtask's `warnings` in the run's report, and in the done comment (`verified: nothing (this flow has no verify
  step)`). Merged bases and Integrate still verify with `verify.commands`.
- **Differs from.** No `am` test and no recording: no recorded run has a flow. The pins are
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_check_skips_to_mark_done_without_verify`,
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_without_verify_the_verification_gate_does_not_apply`,
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_says_when_nothing_was_verified` and
  `tests/acceptance/test_workflow_profile.py::test_a_flow_without_verify_says_so`.
- **Commit.** `6b8fbccf` (`verify` placed only when the flow has it), `6fee5d58` (the done comment says what was not
  verified).
- **Milestone 5.** The replay need expect nothing.

## An input that names an earlier phase renders its result

- **`am`.** `render_prompt` (`src/agent_manager/prompt.py`) resolves an input only from its fixed `_TABLE` and raises
  `EngineError` for any other name, so a phase cannot read another phase's result unless the table has an entry for
  it.
- **`unlit`.** An input that names an earlier phase of the walk renders that phase's result; a flow's step may name
  any step before it as an input, and an own step's answer reaches a later step that way.
- **Differs from.** No `am` test and no recording: no built-in phase names another phase as an input, so the built-in
  briefs are unchanged. The pins are
  `tests/modules/workflow/application/logic/test_prompt.py::test_an_input_naming_an_earlier_phase_renders_its_result`,
  `tests/modules/workflow/application/logic/test_prompt.py::test_an_earlier_phase_result_renders_even_when_empty` and
  `tests/modules/workflow/application/logic/test_compose_flow.py::test_written_inputs_are_judged_as_written`.
- **Commit.** `07d174c3` (a phase as an input), `7f31c962` (an own step's answer).
- **Milestone 5.** The replay need expect nothing.

## A card's done comment carries the advice of its own steps

- **`am`.** `compose_done` (`src/agent_manager/comments.py`) writes "facts only, no agent text": the branch, the
  commit count, the `Plan-Hash`, the documents, the `verified:` commands and the review findings fixed.
- **`unlit`.** The done comment also gains one `advice (<step>): <feedback>` line for each own step whose `feedback`
  is not blank, in the order the steps ran, on one line with every `[[` broken; an advisory step that failed still
  advises. These lines are the only agent text the comment holds.
- **Differs from.** No recording: no recorded run has an own step, so no recorded done comment changes. The pins are
  `tests/modules/runs/application/logic/test_comments.py::test_a_done_comment_carries_the_advice_of_its_own_steps`,
  `tests/modules/runs/application/logic/test_comments.py::test_advice_of_a_failed_advisory_step_still_reaches_the_card`,
  `tests/modules/runs/application/logic/test_comments.py::test_advice_cannot_open_a_board_link` and
  `tests/acceptance/test_workflow_profile.py::test_advice_reaches_the_card`.
- **Commit.** `7f31c962` (an own step's answer), `15971e4c` (the advice in the done comment), `6fee5d58` (the advice
  and the no-verify line).
- **Milestone 5.** The replay need expect nothing.

## A step's time limit is the launcher's

- **`am`.** The launcher's time for an attempt is `AgentRunner.timeout_for(phase_name)`
  (`src/agent_manager/dispatch.py`): the phase's override, else the run's default, else `DEFAULT_TIMEOUT` (1800 s). A
  phase's own `timeout` (`agent_timeout` in `src/agent_manager/workflow/task.py`) is the turn's, raised above the
  launcher's floor; it never sets the launcher's time.
- **`unlit`.** A step's `timeout_minutes` is its launcher time: `timeout_for` takes the run's entry for the phase,
  else the step's declared limit, else the run's default, else 1800 s. A step with no declared limit gets what it got
  before.
- **Differs from.** No recording: no recorded phase declares a limit, so every recorded timeout stays 1800. The pin is
  `tests/modules/workflow/application/logic/test_dispatch.py::test_timeout_for` (its rows `an override beats the
  declared limit`, `the declared limit beats the run default`, `the declared limit beats 1800` and `another phase's
  override does not beat it`).
- **Commit.** `3c482c59` (a phase's limit is its turn's launcher timeout), `e8a6a33b` (the declared limit between the
  run's entry and the run's default), `8fc5d45c` (a step's time limit).
- **Milestone 5.** The replay need expect nothing.
````

- [ ] **Step 4: Check every citation**

Run:

```bash
f=docs/project/engine-deviations.md
start=$(grep -n "^## A repository's profile states the flows of" $f | cut -d: -f1)
tail -n +$start $f > /tmp/m07-deviations.md
grep -c '^## ' /tmp/m07-deviations.md
awk '/^## /{if(n) print t": "n; t=$0; n=0} /^- \*\*/{n++} END{print t": "n}' /tmp/m07-deviations.md
grep -oE 'tests/[A-Za-z0-9_/]+\.py(::[A-Za-z0-9_]+)?' /tmp/m07-deviations.md | sort -u | while read -r ref; do
  path=${ref%%::*}; name=${ref#*::}
  if [ ! -f "$path" ]; then echo "MISSING FILE $ref"
  elif [ "$name" != "$ref" ] && ! grep -qE "^(async )?def $name\(" "$path"; then echo "MISSING TEST $ref"
  else echo "ok $ref"; fi; done
for c in $(grep -oE '`[0-9a-f]{8}`' /tmp/m07-deviations.md | tr -d '`' | sort -u); do
  git show --stat --format='%h %s' $c | head -1; done
grep -n '^- \*\*' /tmp/m07-deviations.md | sed -E 's/^[0-9]+:- \*\*([^*]+)\*\*.*/\1/' | sort | uniq -c
```

Expected: `6`; each title with `5`; every reference `ok`; 17 commits each printing its short sha and subject (none an
error); the bullet names `\`am\`.`, `\`unlit\`.`, `Differs from.`, `Commit.`, `Milestone 5.` each 6 times. A
`MISSING` line means the reference is dropped or corrected, never the test changed.

- [ ] **Step 5: Run the gates**

Run:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all three pass.

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-deviations.md
git commit -F - <<'EOF'
docs: the workflow in the profile: the six deviations

docs/project/engine-deviations.md gains the six sections of the design's section 11, each with
the five bullets of the file; the am side is read in the pin at 74cc2a0 and cited by file.

Plan-Hash: <the value from git log -3 --format=%B | grep Plan-Hash>
EOF
```

Replace the placeholder with the actual trailer value before running. If Step 2 made you rewrite or drop an `am` claim,
name it in the body.

---

### Task 3: the test map — the `test_timeout_for` row

**Files:**
- Modify: `docs/project/engine-test-map/test_dispatch.md:142`
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`
  (existing meta-tests; not edited).

**Interfaces:**
- Consumes: the parametrize ids of `tests/modules/workflow/application/logic/test_dispatch.py:148-159` (the eleven
  `id=` values of `test_timeout_for`); the alias `L` defined on line 83 of the map.
- Produces: nothing for other tasks.

**The search the spec asks for (done while planning, 2026-12-09):** `git diff m06-integrate..HEAD -- tests` removed one
test function not re-added, `test_the_settings_are_these_twelve_in_order`, and no row of the map names it; no `id="…"`
value was removed (none with single quotes either). So the only row that turns is the `test_timeout_for` row, whose
test gained four ids. Step 1 re-runs the search so the engineer reports from their own run.

- [ ] **Step 1: Re-run the search and the failing check**

Run:

```bash
git diff m06-integrate..HEAD -- tests | grep -E "^-\s*(async )?def test_" | sed -E 's/^-\s*(async )?def (test_\w+).*/\2/' | sort -u > /tmp/m07-removed.txt
git diff m06-integrate..HEAD -- tests | grep -E "^\+\s*(async )?def test_" | sed -E 's/^\+\s*(async )?def (test_\w+).*/\2/' | sort -u > /tmp/m07-added.txt
comm -23 /tmp/m07-removed.txt /tmp/m07-added.txt | while read -r t; do echo "gone: $t"; grep -rn "\b$t\b" docs/project/engine-test-map/; done
git diff m06-integrate..HEAD -- tests | grep -E "^-.*id=\"" | sed -E 's/.*id="([^"]+)".*/\1/' | sort -u > /tmp/m07-oldids.txt
git diff m06-integrate..HEAD -- tests | grep -E "^\+.*id=\"" | sed -E 's/.*id="([^"]+)".*/\1/' | sort -u > /tmp/m07-newids.txt
comm -23 /tmp/m07-oldids.txt /tmp/m07-newids.txt | while read -r id; do echo "gone id: $id"; grep -rnF "$id" docs/project/engine-test-map/; done
grep -c "the declared limit beats the run default" docs/project/engine-test-map/test_dispatch.md
```

Expected: `gone: test_the_settings_are_these_twelve_in_order` with no map line under it; no `gone id:` line; then `0`
(exit 1). If the search finds a map line, bring that row to the current name in this task too (same row shape, the
current test name copied from the test file) and list it in the commit body.

- [ ] **Step 2: Rewrite the row**

In `docs/project/engine-test-map/test_dispatch.md`, replace line 142, which is exactly

```markdown
| `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119` | reshaped | `L::test_timeout_for[the phase override wins, the run default is next, neither is 1800, only another phase's override is 1800, an override for another phase is not read, a sub-floor override passes through, a sub-floor run default passes through]` | a pure rule |
```

with

```markdown
| `test_timeout_for_prefers_the_phase_override_then_the_run_default_then_1800:1119` | reshaped | `L::test_timeout_for[the phase override wins, the run default is next, neither is 1800, only another phase's override is 1800, an override for another phase is not read, a sub-floor override passes through, a sub-floor run default passes through, an override beats the declared limit, the declared limit beats the run default, the declared limit beats 1800, another phase's override does not beat it]` | a pure rule; `unlit` puts a step's declared limit between the phase override and the run default (engine-deviations.md, "A step's time limit is the launcher's") |
```

- [ ] **Step 3: Check the ids byte for byte, then run the meta-tests**

Run:

```bash
uv run python - <<'EOF'
import re
row = next(l for l in open("docs/project/engine-test-map/test_dispatch.md") if l.startswith("| `test_timeout_for_prefers"))
listed = re.search(r"test_timeout_for\[(.*?)\]`", row).group(1).split(", ")
source = open("tests/modules/workflow/application/logic/test_dispatch.py").read()
block = source.split('@pytest.mark.parametrize("phase, overrides, run_default, declared, then"', 1)[1].split("def test_timeout_for", 1)[0]
ids = re.findall(r'id="([^"]+)"', block)
print(listed == ids, len(ids))
EOF
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q tests/architecture
```

Expected: `True 11`; then all architecture tests pass (128 passed on this branch before the card; the count is
unchanged).

- [ ] **Step 4: Run the gates**

Run:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q && uv run ruff check && uv run xarch check --strict
git diff --stat af46b271..HEAD -- unlit tests
```

Expected: all three pass; the last command prints nothing (`af46b271` is the branch tip before this card: no file
under `unlit/` or `tests/` changed since).

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_dispatch.md
git commit -F - <<'EOF'
docs: the workflow in the profile: the test map

The test_timeout_for row of test_dispatch.md names the four ids M07 added and says the rule has a
declared limit between the override and the run default. No other row names a test M07 renamed:
the only test removed, test_the_settings_are_these_twelve_in_order, is named by no row, and no id
was removed.

Plan-Hash: <the value from git log -3 --format=%B | grep Plan-Hash>
EOF
```

Replace the placeholder with the actual trailer value before running.

---

## Report (for the run report, after Task 3)

State: the three commits; the differences from D written as the code has them (Task 1's list, plus any found in
Steps 5-6); the grep read-through result (Task 1, Step 6: all `ok`); the citation check (Task 2, Step 4: all `ok`);
the test-map search result (Task 3, Step 1: only `test_timeout_for` turned).

## Self-review (done)

- **Spec coverage.** §3's eleven README parts: 1 flow (A flow table and bullets), 2 step (table and bullets), 3 three
  flows (TOML block, checked in Task 1 Step 5), 4 placement (What the engine places for you, with the `_NEEDS`
  message), 5 inputs and gates and `docs_commit`'s three forms and the quick-flow example, 6 answer and `blocks` and
  advice, 7 prompt lifecycle, refusals table, `instructions`, `model`, `timeout_minutes` precedence, the fixer, 8 the
  engine notes (all 17 names of `NOTES`, checked by script), 9 `--workflow` hidden and the two-run milestone, 10
  `unlit workflow show` synopsis, fields, `--step`, the use, the warning, 11 what you cannot do (D §14 less the cost
  column). §2's known differences stated in README text and commit body. §4: six titles verbatim from D §11, five
  bullets in the file's order, pins from the spec's list plus `test_prompt.py` for deviation 4 (the spec's list has no
  pin for a phase as an input; `test_prompt.py` holds it), commits from the spec's candidates, all checked. §5: the
  row and the search. §6-§8: Global Constraints and the checks.
- **Placeholder scan.** The only placeholders are the `Plan-Hash` value, which the brief forbids computing and the
  engineer copies at commit time, and `<D>` in expected output, the temporary folder.
- **Consistency.** Anchors used by links (`#a-workflow`, `#a-checker`, `#what-the-engine-places-for-you`,
  `#the-engine-notes`, `#choosing-a-flow`) match headings written in Task 1 and are checked in Step 4.
- **Review Focus.** Each of its five lines has its check: Task 1 Steps 5 and 6, Task 2 Step 4, Task 3 Step 3.
````
<!-- task-pipeline: validated -->
