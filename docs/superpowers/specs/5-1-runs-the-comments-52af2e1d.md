# 5.1 runs: the comments of a card changed while it was built: design

Card `52af2e1d` (milestone live-board-3, story 5). Plan card 5.1 of
`docs/superpowers/plans/2026-12-28-live-board-3.md` (lines 863-887 on branch `docs/live-board-3-spec`). Parent spec:
`docs/superpowers/specs/2026-12-28-live-board-3-design.md` on the same branch, called **LB3** below. Neither file is in
this checkout's tree: read them with `git show docs/live-board-3-spec:<path>`. Where the card and the plan or LB3
differ, the card is right.

## 1. Goal

Three pure composers, and one helper, that tell a person what changed while a card was built and what to do about
it. They only build `Comment` values; nothing posts them in this card.

New file `unlit/modules/runs/application/logic/in_hand_comments.py` (`uv run xarch where` places it in
`application/logic`: pure functions, no I/O, no clock; may import the runs `domain/`, `application/logic/` and
`kernel/`). Its test, `tests/modules/runs/application/logic/test_in_hand_comments.py`, is in the **unit** tier: it
calls pure functions with plain values, so nothing needs wiring, a sandbox or a fake.

## 2. Inherited constraints

- LB3 line 214, `R-EDITED`: a card whose title or description changed while it was built gets one review comment
  naming the fields.
- LB3 line 216, `R-KEPT`: a card canceled or archived while it was built gets one comment naming its branch and how
  to drop the work; it stays a link of its story's stack.
- LB3 section 7, lines 741-752: the texts of the three comments (rows `card_edited_while_running`,
  `card_canceled_while_running`, and the row with no code for a story out of play). The `warning` notices of that
  table are not this card's.
- LB3 D7, lines 390-393: the lane judges the card when its walk ends; the composers are what it posts then (5.2, 5.3).
- Plan "Rules for every card" (lines 45-86) and `CLAUDE.md`: no `#` comments in `unlit/` or `tests/`; docstrings
  state the contract only; `uv run xarch where` before a new file; no wall clock; nothing stored changes shape (no
  field, table, event kind, status, command, option or exit code); the three gates green on this card alone.
- Existing convention, `unlit/modules/runs/application/logic/comments.py`: `key(run_id, card_id, event)` returns
  `<run_id>/<card_id>/<event>`; every composer is keyword-only and returns
  `Comment(card_id=..., key=..., body=...)` (`unlit/modules/runs/domain/comment.py`); the body's last line is
  `unlit-key: <key>`, which the outbox uses to find a comment it already posted. `_render`, `_unlink` and `_cmd` are
  private there (guard `private-imports`) and are not imported.

## 3. Behaviour

All arguments are plain strings, except `fields` (a sequence of strings) and `description` (a string or `None`).
Every body is lines joined with `"\n"`, never cut, holds no backtick, and quotes neither the card's title nor its
description. Its length is bounded by the length of the ids, `status` and `branch` passed in, so it is never cut
(well under `CAP = 1500` for ids of ordinary length).

### 3.1 `changed_fields(before: Card, after: Card) -> tuple[str, ...]`

`Card` is `unlit.modules.runs.domain.published.Card`. Answers those of `("title", "description")`, in that order,
whose values differ between `before` and `after`. A `None` description reads as `""`, so `None` against `""` is no
change. No other field (status, `blocked_by`, ...) is compared.

### 3.2 `compose_edited_while_running(*, run_id, card_id, fields: Sequence[str], title, description) -> Comment`

`title` and `description` are the card's text now. Body, exactly:

```
unlit: review needed, this card was edited while it was built
changed: <fields joined with ", ", in the order given>
the run built the text this card had when it started; check its work against the text it has now
unlit-key: <key>
```

Key: `key(run_id, card_id, f"edited:{digest}")`, where `digest` is the first 12 hex digits (lower case) of
`sha256((title + "\0" + (description or "")).encode("utf-8"))`. So a second build of the card, edited again, gets
its own key, and the same text read twice gets the same key. `None` and `""` descriptions give the same digest.
`fields` is not checked: an empty sequence gives `changed: ` (the caller posts only when a field changed).

### 3.3 `compose_canceled_while_running(*, run_id, card_id, status, branch) -> Comment`

`status` is printed as it is given (`canceled` or `archived`). Body, exactly:

```
unlit: this card is <status>, but it was already being built, so it was finished
its work is kept on branch <branch> and stays in its story's stack
leave its blocked_by edges as they are: the cards after it still stand on it
to drop the work, revert its commits in a later card
unlit-key: <key>
```

No other way is given: no `unlit` command, no reset, no delete. Key: `key(run_id, card_id,
"canceled-while-running")`.

### 3.4 `compose_story_canceled_while_running(*, run_id, card_id, story_id, branch) -> Comment`

Body, exactly:

```
unlit: the story <story_id> of this card is out of play, but this card was finished on branch <branch>
no other card of the story starts, and the run does not merge the story's tip
work another story already stands on stays in that story
unlit-key: <key>
```

It does not say the work is not integrated. Key: `key(run_id, card_id, "story-canceled-while-running")`.

The three events (`edited:<digest>`, `canceled-while-running`, `story-canceled-while-running`) differ from each
other and from every event of `comments.py` (`done`, `cancelled`, `escalated:<token>`, ...).

### 3.5 Error paths

None: the functions are total over their argument types and raise nothing. They do not validate `status`, the ids or
`branch`.

## 4. Tests (unit tier, `tests/modules/runs/application/logic/test_in_hand_comments.py`)

All unit tier: pure functions over plain values, as `test_comments.py` beside it. Constants at the top
(`RUN`, `CARD`, `STORY`, `BRANCH`); tables with `pytest.mark.parametrize(..., ids=[...])`.

| Test | Proves |
|---|---|
| `test_changed_fields` rows `same`, `title`, `description`, `both`, `none_and_empty_are_the_same` | 3.1: answers `()`, `("title",)`, `("description",)`, `("title", "description")`, `()` |
| `test_edited_while_running_text_and_key` | 3.2: the exact body for `fields=("title", "description")`, and `key == f"{RUN}/{CARD}/edited:<digest>"` with the digest computed in the test from `hashlib`; the body's last line is `unlit-key: <key>`; neither title nor description appears in the body |
| `test_canceled_while_running_text_and_key` | 3.3: the exact body for `status="canceled"`, key `.../canceled-while-running`, last line; no backtick, no `reset`, no `delete`, no `unlit ` command other than the `unlit:` and `unlit-key:` lines |
| `test_story_canceled_while_running_text_and_key` | 3.4: the exact body, key `.../story-canceled-while-running`, last line; `not integrated` is not in the body |
| `test_archived_is_named_as_archived` | 3.3: `status="archived"` gives the first line `unlit: this card is archived, ...` and no `canceled` in it |
| `test_the_three_keys_differ` | 3.4 last paragraph: the three keys for one run and card are distinct |
| `test_another_text_gives_another_review_key` | 3.2: another title, or another description, gives another key |
| `test_the_same_text_gives_the_same_review_key` | 3.2: the same text twice gives one key, and `None` and `""` descriptions give one key |

Every public name of the new module is reached by a test (guard `dead-code.untested`).

## 5. Out of scope

- When and by whom the comments are posted, and the `card_edited_while_running` / `card_canceled_while_running`
  warning notices: cards 5.2 and 5.3.
- Any change to `comments.py`, `Comment`, the outbox, or any file other than the two above.
- Any stored shape: no new event kind, field, status, command or option.

## 6. Stop conditions

- A comment would need the agent's or the card's own text in its body: stop and say so (none does in this design).
- The change would pass 300 changed lines (estimate about 200).
