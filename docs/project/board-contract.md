# The board contract

## 1. What this is for

The contract is six operations plus one write lock that the engine takes on the board itself (section 5). Today it asks by running the `brd` command-line program. In `unlit` it will call the board in-process through an interface.
This page says exactly what the engine asks of the board today: those six operations and that lock. Phase 02 ports the board. Phase 03 builds the engine against the interface, and its tests run the real board behind it (section 6).
The interface is roadmap item 3.7; this page is its source.

The engine never writes run state to the board. The board only receives status changes and comments.

## 2. The records

Unknown extra fields in what the board returns are ignored, so the board may add fields without breaking the engine.
`status` is a string of the board's vocabulary: the six stored statuses `todo`, `in_progress`, `done`, `merged`, `canceled`, `archived`, and `blocked`, which is derived from unfinished blockers or a blocked parent and never stored.
A card whose stored status is not `todo` keeps that status.

**Card** (returned by `show` and `set_status`)

| Field | Type | May be absent |
|---|---|---|
| `id` | string, not empty | no |
| `title` | string | no |
| `status` | string, not empty | no |
| `parent_id` | string | yes (`None`: the card is a root) |
| `description` | string | yes (`None`) |
| `blocked_by` | list of card ids this card waits on | defaults to an empty list |
| `created_at` | string, an ISO timestamp kept as the board printed it | yes (`None`) |

A story's subtasks form one chain through `blocked_by`. To insert a subtask in the middle of a chain: add it with `unlit add --title <title> --parent <story> --blocked-by <card before>`, then run `unlit block <card after> --by <new card>`, and only then `unlit check` (between the two steps the story is a fork and the check refuses it).

**Tree node** (returned by `tree` and `roots`): the same fields as a card, except `parent_id`, plus `children`.
A node has no `parent_id`; its place under `children` carries the depth (milestone, story, subtask).

| Field | Type | May be absent |
|---|---|---|
| `children` | list of tree nodes | defaults to an empty list |

**Comment** (returned by `comment_list`)

| Field | Type | May be absent |
|---|---|---|
| `id` | string | no |
| `body` | string | no |
| `author` | string | no |

A comment has no timestamp here. Any other field the board holds on a comment is dropped.

## 3. The six operations

Today every call also takes an optional `repo_dir`, the directory whose board is meant. It selects the board; it is not part of what an operation asks.
Every failure listed below is a `BoardError` (section 4).

| Operation | Takes | Returns | Fails when |
|---|---|---|---|
| `show` | `card_id` | the card | the board reports a failure (for example an unknown card), or its answer is not a valid card |
| `tree` | `card_id` | one tree node: that card with its descendants | as `show`; or the board answers with anything other than exactly one root |
| `roots` | nothing | a list of tree nodes, one per top-level card, descendants nested under `children`; an empty board gives an empty list | the board reports a failure, or its answer is not a list of valid nodes |
| `set_status` | `card_id`, `status` | the card, as it is after the write | the board reports a failure (for example an unknown card), or its answer is not a valid card |
| `comment_add` | `card_id`, `body`, `author` (default `"unlit"`) | the new comment's id, a string | the board reports a failure (an unknown card, an empty body), or it returns no string id |
| `comment_list` | `card_id` | a list of comments, oldest first, every author included; no comments gives an empty list | the board reports a failure (an unknown card), or an item lacks a string `id`, `body` or `author` |

Further facts:

- For failures the board reports, its own message is passed on unchanged. The engine adds no wording and no "not found" rule of its own.
- Ordering and depth of `tree` and `roots` come from the board; the engine does not sort or re-parent.
- `set_status` is safe to repeat: the board stores the value it is given, so the same transition twice succeeds twice. The engine relies on this because a resumed run repeats whole phases.
- `set_status` stores only one of the six stored statuses, matched exactly: the board refuses any other value (`InvalidStatusError`) and refuses `blocked`, which it derives.
- `comment_add` is not safe to repeat: nothing is deduplicated, so a second call adds a second comment. The caller that drives it (the outbox flush) owns that.
- `show` does not cache. The engine caches the card at run start.
- An empty body and a body that is only whitespace are both refused by the board (`EmptyCommentError`).
- The board is called in-process, so the failures of a command-line board (no program, no output, text that is not JSON, a malformed envelope) do not arise.

## 4. The one error

Every failure surfaces as `BoardError`. It carries two fields, `message` and `error_type`; `argv` and `exit_code` are dropped (see [engine-deviations.md](engine-deviations.md)).

| Field | Meaning | Only for a command-line board? |
|---|---|---|
| `message` | the board's own message, or a message the engine wrote when the board's answer was malformed | no |
| `argv` | the command line that was run, as a list | yes; dropped |
| `exit_code` | the program's exit code; absent when the program could not be started | yes; dropped |
| `error_type` | the board's error kind; absent for failures the engine detected itself. Only a board that reports typed errors fills it | no |

The values the board gives:

| Failure | `error_type` |
|---|---|
| unknown card on `show`, `tree`, `set_status` | `CardNotFoundError` |
| unknown card on `comment_add`, `comment_list` | `EntityNotFoundError` |
| `set_status` to `blocked` | `InvalidStatusError` |
| `comment_add` with a blank body | `EmptyCommentError` |
| a directory no project owns, on any operation (the board only) | `ProjectNotFoundError` |
| `set_status` to a status outside the six stored statuses | `InvalidStatusError` |

`argv` and `exit_code` only make sense for a command-line board, and are dropped.
A caller that runs a `best_effort` phase records the error and carries on; tolerance is the engine's policy, not the board's.
A failure to take the write lock (section 5) is a `BoardLockError`, not a `BoardError`.

## 5. Writes are serialized

The engine calls `write_lock(repo_dir)` on the board itself, outside the six operations: the rollup does, and so does the outbox flush that posts comments. It is part of the contract.
The lock is keyed by the resolved `repo_dir`, or by the resolved working directory when `repo_dir` is `None`. It is reentrant. It returns a lock the caller holds with `with`.

`set_status` runs under that lock, one per project. The lock works across threads and across engine processes on the same project.
A rollup (walking up a card's ancestors and changing statuses on the way) holds the same lock around its whole read-modify-write walk, so the walk is one step. The lock is reentrant: the rollup's inner `set_status` calls do not wait on themselves.
Reads (`show`, `tree`, `roots`) take no lock. `comment_add` and `comment_list` take none inside the board either; the outbox flush that posts comments takes the same project lock around each comment it posts.
If the lock cannot be taken (the wait ran out, or the lock was refused), a `BoardLockError` is raised on entry, holding nothing: its `kind` is `LockTimeoutError` for a timeout, its message the lock's own, and it is never a `BoardError`.

## 6. The board in the engine's tests

No fake stands in for the board: the engine's tests run the real board, through `BoardModuleBoard` over the board module's controller and `harness`'s project lock, on a database in the test's sandbox folder, wired by `bootstrap/` ([testing.md](testing.md), section 6).
`tests/acceptance/test_workflow_board.py` proves sections 2 to 5 on it ([engine-test-map/test_board.md](engine-test-map/test_board.md), [engine-test-map/test_fake_board.md](engine-test-map/test_fake_board.md)).

## 7. The `Plan-Key` trailer

A card's `description` is free text to the board. `unlit plan apply` ends the description of each card it creates
with the line `Plan-Key: <slug>/<key>`, after a blank line ([README, Planning a milestone](../../README.md#planning-a-milestone)).
That line is a convention of `unlit plan apply`, not a board field: the board stores it as part of the text, and this
contract has no key field.
The apply reads the last line of a description that is exactly `Plan-Key: <value>`, the value holding no whitespace;
a card with no such line is not one of its cards. When two cards carry the same key, it keeps the first in the
board's tree order, a card before the cards below it. The `<slug>` names one milestone for good: it is unique on the board and never
reused for another milestone.

## 8. The note line

A card's `description` is free text to the board. The line `Output: note <path>` in it is a convention of the run
engine, not a board field: the board stores it as part of the text, and this contract has no note field
([README, Card text a run reads](../../README.md#card-text-a-run-reads)).
The engine reads it with `note_path`: a description line (`str.splitlines`) that, stripped, is in full the
case-sensitive `Output: note`, one or more spaces, and a path of one or more characters that are not whitespace.
Exactly one such line names the note; none, or several, name no note. A path that starts with `/`, or has a
`/`-separated segment that is exactly `..` or `.git`, names no note either: the card is then an ordinary card. The path is
relative to the card's worktree.

## 9. The `unlit` comments on a milestone card

A board run (`unlit run --board`) writes one comment on a milestone's card for each `joined`, `base` and `set_aside`
change it records ([README, A board run follows the board](../../README.md#a-board-run-follows-the-board)), in the
order it records them and before it starts any milestone of that pick. It adds each one through `comment_add`, author
`unlit`. A comment is never retried: a `BoardError` from `comment_add` is dropped and the change stays recorded,
because `comment_add` is not safe to repeat (section 3). The bodies, verbatim from `board_change_comment`:

| change | body |
|---|---|
| `joined` | `unlit: this milestone joined the running board run.` |
| `base` | `unlit: the board run moved this milestone's base: <old> -> <new>.` |
| `set_aside` | `unlit: the board run set this milestone aside: <reason>`, a new line, then `It is judged again at every pick.` |

A body is at most `comments.CAP` (1500) characters. When it would be longer, only the detail (`<old> -> <new>` or
`<reason>`) is cut: its head is kept and followed by `comments.ELLIPSIS` (`…`), so that the body is exactly `CAP`
characters. No other change (`dropped`, `edges`, `frozen`) gets a comment.
