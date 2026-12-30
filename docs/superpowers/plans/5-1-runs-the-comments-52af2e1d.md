# 5.1 runs: the comments of a card changed while it was built — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** One helper (`changed_fields`) and three pure composers that build the `Comment` values telling a person a card was edited, canceled/archived, or put out of play by its story while it was built.

**Architecture:** One new pure module `unlit/modules/runs/application/logic/in_hand_comments.py` (placed by `uv run xarch where` in `application/logic`: no I/O, no clock), reusing `key` from `comments.py` and `Comment` from `domain/comment.py`. One unit-tier test file beside `test_comments.py`. Nothing posts these comments in this card.

**Tech Stack:** Python 3, stdlib `hashlib`, pydantic `Card` model (existing), pytest.

**Spec:** `docs/superpowers/specs/5-1-runs-the-comments-52af2e1d.md` (prepended below, verbatim).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (guard `no-comments`); tool directives (`# noqa`, ...) only.
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- No wall clock, no I/O in `application/logic/`.
- Nothing stored changes shape: no field, table, event kind, status, command, option or exit code.
- Do not import `_render`, `_unlink` or `_cmd` from `comments.py` (guard `private-imports`). Only `key` is imported.
- Touch only `unlit/modules/runs/application/logic/in_hand_comments.py` and `tests/modules/runs/application/logic/test_in_hand_comments.py`.
- Every body: lines joined with `"\n"`, never cut, no backtick, never quotes the card's title or description; last line `unlit-key: <key>`.
- Every public name of the new module is reached by a test (guard `dead-code.untested`).
- At most 300 changed lines (estimate ~200). Gates: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Tests write temp files only through `tmp_path`/`tempfile` (this card writes none).

## Review Focus

1. A description that is `None` on one side and `""` on the other must read as no change and give the same review key — pinned by `test_changed_fields[none_and_empty_are_the_same]` and `test_the_same_text_gives_the_same_review_key` (Task 1, Task 2).
2. A title or description containing a newline, a `[[` link or a backtick must never leak into a body (the bodies do not quote them at all) — pinned by `test_edited_while_running_never_quotes_the_card_text` (Task 2).
3. The `"\0"` separator in the digest: title `"ab"` + description `"c"` must not collide with title `"a"` + description `"bc"` — pinned by `test_the_separator_keeps_title_and_description_apart` (Task 2).
4. Non-ASCII text (accents, emoji) in title/description must hash without raising (UTF-8 encode) — pinned by `test_non_ascii_text_hashes` (Task 2).
5. A card whose status, `blocked_by` or other non-text field changed must not count as edited — pinned by `test_changed_fields_ignores_other_fields` (Task 1).

---

## The spec (prepended)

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

---

## File Structure

| File | Responsibility |
|---|---|
| Create `unlit/modules/runs/application/logic/in_hand_comments.py` | `changed_fields`, `compose_edited_while_running`, `compose_canceled_while_running`, `compose_story_canceled_while_running` — pure, no I/O |
| Create `tests/modules/runs/application/logic/test_in_hand_comments.py` | Unit-tier tests over plain values, as `test_comments.py` beside it |

Conventions the engineer must know (read once, do not change):

- `unlit/modules/runs/application/logic/comments.py`: `key(run_id, card_id, event) -> str` returns `f"{run_id}/{card_id}/{event}"`. Import only `key` from there.
- `unlit/modules/runs/domain/comment.py`: `@dataclass(frozen=True) class Comment: card_id: str; key: str; body: str`.
- `unlit/modules/runs/domain/published.py`: pydantic `Card(id: str (min 1), title: str, status: str (min 1), parent_id: str | None = None, description: str | None = None, blocked_by: list[str] = [], created_at: str | None = None)`.
- `ruff.toml`: line length 140; public functions in `unlit/` need a return annotation (`ANN201`); `pytest.mark.parametrize` names are one comma-separated string and rows a list (`PT`).
- No `#` comments anywhere in either file.

---

### Task 1: `changed_fields` — which of the card's texts changed

**Files:**
- Create: `unlit/modules/runs/application/logic/in_hand_comments.py`
- Create: `tests/modules/runs/application/logic/test_in_hand_comments.py`

**Interfaces:**
- Consumes: `unlit.modules.runs.domain.published.Card`.
- Produces: `changed_fields(before: Card, after: Card) -> tuple[str, ...]` — a subset of `("title", "description")` in that order. Task 2's caller (cards 5.2/5.3) passes its result as `fields`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_in_hand_comments.py`:

```python
import pytest

from unlit.modules.runs.application.logic.in_hand_comments import changed_fields
from unlit.modules.runs.domain.published import Card

RUN = "r1"
CARD = "card-476f1040"
STORY = "story-60189137"
BRANCH = "lb3/task-x-476f1040"


def a_card(*, title="Build the thing", description="the long text", status="in_progress", blocked_by=()):
    return Card(id=CARD, title=title, status=status, description=description, blocked_by=list(blocked_by))


@pytest.mark.parametrize(
    "before, after, expected",
    [
        (a_card(), a_card(), ()),
        (a_card(), a_card(title="Build another thing"), ("title",)),
        (a_card(), a_card(description="another long text"), ("description",)),
        (a_card(), a_card(title="Build another thing", description="another long text"), ("title", "description")),
        (a_card(description=None), a_card(description=""), ()),
    ],
    ids=["same", "title", "description", "both", "none_and_empty_are_the_same"],
)
def test_changed_fields(before, after, expected):
    assert changed_fields(before, after) == expected


def test_changed_fields_ignores_other_fields():
    before = a_card()
    after = a_card(status="canceled", blocked_by=["card-0000aaaa"])
    assert changed_fields(before, after) == ()
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_in_hand_comments.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.in_hand_comments'`.

- [ ] **Step 3: Write the minimal implementation**

Create `unlit/modules/runs/application/logic/in_hand_comments.py`:

```python
from unlit.modules.runs.domain.published import Card


def changed_fields(before: Card, after: Card) -> tuple[str, ...]:
    """Those of `("title", "description")`, in that order, whose values differ between `before` and `after`.

    A `None` description reads as `""`. No other field is compared.
    """
    fields: list[str] = []
    if before.title != after.title:
        fields.append("title")
    if (before.description or "") != (after.description or ""):
        fields.append("description")
    return tuple(fields)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_in_hand_comments.py`
Expected: PASS (6 passed).

Then: `uv run ruff check unlit/modules/runs/application/logic/in_hand_comments.py tests/modules/runs/application/logic/test_in_hand_comments.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/in_hand_comments.py tests/modules/runs/application/logic/test_in_hand_comments.py
git commit -m "feat(runs): changed_fields names the texts of a card that changed while it was built"
```

---

### Task 2: the three composers

**Files:**
- Modify: `unlit/modules/runs/application/logic/in_hand_comments.py` (add imports at the top and three functions plus one private helper at the end)
- Modify: `tests/modules/runs/application/logic/test_in_hand_comments.py` (add imports and tests)

**Interfaces:**
- Consumes: `key(run_id: str, card_id: str, event: str) -> str` from `unlit.modules.runs.application.logic.comments`; `Comment` from `unlit.modules.runs.domain.comment`; `changed_fields` from Task 1 (only used together in tests, not by the composers).
- Produces (cards 5.2 and 5.3 call these, keyword-only):
  - `compose_edited_while_running(*, run_id: str, card_id: str, fields: Sequence[str], title: str, description: str | None) -> Comment`
  - `compose_canceled_while_running(*, run_id: str, card_id: str, status: str, branch: str) -> Comment`
  - `compose_story_canceled_while_running(*, run_id: str, card_id: str, story_id: str, branch: str) -> Comment`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_in_hand_comments.py`, replace the import block at the top:

```python
import pytest

from unlit.modules.runs.application.logic.in_hand_comments import changed_fields
from unlit.modules.runs.domain.published import Card
```

with:

```python
import hashlib

import pytest

from unlit.modules.runs.application.logic.in_hand_comments import (
    changed_fields,
    compose_canceled_while_running,
    compose_edited_while_running,
    compose_story_canceled_while_running,
)
from unlit.modules.runs.domain.published import Card
```

Then append to the end of the file:

```python
TITLE = "Build the thing"
DESCRIPTION = "the long text"


def digest(title, description):
    return hashlib.sha256((title + "\0" + (description or "")).encode("utf-8")).hexdigest()[:12]


def edited(*, title=TITLE, description=DESCRIPTION, fields=("title", "description")):
    return compose_edited_while_running(run_id=RUN, card_id=CARD, fields=fields, title=title, description=description)


def test_edited_while_running_text_and_key():
    comment = edited()
    expected_key = f"{RUN}/{CARD}/edited:{digest(TITLE, DESCRIPTION)}"
    assert comment.card_id == CARD
    assert comment.key == expected_key
    assert comment.body == "\n".join(
        [
            "unlit: review needed, this card was edited while it was built",
            "changed: title, description",
            "the run built the text this card had when it started; check its work against the text it has now",
            f"unlit-key: {expected_key}",
        ]
    )
    assert comment.body.splitlines()[-1] == f"unlit-key: {expected_key}"
    assert TITLE not in comment.body
    assert DESCRIPTION not in comment.body
    assert "`" not in comment.body


def test_edited_while_running_never_quotes_the_card_text():
    title = "a `tick` and [[card-0000aaaa]]"
    description = "line one\nline two with `code`"
    comment = edited(title=title, description=description, fields=("title",))
    assert len(comment.body.splitlines()) == 4
    assert "`" not in comment.body
    assert "[[" not in comment.body
    assert "line one" not in comment.body
    assert "changed: title" in comment.body.splitlines()


def test_canceled_while_running_text_and_key():
    comment = compose_canceled_while_running(run_id=RUN, card_id=CARD, status="canceled", branch=BRANCH)
    expected_key = f"{RUN}/{CARD}/canceled-while-running"
    assert comment.card_id == CARD
    assert comment.key == expected_key
    assert comment.body == "\n".join(
        [
            "unlit: this card is canceled, but it was already being built, so it was finished",
            f"its work is kept on branch {BRANCH} and stays in its story's stack",
            "leave its blocked_by edges as they are: the cards after it still stand on it",
            "to drop the work, revert its commits in a later card",
            f"unlit-key: {expected_key}",
        ]
    )
    assert comment.body.splitlines()[-1] == f"unlit-key: {expected_key}"
    assert "`" not in comment.body
    assert "reset" not in comment.body
    assert "delete" not in comment.body
    assert "unlit " not in comment.body


def test_archived_is_named_as_archived():
    comment = compose_canceled_while_running(run_id=RUN, card_id=CARD, status="archived", branch=BRANCH)
    first = comment.body.splitlines()[0]
    assert first == "unlit: this card is archived, but it was already being built, so it was finished"
    assert "canceled" not in first


def test_story_canceled_while_running_text_and_key():
    comment = compose_story_canceled_while_running(run_id=RUN, card_id=CARD, story_id=STORY, branch=BRANCH)
    expected_key = f"{RUN}/{CARD}/story-canceled-while-running"
    assert comment.card_id == CARD
    assert comment.key == expected_key
    assert comment.body == "\n".join(
        [
            f"unlit: the story {STORY} of this card is out of play, but this card was finished on branch {BRANCH}",
            "no other card of the story starts, and the run does not merge the story's tip",
            "work another story already stands on stays in that story",
            f"unlit-key: {expected_key}",
        ]
    )
    assert comment.body.splitlines()[-1] == f"unlit-key: {expected_key}"
    assert "not integrated" not in comment.body
    assert "`" not in comment.body


def test_the_three_keys_differ():
    keys = {
        edited().key,
        compose_canceled_while_running(run_id=RUN, card_id=CARD, status="canceled", branch=BRANCH).key,
        compose_story_canceled_while_running(run_id=RUN, card_id=CARD, story_id=STORY, branch=BRANCH).key,
    }
    assert len(keys) == 3


@pytest.mark.parametrize(
    "title, description",
    [("Build another thing", DESCRIPTION), (TITLE, "another long text")],
    ids=["title", "description"],
)
def test_another_text_gives_another_review_key(title, description):
    assert edited(title=title, description=description).key != edited().key


def test_the_same_text_gives_the_same_review_key():
    assert edited().key == edited().key
    assert edited(description=None).key == edited(description="").key


def test_the_separator_keeps_title_and_description_apart():
    assert edited(title="ab", description="c").key != edited(title="a", description="bc").key


def test_non_ascii_text_hashes():
    comment = edited(title="Café ✨", description="naïve résumé")
    assert comment.key == f"{RUN}/{CARD}/edited:{digest('Café ✨', 'naïve résumé')}"


def test_edited_after_changed_fields_names_what_changed():
    before = a_card()
    after = a_card(description="another long text")
    comment = edited(description=after.description, fields=changed_fields(before, after))
    assert comment.body.splitlines()[1] == "changed: description"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_in_hand_comments.py`
Expected: FAIL at collection with `ImportError: cannot import name 'compose_canceled_while_running' from 'unlit.modules.runs.application.logic.in_hand_comments'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/logic/in_hand_comments.py`, replace the import line:

```python
from unlit.modules.runs.domain.published import Card
```

with:

```python
import hashlib
from collections.abc import Sequence

from unlit.modules.runs.application.logic.comments import key
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.published import Card
```

Then append to the end of the file:

```python
def _text_digest(title: str, description: str | None) -> str:
    """The first 12 lower-case hex digits of the SHA-256 of `title`, a NUL and `description` (`None` as `""`)."""
    text = title + "\0" + (description or "")
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


def _comment(card_id: str, comment_key: str, lines: Sequence[str]) -> Comment:
    """A comment on `card_id` whose body is `lines` then `unlit-key: <comment_key>`, joined with line breaks."""
    return Comment(card_id=card_id, key=comment_key, body="\n".join([*lines, f"unlit-key: {comment_key}"]))


def compose_edited_while_running(
    *,
    run_id: str,
    card_id: str,
    fields: Sequence[str],
    title: str,
    description: str | None,
) -> Comment:
    """A review comment for a card whose `fields` changed while it was built; `title` and `description` are its text now.

    The body names `fields` in the order given and quotes neither text. The key's event is `edited:<digest>`, the
    digest being the first 12 hex digits of the SHA-256 of the title, a NUL and the description (`None` as `""`): the
    same text gives the same key, another text another key.
    """
    comment_key = key(run_id, card_id, f"edited:{_text_digest(title, description)}")
    return _comment(
        card_id,
        comment_key,
        [
            "unlit: review needed, this card was edited while it was built",
            f"changed: {', '.join(fields)}",
            "the run built the text this card had when it started; check its work against the text it has now",
        ],
    )


def compose_canceled_while_running(*, run_id: str, card_id: str, status: str, branch: str) -> Comment:
    """A card that went `status` (`canceled` or `archived`, printed as given) while it was built: its work is kept on
    `branch` and stays in its story's stack, and reverting its commits in a later card is the way to drop it.

    The key's event is `canceled-while-running`.
    """
    return _comment(
        card_id,
        key(run_id, card_id, "canceled-while-running"),
        [
            f"unlit: this card is {status}, but it was already being built, so it was finished",
            f"its work is kept on branch {branch} and stays in its story's stack",
            "leave its blocked_by edges as they are: the cards after it still stand on it",
            "to drop the work, revert its commits in a later card",
        ],
    )


def compose_story_canceled_while_running(*, run_id: str, card_id: str, story_id: str, branch: str) -> Comment:
    """A card finished on `branch` whose story `story_id` went out of play while it was built: no other card of the
    story starts, the story's tip is not merged, and work another story stands on stays there.

    The key's event is `story-canceled-while-running`.
    """
    return _comment(
        card_id,
        key(run_id, card_id, "story-canceled-while-running"),
        [
            f"unlit: the story {story_id} of this card is out of play, but this card was finished on branch {branch}",
            "no other card of the story starts, and the run does not merge the story's tip",
            "work another story already stands on stays in that story",
        ],
    )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_in_hand_comments.py tests/modules/runs/application/logic/test_comments.py`
Expected: PASS (all tests of both files).

Then: `uv run ruff check unlit/modules/runs/application/logic/in_hand_comments.py tests/modules/runs/application/logic/test_in_hand_comments.py`
Expected: `All checks passed!`

Then: `timeout 300 uv run xarch check --strict`
Expected: no violations (in particular none of `no-comments`, `private-imports`, `dead-code.untested` for the new module). If `dead-code.untested` names `_text_digest` or `_comment`, it means they are treated as public — they are private by the leading underscore and reached through the composers, so this should not happen; do not rename them public.

Count the change: `git diff --stat HEAD~1 -- unlit tests` plus the Task 1 commit; total must stay under 300 lines (expect ~230).

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/in_hand_comments.py tests/modules/runs/application/logic/test_in_hand_comments.py
git commit -m "feat(runs): compose the comments of a card edited, canceled or out of play while it was built"
```

---

## Self-review against the spec

- 3.1 `changed_fields`: Task 1 (`test_changed_fields` five rows, `test_changed_fields_ignores_other_fields`).
- 3.2 edited composer: exact body, key with digest from `hashlib`, last line, no title/description (`test_edited_while_running_text_and_key`); another text → another key (`test_another_text_gives_another_review_key`); same text and `None`/`""` → same key (`test_the_same_text_gives_the_same_review_key`); empty `fields` is not checked (the code joins whatever is given).
- 3.3 canceled composer: exact body, key, no backtick/`reset`/`delete`/`unlit ` command (`test_canceled_while_running_text_and_key`); archived (`test_archived_is_named_as_archived`).
- 3.4 story composer: exact body, key, no `not integrated` (`test_story_canceled_while_running_text_and_key`); three keys distinct (`test_the_three_keys_differ`). The events `edited:<digest>`, `canceled-while-running`, `story-canceled-while-running` differ from `comments.py`'s (`done`, `cancelled`, `escalated:<token>`, `base-failed`, `run-end:<token>`).
- 3.5 no error paths: no validation, no raise.
- Section 5: only the two files change; `comments.py`, `Comment`, the outbox untouched; no stored shape.
- Every public name (`changed_fields`, the three composers) is imported and called by a test.
- No placeholder; names consistent between tasks.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text c1fc9eb3 -->
