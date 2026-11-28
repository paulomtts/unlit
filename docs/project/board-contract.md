# The board contract

## 1. What this is for

The run engine asks the board for six things, and nothing else. Today it asks by running the `brd` command-line program. In `unlit` it will call the board in-process through an interface.
This page says exactly what the engine asks of the board today. Phase 02 ports the board. Phase 03 builds the engine against an in-memory fake of the interface.
The interface and the fake are roadmap item 3.7; this page is their source.

The engine never writes run state to the board. The board only receives status changes and comments.

## 2. The records

Unknown extra fields in what the board returns are ignored, so the board may add fields without breaking the engine.
`status` is a free string in the board's own vocabulary: `todo`, `in_progress`, `done`, `blocked`. `blocked` is derived from unfinished blockers or a blocked parent; it is never stored.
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
| `comment_add` | `card_id`, `body`, `author` (default `"am"`) | the new comment's id, a string | the board reports a failure (an unknown card, an empty body), or it returns no string id |
| `comment_list` | `card_id` | a list of comments, oldest first, every author included; no comments gives an empty list | the board reports a failure (an unknown card), or an item lacks a string `id`, `body` or `author` |

Further facts:

- The board's own message is passed on unchanged. The engine adds no wording and no "not found" rule of its own.
- Ordering and depth of `tree` and `roots` come from the board; the engine does not sort or re-parent.
- `set_status` is safe to repeat: the board stores the value it is given, so the same transition twice succeeds twice. The engine relies on this because a resumed run repeats whole phases.
- `set_status` does not check the status string itself. Which values the board accepts is the board's rule. Setting `blocked` is refused by the fake (section 6); `board.py` does not say whether the board itself refuses it.
- `comment_add` is not safe to repeat: nothing is deduplicated, so a second call adds a second comment. The caller that drives it (the outbox flush) owns that.
- `show` does not cache. The engine caches the card at run start.

## 4. The one error

Every failure surfaces as `BoardError`. Today it carries four fields.

| Field | Meaning | Only for a command-line board? |
|---|---|---|
| `message` | the board's own message, or a message the engine wrote when the board's answer was malformed | no |
| `argv` | the command line that was run, as a list | yes |
| `exit_code` | the program's exit code; absent when the program could not be started | yes |
| `error_type` | the board's error kind (for example `CardNotFoundError`); absent when the board gave none, and absent for failures the engine detected itself | no, but only the board's own failures fill it |

`argv` and `exit_code` only make sense for a command-line board. Whether they stay is decided in 3.7.
A caller that runs a `best_effort` phase records the error and carries on; tolerance is the engine's policy, not the board's.
A lock timeout (section 5) is a different error and is not a `BoardError`.

## 5. Writes are serialized

`set_status` runs under one lock per project. The lock works across threads and across engine processes on the same project.
A rollup (walking up a card's ancestors and changing statuses on the way) holds the same lock around its whole read-modify-write walk, so the walk is one step. The lock is reentrant: the rollup's inner `set_status` calls do not wait on themselves.
Reads (`show`, `tree`, `roots`) take no lock. `comment_add` and `comment_list` take none inside the board either; the outbox flush that posts comments takes the same project lock around each comment it posts.
If the lock cannot be taken in time, `LockTimeoutError` is raised and is not turned into a `BoardError`.

## 6. What the fake must do

The fake stands in for the board in the engine's tests.

- It holds cards and comments in memory, and answers the six operations in the shapes of section 2.
- It records each successful write, in call order, in `writes`, as plain tuples: `("set_status", card_id, status)` or `("comment_add", card_id, body, author)`.
- It does not record a refused write. A refused write changes nothing.
- It refuses what the board refuses: an unknown card, setting `blocked` (it is derived), and a blank comment body.
- It orders `tree`, `roots` and `comment_list` by creation time, oldest first.
- It derives `blocked` for a `todo` card whose blocker is unfinished or whose parent is blocked.
- Cards and comments added to set up a test are not recorded as writes.
- It takes no lock.
