# unlit

A dark software factory: a board and a run engine in one tool.
Command line: `unlit` (alias `un`).

You write the work as cards on a local board. `unlit` then drives Claude Code agents through them, each story in its
own git worktree: explore, spec, plan, implement, review, and your own verification commands. A milestone run ends
with its stories merged into one `<prefix>-integrate` branch for you to read and merge.

Status: 0.6.0, early. The board and the run engine work; commands and formats may still change between releases.

> **Warning.** Runs start Claude Code with `--dangerously-skip-permissions`: the agents run commands and edit files
> without asking. Where `bwrap` or `unshare` is available each agent gets its own process namespace, so it cannot
> signal the engine, but that is **not a sandbox**: it can still read and write what your user can, and use your network. Run `unlit` only on repositories
> and boards you trust, ideally in a virtual machine or container.

## Install

```bash
uv tool install unlit      # or: pipx install unlit
unlit --help
```

- Python 3.13 or newer. Developed and tested on Linux.
- The board needs nothing else.
- Runs also need `git` and the [Claude Code](https://claude.com/claude-code) CLI, `claude`, on `PATH` and signed in.
  Agent work counts against your Claude usage.

## First run

In a git repository:

```bash
unlit init
unlit add --title "Greeting"                                        # the milestone
unlit add --title "Say hello" --parent <milestone-id>               # a story
unlit add --title "Add the hello command" --parent <story-id> \
  --description "What it must do, and how you will know it works."  # a subtask: the unit an agent builds
unlit profile new                                                   # writes unlit.toml; put your test commands in it
unlit run --milestone "Greeting" --branch-prefix m1 --dry-run --pretty
unlit run --milestone "Greeting" --branch-prefix m1
```

The engine never modifies the base branch and pushes nothing.

## Repository profile

A repository describes how unlit works on it in `unlit.toml` at its root:

```toml
version = 1

[run]
base_branch = "main"

[verify]
commands = ["uv run pytest -q", "uv run ruff check", "uv run xarch check --strict"]
```

```bash
unlit profile check [PATH]     # validate the file and show the values in force
unlit profile explain [KEY]    # what each key means, accepts and defaults to
unlit profile new [FOLDER]     # write unlit.toml in FOLDER (default .), never replacing one
```

The `profile` commands print JSON (`--pretty` indents it) and exit 1 on failure.
A flag beats the profile, and the profile beats the built-in default.

### A checker

The `[check]` table is optional. This is an example for a repository whose checker is a command `my-checker` that
prints findings; it is not this repository's profile:

```toml
[check]
commands = ["my-checker --format findings"]
max_fixes = 2
protected = ["architecture/", "tests/architecture/"]
```

| Key | Accepts | Default | Meaning |
|---|---|---|---|
| `check.commands` | a list of non-empty strings | `[]` | the checker commands; none means no checker |
| `check.max_fixes` | an integer from 1 to 5 | `2` | how many times the fixer may run for one subtask |
| `check.protected` | a list of non-empty relative paths with no `..` part | `[]` | what the fixer may not change |

- An entry of `check.protected` is a file, or a whole folder, relative to the repository root. In an entry,
  a trailing `/` changes nothing, and there are no patterns: `architecture/` and `architecture` protect the same folder
  and everything in it.
- `unlit.toml` itself is always protected, listed or not, and so is the `.gitignore` of every folder above an entry
  (for `unlit.toml`, the root `.gitignore`).
- A protected path is every file at or under an entry, but one that the `.gitignore` files of the branch's last commit
  ignore, such as `__pycache__/`. A rule from anywhere else hides nothing: a file that `.git/info/exclude`, a global
  excludes file, or a `.gitignore` the last commit does not hold ignores still counts, and so does that `.gitignore`
  itself. So a `.gitignore` written during a fix, even one that ignores itself, cannot hide a file under a protected
  folder. A tool that writes its own self-ignoring folder (such as `.pytest_cache/`) inside a protected folder makes
  that folder's files count too, even when the repository's `.gitignore` names the folder. Keep such tools' caches out
  of protected folders; after an escalation caused by one, delete the folder, then resume.
- `check.max_fixes` and `check.protected` are validated even when `check.commands` is empty or missing, and take
  effect only when `check.commands` names at least one command.
- The profile is the only way to set a checker: there is no `--check` flag. A new run takes the checker of the
  profile, and `unlit resume` keeps the one the run recorded.

What a run does with a checker is under [The checker loop](#the-checker-loop).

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
- You write `steps` or `remove`, never both: the flow's `steps` is refused with `cannot be combined with remove`. List
  the steps, or remove from the built-in ones.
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
| `max_loops`: 1 to 5, default 1 | how often `on_fail` may send it back | the same, only with `on_fail` | the same, only with `on_fail` |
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
- An earlier step may be an input only when it always leaves an answer. A step between `plan_check` and `docs_commit`
  is skipped when the card already has a validated plan, and a step that does not block (`blocks = false`) leaves none
  when it fails, so naming either is refused: `'<input>' may leave '<step>' no answer: plan_check skips it when the card
  has a validated plan`, or `'<input>' may leave '<step>' no answer: it does not block, so a failure gives none`.
- `fix` runs again after Integrate, in the `repair` walk, where no other step runs, no document is written and no
  card is given, so its `inputs` take only `repo_docs`, `verification`, `branch`, `base_branch`, `feedback`,
  `findings`, `checks` and `protected`; any other is refused: `'<input>' is not given to fix when it runs again after
  Integrate; fix may read: …`. A `fix` with its own `prompt` reads `plan_hash` and is told to add the `Plan-Hash`
  trailer in `task`; in `repair`, after no `docs_commit`, it reads neither. An `on_fail` of `fix` that names a step
  other than `fix` and `recheck` holds in `task` only: in `repair`, which runs no other step, a failing `fix` stops
  the card, as the built-in `fix` does.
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
  | the file holds only whitespace | `is empty: <path>` |

- `unlit profile check` shows each prompt as `{path, sha256, bytes}`, never its text.
- `prompt` replaces the built-in prompt and its method. `instructions` keeps both and adds your text after them; use it
  for a rule or two.
- `model` is the model on the run's default harness. An own agent step with none runs on the built-in reviewer's.
- `timeout_minutes` is the step's real time limit; [Time limits](#time-limits) says which limit wins.
- The [checker](#a-checker)'s fixer cannot change a prompt file of the run's flow, as it cannot change `unlit.toml`.

#### Time limits

Every agent step has a real time limit. The first one that is set wins:

1. `--harness-timeout PHASE=SECONDS`, or `harness.timeouts.<phase>` in `unlit.toml` (built-in step names only);
2. the step's `timeout_minutes`;
3. `--harness-timeout SECONDS`, or `harness.timeout` in `unlit.toml`;
4. the built-in 1800 seconds (30 minutes).

- `harness.timeout` and `harness.timeouts.<phase>` take 60 to 86400 seconds.
- `--harness-timeout [PHASE=]SECONDS` also takes 60 to 86400, and you can give it more than once: a bare value is the
  run's default, `PHASE=SECONDS` sets one phase. `unlit run` records it with the run. On `unlit resume` it replaces
  both recorded values and is recorded; without it, the run keeps the timeouts it started with.
- **A step near its limit is flagged.** An attempt that did not time out, but ran at least 80% of its limit, adds a
  warning to the report and records a `warning` event with the code `step_near_limit` on the run, so `unlit watch`
  shows it:

  ```text
  phase 'implement': attempt 1 ran 25.0 of 30.0 min (83% of its limit)
  ```

  Every agent step of every flow is flagged the same way. An attempt that timed out is not flagged: it fails, as
  before.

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

## Board

unlit keeps a local board for each project: cards (units of work), issues (bugs, questions, findings), comments,
and the project's Markdown documents. From a clone of this repository, run it as `uv run unlit`, or from another
directory as `uv run --project <clone> unlit`.

### Quick tour

```bash
unlit init                                        # register the current directory as a project; writes nothing into it
unlit add --title "Write the parser"              # a card; the answer carries its id
unlit add --title "Ship it" --blocked-by <id>     # a card that waits for another
unlit next                                        # the cards that can start now, oldest first
unlit tree                                        # the whole board, children under parents, with statuses
unlit show <id>                                   # a card, issue or document in full
unlit update <card-id> --status done              # done releases the cards it blocked
unlit delete <id>                                 # a card, issue or document; --cascade also deletes a card's children
unlit projects                                    # every registered project and its id
unlit issue open --title "Parser crashes" --blocks <card-id>   # an open issue blocks the card
unlit issue close <id> --reason wontfix           # closing it, for any reason, unblocks the card
unlit doc add docs/notes.md --tag design          # register a Markdown file; unlit keeps a backup of it
unlit doc update <doc-id>                         # run after every edit of a registered file
unlit comment add <card-or-issue-id> "Decided: see [[notes]]"  # [[notes]] links the document by its file stem
unlit tag list                                    # every tag in the project, with counts
unlit export > board.json                         # a JSON snapshot of the current project
unlit import board.json                           # restore it (it asks before replacing a board that is not empty)
```

Ids are full uuids, copied from the answers; there is no prefix matching. `unlit <command> --help` lists a command's
options.

### Output

A board command answers with one line of JSON on stdout: `{"ok": true, "data": ...}`, or
`{"ok": false, "error": {"type": ..., "message": ...}}`. It exits 0 on success and 1 when it refuses. A command line
that is not one (an unknown command or option, a missing argument) exits 2 and prints a usage message, not JSON.

`--pretty` (or `--human`) prints text instead. A refusal reads `Error (type): message`. `tree`, `list`, `next`,
`show`, `issue list`, `doc list`, `comment list` and `import` draw a text of their own; every other command prints its
data as it is (`projects` and `tag list` too), and an empty list as an empty line. `export --pretty` prints the
snapshot as indented JSON, without the envelope. `unlit prompt` prints Markdown.

### Projects

`unlit init [--name NAME]` registers the current directory and writes nothing into it. Run again in a registered
root, it keeps the project's id and board and only renames it: to `--name`, or without it back to the folder's name.

The current project is the deepest registered root at or above the working directory, so commands work from
subdirectories, and projects can nest. Outside every project a board command refuses with
``no registered project at or above <dir>; run `unlit init` there`` (`ProjectNotFoundError`). From inside a project,
`show` reads an entity of any project, and a card may be blocked by a card or issue of another project.

- After moving a repository, run `unlit init --relink <old-root-or-id>` in its new place.
- `unlit projects` lists the projects and their ids.
- `unlit forget [PATH]` or `unlit forget --project <id>` (not both: `UsageError`) removes a project with its stored
  board and backups, never a file of the repository. `PATH` is compared as written with the registered root: give the
  full path, not `.`; with neither, it forgets the current project. A card elsewhere that was blocked by its cards
  reads those blockers as not-found, and stays blocked, until the ids come back.
- `unlit purge` deletes **all** unlit data, every project's, after a y/N question (`--yes` skips it). With no one to
  answer and no `--yes` it aborts with exit 1 and deletes nothing.

### Cards

```bash
unlit add --title T [--description D] [--parent ID] [--blocked-by ID]...
unlit list [--status S] [--parent ID]
unlit update ID [--title T] [--description D] [--status S] [--parent ID] [--clear-parent]
unlit delete ID [--cascade]           # a card with children needs --cascade (else CardHasChildrenError)
unlit block ID --by ID                # the blocker is a card or an issue, possibly of another project
unlit unblock ID --by ID
unlit tree [ID]
unlit next [--limit N] [--parent ID]
```

A card's stored status is `todo`, `in_progress`, `done`, `merged`, `canceled` or `archived`. `blocked` is derived,
never stored: `update --status blocked` is refused (`InvalidStatusError`), and so is a block that would make a cycle
(`CycleError`). A card with children is a container, not work: `next` lists the leaf `todo` cards that can start now,
oldest first, or with `--parent` that card's ready direct children. A blocker releases its dependents once it is
`done`, `merged`, `canceled` or `archived`; a container blocker once all its children are released.

### Issues

```bash
unlit issue open --title T [--body B] [--ref ID]... [--blocks CARD_ID]...
unlit issue list [--status open|closed]
unlit issue update ID [--title T] [--body B]
unlit issue close ID [--reason resolved|wontfix|duplicate]   # resolved by default
unlit issue reopen ID
```

An open issue blocks the cards it blocks; closing it, for any reason, unblocks them.

### Comments

```bash
unlit comment add ID BODY [--author NAME]   # BODY - reads the text from stdin
unlit comment list ID
unlit comment delete COMMENT_ID
```

Comments go on cards and issues only (a document refuses them: `NotCommentableError`), and an empty body is refused
(`EmptyCommentError`). The author is `--author`, else `$UNLIT_AUTHOR`, else `$BRD_AUTHOR`, else the login name; an
agent should set `UNLIT_AUTHOR` to its name.

### Documents, tags, references and links

```bash
unlit doc add PATH [--title T] [--tag T]...
unlit doc list [--tag T]... [--missing]
unlit doc update ID [--path P] [--title T]   # after editing, moving or renaming the file
unlit doc restore ID [--force]
unlit tag add ID TAG...
unlit tag remove ID TAG...
unlit tag list [ID]                          # without an id: every tag with its count
unlit ref add SRC_ID DST_ID
unlit ref remove SRC_ID DST_ID
```

A document is a `.md` file inside the project root, registered with `doc add`; its file stem is unique in the project,
ignoring case. unlit keeps a backup and compares hashes whenever it reads one: a changed file refreshes the backup, a
missing one is served from it. A document's state is `ok`, `updated`, `missing` or `lost`. `doc restore` writes the
backup back, and is the only board command that writes into the repository; it will not overwrite a file that differs
without `--force` (`RestoreConflictError`). `delete` of a document keeps its source file. Tags are for documents
only.

`ref add` records an explicit reference. Links are written in card descriptions, issue bodies and comments as
`[[id]]`, `[[stem]]`, `[[target|alias]]` or `[[target#heading]]`, and are ignored inside code. `show` lists an
entity's references and backlinks; `show --pretty` writes each link as `[[title]]`, the title of its
target (or `[[alias]]`).

### Where the data lives

One SQLite file, `$XDG_DATA_HOME/unlit/unlit.db`, or `~/.local/share/unlit/unlit.db` when `XDG_DATA_HOME` is unset
or empty, with the document backups in `docs/<id>.md` beside it. `init` writes nothing into the repository, so a board
does not travel with a clone: use export and import. `--help` and `prompt` do not create the store. unlit never
reads or writes `brd`'s data.

### Export and import

`unlit export` prints a snapshot of the current project, and `unlit export --all` of every project, from any
directory; the format is `brd_export: 2`. `unlit import FILE [--yes]` keeps ids, content, timestamps and document
backups, and never writes a source file of the repository (that is `doc restore`'s). It also reads format 1, a bare
card-tree list, and `export --pretty` output.

- A snapshot with **one** project lands in the current project. When the working directory is in none, it registers
  that directory, keeping the snapshot's project id unless a registered project has it already or the snapshot has
  none. This holds for the `export --all` of a board with one project too.
- A snapshot with several projects puts each in the registered project with its id, else registers it at its recorded
  root when that directory exists; it works from any directory. Otherwise it refuses and writes nothing:
  `ProjectAlreadyExistsError` when another project is registered at that root (`unlit init` was run there first),
  `ProjectRootNotFoundError` when the directory does not exist.
- An id that belongs to a project the import is not replacing is refused (`EntityAlreadyExistsError`).
- A project that already has entities is replaced only after a y/N question or `--yes`; with no terminal and no
  `--yes` the import refuses (`ProjectNotEmptyError`) and writes nothing. What would be replaced is printed on stderr.

### Moving a board over from brd

```bash
brd export --all > board.json     # with brd, on the machine that has the board
unlit import board.json           # add --yes to replace projects that are not empty
```

- With several projects, each lands at its recorded root when that directory exists. Do not run `unlit init` in those
  roots first: the import would refuse them (`ProjectAlreadyExistsError`).
- With a single project, run the import from that project's root directory: a one-project snapshot lands in the
  working directory.
- unlit does not read `brd`'s database. A `brd` still on its old layout must be upgraded first (any `brd` data command
  at its current release does it), then exported.
- `brd` and its data are left as they are.
- Afterwards, `unlit prompt >> CLAUDE.md` tells agents to use unlit.

### For agents

`unlit prompt >> CLAUDE.md` adds the usage snippet to a repository's agent instructions, and `unlit --help` ends with
the usage guide: cards and containers, issues, blocking, documents, links, comments and output.

## Planning a milestone

`unlit plan` creates a milestone's cards from one JSON file, the proposal, instead of one `unlit add` and `unlit block`
at a time. The flow:

1. Write the proposal file (below).
2. Run `unlit plan check proposal.json` and fix the file until it reports no finding.
3. Have a person approve the file. The approval is on the file, not on cards: nothing is on the board yet.
4. Run `unlit plan apply proposal.json` from the repository. It creates the cards, then runs
   [`unlit check`](#checking-a-board) on the new milestone.

```bash
unlit plan check PROPOSAL [--pretty]
unlit plan apply PROPOSAL [--repo-dir PATH] [--dry-run] [--pretty]
```

- `--repo-dir` (default `.`): the repository whose board gets the cards. `--pretty` indents the JSON by 2.
- `--dry-run`: list what an apply would create and block, and write nothing. It does not run the shape check.
- **`check` writes nothing** and needs no project: it reads the one file and judges it.

**Output.** One line of JSON. On success `{"ok": true, "data": ...}`, exit 0:

- `check`: `{"proposal", "findings": [], "metrics": {"critical_path", "critical_cards", "lanes", "lane_count"}}`.
- `apply`: `{"milestone_id", "created", "blocked": [{"key", "by"}], "kept", "unplanned", "check": "passed"}`.
- `apply --dry-run`: `{"would_create": [{"key", "title", "parent", "blocked_by"}], "would_block": [{"key", "by"}],
  "kept", "unplanned"}`. `would_create` and `would_block` name the file's own keys; every other list names plan keys
  (`<slug>/<key>`).

On a refusal `{"ok": false, "error": {"type", "message", ...}}`, and **every refusal of both commands exits 1**:

| `type` | When | More fields |
|---|---|---|
| `ProposalUnreadable` | the file cannot be read as UTF-8 text: missing, a folder, no permission | none |
| `ProposalMalformed` | the text is not a proposal | `problems: [{path, message}]` |
| `ProposalInvalid` | the proposal breaks a rule | `findings: [{rule, path, message}]`, `metrics` (`null` after a STRUCTURE finding) |
| `PlanBoardRefused` | `apply` only: the board refused, for example no project at or above `--repo-dir`, or holds a card the file moved or an edge the file reverses (below); `--dry-run` refuses these too | `created` |
| the shape check's own type, such as `CardShapeError` | `apply` only: `unlit check` refused the new milestone | `milestone_id`, `created` |

`created` lists the plan keys of the cards created before the refusal. `unlit check` run on its own exits 3; inside
`apply` its refusal exits 1. A usage error exits 2.

**The file.** A JSON object with exactly the keys `slug`, `spec` (a string), `requirements` (a list of ids) and `cards`.
Every card has `key`, `title`, `description`, `parent` (a key, or `null` for the milestone) and `blocked_by` (a list of
keys). A subtask also has `files`, `est_lines` (an integer, 0 or more), `kind` (`behavior`, `docs`, `config` or
`refactor`) and `spec_refs`. `slug` and every `key` match `[a-z][a-z0-9-]{0,39}`; a `title` is not blank. An unknown,
missing, repeated or wrongly typed key is a `ProposalMalformed` problem with its path, such as `cards[2].files[0]`.
**A slug names one milestone for good**: it must be unique on the board and is never reused for another milestone,
because the apply finds its cards by the slug.

```json
{"slug": "retry", "spec": "docs/specs/retry.md", "requirements": ["R1", "R2"], "cards": [
  {"key": "m", "title": "Retry failed uploads", "description": "The goal.", "parent": null, "blocked_by": []},
  {"key": "core", "title": "The retry loop", "description": "The story.", "parent": "m", "blocked_by": []},
  {"key": "loop", "title": "Retry an upload three times", "description": "Constraints.", "parent": "core",
   "blocked_by": [], "files": ["app/upload.py", "tests/test_upload.py"], "est_lines": 120, "kind": "behavior",
   "spec_refs": ["R1"]},
  {"key": "docs", "title": "Document the retry", "description": "The story.", "parent": "m", "blocked_by": ["core"]},
  {"key": "readme", "title": "Describe the retry in the README", "description": "Read app/upload.py first.",
   "parent": "docs", "blocked_by": [], "files": ["README.md", "app/upload.py"], "est_lines": 0, "kind": "docs",
   "spec_refs": ["R2"]}]}
```

**The rules**, in the order they run. When STRUCTURE reports, no other rule runs and `metrics` is `null`; otherwise
every rule runs and the metrics are present.

| Rule | A finding when |
|---|---|
| `STRUCTURE` | the file is not one milestone (`parent` null, no blocker) with stories under it and subtasks under the stories; a key is used twice; a story is blocked by a card that is not a story, or a subtask by a card that is not a subtask of its story; there is a cycle; a story has no subtask, or its subtasks are not one chain; a card that is not a subtask has `files`, `est_lines`, `kind` or `spec_refs`, or a subtask lacks `kind` or `est_lines` |
| `FILES` | a subtask names no file, or an entry is empty, has whitespace at either end, has a backslash, is absolute, has a `.`, `..` or empty segment, or repeats an entry of the same card |
| `SIZE` | a subtask's `est_lines` is above `MAX_LINES` (300), or it names more than `MAX_FILES` (10) counted files; `__init__.py` files and paths that start with `tests/` are not counted |
| `OVERLAP` | two stories with no `blocked_by` path between them, either way, name the same file; add an edge or merge them. No path is exempt, `unlit/bootstrap/app.py` included |
| `DOCS-AFTER-CODE` | a `docs` subtask names a file that a subtask of another kind names, and does not follow it: earlier in its own chain, or in a story its story reaches over `blocked_by` |
| `COVERAGE` | an id of `requirements` is named in no subtask's `spec_refs`, or a subtask's `spec_refs` names an id not in `requirements` |

**The metrics**, counted in cards: `critical_path` is the subtask keys of the heaviest chain of stories over
`blocked_by` (each story weighs its number of subtasks), and `lanes` is the story keys of the widest level of
stories that can run side by side. `critical_cards` and `lane_count` are their lengths.

**The apply.** It checks the file as `check` does, then reads the board once.

- Each card it creates ends its description with the trailer `Plan-Key: <slug>/<key>`, after a blank line. A
  subtask's description is followed by its `Kind:`, `Files:`, `Est-Lines:` and `Spec:` lines.
- A card whose `Plan-Key` is already on the board is kept as it is, whatever its title or text now; a blocker edge the
  kept card lacks is added, and a board edge the file does not have is left alone.
- Before it writes anything, the apply refuses, naming plan keys, when a kept card is not below the card the file
  names as its parent (the file moved it, or a reused slug matched another milestone's cards): fix that by hand. It
  refuses the same way when an edge of the file would close a loop with a board edge the file does not have, such as
  an edge the file reverses: remove the old edge with `unlit unblock` first.
- A card of the same slug that the file no longer has is listed in `unplanned` and stays.
- **The apply never updates and never deletes a card.**
- A board refusal half-way stops it at once: the cards created stay, the message names the step's plan keys, and a
  second apply creates only the rest once the cause is gone. An edge the file reverses is never removed by the apply:
  remove it by hand with `unlit unblock`.
- **One apply at a time** is the rule of use. It is not enforced: two applies of one file at the same moment can
  create a card twice.

**The module.** `unlit/modules/planning` holds the two commands and is not part of the engine. It has two ports:
`ProposalFiles` reads a proposal file, implemented by `LocalProposalFiles`; `PlanBoard` reads the cards, adds a card
and adds a blocker edge, implemented by `BoardPlanBoard` over the board module. Both are wired in
`unlit/bootstrap/app.py`.

## Runs

A run does each card with the flow `task`, or the flow `--workflow NAME` names; see [A workflow](#a-workflow).

```bash
unlit run --milestone M --branch-prefix p            # every remaining subtask, then the integrate branch
unlit run --story S --branch-prefix p                # one story, no integrate branch
unlit run --card ID --branch-prefix p                # one subtask
unlit run --board                                    # every open milestone, in dependency order
unlit status [RUN_ID]                                # one run: story, subtask, phase, attempt, state
unlit runs                                           # this project's runs, newest first (--all-projects)
unlit watch --all --follow --from-now                # events as they happen, one JSON line each
unlit logs RUN_ID CARD_ID                            # an attempt's prompt, result and output
unlit pause RUN_ID                                   # park at the next phase boundary
unlit resume RUN_ID                                  # continue a stopped, escalated or killed run (--detach: in the background)
unlit cancel RUN_ID                                  # stop a running run for good
unlit reset RUN_ID                                   # close a run nobody is driving
```

- A run uses the `verify.commands` of `unlit.toml`, or each `--verify "<command>"` given. With neither it needs
  `--allow-no-verification`.
- `--detach` runs in the background. On a machine with systemd the run gets a scope of its own (`unlit-run-<pid>.scope`),
  so it goes on when the terminal or the agent session that started it closes. When systemd gives none, the run starts
  all the same and the answer's `warnings` says that it may end with that session, and why. A run in the foreground can end
  with its session, so an agent starts and resumes runs with `--detach`. Logging out of the machine still ends a run that
  was started from a desktop session, unless `loginctl enable-linger` is on for the user. A run
  started from an SSH or console login stays in the login's scope, which outlives the login, except on a machine whose
  `logind.conf` sets `KillUserProcesses=yes`: there it ends at logout, and no warning says so.
- **The temp folder.** A suite writes to the `TMPDIR` the run was started with. The run does not record it: give it again
  at every resume. On a disk, a suite that makes many small synced writes (SQLite, git) can be far slower: `unlit`'s own
  took 26 to 32 minutes on a busy machine, and about 3 with a `TMPDIR` in memory.
- **Usage limits.** By default, a phase that hits a usage limit of its harness waits up to 5 hours: to the reset the
  limit states, plus a minute, else an hour at a time, at most 5 waits. Then it escalates. `--max-limit-wait HOURS`
  sets the cap; `0` never waits. A wait does not use up an attempt and holds no [resource slot](#resources). The run
  records the value and keeps it on resume; `unlit resume RUN_ID --max-limit-wait HOURS` replaces it.
- A run **escalates** when it needs you: read `unlit status` and `unlit logs`, fix the cause, then `unlit resume`.
- **A stuck story stops alone.** A story that escalates (its drive escalates, or its merged base fails) is recorded
  `escalated`. Running sibling stories finish, every story that does not depend on it still starts, and only its
  dependents wait. The run ends `escalated`, with no integrate branch, once no story runs and none can start.
  `unlit resume` picks up the stuck story and its dependents. `unlit pause` and `unlit cancel` still stop the whole
  run.
- **A board run waits for a resumed blocker.** In `unlit run --board`, a milestone whose blocker escalated re-reads
  the blocker every minute while other milestones of the board still run, and runs once you resume the blocker in
  another shell and its card and its run end `done`. When nothing else runs, it is reported `blocked`.
- **A board run adopts a milestone that is already running.** When a milestone's own run is live (you resumed it by
  hand), `unlit run --board` does not refuse the board: it starts the other open milestones, checks every minute
  whether that very run is still live (another run of the milestone, newer or older, does not count), and reports it
  `"adopted": true` with the status that run ended with. Its dependents wait
  for it as for any milestone. At launch, any other live run that holds a claim of the board still refuses the whole
  board. After launch, at a re-read, such a claim sets only its own milestone aside, and that milestone is judged
  again at every pick ([A board run follows the board](#a-board-run-follows-the-board)).
- **A milestone with a live run of its own stays on the board.** While a milestone's own run is live, `unlit run
  --board` counts that milestone as open even when every card under it is `done` (the run is still integrating) and
  its own card is `done`: it is adopted and waited for, and its dependents stack on its integrate branch and wait
  until that run ends `done`. A `merged`, `canceled` or `archived` milestone stays closed whatever runs. The preview
  (`--dry-run`) lists it the same way; `unlit check` does not look at runs.
- **A blocker whose last run failed is run again.** When every card of a milestone is `done` but its own newest
  run is over and did not end `done` (its final suite was red, a merge conflict stayed open, it was stopped, canceled
  or reset) and an open milestone waits for it, directly or through other such milestones, `unlit run --board` counts the
  milestone as open. It runs it again, which goes straight to the joining step, and its dependents wait until that run
  ends `done`. When nothing waits for it, it stays closed. Mark the milestone `merged` when its work has landed: a
  `merged`, `canceled` or `archived` milestone is never run again. One board run starts a milestone at most once.
- **A blocker that is no base is a refusal.** The board does not run these blockers again and does not build on them; it
  refuses the milestone that waits for one, with `MilestoneBlockersError`:
  - a finished blocker whose newest own run recorded no end and is not live: its process was killed, or its heartbeat is
    more than 30 seconds old. `unlit resume` that run. When it was killed inside a merge, the resume ends `escalated` and
    names the worktree: finish the merge there and resume again. Earlier versions went on and built on the blocker's
    integrate branch, which may hold only a part of its work; such a board now stops here.
  - a blocker that is `done` over open cards and has a run of its own that recorded its end, `done` included: you set it
    `done` by hand, or you added a story after it was built. The board does not build those cards, and the blocker's
    branch does not hold them: build them with `unlit run --milestone M --branch-prefix <its prefix>`, or cancel them.
    With no run of its own, a `done` blocker counts as finished whatever its cards say.

  For both, mark the blocker `merged` instead when its work has landed. At launch and in the preview the board is refused;
  at a re-read only the dependent is set aside. A blocker no open milestone waits for refuses nothing, and neither does
  one whose dependent already has a live run.
- **A blocker you run again while the board runs.** Before a board run starts a milestone, it reads how the newest own run
  of each blocker stands, even of a blocker that already ended `done` in this board run. When you started that blocker
  again by hand and it still runs, the board waits for that run, reports the blocker `"adopted": true`, and builds the
  dependent on the new work. When that run failed or recorded no end, or the blocker has open cards again, only its
  dependents are set aside, with the blocker, the run and the way out named.
- **A blocker whose branch misses finished work is a refusal.** Before a milestone is built on a finished blocker that has
  a run of its own, the board asks git which branches under the blocker's prefix its integrate branch does not hold. When
  the branch of a finished card is among them (you finished an added story with `unlit run --story`, or built a card by
  hand on its branch), the dependent is refused, or set aside at a re-read, with the card, its branch and the way out
  named: `unlit run --milestone M --branch-prefix <its prefix>` joins the work. The branch of a card is the one its title
  gives under that prefix, or, when there is no such branch, the newest one the card was built on; for a card renamed
  since, the text first says to give it its earlier title. Work under another prefix is not seen, nor is a branch that is
  gone. A blocker with no run of its own is not asked about.
- **A blocker that holds work you took out is a refusal.** You canceled, archived, deleted or moved a story or a card of a
  finished blocker, or built a card again, after its run joined it. The board judges the blocker's branch by
  [the rule a run judges its own result by](#what-a-joined-result-holds-and-what-a-run-says-about-it). When joining the
  blocker afresh would drop that work, the dependent is refused, or set aside at a re-read, with the card and three steps:
  set the old branch and its folder aside, then run the blocker again. To keep the work instead, set the card or story
  `done` again. When a card in play stands on the work, it stays, and the dependent goes on with one `warning` in the
  report's `changes`; the preview does not show it. The same holds for a card you canceled or archived before the
  blocker's newest run ended `done`, when that run built it and kept it. When you canceled it after that end, the
  dependent is refused. When no card of the blocker is left in play, cancel the blocker.
- **A blocker built without its own blocker is a refusal.** With M1 <- M2 <- M3, M3 is not built on M2 while M2's
  integrate branch does not hold M1's, however far down the chain that is: M2 was built from the base branch, or M1 was
  joined again after M2 was cut. The text names both and the steps: run M1 again when it did not end `done`, set M2's
  branch aside, and run M2 with `--base-branch <M1's prefix>-integrate`. Mark M1 `merged` when its work has landed. Only
  milestones with a run of their own and an integrate branch are compared.
- **The branch prefix a board run uses.** A finished milestone keeps the prefix its newest own run recorded: its
  dependents stack on `<that prefix>-integrate`, and a board run that runs it again does so under that prefix, whatever
  `--branch-prefix` the board has now. An open milestone gets the prefix of the board, even when a run of its own
  already built some of its cards under another one: that run ends `escalated`, because the built branches are not
  there. Go on with `unlit run --milestone M --branch-prefix <its prefix>`, the prefix of the run that built the cards.
  The same command repairs a milestone that has already failed under a second prefix. Resuming the earlier run does not:
  the failed run stays the newest one, and every board run goes by the newest.
- **A built blocker whose branch is gone is a refusal.** When a blocker is finished, not marked `merged`, was built by a
  run of its own that did not fail, and its integrate branch does not exist, the board does not guess that it landed. At
  launch and in the preview the board is refused (`MilestoneBlockersError`), with the milestone and the branch named; at
  a re-read only the dependent is set aside. Mark the blocker `merged` if its work has landed. When the branches of its
  cards still exist, `unlit run --milestone M --branch-prefix <its prefix>` joins them again; when they are gone too, that
  run ends `escalated` every time, and only `merged` helps. A blocker finished with no run of its own and no integrate branch counts as landed.
- **A squashed or rebased integrate branch is a refusal too.** Git can no longer see the cards' branches in it, so a board
  run takes their work as missing. Mark the milestone `merged` once its work has landed.
- **A resume can change the bounds.** `unlit resume RUN_ID --max-concurrent N` sets how many stories run at once from
  there on, for a milestone run; `--max-limit-wait HOURS` sets the usage-limit cap. Each replaces the recorded value
  and is recorded; without it, the run keeps the value it started with. `unlit run --max-concurrent` defaults to the
  profile's `run.max_concurrent`, else 4.
- Runs are recorded in `runs.db` in the data directory; `unlit backup` copies it safely while runs are live.

**What a run claims.** A live run holds claims on cards and branches. A second run that needs one of them is refused
with `ClaimedError` (exit code 3) before it writes anything. A claim ends with its run's process.

| Run | Claims |
|---|---|
| `unlit run --card C` | `card:C` |
| `unlit run --story S` | `card:S`, and the card and branch of every remaining subtask of `S`; not the milestone, no integrate branch |
| `unlit run --milestone M` | `card:M`, every story the run plans, every remaining subtask, and `branch:<prefix>-integrate`; at every replan the claims follow the new plan |
| `unlit run --board` | the claims of `--milestone` for each milestone it runs |
| `unlit resume RUN_ID` | the same set as the run's kind, worked out again from the board, so with the cards and stories added since |

So two story runs of one milestone run side by side, while a milestone run refuses, and is refused by, a story run of
any story it plans. A subtask already `done`, and every subtask of a closed story, adds no claim. One story is not
claimed by a milestone run:

- a `canceled` or `archived` story, which the run does not plan. A story run of it plans nothing and drives nothing.

A story added while the milestone runs is taken, with its claims, when the run plans again. While a story run of that
story is live, the milestone run waits for it: the claim refuses the plan.

### A running milestone follows its board

A milestone run reads its board while it runs, and plans again when the work left to do has changed. Every
milestone run does this: `unlit run --milestone`, each milestone of `unlit run --board`, a run started with
`--detach`, and `unlit resume` of a milestone run, attached or with `--detach`. `unlit run --story` and
`unlit run --card` plan once, when they start. A story run still reads each card's text when it starts the card, and
flags a card that was edited or canceled while it was built, as a milestone run does.

- **When the run looks.** The run reads the board right before a card starts. It plans again only when the work left
  to do changed: a card added, removed, canceled, finished, reordered or moved, an open card put below a subtask, a
  story whose cards cannot be put in one order, or a built card that is no longer on the milestone. A new title, a new description, a story's status and a move between
  `todo` and `in_progress` never make it plan again. An edit you undo before the next read is no change.
- **The cards in hand finish.** When the board changed, no new card starts. The cards being built go on to their
  end. Then the run plans again from the board.
- **An accepted plan.** The run records one `warning` `board_replan`, with the lists `added` and `removed`, and posts
  no comment. The run's claims become those of the new plan in one step.

| You do | The run does |
|---|---|
| Add a subtask, chained after the last one | The cards in hand finish. Then the run plans again and builds the new card in its place. `unlit watch` shows one `board_replan` warning. |
| Add a subtask and do not chain it | No new card starts: the run waits (below). The milestone card gets a comment with the shape problem. Chain the card and the run goes on within a minute. |
| Put a new card before the card being built, or before a built card | **Refused** when the card in hand has ended: `card X is open and stands before card Y, which this run already built`. Move the new card after the built cards. |
| Add a story with subtasks | As for a new subtask. The story runs in the level its `blocked_by` edges give. When the run looks before the story has its first card, it waits and goes on within a minute after you add it. |
| Add a subtask under a `done` story | It is built. The story turns `in_progress` when the run plans, then `done` again. |
| Cancel an unstarted card that is the last of its chain | It is never built. When it is the only card of its story, cancel the story instead: a story with no card in play is refused, and the run waits. |
| Cancel an unstarted card in the middle of a chain | The plan is refused until the next card is blocked by the one before the canceled card. The run waits, then builds the next card on the card before. |
| Reorder unstarted cards | They are built in the new order, each stacked on the one before. |
| Edit the title or description of an unstarted card | Nothing happens now. The card is built from the new text. |
| Edit the title or description of the card being built | It goes on with the text it started with and ends `done`. It gets the comment `unlit: review needed, this card was edited while it was built`. (A run killed in the instant after a card ended can lose the card's comments.) |
| Cancel the card being built | It goes on and ends. The card stays `canceled`; its work stays in its story's stack and is integrated. A comment names the branch. Leave its `blocked_by` edges as they are; to drop the work, revert its commits in a later card. |
| Cancel the story of the card being built | That card ends as planned and gets a comment. No other card of the story starts, and the run does not merge the story's tip. Work another story already stands on stays, and the report warns that `<prefix>-integrate still holds its work`. For the rest it warns `the work of card X is left out: ...`. |
| Cancel a story whose cards are all built, before Integrate starts | The run plans again without it. Its tip is not merged, and the report warns for each built card. Work a card in play stands on stays, and the warning is `card X is out of the milestone (...), but <prefix>-integrate still holds its work, because card Y stands on it; ...`. |
| Set an unstarted card `done` by hand | **Refused** unless its branch exists and holds the card before it. To skip a card, cancel it. |
| Set a story `done` by hand while it has open cards | Its cards are built all the same, and the story is opened again. To skip the story, cancel it. |
| Delete a built card | The run plans again without it. Its work is left out and the report warns `the work of card X is left out: ...`; when a built card stands on it, its work stays. When an unstarted card stands after it, block that card by the one before, or the plan is refused. A built card after it that you also set back to `todo` is **refused**: its branch holds the deleted card's work. |
| Move a built card to another milestone | **Refused**: `card X, which this run built under story S, is now under another milestone`. The run waits. Move the card back, or cancel it to leave its work out. |
| Swap two built cards, or move a built card to another story | **Refused** at the next replan, by the built rules of [Changing the board of a paused run](#changing-the-board-of-a-paused-run), and by `unlit resume` with the same text. When nothing else changes, the run does not plan again and integrates the card where it was built. |
| Chain cards not started yet into another shape that reads in the same order, or move one before the card being built | When nothing else changes, the run does not plan again and finishes in the order it had. An `unlit resume` can refuse such a board, and says why. |
| Set a built card back to `todo` | While its story's lane runs, the run writes `done` again when the lane ends (warning `mark_repaired`). After that lane ended, nothing happens by itself; at the next replan the card is built again when no built or started card stands after it in its story and what it now stands on holds what its branch was cut from, else the plan is **refused**. When cards of other stories stand on its earlier build, the joined result holds both builds, and a warning `card_built_again` names them. To have only the new build, pause, cancel their stories, add their cards again as new stories blocked by this card's story, and resume. To be sure: `unlit pause`, set it, `unlit resume`. |
| Block a started story by another story | The run plans again. The story's unstarted cards wait for the new blocker: after it ended when it is open, not at all when it escalates. The story's stack does not move. |
| Edit one story while another story has an old fault (a finished card of an earlier run whose branch is gone, a `done` story with a forgotten open card) | The run plans again for your edit. The old fault is a warning `board_fault_known`, and the `done` story stays closed. A resume after a kill judges everything in full and can refuse it. |
| Add a card to a `done` story that also holds a forgotten open card | The story is opened again and both cards are built: the story gained an open card. |
| Add an open card below a subtask | **Refused**: the shape check names the card. Move it under its story. |
| Move an unstarted card to another milestone that also runs | The run it left drops it at its next replan and frees it. The run that gets it waits until the card is free; after 30 minutes it ends `escalated`. |
| Start `unlit run --card` or `--story` on a card the run plans | Refused with `ClaimedError`, also for a card the run took in a replan. |
| Add a card to the milestone while a `--card` run builds it | The milestone run waits while that run is live. When it has ended the card is `done`, and it is taken as built only if its branch holds the card before it. |
| Cancel or archive a card an earlier run finished | The run plans again without it. When a card stands after it, block that card by the one before, or the plan is refused. |
| Rename a finished card | Nothing changes: the cards after it keep stacking on its branch. Built again under the new title, it is taken on its new branch at the next replan. Before an `unlit resume`, give a card this run did not build its old title back, because its branch is looked for by its title: else the resume is refused, or, when no open card stands after it, ends `escalated` at `integrate` with `story tip ... does not exist`. |
| Change the board after one story escalated | The other stories finish what they planned and stop only before a card that is now out of play or finished, or whose story is out of play. The `unlit resume` that follows plans from the board. |
| Change anything after Integrate started | Not seen. The run ends; the next run takes the change. |
| `unlit pause` or `unlit cancel` | As at any time. While the run waits for the board, it takes up to a minute. |
| Change the board under `unlit run --story` or `unlit run --card` | The run builds what it planned. A story run reads each card's text when it starts it, and flags a card edited or canceled while it was built. |

**When the board cannot be planned, the run waits.** A refused plan does not end the run at once:

- No new card starts. The cards in hand finish.
- For each distinct refusal, the run records one `warning` `board_change_refused` and posts one comment on the
  milestone card. The comment quotes the refusal, says that the board is read again every minute and that after 30
  reads with this refusal (30 minutes) the run ends escalated, and names `unlit resume RUN_ID` for when the board
  is fixed.
- The run reads the board again every minute (`BLOCKER_POLL_SECONDS`, 60). When the board can be planned, the run
  goes on by itself.
- After 30 refused reads in a row with the same refusal (`BOARD_WAIT_POLLS`), or after 240 refused reads in all,
  whatever the refusals (`BOARD_WAIT_LIMIT`), the run ends `escalated`, with no integrate branch. Fix the board, then
  run `unlit resume RUN_ID`. A resume of the same board is refused with the same text.
- A card another live run holds (`ClaimedError`) and a story blocked by an open card outside the milestone are
  refusals too. The whole run waits, not only that story.
- `unlit pause` and `unlit cancel` work while the run waits. They take up to a minute.

**What shows.** Each notice is a `warning` event with a `code` and a `text`; `unlit watch` shows it.

| Code | Extra keys | Comment |
|---|---|---|
| `board_replan` | `added`, `removed` | none |
| `board_change_refused` | none | on the milestone card, once for each distinct refusal |
| `board_fault_known` | none | none; the text is in the report's `warnings`, once |
| `card_built_again` | none | none; the text is in the report's `warnings`, once for each card |
| `card_edited_while_running` | `fields` | on the card: `unlit: review needed, this card was edited while it was built`, with the changed fields |
| `card_canceled_while_running` | `status`, `branch` | on the card: its branch, that its work stays in its story's stack, to leave its `blocked_by` edges as they are, and to revert its commits in a later card to drop the work |

A card that was built again and edited again gets its own review comment. A card whose story was canceled while the
card was built gets a comment and no notice.

A resume also posts the comments its run queued for cards that are no longer in its plan. Each resume
tries a comment for a card deleted since once more. After three failed tries in all it is abandoned: fewer than three
resumes when a try failed before.

**What was on the board when the run started.** An edit does not stop or widen a fresh run because of something that
was on the board when the run started and that the edit did not touch. A story is **touched** when the run's first
plan did not hold it, or when its live subtasks differ from that plan's: their ids, their order, or, for a card this
run neither built nor began, whether it is finished. A touched story is judged in full, as a resume judges it. An
untouched story is judged as the start judged it: its old faults are `board_fault_known` warnings, never a refusal.
A story that was `done` at the start and is `done` now stays closed, unless it gained an open card: a new open card,
or a card this run built or began that is set back to `todo`. Some checks hold for every story, touched or not: the
shape, the outside blockers, this run's own work and the claims. A resume after a kill judges every story in full, so
it can refuse what the fresh run let pass.

**A new `blocked_by` edge onto a started story.** Its cards that have not started wait for the blocker, and its stack
does not move: its cards do not see the blocker's work, and Integrate merges both stories.

### Changing the board of a paused run

A running milestone reads its board and plans again by itself; see
[A running milestone follows its board](#a-running-milestone-follows-its-board). Pause it first for the two edits a
live run does not reliably act on: a built card set back to `todo`, and a started card that is to be built again from
another text. To do that:

1. `unlit pause RUN_ID`, and wait until `unlit status RUN_ID` shows it `stopped`. An escalated or killed run is ready
   as it is.
2. Edit the board: `unlit add`, `block`, `unblock`, `update`. Keep each story one chain
   ([The shape a run accepts](#the-shape-a-run-accepts)).
3. `unlit resume RUN_ID`. It plans from the board and from what the run already built, or refuses with exit code 3,
   having written nothing: change the board as the text says and resume again. A refusal can uncover the next one.

This holds for a milestone run only. A resume of a story run reads the board as it is, with none of the rules below,
and a resume of a card run continues its card and reads no chain.

A card is **built** when the run finished it, **started** when the run worked on it and did not finish, and
**unstarted** otherwise. The two tables below are also the rules by which a replan of a running milestone refuses a
board.

| Edit | On resume |
|---|---|
| Add a card or a story after the built and started cards | Built in its place. A card added under a `done` story is built too, and the story is opened again. |
| Put an open card before a built, started or otherwise finished card | Refused: the later branch would not hold its work. Move the new card after it. |
| Reorder unstarted cards | Built in the new order. |
| Edit the title or description of an unstarted card | Built from the new text. |
| Edit the title or description of a started card | It starts again from its first phase, on the branch it has. |
| Rename a built card | Nothing changes: it keeps its branch, and the cards after it stack on that branch. |
| Cancel an unstarted card | Never built. Block the next card by the one before it, or the resume is refused. |
| Cancel a started card | Not continued; its branch is kept and not integrated. Block the next card by the one before it. |
| Cancel a story with built cards | Its work is left out, with a warning. When it was already joined, the run stops and says how to join afresh. When a card in play stands on that work, for example in a story blocked by it, **the work stays**, and the report warns `card X is out of the milestone (...), but <prefix>-integrate still holds its work, because card Y stands on it; ...`. Only a revert in a later card drops it. |
| Cancel a built card | **Its work stays**: the card stays `canceled`, its branch stays in the stack and is integrated. Leave the `blocked_by` edges as they are. To drop the work, revert its commits in a later card. The report warns of it when a card in play stands on it. When its branch is deleted and no card in play is blocked by it, it drops out of the stack, with the warning `card X is out of its story's stack: ...`; a card built on it may still hold its work; when it was already joined, the run stops as for a canceled story. |
| Set an unstarted card `done` by hand | Refused when an open card comes after it or it is the last of its story, unless its branch exists and holds the branch of the card before it. To skip a card, cancel it. |
| Move an unstarted card to another story or milestone | Built where it now is; another milestone's run builds it, not this one. |
| Move a built card to another story or milestone | Refused. |
| Set a built card back to `todo` | Built again when no built or started card stands after it, in its story or in a story blocked by it, and what it now stands on holds what its branch was cut from; else refused. A running milestone that plans again looks only at the card's own story and warns of the others (`card_built_again`): pause it first. When the stories were already joined, for example because the joined tests were red, expect one more step after the card is built: see [the note below](#what-a-joined-result-holds-and-what-a-run-says-about-it). |

When the board missed the `done` mark of a built card, the resume writes it and warns `re-applied the mark`. A run
that ends `done` writes the mark itself before Integrate, for each card it built that the board still shows
`in_progress`, and tries once more to post those cards' comments. In a paused run, a card you set to `todo` after
the run finished it is left as you set it; a live run writes `done` again while the card's story's lane runs.

Each refusal is a `CardShapeError`. `built work:` is about cards this run built or started, `stack:` about finished
cards it did not build, `card shape:` about the chain.

| The text says | It means | Way out |
|---|---|---|
| `card X is open and stands before card Y, which this run already built` | Y's branch does not hold X's work | Set X `done` if this run built it, else move X after the built cards |
| `card X was built on B and the board now puts it after card Y` | X's branch was not cut from Y's | Put the cards before X back as they were |
| `card X and card Y ... were built side by side` | An older engine built both from one place, so no order holds both | Cancel the card the text names (its work is left out), block the rest into one chain, and add it again after the other |
| `card X, which this run built under story S, is now under story T` (or `under another milestone`) | X's work would leave S's stack | Move X back, or cancel it. Canceled away from S its work is left out, unless the text names a card that stands on it: then the work stays, and only a revert in a later card drops it |
| `card X, which this run already started on branch B, was cut from C and the board now puts it after card Y` | X would not hold Y's work | Do what the text offers: move Y after X, or put the cards back, or cancel X and add it again as a new card in the same place, which is then built on Y |
| `card X is open and stands before card Y, which this run already started on branch B` | X was built and is open again under a started card | Set X `done` to keep its work; or cancel Y and add it again, and X is built again first. When X's text changed too, X can then escalate with `SharedStaleBranchError`: set its old branch aside, as that text says |
| `card X is open and card Y of story T, which this run already built, stands on it` | X was built and is open again, and Y holds its first build, so both versions would be joined | Set X `done`, and put the change in a new card after Y. When Y is only started, you can cancel Y and add it again instead: X is built again first |
| `card X, which this run already built on branch B, is open again; its branch was cut from C and the board now puts it on D, which does not hold C` | X was built on work the board no longer puts under it. | Set X `done` again and add a new card after it for the change, or put the cards and blockers before X back. A deleted card cannot be put back by hand: added again, it is a new card. |
| `only N of M commits on B carry their Plan-Hash trailer` on a card that was built or begun before | One of two. B holds commits of another card, or of an earlier build or plan, that X does not stand on now: a card before X was built again since; or X was built by an earlier run, or begun by this or an earlier one, and is built now on another base than B was cut from; or X's text changed after it was begun. Or a commit of X itself, for example one made by hand, has no trailer. | When only X's own commits lack the trailer, add to their messages the `Plan-Hash: <hash>` line that X's other commits carry, then resume. Else cancel the card and add it again, then resume. Its work is left out, except what another story was already built on: that story keeps the older commits. |
| `card X is done, this run did not build it, and its branch B does not exist` | Nothing to stack on or integrate | Cancel X, and block the next card by the one before it |
| `branch B of done card X, which this run did not build, does not hold C` | X was finished somewhere else in the tree | Merge C into B, or cancel X |
| `card X is open and stands before card Y, which is already finished` | X would be built and not integrated | Move X after the finished cards |
| `subtasks "X" and "Y" ... can run at the same time` | The chain is broken; X may be a canceled card this run built | Block the later one by the earlier one |

#### What a joined result holds, and what a run says about it

A run compares the builds of the cards with the board twice: before it joins the stories into `<prefix>-integrate`, and
after the last merge, before the check and the final verification. It only reads git and the board, and tells. It never
changes a branch or a card for it.

- A **build** of a card is known by the card's branch, by a stale ref that keeps an earlier branch, by a merge of such a
  branch, or by the commit that added the card's plan to `docs/superpowers/plans`. A card without such a commit is known by
  the others. A commit that adds the plans of several cards tells of none of them.
- The build a card **goes by** is on the branch the run's plan names, else on the branch of the card's title, else on its
  newest branch.
- What the base branch holds already is not judged.
- A build that was written anew counts as the same build when its files, those before it and its author's date are the
  same, as when a run stamps commits you made by hand. When you rebase a stack yourself, use `git rebase --update-refs`, or move the branches of
  the cards below to their new commits: else each of them still names the old build.

**The rule.** The result should hold, for each finished card in play, the build the card goes by, and no other work of a
card.

| The result | The run |
|---|---|
| lacks the build a finished card in play goes by | ends `escalated`: `card X is finished and <prefix>-integrate does not hold its branch B, because T, the tip of its story, does not; ...`. Merge B into T in T's worktree, or cancel X, then resume. In a story the run built nothing of, it is a warning |
| lacks a card the run finished that is `canceled`, `archived` or gone now | warns `the work of card X is left out: ...` |
| would hold work of a card that is out of play, moved to another milestone or gone, or another build of a card, and joining afresh would drop it | stops before it joins, changes nothing, and gives the steps below. For a card on another milestone it stops only when a run of this milestone built it, else it warns |
| holds such work because a card in play stands on it | warns `... still holds its work, because card Y stands on it; only a later card that reverts its commits drops that work` |
| holds a build of a card that is open again | warns `card X is open again, ...` |

Two cases need no word: a canceled card that is the last of its story in the run that built it, because it stays in its
story's stack, and a new build that stands on the first one, as it does when the text of the card did not change.

**A card built again, or canceled, after the stories were joined.** `<prefix>-integrate` stays from one run to the next. When
the joined tests are red and you set a card back to `todo`, or cancel a story, that branch still holds the first build of the
card, or the work of the story. So the run builds what is to be built, and then ends `escalated` at `integrate` before it
joins anything. Nothing is lost and the branch is as it was. The text gives these steps with the names and paths filled in:

```bash
git -C REPO worktree move REPO/.claude/worktrees/<prefix>-integrate REPO/.claude/worktrees/<prefix>-integrate-old   # 1. when the folder exists
git -C REPO branch -m <prefix>-integrate <prefix>-integrate-old                                                     # 2.
unlit resume RUN_ID                                                                                                 # 3. or run the milestone again
```

The stories are then joined again from the base, and the new branch is checked afresh. What you did by hand on the old
branch, a settled conflict, a commit or an edit not committed, stays on `<prefix>-integrate-old` and in its folder; take over
what you need. When a branch or a folder `-old` exists, the text gives a free name. When step 1 fails, do not go on
to step 2: the next run would join into the old folder.

**When git does not move the worktree.** Git refuses to move a locked worktree: run `git worktree unlock` on it, then step 1
again. It refuses one with a submodule too: finish or copy what is in it, then run `git worktree remove --force` on it in
place of step 1. Then go on with step 2.

A story blocked by two or more stories starts from a merged base, `<prefix>/base-<id>`. When one of an earlier try is left
and holds a build its stories have no more, the run stops at `base` with the same steps for that branch.

**A canceled built card: a resume keeps it, a relaunch does not.** `unlit resume` of the run that built the card knows that
it built it: the card stays in its story's stack and its work stays joined. `unlit run --milestone` starts a new run, which
reads only the board: the canceled card is out of the stack, and when its work was joined the run stops as above. To keep
the work, set the card, or its canceled story, `done` again and resume; the text says so when that is all it takes.

**A built card whose branch is gone.** A run stacks the next card on that branch, or merges it as the tip of its story, so
it ends `escalated`: `cannot integrate into <prefix>-integrate: story tip B does not exist ...`, or at `worktree`
`cannot cut <branch>: B does not exist ...`. Both go on with what to do: bring the branch back, set X to `todo` to
build it again, or cancel X to go on without it, then `unlit resume`. When a card stands
after X, also block that one by the card before X instead. A resume leaves a canceled X out by itself. When
X was already joined, the run stops once more before it joins, with the steps above.

A card that is the last of its story and was renamed after it was built looks the same to a relaunch, because a new run
finds a branch by the title. The text then names the branch that holds the work: give the card the title it had then, or
set it to `todo` to build it again under its new title.

**What nobody tells you.** A milestone that is already built on another one, or on its finished work, keeps what you cancel
there afterwards. A milestone built on M does not get what M gains, or joins afresh, later: run M again before you run what
depends on it. A board run tells it only when a further milestone is to be built on that one. A story run and a card run have no integration branch, so nothing
is compared there.

**What a run can miss, or stop at without need.** Each needs a rare mix of edits.

- **A built card's branch deleted by hand.** When you then delete or move the card, or move it behind other cards and
  build it again, its earlier work can stay in the result, with no word of it. Keep the branches of built cards until
  their milestone has landed.
- **A card that an earlier run built, that you then move, set back to `todo` and delete after its second build failed.** Its
  first build can stay in the result, with no word of it.
- **A canceled last card whose work its own run kept.** The next milestone goes on with a warning. It is refused after all
  when you edit the card later or delete its branch. A card before it that you cancel after the run has ended is only
  warned of. To go on, mark the milestone `merged` once its work has landed, or follow the steps in the text.
- **The last card of a story canceled between two tries of a merged base.** The run can stop at `base` though the card's
  work may stay. Follow the steps in the text.
- **The only card of a story canceled while it is built.** The story stays open and holds the next milestone back: cancel
  the story too.
- **A canceled card imported with a time that has no time zone,** or that is no time: a board run ends with a Python error.
  Edit the card once, for example its title: that writes the time anew.

### A board run follows the board

`unlit run --board` reads the board again at each **pick**, and each pick decides what starts next.

- **When it re-reads.** At launch; right after a milestone run or an adopted wait ends; and every minute
  (`BLOCKER_POLL_SECONDS`, 60) while a milestone runs. A re-read writes nothing to the board.
- **What it takes.** A new open milestone that passes every launch check joins, and starts once its blockers are met.
  A milestone that is canceled, archived or no longer open, and was not started, drops out with its edges. A
  `blocked_by` change on a milestone not started takes effect at the next pick. When a blocker is marked `merged`, a
  dependent not started moves to the base branch. A started milestone keeps the prefix and the base it started with.
  Inside it, the cards follow the board; see
  [A running milestone follows its board](#a-running-milestone-follows-its-board).
- **One bad milestone is set aside alone.** A milestone that fails one check of its own is set aside: a misshapen
  milestone, a story held back by an open card outside the milestone, a blank or clashing prefix (its own or a
  blocker's), two blockers to stack on, a blocker that is no base, a built blocker whose branch is gone, or a claim
  held by another live run. The other milestones go on, and a
  milestone that waits on it keeps waiting. It is judged again at every pick, so a milestone you repair joins at the
  next pick. The reason is recorded once for each distinct text.
- **A re-read that raises freezes the board.** The causes are an unreadable board, a cycle between milestones and a
  failed git lookup of a blocker's integrate branch. The whole board freezes: the last good plan stays, running
  milestones go on, and nothing new starts. The reason is recorded once for each
  distinct text. The next pick that reads the board ends the freeze.
- **Adoption at a pick.** A milestone whose own run went live in another process is adopted and waited for, not
  started. When a milestone is dispatched and its own milestone run holds the claim, that is an adoption too, not an
  escalation.
- **The end.** When nothing runs, the loop re-reads once more; when nothing can start, it ends. Each milestone not
  started is `blocked`, with `blocked_by` (its unmet blockers), or with `reason` when it is set aside or the board is
  frozen.
- **Records.** The report gets `changes`: a list of `{"change", "milestone_id", "detail"}`. `change` is one of
  `joined`, `dropped`, `edges`, `base`, `set_aside`, `warning` and `frozen`; `milestone_id` is `""` for `frozen`. A milestone
  the re-read sets aside leaves the plan, so it is listed as `dropped` and also as `set_aside`; once you repair it, it
  is `joined` again. A `joined`,
  `base` or `set_aside` change also adds one comment by `unlit` on the milestone card, so `unlit show <milestone>`
  shows it: `unlit: this milestone joined the running board run.`, `unlit: the board run moved this milestone's base:
  <old> -> <new>.`, or `unlit: the board run set this milestone aside: <reason>` and, on a new line, `It is judged
  again at every pick.` A comment the board refuses is not retried; the change stays in the report.
  In the report's `milestones`, the milestones that joined come after the launch ones. The report's `levels` are the
  levels of the launch, then one level for each milestone that joined later, in the order they joined.

### Card text a run reads

A run reads a card's title and description as they are now, not as they were when an earlier attempt saved its work.

- **A plan of another card text is not reused.** After `validate_plan`, the step `mark_validated` signs the plan with
  the marker `<!-- task-pipeline: validated -->` and the line `<!-- task-pipeline: card-text <8 hex> -->`: the first
  8 hex digits of the SHA-256 of the card's title, a NUL and its description. On a fresh walk, `plan_check` keeps a
  plan of the card in `docs/superpowers/plans` of its worktree only when it holds the marker and its card-text line
  matches the card now, or it has no card-text line (a plan signed before the digest). Every other plan of the card is
  deleted: one signed for another text, a draft never validated, and one that cannot be read. So is every spec of the
  card in `docs/superpowers/specs` that no kept plan shares a name with. The deletions go into the one documents
  commit (`docs_commit`).
- **A checkpoint of another card text is dropped.** When a subtask of a story or milestone run would continue from a
  checkpoint saved for another title or description of its card, the run drops the checkpoint and the walk starts
  fresh. The run records a warning `stale_checkpoint_dropped` that names the checkpoint, the card and the fields that
  differ (`title`, `description`). `unlit resume` of a card run (`unlit run --card`) still continues the saved
  checkpoint, whatever the card says now.
- **A note card may end with no commit.** A card declares a note with one line of its description,
  `Output: note <path>`, alone on its line and matched case for case, the path without spaces and relative to the
  card's worktree. A path that starts with `/` or has a
  `..` or `.git` segment is no declaration at all, and neither are two such lines: the card is then an ordinary card.
  A dirty tree blocks first, whatever the card declares. With no commit, a card that declares a note ends `done` when
  the note exists, is not empty and is not tracked by git (the card's own new file, ignored or not): the run warns
  `note card: no commit, note at <path>`. A note git tracks blocks at `implement`, as does a missing or empty note.
  When `plan_check` deletes a stale plan or spec because the card text changed, it also deletes the card's untracked
  note, so a note an earlier attempt left cannot pass for this attempt's. A card with commits is judged as any card. The done comment of a card that declares a note names it
  on the line `note: <absolute path>`, the worktree joined with the declared path. The note stays in the card's
  worktree: the run does not commit or copy it.
- **A card edited while it is built keeps its text.** The card goes on with the title and description it started
  with and ends `done`. The run records a `warning` `card_edited_while_running` that names the changed fields, and
  posts the comment `unlit: review needed, this card was edited while it was built` on the card. A card not yet
  started is built from the text it has when it starts; see
  [A running milestone follows its board](#a-running-milestone-follows-its-board).

### The shape a run accepts

A **milestone** is a root card (a card with no parent), its **stories** are its children, and a story's **subtasks**
are the story's children. A milestone, story or board run drives subtasks only, story by story, one stack of branches
per story. Before it starts, a run checks that the board has that shape, and refuses it otherwise. The checks only
refuse: a board of the right shape plans exactly as it would without them. A **card** run (`unlit run --card`) also
drives a subtask only, and judges only the card's own level, read from its parent links: not the chain, not any
status, not the card's children.

The rules use these words: a card is **out of play** when it is `canceled` or `archived`, **finished** when it is
`done` or `merged`, and **open** otherwise. A **live** subtask is one that is not out of play. An out-of-play story is
never judged, and nothing under it is; from the subtasks down, an out-of-play card hides itself and everything under
it.

**The chain rule.** A story's live subtasks form one chain of `blocked_by` edges: taken in the order a run takes them,
every subtask after the first is blocked by the one just before it.

- An extra edge is fine: the third subtask may be blocked by the first and the second.
- Finished subtasks are part of the chain: a `done` first subtask must still block the second.
- Only a live sibling is a link. A blocker in another story or milestone, or a canceled or archived sibling, does not
  count as a link, so canceling the middle subtask of a chain leaves the next one unchained until it is blocked by the
  one before the canceled card.
- The rule is checked only for a story that is open and has at least one open live subtask: a finished story, or one
  whose live subtasks are all finished, is not checked.
- A cycle among a story's subtasks is refused for itself, as before (`CensusOrderError`).

The problem names the two subtasks that would run at the same time, the earlier first: `subtasks "<title before>"
(<id before>) and "<title>" (<id>) of story "<story title>" (<story id>) can run at the same time; block one of them by the other so the story is one chain`.

**The depth rule.** Work sits exactly at milestone → story → subtask. It has two problems:

- An open story with no live subtask: `story "<title>" (<id>) has no subtask`. A finished story with no subtask is
  not a problem.
- An open card anywhere below a live subtask: `card "<title>" (<id>) sits under subtask "<parent title>" (<parent
  id>)`, naming the card's own parent, even when that parent is itself below a subtask. It is a problem whatever the
  status of the story and the subtask above it. A finished card down there is not reported, but the open cards under
  it are; a canceled or archived card hides everything under it.

The milestone card's own status is not judged: a milestone or story run, fresh or resumed, still judges the stories
of a `canceled` or `archived` milestone, while a board run skips such a milestone. A milestone with no story is not a
problem of these rules.

**Which runs check them.**

| Run | What is judged |
|---|---|
| `unlit run --milestone`, a dry run and a `--detach` run included | every story of the milestone |
| `unlit run --story`, a dry run and a `--detach` run included | that story only; its sibling stories are not judged |
| `unlit run --board`, a dry run and a `--detach` run included | every open milestone, in the order the board would run them; the first misshapen one is the refusal, and the run is refused whole |
| `unlit resume` of a milestone run | every story of the milestone, read with what the run already built: a canceled card the run built still is a link. More is checked than on a fresh run; see [Changing the board of a paused run](#changing-the-board-of-a-paused-run) |
| `unlit resume` of a story run | as a fresh `--story` run: a board reshaped while the run was stopped is refused until it is put right |
| `unlit run --card`, a `--detach` run included | the card's level only: it must be a subtask (its parent's parent is a root card); a story (its parent is a root card) or a card below a subtask is refused with `CardShapeError`. The story's chain and its siblings are not judged |
| `unlit resume` of a card run | not judged |

A card run's refusal is one of two texts, each on one line:

```
card shape: card "<title>" (<id>) is a story of milestone "<parent title>" (<parent id>), not a subtask — `run --card` drives a subtask of a story; run it with `unlit run --story`, or give the card a story for a parent
card shape: card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>) — `run --card` drives a subtask of a story; move the card under a story and run again
```

In the second, the parent named is the card's own parent, and the word stays `subtask` at any depth.

A `--card` dry run is refused for its own reason (`a dry run previews a milestone, a story or the board and does not
apply to a card`). A refusal, a card run's included, comes before anything is claimed, written or started: no run is
recorded, no branch or worktree is made, no harness starts. For a milestone, story or board run, an earlier refusal
(a cycle, a missing milestone or story) still wins. A card run refuses in this order: an unknown card (`BoardError`),
a card with no parent (`ParentlessCardError`, never `CardShapeError`), a `merged`, `canceled` or `archived` card
(`ClosedCardError`), an unknown parent or parent's parent (`BoardError`), then the two shape texts above, then a
live claim on the card (`ClaimedError`) and a task branch that does not fit its base (`CardBranchError`).

**The refusal.** A milestone, story or board run's refusal is one message holding every problem of the milestone:
story by story in the board's order, each story's depth problems before its chain problems:

```
card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again
```

A milestone "Contract milestone" whose one story, "Contract story", holds four subtasks with no edge between them:

```bash
unlit run --milestone "Contract milestone" --branch-prefix m1 --dry-run
```

prints one line on stdout and exits 3:

```
{"error":{"message":"card shape: milestone \"Contract milestone\" (<milestone-id>) has 3 problem(s) \u2014 subtasks \"First subtask\" (<first-id>) and \"Second subtask\" (<second-id>) of story \"Contract story\" (<story-id>) can run at the same time; block one of them by the other so the story is one chain; subtasks \"Second subtask\" (<second-id>) and \"Third subtask\" (<third-id>) of story \"Contract story\" (<story-id>) can run at the same time; block one of them by the other so the story is one chain; subtasks \"Third subtask\" (<third-id>) and \"Fourth subtask\" (<fourth-id>) of story \"Contract story\" (<story-id>) can run at the same time; block one of them by the other so the story is one chain \u2014 a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again","type":"CardShapeError"},"ok":false}
```

A run command prints compact JSON with sorted keys, written ASCII-only, so each `—` of the message reads `\u2014`.
`--pretty` indents the same JSON; a run's refusal has no `Error (type): message` text form. A run command exits 3 when
it refuses, where a board command exits 1.

**Putting the board right.**

```bash
unlit block <subtask-id> --by <before-id>                           # chain a subtask to the one before it
unlit update <card-id> --parent <story-id>                          # move a card to the right story
unlit add --title T --parent <story-id>                             # give a story a subtask
unlit run --milestone "<M>" --branch-prefix <p> --dry-run           # see the plan once the board is right
```

- *can run at the same time*: `unlit block` the later subtask by the earlier one; the order a run takes is the order
  the edges give. After canceling a subtask in the middle of a chain, block the next one by the one before the
  canceled card. Until then, a running milestone waits for the fix: no new card starts.
- To insert a subtask in the middle of a chain: add it with
  `unlit add --title <title> --parent <story> --blocked-by <card before>`, then run
  `unlit block <card after> --by <new card>`, and only then `unlit check` (between the two steps the story is a fork
  and the check refuses it). Between the two steps, a running milestone waits for the fix too: no new card starts.
- *has no subtask*: add a subtask under the story; or, when the "story" is really a subtask put under the milestone,
  move it under its story with `unlit update <card-id> --parent <story-id>` and chain it there; or cancel it.
- *sits under subtask*, from any run, `run --card` included: move the card up to its story with `unlit update
  <card-id> --parent <story-id>`, then chain it where it belongs; or cancel it.
- *is a story of milestone*, from `run --card`: run it with `unlit run --story`, or move it under a story with
  `unlit update <card-id> --parent <story-id>`.

Then `--dry-run` shows the plan (exit 0) or the next refusal. The board itself never refuses these shapes: `add`,
`block` and `update` accept them; a run, or `unlit check`, does.

### Checking a board

```bash
unlit check [MILESTONE] [--repo-dir PATH] [--pretty]
```

Check that the board has the shape a run accepts, and plan nothing.

- `MILESTONE`: a milestone card's id, its exact title, or a piece of its title that names one root only, resolved as
  `run --milestone` resolves it. A named milestone is judged whatever its own status.
- Omitted: every open milestone, in the order a board run takes them. A milestone is open when its root card is not
  `done`, `merged`, `canceled` or `archived` and some in-play card under it is not finished; a milestone with no story,
  or whose work is all finished, is skipped.
- `--repo-dir` (default `.`): the repository whose board is checked. `--pretty` indents the JSON.

**What it judges.** Each milestone in the order and with the texts of `run --milestone <it> --dry-run`: a cycle among
the stories or among a story's subtasks (`CensusOrderError`), a cycle among the stories' blockers
(`DependencyCycleError`), then the chain rule and the depth rule (`CardShapeError`). With no name, a cycle among the
open milestones' blockers (`DependencyCycleError`) is refused before any milestone is judged. A cycle is refused at
once and wins over every shape problem, even one in a milestone judged before it. Shape problems are collected over
every judged milestone, where a board dry run stops at the first: one milestone's whole message per line, in judged
order (a `\n` in the JSON between them), so one milestone gives exactly its dry run's message.

**What it does not judge.** A branch prefix, a base branch, a claim, a milestone with two blockers to stack on
(`MilestoneBlockersError`), a story's open blocker: a run or its dry run judges those.

**Other refusals.** A repository that cannot be located (the store's kind, such as `RepoDirError`), a board that
cannot be read (`BoardError`), and a `MILESTONE` that names no root or several (`MilestoneNotFoundError`).

**It writes nothing.** It reads the board once, and records no run, takes no claim or lease, makes no branch or
worktree and reads no git.

With the four subtasks of "Contract milestone" above chained,

```bash
unlit check "Contract milestone"
```

prints one line and exits 0:

```
{"data":{"milestones":[{"milestone_id":"<milestone-id>","title":"Contract milestone"}]},"ok":true}
```

With no milestone open, `unlit check` prints `{"data":{"milestones":[]},"ok":true}` and exits 0. With the subtasks
unchained, `unlit check "Contract milestone"` prints exactly the line the dry run above prints, and exits 3: a check's
refusal is the milestone dry run's.

The output is compact JSON with sorted keys, written ASCII-only (each `—` of a message reads `\u2014`); `--pretty`
indents it, and there is no `Error (type): message` text form. It exits 0 when the board passes, 3 when it is refused,
and 2 for a usage error.

To fix a refusal, put the board right as "Putting the board right" shows (`unlit block <id> --by <before>`, `unlit
update <card-id> --parent <story-id>`, `unlit add --title T --parent <story-id>`), then run `unlit check` again until
it exits 0.

### The checker loop

A repository whose `unlit.toml` names `check.commands` (see [A checker](#a-checker)) has each subtask checked, and its
findings fixed, before the suite verifies it. A repository with no `check.commands` runs exactly as before: the
fourteen phases of `task`, no new record and no new event.

**What a checker is.** A command of `check.commands`, split into words like a `verify` command (no shell), run in the
subtask's worktree with `UNLIT_RUN_ID` and `UNLIT_CARD_ID` set, under the same time limit as a `verify` command
(3600 seconds). Several commands run in order, all of them even after one reports findings; the first broken one stops
the step.

**The findings document.** A checker prints one JSON object on stdout with a `findings` list. Each entry is an object
with a non-blank `message`, and optionally `file` (relative to the folder the command ran in), `line` (an integer of 1
or more), `rule`, `fix` and `hint` (strings). `null` means absent; every other key is ignored. One finding:

```text
{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}
```

and a clean check:

```text
{"findings": []}
```

What an exit code and an output mean:

| Exit | Stdout | Meaning |
|---|---|---|
| 0 | a document with no finding | clean |
| any | a document with at least one finding | findings, also on exit 0 |
| not 0 | a document with no finding | broken |
| any | not a findings document | broken |
| cannot start | | broken |

A broken checker is reported with one of these messages:

```text
<command> exited <code> but reported no finding
<command> printed no findings document (one JSON object with a "findings" list): <reason>
could not run <command>: <error>
```

A command killed at its time limit is read by the same rows. A broken checker is never sent to the fixer: the phase
escalates.

Two rules for a checker's author:

- Print the document also when there is nothing to report. A checker that prints nothing is broken, not clean.
- Write nothing into the tree that the repository does not ignore. The fixer's commit gate reads
  `git status --porcelain --untracked-files=all`, and any line there escalates the subtask.

**What a run does at a subtask.** With a checker, `task` gains `check`, `fix` and `recheck`
between `review` and `verify`:

- `check` clean: `fix` and `recheck` are skipped, and `verify` runs.
- `check` with findings: `fix` runs the `fixer` role with the findings, the checker commands, the protected paths and
  the suite; then `recheck` runs the checkers again.
- `recheck` clean, with nothing uncommitted in the worktree: `verify` runs, so every fix is followed by the whole
  suite.
- `recheck` with findings, or over work no commit holds: back to `fix`, with the new findings, or the uncommitted
  paths, as feedback.

The fixer runs at most `check.max_fixes` times for one subtask; then the subtask escalates at `recheck`. With
`max_fixes = 1` there is no second fix. A resume keeps the loop count and the cap the run recorded. To put an
escalation at `recheck` right by hand, fix what the check reports in the worktree and commit it, then
`unlit resume`: the resumed `recheck` refuses a fix left uncommitted, so the branch holds what was checked. A resume
at `recheck` does not compare the protected paths: that rule holds the fixer, and no fixer runs there.

**The brief.** The findings reach the fixer, and a person, as a brief:

```text
3 finding(s) from the check:
- a.py:3: unused import [F401]
- b.py: too long
- no docstring Fix: add one
All of them: <attempt folder>/findings.json
```

It shows at most 20 findings, then a line:

```text
... and <n> more.
```

**The protected paths.** `check` records a fingerprint of the protected paths before any fix: for each path, what the
working tree holds there (a file's hash, or a link's target, never followed) and what the branch's last commit holds
there. After each `fix` two gates run; either failure escalates the subtask at `fix` at once, and nothing after it
runs:

```text
the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.
the fix is not committed, so the branch would not hold it: M a.py
git status cannot see unlit.toml (skip-worktree), so the branch may not hold what the tree does
```

So an edit, a file replaced by a link, a committed change the working file no longer shows, and a change hidden from
`git status` by the index (`skip-worktree`, `assume-unchanged`) or behind a `git replace` ref each escalate.

`unlit resume` compares against the same first fingerprint: it runs `fix` again, and escalates again while a protected
path still differs or the fix is still not committed. A person who wants the change kept starts a new run instead.

**A new run takes a new fingerprint.** A fresh `unlit run --card` or `unlit run --milestone` after an escalation at
`fix` is a new run: it reads no checkpoint of the run before it, so its `check` fingerprints the branch as it stands,
the fixer's change included. Put the protected paths back (or decide to keep the change) before you start one; only
`unlit resume` holds the run to its first fingerprint.

**Where the findings are when a run escalates.** An escalation's detail is in the run's report, in the `escalated`
event and in the card's outcome comment. When the cap is reached (escalated at `recheck`) with findings left, the detail
holds the brief; with a clean report over work no commit holds, it holds the commit gate's message instead. The brief:

```text
phase 'recheck' gate 'no_findings_gate' failed: blocked=check, detail=1 finding(s) from the check:
- <message>
All of them: <run folder>/<card>/recheck.2/findings.json
```

An escalation at `fix` carries its gate's message instead, not the findings; they are in the `findings.json` of the
last `check` or `recheck` attempt folder. Every `check` and `recheck` attempt writes all its findings to
`findings.json` in its attempt folder (`[]` when clean; nothing for a broken checker):

```text
<data dir>/runs/<run id>/<card id>/<phase>.<n>/findings.json
```

**After Integrate.** A milestone run, after merging the last story tip and before the final verification, checks the
integrated branch once. That first check has no attempt folder (so no `findings.json` and no `All of them` line) and
no `UNLIT_RUN_ID` or `UNLIT_CARD_ID`.

- Clean: nothing is recorded, and the final verification runs.
- Broken: the run escalates with

  ```text
  the check of the integrated branch could not run in <worktree>: <message>
  ```

- Findings: a subtask `check` under the story `integrate` walks `fix`, then `recheck`, under the same cap; its
  `recheck` writes `findings.json`. When it ends done, the final verification runs. Otherwise the run escalates with

  ```text
  the fixer did not clear the check of <branch>: phase '<phase>' ended <status> (<detail>). The branch and worktree are left as they are in <worktree>; a human must fix what the check reports there and commit the fix, then resume the run.
  ```

- Uncommitted work in the integrated branch's worktree, or a file the index hides from `git status`, makes that first
  check broken, so the run escalates before any checker runs:

  ```text
  the check of the integrated branch could not run in <worktree>: the worktree holds work no commit holds, so the check would not judge what the branch holds: ?? checked-ok
  ```

`unlit resume` of a milestone run whose repair walk began continues that walk from its last saved turn, with the first
check's findings and fingerprint, instead of checking again: a fixer's change to a protected path, and a fix left
uncommitted by the fixer or a person, escalate again until a person puts it right, and commits it, in the worktree. A
repair walk that ended done is not continued; the resume checks the branch afresh.

While Integrate runs (the merges, the check, the fixer and the final verification), `unlit pause` and `unlit cancel` are
refused, as they are for the resolver:

```text
run <id> is finishing and no longer accepts pause or cancel; `unlit status <id>` shows how it ends
```

Stopping the process (Ctrl-C) still kills the fixer's agent; `unlit resume` then continues the repair walk.

A story run or a card run has no Integrate, so no second check; the walks of the `integrate` resolver are not checked.

## Resources

Every run of every project of yours shares two limits on this machine:

- `agent` slots: one per agent attempt;
- `gate` slots: one per verification suite (the suite steps, and the verification of a merged base and of the
  integrated branch).

`run.max_concurrent` still bounds the stories of one run.

**Only new starts are withheld.** A running step is never killed, paused or slowed. A step that waits for a slot shows
in `unlit status` as its phase `started`, with the detail
`waiting for a <class> slot: <n> running, limit <limit> (<reason>)`. It asks again every 5 seconds. A step that was
refused keeps its place. A step refused later does not start before it, whatever its project or run, unless the
earlier step does not take its turn (see "**The line.**"). The reason `line` means: this step could start, and an
earlier step is ahead. `unlit pause` or
`unlit cancel` ends the wait, and the step runs on resume. The verification of a merged base or of the integrated
branch also asks again every 5 seconds, but shows no detail in `unlit status` while it waits for its `gate` slot.

**The limit.** In `adaptive` mode (the default) the limit of a class starts at 1. It rises by 1 after 4 calm samples in
a row in which the class was full (about a minute: a sample is taken at most every 15 seconds). Once the class was cut,
a rise needs 12 such samples (about three minutes) and never comes within 20 samples of the cut. Memory pressure, low
memory and swapping halve (of what ran) the limit of both classes; IO pressure, CPU pressure and a high load halve the
`gate` limit only. The limit never passes the class's ceiling. In `fixed` mode the limit is the ceiling.

**The line.** Each class has one line for the whole machine. A step takes a place in it at its first refusal and
names the same place at every later ask. The place is per step, not per run. Each attempt of an agent step is a new
wait with a new place; so is a step that was paused and resumed. A wait gives its place up when it ends, however it
ends.

The line never lets a step start that the limit, the memory check or the project ceiling would refuse. The reasons
are checked in the order `limit`, `memory`, `project ceiling`, `line`, and the first that holds is the answer.

A killed run loses its places at once: they are not counted from the next ask on. A frozen run is not killed, and its
places still count. So a step that does not take its turn (a frozen run, a run at its own project ceiling, a run with
a lower limit) is passed. A step behind it is refused for the line at most two asks in a row for each place ahead,
and twelve at most. With asks 5 seconds apart, that is about 10 seconds per place ahead, a minute at most; the bound
is in asks, not in time. With six or more such places ahead, the steps behind them no longer keep their order among
themselves. The count starts again whenever a place ahead leaves the line, and after any refusal for a
reason other than `line`.

A profile ceiling (`agents_max`, `gates_max`) works the same way. A step held at its run's ceiling keeps its place, so
steps of other runs and projects yield to it: up to two asks per capped place before each start, twelve at most, even
when slots are free.

When the line cannot be used, the order is lost and nothing else. The claim is decided as if there were no line, and
the waiting text ends in `; line fault: <error>`:

```text
waiting for a gate slot: 1 running, limit 1 (limit; line fault: [Errno 28] No space left on device: '...')
```

**After an upgrade.** A run started on an older build keeps the old rule until its process ends. Let it end, or
`unlit pause` and `unlit resume` it. No data is migrated. The limits hold across builds. But while old runs wait
beside a frozen or capped first in line, new waiters can stay behind until the old runs end. The way out is to end
the stuck run, or to pause and resume the old ones.

**The machine file.** `config.toml` in `$XDG_CONFIG_HOME/unlit/`, else in `~/.config/unlit/`. With no file, the
defaults apply.

```toml
version = 1

[resources]
mode = "adaptive"      # or "fixed"
agents_max = "auto"    # an integer from 1 to 64, or "auto"
gates_max = "auto"     # an integer from 1 to 64, or "auto"
gate_nice = 10         # 0 to 19: the niceness the commands of suite steps run at
```

Every key of `[resources]` is optional; the values above are the defaults. Any other key is refused. A file that breaks
a rule makes the first step fail, naming the file and the key, and the run escalates.

**What `auto` gives.** `RAM GiB` is the machine's memory in whole GiB.

- Agents: `min(cores // 2, RAM GiB // 2)`, at least 1, at most 8.
- Gates: `min(cores // 4, RAM GiB // G)`, at least 1, at most 4, where `G` is 6 when the temp folder is on tmpfs and 4
  otherwise; at most 2 when a disk spins.

An explicit number is used as it is, above the `auto` caps too.

| Machine | `auto` agents | `auto` gates |
|---|---|---|
| 16 cores, 32 GiB, temp folder on tmpfs | 8 | 4 |
| 8 cores, 16 GiB, temp folder on disk | 4 | 2 |

**The profile's keys.** A repository's `unlit.toml` can set `[resources]` too:

- `agents_max`, `gates_max`: 1 to 64, the most slots of that class one run of this repository holds at once;
- `gate_nice`: 0 to 19; it replaces the machine's value.

The profile can only lower the limits, never raise the machine's. It is read live, so a resume uses what the file says
then.

**Off.** `UNLIT_RESOURCES=off` in the environment turns the governor off for that process: every step starts, no slot
is taken and nothing is sampled.

**The event.** Each change of a limit is a `governor_limit` event on the run of the step that met it, with `class`,
`old`, `new`, `reason` and `inputs` (the sample and the counts it was judged on; shortened here). `unlit watch`
carries it:

```json
{"class": "gate", "old": 4, "new": 2, "reason": "memory pressure", "inputs": {"seq": 811, "mem_some10": 14.2, "running": {"agent": 3, "gate": 4}}}
```

**`unlit status`.** For a live run the envelope gains the key `resources`: `mode`, `state` (`live`, `stale`, `empty`,
`damaged` or `fixed`), `sampled_at`, `limits`, `running`, `ceilings`, `costs`, `gate_nice`, `pressure` and `facts`.
With the governor off it is `{"mode": "off"}`; when the view cannot be built it is `{"error": "<kind>: <message>"}`.
The key is absent for a run that is not live. `unlit status` takes no slot and writes no sample.

**Costs.** Each agent attempt and each suite records a `step_cost` event; the governor keeps memory free for one more
step at the measured cost. The cost of a class is the larger of the 90th percentile of its newest 50 steps and the 95th
of its newest 500, so it rises at once and falls slowly.

**Nice.** A command of a suite step runs under `nice -n <gate_nice>` when `nice` is on the `PATH`. The verification of
a merged base or of the integrated branch runs at the priority of `unlit` itself, whatever `gate_nice` says.
