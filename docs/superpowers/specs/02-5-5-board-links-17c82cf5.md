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
