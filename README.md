# unlit

A dark software factory: a board and a run engine in one tool.
Command line: `unlit` (alias `un`).

Status: phase 02, the board; the run engine is not built yet.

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

## Board

unlit keeps a local board for each project: cards (units of work), issues (bugs, questions, findings), comments,
and the project's Markdown documents. Run it as `uv run unlit` from a clone, or, from another directory, as
`uv run --project <clone> unlit`; the examples write `unlit`.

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
unlit import board.json                           # restore it (it asks before replacing a board that has cards)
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
unlit import board.json           # add --yes to replace projects that already have cards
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
