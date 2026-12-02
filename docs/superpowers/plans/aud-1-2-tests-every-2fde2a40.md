# AUD.1.2 Every Findings entry names what closes it — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a guard test under `tests/architecture/` that fails, listing every problem at once, when a findings entry of a map under `docs/project/engine-test-map/` ends in no closing statement (or a map has no findings section); rewrite the closing of the 143 entries it reports today, and add the five `engine-deviations.md` sections five of those closings point to.

**Architecture:** One test file, `tests/architecture/test_findings_name_their_closing.py`, holds a pure reader `_problems(maps) -> list[str]` over text (no disk), a table test that proves the reader is not vacuous, and the guard that runs the reader on the real tree. The guard function itself is added last (Task 5), after the map text is fixed, so no commit leaves the suite red; until then a one-line progress command runs the same reader over the real maps. A guard write-up goes under `docs/project/artifacts/guards/`.

**Tech Stack:** Python 3.13 stdlib (`re`, `pathlib`), pytest, ruff, xarch. Run everything with `uv run`.

**Spec:** `docs/superpowers/specs/aud-1-2-tests-every-2fde2a40.md` (prepended in full below, after Review Focus).

## Global Constraints

- The test file is `tests/architecture/test_findings_name_their_closing.py`; `uv run xarch where` gives it as "test, guard tier", fakes not importable, test code "from tests/architecture/ only".
- Shaped like `tests/architecture/test_rules.py` and its sibling `tests/architecture/test_map_rows_name_real_tests.py`: module-level `PROJECT = Path(__file__).parents[2]`, plain `def test_...`, one `assert` whose message carries every problem.
- A table test: one function, every row a `pytest.param(..., id="<sentence stating the outcome>")`, no `if`/`match`/`try`/`for`/`while` in the body. A standalone test is named for its outcome.
- No `#` comments in Python under `unlit/` and `tests/`; docstrings state the contract only; no wall-clock assertions.
- Report lines, exactly: `docs/project/engine-test-map/<map>:<entry line>: finding names no closing` and `docs/project/engine-test-map/<map>: no Findings section`, sorted, de-duplicated.
- An entry's rewrite changes only its closing (and, where the closing sat mid-entry, the sentence order); the finding's other words stay. Keep each entry's line count where a rewrap allows (preferred, not required).
- Change nothing under `unlit/`, `tests/scenario/`, `tests/architecture/test_rules.py`, `tests/architecture/test_map_rows_name_real_tests.py`, `pyproject.toml` or the profile; create nothing under `.claude/`. Do not edit any existing test. Never loosen the guard to make it pass.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Ruff settings that bite here (`ruff.toml`): line length 140; `parametrize` names as one comma-separated string, values a list, rows `pytest.param`. `tests/**` is exempt from return annotations.
- Never use `pkill`/`killall`; bound a slow run with `timeout 300 uv run pytest ...`.

## How the line numbers below are meant

Every `<map>:<line>` in this plan is the entry's first line **before any edit** (the line the guard reports today). Edits that add a line move the entries below them, so find each entry by its number and text, and inside one file work from the bottom entry up. The progress command (Task 1, Step 6) always prints current line numbers.

## Measured today

A prototype of exactly the reader of Task 1 reads 441 entries and reports 143: 121 in per-map sections, 22 in `README.md`. They split by spec rule as: 6.1, 106 per-map entries (Task 4); 6.2, 10 per-map + 17 README entries (Task 3); 6.3, 5 per-map + 5 README entries (Task 2); 6.4, none. Every edit in Tasks 2-4 was checked against that prototype: each old text occurs once in its entry, and each edited entry passes. No map lacks a findings section (the five with no findings say so as prose, which passes).

Conformant-but-disagreeing pairs (per-map and README mirror both close, differently), for the final note only, not to be edited: `test_writer.md` Finding 1 (`None, by design`) / README l. 434 (`Milestone 5`); `test_checkpoints.md` Finding 1 (`None, by design`) / README l. 400 (`Milestone 5`); `test_outbox.md` Finding 1 (`None, by design`) / README l. 416 (`Milestone 5`); `test_journal.md` Finding 2 (`None, by design`) / README l. 349 (``Closed by card `f2717cab` ``).

## Review Focus

1. `Milestone 2, the maintainer's call` passes while `Milestone 2.`, `Milestone 2, as in am.` and `Milestone 50.` are reported (the later-milestone form allows only 3, 4, 5 with no digit after); pinned by the rows "milestone 2 alone is reported" and "milestone 50 and milestone 2 without the maintainer's call are reported".
2. `README.md` has two findings sections with a `### Milestone-wide findings` inside each, and between them `## Milestone 2: the files mapped`, whose lists must not be read; pinned by "an entry under a milestone-wide subheading is read" and "a section between two findings sections is not read".
3. A link that wraps a line after a closing (`[test_store.md, Finding⏎ 11](...)`) is joined with a space and must not start a sentence, also after the deviation form's own link; pinned by "a link after the closing passes" and "a link wrapped after a deviation closing passes".
4. A bold lead ending in `.**` followed by the closing passes, while a bold lead that is the whole entry is reported; pinned by "a bold lead followed by the closing passes" and "a bold lead that is the whole entry is reported".
5. A map whose text is empty must be reported as having no findings section, not crash; pinned by "an empty map is reported as having no findings section". And editing ~143 entries by hand can shift a test-table line: Task 5 runs the whole suite (AUD.1.1's guard included), not only the new test.

---

# The spec (prepended verbatim)

# AUD.1.2 tests: every Findings entry names the milestone or card that closes it

Card `2fde2a40`, the second subtask of story S1 ("The three meta-tests", `5d0c205a`) of the audit milestone
(`c2ae8a53`, "Audits: three axes, three meta-tests, and a run of them when a milestone finishes"). The milestone has no
design document under `docs/superpowers/specs/`; its card description is the parent design and is cited below as
"milestone l. N" (the lines of `brd show c2ae8a53-d192-4ef0-afd7-c08e03663982`'s `description`). The story card says
only: "Mechanical checks that run on every gate through `uv run pytest -q`, in `tests/architecture/`." The sibling
spec `docs/superpowers/specs/aud-1-1-tests-every-42bb1425.md` (AUD.1.1, merged as `ecb78ca`) set the shape this card
follows.

This card adds one test file under `tests/architecture/`, one guard write-up under `docs/project/artifacts/guards/`,
rewrites the closing of every `## Findings` entry the new test shows to have none, and adds five sections to
`docs/project/engine-deviations.md` so that five of those closings are true. It changes nothing under `unlit/`, nothing
in the profile, and no existing test.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| Three meta-tests live in `tests/architecture/`, so `uv run pytest -q` runs them on every card and on integrate; this card is the second: "every `Findings` entry names the milestone that closes it" | milestone l. 10; story S1 |
| What `xarch` can enforce, `xarch` enforces; no check here repeats a profile check | milestone l. 3; card |
| Read each map's `## Findings` section and `README.md`'s `Milestone N: findings` lists; every entry ends in a closing statement: `Closed by card ...`, `Milestone 3\|4\|5`, `Milestone N, the maintainer's call`, `None, by design`, or `Closed by ...` pointing to `docs/project/engine-deviations.md`; an entry with none is reported | card |
| Where a real map's entry has no closing, fix the entry's text, picking the true closing from the entry itself; if unsure, `Milestone 5` only when the entry says the code arrives there, else the maintainer's call; never loosen the test | card |
| The closing words and what each means: "Closed by card" names the card that proves or removes it; "Milestone 3/4/5" the later milestone whose code does; "Milestone 2, the maintainer's call" a choice flagged for the maintainer, settled by landing the milestone; "None, by design" a choice or fact that leaves nothing to close | `docs/project/engine-test-map/README.md` l. 63-64, l. 263-268 |
| Deviations from `am` are listed in `docs/project/engine-deviations.md`; each section is a place where `unlit` does something other than `am` because `am` has a defect the maintainer chose to fix | card (maintainer's standing rule); `docs/project/engine-deviations.md` l. 3-6 |
| The guard tier reads the source tree and fails on a rule, whatever the app does; it lives in `tests/architecture/` | `docs/project/testing.md` l. 44, l. 102-105 |
| A guard the project adds itself is a check under `tests/architecture/`, written up from `artifacts/guards/_template.md` | `docs/project/testing.md` l. 402; `docs/project/architecture.md` l. 77 |
| A test under `tests/architecture/` is shaped like `tests/architecture/test_rules.py` (module-level `PROJECT = Path(__file__).parents[2]`, plain `def test_...`, one `assert` whose message carries every problem); in practice like its sibling `tests/architecture/test_map_rows_name_real_tests.py` | card; `tests/architecture/test_rules.py` l. 1-11 |
| A table test: one function, every row a `pytest.param(..., id="<sentence stating the outcome>")`, no branch or loop in the body; a standalone test is named for its outcome | `docs/project/testing.md` l. 188-197, l. 231-237, l. 340-348 |
| `uv run xarch where tests/architecture/test_findings_name_their_closing.py` gives "test, guard tier", fakes not importable, test code "from tests/architecture/ only" | `AGENTS.md`; card |
| No `#` comments in Python under `unlit/` and `tests/`; contract-only docstrings; no wall-clock assertions | card |
| Never loosen the profile, a guard, a gate or an existing test; never edit `tests/scenario/`, `tests/architecture/test_rules.py`, `/home/mtts/Code/agent-manager-pin`, `~/.local`; never `uv tool install` | card; `AGENTS.md` |
| An obvious, fixable issue is fixed | card (maintainer's standing rule) |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green when this card ends | card |
| A rule that blocks the work: stop and say so; do not work around it | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `tests/architecture/test_findings_name_their_closing.py` (new): the guard test and the table test of its reader
   (section 5).
2. `docs/project/artifacts/guards/findings-name-their-closing.md` (new): the write-up of the guard, from
   `docs/project/artifacts/guards/_template.md`.
3. The text of every findings entry the guard reports, in the per-map `## Findings` sections and in `README.md`'s
   `## Findings` and `## Milestone 2: findings` (section 6).
4. Five new sections of `docs/project/engine-deviations.md` (section 6.3), the deviations the closings of section 6.3
   point to.

Out of scope:

- AUD.1.1 (`42bb1425`, done): the test-map rows. This card does not touch test tables, and does not edit
  `tests/architecture/test_map_rows_name_real_tests.py`.
- AUD.1.3 (`e3a5abae`): the wall-clock assertion scan and its shared wait helper.
- The audit skill, its axes' `CHECKLIST.md` files, and `.claude/workflows/audit.js` (later stories); this card creates
  nothing under `.claude/`.
- Whether a closing is true: that `Closed by card` names a real card that did close it, that the milestone named will
  bring the code, that a `None, by design` is a real choice. That is judgment (the parity axis, milestone l. 8). This
  card only makes the closings of the entries it rewrites true, by section 6's rules.
- Whether a per-map entry and its `README.md` mirror carry the same closing. Where both already conform and disagree
  (`test_writer.md` Finding 1 says `None, by design`, its mirror README entry 58 says `Milestone 5`), this card leaves
  them as they are and lists them in its final note for the maintainer; it does not check agreement mechanically.
- Whether every per-map finding has a `README.md` mirror, and the numbering of either list.
- Prose that is not an entry: a section's lead paragraph, bold map-name lines (`**test_census.md**`), a closing
  paragraph that is not numbered (`test_prompt.md`'s last paragraph of `## Findings`), `Here "design" means ...`.

## 3. Definitions

- **Map.** Each `*.md` file directly under `docs/project/engine-test-map/`, `README.md` included.
- **Findings section.** A line that is exactly `## Findings` or `## Milestone <digits>: findings`, and every line after
  it up to, not including, the next line starting with `## ` (or the end of the file). A `### ` heading inside it
  (`### Milestone-wide findings`, `README.md` l. 205 and l. 745) does not end it: its entries are entries of the section.
- **Entry.** Inside a findings section, a line that starts at column 0 with `<digits>. ` or `- ` starts an entry. Every
  following non-blank line that does not itself start an entry and does not start with `#` belongs to the entry
  (indented continuations, nested bullets and markdown's lazy, unindented continuations alike). A blank line ends the
  entry. An entry's **text** is its lines, each stripped, joined with one space, with the leading `<digits>. ` or `- `
  removed. Its **line** is the 1-based line number of its first line.
- **Last sentence.** The entry's text is split at every sentence end: a `.`, `!` or `?`, optionally followed by `**`,
  then whitespace, then an upper-case ASCII letter, a backtick or `*`. The last piece is the last sentence. So
  `l. 172` and `e.g. 3` do not end a sentence (a digit follows), a link after the closing (`Milestone 5.
  [test_dag.md, Finding 1](test_dag.md#findings)`) stays in the last sentence (`[` does not start one), and a bold lead
  (`**Lead.** None, by design.`) ends a sentence.
- **Closing statement.** The last sentence starts with one of:

  | Form | Pattern at the start of the last sentence | Example |
  |---|---|---|
  | card | `` Closed by card `<8 lower-case hex digits>` `` | ``Closed by card `67137ec6`.`` |
  | deviation | `Closed by `, and the last sentence contains a markdown link whose target ends in `engine-deviations.md` (an `#anchor` after it allowed) | ``Closed by `6e3be04`: both agree now; see [engine-deviations.md](../engine-deviations.md).`` |
  | later milestone | `Milestone 3`, `Milestone 4` or `Milestone 5`, or `Milestones ` followed by `3`, `4` or `5`, the digit not followed by another digit | `Milestone 5.`, `Milestone 5, when a writer runs beside readers.`, `Milestones 3 and 5.` |
  | the maintainer's call | `Milestone <digits>, the maintainer's call` (straight apostrophe) | `Milestone 2, the maintainer's call.` |
  | by design | `None, by design` | `None, by design (see milestone-wide finding 1).` |

  Matching is case-sensitive: `milestone 5` in lower case, `Closed by card 03.2.1.3`, `Milestone 2.` alone, `None.`,
  `None, because ...`, `Flagged for the maintainer.`, `Closed.`, and `Closed by <test>` with no link to
  `engine-deviations.md` are not closings. A closing that is not in the last sentence (`Closed by card `x`. The five
  tests ...`) is not one.

## 4. Behaviour

The guard reads every map and fails when a map has no findings section or an entry of a findings section has no
closing statement. When it fails, its single assertion message lists every problem, one per line, sorted, with no
duplicates, each of the form:

```
docs/project/engine-test-map/<map>:<entry line>: finding names no closing
docs/project/engine-test-map/<map>: no Findings section
```

A findings section with no entry (`None. ...`, `None yet. ...` as prose, `test_errors.md`, `test_stop.md`,
`test_declared.md`, `test_integrate.md`, `test_task.md`) passes. The guard never crashes on a map: an empty map is
reported as having no findings section, and nothing else in a map's text raises.

The guard passes on the real repository once section 6 is done.

## 5. Tests

All in `tests/architecture/test_findings_name_their_closing.py`, guard tier: the file reads the source tree (the maps)
and fails on a rule of the project, whatever the app does (`testing.md` l. 102-105); `xarch where` places it there. The
reader is private helpers in the same file, written as one pure function over text so it can be tested without the
disk:

- `_problems(maps: dict[str, str]) -> list[str]`: `maps` maps a map's file name (`test_x.md`, `README.md`) to its text.
  It answers the sorted, de-duplicated report lines of section 4. It reads nothing from the disk. Its helpers are used
  by it, so `xarch check --strict` finds no dead code.

Tests:

1. `test_every_finding_names_what_closes_it` (standalone, the guard): builds `maps` from
   `PROJECT / "docs/project/engine-test-map"` (`glob("*.md")`, keyed by `path.name`), then
   `assert problems == [], "\n".join(problems)`. Guard tier: it is the rule run on the real tree.
2. `test_the_findings_reader_reads_every_entry_and_reports_each_without_a_closing` (a table,
   `pytest.mark.parametrize("maps, problems", [...])`, body `assert _problems(maps) == problems`, no branch): proves the
   reader is not vacuous, since test 1 passing on a clean tree proves nothing on its own. Guard tier, beside the guard
   it proves; it reads no disk. One `pytest.param` per row, each `id` a lower-case sentence stating the outcome:
   1. an entry ending `Closed by card` with an id passes;
   2. `Closed by card` with a dotted number and no backticked id is reported;
   3. `Closed by` with a link to `engine-deviations.md` passes;
   4. `Closed by` a backticked test with no link to `engine-deviations.md` is reported;
   5. `Milestone 4.` passes;
   6. `Milestones 3 and 5.` passes;
   7. `Milestone 5, when a writer runs beside readers.` passes;
   8. `Milestone 2.` alone is reported;
   9. `Milestone 2, the maintainer's call.` passes;
   10. `None, by design (a reason).` passes;
   11. bare `None.` is reported;
   12. `Flagged for the maintainer.` is reported;
   13. a lower-case `left for milestone 5` in the last sentence is reported;
   14. a closing in an earlier sentence followed by another sentence is reported;
   15. a link after the closing passes;
   16. a backticked sentence after the closing (``Milestone 5. `x` stays open.``) is reported;
   17. an abbreviation like `l. 172` does not end the sentence (``None, by design (design l. 172).`` passes and
       ``Left as in design l. 172.`` is reported);
   18. a bold lead followed by the closing passes (`**Lead.** None, by design.`);
   19. an entry wrapped over indented continuation lines is read whole and reported at its first line (the closing on
       the continuation line passes in one row, its absence is reported at the first line in another);
   20. an unindented lazy continuation line belongs to the entry;
   21. a `- ` bullet entry is read like a numbered one;
   22. a findings section whose only body is a `None. ...` paragraph passes;
   23. a lead paragraph and a bold map-name line in a section are not entries;
   24. a numbered list under the next `## ` heading (`## Tests`) is not read;
   25. an entry under `### Milestone-wide findings` inside the section is read;
   26. an entry of `## Milestone 2: findings` is read;
   27. a map with no findings section is reported;
   28. problems from two maps and two entries come back sorted, each once.

No test asserts on time. No fake: nothing is faked, the reader takes text.

## 6. Entry corrections

Measured with a prototype of sections 3-4 over the 441 entries of today's maps: about 145 entries have no closing (about 122 in
per-map sections, 23 in `README.md`). The finished guard is the authority: the implementer runs it, fixes every line it
reports by the rules below, and re-runs it until it passes. An entry's rewrite changes only its closing (and, where the
closing used to sit mid-entry, the sentence order); the finding's other words stay. Keep each entry's line count where
a rewrap allows, so other line references stay close; this is preferred, not required.

### 6.1 Rule: the README mirror's closing wins

Most per-map entries have a mirror in `README.md` (the entry whose link reads `[<map>, Finding N](<map>#findings)`;
for a map with `- ` bullets, Finding N is the N-th bullet). When the mirror's last sentence is a closing statement,
the per-map entry gets the same closing as its last sentence: replace the old closing words (`Flagged for the
maintainer.`, `None.`, `The bundles are unchanged.` and the like) with it, or append it after the entry's last sentence
when the entry has no closing words. Where the old words carried information (`Flagged for the maintainer: milestone
5's replay of the run itself is where ...`), keep the information in the closing (`Milestone 5: its replay of the run
itself is where ...`).

This covers, among others: every `Flagged for the maintainer` entry of `test_backup.md`, `test_checkpoints.md`,
`test_cli.md`, `test_cli_backup.md`, `test_contention.md`, `test_control.md`, `test_events.md`, `test_journal.md`,
`test_leases.md`, `test_outbox.md`, `test_queries.md`, `test_replay.md`, `test_store.md`, `test_writer.md` and
`outside_proof.md`; `test_cli.md`'s `Story S6's outside proof closes it` entries and `test_cli_read_only.md` Findings
2-6 (mirror: `Milestone 2, the maintainer's call.`); the brief maps' entries (mirror: `None, by design.`);
`test_limits.md` (`Milestone 3.`), `test_models.md` (`Milestone 5.`), `test_phases.md` 1-2, `test_prompt.md` 1, 3, 5, 6
(`Milestone 4.`); `test_db.md` 6 and 9, `test_projects.md` 3, `test_control.md` 2 (their mirror's `Closed by card`, the
id backticked, any dotted card number kept after it in parentheses); `test_paths.md` 1, 4 and `test_reducers.md` 3, 5
(their mirror's `Closed by <commit>: ...; see [engine-deviations.md](../engine-deviations.md).`).

### 6.2 Entries whose mirror has no closing either

Both the per-map entry and its mirror get the closing below, in the same words.

| Entry (map Finding / README entry) | Closing | Why, from the entry |
|---|---|---|
| `test_results.md` 1 / README 7 | ``Closed by card `c386b8bf` (03.1.4.3).``, moved to the end | The entry opens with it; `docs/superpowers/specs/03-1-6-1-docs-the-bc54c9b2.md` l. 177 confirms 03.1.4.3 closed it |
| `test_reducers.md` 4 / README 13 (l. 115) | `None, by design.` | It records a carry (README's `None, because this records a carry`) |
| `test_loader.md` 3 / README l. 127 | `Milestone 1, the maintainer's call.` | "The map names no milestone"; the entry does not say where the code arrives |
| `test_loader.md` 5 / README l. 132 | `Milestones 3 and 4.` | It says `dispatch.py` and `phases.py`'s loading belong to milestone 4 and `harness/claude.py` to milestone 3 |
| `test_critic_briefs.md` 3 / README l. 144 | `Milestone 1, the maintainer's call.` | "An open point, pinned, not resolved"; no milestone named |
| `test_prompt.md` 4 / README l. 183 | `Milestone 1, the maintainer's call.` | "The milestone that brings the caller proves it"; no milestone named |
| README 45 (l. 199, `test_prompt.md`'s closing paragraph) | `None, by design.` | It records a fact (`None, because this records a fact`); the map's paragraph is not an entry and is not edited |
| README milestone-wide 1 (l. 207) | `None, by design.` | It records a count (27, not 29), as `test_loader.md` 1 does |
| README milestone-wide 2 (l. 209) | `Milestone 1, the maintainer's call.` | The board port's map is still not in the folder; no milestone named |
| README milestone-wide 3 (l. 213) | `Milestone 1, the maintainer's call.` | The `am` meta tests have no milestone |
| `test_paths.md` 5 / README l. 283 | ``Closed by `a375939`: it is read as UTC; see [engine-deviations.md](../engine-deviations.md).``, as its own sentence | The closing sits after a `;`, not at a sentence start |
| `test_db.md` 1 / README l. 299 | `None, by design.`, the sentence naming its pin kept before it | Migration is not brought over (design l. 100-101); the refusal is the design, pinned |
| `test_db.md` 12 / README l. 708 | no change | `Milestone 5, when a writer runs beside readers.` is a closing (section 3) |
| `test_contention.md` 3 / README l. 335 | ``Closed by `78fa7bf`: ...; see [engine-deviations.md](../engine-deviations.md).`` | Its deviation, "The writer's busy timeout is 250 ms", names commit `78fa7bf` |
| `test_cli.md` 31 / README l. 735 | ``Closed by `265c5ed`: every datetime prints `.isoformat()`; see [engine-deviations.md](../engine-deviations.md).`` as the last sentence | The closing sits before a further sentence |
| README milestone-wide 1 (l. 747) | `Milestone 5.` | "reach the running app with the write commands, in milestone 5" |
| README milestone-wide 2 (l. 753) | `None, by design.` | Not brought over (design l. 100-101) |
| README milestone-wide 3 (l. 757) | `Milestone 2, the maintainer's call.` | The same choice as `outside_proof.md` 2, whose closing it is |

A commit or card id above is read from the entry, its mirror or its `engine-deviations.md` section; the implementer
checks each with `git show --stat <commit>` before writing it.

### 6.3 Fixed defects of `am` not yet in `engine-deviations.md`

Five entries say `Closed by <test>` (or `Closed.`) for a place where `am` had a defect that `unlit` fixed: each is a
deviation from `am` by the definition of `engine-deviations.md` l. 3-6, and none is listed there. The fix is a section
per deviation in `docs/project/engine-deviations.md`, in that file's format (`**`am`.**`, `**`unlit`.**`, `**Differs
from.**`, `**Commit.**`, `**Milestone 5.**`), written from the entry's own words, and the closing
``Closed by `<test as the entry names it>`; see [engine-deviations.md](../engine-deviations.md).`` in the per-map entry
and its mirror:

| Entry (map Finding / README line) | Deviation |
|---|---|
| `test_writer.md` 6 / README l. 445 | A `COMMIT` that fails rolls back in `immediate`, so the next job starts clean |
| `test_control.md` 11 / README l. 712 | A heartbeat error other than `StoreBusyError` is logged and the heartbeat keeps beating |
| `test_control.md` 12 / README l. 717 | `LiveControl` runs every database call off the event loop thread |
| `test_replay.md` 8 / README l. 729 | `replay` and `diverging` skip a line outside `NODE_KINDS` |
| `test_store.md` 11 / README l. 739 | `DbRunStore.read` runs a read in one `read_snapshot` |

`**Commit.**` is the commit that brought the test the entry names (`git log --format=%h -S'<test name>' | tail -1`;
`300f085` for all five today). `**Differs from.**` names `am`'s behaviour and says no recording holds an output that
depends on it, as each entry says (search `tests/scenario/recordings/*.json` to confirm, read-only); if one does, say
which, and `**Milestone 5.**` says what the replay must expect, else `The replay need expect nothing.`

### 6.4 Anything else the guard reports

Any further entry is fixed by the same order: the mirror's closing (6.1); else the closing the entry's own words give
(a card id it names as closing it, a milestone it says brings the code, a fixed `am` defect as in 6.3, a recorded choice
or fact as `None, by design`); else `Milestone <the map's milestone>, the maintainer's call`. A per-map map's milestone
is the one whose `README.md` section lists it (`## Findings` is milestone 1, `## Milestone 2: findings` milestone 2).
An entry whose true closing cannot be told from its text and that the maintainer's call does not fit is a stop-and-say,
not a guess.

The commit message lists the counts of entries rewritten per rule (6.1, 6.2, 6.3, 6.4), names every entry of 6.2, 6.3
and 6.4 as `<map>:<line>: <old closing words> -> <new closing>`, and names the five new `engine-deviations.md` sections.

## 7. Done when

- `uv run pytest -q tests/architecture/test_findings_name_their_closing.py` passes, and fails (with every problem
  listed) if any one rewritten closing is set back.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green; in particular
  `tests/architecture/test_map_rows_name_real_tests.py` still passes after the map edits.
- `docs/project/artifacts/guards/findings-name-their-closing.md` follows the template's headings: Refuses (a findings
  entry of a test map whose last sentence is none of the five closings, or a map with no findings section), Why (the
  maintainer lands a milestone from the findings; an entry with no closing is a gap no one owns), Caught by
  (`tests/architecture/test_findings_name_their_closing.py`), Standard ("review only"), When it fires (give the entry
  its true closing, by section 6's order: the README mirror's, else the entry's own words, else the map's milestone and
  the maintainer's call; never write a closing the entry does not support to silence it, never loosen the guard).
- `docs/project/engine-deviations.md` has the five sections of 6.3, and every `Closed by ...` deviation closing written
  by this card links to it.
- Nothing under `unlit/`, `tests/scenario/`, `tests/architecture/test_rules.py`,
  `tests/architecture/test_map_rows_name_real_tests.py`, `pyproject.toml` or the profile changed; nothing under
  `.claude/` was created.
- The final note names the conformant-but-disagreeing pairs found (at least `test_writer.md` Finding 1 against README
  entry 58) for the maintainer.

## 8. Review focus for the planner

- A link that wraps a line (`[test_store.md, Finding⏎ 11](...)`) is joined with a space and must still not start a
  sentence; the deviation form's link may sit before that trailing link.
- `Milestone 2, the maintainer's call` must pass while `Milestone 2.` alone and `Milestone 2, as ...` must not: the later
  milestone form allows only 3, 4 and 5, and `Milestone 5` followed by `0` (a `Milestone 50`) is not milestone 5.
- `README.md` has two findings sections and a `### Milestone-wide findings` inside each; the section must end only at
  the next `## ` line (`## Milestone 2: the files mapped`, `## Not yet brought over`), and the table and lists of
  `## Milestone 2: the files mapped` between them must not be read.
- Editing some 145 entries by hand invites a slip that shifts a test table's line; AUD.1.1's guard and this one both
  compute lines live, but the planner should run the whole suite after the map edits, not only the new test.
- A per-map entry whose first line is a bold lead ending in `.**` and whose only other sentence is the closing must
  pass; one whose bold lead is the whole entry must be reported.

---

# Tasks

## The progress command

Tasks 1-4 use this command to run the reader over the real maps before the guard test exists (run from the repository root). It prints every report line and then `<N> left`:

```bash
uv run python -c "import sys; from pathlib import Path; sys.path.insert(0, 'tests/architecture'); from test_findings_name_their_closing import _problems, MAPS; p = _problems({f.name: f.read_text() for f in Path(MAPS).glob('*.md')}); print('\n'.join(p)); print(len(p), 'left')"
```

### Task 1: The findings reader and its table test

**Files:**
- Create: `tests/architecture/test_findings_name_their_closing.py`

**Interfaces:**
- Consumes: nothing.
- Produces: in `tests/architecture/test_findings_name_their_closing.py`, the module constant `MAPS = "docs/project/engine-test-map"` and `_problems(maps: dict[str, str]) -> list[str]` (map file name → text, to sorted distinct report lines). Task 5 adds the guard function beside them; Tasks 2-4 call `_problems` through the progress command.

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where tests/architecture/test_findings_name_their_closing.py`
Expected: `kind: test, guard tier`, `fakes: may not import them`, `test code: from tests/architecture/ only`.

- [ ] **Step 2: Write the failing table test**

Create `tests/architecture/test_findings_name_their_closing.py` with exactly:

```python
"""Guard: every findings entry of the engine test map ends in a statement of what closes it."""

import re

import pytest

MAPS = "docs/project/engine-test-map"


_F = "## Findings\n\n"
_AT_3 = [f"{MAPS}/m.md:3: finding names no closing"]


@pytest.mark.parametrize("maps, problems", [
    pytest.param({"m.md": _F + "1. A gap. Closed by card `67137ec6`.\n"}, [],
                 id="an entry closed by a card id passes"),
    pytest.param({"m.md": _F + "1. A gap. Closed by card 03.2.1.3.\n"}, _AT_3,
                 id="closed by a dotted card number with no backticked id is reported"),
    pytest.param({"m.md": _F + "1. A gap. Closed by `6e3be04`: both agree now; see [engine-deviations.md](../engine-deviations.md).\n"}, [],
                 id="closed by with a link to engine-deviations.md passes"),
    pytest.param({"m.md": _F + "1. A gap. Closed by `L::test_a`.\n"}, _AT_3,
                 id="closed by a test with no link to engine-deviations.md is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n"}, [],
                 id="a later milestone passes"),
    pytest.param({"m.md": _F + "1. A gap. Milestones 3 and 5.\n"}, [],
                 id="two later milestones pass"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 5, when a writer runs beside readers.\n"}, [],
                 id="a later milestone followed by when it closes passes"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 2.\n"}, _AT_3,
                 id="milestone 2 alone is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 50.\n2. A gap. Milestone 2, as in am.\n"},
                 [f"{MAPS}/m.md:3: finding names no closing", f"{MAPS}/m.md:4: finding names no closing"],
                 id="milestone 50 and milestone 2 without the maintainer's call are reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 2, the maintainer's call.\n"}, [],
                 id="the maintainer's call passes"),
    pytest.param({"m.md": _F + "1. A choice. None, by design (a reason).\n"}, [],
                 id="none by design with a reason passes"),
    pytest.param({"m.md": _F + "1. A gap. None.\n"}, _AT_3,
                 id="a bare none is reported"),
    pytest.param({"m.md": _F + "1. A gap. Flagged for the maintainer.\n"}, _AT_3,
                 id="flagged for the maintainer is reported"),
    pytest.param({"m.md": _F + "1. A gap left for milestone 5.\n"}, _AT_3,
                 id="a milestone in lower case is reported"),
    pytest.param({"m.md": _F + "1. Closed by card `67137ec6`. The five tests stay.\n"}, _AT_3,
                 id="a closing followed by another sentence is reported"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 5. [test_dag.md, Finding 1](test_dag.md#findings)\n"}, [],
                 id="a link after the closing passes"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 5. `x` stays open.\n"}, _AT_3,
                 id="a backticked sentence after the closing is reported"),
    pytest.param({"m.md": _F + "1. A choice. None, by design (design l. 172).\n2. Left as in design l. 172.\n"},
                 [f"{MAPS}/m.md:4: finding names no closing"],
                 id="an abbreviation followed by a number does not end the sentence"),
    pytest.param({"m.md": _F + "1. **A lead.** None, by design.\n"}, [],
                 id="a bold lead followed by the closing passes"),
    pytest.param({"m.md": _F + "1. **A lead that is the whole entry.**\n"}, _AT_3,
                 id="a bold lead that is the whole entry is reported"),
    pytest.param({"m.md": _F + "1. A gap that\n   wraps. Milestone\n   4.\n"}, [],
                 id="a closing wrapped over indented continuation lines passes"),
    pytest.param({"m.md": _F + "1. A gap that\n   wraps.\n"}, _AT_3,
                 id="a wrapped entry with no closing is reported at its first line"),
    pytest.param({"m.md": _F + "1. A gap that\nwraps lazily. Milestone 4.\n"}, [],
                 id="an unindented lazy continuation belongs to the entry"),
    pytest.param({"m.md": _F + "- A gap. Milestone 4.\n- Another gap.\n"}, [f"{MAPS}/m.md:4: finding names no closing"],
                 id="a bullet entry is read like a numbered one"),
    pytest.param({"m.md": _F + "None. Nothing in this map is open.\n"}, [],
                 id="a findings section with only a none paragraph passes"),
    pytest.param({"m.md": _F + "The findings of the milestone.\n\n**test_x.md**\n\n1. A gap. Milestone 4.\n"}, [],
                 id="a lead paragraph and a bold map name are not entries"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n\n## Tests\n\n1. Not a finding.\n"}, [],
                 id="a numbered list under the next heading is not read"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n\n### Milestone-wide findings\n\n1. A wide gap.\n"},
                 [f"{MAPS}/m.md:7: finding names no closing"],
                 id="an entry under a milestone-wide subheading is read"),
    pytest.param({"m.md": "## Milestone 2: findings\n\n1. A gap.\n"}, _AT_3,
                 id="an entry of a milestone findings section is read"),
    pytest.param({"m.md": _F + "1. A gap. Milestone 4.\n\n## Milestone 2: the files mapped\n\n1. Not a finding.\n\n"
                          "## Milestone 2: findings\n\n1. A gap.\n"},
                 [f"{MAPS}/m.md:11: finding names no closing"],
                 id="a section between two findings sections is not read"),
    pytest.param({"m.md": _F + "1. A gap. Closed by `S::t`; see [engine-deviations.md](../engine-deviations.md). [test_store.md, Finding\n"
                          "   11](test_store.md#findings)\n"}, [],
                 id="a link wrapped after a deviation closing passes"),
    pytest.param({"m.md": "# A map\n\n## Tests\n"}, [f"{MAPS}/m.md: no Findings section"],
                 id="a map with no findings section is reported"),
    pytest.param({"m.md": ""}, [f"{MAPS}/m.md: no Findings section"],
                 id="an empty map is reported as having no findings section"),
    pytest.param({"b.md": _F + "1. A gap.\n2. Another gap.\n", "a.md": _F + "1. A gap.\n"},
                 [f"{MAPS}/a.md:3: finding names no closing", f"{MAPS}/b.md:3: finding names no closing",
                  f"{MAPS}/b.md:4: finding names no closing"],
                 id="problems of two maps come back sorted and each once"),
])
def test_the_findings_reader_reads_every_entry_and_reports_each_without_a_closing(maps, problems):
    assert _problems(maps) == problems
```

- [ ] **Step 3: Run it to make sure it fails**

Run: `timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py`
Expected: `34 failed`, each with `NameError: name '_problems' is not defined`.

- [ ] **Step 4: Write the reader**

Insert this block between the line `MAPS = "docs/project/engine-test-map"` and the line `_F = "## Findings\n\n"` (one blank line after `MAPS`, two blank lines before `_F`):

```python
_SECTION = re.compile(r"## (?:Findings|Milestone \d+: findings)")
_ENTRY = re.compile(r"\d+\. |- ")
_SENTENCE_END = re.compile(r"(?<=[.!?])(?:\*\*)?\s+(?=[A-Z`*])")
_CLOSING = re.compile(
    r"Closed by card `[0-9a-f]{8}`"
    r"|Closed by .*\]\([^)\s]*engine-deviations\.md(?:#[^)\s]*)?\)"
    r"|Milestones? [345](?!\d)"
    r"|Milestone \d+, the maintainer's call"
    r"|None, by design"
)


def _sections(text: str) -> list[list[tuple[int, str]]]:
    """Every findings section of a map's text, as its lines after the heading, each with its 1-based number."""
    sections: list[list[tuple[int, str]]] = []
    inside = False
    for number, line in enumerate(text.splitlines(), start=1):
        if line.startswith("## "):
            inside = _SECTION.fullmatch(line.rstrip()) is not None
            if inside:
                sections.append([])
        elif inside:
            sections[-1].append((number, line))
    return sections


def _entries(section: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Every entry of a findings section, as the line it starts on and its text joined into one line."""
    entries: list[tuple[int, list[str]]] = []
    current: list[str] | None = None
    for number, line in section:
        start = _ENTRY.match(line)
        if start is not None:
            current = [line[start.end():].strip()]
            entries.append((number, current))
        elif not line.strip() or line.startswith("#"):
            current = None
        elif current is not None:
            current.append(line.strip())
    return [(number, " ".join(lines)) for number, lines in entries]


def _closes(text: str) -> bool:
    """Whether an entry's last sentence is a closing statement."""
    return _CLOSING.match(_SENTENCE_END.split(text)[-1]) is not None


def _map_problems(name: str, text: str) -> list[str]:
    """The report lines of one map."""
    where = f"{MAPS}/{name}"
    sections = _sections(text)
    if not sections:
        return [f"{where}: no Findings section"]
    return [f"{where}:{number}: finding names no closing"
            for section in sections for number, entry in _entries(section) if not _closes(entry)]


def _problems(maps: dict[str, str]) -> list[str]:
    """Every map with no findings section and every findings entry with no closing, as sorted, distinct report lines."""
    return sorted({problem for name, text in maps.items() for problem in _map_problems(name, text)})
```

What each piece does, against the spec's section 3:

- `_sections`: a line starting `## ` opens a findings section when it is exactly `## Findings` or `## Milestone <digits>: findings`, and closes any open one otherwise. `### ` lines do not start with `## `, so `### Milestone-wide findings` stays inside.
- `_entries`: a column-0 `<digits>. ` or `- ` starts an entry; a blank line or a line starting with `#` ends it; any other line (indented or lazy) is appended, stripped. Lines before the first entry (lead paragraphs, `**test_x.md**`) belong to no entry.
- `_SENTENCE_END`: a `.`, `!` or `?`, an optional `**`, whitespace, then an upper-case ASCII letter, a backtick or `*`. `l. 172` (digit) and `). [link]` (`[`) do not split.
- `_CLOSING`, matched at the start of the last sentence: the card form (eight lower-case hex digits in backticks), the deviation form (`Closed by ` and, anywhere later in the sentence, a link target ending in `engine-deviations.md` with an optional `#anchor`), the later milestone form (`Milestone ` or `Milestones ` then 3, 4 or 5 with no digit after), the maintainer's call, and `None, by design`.

- [ ] **Step 5: Run the table test to verify it passes**

Run: `timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py`
Expected: `34 passed`.

- [ ] **Step 6: Run the progress command over the real maps**

Run the progress command (top of this section).
Expected: the last line is `143 left`; the list includes `docs/project/engine-test-map/README.md:98: finding names no closing` and `docs/project/engine-test-map/test_writer.md:22: finding names no closing`, and no `no Findings section` line.

- [ ] **Step 7: Lint and architecture check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add tests/architecture/test_findings_name_their_closing.py
git commit -m "test: a reader of the test maps' findings entries and their closings, proved by a table"
```

### Task 2: Five fixed `am` defects become deviations, and their entries close (spec 6.3)

**Files:**
- Modify: `docs/project/engine-deviations.md` (append five sections at the end)
- Modify: `docs/project/engine-test-map/test_writer.md:22-26`, `test_control.md:42-50`, `test_replay.md:32-36`, `test_store.md:45-48`
- Modify: `docs/project/engine-test-map/README.md:445-447`, `:712-743`

**Interfaces:**
- Consumes: the progress command (Task 1).
- Produces: five headings in `docs/project/engine-deviations.md` that later readers find by name; ten entries whose last sentence is ``Closed by `<test>`; see [engine-deviations.md](../engine-deviations.md).``

- [ ] **Step 1: See the ten entries reported**

Run the progress command.
Expected: it lists `test_writer.md:22`, `test_control.md:42`, `test_control.md:46`, `test_replay.md:32`, `test_store.md:45`, `README.md:445`, `README.md:712`, `README.md:717`, `README.md:729`, `README.md:739` among `143 left`.

- [ ] **Step 2: Confirm the commit and the recordings**

Run:

```bash
for t in test_immediate_rolls_back_when_the_commit_itself_fails test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat test_controls_touch_the_database_off_the_event_loop_thread test_replay_skips_the_events_that_are_not_nodes_of_the_tree test_one_read_sees_one_committed_state_whatever_the_writer_commits_meanwhile; do echo "$t $(git log --format=%h -S"$t" -- tests | tail -1)"; done
git show --stat --format='%h %s' 300f085 | head -1
grep -l "missed a heartbeat" tests/scenario/recordings/*.json
```

Expected: every test prints `300f085`; the commit is `300f085 Phase 03, milestone 2 (runstore) and roadmap draft 43 (#18)`; only `tests/scenario/recordings/store_busy_exit_3.json` holds `missed a heartbeat`, and its message is `beat: the database stayed busy ...`, a `StoreBusyError`, which the heartbeat deviation does not touch. Read-only: do not edit any recording. If any of this differs, write what you found into the section's `**Differs from.**` and `**Milestone 5.**` lines instead of the text in Step 3.

- [ ] **Step 3: Append the five sections to `docs/project/engine-deviations.md`**

Append exactly this after the last line of the file (one blank line before the first heading):

```markdown
## A `COMMIT` that fails rolls back in `immediate`

- **`am`.** `immediate` committed outside its `try`, so a `COMMIT` that failed (a deferred foreign key refused at
  `COMMIT`) left the transaction open, and the writer's next job ran inside it.
- **`unlit`.** `immediate` (`unlit/infra/sql/transactions.py`) commits inside its `try` and rolls back when the commit
  fails, so the next job starts clean.
- **Differs from.** `am` has no test of it; the `unlit` pin is
  `tests/modules/runstore/adapters/test_runs_database.py::test_immediate_rolls_back_when_the_commit_itself_fails`. No
  recording holds an output that depends on it (searched `tests/scenario/recordings/*.json`).
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## A heartbeat error other than `StoreBusyError` keeps the heartbeat beating

- **`am`.** A heartbeat error other than `StoreBusyError` ended the heartbeat thread silently, and the lease went stale
  under a live run.
- **`unlit`.** `Lease` (`unlit/modules/runstore/adapters/live_control.py`) logs such an error as an error naming the
  token and keeps beating; only a `LeaseLostError` ends the thread.
- **Differs from.** A log line only; the `unlit` pin is
  `tests/modules/runstore/adapters/test_live_control.py::test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat`.
  No recording holds an output that depends on it (searched `tests/scenario/recordings/*.json`; the `missed a
  heartbeat` message of `store_busy_exit_3` is a `StoreBusyError`, which this does not change).
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `LiveControl` runs every database call off the event loop thread

- **`am`.** `apply_pending` and the close of the control window ran synchronously on the event loop, so a busy
  database stalled the run's own tasks.
- **`unlit`.** `LiveControl.watch` and `controlled` (`unlit/modules/runstore/adapters/live_control.py`) run every
  database call in a worker thread (`apply_pending_off_loop`, `asyncio.to_thread`) and keep the order: request then mark
  each row, watcher stopped, window closed, one final sweep; the `StopSignal` is still called on the loop.
- **Differs from.** The `unlit` pin is
  `tests/modules/runstore/adapters/test_live_control.py::test_controls_touch_the_database_off_the_event_loop_thread`.
  The order of the steps is unchanged, so no recording holds an output that depends on it (searched
  `tests/scenario/recordings/*.json`).
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `replay` and `diverging` skip a line outside `NODE_KINDS`

- **`am`.** `replay` folded any line that was not a run, story, subtask or phase upsert as an attempt.
- **`unlit`.** `replay` and `diverging` (`unlit/modules/runstore/adapters/run_replay.py`) skip a line outside
  `NODE_KINDS` (`lease_acquired`, `control_handled`, and the rest), so a caller that passes every event of a run gets
  the same tree.
- **Differs from.** `am`'s callers pass only `NODE_KINDS` lines, so no recording holds an output that depends on it
  (searched `tests/scenario/recordings/*.json`); the `unlit` pins are
  `tests/modules/runstore/adapters/test_run_replay.py::test_replay_skips_the_events_that_are_not_nodes_of_the_tree` and
  `::test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`.
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.

## `DbRunStore.read` runs a read in one `read_snapshot`

- **`am`.** `Store.read` ran multi-statement reads on an autocommit connection, so `load_run` could return a tree that
  matched no committed state while the writer committed.
- **`unlit`.** `DbRunStore.read` (`unlit/modules/runstore/adapters/db_run_store.py`) runs its query inside one
  `read_snapshot`, so `load_run`, `latest_open_checkpoint` and every reader built on it see one state.
- **Differs from.** The `unlit` pin is
  `tests/modules/runstore/adapters/test_db_run_store.py::test_one_read_sees_one_committed_state_whatever_the_writer_commits_meanwhile`.
  No recording holds an output that depends on it (searched `tests/scenario/recordings/*.json`): a recorded read never
  raced a commit.
- **Commit.** `300f085`.
- **Milestone 5.** The replay need expect nothing.
```

- [ ] **Step 4: Rewrite the ten closings**

Apply each edit below. "Old text" is as the reader sees the entry, its lines joined with one space, so in the file it may wrap over two lines; keep the file's wrapping (two- to four-space indents as the entry already uses, lines within 120 characters where the neighbours are). Work from the bottom of each file up.

| # | Entry | Edit (old text → new text, in the entry's text as one line; the old text may wrap across lines in the file) |
|---|---|---|
| 1 | `test_writer.md:22` | `` `RELEASE`. Closed. `` → `` `RELEASE`. Closed by `D::test_immediate_rolls_back_when_the_commit_itself_fails`; see [engine-deviations.md](../engine-deviations.md). `` |
| 2 | `README.md:445` | `` _commit_itself_fails`. `` → `` _commit_itself_fails`; see [engine-deviations.md](../engine-deviations.md). `` |
| 3 | `test_control.md:42` | `` _moves_the_heartbeat`. `` → `` _moves_the_heartbeat`; see [engine-deviations.md](../engine-deviations.md). `` |
| 4 | `README.md:712` | `` _moves_the_heartbeat`. `` → `` _moves_the_heartbeat`; see [engine-deviations.md](../engine-deviations.md). `` |
| 5 | `test_control.md:46` | `` _event_loop_thread`. `` → `` _event_loop_thread`; see [engine-deviations.md](../engine-deviations.md). `` |
| 6 | `README.md:717` | `` _event_loop_thread`. `` → `` _event_loop_thread`; see [engine-deviations.md](../engine-deviations.md). `` |
| 7 | `test_replay.md:32` | `` _nodes_of_the_tree` and `test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`. `` → `` _nodes_of_the_tree` and `test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`; see [engine-deviations.md](../engine-deviations.md). `` |
| 8 | `README.md:729` | `` `test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`. `` → `` `test_diverging_skips_the_events_that_are_not_nodes_of_the_tree`; see [engine-deviations.md](../engine-deviations.md). `` |
| 9 | `test_store.md:45` | `` _commits_meanwhile`. `` → `` _commits_meanwhile`; see [engine-deviations.md](../engine-deviations.md). `` |
| 10 | `README.md:739` | `` _commits_meanwhile`. `` → `` _commits_meanwhile`; see [engine-deviations.md](../engine-deviations.md). `` |
Each new closing reads, for example in `test_writer.md` Finding 6:

```markdown
   `S::test_a_failure_outside_every_savepoint_fails_the_whole_batch` proves a failure outside every savepoint at
   `RELEASE`. Closed by `D::test_immediate_rolls_back_when_the_commit_itself_fails`; see
   [engine-deviations.md](../engine-deviations.md).
```

and in `README.md` entry 168, with the mirror link left last:

```markdown
     stale under a live run; `Lease` now logs it as an error naming the token and keeps beating, and only a
     `LeaseLostError` ends the thread. Changes a log line only, no recorded output. Closed by
     `L::test_a_raw_error_is_logged_and_the_next_beat_moves_the_heartbeat`; see
     [engine-deviations.md](../engine-deviations.md). [test_control.md, Finding 11](test_control.md#findings)
```

- [ ] **Step 5: Run the progress command**

Expected: `133 left`, and none of the ten entries of Step 1 listed (at their current line numbers).

- [ ] **Step 6: The sibling guard still passes**

Run: `timeout 300 uv run pytest -q tests/architecture/`
Expected: all pass (the map edits touch no test table).

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-deviations.md docs/project/engine-test-map/test_writer.md docs/project/engine-test-map/test_control.md docs/project/engine-test-map/test_replay.md docs/project/engine-test-map/test_store.md docs/project/engine-test-map/README.md
git commit -F - <<'MSG'
docs: five fixed am defects listed as deviations; their findings close on them

New engine-deviations.md sections: "A `COMMIT` that fails rolls back in `immediate`", "A heartbeat error other than
`StoreBusyError` keeps the heartbeat beating", "`LiveControl` runs every database call off the event loop thread",
"`replay` and `diverging` skip a line outside `NODE_KINDS`", "`DbRunStore.read` runs a read in one `read_snapshot`".

Rule 6.3 (10 entries):
- test_writer.md:22: Closed. -> Closed by `D::test_immediate_rolls_back_when_the_commit_itself_fails`; see engine-deviations.md
- README.md:445: Closed by `test_immediate_...` -> the same; see engine-deviations.md
- test_control.md:42, README.md:712: Closed by `L::test_a_raw_error_...` -> the same; see engine-deviations.md
- test_control.md:46, README.md:717: Closed by `L::test_controls_touch_...` -> the same; see engine-deviations.md
- test_replay.md:32, README.md:729: Closed by `test_replay_skips_...` and `test_diverging_skips_...` -> the same; see engine-deviations.md
- test_store.md:45, README.md:739: Closed by `S::test_one_read_sees_...` -> the same; see engine-deviations.md
MSG
```

### Task 3: Entries whose README mirror has no closing either (spec 6.2)

**Files:**
- Modify: `docs/project/engine-test-map/test_results.md:7-15`, `test_reducers.md:20-22`, `test_loader.md:15-17`, `test_loader.md:22-24`, `test_critic_briefs.md:14-16`, `test_prompt.md:19-21`, `test_paths.md:22-24`, `test_db.md:7-11`, `test_contention.md:18-28`, `test_cli.md:92-97`
- Modify: `docs/project/engine-test-map/README.md` entries at l. 98, 116, 127, 132, 144, 183, 199, 207, 209, 213, 283, 299, 335, 735, 747, 753, 757

**Interfaces:**
- Consumes: the progress command (Task 1); the `engine-deviations.md` sections already there ("The writer's busy timeout is 250 ms", "Every datetime prints as ISO 8601 with a `T`", "A naive `now` given to `backup_path` is UTC").
- Produces: 27 entries that close, each pair (per-map entry and its mirror) in the same closing words.

- [ ] **Step 1: Confirm each id the closings name**

Run:

```bash
for c in a375939 78fa7bf 265c5ed; do git show --stat --format='%h %s' $c | head -1; done
grep -n "c386b8bf" docs/superpowers/specs/03-1-6-1-docs-the-bc54c9b2.md | head -3
```

Expected: `a375939 fix: backup_path reads a naive now as UTC`, `78fa7bf fix: writer busy timeout of 250 ms so BusyRetry does the waiting`, `265c5ed fix: print every datetime in the envelope as ISO 8601 with a T`; `c386b8bf` is a card id (03.1.4.3, its plan is `docs/superpowers/plans/03-1-4-3-workflow-the-c386b8bf.md`), not a commit, so it takes the card form.

- [ ] **Step 2: Apply the 27 edits**

Same reading of "old text" as in Task 2 (joined lines; may wrap in the file; work bottom-up in each file). Why each closing is the true one is the spec's table in 6.2; `test_db.md` Finding 12 (README l. 708) is already a closing and is not edited.

| # | Entry | Edit (old text → new text, in the entry's text as one line; the old text may wrap across lines in the file) |
|---|---|---|
| 1 | `test_results.md:7` | `` Closed by 03.1.4.3 (`c386b8bf`). That `` → `That`; then `` _camel_case`). `` → `` _camel_case`). Closed by card `c386b8bf` (03.1.4.3). `` |
| 2 | `README.md:98` | `` Closed by 03.1.4.3 (`c386b8bf`). The five `` → `The five`; then `[test_results.md, Finding 1]` → `` Closed by card `c386b8bf` (03.1.4.3). [test_results.md, Finding 1] `` |
| 3 | `test_reducers.md:20` | `` as tests of `test_results.py`. `` → `` as tests of `test_results.py`. None, by design. `` |
| 4 | `README.md:116` | `None, because this records a carry.` → `None, by design: this records a carry.` |
| 5 | `test_loader.md:15` | `` proved by `A` below. `` → `` proved by `A` below. Milestone 1, the maintainer's call. `` |
| 6 | `README.md:127` | `The map names no milestone: whichever` → `Milestone 1, the maintainer's call: whichever` |
| 7 | `test_loader.md:22` | `they are not rows of this map.` → `they are not rows of this map. Milestones 3 and 4.` |
| 8 | `README.md:132` | `[test_loader.md, Finding 5]` → `Milestones 3 and 4. [test_loader.md, Finding 5]` |
| 9 | `test_critic_briefs.md:14` | `` (`test_a_critic_may_only_read`). `` → `` (`test_a_critic_may_only_read`). Milestone 1, the maintainer's call. `` |
| 10 | `README.md:144` | `The map names no milestone.` → `Milestone 1, the maintainer's call.` |
| 11 | `test_prompt.md:19` | `The milestone that brings the caller proves it.` → `Milestone 1, the maintainer's call: the milestone that brings the caller proves it.` |
| 12 | `README.md:183` | `The map names no milestone: the milestone` → `Milestone 1, the maintainer's call: the milestone` |
| 13 | `README.md:199` | `None, because this records a fact.` → `None, by design: this records a fact.` |
| 14 | `README.md:207` | `` (`test_loader.md`, Finding 1). `` → `` (`test_loader.md`, Finding 1). None, by design. `` |
| 15 | `README.md:209` | `has its row in the table above.` → `has its row in the table above. Milestone 1, the maintainer's call.` |
| 16 | `README.md:213` | `does not name them.` → `does not name them. Milestone 1, the maintainer's call.` |
| 17 | `test_paths.md:22` | `` Closed by `a375939`: a naive `now` is read as UTC, proved under three local zones (`test_a_naive_time_is_read_as_utc_in_any_local_zone`). A deviation from `am`, in [engine-deviations.md](../engine-deviations.md). `` → `` A naive `now` is read as UTC under three local zones (`test_a_naive_time_is_read_as_utc_in_any_local_zone`). Closed by `a375939`: it is read as UTC; see [engine-deviations.md](../engine-deviations.md). `` |
| 18 | `README.md:283` | `read as local time; Closed by` → `read as local time. Closed by` |
| 19 | `test_db.md:7` | `` Closed by commit `fix: refuse a runs.db that lacks columns`. `` → `` None, by design: commit `fix: refuse a runs.db that lacks columns` brought the refusal. `` |
| 20 | `README.md:299` | `` Closed by `open_db`'s column check. `` → `` None, by design: `open_db`'s column check refuses it. `` |
| 21 | `test_contention.md:18` | `` Closed by commit `78fa7bf` `` → `` Closed by `78fa7bf` ``; then `` _do_the_waiting`. A deliberate deviation from `am` that differs from the recording `store_busy_exit_3`, listed in [engine-deviations.md](../engine-deviations.md). `` → `` _do_the_waiting`, a deliberate deviation from `am` that differs from the recording `store_busy_exit_3`; see [engine-deviations.md](../engine-deviations.md). `` |
| 22 | `README.md:335` | `` Closed by commit `78fa7bf` `` → `` Closed by `78fa7bf` ``; then `after one attempt). A deliberate deviation` → `after one attempt), a deliberate deviation` |
| 23 | `test_cli.md:92` | `` Closed by commit `265c5ed`: every datetime prints `.isoformat()`, proved by `test_runs_prints_a_started_at_in_iso_8601_with_a_t` and `test_status_prints_a_tree_datetime_in_iso_8601_with_a_t`. A deliberate deviation from `am`; see `` → `` Proved by `test_runs_prints_a_started_at_in_iso_8601_with_a_t` and `test_status_prints_a_tree_datetime_in_iso_8601_with_a_t`, a deliberate deviation from `am`. Closed by `265c5ed`: every datetime prints `.isoformat()`; see `` |
| 24 | `README.md:735` | `` Closed by commit `265c5ed`: every datetime prints `.isoformat()`. A deliberate deviation from `am` that differs from the recordings' `status` tree `started_at` and `ended_at` and `runs` `started_at` (the space form); see `` → `` A deliberate deviation from `am` that differs from the recordings' `status` tree `started_at` and `ended_at` and `runs` `started_at` (the space form). Closed by `265c5ed`: every datetime prints `.isoformat()`; see `` |
| 25 | `README.md:747` | `in milestone 5.` → `in milestone 5. Milestone 5.` |
| 26 | `README.md:753` | `Findings 4 and 5).` → `Findings 4 and 5). None, by design.` |
| 27 | `README.md:757` | `` backup}.py`. `` → `` backup}.py`. Milestone 2, the maintainer's call. `` |
Two of them, as they should read after the edit:

```markdown
5. A naive `now` given to `backup_path` is read as local time. A naive `now` is read as UTC under three local zones
   (`test_a_naive_time_is_read_as_utc_in_any_local_zone`). Closed by `a375939`: it is read as UTC; see
   [engine-deviations.md](../engine-deviations.md).
```

```markdown
7. The five tests showing that dumped results pass or fail the real gates are carried;
   see [test_reducers.md, `## Carried from test_results.py`](test_reducers.md#carried-from-test_resultspy).
   Closed by card `c386b8bf` (03.1.4.3). [test_results.md, Finding 1](test_results.md#findings)
```

- [ ] **Step 3: Run the progress command**

Expected: `106 left`; every remaining line is a per-map entry (no `README.md` line).

- [ ] **Step 4: The sibling guard still passes**

Run: `timeout 300 uv run pytest -q tests/architecture/`
Expected: all pass.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/
git commit -F - <<'MSG'
docs: findings whose README mirror had no closing either now close (rule 6.2)

Rule 6.2 (27 entries, 10 per-map and 17 in README.md):
- test_results.md:7, README.md:98: Closed by 03.1.4.3 (`c386b8bf`) at the start -> Closed by card `c386b8bf` (03.1.4.3). at the end
- test_reducers.md:20: (none) -> None, by design.; README.md:116: None, because this records a carry. -> None, by design: this records a carry.
- test_loader.md:15: (none) -> Milestone 1, the maintainer's call.; README.md:127: The map names no milestone: -> Milestone 1, the maintainer's call:
- test_loader.md:22, README.md:132: (none) -> Milestones 3 and 4.
- test_critic_briefs.md:14: (none) -> Milestone 1, the maintainer's call.; README.md:144: The map names no milestone. -> Milestone 1, the maintainer's call.
- test_prompt.md:19: The milestone that brings the caller proves it. -> Milestone 1, the maintainer's call: the milestone that brings the caller proves it.
- README.md:183: The map names no milestone: -> Milestone 1, the maintainer's call:
- README.md:199: None, because this records a fact. -> None, by design: this records a fact.
- README.md:207: (none) -> None, by design.; README.md:209, README.md:213: (none) -> Milestone 1, the maintainer's call.
- test_paths.md:22: A deviation from `am`, in engine-deviations.md -> Closed by `a375939`: it is read as UTC; see engine-deviations.md
- README.md:283: ...local time; Closed by `a375939` -> ...local time. Closed by `a375939`
- test_db.md:7: Closed by commit `fix: refuse a runs.db that lacks columns`. -> None, by design: commit `fix: ...` brought the refusal.
- README.md:299: Closed by `open_db`'s column check. -> None, by design: `open_db`'s column check refuses it.
- test_contention.md:18, README.md:335: A deliberate deviation ..., listed in / see engine-deviations.md -> Closed by `78fa7bf`: ...; see engine-deviations.md
- test_cli.md:92, README.md:735: A deliberate deviation from `am`; see engine-deviations.md -> Closed by `265c5ed`: every datetime prints `.isoformat()`; see engine-deviations.md
- README.md:747: (none) -> Milestone 5.; README.md:753: (none) -> None, by design.; README.md:757: (none) -> Milestone 2, the maintainer's call.
MSG
```

### Task 4: Per-map entries take their README mirror's closing (spec 6.1)

**Files:**
- Modify: the 106 entries below, in `docs/project/engine-test-map/outside_proof.md`, `test_backup.md`, `test_checkpoints.md`, `test_cli.md`, `test_cli_backup.md`, `test_cli_read_only.md`, `test_contention.md`, `test_control.md`, `test_critic_briefs.md`, `test_db.md`, `test_document_briefs.md`, `test_events.md`, `test_journal.md`, `test_leases.md`, `test_limits.md`, `test_loader.md`, `test_models.md`, `test_one_shot_briefs.md`, `test_outbox.md`, `test_paths.md`, `test_phases.md`, `test_projects.md`, `test_prompt.md`, `test_queries.md`, `test_reducers.md`, `test_replay.md`, `test_results.md`, `test_reviewer_brief.md`, `test_store.md`, `test_writer.md`

**Interfaces:**
- Consumes: the progress command (Task 1); each entry's README mirror (the README entry whose link reads `[<map>, Finding N](<map>#findings)`; README line given below).
- Produces: every findings entry of every map closes; the progress command prints `0 left`.

- [ ] **Step 1: Apply the 106 edits**

"replace" swaps the old words (as the reader joins the entry's lines; they may wrap in the file) for the new; "append" adds the closing after the entry's last sentence, on its last line or a new continuation line with the entry's indent. The closing is always the mirror's last sentence (shown in the README line given), with the old words' information kept where they carried any (`Flagged for the maintainer: milestone 5's replay ...` becomes `Milestone 5: its replay ...`; `The bundles are unchanged.` becomes `None, by design: the bundles are unchanged.`). Work from the bottom of each file up. Note `test_limits.md` and `test_models.md` use `- ` bullets, and the `test_contention.md` Finding 4 old words sit at the entry's end (l. 32-33).

| # | Entry | Finding | README mirror | Edit |
|---|---|---|---|---|
| 1 | `outside_proof.md:24` | 1 | l. 691 | replace `Flagged for the maintainer: milestone 5's replay of the run itself is where` with `Milestone 5: its replay of the run itself is where` (the rest of the sentence stays) |
| 2 | `outside_proof.md:29` | 2 | l. 694 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 3 | `outside_proof.md:34` | 3 | l. 696 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 4 | `outside_proof.md:44` | 6 | l. 702 | replace `None.` with `None, by design.` |
| 5 | `outside_proof.md:51` | 8 | l. 706 | replace `None.` with `None, by design.` |
| 6 | `test_backup.md:7` | 1 | l. 672 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 7 | `test_backup.md:17` | 4 | l. 677 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 8 | `test_checkpoints.md:9` | 2 | l. 402 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 9 | `test_checkpoints.md:13` | 3 | l. 404 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 10 | `test_checkpoints.md:18` | 5 | l. 409 | replace `None.` with `None, by design.` |
| 11 | `test_cli.md:20` | 7 | l. 594 | replace `Story S6's outside proof closes it.` with `Milestone 2, the maintainer's call: story S6's outside proof closes it.` |
| 12 | `test_cli.md:28` | 10 | l. 602 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 13 | `test_cli.md:36` | 13 | l. 607 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 14 | `test_cli.md:38` | 14 | l. 609 | replace `Story S6's outside proof closes it, as it closes Finding 7.` with `Milestone 2, the maintainer's call: story S6's outside proof closes it, as it closes Finding 7.` |
| 15 | `test_cli.md:50` | 18 | l. 619 | replace `Story S6's outside proof closes it, as it closes Findings 7 and 14.` with `Milestone 2, the maintainer's call: story S6's outside proof closes it, as it closes Findings 7 and 14.` |
| 16 | `test_cli.md:56` | 20 | l. 625 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 17 | `test_cli.md:64` | 23 | l. 631 | replace `Story S6's outside proof closes it, as it closes Findings 7, 14 and 18.` with `Milestone 2, the maintainer's call: story S6's outside proof closes it, as it closes Findings 7, 14 and 18.` |
| 18 | `test_cli.md:72` | 26 | l. 639 | replace `Flagged for the maintainer: milestone 5's replay compares` with `Milestone 5: its replay compares` (the rest of the sentence stays) |
| 19 | `test_cli.md:79` | 28 | l. 643 | replace `Story S6's outside proof closes it, as it closes Findings 7, 14, 18 and 23.` with `Milestone 2, the maintainer's call: story S6's outside proof closes it, as it closes Findings 7, 14, 18 and 23.` |
| 20 | `test_cli_backup.md:10` | 2 | l. 686 | replace `Flagged for the maintainer there.` with `Milestone 2, the maintainer's call, as there.` |
| 21 | `test_cli_read_only.md:9` | 2 | l. 654 | append `Milestone 2, the maintainer's call.` as a new last sentence |
| 22 | `test_cli_read_only.md:10` | 3 | l. 657 | append `Milestone 2, the maintainer's call.` as a new last sentence |
| 23 | `test_cli_read_only.md:11` | 4 | l. 660 | append `Milestone 2, the maintainer's call.` as a new last sentence |
| 24 | `test_cli_read_only.md:12` | 5 | l. 663 | append `Milestone 2, the maintainer's call.` as a new last sentence |
| 25 | `test_cli_read_only.md:14` | 6 | l. 666 | append `Milestone 2, the maintainer's call.` as a new last sentence |
| 26 | `test_contention.md:29` | 4 | l. 340 | replace `Flagged for the maintainer; none if accepted.` with `Milestone 2, the maintainer's call; none if accepted.` (at the entry's end; read it down to its blank line) |
| 27 | `test_control.md:7` | 1 | l. 520 | replace `Flagged for the maintainer.` with `Milestone 5.` |
| 28 | `test_control.md:10` | 2 | l. 522 | replace `Flagged for the maintainer.` with `` Closed by card `67137ec6`. `` |
| 29 | `test_control.md:18` | 3 | l. 525 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 30 | `test_control.md:22` | 4 | l. 527 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 31 | `test_control.md:25` | 5 | l. 529 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 32 | `test_control.md:29` | 6 | l. 531 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 33 | `test_control.md:32` | 7 | l. 533 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 34 | `test_control.md:34` | 8 | l. 535 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 35 | `test_control.md:38` | 9 | l. 538 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 36 | `test_critic_briefs.md:9` | 1 | l. 140 | replace `The bundles are unchanged.` with `None, by design: the bundles are unchanged.` |
| 37 | `test_critic_briefs.md:11` | 2 | l. 142 | append `Milestone 4.` as a new last sentence |
| 38 | `test_critic_briefs.md:17` | 4 | l. 147 | append `None, by design.` as a new last sentence |
| 39 | `test_db.md:22` | 6 | l. 311 | replace `` Closed by card 03.2.1.3 (`36516290`). `` with `` Closed by card `36516290` (03.2.1.3). `` |
| 40 | `test_db.md:30` | 9 | l. 318 | replace `` Closed by card 03.2.2.3 (`67ce9cf4`): `` with `` Closed by card `67ce9cf4` (03.2.2.3): `` (the rest of the sentence stays) |
| 41 | `test_document_briefs.md:10` | 1 | l. 152 | replace `The bundles are unchanged.` with `None, by design: the bundles are unchanged.` |
| 42 | `test_events.md:9` | 2 | l. 367 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 43 | `test_events.md:13` | 3 | l. 369 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 44 | `test_journal.md:7` | 1 | l. 346 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 45 | `test_leases.md:9` | 2 | l. 383 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 46 | `test_leases.md:14` | 3 | l. 385 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 47 | `test_limits.md:7` | 1 | l. 85 | append `Milestone 3.` as a new last sentence |
| 48 | `test_loader.md:8` | 1 | l. 123 | append `None, by design (see milestone-wide finding 1).` as a new last sentence |
| 49 | `test_loader.md:12` | 2 | l. 125 | append `None, by design.` as a new last sentence |
| 50 | `test_loader.md:18` | 4 | l. 130 | append `None, by design.` as a new last sentence |
| 51 | `test_loader.md:25` | 6 | l. 135 | append `None, by design.` as a new last sentence |
| 52 | `test_models.md:7` | 1 | l. 79 | append `Milestone 5.` as a new last sentence |
| 53 | `test_one_shot_briefs.md:9` | 1 | l. 157 | replace `The bundles are unchanged.` with `None, by design: the bundles are unchanged.` |
| 54 | `test_one_shot_briefs.md:11` | 2 | l. 159 | append `None, by design.` as a new last sentence |
| 55 | `test_one_shot_briefs.md:15` | 3 | l. 161 | append `None, by design.` as a new last sentence |
| 56 | `test_outbox.md:9` | 2 | l. 418 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 57 | `test_outbox.md:12` | 3 | l. 420 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 58 | `test_outbox.md:16` | 5 | l. 424 | replace `None.` with `None, by design.` |
| 59 | `test_outbox.md:19` | 6 | l. 426 | replace `Flagged for the maintainer.` with `Milestone 5.` |
| 60 | `test_paths.md:7` | 1 | l. 272 | replace `` Closed by milestone 3 (`harness` lock paths) and milestone 5 (board-run logs). `` with `` Milestones 3 and 5: milestone 3 brings the `harness` lock paths and milestone 5 the board-run logs. `` |
| 61 | `test_paths.md:18` | 4 | l. 281 | replace `` _place`). A deviation from `am`, in [engine-deviations.md](../engine-deviations.md). `` with `` _place`), a deviation from `am`; see [engine-deviations.md](../engine-deviations.md). `` so the sentence starting ``Closed by `6e3be04`:`` is the last one |
| 62 | `test_phases.md:8` | 1 | l. 89 | append `Milestone 4.` as a new last sentence |
| 63 | `test_phases.md:13` | 2 | l. 92 | append `Milestone 4.` as a new last sentence |
| 64 | `test_projects.md:12` | 3 | l. 293 | append `` Closed by card `0eefeca7`. `` as a new last sentence |
| 65 | `test_prompt.md:8` | 1 | l. 177 | append `Milestone 4.` as a new last sentence |
| 66 | `test_prompt.md:14` | 2 | l. 179 | append `None, by design.` as a new last sentence |
| 67 | `test_prompt.md:16` | 3 | l. 181 | append `Milestone 4.` as a new last sentence |
| 68 | `test_prompt.md:22` | 5 | l. 185 | append `Milestone 4.` as a new last sentence |
| 69 | `test_prompt.md:23` | 6 | l. 187 | append `Milestone 4.` as a new last sentence |
| 70 | `test_prompt.md:24` | 7 | l. 189 | append `None, by design.` as a new last sentence |
| 71 | `test_prompt.md:27` | 8 | l. 191 | append `None, by design.` as a new last sentence |
| 72 | `test_prompt.md:28` | 9 | l. 193 | append `None, by design.` as a new last sentence |
| 73 | `test_prompt.md:30` | 10 | l. 195 | append `None, by design.` as a new last sentence |
| 74 | `test_prompt.md:32` | 11 | l. 196 | append `None, by design.` as a new last sentence |
| 75 | `test_prompt.md:36` | 12 | l. 198 | append `None, by design.` as a new last sentence |
| 76 | `test_queries.md:12` | 2 | l. 568 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 77 | `test_reducers.md:7` | 1 | l. 109 | append `` None, by design (`unlit` does not rewrite a module's constants in a test). `` as a new last sentence |
| 78 | `test_reducers.md:14` | 2 | l. 112 | append `None, by design.` as a new last sentence |
| 79 | `test_reducers.md:16` | 3 | l. 114 | replace `` reason]`. A deviation from `am`, in [engine-deviations.md](../engine-deviations.md). `` with `` reason]`, a deviation from `am`; see [engine-deviations.md](../engine-deviations.md). `` so the sentence starting ``Closed by `8e5f470`:`` is the last one |
| 80 | `test_reducers.md:23` | 5 | l. 118 | replace `` `am` has no test of it. A deviation from `am`, in [engine-deviations.md](../engine-deviations.md). `` with `` `am` has no test of it, a deviation from `am`; see [engine-deviations.md](../engine-deviations.md). `` so the sentence starting ``Closed by `31d6921`:`` is the last one |
| 81 | `test_replay.md:12` | 2 | l. 548 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 82 | `test_results.md:16` | 2 | l. 101 | append `None, by design.` as a new last sentence |
| 83 | `test_results.md:21` | 3 | l. 104 | append `None, by design.` as a new last sentence |
| 84 | `test_reviewer_brief.md:9` | 1 | l. 166 | replace `The bundles are unchanged.` with `None, by design: the bundles are unchanged.` |
| 85 | `test_reviewer_brief.md:11` | 2 | l. 168 | append `None, by design.` as a new last sentence |
| 86 | `test_reviewer_brief.md:13` | 3 | l. 170 | append `None, by design.` as a new last sentence |
| 87 | `test_reviewer_brief.md:15` | 4 | l. 172 | append `None, by design.` as a new last sentence |
| 88 | `test_store.md:30` | 5 | l. 506 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 89 | `test_store.md:33` | 6 | l. 508 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 90 | `test_store.md:41` | 10 | l. 515 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 91 | `test_writer.md:9` | 2 | l. 436 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 92 | `test_writer.md:13` | 4 | l. 440 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 93 | `test_writer.md:19` | 5 | l. 443 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 94 | `test_writer.md:27` | 7 | l. 448 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 95 | `test_writer.md:39` | 13 | l. 461 | replace `Flagged for the maintainer.` with `Milestone 5.` |
| 96 | `test_writer.md:43` | 14 | l. 464 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 97 | `test_writer.md:47` | 15 | l. 467 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 98 | `test_writer.md:51` | 16 | l. 469 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 99 | `test_writer.md:55` | 17 | l. 471 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 100 | `test_writer.md:60` | 18 | l. 473 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 101 | `test_writer.md:65` | 19 | l. 476 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 102 | `test_writer.md:68` | 20 | l. 479 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 103 | `test_writer.md:75` | 21 | l. 482 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 104 | `test_writer.md:79` | 22 | l. 484 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 105 | `test_writer.md:90` | 25 | l. 490 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |
| 106 | `test_writer.md:95` | 26 | l. 492 | replace `Flagged for the maintainer.` with `Milestone 2, the maintainer's call.` |

Two of them, as they should read after the edit:

```markdown
1. `project_digest` no longer resolves its argument: its callers must pass a resolved path (for example from
   `LocalFiles.real_path`). No `unlit` caller exists yet, so no test proves that a caller resolves first. Milestones 3
   and 5: milestone 3 brings the `harness` lock paths and milestone 5 the board-run logs.
```

```markdown
6. `StoreBusyError` is raised by `BusyRetry.run` (`R::test_run_gives_up_after_the_attempt_budget`, soak
   `test_a_foreign_hold_ends_in_exactly_one_write[past-the-budget]`). Closed by card `36516290` (03.2.1.3).
```

- [ ] **Step 2: Run the progress command**

Expected: `0 left`. If any line remains, it is an entry this plan did not foresee (spec 6.4): give it the mirror's closing if its mirror has one; else the closing its own words give (a card id it names as closing it, a milestone it says brings the code, a fixed `am` defect as in Task 2, a recorded choice or fact as `None, by design`); else `Milestone <the map's milestone>, the maintainer's call` (a map listed under README's `## Findings` is milestone 1, under `## Milestone 2: findings` milestone 2). If none fits, stop and say so; do not guess. Record each such entry for Task 5's commit message.

- [ ] **Step 3: The sibling guard still passes**

Run: `timeout 300 uv run pytest -q tests/architecture/`
Expected: all pass.

- [ ] **Step 4: Commit**

```bash
git add docs/project/engine-test-map/
git commit -F - <<'MSG'
docs: per-map findings take their README mirror's closing (rule 6.1)

Rule 6.1: 106 per-map entries now end in the closing their README.md mirror already states (the "Flagged for
the maintainer" entries mostly became "Milestone 2, the maintainer's call."; the rest Milestone 3/4/5, Closed by
card, None, by design, or a deviation closing), the old words' information kept in the closing.
MSG
```

### Task 5: The guard, its write-up, and the gates

**Files:**
- Modify: `tests/architecture/test_findings_name_their_closing.py` (imports, `PROJECT`, the guard function)
- Create: `docs/project/artifacts/guards/findings-name-their-closing.md`

**Interfaces:**
- Consumes: `MAPS` and `_problems` (Task 1); the maps fixed by Tasks 2-4.
- Produces: `test_every_finding_names_what_closes_it`, run on every `uv run pytest -q`.

- [ ] **Step 1: Add the guard**

In `tests/architecture/test_findings_name_their_closing.py`, add `from pathlib import Path` so the imports read:

```python
import re
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]
MAPS = "docs/project/engine-test-map"
```

and insert this function between `_problems` and the line `_F = "## Findings\n\n"` (two blank lines on each side):

```python
def test_every_finding_names_what_closes_it():
    maps = {path.name: path.read_text() for path in (PROJECT / MAPS).glob("*.md")}
    problems = _problems(maps)
    assert problems == [], "\n".join(problems)
```

- [ ] **Step 2: Run it**

Run: `timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py`
Expected: `35 passed`.

- [ ] **Step 3: Prove it fails when a closing is set back**

Run:

```bash
cp docs/project/engine-test-map/test_writer.md /tmp/test_writer.md.keep
uv run python -c "import re, pathlib; p = pathlib.Path('docs/project/engine-test-map/test_writer.md'); p.write_text(re.sub(r'Milestone\s+2,\s+the\s+maintainer.s\s+call\.', 'Flagged for the maintainer.', p.read_text(), count=1))"
timeout 300 uv run pytest -q tests/architecture/test_findings_name_their_closing.py::test_every_finding_names_what_closes_it
cp /tmp/test_writer.md.keep docs/project/engine-test-map/test_writer.md
git diff --stat docs/project/engine-test-map/test_writer.md
```

Expected: the test fails with `AssertionError: docs/project/engine-test-map/test_writer.md:9: finding names no closing`; after the copy back, `git diff --stat` prints nothing for the file.

- [ ] **Step 4: Write the guard's write-up**

Create `docs/project/artifacts/guards/findings-name-their-closing.md` with exactly:

```markdown
# Guard: findings name their closing

> What does this guard refuse, and why?

## Refuses

A findings entry of a map under `docs/project/engine-test-map/` (a numbered or `- ` item of a `## Findings` or
`## Milestone N: findings` section, `### Milestone-wide findings` included) whose last sentence is none of the five
closings: ``Closed by card `<id>` ``, `Closed by ...` with a link to `engine-deviations.md`, `Milestone 3`, `4` or `5`
(or `Milestones ...`), `Milestone N, the maintainer's call`, or `None, by design`; and a map with no findings section.

## Why

The maintainer lands a milestone from the findings. An entry that names nothing that closes it is a gap no one owns:
no card proves it, no later milestone is told to, and no choice is recorded.

## Caught by

`tests/architecture/test_findings_name_their_closing.py`

## Standard

Review only.

## When it fires

The message lists every problem, one per line, as `<map>:<entry line>: finding names no closing` or `<map>: no
Findings section`. Give each entry its true closing, in this order: the closing of its `README.md` mirror (the entry
linking `[<map>, Finding N]`); else the closing its own words give (a card it names as closing it, a milestone it says
brings the code, a fixed `am` defect listed in `docs/project/engine-deviations.md`, a recorded choice or fact as `None,
by design`); else the map's milestone and the maintainer's call. Never write a closing the entry does not support to
silence the guard, and never loosen the guard.
```

- [ ] **Step 5: Run every gate**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: pytest all passed (including `tests/architecture/test_map_rows_name_real_tests.py`), `All checks passed!`, `OK: no violations`.

- [ ] **Step 6: Check nothing out of scope changed**

Run: `git diff --stat main -- unlit tests/scenario tests/architecture/test_rules.py tests/architecture/test_map_rows_name_real_tests.py pyproject.toml architecture .claude`
Expected: no output.

- [ ] **Step 7: Commit**

The message lists the counts per rule, names every entry of 6.2, 6.3 and 6.4 (copy them from the Task 2-4 commits; add any 6.4 entry from Task 4 Step 2, or say "6.4: none"), the five new sections, and the conformant-but-disagreeing pairs for the maintainer.

```bash
git add tests/architecture/test_findings_name_their_closing.py docs/project/artifacts/guards/findings-name-their-closing.md
git commit -F - <<'MSG'
test: every Findings entry names the milestone or card that closes it

Guard under tests/architecture/, written up in docs/project/artifacts/guards/findings-name-their-closing.md. The reader
is proved by a table of 34 rows.

Entries rewritten (143): rule 6.1, 106 (per-map entries take their README mirror's closing); rule 6.2, 27 (10 per-map,
17 README; listed in the rule-6.2 commit); rule 6.3, 10 (listed in the deviations commit); rule 6.4, none.

New engine-deviations.md sections: "A `COMMIT` that fails rolls back in `immediate`", "A heartbeat error other than
`StoreBusyError` keeps the heartbeat beating", "`LiveControl` runs every database call off the event loop thread",
"`replay` and `diverging` skip a line outside `NODE_KINDS`", "`DbRunStore.read` runs a read in one `read_snapshot`".

For the maintainer, per-map entries and README mirrors that both close but disagree (left as they are):
- test_writer.md Finding 1 (None, by design) / README l. 434, entry 58 (Milestone 5)
- test_checkpoints.md Finding 1 (None, by design) / README l. 400 (Milestone 5)
- test_outbox.md Finding 1 (None, by design) / README l. 416 (Milestone 5)
- test_journal.md Finding 2 (None, by design) / README l. 349 (Closed by card `f2717cab`)
MSG
```

- [ ] **Step 8: Final note**

In your final report to the maintainer, name the four conformant-but-disagreeing pairs listed in the commit message
above (at least `test_writer.md` Finding 1 against README entry 58), and any 6.4 entry you closed with the
maintainer's call.
<!-- task-pipeline: validated -->
