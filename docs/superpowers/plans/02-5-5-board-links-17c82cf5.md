# 02.5.5 board: `[[links]]` — spec

Card `17c82cf5`, story 5 (Documents, tags and references) of phase 02, fifth subtask. Built on 02.5.4 (explicit
references, present at `39b6afd`). Parent design: `docs/superpowers/specs/2026-11-28-phase-02-board-design.md` (cited as
*design*, by line). Previous spec: `docs/superpowers/specs/02-5-4-board-explicit-d5e31357.md` (*02.5.4*), by line.
Source ported: `/home/mtts/Code/brd` at `b2635ed`, read-only (cited as `brd:<file>:<line>`, `src/brd/` and `tests/`
implied).

## Intent

Links written in an entity's text become references of origin `link`, kept up to date as the text changes, and
`--pretty` shows them by their target's title:

- **Parsing.** `[[id]]`, `[[stem]]`, `[[target|alias]]` and `[[target#heading]]` are links; a link that starts inside
  fenced or inline code is not.
- **Reindexing.** An entity's `link` rows are rebuilt from its own text (a card's description, an issue's body, a
  document's backup) and the bodies of its comments every time one of them changes: card add/update, issue
  open/update, comment add/delete, a document's content changing on sync. Adding a document, and renaming one to a new
  stem, rescans the texts of its project that mention the stem, so a link written before the document existed (or under
  its old name) resolves.
- **Rendering.** `show --pretty` (card description, issue body, document content, each comment) and `comment list
  --pretty` print each link as `[[alias or title]]`, or `[[alias or target]] (unresolved)` when it resolves to nothing.
  JSON stays raw.

Nothing new is refused: no new `error.type`, no new `Result` variant, no new exit code. Unresolved links are not stored.

Out of scope: `link` rows in `export`/`import` (story 6), `prompt`/README text (story 7). See "Out of scope".

## Inherited constraints

| Constraint | Source |
|---|---|
| Rewrite into the rings, not a copy; `brd`'s tests ported as scenarios | design l. 32-35 |
| Board behaviour is not changed; oddities are ported as they are and listed | design l. 48 |
| Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; ids and timestamps compared by shape | design l. 17-22 |
| One JSON line on stdout; `--pretty`/`--human` give `brd`'s text | design l. 153-157 |
| Links: `[[id]]`, `[[stem]]`, `[[target\|alias]]`, `[[target#heading]]`, ignored inside code; link references rebuilt from an entity's text and its comments on every change | design l. 148-149 |
| Documents: stem unique per project without regard to case; backup refreshed whenever the source's hash differs on read | design l. 144-147 |
| Scope: reference targets may be in another project; `show` is global; something forgotten reads "not-found" | design l. 138-141 |
| Link parsing is a domain rule: unit tests, one table per rule | design l. 161 |
| Use case: one Given/When/Then table over the controller with fakes; adapter on a real SQLite file; commands: rendering and acceptance | design l. 159-167 |
| No SQL or file access outside `adapters/` and `platform/` | design l. 60-61 |
| Schema unchanged: `refs(src_id → entities ON DELETE CASCADE, dst_id, origin CHECK IN ('explicit','link'), PK(src_id, dst_id, origin))` | design l. 113-115; `unlit/platform/sql/tables/refs.py` |
| A reference entry, its order (`ORDER BY origin, other end's id`), `null` kind/title for an id that is no entity, and the `refs:`/`referenced by:` `--pretty` lines, as 02.5.4 fixed them | 02.5.4 l. 34-46, 105-121 |
| `ref remove` never deletes a `link` row; explicit rows are never touched by reindexing | 02.5.4 l. 68-73 |
| `cli/` imports only controller, contract, kernel, kernel/logic and typer; the profile's `no-callbacks` guard covers domain and logic | `architecture/unlit/unlit.yaml`; explore |
| No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile; the three gates pass with this subtask alone | design l. 57-59, 67-71; `AGENTS.md`; card |
| No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency | design l. 65-66, 72-73; card |
| Do not push, do not run `uv tool install`, do not touch `~/.local` | card |

## Behaviour ported from `brd`

Sources: `brd:links.py:1-79`, `brd:refs.py:8-105`, `brd:pretty.py:6-11,45-60,84-99,115-116`, `brd:views.py:80-98`,
`brd:core.py:226-227,268-270`, `brd:issues.py:103-104,127-130`, `brd:comments.py:51-52,79-80`,
`brd:documents.py:166-168,203-206,236-242`.

### Parsing (`brd:links.py:5-60`)

- A **link** is a match of `\[\[([^\[\]\n]+?)\]\]`: no `[`, `]` or newline inside, shortest match. So `[[a [[b]]` holds
  one link, `b`.
- **Code spans.** The text is split into lines keeping their ends (Python `str.splitlines(keepends=True)`, so every
  line break `splitlines` knows counts). A line matching `^ {0,3}(`{3,}|~{3,})` **opens** a fence when none is open;
  while one is open, a line matching it with the **same character** and a run **at least as long** closes it (text after
  the marker is allowed, on the opening and the closing line alike); the span covers the opening line through the
  closing line. A fence never closed runs to the end of the text. Outside a fence, each match of `` `[^`\n]*` `` on a
  line is a span. Inside a fence no inline span is looked for.
- A link whose **start** lies inside a span is skipped (a link starting before a span and running into it is kept).
- **Target and alias.** The inner text is split at the **first** `|`: left is the target, right the alias. Everything
  from the first `#` of the target on is dropped. Both are stripped of surrounding whitespace. An empty alias (none, or
  only spaces) is no alias. An empty target is **no link** (`[[]]`, `[[#only-heading]]`, `[[|alias]]`).
- Each link keeps its start and end in the text, `text[start:end]` being the whole `[[...]]`.
- `None` and `""` hold no links.

Rows ported from `brd:tests/test_links.py:10-38` (17 parse rows and positions), each as given there.

### Resolving a target (`brd:refs.py:8-33`)

Resolution is relative to a **project**: the one owning the text (the entity's owner).

1. If the target parses as a UUID by Python's `uuid.UUID(target)` (any accepted spelling: upper case, no dashes,
   braces, `urn:uuid:`), its canonical form (`str(uuid.UUID(target))`, lower case with dashes) is looked up as an
   entity of **any** project, of any kind. Found: that id. Not found: **unresolved, with no fallback to a stem** (so a
   32-hex-digit stem never resolves as a stem).
2. Otherwise the target is normalised to a stem: the part after the last `/`, then a trailing `.md` removed in any
   case, then stripped. It resolves to the document of the **owning project** whose stem equals it without regard to
   ASCII case (as `DocumentRepo.named`); none: unresolved. A stem only another project has is unresolved.

Rows: `brd:test_refs.py:17-34` (uuid, upper-case uuid, unknown uuid; `design notes`, `Design Notes`,
`Design Notes.md`, `docs/Design Notes`, `docs/design notes.MD`; unknown stem), `brd:test_project_scope.py:790-794`.

### Reindexing one entity (`brd:refs.py:41-78`)

`reindex(entity)`:

- The texts: the entity's own text — a card's `description`, an issue's `body` (`None` read as `""`), a document's
  **backup** bytes decoded as UTF-8 with each invalid sequence replaced (`""` when there is no backup) — and the body of
  every comment on it.
- Every link of every text is resolved against the entity's owning project (an entity of no project: stems resolve to
  nothing). Unresolved targets and the entity's **own** id are dropped.
- In **one atomic step**: every `link` row with `src_id` = the entity is deleted, and one `(entity, target, 'link')`
  row is inserted per distinct target. `explicit` rows are untouched (an `explicit` and a `link` row for the same pair
  live side by side). Running it twice gives the same rows.

### Reindexing the texts that mention a stem (`brd:refs.py:81-105`)

`reindex_mentions(project, stem)` reindexes, each once, exactly the entities **of that project** that are:

- a card whose `description`, an issue whose `body`, or the parent entity of a comment whose `body` contains `stem` as
  SQLite's `LIKE '%stem%' ESCAPE '\'` matches it (the stem's `\`, `%` and `_` escaped; case ignored for ASCII letters
  only); or
- a document whose backup text, decoded as above, contains `stem.lower()` in its `.lower()` (Python's full case
  folding of `lower`).

Entities of other projects are never rescanned (`brd:test_project_scope.py:820-834`). Do **not** widen this to
"reindex every entity of the project": an entity whose text does not mention the stem keeps its rows as they are,
stale ones included, as in `brd`.

### When reindexing happens

| Command (unlit call site) | When | What |
|---|---|---|
| `add` (`card_service.py:48-67`) | `--description` given and non-empty | `reindex(card)` after the card is stored, before the answer is built |
| `update` (`card_service.py:88-108`) | `--description` given (`""` included) | `reindex(card)` after the write, before the answer |
| `issue open` (`issue_service.py:28-43`) | `--body` given and non-empty | `reindex(issue)` after the issue, its explicit refs and its edges are stored |
| `issue update` (`issue_service.py:51-58`) | `--body` given (`""` included) | `reindex(issue)` after the write |
| `comment add` (`comment_service.py:26-39`) | always | `reindex(parent)` after the comment is stored |
| `comment delete` (`comment_service.py:45-54`) | always | `reindex(parent)` after the comment is deleted |
| a document synced (`document_service.py:139-153`; by `show`, `doc list`, `doc update`) | the source's hash differs from the stored one (`sync_step`'s `store`) | `reindex(document)` after the backup is rewritten and the hash stored; **not** when only a missing backup is rewritten with an unchanged hash, nor for `missing`/`lost` |
| `doc add` (`document_service.py:48-60`) | always | `reindex(document)`, then `reindex_mentions(project, stem)`, after the backup, the entity and the tags are stored; the answer built after |
| `doc update` (`document_service.py:72-87`) | the new stem's `.lower()` differs from the old one's | after the sync: `reindex_mentions(project, old stem)`, then `reindex_mentions(project, new stem)`; the answer built after |

No reindexing on: `issue close/reopen`, a card update without `--description`, an issue update without `--body`,
`block`/`unblock`, tags, `ref add/remove`, `doc restore`, any delete, `forget`. A delete already removes every row
pointing at the deleted entity (02.5.4 l. 100-103), `link` rows included, so no other entity lists it.

### `show` reads references after the whole sync (`brd:views.py:80-98`)

`show ID` syncs every document of the entity's owning project first and only **then** builds the answer, so its `refs`
and `referenced_by` reflect every document's current content. Today `DocumentService.sync_all`
(`document_service.py:68-70`) builds each document's detail inside the loop and `CardService.show`
(`card_service.py:74-76`) returns that detail: once syncing reindexes, `show docA` would miss a link from `docB` edited
on disk when `docB` syncs after `docA`. The document detail `show` answers must have its `refs`/`referenced_by` read
after the last document of the project is synced. Card and issue `show` already read them afterwards.
`doc list`/`doc update` answer summaries without references (02.5.4 l. 96-97) and are not affected.

### `--pretty` / `--human` text (`brd:pretty.py:6-11,45-60,84-99,115-116`)

**Rendering a text** against a project: each link, in order, is replaced; everything else, links inside code
included, is kept byte for byte.

- resolved: `[[{alias}]]` when it has an alias, else `[[{title}]]`, the title being the **target's** (card, issue or
  document, of any project for a uuid; the owning project's document for a stem). A link to the entity itself renders
  normally.
- unresolved: `[[{alias or target}]] (unresolved)`, `target` being the parsed target (heading dropped, stripped).
- `None` or `""`: `""`.

Example (`brd:test_links.py:41-49`): `[[a]], [[a|custom]], [[ghost]], [[ghost|named]], `` `[[a]]` `` with `a` → `Alpha`
renders `[[Alpha]], [[custom]], [[ghost]] (unresolved), [[named]] (unresolved), `` `[[a]]` ``.

**Where it applies**, always against the project **owning the entity that holds the text** (not the current one;
`brd:test_project_scope.py:850-856`):

- `show` of a card, an issue, a document: the body after the blank line (description, body, content), and each comment
  body's lines under `── comments ──`.
- `comment list ID --pretty`: each comment body's lines.

**Not rendered** (kept raw): the header, `blocked by:`, `blocks:`, `path:`, `tags:`, the `refs:`/`referenced by:` lines,
list lines, `comment add/delete --pretty`, `add`/`update`/`issue ...`/`doc ...` `--pretty` (which print `str(dict)`),
and every JSON answer (`description`, `body`, `content`, comment `body` stay as stored). Line splitting of a comment
body (`splitlines()` then two spaces) applies to the rendered text. An empty body still adds no blank line.

Example (`brd:test_pretty.py:4-15`): a card `Parser` with description `after [[<target>]] and [[ghost]]` and a comment
`see [[<target>|the spike]]` shows `after [[Tokenizer spike]] and [[ghost]] (unresolved)`, `refs: Tokenizer spike
(card)` and `  see [[the spike]]`; the target's id appears only in the header line.

## Required outcome

Run `uv run xarch where <path>` before creating each file (checked for the two below: `application/logic/links.py`
is a unit-tier logic rule tested by `tests/modules/board/application/logic/test_links.py`; a service file is
integration tier). Names are indicative; the planner may refine them within `docs/project/architecture.md` §8.8.

### 1. Logic — `unlit/modules/board/application/logic/links.py` (new)

Pure, no port, no callback (`no-callbacks`):

- `LinkToken(target: str, alias: str | None, start: int, end: int)`, frozen, docstring as above.
- `parse_links(text: str | None) -> tuple[LinkToken, ...]`: the parsing above.
- `entity_target(target: str) -> str | None`: the canonical uuid form when `uuid.UUID(target)` parses, else `None`;
  `stem_of(target: str) -> str`: the stem normalisation above. (Names indicative; one pure way to tell an entity id from
  a stem must exist.)
- `render_links(text: str | None, titles: Mapping[str, str]) -> str`: the rendering above, `titles` mapping a token's
  `target` to the title it resolves to; a target absent from it is unresolved.

### 2. Port, adapter, fake

- `application/ports/ref_repo.py`: `RefRepo` gains
  - `relink(src_id: str, dst_ids: Sequence[str]) -> None`: in one atomic step, delete every `link` row of `src_id` and
    insert one `link` row per id of `dst_ids`; `explicit` rows untouched; a failure (an id given twice is one: the
    insert is a plain `INSERT`, not `OR IGNORE`) rolls back and raises. The service passes distinct ids.
  - `mentioning(project_id: str, stem: str) -> tuple[str, ...]`: the ids of that project's cards whose description,
    issues whose body, and entities with a comment whose body contain `stem` by `LIKE` as above (ASCII-only case
    folding, wildcards escaped); ascending, distinct. Reads only. (Document backups are files: the service checks them
    through `DocumentBackups`.)
- `adapters/db_ref_repo.py`: `relink` through `_write`'s `BEGIN IMMEDIATE`/commit/rollback shape (`:37-45`); `mentioning`
  with `LIKE ? ESCAPE '\'` over `cards`, `issues`, `comments`, each joined to `entities` on the project.
- `tests/fakes/fake_ref_repo.py`: `relink` and `mentioning` over the rows the `FakeCardRepo` holds and the fakes'
  cards, issues and comments; `mentioning` folds ASCII letters only (`str.lower` is wrong for `Ä`/`ä`), escapes
  nothing because it compares by substring; its `relink` raises on an id given twice, as the adapter does. Card
  descriptions are in `FakeCardRepo`, but issue bodies are only in `FakeIssueRepo` and comments only in
  `FakeCommentRepo`, and `FakeRefRepo` is given neither today (`tests/modules/board/application/helpers.py:64-67`; the
  issue fake is built inline there): the builder must make both reachable from it.

### 3. Services — `unlit/modules/board/application/services/`

- `link_service.py` (new): `LinkService` with the repos it needs to read texts and titles (`CardRepo` for `get`,
  `owner` and `graph()` — a graph spans every project and carries each node's kind and title; `IssueRepo.get`;
  `CommentRepo.on`; `DocumentRepo.named`/`in_project`; `DocumentBackups.read`; `RefRepo`):
  - `reindex(entity_id: str) -> None` and `reindex_mentions(project_id: str, stem: str) -> None`, as above;
  - the rendering of a detail's texts and of a comment thread, against the owner (see 4).
- `card_service.py`, `issue_service.py`, `comment_service.py`, `document_service.py`: given the `LinkService`, call it at
  the points of the table above. `CommentService` gains it in its constructor. `DocumentService._sync` reindexes when
  `store`; `sync_all` callers that answer a detail read the references after the loop (the `show` trap above).
- `CardService.show` (and the issue and document details it delegates to) fills the rendered texts.

### 4. What the answer carries for `--pretty`

`cli/` cannot resolve a link (no port, no module logic). The service puts the rendered text into the answer:

- `domain/published.py`: a new frozen record holding the rendered own text and the rendered body of each comment, in the
  order of `comments` (e.g. `Rendered(body: str, comments: tuple[str, ...])`); `CardDetail`, `IssueDetail` and
  `DocumentDetail` each gain it last, defaulted (e.g. `rendered: Rendered | None = None`), filled by `show`. Re-exported
  by `contract/__init__.py`.
- `contract/results.py`: `Thread` gains the rendered comment bodies, defaulted, filled by `list_comments`
  (`controller.py:365-374`).
- `cli/commands/board.py`: `_described`, `_issue_text`, `_document_text` print the rendered body in place of the raw one;
  `comment_lines` prints rendered bodies; `cli/commands/comments.py` `list` passes the `Thread`'s. The JSON dicts keep
  the raw fields. Docstrings that become false are updated.
- **Default.** When the answer carries no rendered text (`rendered` is `None`; a `Thread`'s rendered bodies are `()`),
  the CLI prints the stored texts, so existing rendering rows that hold no link stay as they are. Whether a body or
  content block is printed at all is still decided by the **stored** text being non-empty (`brd:pretty.py:96`). The
  rendered comment bodies pair with `comments` by position.

### 5. Wiring

`unlit/bootstrap/app.py:57-71` builds one `LinkService` over the real repos and passes it to the four services;
`tests/modules/board/application/helpers.py` `wired` does the same over the fakes. No change to the schema, migrations,
`terminal.py`, `main.py`, the profile, the guard test.

## Tests

Conventions as 02.5.4 l. 223-226: `pytest.mark.parametrize` with `pytest.param(..., id=...)`, `brd` origins in ids, no
branches in a test body, literal ids; `HOME`, `AWAY`, `ROOT`, `GHOST` and the `*_ID` constants of
`tests/modules/board/builders.py` (written `C1`, `C2`, `CA`, `I1`, `D1`, `DA` below). `LinkService` needs no test file
of its own: it is reached through the controller.

**Existing tests this change breaks by design**, updated in the task that causes it (extend them, never skip):
- `tests/modules/board/domain/test_published.py` pins each detail's field order (`CardDetail`, `IssueDetail`,
  `DocumentDetail`): each gains `rendered` last; the new record gets its own field-order row.
- Once `show` and `list_comments` fill the rendered texts, every exact-equality expectation of a `Shown`, `Viewed`,
  `Displayed` or `Thread` answered through the controller changes (`test_show_card.py`, `test_list_comments.py`, and
  any other use-case file that compares one): the expected value carries the rendered texts (the builders `a_detail`,
  `an_issue_detail`, `a_doc_detail` take them).

**unit (logic) — `tests/modules/board/application/logic/test_links.py` (new).** Reason: a pure rule, one table per rule
(design l. 161).
- parse: the 17 rows of `brd:test_links.py:10-30`, plus these (Python literals): `"[[a`]]`"` → `[("a`", None)]` (the
  link starts outside the span); `"```python\n[[in]]\n``` trailing\n[[out]]"` → `[("out", None)]`;
  `"   ```\n[[in]]\n```\n[[out]]"` (3-space fence) → `[("out", None)]`; `"    ```\n[[x]]"` (4 spaces, no fence) →
  `[("x", None)]`; `"~~~\n[[in]]\n```\n[[still]]"` (a backtick run does not close a tilde fence) → `[]`;
  `"```\n`[[in]]`\n```"` → `[]`; `"[[a]]\r\n```\r\n[[in]]\r\n```\r\n[[b]]"` → `[("a", None), ("b", None)]`.
- positions: `brd:test_links.py:36-38`.
- target forms: canonical, upper-case, no-dash and braced uuids → the canonical id; `not-a-uuid` → `None`; stems:
  `Design Notes.md` → `Design Notes`, `docs/design notes.MD` → `design notes`, `a/b/c` → `c`, `notes .md` → `notes`,
  `notes.markdown` → `notes.markdown`.
- render: `brd:test_links.py:41-53`, `None` and `""` → `""`, a link in a fence untouched, text between links kept.

**integration — the use-case tables (extended).** Reason: each use case's observable outcome through the controller with
fakes (design l. 162-163). New rows assert the source's `refs` (or the target's `referenced_by`) in the answer, or in a
following `show`:
- `test_add_card.py`: description `see [[C2]], [[notes]] and [[nowhere]]` with `D1` stem `notes` → refs `(C2 link, D1
  link)` (`brd:test_refs.py:37-42`, `brd:test_core.py:647-650`); `[[<own id>]]` impossible on add, so self in
  `test_update_card.py`; a `[[CA]]` uuid of `AWAY` → `CA link`; `[[DA's stem]]` of `AWAY` only → no ref
  (`brd:test_project_scope.py:808-813`).
- `test_update_card.py`: removing links drops the `link` rows, an `explicit` one kept (`brd:test_core.py:653-661`,
  `brd:test_refs.py:53-59`); `[[C1]]` on `C1` → no row (`brd:test_refs.py:62-65`); description `""` drops them; a
  title-only update keeps a stale `link` row as seeded; a link in a comment of the card survives a description update;
  `[[C2]] [[C2]]` → one row; upper-case `[[C2]]` → `C2`.
- `test_open_issue.py`: body `about [[C1]]` → refs `(C1 link)`; with `--ref C1` too → `(C1 explicit, C1 link)`.
- `test_update_issue.py`: body → refs (`brd:test_issues.py:44-48`); title only → unchanged.
- `test_add_comment.py`, `test_delete_comment.py`: a comment `see [[C2]]` makes `C2 link` the parent's ref; deleting it
  removes it (`brd:test_comments.py:44-50`); deleting one of two comments linking `C2` keeps it.
- `test_add_document.py`: a card `[[Design Notes]]` written before → after `doc add docs/design notes.md`, `show` card
  refs `(D link)` (`brd:test_documents.py:127-131`); a document backup `see [[Later]]` → rescanned by stem `later`
  (`brd:test_refs.py:131-136`); an issue body and a comment mentioning the stem rescanned; an `AWAY` card with the same
  text not rescanned (`brd:test_project_scope.py:820-848`); the added document's own `[[C1]]` → its refs; the
  document's own stem → no self row.
- `test_update_document.py`: rename `old` → `new` moves `[[old]]`/`[[new]]` resolution (`brd:test_documents.py:153-160`);
  a case-only rename (`Notes.md` → `notes.md`) rescans nothing (a seeded stale row stays); a changed source with
  `[[C1]]` reindexes the document.
- `test_list_documents.py`: a source edited to link `C1` → after `doc list`, `show C1` `referenced_by` `(D link)`
  (`brd:test_documents.py:111-117`); a missing backup rewritten with the same hash → not reindexed (a seeded stale row
  stays); non-UTF-8 source `ok \xff\xfe [[C1]]` → reindexed, no error (`brd:test_documents.py:119-124`).
- `test_show_card.py`: `show C1` after a source edited to link `C1` (`brd:test_cli_docs.py:72-77`); **`show D1` sees
  `D2`'s link when `D2` is synced after `D1`** (the ordering trap); rendered texts: description, issue body, document
  content and comment bodies rendered; stems against the owner when `show CA` from `HOME` (`brd:test_project_scope.py:
  850-856`); unresolved marker; a self link rendered by title; a forgotten target's uuid → unresolved.
- `test_list_comments.py`: `Thread` carries the rendered bodies.
- `test_delete_card.py`: a linked card deleted → the source's refs `()` (`brd:test_refs.py:95-100`); a document deleted
  → no ref from a card linking its stem (`brd:test_documents.py:250-270`).

**unit (adapter) — `tests/modules/board/adapters/test_db_ref_repo.py` (extended).** Reason: the SQL on a real SQLite
file (design l. 164). `relink` replaces only `link` rows, keeps `explicit` ones, leaves other sources' rows, is
idempotent, and with `()` only deletes; a `relink` given one id twice raises, rolls back (old rows intact) and leaves no
lock; one from a `src_id` that is no entity, with an id to insert, raises and stores nothing; `mentioning`
finds a card, an issue and a comment's parent, ignores another project's, matches `Notes` for `notes` but not `Ä` for
`ä`, treats `_` and `%` in the stem literally.

**rendering — `tests/cli/commands/test_board.py`, `test_comments.py` (extended).** Reason: what each answer shows,
`Mock(spec=BoardController)`, output only. The rows pinning raw `[[ghost]]`/`[[x]]` (`test_board.py:851`, `:882`,
`:906-938`, `:1028`) now give a rendered text different from the raw one, and assert the rendered one is printed and the
JSON keeps the raw one. `comment list --pretty` prints the `Thread`'s rendered bodies.

**acceptance — `tests/acceptance/test_cards.py`, `test_issues.py`, `test_comments.py`, `test_documents.py`,
`test_refs.py` (extended).** Reason: the commands end to end (design l. 165-167); each asserts the exit code and the
envelope.
- `brd:test_cli_social.py:62-65`: `add --description "depends on [[B]]"` → `show A` `refs[0].origin == "link"`.
- `brd:test_cli_docs.py:72-77`: a document's source rewritten on disk to link a card, no `doc update` → `show card`
  `referenced_by` ids `[doc]`; and the same for a second document linking the first.
- `brd:test_pretty.py:4-15`: the `Parser` example above, line for line; `brd:test_pretty.py:23-35`: issue body `read
  [[notes]]` → `show issue --human` contains `read [[notes]]` (the document's title is `notes`), `show doc --human`
  contains `referenced by: Q (issue)`.
- scoping (`brd:test_project_scope.py:808-856`): a card of `away` with `[[notes]]` resolves to `away`'s `notes`, and
  `show` from `home` renders it with `away`'s document title; `doc add` in `home` does not resolve `away`'s texts.
- leak guard (`brd:test_cli_leak_guard.py:76-109`, link parts): a task's `[[notes]]` → `show` its `refs` include the
  document.
- JSON stays raw: `show --json` `description` equals the text as given.

### Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean with this change alone.

## Error paths

| Condition | Required behaviour |
|---|---|
| a link to an id that is no entity, or a stem of no document of the owning project | not stored; `--pretty` shows `[[alias or target]] (unresolved)`; no error |
| a link to the entity itself | not stored; rendered by its title |
| a uuid-looking target with no entity | unresolved; never tried as a stem |
| links inside fenced or inline code, or an unclosed fence | ignored for reindexing and rendering |
| `[[]]`, `[[#h]]`, `[[|a]]` | no link |
| a document source that is not UTF-8 | decoded with replacement; reindexed; no error |
| a document with no backup when its text is read | its own text is `""` |
| an entity deleted | every row pointing at it gone; its own rows gone (cascade) |
| a target's project forgotten after the link was stored | the row stays and reads `kind`/`title` `null` (02.5.4); rendering shows it unresolved |
| a reindex write failing in the adapter | rolled back, the error propagates, the old `link` rows intact |
| every existing refusal of the commands in the table | unchanged; nothing is reindexed when the command is refused |

## Decisions recorded

- **The service renders, the CLI prints.** `cli/` may not resolve a link, and a display callable is refused by
  `no-callbacks`, so rendering is a pure function over a `target → title` mapping the service builds, and its output
  travels in the answer. JSON never shows it.
- **Rendered texts are filled only where `brd` renders** (`show`, `comment list`): other details leave the field at its
  default, so no command does work nobody prints.
- **Mentions search by `LIKE` in the adapter**, to keep `brd`'s ASCII-only case folding exactly; document backups by
  `.lower()` in the service, as `brd`.
- **One atomic `relink`** per reindex, as `brd`'s one commit.
- **No new error or `Result` variant**: reindexing never refuses.

## Not ported, with the reason

- `brd:core.py:431` (`import_tree` reindexing) and `brd:snapshot.py:174` (import reindexing): story 6.
- `brd:test_cli_leak_guard.py:100-109` export assertions (`link` rows are not exported): story 6.

## Out of scope

- Export/import, and whether `link` rows travel in a snapshot (story 6); `prompt`, the help epilog and the README (story
  7).
- Any change to which commands sync documents, to the document summary's keys, to explicit references, tags, blockers,
  statuses or refusals; `terminal.py`, `main.py`, migrations, the schema, the profile, `tests/architecture/test_rules.py`,
  CI; `uv tool install`, `~/.local`, the `brd` repository.
- Reindexing on events `brd` does not reindex on (title changes, close/reopen, `doc restore`, a uuid entity being
  created after a link to it was written).

## For the planner

Three tasks fit, each passing the gates alone:

1. **Parsing and reindexing of cards, issues and comments**: `parse_links` and the target split in `logic/links.py` with
   their unit table; `RefRepo.relink` (adapter, fake, adapter tests); `LinkService.reindex`; the calls in card add/update,
   issue open/update, comment add/delete; the wiring; their use-case rows and the `brd:test_cli_social.py:62-65`
   acceptance row.
2. **Documents**: reindex on sync when the hash is stored; `doc add` reindex and mentions; `doc update` rename mentions;
   `RefRepo.mentioning` (adapter, fake, tests) and the backup scan; the `show` ordering fix; their use-case rows and the
   `brd:test_cli_docs.py:72-77` and scoping acceptance rows.
3. **`--pretty` rendering**: `render_links` with its unit rows; the rendered record on the details and `Thread`; filling
   it in `show` and `list_comments`; the CLI printing it; the rendering rows changed at `test_board.py:851`, `:882`,
   `:906-938`, `:1028` and `test_comments.py`; the `brd:test_pretty.py` and pretty-scoping acceptance rows.

Every new name a test reaches in the same task (`dead-code`): `render_links` lands with task 3, not task 1. Lines up to
140; no `#` comments; `xarch where` before each new file.

Review Focus should weigh: a link to a stem written **before** the document exists (only `doc add`'s mention scan
resolves it); the `show docA` ordering trap with a later-synced `docB`; `reindex` keeping the `explicit` row for a pair
it also links, and `ref remove` keeping the `link` one; a description update dropping links that only a **comment**
holds (it must not: comments are part of the text); stems resolving against the **owner** in another project's
`show`, both for rows and for rendering.


---

# 02.5.5 board: `[[links]]` — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Links written in a card's description, an issue's body, a document's backup and every comment body become
`link` references, rebuilt whenever one of those texts changes, and `show --pretty` / `comment list --pretty` print each
link by its target's title.

**Architecture:** A pure rule (`application/logic/links.py`) parses links, tells an entity id from a stem, and renders a
text against a `target → title` mapping. A new `LinkService` reads the texts and titles through the existing ports and
writes one atomic `RefRepo.relink` per entity; `RefRepo.mentioning` finds the texts that name a stem. `CardService`,
`IssueService`, `CommentService` and `DocumentService` call the `LinkService` at the points the spec's table names. `show`
and `comment list` carry the rendered texts in the answer (`Rendered` on each detail, `Thread.rendered`), and the CLI
prints them.

**Tech Stack:** Python 3.13, `re`, `uuid`, SQLite (`sqlite3` through `SqliteClient`), Typer, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/02-5-5-board-links-17c82cf5.md` (prepended above, verbatim).

## Global Constraints

- Board behaviour is not changed; oddities are ported as they are (design l. 48).
- Same JSON envelope, field names, `error.type`, exit codes, `--pretty` text; JSON `description`, `body`, `content` and
  comment `body` stay as stored (spec "Rendering").
- Nothing new is refused: no new `error.type`, no new `Result` variant, no new exit code. Unresolved links are not stored.
- Schema unchanged: `refs(src_id → entities ON DELETE CASCADE, dst_id, origin CHECK IN ('explicit','link'), PK(src_id,
  dst_id, origin))`. No migration.
- `ref remove` never deletes a `link` row; explicit rows are never touched by reindexing.
- No SQL or file access outside `adapters/` and `platform/`.
- `cli/` imports only controller, contract, kernel, kernel/logic and typer; `no-callbacks` covers domain and logic (no
  function passed as an argument there: no `map(f, ...)`, no `key=` callables in `logic/links.py`).
- No `#` comments in `unlit/` or `tests/`; docstrings state a contract only; no new runtime dependency; lines up to 140.
- No loosening, no baseline, no edit of `tests/architecture/test_rules.py` or the profile.
- Gates after **every** task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all clean.
- Run `uv run xarch where <path>` before creating each new file (both new files were checked: `logic/links.py` is unit
  tier tested by `tests/modules/board/application/logic/test_links.py`; `services/link_service.py` is reached through the
  controller, so it has no test file of its own, as the spec says).
- Do not push, do not run `uv tool install`, do not touch `~/.local`.
- After editing an import list, `uv run ruff check --fix --select I001 <file>` puts it in the order ruff wants.
- Test conventions: `pytest.mark.parametrize` with `pytest.param(..., id=...)`, `brd` origins in ids, no branches in a test
  body, literal ids and the `*_ID` constants of `tests/modules/board/builders.py`.

## Review Focus

1. **A link to a stem written before the document exists** (a card `[[Design Notes]]`, then `doc add docs/design
   notes.md`): only `doc add`'s mention scan resolves it; expected: the card's `refs` lists the new document. Pinned in
   Task 5 (`test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem`, first row, and the acceptance test
   `test_a_stem_resolves_in_the_project_owning_the_text...`).
2. **`show docA` with a `docB` edited on disk and synced after it**: expected `docA`'s `referenced_by` lists `docB`.
   Pinned in Task 5 (`test_showing_a_document_sees_a_link_from_one_synced_after_it` and the acceptance test
   `test_a_document_edited_on_disk_links_without_doc_update...`).
3. **A description update when only a comment holds the link**: expected the `link` row survives, since comments are
   part of the text. Pinned in Task 3 (`test_update_card` row "a link in a comment survives a description update").
4. **A uuid-looking target that is no entity, while a document of that stem exists**: expected unresolved, never tried
   as a stem. Pinned in Task 3 (`test_add_card` row "an unknown id is never read as a stem").
5. **Stems resolving against the owner when `show` is run from another project**, for rows and for rendering: expected
   the owner's document. Pinned in Task 5 (acceptance), Task 6 (`test_show_card` row "a stem rendered against the
   card's owner") and Task 7 (acceptance `test_pretty_show_renders_a_stem_by_the_owning_projects_document...`).

Also pinned: `reindex` keeps the `explicit` row for a pair it also links (Task 3, `test_update_card`), and a refused
update reindexes nothing (Task 3, `test_a_refused_update_reindexes_nothing`).

## File map

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/board/application/logic/links.py` (new) | 1, 6 | `LinkToken`, `parse_links`, `entity_target`, `stem_of`; `render_links` in Task 6 |
| `tests/modules/board/application/logic/test_links.py` (new) | 1, 6 | unit tables |
| `unlit/modules/board/application/ports/ref_repo.py` | 2, 4 | `relink`; `mentioning` |
| `unlit/modules/board/adapters/db_ref_repo.py` | 2, 4 | SQL of both |
| `tests/modules/board/adapters/test_db_ref_repo.py` | 2, 4 | adapter tests on a real SQLite file |
| `tests/fakes/fake_ref_repo.py` | 2, 4 | fake `relink`; fake `mentioning` (constructor gains the issue and comment fakes) |
| `tests/fakes/fake_comment_repo.py` | 4 | `stored` property |
| `unlit/modules/board/application/services/link_service.py` (new) | 3, 5, 6 | `reindex`; `reindex_mentions`; `rendered` |
| `unlit/modules/board/application/services/card_service.py` | 3, 6 | reindex on add/update; fill `rendered` in `show` |
| `unlit/modules/board/application/services/issue_service.py` | 3, 6 | reindex on open/update; fill `rendered` in `show` |
| `unlit/modules/board/application/services/comment_service.py` | 3, 6 | reindex on add/delete; rendered bodies in `list_comments` |
| `unlit/modules/board/application/services/document_service.py` | 5 | reindex on store, on add; mentions on add and rename; sync all before any detail |
| `unlit/modules/board/application/controller.py` | 6 | `Thread(comments, rendered)` |
| `unlit/modules/board/domain/published.py` | 6 | `Rendered`; `rendered` field on the three details |
| `unlit/modules/board/contract/results.py`, `contract/__init__.py` | 6 | `Thread.rendered`; re-export `Rendered` |
| `unlit/bootstrap/app.py`, `tests/modules/board/application/helpers.py` | 3, 4, 5 | wiring |
| `tests/modules/board/builders.py` | 6 | `rendered` on the detail builders; `a_shown_detail`, `a_viewed_detail`, `a_displayed_detail` |
| `unlit/cli/commands/board.py`, `unlit/cli/commands/comments.py` | 7 | print rendered texts |
| use-case tests under `tests/modules/board/application/` | 3, 5, 6 | rows |
| `tests/cli/commands/test_board.py`, `test_comments.py` | 7 | rendering rows |
| `tests/acceptance/test_refs.py` | 3, 5, 7 | end-to-end rows (every link acceptance row lives here, beside the reference helpers it reuses) |

---

### Task 1: Link parsing — `parse_links`, `entity_target`, `stem_of`

**Files:**
- Create: `unlit/modules/board/application/logic/links.py`
- Test: `tests/modules/board/application/logic/test_links.py` (new)

**Interfaces:**
- Consumes: nothing.
- Produces (used by Tasks 3, 5, 6):
  - `LinkToken(target: str, alias: str | None, start: int, end: int)`, frozen dataclass.
  - `parse_links(text: str | None) -> tuple[LinkToken, ...]`
  - `entity_target(target: str) -> str | None` — canonical uuid, or `None` for a stem.
  - `stem_of(target: str) -> str`

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where unlit/modules/board/application/logic/links.py`
Expected: `part: application/logic/ in module 'board'`, `tested by: unit tier: tests/modules/board/application/logic/test_links.py`.

- [ ] **Step 2: Write the failing unit tests**

Create `tests/modules/board/application/logic/test_links.py`:

```python
import pytest

from unlit.modules.board.application.logic.links import LinkToken, entity_target, parse_links, stem_of

C1_ID = "c1c1c1c1-c1c1-4c1c-8c1c-c1c1c1c1c1c1"


@pytest.mark.parametrize("text, links", [
    pytest.param("see [[notes]]", [("notes", None)], id="a stem (brd test_links.py:13)"),
    pytest.param("[[notes#Intro]]", [("notes", None)], id="a heading is dropped (brd test_links.py:14)"),
    pytest.param("[[notes|the notes]]", [("notes", "the notes")], id="an alias (brd test_links.py:15)"),
    pytest.param("[[notes#Intro|the notes]]", [("notes", "the notes")], id="a heading and an alias (brd test_links.py:16)"),
    pytest.param("[[docs/notes.md]]", [("docs/notes.md", None)], id="a path is kept as the target (brd test_links.py:17)"),
    pytest.param("[[ Design Notes ]]", [("Design Notes", None)], id="the target is stripped (brd test_links.py:18)"),
    pytest.param("[[a]] and [[b]] on one line", [("a", None), ("b", None)], id="two links in order (brd test_links.py:19)"),
    pytest.param("[[a [[b]]", [("b", None)], id="no bracket inside, shortest match (brd test_links.py:20)"),
    pytest.param("[[]] [[#only-heading]] [[|alias]]", [], id="an empty target is no link (brd test_links.py:21)"),
    pytest.param("no links here", [], id="plain text (brd test_links.py:22)"),
    pytest.param("", [], id="an empty text (brd test_links.py:23)"),
    pytest.param(None, [], id="no text (brd test_links.py:24)"),
    pytest.param("`[[in inline code]]` but [[out]]", [("out", None)], id="inline code is skipped (brd test_links.py:25)"),
    pytest.param("```\n[[fenced]]\n```\n[[after]]", [("after", None)], id="a backtick fence is skipped (brd test_links.py:26)"),
    pytest.param("~~~\n[[tilde]]\n~~~\n[[after]]", [("after", None)], id="a tilde fence is skipped (brd test_links.py:27)"),
    pytest.param("```\n[[unclosed fence]]", [], id="an unclosed fence runs to the end (brd test_links.py:28)"),
    pytest.param("````\n```\n[[still fenced]]\n````\n[[after]]", [("after", None)],
                 id="a shorter run does not close a longer fence (brd test_links.py:29)"),
    pytest.param("[[a`]]`", [("a`", None)], id="a link starting before an inline span is kept"),
    pytest.param("```python\n[[in]]\n``` trailing\n[[out]]", [("out", None)], id="text after the opening and the closing marker"),
    pytest.param("   ```\n[[in]]\n```\n[[out]]", [("out", None)], id="a fence indented by three spaces"),
    pytest.param("    ```\n[[x]]", [("x", None)], id="four spaces open no fence"),
    pytest.param("~~~\n[[in]]\n```\n[[still]]", [], id="a backtick run does not close a tilde fence"),
    pytest.param("```\n`[[in]]`\n```", [], id="no inline span is looked for inside a fence"),
    pytest.param("[[a]]\r\n```\r\n[[in]]\r\n```\r\n[[b]]", [("a", None), ("b", None)], id="crlf line ends"),
])
def test_parse_links(text, links):
    assert [(token.target, token.alias) for token in parse_links(text)] == links


@pytest.mark.parametrize("text, tokens", [
    pytest.param("x [[notes]] y", (LinkToken("notes", None, 2, 11),), id="the whole link is covered (brd test_links.py:36)"),
    pytest.param("[[a]] [[b|B]]", (LinkToken("a", None, 0, 5), LinkToken("b", "B", 6, 13)), id="each link its own span"),
    pytest.param("[[a| ]]", (LinkToken("a", None, 0, 7),), id="an alias of spaces is no alias"),
])
def test_a_link_knows_where_it_starts_and_ends(text, tokens):
    assert parse_links(text) == tokens


@pytest.mark.parametrize("target, entity_id", [
    pytest.param(C1_ID, C1_ID, id="a canonical uuid (brd test_refs.py:17)"),
    pytest.param(C1_ID.upper(), C1_ID, id="an upper-case uuid (brd test_refs.py:20)"),
    pytest.param(C1_ID.replace("-", ""), C1_ID, id="a uuid without dashes"),
    pytest.param("{" + C1_ID + "}", C1_ID, id="a braced uuid"),
    pytest.param("urn:uuid:" + C1_ID, C1_ID, id="a urn uuid"),
    pytest.param("not-a-uuid", None, id="anything else names a stem"),
])
def test_entity_target(target, entity_id):
    assert entity_target(target) == entity_id


@pytest.mark.parametrize("target, stem", [
    pytest.param("design notes", "design notes", id="a stem as it is (brd test_refs.py:24)"),
    pytest.param("Design Notes.md", "Design Notes", id="a .md suffix removed (brd test_refs.py:26)"),
    pytest.param("docs/design notes.MD", "design notes", id="the part after the last slash, an upper-case suffix (brd test_refs.py:28)"),
    pytest.param("a/b/c", "c", id="only the last part"),
    pytest.param("notes .md", "notes", id="stripped after the suffix is removed"),
    pytest.param("notes.markdown", "notes.markdown", id="another suffix is kept"),
])
def test_stem_of(target, stem):
    assert stem_of(target) == stem
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/board/application/logic/test_links.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.board.application.logic.links'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/board/application/logic/links.py`:

```python
import re
import uuid
from dataclasses import dataclass

_LINK = re.compile(r"\[\[([^\[\]\n]+?)\]\]")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")


@dataclass(frozen=True)
class LinkToken:
    """One `[[...]]` link of a text: its target, the part before the first `|` with everything from its first `#` on
    dropped, stripped; its alias, the part after the first `|`, stripped, `None` when there is none or it is empty; and
    where it starts and ends, `text[start:end]` being the whole link."""

    target: str
    alias: str | None
    start: int
    end: int


def parse_links(text: str | None) -> tuple[LinkToken, ...]:
    """The links of `text`, in order: each shortest `[[...]]` holding no `[`, `]` or newline whose target is not empty,
    unless it starts inside code: a fenced block (from a line opening with up to three spaces then three or more
    backticks or tildes, through the next line opening with a run of the same character at least as long, or else to
    the end) or, outside a fence, a span between two backticks on one line. `None` and `""` hold none."""
    if not text:
        return ()
    spans = _code_spans(text)
    kept = (match for match in _LINK.finditer(text) if not any(start <= match.start() < end for start, end in spans))
    tokens = (_token(match) for match in kept)
    return tuple(token for token in tokens if token is not None)


def entity_target(target: str) -> str | None:
    """The entity id a link target names: the canonical form (lower case, with dashes) of `target` when it reads as a
    UUID in any spelling Python's `uuid.UUID` accepts; `None` when it does not, the target then naming a document by
    its stem."""
    try:
        return str(uuid.UUID(target))
    except ValueError:
        return None


def stem_of(target: str) -> str:
    """The document stem a link target names: the part after its last `/`, a trailing `.md` in any case removed, then
    stripped."""
    name = target.rsplit("/", 1)[-1]
    return (name[:-3] if name.lower().endswith(".md") else name).strip()


def _token(match: re.Match[str]) -> LinkToken | None:
    target, _, alias = match.group(1).partition("|")
    target = target.partition("#")[0].strip()
    if not target:
        return None
    return LinkToken(target, alias.strip() or None, match.start(), match.end())


def _code_spans(text: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    offset, fence, fence_start = 0, None, 0
    for line in text.splitlines(keepends=True):
        match = _FENCE.match(line)
        if fence is None and match:
            fence, fence_start = match.group(1), offset
        elif fence is None:
            spans += [(offset + inline.start(), offset + inline.end()) for inline in _INLINE_CODE.finditer(line)]
        elif match and match.group(1)[0] == fence[0] and len(match.group(1)) >= len(fence):
            spans.append((fence_start, offset + len(line)))
            fence = None
        offset += len(line)
    return spans if fence is None else [*spans, (fence_start, len(text))]
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/board/application/logic/test_links.py -q`
Expected: PASS (all rows).

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean. If `xarch check --strict` reports `links.py` under `no-callbacks`, the cause is a function passed as an
argument: keep the generator expressions exactly as written above.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/board/application/logic/links.py tests/modules/board/application/logic/test_links.py
git commit -m "feat: board link parsing, a link's target read as an entity id or a document stem"
```

---

### Task 2: `RefRepo.relink` — one atomic rebuild of an entity's `link` rows

**Files:**
- Modify: `unlit/modules/board/application/ports/ref_repo.py`
- Modify: `unlit/modules/board/adapters/db_ref_repo.py`
- Modify: `tests/fakes/fake_ref_repo.py`
- Test: `tests/modules/board/adapters/test_db_ref_repo.py`

**Interfaces:**
- Consumes: nothing new.
- Produces (used by Task 3): `RefRepo.relink(src_id: str, dst_ids: Sequence[str]) -> None`; `FakeRefRepo.relink` with the
  same signature, raising `ValueError` on an id given twice.

- [ ] **Step 1: Write the failing adapter tests**

Append to `tests/modules/board/adapters/test_db_ref_repo.py`:

```python
def test_relink_replaces_only_the_link_rows_of_its_source(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    _link(path, C1.id, GHOST)
    _link(path, C2.id, C1.id)
    repo.relink(C1.id, (C2.id, IA.id))
    assert _rows(path) == [(C1.id, IA.id, "link"), (C1.id, C2.id, "explicit"), (C1.id, C2.id, "link"), (C2.id, C1.id, "link")]


def test_relink_twice_gives_the_same_rows(repo: DbRefRepo, path: Path):
    repo.relink(C1.id, (C2.id,))
    repo.relink(C1.id, (C2.id,))
    assert _rows(path) == [(C1.id, C2.id, "link")]


def test_relink_with_no_target_only_deletes(repo: DbRefRepo, path: Path):
    repo.add(C1.id, C2.id)
    _link(path, C1.id, C2.id)
    repo.relink(C1.id, ())
    assert _rows(path) == [(C1.id, C2.id, "explicit")]


def test_relink_given_an_id_twice_raises_keeps_the_old_rows_and_leaves_no_lock(repo: DbRefRepo, path: Path):
    _link(path, C1.id, GHOST)
    with pytest.raises(sqlite3.IntegrityError, match="UNIQUE"):
        repo.relink(C1.id, (C2.id, C2.id))
    repo.add(C2.id, C1.id)
    assert _rows(path) == [(C1.id, GHOST, "link"), (C2.id, C1.id, "explicit")]


def test_relink_from_an_id_that_is_no_entity_raises_and_stores_nothing(repo: DbRefRepo, path: Path):
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        repo.relink(GHOST, (C1.id,))
    assert _rows(path) == []
```

(`_rows` orders by `src_id, dst_id, origin`; `IA.id` is `9a9a...`, which sorts before `c2c2...`.)

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: FAIL — `AttributeError: 'DbRefRepo' object has no attribute 'relink'`.

- [ ] **Step 3: Add the port method**

In `unlit/modules/board/application/ports/ref_repo.py`, replace the first line `from typing import Protocol` with:

```python
from collections.abc import Sequence
from typing import Protocol
```

and add this method after `remove`:

```python
    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        """In one atomic step, delete every `link` reference from the entity whose id is `src_id` and store one `link`
        reference from it to each id of `dst_ids`; its `explicit` references are untouched. A refused row (an id given
        twice, a `src_id` that is no entity while an id is to be stored) stores nothing, keeps the old rows and raises."""
        ...
```

- [ ] **Step 4: Implement it in the adapter**

Replace the whole of `unlit/modules/board/adapters/db_ref_repo.py` with:

```python
from collections.abc import Sequence

from unlit.modules.board.domain.published import Reference
from unlit.platform.sql.client import SqliteClient

_ADD = "INSERT OR IGNORE INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'explicit')"
_REMOVE = "DELETE FROM refs WHERE src_id = ? AND dst_id = ? AND origin = 'explicit'"
_UNLINK = "DELETE FROM refs WHERE src_id = ? AND origin = 'link'"
_LINK = "INSERT INTO refs (src_id, dst_id, origin) VALUES (?, ?, 'link')"
_ENDS = (
    "SELECT refs.{end} AS id, entities.kind AS kind, COALESCE(cards.title, issues.title, documents.title) AS title, "
    "refs.origin AS origin FROM refs LEFT JOIN entities ON entities.id = refs.{end} "
    "LEFT JOIN cards ON cards.id = refs.{end} LEFT JOIN issues ON issues.id = refs.{end} "
    "LEFT JOIN documents ON documents.id = refs.{end} WHERE refs.{start} = ? ORDER BY refs.origin, refs.{end}"
)
_OUTGOING = _ENDS.format(start="src_id", end="dst_id")
_INCOMING = _ENDS.format(start="dst_id", end="src_id")


class DbRefRepo:
    def __init__(self, client: SqliteClient) -> None:
        self._client = client

    def add(self, src_id: str, dst_id: str) -> None:
        self._write((_ADD, [(src_id, dst_id)]))

    def remove(self, src_id: str, dst_id: str) -> None:
        self._write((_REMOVE, [(src_id, dst_id)]))

    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        self._write((_UNLINK, [(src_id,)]), (_LINK, [(src_id, dst_id) for dst_id in dst_ids]))

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_OUTGOING, entity_id)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        return self._ends(_INCOMING, entity_id)

    def _ends(self, sql: str, entity_id: str) -> tuple[Reference, ...]:
        with self._client.connect() as connection:
            rows = connection.execute(sql, (entity_id,)).fetchall()
        return tuple(Reference(id=row["id"], kind=row["kind"], title=row["title"], origin=row["origin"]) for row in rows)

    def _write(self, *steps: tuple[str, Sequence[tuple[str, ...]]]) -> None:
        with self._client.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            try:
                for statement, rows in steps:
                    connection.executemany(statement, rows)
                connection.commit()
            except BaseException:
                connection.rollback()
                raise
```

- [ ] **Step 5: Implement it in the fake**

In `tests/fakes/fake_ref_repo.py`, change the first import line to:

```python
from collections.abc import Iterable, Mapping, Sequence
```

and add after `remove`:

```python
    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        if len(set(dst_ids)) < len(dst_ids):
            raise ValueError(f"a link target is given twice for {src_id}")
        kept = {row for row in self._cards.refs if row[0] != src_id or row[2] != "link"}
        self._cards.refs = kept | {(src_id, dst_id, "link") for dst_id in dst_ids}
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: PASS (the four existing `add`/`remove` tests too: `_write` keeps their shape).

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/board/application/ports/ref_repo.py unlit/modules/board/adapters/db_ref_repo.py tests/fakes/fake_ref_repo.py \
        tests/modules/board/adapters/test_db_ref_repo.py
git commit -m "feat: board references, relink rebuilding an entity's link rows in one atomic step"
```

---

### Task 3: Reindexing cards, issues and comments — `LinkService.reindex`

**Files:**
- Create: `unlit/modules/board/application/services/link_service.py`
- Modify: `unlit/modules/board/application/services/card_service.py` (constructor, `add`, `update`)
- Modify: `unlit/modules/board/application/services/issue_service.py` (constructor, `open`, `update`)
- Modify: `unlit/modules/board/application/services/comment_service.py` (constructor, `add`, `delete`)
- Modify: `unlit/bootstrap/app.py:57-74`
- Modify: `tests/modules/board/application/helpers.py:62-72`
- Test: `tests/modules/board/application/test_add_card.py`, `test_update_card.py`, `test_open_issue.py`,
  `test_update_issue.py`, `test_add_comment.py`, `test_delete_comment.py`, `test_delete_card.py`
- Test: `tests/acceptance/test_refs.py`

**Interfaces:**
- Consumes: `parse_links`, `entity_target`, `stem_of` (Task 1); `RefRepo.relink` (Task 2); `decoded` from
  `application/logic/document_content.py`.
- Produces:
  - `LinkService(cards: CardRepo, issues: IssueRepo, comments: CommentRepo, documents: DocumentRepo, backups: DocumentBackups, refs: RefRepo)`
  - `LinkService.reindex(entity_id: str) -> None`
  - private helpers later tasks reuse: `_own_text(entity_id) -> str | None`, `_document_text(document_id) -> str`,
    `_resolved(target, owner, graph) -> str | None`.
  - Constructors, with `links: LinkService` added **last**:
    `IssueService(issues, cards, current, clock, ids, comments, refs, links)`,
    `CommentService(comments, cards, current, clock, ids, author, links)`,
    `CardService(repo, current, clock, ids, issues, comments, documents, refs, links)`.
  - `wired(...)` builds the `FakeIssueRepo` once, as the local `filed`, and the `LinkService` as the local `linker`.

- [ ] **Step 1: Write the failing use-case rows — add card**

In `tests/modules/board/application/test_add_card.py`, add `DA_ID` and `a_doc` to the `tests.modules.board.builders`
import (keep it sorted: `DA_ID` after `D1_ID`, `a_doc` after `a_detail`), and below `BY_K2 = ...` add:

```python
LINKED = f"see [[{C2_ID}]], [[notes]] and [[nowhere]]"
LINK_C2 = Reference(C2_ID, "card", "Second", "link")
LINK_D1 = Reference(D1_ID, "document", "notes", "link")
GHOST_STEM = ((HOME.id, a_doc(source_path=f"docs/{GHOST}.md")),)
```

Append these rows to the `test_add_card` table, after the row with `id="the detail answers its references"`:

```python
    pytest.param({"cards": ((HOME.id, C2),), "documents": ((HOME.id, a_doc()),)}, AddCard(HERE, "My card", LINKED, None, ()),
                 Added(a_detail(replace(NEW, description=LINKED), refs=(LINK_C2, LINK_D1))),
                 id="a card and a stem are linked, a link to nothing is not stored (brd test_refs.py:37, test_core.py:647)"),
    pytest.param({"cards": ((AWAY.id, F1),)}, AddCard(HERE, "My card", f"[[{F1_ID}]]", None, ()),
                 Added(a_detail(replace(NEW, description=f"[[{F1_ID}]]"), refs=(Reference(F1_ID, "card", "Far", "link"),))),
                 id="an id resolves in any project (brd test_project_scope.py:790)"),
    pytest.param({"documents": ((AWAY.id, a_doc(DA_ID)),)}, AddCard(HERE, "My card", "[[notes]]", None, ()),
                 Added(a_detail(replace(NEW, description="[[notes]]"))),
                 id="a stem only another project has resolves to nothing (brd test_project_scope.py:808)"),
    pytest.param({"documents": GHOST_STEM}, AddCard(HERE, "My card", f"[[{GHOST}]]", None, ()),
                 Added(a_detail(replace(NEW, description=f"[[{GHOST}]]"))), id="an unknown id is never read as a stem (brd refs.py:24)"),
    pytest.param({"cards": ((HOME.id, C2),)}, AddCard(HERE, "My card", f"`[[{C2_ID}]]`", None, ()),
                 Added(a_detail(replace(NEW, description=f"`[[{C2_ID}]]`"))), id="a link in inline code is not stored"),
```

- [ ] **Step 2: Write the failing use-case rows — update card**

In `tests/modules/board/application/test_update_card.py`:
- change `from tests.modules.board.application.helpers import controller` to
  `from tests.modules.board.application.helpers import controller, wired`;
- add `C2_ID` (after `C1_ID`) and `a_comment` (after `a_card`) to the builders import;
- below `P1_ENTRY = ...` add:

```python
C2 = a_card(id=C2_ID, title="Second")
LINK_C2 = Reference(C2_ID, "card", "Second", "link")
BOTH_TO_C2 = ((C1_ID, C2_ID, "explicit"), (C1_ID, C2_ID, "link"))
ON_C1 = a_comment(entity_id=C1_ID, body=f"see [[{C2_ID}]]")
```

Append these rows to the `test_update_card` table, after the row with `id="the detail answers its references"`:

```python
    pytest.param({"cards": _home(C1, C2), "refs": BOTH_TO_C2}, _update(C1_ID, description="plain"),
                 Updated(replace(_stamped(C1, description="plain"), refs=(Reference(C2_ID, "card", "Second", "explicit"),))),
                 id="a link taken out drops its row, the explicit one kept (brd test_core.py:653, test_refs.py:53)"),
    pytest.param({"cards": _home(C1, C2)}, _update(C1_ID, description=f"[[{C2_ID}]]"),
                 Updated(replace(_stamped(C1, description=f"[[{C2_ID}]]"), refs=(LINK_C2,))), id="a new description's link is stored"),
    pytest.param({"cards": _home(C1)}, _update(C1_ID, description=f"[[{C1_ID}]]"), Updated(_stamped(C1, description=f"[[{C1_ID}]]")),
                 id="a link to itself is not stored (brd test_refs.py:62)"),
    pytest.param({"cards": _home(C1, C2), "refs": ((C1_ID, C2_ID, "link"),)}, _update(C1_ID, description=""),
                 Updated(_stamped(C1, description="")), id="an emptied description drops its links"),
    pytest.param({"cards": _home(C1), "refs": ((C1_ID, GHOST, "link"),)}, _update(C1_ID, "New"),
                 Updated(replace(_stamped(C1, title="New"), refs=(Reference(GHOST, None, None, "link"),))),
                 id="a title-only update reindexes nothing, a stale row is kept"),
    pytest.param({"cards": _home(C1, C2), "comments": (ON_C1,)}, _update(C1_ID, description="plain"),
                 Updated(replace(_stamped(C1, description="plain"), comments=(ON_C1,), refs=(LINK_C2,))),
                 id="a link in a comment survives a description update"),
    pytest.param({"cards": _home(C1, C2)}, _update(C1_ID, description=f"[[{C2_ID}]] and [[{C2_ID}|again]]"),
                 Updated(replace(_stamped(C1, description=f"[[{C2_ID}]] and [[{C2_ID}|again]]"), refs=(LINK_C2,))),
                 id="a target linked twice is stored once"),
    pytest.param({"cards": _home(C1, C2)}, _update(C1_ID, description=f"[[{C2_ID.upper()}]]"),
                 Updated(replace(_stamped(C1, description=f"[[{C2_ID.upper()}]]"), refs=(LINK_C2,))),
                 id="an upper-case id resolves to its card (brd test_refs.py:20)"),
```

and append this test at the end of the file:

```python
def test_a_refused_update_reindexes_nothing():
    wiring = wired(cards=_home(C1, C2), refs=((C1_ID, GHOST, "link"),))
    wiring.board.update(_update(C1_ID, description=f"[[{C2_ID}]]", status="blocked"))
    assert wiring.refs.stored == {(C1_ID, GHOST, "link")}
```

- [ ] **Step 3: Write the failing use-case rows — open and update issue**

In `tests/modules/board/application/test_open_issue.py`, append to the `test_open_issue` table after its last row
(`id="outside wins over a bad ref"`):

```python
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "Grammar ambiguity", f"about [[{C1_ID}]]", ()),
                 Opened(an_issue_detail(replace(NEW, body=f"about [[{C1_ID}]]"), refs=(Reference(C1_ID, "card", "Work", "link"),))),
                 id="a body's link is the issue's reference (brd issues.py:103)"),
    pytest.param({"cards": ((HOME.id, C1),)}, OpenIssue(HERE, "Grammar ambiguity", f"about [[{C1_ID}]]", (), (C1_ID,)),
                 Opened(an_issue_detail(replace(NEW, body=f"about [[{C1_ID}]]"),
                                        refs=(Reference(C1_ID, "card", "Work", "explicit"), Reference(C1_ID, "card", "Work", "link")))),
                 id="an explicit and a link reference to one card, side by side"),
```

In `tests/modules/board/application/test_update_issue.py`, append to the main table (the one of `test_update_issue`)
after its last row:

```python
    pytest.param({**_home(), "cards": ((HOME.id, C1),)}, UpdateIssue(HERE, I1_ID, None, f"see [[{C1_ID}]]"),
                 Revised(an_issue_detail(replace(I1, body=f"see [[{C1_ID}]]", updated_at=LATER),
                                         refs=(Reference(C1_ID, "card", "Work", "link"),))),
                 id="a new body's links become its refs (brd test_issues.py:44)"),
    pytest.param({**_home(replace(I1, body=f"see [[{C1_ID}]]")), "cards": ((HOME.id, C1),)}, UpdateIssue(HERE, I1_ID, "Renamed", None),
                 Revised(an_issue_detail(replace(I1, title="Renamed", body=f"see [[{C1_ID}]]", updated_at=LATER))),
                 id="a title-only update reindexes nothing"),
```

(`Reference`, `replace`, `C1`, `LATER` are already imported or defined in both files; `Opened` is imported in
`test_open_issue.py`.)

- [ ] **Step 4: Write the failing use-case tests — comments and delete**

In `tests/modules/board/application/test_add_comment.py`, add `a_doc` (after `a_detail`) to the builders import and
`Reference` (after `Outside`) to the contract import, then append:

```python
@pytest.mark.parametrize("given, entity_id, body, refs", [
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2))}, C1_ID, f"see [[{C2_ID}]]", (Reference(C2_ID, "card", "Other", "link"),),
                 id="a comment's link is its card's reference (brd test_comments.py:44)"),
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, C2)), "refs": ((C1_ID, C2_ID, "explicit"),)}, C1_ID, f"see [[{C2_ID}]]",
                 (Reference(C2_ID, "card", "Other", "explicit"), Reference(C2_ID, "card", "Other", "link")),
                 id="beside an explicit one for the same target"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((HOME.id, a_doc()),)}, C1_ID, "read [[Notes]]",
                 (Reference(D1_ID, "document", "notes", "link"),), id="a stem in another ascii case"),
    pytest.param({"cards": ((HOME.id, C2),), "issues": ((HOME.id, I1),)}, I1_ID, f"see [[{C2_ID}]]",
                 (Reference(C2_ID, "card", "Other", "link"),), id="a comment's link is its issue's reference"),
])
def test_a_comments_links_become_its_entitys_references(given, entity_id, body, refs):
    board = controller(**given)
    board.add_comment(AddComment(HERE, entity_id, body, "bob"))
    assert board.show(ShowCard(HERE, entity_id)).detail.refs == refs
```

In `tests/modules/board/application/test_delete_comment.py`, replace the builders import line and the contract import
line with:

```python
from tests.modules.board.builders import (
    AWAY,
    C1_ID,
    C2_ID,
    F1_ID,
    HOME,
    I1_ID,
    LATER,
    M1_ID,
    M2_ID,
    MA_ID,
    a_card,
    a_comment,
    a_detail,
    an_issue_value,
)
from unlit.modules.board.contract import (
    DeleteComment,
    Erased,
    ListComments,
    Outside,
    Overseas,
    Reference,
    ShowCard,
    Shown,
    Thread,
    Unheard,
)
```

and append:

```python
C2 = a_card(id=C2_ID, title="Other")
LINKS_C2 = a_comment(id=M1_ID, body=f"see [[{C2_ID}]]")
ALSO_C2 = a_comment(id=M2_ID, body=f"and [[{C2_ID}]]", created_at=LATER)


@pytest.mark.parametrize("comments, refs", [
    pytest.param((LINKS_C2,), (), id="the only comment linking a card takes its reference with it (brd test_comments.py:50)"),
    pytest.param((LINKS_C2, ALSO_C2), (Reference(C2_ID, "card", "Other", "link"),), id="another comment still linking it keeps it"),
])
def test_deleting_a_comment_reindexes_its_entity(comments, refs):
    board = controller(cards=((HOME.id, C1), (HOME.id, C2)), comments=comments, refs=((C1_ID, C2_ID, "link"),))
    board.delete_comment(DeleteComment(HERE, M1_ID))
    assert board.show(ShowCard(HERE, C1_ID)).detail.refs == refs
```

In `tests/modules/board/application/test_delete_card.py`, add `UpdateCard` to the contract import (in sorted place,
after `Shown` and any other `S…`/`U…` name before it), then append:

```python
def test_a_deleted_card_leaves_no_link_to_it_brd_test_refs_py_95():
    board = controller(cards=((HOME.id, C1), (HOME.id, P1)))
    board.update(UpdateCard(HERE, C1_ID, None, f"see [[{P1_ID}]]", None, None, False))
    board.delete(DeleteCard(HERE, P1_ID, False))
    assert board.show(ShowCard(HERE, C1_ID)).detail.refs == ()


def test_a_deleted_document_leaves_no_link_from_a_card_naming_its_stem_brd_test_documents_py_250():
    board = controller(cards=((HOME.id, C1),), documents=((HOME.id, a_doc()),))
    board.update(UpdateCard(HERE, C1_ID, None, "see [[notes]]", None, None, False))
    board.delete(DeleteCard(HERE, D1_ID, False))
    assert board.show(ShowCard(HERE, C1_ID)).detail.refs == ()
```

- [ ] **Step 5: Write the failing acceptance tests**

Append to `tests/acceptance/test_refs.py`:

```python
def test_a_description_link_is_a_link_reference_brd_test_cli_social_py_62(client, home):
    b = _card(client, "B")
    a = _data(client(["add", "--title", "A", "--description", f"depends on [[{b}]]"]))["id"]
    assert _data(client(["show", a]))["refs"] == [_entry(b, "card", "B", "link")]


def test_an_issue_body_and_a_comment_link_their_targets(client, home):
    a, b = _card(client, "A"), _card(client, "B")
    issue = _data(client(["issue", "open", "--title", "Q", "--body", f"about [[{a}]]"]))["id"]
    _data(client(["comment", "add", a, f"see [[{b}]]", "--author", "me"]))
    assert (_data(client(["show", issue]))["refs"], _data(client(["show", b]))["referenced_by"]) == (
        [_entry(a, "card", "A", "link")], [_entry(a, "card", "A", "link")])
```

- [ ] **Step 6: Run the new tests to verify they fail**

Run: `uv run pytest tests/modules/board/application tests/acceptance/test_refs.py -q`
Expected: FAIL — the new rows answer `refs=()` where a `link` reference is expected (no reindexing yet). The rows
expecting `()` and `test_a_refused_update_reindexes_nothing` may already pass.

- [ ] **Step 7: Write `LinkService`**

Run: `uv run xarch where unlit/modules/board/application/services/link_service.py` (expected: `application/services/`).
Create `unlit/modules/board/application/services/link_service.py`:

```python
from collections.abc import Mapping

from unlit.modules.board.application.logic.document_content import decoded
from unlit.modules.board.application.logic.links import entity_target, parse_links, stem_of
from unlit.modules.board.application.ports.card_repo import CardRepo
from unlit.modules.board.application.ports.comment_repo import CommentRepo
from unlit.modules.board.application.ports.document_backups import DocumentBackups
from unlit.modules.board.application.ports.document_repo import DocumentRepo
from unlit.modules.board.application.ports.issue_repo import IssueRepo
from unlit.modules.board.application.ports.ref_repo import RefRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Owner


class LinkService:
    def __init__(self, cards: CardRepo, issues: IssueRepo, comments: CommentRepo, documents: DocumentRepo,
                 backups: DocumentBackups, refs: RefRepo) -> None:
        self._cards = cards
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._backups = backups
        self._refs = refs

    def reindex(self, entity_id: str) -> None:
        """Rebuild the `link` references of the entity whose id is `entity_id` from its own text (a card's description,
        an issue's body, a document's backup) and the body of each of its comments, in one atomic step: one per
        distinct entity they link to, an id naming an entity of any project and a stem a document of the project owning
        the entity, the entity itself and every link resolving to nothing left out; its `explicit` references are
        untouched."""
        owner, graph = self._cards.owner(entity_id), self._cards.graph()
        texts = (self._own_text(entity_id), *(comment.body for comment in self._comments.on(entity_id)))
        targets = {self._resolved(token.target, owner, graph) for text in texts for token in parse_links(text)}
        self._refs.relink(entity_id, tuple(sorted(target for target in targets if target is not None and target != entity_id)))

    def _own_text(self, entity_id: str) -> str | None:
        card = self._cards.get(entity_id)
        if card is not None:
            return card.description
        issue = self._issues.get(entity_id)
        if issue is not None:
            return issue.body
        return self._document_text(entity_id)

    def _document_text(self, document_id: str) -> str:
        backup = self._backups.read(document_id)
        return "" if backup is None else decoded(backup)

    def _resolved(self, target: str, owner: Owner | None, graph: Mapping[str, Node]) -> str | None:
        entity_id = entity_target(target)
        if entity_id is not None:
            return entity_id if entity_id in graph else None
        document = None if owner is None else self._documents.named(owner.id, stem_of(target))
        return None if document is None else document.id
```

- [ ] **Step 8: Call it from the card, issue and comment services**

In `unlit/modules/board/application/services/card_service.py`:
- add `from unlit.modules.board.application.services.link_service import LinkService` after the
  `issue_service` import;
- the constructor becomes:

```python
    def __init__(self, repo: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource, issues: IssueService,
                 comments: CommentRepo, documents: DocumentService, refs: RefRepo, links: LinkService) -> None:
        self._repo = repo
        self._current = current
        self._clock = clock
        self._ids = ids
        self._issues = issues
        self._comments = comments
        self._documents = documents
        self._refs = refs
        self._links = links
```

- in `add`, replace `self._repo.add(project.id, card, blocked_by)` with:

```python
        self._repo.add(project.id, card, blocked_by)
        if description:
            self._links.reindex(card.id)
```

- in `update`, replace the two lines `if changes:` / `self._repo.update(...)` with:

```python
        if changes:
            self._repo.update(card_id, {**changes, "updated_at": self._clock.now().isoformat()})
        if description is not None:
            self._links.reindex(card_id)
```

In `unlit/modules/board/application/services/issue_service.py`:
- add `from unlit.modules.board.application.services.link_service import LinkService` after the `ports.ref_repo` import;
- the constructor becomes:

```python
    def __init__(self, issues: IssueRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 comments: CommentRepo, refs: RefRepo, links: LinkService) -> None:
        self._issues = issues
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._comments = comments
        self._refs = refs
        self._links = links
```

- in `open`, replace `self._issues.open(project.id, issue, card_ids, ref_ids)` with:

```python
        self._issues.open(project.id, issue, card_ids, ref_ids)
        if body:
            self._links.reindex(issue.id)
```

- in `update`, replace the two lines `if changes:` / `self._issues.update(...)` with:

```python
        if changes:
            self._issues.update(issue_id, {**changes, "updated_at": self._clock.now().isoformat()})
        if body is not None:
            self._links.reindex(issue_id)
```

In `unlit/modules/board/application/services/comment_service.py`:
- add `from unlit.modules.board.application.services.link_service import LinkService` after the `ports.current_project`
  import;
- the constructor becomes:

```python
    def __init__(self, comments: CommentRepo, cards: CardRepo, current: CurrentProject, clock: Clock, ids: IdSource,
                 author: str | None, links: LinkService) -> None:
        self._comments = comments
        self._cards = cards
        self._current = current
        self._clock = clock
        self._ids = ids
        self._author = author
        self._links = links
```

- in `add`, replace `self._comments.add(comment)` with:

```python
        self._comments.add(comment)
        self._links.reindex(entity_id)
```

- in `delete`, replace `self._comments.delete(comment_id)` with:

```python
        self._comments.delete(comment_id)
        self._links.reindex(comment.entity_id)
```

- [ ] **Step 9: Wire it**

In `tests/modules/board/application/helpers.py`, add
`from unlit.modules.board.application.services.link_service import LinkService` after the `issue_service` import, and
replace the body of `wired` from `repo = FakeCardRepo(...)` through `card_service = CardService(...)` with:

```python
    repo = FakeCardRepo(owners, cards, edges, others)
    project, clock, source = FakeCurrentProject(current, roots), FakeClock(now), FakeIdSource(*ids)
    notes, filed = FakeCommentRepo(comments), FakeIssueRepo(repo, issues)
    papers, files, kept = FakeDocumentRepo(repo, documents), FakeSourceFiles(sources, links), FakeDocumentBackups(backups)
    labels, references = FakeTagRepo(repo, tags), FakeRefRepo(repo, refs)
    linker = LinkService(repo, filed, notes, papers, kept, references)
    issue_service = IssueService(filed, repo, project, clock, source, notes, references, linker)
    comment_service = CommentService(notes, repo, project, clock, source, author, linker)
    document_service = DocumentService(papers, files, kept, project, clock, source, repo, labels, references)
    card_service = CardService(repo, project, clock, source, issue_service, notes, document_service, references, linker)
```

(the `tag_service`, `board` and `return` lines after it stay as they are).

In `unlit/bootstrap/app.py`, add `from unlit.modules.board.application.services.link_service import LinkService` after
the `issue_service` import, and replace the lines from `cards = DbCardRepo(store)` through `service = CardService(...)`
with:

```python
    cards = DbCardRepo(store)
    current = ProjectsCurrentProject(projects)
    comments = DbCommentRepo(store)
    refs = DbRefRepo(store)
    filed, papers = DbIssueRepo(store), DbDocumentRepo(store)
    kept = BoardDocumentBackups(files, settings.data_dir / "docs")
    links = LinkService(cards, filed, comments, papers, kept, refs)
    issues = IssueService(filed, cards, current, SystemClock(), RandomIds(), comments, refs, links)
    notes = CommentService(comments, cards, current, SystemClock(), RandomIds(), settings.author, links)
    labels = DbTagRepo(store)
    documents = DocumentService(papers, LocalSourceFiles(files), kept, current, SystemClock(), RandomIds(), cards, labels, refs)
    service = CardService(cards, current, SystemClock(), RandomIds(), issues, comments, documents, refs, links)
```

- [ ] **Step 10: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/board/application tests/acceptance/test_refs.py -q`
Expected: PASS.

- [ ] **Step 11: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/board/application/services/link_service.py unlit/modules/board/application/services/card_service.py \
        unlit/modules/board/application/services/issue_service.py unlit/modules/board/application/services/comment_service.py \
        unlit/bootstrap/app.py tests/modules/board/application tests/acceptance/test_refs.py
git commit -m "feat: board links, a card's description, an issue's body and every comment reindexed into link references"
```

---

### Task 4: `RefRepo.mentioning` — the texts of a project that name a stem

**Files:**
- Modify: `unlit/modules/board/application/ports/ref_repo.py`
- Modify: `unlit/modules/board/adapters/db_ref_repo.py`
- Modify: `tests/fakes/fake_ref_repo.py`, `tests/fakes/fake_comment_repo.py`
- Modify: `tests/modules/board/application/helpers.py` (the `FakeRefRepo(...)` call)
- Test: `tests/modules/board/adapters/test_db_ref_repo.py`

**Interfaces:**
- Consumes: `wired`'s local `filed` (Task 3).
- Produces (used by Task 5): `RefRepo.mentioning(project_id: str, stem: str) -> tuple[str, ...]`;
  `FakeRefRepo(cards: FakeCardRepo, issues: FakeIssueRepo, comments: FakeCommentRepo, refs=())`;
  `FakeCommentRepo.stored -> tuple[Comment, ...]`.

- [ ] **Step 1: Write the failing adapter tests**

In `tests/modules/board/adapters/test_db_ref_repo.py`, add the import
`from unlit.modules.board.adapters.db_comment_repo import DbCommentRepo` after the `db_card_repo` import, change the
`published` import to `from unlit.modules.board.domain.published import Card, Comment, Document, Issue, Owner, Reference`,
and below `TO_C2 = ...` add:

```python
K1_ID = "f1f1f1f1-f1f1-4f1f-8f1f-f1f1f1f1f1f1"
K2_ID = "f2f2f2f2-f2f2-4f2f-8f2f-f2f2f2f2f2f2"
KA_ID = "fafafafa-fafa-4faf-8faf-fafafafafafa"
I1_ID = "91919191-9191-4919-8919-919191919191"


def _described(card_id: str, description: str) -> Card:
    return Card(id=card_id, title="t", description=description, status="todo", parent_id=None, created_at=STAMP, updated_at=STAMP)


def _said(comment_id: str, entity_id: str, body: str) -> Comment:
    return Comment(id=comment_id, entity_id=entity_id, author="me", body=body, created_at=STAMP)
```

Append:

```python
def test_mentioning_finds_each_card_issue_and_commented_entity_of_its_project_once(repo: DbRefRepo, client: SqliteClient):
    cards, comments = DbCardRepo(client), DbCommentRepo(client)
    cards.add(HOME.id, _described(K1_ID, "see [[Notes]]"))
    cards.add(AWAY.id, _described(KA_ID, "see [[notes]]"))
    DbIssueRepo(client).open(HOME.id, Issue(id=I1_ID, title="q", body="read notes", status="open", close_reason=None,
                                            created_at=STAMP, updated_at=STAMP))
    comments.add(_said("e7e7e7e7-e7e7-4e7e-8e7e-e7e7e7e7e7e7", C2.id, "about NOTES"))
    comments.add(_said("e8e8e8e8-e8e8-4e8e-8e8e-e8e8e8e8e8e8", K1_ID, "notes again"))
    comments.add(_said("eaeaeaea-eaea-4eae-8eae-eaeaeaeaeaea", IA.id, "far notes"))
    assert repo.mentioning(HOME.id, "notes") == (I1_ID, C2.id, K1_ID)


def test_mentioning_folds_ascii_letters_only(repo: DbRefRepo, client: SqliteClient):
    DbCardRepo(client).add(HOME.id, _described(K1_ID, "über Äpfel"))
    assert [repo.mentioning(HOME.id, stem) for stem in ("äpfel", "ÜBER", "Äpfel", "PFEL")] == [(), (), (K1_ID,), (K1_ID,)]


def test_mentioning_reads_underscore_percent_and_backslash_literally(repo: DbRefRepo, client: SqliteClient):
    cards = DbCardRepo(client)
    cards.add(HOME.id, _described(K1_ID, "axb"))
    cards.add(HOME.id, _described(K2_ID, "a_b, 100% and c\\d"))
    stems = ("a_b", "x%", "100%", "c\\d", "c\\")
    assert [repo.mentioning(HOME.id, stem) for stem in stems] == [(K2_ID,), (), (K2_ID,), (K2_ID,), (K2_ID,)]


def test_mentioning_nothing_is_empty(repo: DbRefRepo):
    assert repo.mentioning(HOME.id, "notes") == ()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/board/adapters/test_db_ref_repo.py -q`
Expected: FAIL — `AttributeError: 'DbRefRepo' object has no attribute 'mentioning'`.

- [ ] **Step 3: Add the port method**

In `unlit/modules/board/application/ports/ref_repo.py`, add after `relink`:

```python
    def mentioning(self, project_id: str, stem: str) -> tuple[str, ...]:
        """The ids of the entities of the project whose id is `project_id` whose text holds `stem` without regard to
        ASCII case (`Notes` is `notes`, `Ä` is not `ä`), `_`, `%` and `\\` read as themselves: each card whose
        description, each issue whose body and each entity with a comment whose body holds it; ascending, each once;
        `()` when there are none. Reads only."""
        ...
```

- [ ] **Step 4: Implement it in the adapter**

In `unlit/modules/board/adapters/db_ref_repo.py`, add below `_LINK = ...`:

```python
_MENTIONING = (
    "SELECT cards.id AS id FROM cards JOIN entities ON entities.id = cards.id "
    "WHERE entities.project_id = ? AND cards.description LIKE ? ESCAPE '\\' "
    "UNION SELECT issues.id FROM issues JOIN entities ON entities.id = issues.id "
    "WHERE entities.project_id = ? AND issues.body LIKE ? ESCAPE '\\' "
    "UNION SELECT comments.entity_id FROM comments JOIN entities ON entities.id = comments.entity_id "
    "WHERE entities.project_id = ? AND comments.body LIKE ? ESCAPE '\\' ORDER BY id"
)
```

and this method after `relink`:

```python
    def mentioning(self, project_id: str, stem: str) -> tuple[str, ...]:
        pattern = "%" + stem.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        with self._client.connect() as connection:
            rows = connection.execute(_MENTIONING, (project_id, pattern) * 3).fetchall()
        return tuple(row["id"] for row in rows)
```

- [ ] **Step 5: Implement it in the fakes**

In `tests/fakes/fake_comment_repo.py`, add after `__init__`:

```python
    @property
    def stored(self) -> tuple[Comment, ...]:
        """Every comment held, in the order stored."""
        return tuple(self._comments)
```

Replace the whole of `tests/fakes/fake_ref_repo.py` with:

```python
from collections.abc import Iterable, Mapping, Sequence

from tests.fakes.fake_card_repo import FakeCardRepo
from tests.fakes.fake_comment_repo import FakeCommentRepo
from tests.fakes.fake_issue_repo import FakeIssueRepo
from unlit.modules.board.domain.graph import Node
from unlit.modules.board.domain.published import Reference


class FakeRefRepo:
    def __init__(self, cards: FakeCardRepo, issues: FakeIssueRepo, comments: FakeCommentRepo,
                 refs: Iterable[tuple[str, str, str]] = ()) -> None:
        self._cards = cards
        self._issues = issues
        self._comments = comments
        cards.refs |= set(refs)

    @property
    def stored(self) -> set[tuple[str, str, str]]:
        """Every `(src_id, dst_id, origin)` row held, as the `refs` table holds them."""
        return self._cards.refs

    def add(self, src_id: str, dst_id: str) -> None:
        self._cards.refs.add((src_id, dst_id, "explicit"))

    def remove(self, src_id: str, dst_id: str) -> None:
        self._cards.refs.discard((src_id, dst_id, "explicit"))

    def relink(self, src_id: str, dst_ids: Sequence[str]) -> None:
        if len(set(dst_ids)) < len(dst_ids):
            raise ValueError(f"a link target is given twice for {src_id}")
        kept = {row for row in self._cards.refs if row[0] != src_id or row[2] != "link"}
        self._cards.refs = kept | {(src_id, dst_id, "link") for dst_id in dst_ids}

    def mentioning(self, project_id: str, stem: str) -> tuple[str, ...]:
        needle = _folded(stem)
        cards = {card.id for card in self._cards.in_project(project_id, None, None) if needle in _folded(card.description or "")}
        issues = {issue.id for issue in self._issues.in_project(project_id, None) if needle in _folded(issue.body or "")}
        parents = {comment.entity_id for comment in self._comments.stored
                   if needle in _folded(comment.body) and self._owned_by(comment.entity_id, project_id)}
        return tuple(sorted(cards | issues | parents))

    def outgoing(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, dst_id) for src_id, dst_id, origin in self._cards.refs if src_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)

    def incoming(self, entity_id: str) -> tuple[Reference, ...]:
        ends = sorted((origin, src_id) for src_id, dst_id, origin in self._cards.refs if dst_id == entity_id)
        graph = self._cards.graph()
        return tuple(_reference(graph, other_id, origin) for origin, other_id in ends)

    def _owned_by(self, entity_id: str, project_id: str) -> bool:
        owner = self._cards.owner(entity_id)
        return owner is not None and owner.id == project_id


def _reference(graph: Mapping[str, Node], entity_id: str, origin: str) -> Reference:
    node = graph.get(entity_id)
    return Reference(entity_id, None, None, origin) if node is None else Reference(entity_id, node.kind, node.title, origin)


def _folded(text: str) -> str:
    return "".join(chr(ord(letter) + 32) if "A" <= letter <= "Z" else letter for letter in text)
```

In `tests/modules/board/application/helpers.py`, change `FakeRefRepo(repo, refs)` to `FakeRefRepo(repo, filed, notes, refs)`.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/board/adapters/test_db_ref_repo.py tests/modules/board/application -q`
Expected: PASS.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/board/application/ports/ref_repo.py unlit/modules/board/adapters/db_ref_repo.py tests/fakes \
        tests/modules/board/application/helpers.py tests/modules/board/adapters/test_db_ref_repo.py
git commit -m "feat: board references, mentioning finding a project's cards, issues and comments that name a stem"
```

---

### Task 5: Documents — reindex on sync, on `doc add`, on a rename, and every document synced before any detail

**Files:**
- Modify: `unlit/modules/board/application/services/link_service.py` (add `reindex_mentions`)
- Modify: `unlit/modules/board/application/services/document_service.py` (constructor, `add`, `sync_all`, `update`,
  `_sync` → `_synced`)
- Modify: `unlit/bootstrap/app.py` (the `DocumentService(...)` call), `tests/modules/board/application/helpers.py` (same)
- Test: `tests/modules/board/application/test_add_document.py`, `test_update_document.py`, `test_list_documents.py`,
  `test_show_card.py`
- Test: `tests/acceptance/test_refs.py`

**Interfaces:**
- Consumes: `LinkService.reindex`, `_document_text` (Task 3); `RefRepo.mentioning` (Task 4).
- Produces:
  - `LinkService.reindex_mentions(project_id: str, stem: str) -> None`
  - `DocumentService(documents, sources, backups, current, clock, ids, cards, tags, refs, links: LinkService)`
  - `DocumentService._synced(document: Document, root: Path) -> tuple[Document, str, str | None]` (private; `sync_all`
    and `update` build each detail from it after syncing).
  - acceptance helper `_doc(client, folder: Path, name: str, text: str, title: str) -> str` in `tests/acceptance/test_refs.py`
    (Task 7 reuses it).

- [ ] **Step 1: Write the failing use-case tests — add document**

In `tests/modules/board/application/test_add_document.py`, replace the builders import line with:

```python
from tests.modules.board.builders import (
    AN_ID,
    AWAY,
    C1_ID,
    D1_ID,
    DA_ID,
    F1_ID,
    GHOST,
    HOME,
    I1_ID,
    NOTES,
    NOTES_HASH,
    NOW,
    ROOT,
    a_card,
    a_comment,
    a_doc,
    a_doc_detail,
    an_issue_value,
)
```

and append:

```python
LATER_AT = {ROOT / "docs" / "later.md": NOTES}
DESIGN_NOTES = {"cards": ((HOME.id, a_card(C1_ID, description="see [[Design Notes]]")),),
                "sources": {ROOT / "docs" / "design notes.md": NOTES}}
NAMED_ELSEWHERE = {"cards": ((HOME.id, a_card(C1_ID)),), "issues": ((HOME.id, an_issue_value(I1_ID, body="read [[later]]")),),
                   "comments": (a_comment(entity_id=C1_ID, body="and [[LATER.md]]"),), "sources": LATER_AT}


@pytest.mark.parametrize("given, path, rows", [
    pytest.param(DESIGN_NOTES, "docs/design notes.md", {(C1_ID, NEW, "link")},
                 id="a link written before the document resolves once it is added (brd test_documents.py:127)"),
    pytest.param({"documents": D1_HOME, "backups": {D1_ID: b"see [[Later]]"}, "sources": LATER_AT}, "docs/later.md",
                 {(D1_ID, NEW, "link")}, id="a document whose backup names the stem is rescanned (brd test_refs.py:131)"),
    pytest.param(NAMED_ELSEWHERE, "docs/later.md", {(I1_ID, NEW, "link"), (C1_ID, NEW, "link")},
                 id="an issue body and a comment naming the stem are rescanned"),
    pytest.param({"cards": ((AWAY.id, a_card(F1_ID, description="[[later]]")),), "sources": LATER_AT}, "docs/later.md", set(),
                 id="another project's text naming the stem is not rescanned (brd test_project_scope.py:820)"),
    pytest.param({"cards": ((HOME.id, a_card(C1_ID, description="nothing")),), "refs": ((C1_ID, GHOST, "link"),), "sources": LATER_AT},
                 "docs/later.md", {(C1_ID, GHOST, "link")}, id="a text not naming the stem is not rescanned, its stale row kept"),
    pytest.param({"cards": ((HOME.id, a_card(C1_ID)),), "sources": {ROOT / "docs" / "later.md": f"see [[{C1_ID}]]".encode()}},
                 "docs/later.md", {(NEW, C1_ID, "link")}, id="the added document's own links are its references"),
    pytest.param({"sources": {ROOT / "docs" / "later.md": b"see [[later]]"}}, "docs/later.md", set(),
                 id="a link to its own stem is not stored"),
])
def test_adding_a_document_reindexes_it_and_the_texts_mentioning_its_stem(given, path, rows):
    wiring = wired(**given)
    wiring.board.add_document(AddDocument(ROOT, Path(path), None))
    assert wiring.refs.stored == rows
```

- [ ] **Step 2: Write the failing use-case tests — update and list documents**

In `tests/modules/board/application/test_update_document.py`, add `C2_ID` (after `C1_ID`) and `GHOST` (after `DA_ID`) to
the builders import, and append:

```python
OLD_AND_NEW = ((HOME.id, a_card(C1_ID, description="[[old]]")), (HOME.id, a_card(C2_ID, description="[[new]]")))
STALE = ((C1_ID, GHOST, "link"),)


@pytest.mark.parametrize("given, when, rows", [
    pytest.param(_given("docs/new.md", cards=OLD_AND_NEW, refs=((C1_ID, D1_ID, "link"),)),
                 UpdateDocument(ROOT, D1_ID, Path("docs/new.md"), None), {(C2_ID, D1_ID, "link")},
                 id="a rename moves which links resolve (brd test_documents.py:153)"),
    pytest.param(_given("docs/notes.md", documents=((HOME.id, _d1("docs/Notes.md")),),
                        cards=((HOME.id, a_card(C1_ID, description="notes")),), refs=STALE),
                 UpdateDocument(ROOT, D1_ID, Path("docs/notes.md"), None), set(STALE),
                 id="a rename in ascii case only rescans nothing, a stale row kept"),
    pytest.param(_given("docs/moved/old.md", cards=((HOME.id, a_card(C1_ID, description="old")),), refs=STALE),
                 UpdateDocument(ROOT, D1_ID, Path("docs/moved/old.md"), None), set(STALE), id="a move keeping the stem rescans nothing"),
    pytest.param({**_given(), "sources": {OLD_AT: f"see [[{C1_ID}]]".encode()}, "cards": ((HOME.id, a_card(C1_ID)),)},
                 UpdateDocument(ROOT, D1_ID, None, "T"), {(D1_ID, C1_ID, "link")}, id="a changed source reindexes the document"),
])
def test_updating_a_document_reindexes_what_its_change_names(given, when, rows):
    wiring = wired(**given)
    wiring.board.update_document(when)
    assert wiring.refs.stored == rows
```

In `tests/modules/board/application/test_list_documents.py`, add `C1_ID` (before `D1_ID`), `GHOST` (after `DA_ID`) and
`a_card` (before `a_doc`) to the builders import, and append:

```python
LINKING = f"see [[{C1_ID}]]".encode()
STALE = ((D1_ID, GHOST, "link"),)


@pytest.mark.parametrize("given, rows", [
    pytest.param({"sources": {NOTES_PATH: LINKING}, "backups": KEPT}, {(D1_ID, C1_ID, "link")},
                 id="a source edited to link a card is reindexed (brd test_documents.py:111)"),
    pytest.param({"sources": {NOTES_PATH: b"ok \xff\xfe " + LINKING}, "backups": KEPT}, {(D1_ID, C1_ID, "link")},
                 id="a source not in utf-8 is reindexed, read with replacement (brd test_documents.py:119)"),
    pytest.param({"sources": NOTES_AT, "refs": STALE}, set(STALE),
                 id="a missing backup rewritten with an unchanged hash reindexes nothing"),
    pytest.param({"sources": NOTES_AT, "backups": KEPT, "refs": STALE}, set(STALE), id="an unchanged source reindexes nothing"),
    pytest.param({"backups": KEPT, "refs": STALE}, set(STALE), id="a missing source reindexes nothing"),
])
def test_listing_documents_reindexes_each_whose_source_changed(given, rows):
    wiring = wired(cards=((HOME.id, a_card(C1_ID)),), documents=D1_HOME, **given)
    wiring.board.list_documents(ListDocuments(ROOT, False))
    assert wiring.refs.stored == rows
```

- [ ] **Step 3: Write the failing use-case tests — show sees every document's links**

In `tests/modules/board/application/test_show_card.py`, add `D2_ID` (after `D1_ID`) to the builders import and append:

```python
def test_showing_a_card_sees_a_link_from_a_document_edited_on_disk_brd_test_cli_docs_py_72():
    board = controller(cards=((HOME.id, C1),), documents=D1_HOME, sources={NOTES_PATH: f"see [[{C1_ID}]]".encode()},
                       backups={D1_ID: NOTES})
    assert board.show(ShowCard(HERE, C1_ID)).detail.referenced_by == (Reference(D1_ID, "document", "notes", "link"),)


def test_showing_a_document_sees_a_link_from_one_synced_after_it():
    board = controller(documents=((HOME.id, a_doc(D1_ID, "docs/a.md")), (HOME.id, a_doc(D2_ID, "docs/b.md"))),
                       sources={ROOT / "docs" / "a.md": NOTES, ROOT / "docs" / "b.md": b"see [[a]]"},
                       backups={D1_ID: NOTES, D2_ID: NOTES})
    assert board.show(ShowCard(HERE, D1_ID)).detail.referenced_by == (Reference(D2_ID, "document", "b", "link"),)
```

(Both documents share `created_at`, so `docs/a.md` is synced first: the second test fails as long as a detail is built
before the last document is synced.)

- [ ] **Step 4: Write the failing acceptance tests**

In `tests/acceptance/test_refs.py`, add below `_entry`:

```python
def _doc(client, folder: Path, name: str, text: str, title: str) -> str:
    (folder / "docs").mkdir(exist_ok=True)
    (folder / "docs" / name).write_text(text, encoding="utf-8")
    return _data(client(["doc", "add", f"docs/{name}", "--title", title]))["id"]
```

and append:

```python
def test_a_document_edited_on_disk_links_without_doc_update_brd_test_cli_docs_py_72(client, tmp_path: Path, home):
    root = tmp_path / "home"
    a = _card(client, "A")
    first = _doc(client, root, "first.md", "# First\n", "First")
    second = _doc(client, root, "second.md", "# Second\n", "Second")
    (root / "docs" / "first.md").write_text(f"see [[{a}]]\n", encoding="utf-8")
    (root / "docs" / "second.md").write_text("after [[first]]\n", encoding="utf-8")
    incoming = _data(client(["show", first]))["referenced_by"]
    linking = [entry["id"] for entry in _data(client(["show", a]))["referenced_by"]]
    assert (incoming, linking) == ([_entry(second, "document", "Second", "link")], [first])


def test_a_stem_resolves_in_the_project_owning_the_text_brd_test_project_scope_py_808(client, tmp_path: Path, monkeypatch, home):
    mine = _doc(client, tmp_path / "home", "notes.md", "# Home\n", "Home notes")
    _project(client, tmp_path / "away", monkeypatch)
    theirs = _doc(client, tmp_path / "away", "notes.md", "# Away\n", "Away notes")
    far = _data(client(["add", "--title", "Far", "--description", "see [[notes]] and [[later]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    _doc(client, tmp_path / "home", "later.md", "# Later\n", "Later")
    task = _data(client(["add", "--title", "Task", "--description", "read [[notes]]"]))["id"]
    assert (_data(client(["show", far]))["refs"], _data(client(["show", task]))["refs"]) == (
        [_entry(theirs, "document", "Away notes", "link")], [_entry(mine, "document", "Home notes", "link")])
```

(The second test covers the leak guard of `brd:test_cli_leak_guard.py:76-109` too: a task's `[[notes]]` lists its own
project's document; and `doc add docs/later.md` in `home` leaves `away`'s `[[later]]` unresolved.)

- [ ] **Step 5: Run the new tests to verify they fail**

Run: `uv run pytest tests/modules/board/application tests/acceptance/test_refs.py -q`
Expected: FAIL — the rows expecting a new `link` row see none (documents are never reindexed, no mention scan yet), and
`test_showing_a_document_sees_a_link_from_one_synced_after_it` answers `referenced_by=()`. Rows expecting the stale row
kept pass already.

- [ ] **Step 6: Add `reindex_mentions` to `LinkService`**

In `unlit/modules/board/application/services/link_service.py`, add after `reindex`:

```python
    def reindex_mentions(self, project_id: str, stem: str) -> None:
        """Reindex, each once and in ascending id order, the entities of the project whose id is `project_id` whose text
        mentions `stem`: a card's description, an issue's body or a comment's body holding it without regard to ASCII
        case, or a document's backup holding it once both are lower-cased; any other entity, of that project or another,
        keeps its references as they are."""
        needle = stem.lower()
        documents = (document.id for document in self._documents.in_project(project_id)
                     if needle in self._document_text(document.id).lower())
        for entity_id in sorted({*self._refs.mentioning(project_id, stem), *documents}):
            self.reindex(entity_id)
```

- [ ] **Step 7: Call it from `DocumentService`**

In `unlit/modules/board/application/services/document_service.py`:
- add `from unlit.modules.board.application.services.link_service import LinkService` after the `ports.tag_repo` import;
- the constructor becomes:

```python
    def __init__(self, documents: DocumentRepo, sources: SourceFiles, backups: DocumentBackups, current: CurrentProject,
                 clock: Clock, ids: IdSource, cards: CardRepo, tags: TagRepo, refs: RefRepo, links: LinkService) -> None:
        self._documents = documents
        self._sources = sources
        self._backups = backups
        self._current = current
        self._clock = clock
        self._ids = ids
        self._cards = cards
        self._tags = tags
        self._refs = refs
        self._links = links
```

- in `add`, replace the last three lines (`if wanted:` … `return self._detail(...)`) with:

```python
        if wanted:
            self._tags.add(document.id, wanted)
        self._links.reindex(document.id)
        self._links.reindex_mentions(project.id, stem)
        return self._detail(document, "ok", decoded(data), project)
```

- replace `sync_all` with:

```python
    def sync_all(self, owner: Owner) -> tuple[DocumentDetail, ...]:
        root = self._root(owner)
        synced = [self._synced(document, root) for document in self._documents.in_project(owner.id)]
        return tuple(self._detail(document, state, content, owner) for document, state, content in synced)
```

- replace `update` with:

```python
    def update(self, cwd: Path, document_id: str, path: Path | None, title: str | None) -> DocumentDetail:
        project = self._project(cwd)
        document = self._require(project, document_id)
        old_stem = document.stem
        root = self._root(project)
        if path is not None:
            source_path, stem, _ = self._placed(project, root, cwd, path, document.id)
            document = replace(document, source_path=source_path, stem=stem)
        if title is not None:
            document = replace(document, title=title)
        if path is not None or title is not None:
            document = replace(document, updated_at=self._clock.now().isoformat())
            self._documents.amend(document)
        synced, state, content = self._synced(document, root)
        if synced.stem.lower() != old_stem.lower():
            self._links.reindex_mentions(project.id, old_stem)
            self._links.reindex_mentions(project.id, synced.stem)
        return self._detail(synced, state, content, project)
```

- replace `_sync` with `_synced`:

```python
    def _synced(self, document: Document, root: Path) -> tuple[Document, str, str | None]:
        source = Path(document.source_path)
        require_inside(document.source_path, self._sources.real(root, source), root)
        data = self._sources.read(root, source)
        backup = self._backups.read(document.id)
        new_hash = None if data is None else content_hash(data)
        state, rewrite, store = sync_step(new_hash, backup is not None, document.content_hash)
        if rewrite:
            self._backups.write(document.id, data)
        if store:
            document = replace(document, content_hash=new_hash, updated_at=self._clock.now().isoformat())
            self._documents.revise(document.id, document.content_hash, document.updated_at)
            self._links.reindex(document.id)
        text = backup if data is None else data
        return document, state, None if text is None else decoded(text)
```

(`_sync` had no other caller than `sync_all` and `update`; check with `grep -n "_sync(" unlit/modules/board` that none
is left.)

- [ ] **Step 8: Wire it**

In `tests/modules/board/application/helpers.py`, change
`DocumentService(papers, files, kept, project, clock, source, repo, labels, references)` to
`DocumentService(papers, files, kept, project, clock, source, repo, labels, references, linker)`.

In `unlit/bootstrap/app.py`, change the `documents = DocumentService(...)` line to:

```python
    documents = DocumentService(papers, LocalSourceFiles(files), kept, current, SystemClock(), RandomIds(), cards, labels, refs, links)
```

- [ ] **Step 9: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/board/application tests/acceptance -q`
Expected: PASS, the existing document use cases (`test_add_document`, `test_update_document`, `test_list_documents`,
`test_show_card`, `test_restore_document`) and acceptance tests too.

- [ ] **Step 10: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/board/application/services/link_service.py unlit/modules/board/application/services/document_service.py \
        unlit/bootstrap/app.py tests/modules/board/application tests/acceptance/test_refs.py
git commit -m "feat: board links, documents reindexed when synced and added, the texts naming a new or renamed stem rescanned"
```

---

### Task 6: Rendered texts in the answers — `render_links`, `Rendered`, `Thread.rendered`, filled by `show` and `comment list`

**Files:**
- Modify: `unlit/modules/board/application/logic/links.py` (add `render_links`)
- Modify: `unlit/modules/board/domain/published.py` (add `Rendered`; `rendered` on the three details)
- Modify: `unlit/modules/board/contract/results.py` (`Thread`), `unlit/modules/board/contract/__init__.py` (re-export)
- Modify: `unlit/modules/board/application/services/link_service.py` (add `rendered`)
- Modify: `unlit/modules/board/application/services/card_service.py` (`show`), `issue_service.py` (`show`),
  `comment_service.py` (`list_comments`)
- Modify: `unlit/modules/board/application/controller.py:365-374` (`list_comments`)
- Modify: `tests/modules/board/builders.py`
- Test: `tests/modules/board/application/logic/test_links.py`, `tests/modules/board/domain/test_published.py`,
  `tests/modules/board/application/test_show_card.py`, `test_list_comments.py`, `test_add_comment.py`, and every
  use-case file comparing a `Shown`, `Viewed` or `Displayed` answer (the sed step below)

**Interfaces:**
- Consumes: `parse_links` (Task 1); `LinkService._resolved` (Task 3).
- Produces (used by Task 7):
  - `render_links(text: str | None, titles: Mapping[str, str]) -> str`
  - `Rendered(body: str, comments: tuple[str, ...])`, frozen, in `domain/published.py`, re-exported by `contract`.
  - `CardDetail.rendered`, `IssueDetail.rendered`, `DocumentDetail.rendered`: `Rendered | None = None`, last field.
  - `Thread(comments: tuple[Comment, ...], rendered: tuple[str, ...] = ())`.
  - `LinkService.rendered(entity_id: str, text: str | None, comments: Sequence[Comment]) -> Rendered`
  - `CommentService.list_comments(cwd, entity_id) -> tuple[tuple[Comment, ...], tuple[str, ...]]`
  - builders: `a_detail(..., rendered=None)`, `an_issue_detail(..., rendered=None)`, `a_doc_detail(..., rendered=None)`,
    and `a_shown_detail`, `a_viewed_detail`, `a_displayed_detail` (same parameters as `a_detail`, `an_issue_detail`,
    `a_doc_detail` without `rendered`; each the detail as `show` answers it when no text holds a link).

- [ ] **Step 1: Write the failing unit rows for `render_links`**

In `tests/modules/board/application/logic/test_links.py`, change the import to
`from unlit.modules.board.application.logic.links import LinkToken, entity_target, parse_links, render_links, stem_of`
and append:

```python
@pytest.mark.parametrize("text, titles, rendered", [
    pytest.param("[[a]], [[a|custom]], [[ghost]], [[ghost|named]], `[[a]]`", {"a": "Alpha"},
                 "[[Alpha]], [[custom]], [[ghost]] (unresolved), [[named]] (unresolved), `[[a]]`",
                 id="title, alias, unresolved marked, code untouched (brd test_links.py:41)"),
    pytest.param(None, {}, "", id="no text (brd test_links.py:52)"),
    pytest.param("", {"a": "A"}, "", id="an empty text"),
    pytest.param("```\n[[a]]\n```\n[[a]]", {"a": "A"}, "```\n[[a]]\n```\n[[A]]", id="a link in a fence untouched"),
    pytest.param("one [[a#Intro]] two [[ b ]] three", {"a": "A", "b": "B"}, "one [[A]] two [[B]] three",
                 id="the text between links kept, a heading and spaces dropped from the target"),
    pytest.param("[[a|]]", {}, "[[a]] (unresolved)", id="an empty alias is none, the target named"),
])
def test_render_links(text, titles, rendered):
    assert render_links(text, titles) == rendered
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/modules/board/application/logic/test_links.py -q`
Expected: FAIL — `ImportError: cannot import name 'render_links'`.

- [ ] **Step 3: Write `render_links`**

In `unlit/modules/board/application/logic/links.py`, add `from collections.abc import Mapping` after `import uuid`
(a blank line between the standard imports is not needed: `import re`, `import uuid`, `from collections.abc import
Mapping`, `from dataclasses import dataclass`, as ruff's isort orders them), and add after `stem_of`:

```python
def render_links(text: str | None, titles: Mapping[str, str]) -> str:
    """`text` with each of its links rewritten, everything else kept as it is, the links inside code included: a link
    whose target `titles` maps reads `[[alias]]`, or `[[title]]` when it has no alias; any other reads `[[alias]]
    (unresolved)`, or `[[target]] (unresolved)` when it has no alias. `None` and `""` read `""`."""
    if not text:
        return ""
    parts: list[str] = []
    position = 0
    for token in parse_links(text):
        title = titles.get(token.target)
        shown = f"[[{token.alias or token.target}]] (unresolved)" if title is None else f"[[{token.alias or title}]]"
        parts += [text[position:token.start], shown]
        position = token.end
    return "".join([*parts, text[position:]])
```

Run: `uv run pytest tests/modules/board/application/logic/test_links.py -q`
Expected: PASS.

- [ ] **Step 4: Write the failing domain rows**

In `tests/modules/board/domain/test_published.py`, add `Rendered` to the import (after `Reference`), and:
- in `test_a_card_detail_is_the_card_its_children_owner_status_blockers_comments_and_references` change the expected
  list to `["card", "children", "owner", "status", "blockers", "comments", "refs", "referenced_by", "rendered"]`;
- in `test_an_issue_detail_is_the_issue_its_owner_the_cards_it_blocks_its_comments_and_references` to
  `["issue", "owner", "blocks", "comments", "refs", "referenced_by", "rendered"]`;
- in `test_a_document_detail_is_the_document_its_state_content_owner_tags_and_references` to
  `["document", "state", "content", "owner", "tags", "refs", "referenced_by", "rendered"]`;
- append:

```python
def test_a_rendered_record_is_the_own_text_and_each_comment_body():
    assert [field.name for field in fields(Rendered)] == ["body", "comments"]


def test_a_detail_built_without_rendered_texts_has_none():
    card = Card("c", "t", None, "todo", None, "s", "s")
    issue = Issue("i", "t", None, "open", None, "s", "s")
    document = Document("d", "t", "a.md", "a", "h", "s", "s")
    owner = Owner("p", "n")
    details = (CardDetail(card, (), owner, "todo", ()), IssueDetail(issue, owner, ()), DocumentDetail(document, "ok", None, owner))
    assert [detail.rendered for detail in details] == [None] * 3
```

Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
Expected: FAIL — `ImportError: cannot import name 'Rendered'`.

- [ ] **Step 5: Add `Rendered` and the `rendered` fields**

In `unlit/modules/board/domain/published.py`, add after the `Reference` class:

```python
@dataclass(frozen=True)
class Rendered:
    """A detail's texts as `show` prints them, each link rewritten by its target's title or marked unresolved: the
    entity's own text (a card's description, an issue's body, a document's content; `""` when there is none) and the
    body of each of its comments, in the order of its `comments`."""

    body: str
    comments: tuple[str, ...]
```

Add `rendered: Rendered | None = None` as the **last** field of `CardDetail`, `IssueDetail` and `DocumentDetail`, and end
each of their docstrings with this sentence (before the closing `"""`): ` From \`show\`, its texts with their links
rendered (\`rendered\`); \`None\` from any other command.` — for example `CardDetail` becomes:

```python
@dataclass(frozen=True)
class CardDetail:
    """What the card commands answer: the card as stored, the ids of its children oldest first, the project that owns
    it, its derived status (a stored `todo` reads `blocked` while held back), its blockers, ascending by id, its
    comments, oldest first, the references it makes (`refs`) and those made to it from any project (`referenced_by`),
    each `explicit` before `link`, then ascending by the other end's id. From `show`, its texts with their links
    rendered (`rendered`); `None` from any other command."""

    card: Card
    children: tuple[str, ...]
    owner: Owner
    status: str
    blockers: tuple[Blocker, ...]
    comments: tuple[Comment, ...] = ()
    refs: tuple[Reference, ...] = ()
    referenced_by: tuple[Reference, ...] = ()
    rendered: Rendered | None = None
```

In `unlit/modules/board/contract/__init__.py`, add `Rendered,` after `Reference,` in the
`from unlit.modules.board.domain.published import (...)` list and `"Rendered",` after `"Reference",` in `__all__`.

In `unlit/modules/board/contract/results.py`, replace the `Thread` class with:

```python
@dataclass(frozen=True)
class Thread:
    comments: tuple[Comment, ...]
    rendered: tuple[str, ...] = ()
```

Run: `uv run pytest tests/modules/board/domain/test_published.py -q`
Expected: PASS.

- [ ] **Step 6: Give the builders the rendered texts**

In `tests/modules/board/builders.py`, add `from dataclasses import replace` after `import hashlib` (sorted:
`import hashlib`, `from dataclasses import replace`, `from datetime import UTC, datetime`, …), add `Rendered,` after
`Reference,` in the `published` import, and replace `a_detail`, `an_issue_detail` and `a_doc_detail` with:

```python
def a_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
             blockers: tuple[Blocker, ...] = (), comments: tuple[Comment, ...] = (), refs: tuple[Reference, ...] = (),
             referenced_by: tuple[Reference, ...] = (), rendered: Rendered | None = None) -> CardDetail:
    return CardDetail(card=card, children=children, owner=owner, status=card.status if status is None else status,
                      blockers=blockers, comments=comments, refs=refs, referenced_by=referenced_by, rendered=rendered)


def a_shown_detail(card: Card, children: tuple[str, ...] = (), owner: Owner = HOME, status: str | None = None,
                   blockers: tuple[Blocker, ...] = (), comments: tuple[Comment, ...] = (), refs: tuple[Reference, ...] = (),
                   referenced_by: tuple[Reference, ...] = ()) -> CardDetail:
    """`a_detail` as `show` answers it when no text holds a link: the description and each comment body as stored."""
    detail = a_detail(card, children, owner, status, blockers, comments, refs, referenced_by)
    return replace(detail, rendered=Rendered(card.description or "", tuple(comment.body for comment in comments)))
```

```python
def an_issue_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = (), comments: tuple[Comment, ...] = (),
                    refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = (),
                    rendered: Rendered | None = None) -> IssueDetail:
    return IssueDetail(issue=issue, owner=owner, blocks=blocks, comments=comments, refs=refs, referenced_by=referenced_by,
                       rendered=rendered)


def a_viewed_detail(issue: Issue, owner: Owner = HOME, blocks: tuple[BlockedCard, ...] = (), comments: tuple[Comment, ...] = (),
                    refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = ()) -> IssueDetail:
    """`an_issue_detail` as `show` answers it when no text holds a link: the body and each comment body as stored."""
    detail = an_issue_detail(issue, owner, blocks, comments, refs, referenced_by)
    return replace(detail, rendered=Rendered(issue.body or "", tuple(comment.body for comment in comments)))
```

```python
def a_doc_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME,
                 tags: tuple[str, ...] = (), refs: tuple[Reference, ...] = (), referenced_by: tuple[Reference, ...] = (),
                 rendered: Rendered | None = None) -> DocumentDetail:
    return DocumentDetail(document=document, state=state, content=content, owner=owner, tags=tags, refs=refs,
                          referenced_by=referenced_by, rendered=rendered)


def a_displayed_detail(document: Document, state: str = "ok", content: str | None = "# Notes\n", owner: Owner = HOME,
                       tags: tuple[str, ...] = (), refs: tuple[Reference, ...] = (),
                       referenced_by: tuple[Reference, ...] = ()) -> DocumentDetail:
    """`a_doc_detail` as `show` answers it when its content holds no link: the content as stored."""
    detail = a_doc_detail(document, state, content, owner, tags, refs, referenced_by)
    return replace(detail, rendered=Rendered(content or "", ()))
```

- [ ] **Step 7: Move every `show` expectation to the shown builders**

Run, from the repository root:

```bash
sed -i -e 's/Shown(a_detail(/Shown(a_shown_detail(/g' -e 's/Viewed(an_issue_detail(/Viewed(a_viewed_detail(/g' \
       -e 's/Displayed(a_doc_detail(/Displayed(a_displayed_detail(/g' tests/modules/board/application/test_*.py
uv run ruff check tests/modules/board/application --select F821,F401
```

`F821` lists each file where a new builder name is used but not imported. Add these names to each file's
`from tests.modules.board.builders import (...)` list:

| File | Add |
|---|---|
| `test_add_card.py`, `test_add_comment.py`, `test_block_card.py`, `test_delete_comment.py`, `test_open_issue.py`, `test_unblock_card.py`, `test_update_card.py` | `a_shown_detail` |
| `test_close_issue.py`, `test_reopen_issue.py`, `test_update_issue.py` | `a_viewed_detail` |
| `test_delete_card.py` | `a_shown_detail`, `a_viewed_detail` |
| `test_show_card.py` | `a_displayed_detail`, `a_shown_detail`, `a_viewed_detail` |

then run `uv run ruff check --fix --select I001,F401 tests/modules/board/application` (it sorts the lists and drops
`a_detail`/`an_issue_detail`/`a_doc_detail` where nothing uses them any more) and `uv run ruff check
tests/modules/board/application`. Expected: one `E501` in `test_show_card.py`, the row
`id="another project's card shows its comments (brd test_project_scope.py:937)"`: move its
`Shown(a_shown_detail(F1, (), AWAY, comments=(ON_F1,))),` to a line of its own, indented under the row's first value.
Then expected: clean.

In `tests/modules/board/application/test_close_issue.py`, `test_closing_with_any_reason_releases_the_card_it_blocks`
compares a `show` detail with a `next` one, which carries no rendered texts: change its `Ready((after,)))` to
`Ready((replace(after, rendered=None),)))` (`replace` is already imported there).

Update the `Thread` answers by hand (the rendered bodies of comments holding no link are the bodies):
- `tests/modules/board/application/test_list_comments.py`: `Thread((ONE, TWO))` → `Thread((ONE, TWO), ("one", "two"))`;
  `Thread((A, B))` → `Thread((A, B), ("a", "b"))`; `Thread((ASKED,))` → `Thread((ASKED,), ("q",))`. `Thread(())` rows
  stay.
- `tests/modules/board/application/test_add_comment.py`, in
  `test_an_added_comment_is_listed_and_shown_and_the_card_is_unchanged`: `Thread((MADE,))` → `Thread((MADE,), ("one",))`.

- [ ] **Step 8: Write the failing rendering rows**

In `tests/modules/board/application/test_show_card.py`, add `Rendered` (after `Reference`) to the contract import, and
below `REVISED = ...` add:

```python
TOKENIZER = a_card(id=C2_ID, title="Tokenizer spike")
PARSER = a_card(id=C1_ID, title="Parser", description=f"after [[{C2_ID}]] and [[ghost]]")
THE_SPIKE = a_comment(id=M1_ID, body=f"see [[{C2_ID}|the spike]]")
LINKING = f"# Notes\nsee [[{C1_ID}]]\n".encode()
LINKING_DOC = a_doc(content_hash=hashlib.sha256(LINKING).hexdigest())
TWO_NOTES = ((HOME.id, a_doc(D1_ID, title="Home notes")), (AWAY.id, a_doc(DA_ID, title="Away notes")))
READING = an_issue_value(id=I1_ID, title="Q", body="read [[notes]]")
```

Append these rows to the `test_show_card` table, after its last row (`id="another project's card shows its own refs"`):

```python
    pytest.param({"cards": ((HOME.id, PARSER), (HOME.id, TOKENIZER)), "comments": (THE_SPIKE,), "refs": ((C1_ID, C2_ID, "link"),)},
                 ShowCard(HERE, C1_ID),
                 Shown(a_detail(PARSER, comments=(THE_SPIKE,), refs=(Reference(C2_ID, "card", "Tokenizer spike", "link"),),
                                rendered=Rendered("after [[Tokenizer spike]] and [[ghost]] (unresolved)", ("see [[the spike]]",)))),
                 id="a card's description and comments rendered, a link to nothing marked (brd test_pretty.py:4)"),
    pytest.param({"issues": ((HOME.id, READING),), "documents": ((HOME.id, a_doc(title="Design")),)}, ShowCard(HERE, I1_ID),
                 Viewed(an_issue_detail(READING, rendered=Rendered("read [[Design]]", ()))),
                 id="an issue's body rendered by the document's title (brd test_pretty.py:23)"),
    pytest.param({"cards": ((HOME.id, C1),), "documents": ((HOME.id, LINKING_DOC),), "sources": {NOTES_PATH: LINKING},
                  "backups": {D1_ID: LINKING}, "refs": ((D1_ID, C1_ID, "link"),)}, ShowCard(HERE, D1_ID),
                 Displayed(a_doc_detail(LINKING_DOC, content=f"# Notes\nsee [[{C1_ID}]]\n",
                                        refs=(Reference(C1_ID, "card", "Card", "link"),),
                                        rendered=Rendered("# Notes\nsee [[Card]]\n", ()))),
                 id="a document's content rendered"),
    pytest.param({"cards": ((AWAY.id, replace(F1, description="[[notes]]")),), "documents": TWO_NOTES}, ShowCard(HERE, F1_ID),
                 Shown(a_detail(replace(F1, description="[[notes]]"), (), AWAY, rendered=Rendered("[[Away notes]]", ()))),
                 id="a stem rendered against the card's owner, not the current project (brd test_project_scope.py:850)"),
    pytest.param({"cards": ((HOME.id, replace(C1, description=f"[[{C1_ID}]]")),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, description=f"[[{C1_ID}]]"), rendered=Rendered("[[Card]]", ()))),
                 id="a link to itself rendered by its title"),
    pytest.param({"cards": ((HOME.id, replace(C1, description=f"[[{GHOST}]]")),), "refs": ((C1_ID, GHOST, "link"),)}, ShowCard(HERE, C1_ID),
                 Shown(a_detail(replace(C1, description=f"[[{GHOST}]]"), refs=(Reference(GHOST, None, None, "link"),),
                                rendered=Rendered(f"[[{GHOST}]] (unresolved)", ()))),
                 id="a target whose project was forgotten reads unresolved"),
```

`hashlib`, `replace`, `a_comment`,
`an_issue_value`, `a_doc`, `NOTES_PATH`, `F1`, `C1` are already imported or defined in the file; `a_detail`,
`an_issue_detail` and `a_doc_detail` stay imported for these rows (re-add any the Step 7 `--fix` dropped).

In `tests/modules/board/application/test_list_comments.py`, add `C2_ID` (after `C1_ID`) and `GHOST` (after `F1_ID`) to the
builders import, below `MA = ...` add

```python
LINKING = a_comment(id=M1_ID, body=f"see [[{C2_ID}|that]] and [[{GHOST}]]")
```

and append to the `test_list_comments` table after its last row:

```python
    pytest.param({"cards": ((HOME.id, C1), (HOME.id, a_card(id=C2_ID, title="Other"))), "comments": (LINKING,)},
                 ListComments(HERE, C1_ID), Thread((LINKING,), (f"see [[that]] and [[{GHOST}]] (unresolved)",)),
                 id="each body rendered, in order (brd pretty.py:115)"),
```

- [ ] **Step 9: Run the use cases to verify they fail**

Run: `uv run pytest tests/modules/board/application -q`
Expected: FAIL — every `show` and `list_comments` expectation now carries rendered texts the services do not fill yet
(`rendered=None` / `rendered=()` in the answers).

- [ ] **Step 10: Fill the rendered texts**

In `unlit/modules/board/application/services/link_service.py`:
- change `from collections.abc import Mapping` to `from collections.abc import Mapping, Sequence`;
- change the `links` import to
  `from unlit.modules.board.application.logic.links import entity_target, parse_links, render_links, stem_of`;
- change the `published` import to `from unlit.modules.board.domain.published import Comment, Owner, Rendered`;
- add after `reindex_mentions`:

```python
    def rendered(self, entity_id: str, text: str | None, comments: Sequence[Comment]) -> Rendered:
        """`text` and the body of each of `comments` with their links rendered against the project owning the entity
        whose id is `entity_id`: an id names an entity of any project and a stem a document of that project, each read
        by its title; a link to nothing is marked unresolved."""
        owner, graph = self._cards.owner(entity_id), self._cards.graph()
        bodies = (text, *(comment.body for comment in comments))
        resolved = {token.target: self._resolved(token.target, owner, graph) for body in bodies for token in parse_links(body)}
        titles = {target: graph[found].title for target, found in resolved.items() if found is not None}
        return Rendered(render_links(text, titles), tuple(render_links(comment.body, titles) for comment in comments))
```

In `unlit/modules/board/application/services/card_service.py`, add `from dataclasses import replace` after
`from collections.abc import Mapping, Sequence`, and replace `show` with:

```python
    def show(self, cwd: Path, card_id: str) -> CardDetail | IssueDetail | DocumentDetail:
        self._project(cwd)
        owner = self._repo.owner(card_id)
        if owner is None:
            raise CardNotFound(card_id)
        document = next((detail for detail in self._documents.sync_all(owner) if detail.document.id == card_id), None)
        if document is not None:
            return replace(document, rendered=self._links.rendered(card_id, document.content, ()))
        card = self._repo.get(card_id)
        if card is None:
            return self._issues.show(cwd, card_id)
        detail = self._detail(card, owner, self._repo.graph())
        return replace(detail, rendered=self._links.rendered(card_id, card.description, detail.comments))
```

In `unlit/modules/board/application/services/issue_service.py`, add `from dataclasses import replace` after
`from collections.abc import Sequence`, and replace `show` with:

```python
    def show(self, cwd: Path, issue_id: str) -> IssueDetail:
        self._project(cwd)
        issue = self._issues.get(issue_id)
        owner = self._cards.owner(issue_id)
        if issue is None or owner is None:
            raise CardNotFound(issue_id)
        detail = self._detail(issue, owner)
        return replace(detail, rendered=self._links.rendered(issue_id, issue.body, detail.comments))
```

In `unlit/modules/board/application/services/comment_service.py`, replace `list_comments` with:

```python
    def list_comments(self, cwd: Path, entity_id: str) -> tuple[tuple[Comment, ...], tuple[str, ...]]:
        owned_node(entity_id, self._project(cwd), self._cards.graph())
        comments = self._comments.on(entity_id)
        return comments, self._links.rendered(entity_id, None, comments).comments
```

In `unlit/modules/board/application/controller.py`, in `list_comments`, replace
`comments = self._comments.list_comments(cmd.cwd, cmd.entity_id)` with
`comments, rendered = self._comments.list_comments(cmd.cwd, cmd.entity_id)` and `return Thread(comments)` with
`return Thread(comments, rendered)`.

- [ ] **Step 11: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/board -q`
Expected: PASS. A row still failing on `rendered` points at a `Shown`/`Viewed`/`Displayed` built without the sed pattern
(for example `Shown(replace(...))`): give it the shown builder or `rendered=Rendered(<stored text or "">, <bodies>)`.

- [ ] **Step 12: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean. The CLI tests still pass: they build their answers with `rendered=None` and the CLI does not read
the field yet.

- [ ] **Step 13: Commit**

```bash
git add unlit/modules/board tests/modules/board
git commit -m "feat: board links rendered, show and comment list answering each text with its links read by title"
```

---

### Task 7: The CLI prints the rendered texts

**Files:**
- Modify: `unlit/cli/commands/board.py` (`_described`, `_issue_text`, `_document_text`, `comment_lines`, two new private
  helpers, the contract import)
- Modify: `unlit/cli/commands/comments.py` (`list_comments`)
- Test: `tests/cli/commands/test_board.py`, `tests/cli/commands/test_comments.py`, `tests/acceptance/test_refs.py`

**Interfaces:**
- Consumes: `Rendered`, `CardDetail.rendered`, `IssueDetail.rendered`, `DocumentDetail.rendered`, `Thread.rendered`
  (Task 6); `_doc` acceptance helper (Task 5).
- Produces: `comment_lines(comments: Sequence[Comment], bodies: Sequence[str] = ()) -> list[str]`.

- [ ] **Step 1: Write the failing rendering rows — `show`**

In `tests/cli/commands/test_board.py`, add `Rendered,` after `Reference,` in the contract import.

In the table of `test_pretty_show_of_an_issue_is_brds_issue_text`, replace the row

```python
    pytest.param(_viewed(body="line one\n[[ghost]]"), f"{ISSUE_HEAD}\n\nline one\n[[ghost]]",
                 id="the body after an empty line, raw, links not rendered"),
```

with:

```python
    pytest.param(Viewed(IssueDetail(replace(ISSUE, body="line one\n[[ghost]]"), AWAY, (),
                                    rendered=Rendered("line one\n[[ghost]] (unresolved)", ()))),
                 f"{ISSUE_HEAD}\n\nline one\n[[ghost]] (unresolved)",
                 id="the body after an empty line, its links rendered (brd pretty.py:96)"),
    pytest.param(_viewed(body="line one\n[[ghost]]"), f"{ISSUE_HEAD}\n\nline one\n[[ghost]]",
                 id="with no rendered text the stored body is printed"),
```

In the table of `test_pretty_show_ends_with_the_comments_section`, replace the row

```python
    pytest.param(_talked(replace(SECOND, body="see [[ghost]]")), f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  see [[ghost]]",
                 id="a comment body printed raw, links not rendered"),
```

with:

```python
    pytest.param(Shown(CardDetail(C, (), HOME, "todo", (), (replace(SECOND, body="see [[ghost]]"),),
                                  rendered=Rendered("", ("see [[ghost]] (unresolved)",)))),
                 f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  see [[ghost]] (unresolved)",
                 id="a comment body rendered (brd pretty.py:99)"),
    pytest.param(Shown(CardDetail(C, (), HOME, "todo", (), (NOTE,), rendered=Rendered("", ("rendered one\nrendered two",)))),
                 f"{HEAD}\n\n── comments ──\nclaude · 2026-11-28 20:10\n  rendered one\n  rendered two",
                 id="a rendered comment body split into lines"),
    pytest.param(_talked(replace(SECOND, body="see [[ghost]]")), f"{HEAD}\n\n── comments ──\nme · 2026-11-29 08:00\n  see [[ghost]]",
                 id="with no rendered texts the stored comment body is printed"),
```

Below `TAGGED_PAPER = ...` add:

```python
PAPER_SHOWN = replace(PAPER, rendered=Rendered("# Notes\n\nSee [[x]] (unresolved).\n", ()))
```

In the table of `test_pretty_show_of_a_document_is_brds_document_text`, replace the first row

```python
    pytest.param(Displayed(PAPER), f"{DOC_HEAD}\n\n# Notes\n\nSee [[x]].\n",
                 id="header, path, an empty line, then the content raw, links not rendered (brd test_pretty.py:23)"),
```

with:

```python
    pytest.param(Displayed(PAPER_SHOWN), f"{DOC_HEAD}\n\n# Notes\n\nSee [[x]] (unresolved).\n",
                 id="header, path, an empty line, then the content, its links rendered (brd test_pretty.py:23)"),
    pytest.param(Displayed(PAPER), f"{DOC_HEAD}\n\n# Notes\n\nSee [[x]].\n", id="with no rendered text the stored content is printed"),
    pytest.param(Displayed(replace(PAPER_SHOWN, content="")), DOC_HEAD, id="an empty stored content prints none, rendered or not"),
```

In the table of `test_pretty_show_adds_the_reference_lines_before_the_comments`, replace the row whose id is
`"a document's tags, its content, then its references (brd test_pretty.py:35)"` with:

```python
    pytest.param(Displayed(replace(TAGGED_PAPER, referenced_by=(ASKED,), rendered=PAPER_SHOWN.rendered)),
                 f"{DOC_HEAD}\ntags: #design #wip\n\n# Notes\n\nSee [[x]] (unresolved).\n\n\nreferenced by: Q (issue)",
                 id="a document's tags, its rendered content, then its references (brd test_pretty.py:35)"),
```

Append at the end of the file:

```python
@pytest.mark.parametrize("flag", FLAGS)
@pytest.mark.parametrize("result, shown", [
    pytest.param(Shown(CardDetail(replace(C, description="after [[b1]]"), (), HOME, "todo", (),
                                  rendered=Rendered("after [[Tokenizer spike]]", ()))),
                 f"{HEAD}\n\nafter [[Tokenizer spike]]", id="a card's description rendered (brd test_pretty.py:4)"),
    pytest.param(Shown(CardDetail(replace(C, description=""), (), HOME, "todo", (), rendered=Rendered("x", ()))), HEAD,
                 id="an empty stored description prints none, rendered or not (brd pretty.py:96)"),
])
def test_pretty_show_prints_the_rendered_texts(client, flag, result, shown):
    assert client(board=_board(show=lambda cmd: result))(["show", "X", flag]).output == shown + "\n"


@pytest.mark.parametrize("result, pick, stored", [
    pytest.param(Shown(CardDetail(replace(C, description="see [[b1]]"), (), HOME, "todo", (), (replace(SECOND, body="[[b1]]"),),
                                  rendered=Rendered("see [[B]]", ("[[B]]",)))),
                 lambda data: (data["description"], data["comments"][0]["body"]), ("see [[b1]]", "[[b1]]"), id="a card"),
    pytest.param(Viewed(IssueDetail(replace(ISSUE, body="see [[b1]]"), AWAY, (), rendered=Rendered("see [[B]]", ()))),
                 lambda data: data["body"], "see [[b1]]", id="an issue"),
    pytest.param(Displayed(PAPER_SHOWN), lambda data: data["content"], "# Notes\n\nSee [[x]].\n", id="a document"),
])
def test_json_keeps_the_stored_texts(client, result, pick, stored):
    document = json.loads(client(board=_board(show=lambda cmd: result))(["show", "X"]).output)
    assert pick(document["data"]) == stored
```

- [ ] **Step 2: Write the failing rendering rows — `comment list`**

Append to `tests/cli/commands/test_comments.py`:

```python
@pytest.mark.parametrize("flag", FLAGS)
def test_pretty_list_prints_the_rendered_bodies_paired_by_position(client, flag):
    thread = Thread((NOTE, SECOND), ("line [[one]]\nline two", "hi [[there]] (unresolved)"))
    shown = client(board=_board(list_comments=lambda cmd: thread))(["comment", "list", "X", flag]).output
    assert shown == "claude · 2026-11-28 20:10\n  line [[one]]\n  line two\nme · 2026-11-29 08:00\n  hi [[there]] (unresolved)\n"


def test_a_listed_thread_keeps_the_stored_bodies_in_json(client):
    thread = Thread((NOTE,), ("rendered",))
    assert json.loads(client(board=_board(list_comments=lambda cmd: thread))(["comment", "list", "X"]).output)["data"] == [OBJECT]
```

- [ ] **Step 3: Write the failing acceptance tests**

Append to `tests/acceptance/test_refs.py`:

```python
def test_pretty_show_renders_links_by_title_brd_test_pretty_py_4(client, home):
    spike = _card(client, "Tokenizer spike")
    parser = _data(client(["add", "--title", "Parser", "--description", f"after [[{spike}]] and [[ghost]]"]))["id"]
    made = _data(client(["comment", "add", parser, f"see [[{spike}|the spike]]", "--author", "me"]))["created_at"]
    shown, raw = _shown(client(["show", parser, "--human"])), _data(client(["show", parser]))
    assert (shown, raw["description"], raw["comments"][0]["body"]) == (
        f"Parser  [todo]  ({parser})\n\nafter [[Tokenizer spike]] and [[ghost]] (unresolved)\n\nrefs: Tokenizer spike (card)"
        f"\n\n── comments ──\nme · {made[:16].replace('T', ' ')}\n  see [[the spike]]\n",
        f"after [[{spike}]] and [[ghost]]", f"see [[{spike}|the spike]]")


def test_pretty_show_of_an_issue_and_its_document_brd_test_pretty_py_23(client, tmp_path: Path, home):
    notes = _doc(client, tmp_path / "home", "notes.md", "# Notes\n", "notes")
    issue = _data(client(["issue", "open", "--title", "Q", "--body", "read [[notes]]"]))["id"]
    issue_text, doc_text = _shown(client(["show", issue, "--human"])), _shown(client(["show", notes, "--human"]))
    assert ("read [[notes]]" in issue_text, "referenced by: Q (issue)" in doc_text) == (True, True)


def test_pretty_show_renders_a_stem_by_the_owning_projects_document_brd_test_project_scope_py_850(client, tmp_path: Path,
                                                                                                  monkeypatch, home):
    _doc(client, tmp_path / "home", "notes.md", "# Home\n", "Home notes")
    _project(client, tmp_path / "away", monkeypatch)
    _doc(client, tmp_path / "away", "notes.md", "# Away\n", "Away notes")
    far = _data(client(["add", "--title", "Far", "--description", "see [[notes]]"]))["id"]
    monkeypatch.chdir(tmp_path / "home")
    assert _shown(client(["show", far, "--human"])) == f"Far  [todo]  ({far})\n\nsee [[Away notes]]\n\nrefs: Away notes (document)\n"


def test_pretty_comment_list_renders_links(client, home):
    b = _card(client, "B")
    a = _card(client, "A")
    _data(client(["comment", "add", a, f"see [[{b}]] and [[nowhere]]", "--author", "me"]))
    assert _shown(client(["comment", "list", a, "--human"])).splitlines()[1:] == ["  see [[B]] and [[nowhere]] (unresolved)"]
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest tests/cli tests/acceptance/test_refs.py -q`
Expected: FAIL — the rows expecting rendered text print the stored one (`[[ghost]]` without the marker, `see [[<id>]]`).
The rows named "with no rendered text …", "an empty stored … prints none" and the JSON rows pass already.

- [ ] **Step 5: Print the rendered texts**

In `unlit/cli/commands/board.py`, add `Rendered,` after `Reference,` in the contract import, and replace `comment_lines`,
`_described` and `_issue_text` with:

```python
def comment_lines(comments: Sequence[Comment], bodies: Sequence[str] = ()) -> list[str]:
    """`brd`'s text of `comments`, in their order: for each, `author · YYYY-MM-DD HH:MM`, then each line of its body
    after two spaces, the body being the one of `bodies` at the comment's position, its links rendered, or the stored
    one when `bodies` is empty."""
    lines: list[str] = []
    for comment, body in zip(comments, bodies or [comment.body for comment in comments], strict=True):
        lines.append(f"{comment.author} · {comment.created_at[:16].replace('T', ' ')}")
        lines += [f"  {line}" for line in body.splitlines()]
    return lines
```

```python
def _described(detail: CardDetail) -> str:
    parts = [f"{detail.card.title}  [{detail.status}]  ({detail.card.id})"]
    if detail.blockers:
        parts.append("blocked by: " + ", ".join(_entry(blocker, detail.owner) for blocker in detail.blockers))
    if detail.card.description:
        parts += ["", _own_text(detail.rendered, detail.card.description)]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments, _bodies(detail.rendered))]
    return "\n".join(parts)


def _issue_text(detail: IssueDetail) -> str:
    issue = detail.issue
    status = issue.status if issue.close_reason is None else f"{issue.status}: {issue.close_reason}"
    parts = [f"{issue.title}  [{status}]  ({issue.id})"]
    if detail.blocks:
        parts.append("blocks: " + ", ".join(f"[[{card.title}]]" for card in detail.blocks))
    if issue.body:
        parts += ["", _own_text(detail.rendered, issue.body)]
    parts += _reference_lines(detail.refs, detail.referenced_by)
    if detail.comments:
        parts += ["", "── comments ──", *comment_lines(detail.comments, _bodies(detail.rendered))]
    return "\n".join(parts)


def _own_text(rendered: Rendered | None, stored: str) -> str:
    return stored if rendered is None else rendered.body


def _bodies(rendered: Rendered | None) -> tuple[str, ...]:
    return () if rendered is None else rendered.comments
```

In `_document_text`, replace

```python
    if detail.content:
        parts += ["", detail.content]
```

with:

```python
    if detail.content:
        parts += ["", _own_text(detail.rendered, detail.content)]
```

In `unlit/cli/commands/comments.py`, in `list_comments`, replace

```python
        case Thread(comments):
            render("\n".join(comment_lines(comments)) if pretty else [comment_dict(comment) for comment in comments], pretty=pretty)
```

with:

```python
        case Thread(comments, bodies):
            render("\n".join(comment_lines(comments, bodies)) if pretty else [comment_dict(comment) for comment in comments],
                   pretty=pretty)
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/cli tests/acceptance -q`
Expected: PASS.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all clean.

- [ ] **Step 8: Commit**

```bash
git add unlit/cli/commands/board.py unlit/cli/commands/comments.py tests/cli/commands/test_board.py \
        tests/cli/commands/test_comments.py tests/acceptance/test_refs.py
git commit -m "feat: unlit show and comment list --pretty printing each link by its target's title, JSON kept raw"
```

---

## Self-review (planner)

**1. Spec coverage.**

| Spec requirement | Task |
|---|---|
| Parsing: regex, code spans (fences, inline, unclosed, same character, at least as long, text after markers, `splitlines` line ends), start inside a span skipped, target/alias split, empty target no link, positions, `None`/`""` | 1 |
| Resolving: uuid in any spelling → canonical, any project, no stem fallback; stem normalisation, owner's document, ASCII case | 1 (`entity_target`, `stem_of`), 3 (`_resolved`, rows) |
| `reindex`: own text (description, body, backup decoded with replacement, `""` without), comment bodies, owner, drop unresolved and self, one atomic step, explicit untouched, idempotent | 2 (`relink`), 3, 5 (backup) |
| `reindex_mentions`: LIKE with escapes and ASCII folding for cards/issues/comments; backups by `.lower()`; other projects never; no widening | 4, 5 |
| When reindexing happens (add, update, issue open/update, comment add/delete, sync on `store` only, `doc add`, `doc update` rename by `.lower()`) and not otherwise | 3, 5 |
| `show` reads references after the whole sync | 5 (`sync_all` builds details after the loop) |
| `--pretty` rendering, against the owner, where it applies and where not, JSON raw, empty stored text prints nothing, comment line splitting | 6, 7 |
| Logic `links.py` (`LinkToken`, `parse_links`, `entity_target`, `stem_of`, `render_links`) | 1, 6 |
| Port, adapter, fake (`relink`, `mentioning`; fake reaches issue and comment fakes; fake folds ASCII only; fake `relink` raises on a repeat) | 2, 4 |
| Services: `LinkService`; four services call it; `CommentService` constructor; `_sync` reindexes on store; show fills rendered | 3, 5, 6 |
| What the answer carries: `Rendered`, defaulted `rendered` last on the three details, re-exported; `Thread` rendered bodies; CLI defaults | 6, 7 |
| Wiring in `bootstrap/app.py` and `helpers.py` | 3, 4, 5 |
| Tests: unit table; use-case rows of every file named; adapter rows; rendering rows (`test_board.py` 851, 882, 906-938, 1028; `test_comments.py`); acceptance rows | 1-7 |
| Error paths table | 3 (unknown id, self, uuid-looking, code, `[[]]`), 5 (non-UTF-8, no backup, delete), 6 (forgotten target), 2 (write failing rolls back), 3 (refused update reindexes nothing) |
| Gates | every task |

Refinements recorded: `LinkService` lives in `application/services/link_service.py` and is reached through the controller
only; `CommentService.list_comments` returns the comments and their rendered bodies and the controller builds the
`Thread`; `DocumentService.sync_all` syncs every document before building any detail (this fixes the `show` trap for
every caller, `doc list` included, whose summaries never print references); every link acceptance row lives in
`tests/acceptance/test_refs.py` beside the reference helpers it uses, instead of spreading over five files.

**2. Placeholder scan.** No "TBD", no "similar to", every code step has its code. The two mechanical steps (Task 6 Step 7
sed and imports) name the exact command, the files and the expected `ruff` result.

**3. Type consistency.** `relink(src_id: str, dst_ids: Sequence[str])` (Tasks 2, 3); `mentioning(project_id, stem) ->
tuple[str, ...]` (Tasks 4, 5); `LinkService(cards, issues, comments, documents, backups, refs)` in `helpers.py` and
`app.py`; `links` last in each service constructor; `_resolved(target, owner, graph)` used by `reindex` and `rendered`;
`Rendered(body, comments)` used by builders, services and CLI; `Thread(comments, rendered)` matched as
`Thread(comments, bodies)` in the CLI; `comment_lines(comments, bodies=())`.

**4. Review Focus.** Five lines above, each with its pinning test in the owning task.

**5. Dry run.** Every task's code blocks were applied in order to a scratch state of this worktree at `39b6afd` and then
reverted: after Task 1, 2, 3, 4, 5 and 7, `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` were
clean (2740 tests after Task 7); Task 6 Step 9 failed as stated (70 use-case failures) before Step 10. The two
corrections that run found are folded into Task 6 Step 7: the one `E501` the sed causes, and the `test_close_issue.py`
comparison of a `show` detail with a `next` one.
<!-- task-pipeline: validated -->
