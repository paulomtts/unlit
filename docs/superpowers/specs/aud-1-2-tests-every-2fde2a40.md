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
