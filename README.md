# unlit

A dark software factory: a board and a run engine in one tool.
Command line: `unlit` (alias `un`).

You write the work as cards on a local board. `unlit` then drives Claude Code agents through them, each story in its
own git worktree: explore, spec, plan, implement, review, and your own verification commands. A milestone run ends
with its stories merged into one `<prefix>-integrate` branch for you to read and merge.

Status: 0.1.0, early. The board and the run engine work; commands and formats may still change between releases.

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

## Runs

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
unlit resume RUN_ID                                  # continue a stopped, escalated or killed run
unlit cancel RUN_ID                                  # stop a running run for good
unlit reset RUN_ID                                   # close a run nobody is driving
```

- A run uses the `verify.commands` of `unlit.toml`, or each `--verify "<command>"` given. With neither it needs
  `--allow-no-verification`.
- `--detach` runs in the background. `--max-limit-wait HOURS` waits out a usage limit instead of escalating.
- A run **escalates** when it needs you: read `unlit status` and `unlit logs`, fix the cause, then `unlit resume`.
- Runs are recorded in `runs.db` in the data directory; `unlit backup` copies it safely while runs are live.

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

The problem reads `subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>"
(<id before>), the subtask before it`.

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
| `unlit resume` of a milestone or story run | as a fresh run of the same kind: a board reshaped while the run was stopped is refused until it is put right |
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
{"error":{"message":"card shape: milestone \"Contract milestone\" (<milestone-id>) has 3 problem(s) \u2014 subtask \"Second subtask\" (<second-id>) of story \"Contract story\" (<story-id>) is not blocked by \"First subtask\" (<first-id>), the subtask before it; subtask \"Third subtask\" (<third-id>) of story \"Contract story\" (<story-id>) is not blocked by \"Second subtask\" (<second-id>), the subtask before it; subtask \"Fourth subtask\" (<fourth-id>) of story \"Contract story\" (<story-id>) is not blocked by \"Third subtask\" (<third-id>), the subtask before it \u2014 a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again","type":"CardShapeError"},"ok":false}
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

- *is not blocked by ..., the subtask before it*: `unlit block` the subtask by the one before it; the order a run takes
  is the order the edges give. After canceling a subtask in the middle of a chain, block the next one by the one before
  the canceled card.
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
