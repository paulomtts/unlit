# 03.5.2.1 runs: composing the comments

Card `96279f00`, story S2 ("Comments") of milestone 5. Parent design:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the phase design
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5 (l. 95-120), 6 (l. 121-162)
and 7 (l. 164-204). Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin` (read only):
`src/agent_manager/comments.py` l. 1-367 (the composers) and `tests/test_comments.py` (61 test functions; l. 55-770 hold
the 45 composing tests, l. 771-1210 the 16 outbox tests).

## 1. Goal

`runs` gains the pure part of the board comments: the text `unlit` posts on a card when a subtask escalates, finishes,
is canceled, when a merged base fails, and when a milestone run ends. Each composer turns one outcome's data into a
`Comment` (card, idempotency key, body) and does nothing else: no store, no board, no clock, no I/O. Queuing a comment
and posting it (`enqueue`, `flush`, the board port of `runs`) are card 03.5.2.2's.

The behaviour is `am`'s, carried, with two changes only:

1. the text speaks as `unlit` (P3 §5, l. 112-116; M5 §4, l. 95-97): the header `am · …` is `unlit · …`, the marker
   `am-key:` is `unlit-key:`, and every command the body names is an `unlit` command (`unlit resume`, `unlit logs`,
   `unlit status`, `unlit run --milestone`). `git merge <branch>` stays. No other word changes;
2. `compose_done` takes the walk's `results` mapping, not `am`'s `SubtaskSummary` (4.6): `runs`' logic may import
   nothing outside `runs`, and the composer only ever read `summary.results`.

## 2. Inherited constraints

- Composing a comment is a pure rule and goes to `application/logic/` or `domain/` (M5 §3, l. 58-59: "composing a
  comment" is named there). Placement by `uv run xarch where`, not `am`'s folders (M5 §3, l. 56-57).
- Other modules are reached only through a port of `runs` (M5 §3, l. 61-66); logic may import only `runs`' own
  `application/logic/` and `domain/`, `kernel/` and `kernel/logic/`, and no library (`xarch where`). So nothing here
  imports `workflow`, `board` or `runstore`.
- A port lands in the card whose own code first uses it (M5 §3, l. 79-80). This card's code uses no port, so it adds
  **none**: no outbox port, no `RunsBoard`.
- The engine speaks as `unlit`: the comment marker is `unlit-key:` and the next-command text is
  "next: `unlit resume <id>`" (P3 §5, l. 112-116; M5 §4, l. 95-97). The comment **author** (`am` posts as `am`) lives in
  `flush` and is card 03.5.2.2's.
- Tests reshaped to `docs/project/testing.md`, each in its folder's tier, no private names, nothing skipped, no wall
  clock; one map file per `am` test file, the first card naming a shared file writes every row and marks the others'
  rows `left` with `card 03.5.x.y`; every `Findings` entry ends with what closes it (M5 §6, l. 124-132; P3 §7,
  l. 174-186).
- `am` tests that need the real `brd` binary are reshaped to the board module or `FakeBoardPort` (M5 §6, l. 133-134):
  none of the composing tests needs one.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (no `B2`/`B4` tags, no "legacy `am`", no
  history); `tests/scenario/` untouched; never loosen the profile, a guard, a gate or a test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 3. Placement (each checked with `uv run xarch where`)

| File | Part; tier of its test |
|---|---|
| `unlit/modules/runs/domain/comment.py` (new) | domain (a value); unit, `tests/modules/runs/domain/test_comment.py` |
| `unlit/modules/runs/application/logic/comments.py` (new) | logic (pure; no library); unit, `tests/modules/runs/application/logic/test_comments.py` |

`Comment` is a value the composers hand out, so it lives in `domain/` (a frozen stdlib dataclass, the shape of
`domain/census.py`). The composers, `CAP`, `ELLIPSIS` and `key` are one rule, "compose an outcome comment", and live in
one logic file named for it; the helpers (`_field`, `_unlink`, `_cmd`, `_render`, `_ref`, `_escalation`,
`_next_command`, `_REASON_FIELDS`, `_RUN_OUTCOMES`) stay private in that file. `CANCELED` and `CANCELED_STATUSES` come
from `unlit/kernel/logic/canceled.py` (`am`'s `models.CANCELED`, `models.CANCELED_STATUSES`); nothing is added to
`kernel`. Run `uv run xarch where` on each new path before creating it; if its answer differs from this table, follow
`xarch` and say so in the commit.

Nothing is added to the module's `contract/` or controller: the composers' callers are later `runs` services.

## 4. Observable behavior

Throughout, `RUN = "r1"`, `CARD = "card-476f1040"`, `STORY = "story-60189137"`, `MILESTONE = "ms-21f4cf06"`,
`TOKEN = "tok-1"`, as in `am`'s tests. A body is its lines joined with `"\n"`, no trailing newline.

### 4.1 `Comment` (`domain/comment.py`)

`Comment(card_id: str, key: str, body: str)`, a frozen dataclass, fields in that order: the card the comment goes on,
its idempotency key, its text. Assigning a field raises `dataclasses.FrozenInstanceError`. Two comments with equal
fields are equal.

### 4.2 Constants and the key (`logic/comments.py`)

- `CAP = 1500`: no body any composer returns is longer than `CAP` characters.
- `ELLIPSIS = "…"` (one character, U+2026).
- `key(run_id, card_id, event) -> str` is `f"{run_id}/{card_id}/{event}"`.

### 4.3 The body's frame, shared by every composer

Every body is:

```
unlit · <outcome> · run <run_id>
<lines of the outcome>
unlit-key: <key>
```

The first line and the last line are never cut. The last line is always `unlit-key: ` followed by the comment's `key`,
so a body can be recognised on the board by its last line (card 03.5.2.2 relies on it).

**Escaping.** Agent text and gate detail can hold `[[`, which the board reads as a link to a card. Every `[[` in agent
text (the quoted reason) and in a `detail` is broken to `[ [`, repeatedly, until none is left: `[[[x]]]` becomes
`[ [ [x]]]`. Card links the composer itself writes (`[[sub-1]]` in a run-end comment, 4.8) are not escaped.

**The cap.** When the joined body would exceed `CAP`:

1. If there is quoted agent text (only `compose_escalated` has one), it is escaped first and then cut, and the quoted
   line becomes `reason: "<cut text>" … (truncated; see `<see>`)`, where `<see>` is the composer's "see" command in
   backticks; the other lines are kept whole. The cut text is as long as `CAP` allows.
2. If even an empty quote does not fit, or there is no quote, the quoted line is dropped and the outcome's leading lines
   (the "before" lines below) are joined, cut, and followed by a line `… (truncated; see `<see>`)`; the trailing lines
   (the "after" lines: `next:` and `why:` of an escalation) and the first and last lines are kept whole.

Every escaped text stays free of `[[` after the cut.

### 4.4 `agent_reason(results, failed_phase) -> str | None`

`results` is a `Mapping[str, Any]` of a walk's results by phase; each value is a mapping or an object with attributes.
The agent's own explanation of the failure, from exactly one field per phase:

| `failed_phase` | field read |
|---|---|
| `validate_spec`, `validate_plan` | `reason` |
| `implement` | `blocked_reason` |
| `review` | `unresolved_blockers` (a list, its non-empty items joined with `"; "`) |

The field is read by key when the value is a `Mapping`, else by attribute; anything else (a string, a missing
attribute) reads as absent and never raises. Any other phase, a missing entry, a value that is not a `str` after the
join, an empty or whitespace-only string gives `None`. Otherwise the string is returned as it is (not stripped, not
escaped: escaping is the composer's).

### 4.5 `compose_escalated(*, run_id, card_id, token, failed_phase, detail, reason) -> Comment`

`card_id` is the escalated subtask; `key` is `key(run_id, card_id, f"escalated:{token}")`, so two leases of one run
make two comments. With `logs = f"unlit logs {run_id} {card_id} --phase {failed_phase}"`:

```
unlit · escalated · run r1
phase: review
detail: review blockers: 1 unresolved          (only when `detail` is truthy; escaped)
reason: "tests do not cover the empty list"    (only when `reason` is truthy; escaped; the one quoted line)
next: `unlit resume r1`
why: `unlit logs r1 card-476f1040 --phase review`
unlit-key: r1/card-476f1040/escalated:tok-1
```

"before" lines: `phase`, `detail`; "after" lines: `next`, `why`; the "see" command is `logs`. Without a reason the body
holds no `"` at all.

### 4.6 `compose_done(*, run_id, card_id, results, branch, resumed_at) -> Comment`

`results: Mapping[str, Any]` (the walk's results by phase, each a mapping or an object, read as in 4.4),
`branch: str`, `resumed_at: str | None`. `key` is `key(run_id, card_id, "done")`; the "see" command is
`unlit status <run_id>`. Facts only, never agent text. Lines in this order, each present only when its source is:

| Line | Present when | Source |
|---|---|---|
| `(resumed at <resumed_at>)` | `resumed_at is not None` | the argument |
| `branch: <branch>` | always | the argument |
| `commits: <n>` | `review.commit_count` is not `None` | `results["review"]` |
| `Plan-Hash: <h>` | either is truthy | `implement.plan_hash`, else `docs_commit.plan_hash` |
| `spec: <path>` | truthy | `spec.path` |
| `plan: <path>` | either is truthy | `plan.path`, else `plan_check.path` |
| `verified: `<c1>`, `<c2>`` | at least one row has a truthy `ok` | `verify.verified`, the `command` of each row whose `ok` is truthy, in order |
| `review findings fixed: <n>` | `review.findings` is not `None` | its `len` |

So a fresh walk gives:

```
unlit · done · run r1
branch: m12/task-x-476f1040
commits: 3
Plan-Hash: abcd1234
spec: docs/superpowers/specs/s.md
plan: docs/superpowers/plans/p.md
verified: `uv run pytest`
review findings fixed: 2
unlit-key: r1/card-476f1040/done
```

The implementer's report, the review's fix summary, a verify command's tail and any other agent text never appear.

### 4.7 `compose_canceled(*, run_id, card_id, before_phase, branch, relaunch) -> Comment`

A subtask a cancel left in progress. `key` is `key(run_id, card_id, "cancelled")`: the key keeps the spelling
`cancelled`, so a cancel comment already queued or posted under that key is the same comment. The header says
`canceled` (`kernel.logic.canceled.CANCELED`). The "see" command is `unlit status <run_id>`. `relaunch` is the caller's
command, written as given in backticks.

```
unlit · canceled · run r1
stopped before: implement                       (only when `before_phase is not None`)
branch: m12/task-x-476f1040
relaunch: `unlit run --milestone ms-21f4cf06`
unlit-key: r1/card-476f1040/cancelled
```

The module exposes no `compose_cancelled`.

### 4.8 `compose_base_failed(*, run_id, story_id, base_branch, detail) -> Comment`

On the story the merged base roots: `card_id` is `story_id`, `key` is `key(run_id, story_id, "base-failed")`, the "see"
command `unlit status <run_id>`.

```
unlit · base failed · run r1
base branch: m12/base-story-60189137
detail: merge conflict in src/x.py              (only when `detail` is truthy; escaped)
unlit-key: r1/story-60189137/base-failed
```

### 4.9 `compose_run_end(*, run_id, milestone_id, token, payload) -> Comment`

On the milestone card: `card_id` is `milestone_id`, `key` is `key(run_id, milestone_id, f"run-end:{token}")`, the
"see" command `unlit status <run_id>`. `payload: Mapping[str, Any]` is the milestone run's outcome payload; nested rows
are read as in 4.4 (mapping or attribute).

**Outcome**, the header's word:

1. `canceled` when the payload holds a truthy value under `canceled` or `cancelled` (any truthy value: `True`, `1`,
   `"yes"`; `False`, `None`, `0` are ignored, and a false value under one key does not hide a true one under the
   other). A cancel wins over every other flag.
2. else the first of `escalated`, `paused`, `done` whose value is truthy;
3. else `ended` (an unknown or empty payload never raises).

**An integrate failure** is an `escalated` outcome whose payload has the key `phase` and not the key `failed_phase`.

**Lines**, in order:

| Line | Present when |
|---|---|
| `done: <len(completed)> of <total>` | always; `of <total>` only when `total` is an `int` (else `done: <n>` alone); `completed` absent or empty counts 0 |
| `escalated: [[<subtask>]] at <phase>` | top-level `subtask` and `failed_phase` both truthy, else the first row of `escalations` with a truthy `subtask` (its `failed_phase`) |
| `parked: [[a]], [[b]]` | `stopped` has rows with a truthy `subtask` or, failing that, `story`; each such card, in order |
| `integrated: <branch>` | `integrated.branch` is truthy |
| `integrate failed at <phase>[ on [[<story>]]][: <detail>]` | an integrate failure; ` on [[story]]` when `story` is truthy; `: <detail>` (escaped) when `detail` is truthy |
| `next: `<command>`` | the next command below is not `None` |

**The next command**:

| Condition (first that holds) | Command |
|---|---|
| outcome `canceled`, or an integrate failure | `unlit run --milestone <milestone_id>` |
| outcome `escalated` or `paused` | `unlit resume <run_id>` |
| outcome `done` and an integrated branch | `git merge <branch>` |
| otherwise | none (no `next:` line) |

So a canceled run with an integrated branch relaunches rather than merges, and `compose_run_end(..., payload={})` is
exactly `unlit · ended · run r1`, `done: 0`, `unlit-key: r1/ms-21f4cf06/run-end:tok-1`.

### 4.10 Error paths

The composers do not raise on any payload shape `am`'s tests feed them (an empty payload, missing keys, a string where a
result was expected, a falsy flag): an unreadable value reads as absent (`ended` outcome, missing line, `None` reason).
A comment never fails a run. Arguments of the wrong type (a non-mapping `payload`) are a caller bug and are not
guarded.

## 5. Tests

Unit tier for both files: pure, no fakes, no I/O, no clock. Tests import only `runs`' `domain/`, `application/logic/`
and `kernel/`; they may not import `workflow`'s result classes, so `am`'s `ReviewResult`, `ImplementResult`,
`CriticResult`, `SpecResult`, `PlanResult` and `SubtaskSummary` become plain dicts, plus one small frozen dataclass
defined in the test file to prove the attribute read. Golden bodies are `am`'s with the `unlit` wording of 4.3-4.9. Test
names are `am`'s where `am`'s name still holds; the planner may rename, keeping one test per behaviour, and must keep the
map in step.

**`tests/modules/runs/domain/test_comment.py`** (unit: a value's invariant)

- `test_comment_is_frozen` (`am:59`).

**`tests/modules/runs/application/logic/test_comments.py`** (unit: a pure rule). Carried from `am` (line in `am`'s file):

- constants and key: `test_cap_is_1500:55`, `test_key_joins_run_card_and_event:65`;
- `agent_reason`: `…reads_the_critic_reason_for_both_validate_phases:70`, `…reads_blocked_reason_for_implement:76`,
  `…joins_unresolved_blockers_for_review:81`, `…reads_plain_mappings_too:86`, `…is_none_without_a_failure_field:104`
  (all seven parametrized cases), `…skips_empty_review_blockers:692`;
- escalated: `test_escalated_with_a_reason_golden_body:119`, `…without_a_reason_has_no_quoted_text:136`,
  `…without_a_detail_omits_the_detail_line:151`, `…keys_are_lease_token_scoped:157`,
  `test_a_10000_char_reason_is_cut_first_and_the_key_line_survives:166`,
  `test_agent_card_refs_are_broken_so_they_create_no_backlink:183`, `test_runs_of_three_brackets_are_fully_broken:189`,
  `test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut:195`,
  `test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands:202`,
  `test_escalated_detail_brackets_are_broken:697`, `test_an_over_cap_detail_drops_the_reason_and_still_fits:703`;
- done: `test_done_fresh_golden_body:242`, `…resumed_golden_body:261`, `…carries_no_agent_text:280` (the agent texts
  `did it`, `fixed both`, `5 passed` are in the input dicts as `report`, `fix_summary`, `tail`),
  `…after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash:286`,
  `…lists_only_the_verify_commands_that_passed:716`;
- canceled: `test_canceled_golden_body:309`, `test_cancel_comment_header_is_canceled:330`,
  `test_cancel_comment_key_keeps_legacy_spelling:341`, `test_compose_cancelled_is_gone:353` (the logic module has no
  attribute `compose_cancelled`), `test_canceled_without_a_phase_omits_the_stopped_before_line:731`;
- base failed: `test_base_failed_golden_body_goes_on_the_story:357`,
  `…detail_brackets_are_broken_and_an_over_cap_detail_is_cut:749`;
- run end: `test_run_end_golden_bodies:467` (four cases), `…reports_an_integrate_failure:474`,
  `…names_the_story_an_integrate_conflict_stopped_at:497`, `…of_a_cancel_that_escalated_names_the_escalated_card:512`,
  `…comment_reads_either_cancel_key:597` (2 × 3 cases), `…comment_reads_a_cancel_when_the_other_key_is_false:607`,
  `…comment_ignores_a_false_cancel_key:620`, `…of_a_cancel_with_an_integrated_branch_relaunches:633`,
  `…reads_a_truthy_non_bool_cancel_flag_as_canceled:656`, `…without_a_total_reports_the_count_alone:668`,
  `…keys_are_lease_token_scoped:673`, `…escapes_brackets_in_an_integrate_detail:680`,
  `…of_an_unknown_payload_does_not_raise:687`.

`test_done_lists_only_the_verify_commands_that_passed` builds a new results dict rather than mutating a shared one.

Added (no `am` test behind them):

- `test_agent_reason_and_done_read_attributes_as_well_as_keys`: a frozen dataclass in the test file (fields
  `blocked_reason`, `plan_hash`, `commit_count`, `findings`, `path`) as the `implement`, `review` and `spec` values:
  `agent_reason` returns its `blocked_reason`, and `compose_done` writes its `commits`, `Plan-Hash`, `spec` and findings
  lines. This is what `am`'s pydantic results proved for the attribute read.
- `test_every_comment_speaks_as_unlit`: a table over one call of each composer (escalated, done, canceled, base failed,
  and run end for `done`, `escalated`, `canceled`, `ended`): the first line starts `unlit · `, the last line starts
  `unlit-key: `, and no line holds the word `am` as a whole word (regex `\bam\b`) nor `am-key`.
- `test_a_bodys_last_line_is_its_key`: the same table: `body.split("\n")[-1] == f"unlit-key: {comment.key}"`, also for
  the over-cap bodies of `test_a_10000_char_reason…` and `test_base_failed_detail_brackets…`.
- `test_an_escalation_row_without_a_subtask_is_skipped`: `payload = {"escalated": True, "escalations": [{"subtask":
  None, "failed_phase": "x"}, {"subtask": "sub-2", "failed_phase": "verify"}], "completed": []}` gives the line
  `escalated: [[sub-2]] at verify`.
- `test_a_payload_with_garbage_rows_still_composes`: `stopped` rows and `integrated` given as strings, `escalations`
  as `[]`: no exception, outcome as flagged, no `parked:`/`integrated:` line.

## 6. Docs

- **New** `docs/project/engine-test-map/test_comments.md`, format of `README.md` and `test_base_branch.md`:
  - title `# Test map: `am` `tests/test_comments.py``; a `Source:` line (`am` at `74cc2a0`, `tests/test_comments.py`,
    which tests `src/agent_manager/comments.py`; this card `96279f00` maps l. 1-367, card 03.5.2.2 the outbox);
    abbreviations `C` for `tests/modules/runs/application/logic/test_comments.py`, `D` for
    `tests/modules/runs/domain/test_comment.py`.
  - `## Findings`, each ending with a closing the meta-test accepts:
    1. `compose_done` takes the walk's `results` mapping and not `SubtaskSummary`: `runs`' logic may import nothing of
       `workflow`. The caller passes `summary.results`; that it does is proved where `compose_done` is first called (the
       card run, story S6). Milestone 5 (story S6).
    2. Queuing and posting (`enqueue`, `flush`), the post's author `unlit`, and recognising an already-posted comment by
       its last `unlit-key:` line are not proved here. Milestone 5 (card 03.5.2.2).
    3. The rename to `unlit` (`unlit · …`, `unlit-key:`, `unlit resume|logs|status|run`) is the design's (P3 §5), and
       `as_unlit` (`tests/scenario/masking.py`) rewrites `am-key:` and the word `am` in the recordings, so the replay
       needs no deviation for it. None, by design.
  - `## Where each name went`: `Comment` → `unlit/modules/runs/domain/comment.py`; `CAP`, `ELLIPSIS`, `key`,
    `agent_reason`, the five `compose_*` and their private helpers → `unlit/modules/runs/application/logic/comments.py`;
    `models.CANCELED`, `models.CANCELED_STATUSES` → `unlit/kernel/logic/canceled.py` (already there); `enqueue`,
    `_post_one`, `_warning`, `flush` → card 03.5.2.2.
  - `## Tests`, columns `am test | verdict | unlit test | note`, one row for each of the 61 test functions in `am`'s
    order, the `am` cell `name:line`: the 45 composing tests `moved` (golden text reworded only), `reshaped` where the
    input changed shape (every test that built a `*Result` or `SubtaskSummary`: l. 70, 76, 81, 104, 242, 261, 280, 286,
    716) or `carried`, each naming its `C::`/`D::` test; the 16 outbox tests (l. 821, 852, 870, 964, 989, 1007, 1028,
    1037, 1060, 1075, 1097, 1117, 1141, 1156, 1182, 1198) `left`, note `card 03.5.2.2`.
  - `## Added`: the five added tests of section 5, one line each.
- `docs/project/engine-test-map/README.md`, section "Milestone 5: the files mapped": one row
  `| [test_comments.md](test_comments.md) | `tests/test_comments.py` | `96279f00` | 61 | 45 | 16 | 5 |` (Mapped and Left
  as they come out of the map; Added counts `## Added`).
- `docs/project/engine-deviations.md`: not touched. No `am` defect is fixed; the only text change is the design's rename
  (Finding 3). If the implementer does find and fix an obvious defect while porting, it gets a section in that file in
  its style (the `am` behaviour, the `unlit` behaviour, what it differs from, the commit, what the replay must expect).

## 7. Out of scope

- `enqueue`, `flush`, `_post_one`, `_warning` (`am:comments.py` l. 369-449), the outbox port and the `RunsBoard` port,
  the post's author `unlit`, the 16 outbox tests: card 03.5.2.2.
- Calling the composers (the escalation, done, cancel, base-failure and run-end paths of the run kinds, the lanes and the
  bases): stories S3, S5, S6.
- The run-end payload's shape itself (`run_milestone`'s payload, `total`): card 03.5.4.1 (payloads and outcomes); this
  card reads whatever mapping it is given.
- Any change to `workflow`, `board`, `runstore` or `kernel`, and any `contract/` or controller name.

## 8. Risks for the planner

- `xarch`'s `no-twins` guard (`min_fields: 3`) compares dataclasses: `Comment(card_id, key, body)` must not be a twin of
  another class; the board's `Comment` has five fields (`id`, `entity_id`, `author`, `body`, `created_at`) and is in
  another module, so none is expected. Run `uv run xarch check --strict` after adding it.
- `xarch`'s `dead-code` guard (`untested: true`) wants every public name tested: `ELLIPSIS` is proved through the
  truncation marker lines; if the guard asks for more, add a direct assertion in `test_cap_is_1500`'s neighbour rather
  than removing the constant.
- `no-callbacks` applies to `domain` and `logic`: no composer takes a function argument.
- Docstrings: `am`'s cite `B2`-`B9` and "legacy `am`"; rewrite them as contracts.
- The `…` in the marker is U+2026, one character; `CAP` arithmetic counts characters, as `am` does.
- The meta-test `test_map_rows_name_real_tests.py` checks that every non-`left` row names an existing test: write the
  map after the tests, and keep names in step if a test is renamed.

## 9. Review focus (inputs the tests above do not all pin)

1. A `total` of `True` (a `bool` is an `int`): `am` writes `done: n of True`; carried as is, not guarded.
2. An escalation row whose `failed_phase` is missing: `am` writes `at None`; carried.
3. A `run_id` or `branch` so long that the frame alone exceeds `CAP`: the first and last lines are never cut, so the cap
   cannot be met; `am` returns the over-long body. Carried; run ids are engine-made and short.
4. A truncated `before` block in a run-end comment can cut a `[[sub-…]]` link mid-way (an unclosed `[[`, which links
   nothing); carried.
5. A whitespace-only `reason` given straight to `compose_escalated` (not through `agent_reason`) is quoted; only
   `agent_reason` drops blank text. Carried.

---

# 03.5.2.1 runs: composing the comments — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `runs` gains the pure composers of the board comments (escalated, done, canceled, base failed, run end), each
turning one outcome's data into a `Comment` that speaks as `unlit`, with no store, board, clock or I/O.

**Architecture:** `Comment` is a frozen stdlib dataclass in `runs/domain/comment.py`. `CAP`, `ELLIPSIS`, `key`,
`agent_reason` and the five `compose_*` functions live in one logic file, `runs/application/logic/comments.py`, with their
helpers private to it; `CANCELED` and `CANCELED_STATUSES` come from `unlit/kernel/logic/canceled.py`. No port, no
service, no `contract/` or controller name. Tests are unit tests (pure, no fakes) mirroring each file.

**Tech Stack:** Python 3.13, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/03-5-2-1-runs-composing-96279f00.md` (copied above this line).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
  The full `uv run pytest -q` takes about two minutes; run it with `timeout 600`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only: no `B2`-`B9` tags, no "legacy `am`", no history, no comparison with `am`.
- `tests/scenario/` untouched; the `am` checkout `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile, a guard, a gate or an existing test; never skip a test or mark it xfail.
- `application/logic/` imports only `runs`' `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`, and **no
  library** (stdlib `collections.abc`, `typing` are fine). Nothing here imports `workflow`, `board` or `runstore`.
- `domain/comment.py` imports only the stdlib (`dataclasses`).
- Tests import only `runs`' `domain/`, `application/logic/` and `kernel/`, and the stdlib; no test imports `workflow`'s
  result classes: results are plain dicts, plus one frozen dataclass defined in the test file.
- No composer takes a function argument (`no-callbacks`); no port is added (spec §2).
- The text speaks as `unlit`: header `unlit · <outcome> · run <run_id>`, last line `unlit-key: <key>`, commands
  `unlit resume`, `unlit logs`, `unlit status`, `unlit run --milestone`; `git merge <branch>` stays. The cancel key's
  event stays spelled `cancelled`; the header says `canceled`.
- `ELLIPSIS` is the one character U+2026 (`…`); `CAP = 1500` counts characters.
- ruff: line length 140; `pytest.mark.parametrize` names as one comma-separated string, rows as `pytest.param(..., id=...)`
  or plain values.
- No test asserts on the wall clock.
- Never run `git stash` bare; never `pkill`/`killall`; stop a stuck test with `timeout`.

## Review Focus

Five inputs the spec implies and its own test list does not pin, most likely to bite first. Each is pinned as a row of
`test_a_bodys_last_line_is_its_key` (Task 6), because the property a person relies on for all five is the same: the
body's last line is its own `unlit-key:` line, so card 03.5.2.2 can recognise a posted comment.

1. **The frame alone longer than `CAP`** (a 2000-character `run_id`): the first and last lines are never cut, so the
   cap cannot be met; the last line must still be `unlit-key: <key>`. Row `frame-alone-over-cap`.
2. **A run-end comment with hundreds of parked cards**: the `before` lines are cut (possibly mid-`[[…]]`), the marker
   names `unlit status`, the key line stays last. Row `run-end-over-cap`.
3. **A done comment with hundreds of passing verify commands**: the facts are cut, the key line stays last. Row
   `done-over-cap`.
4. **Agent text that forges a key line** (a reason holding `"\nunlit-key: r1/other/done"`): the forged line sits inside
   the body, never last; the real key line ends the body. Row `reason-forging-a-key-line`.
5. **A gate detail that forges a key line and is over the cap**: the cut detail never ends the body; the real key line
   does. Row `detail-forging-a-key-line-over-cap`.

The spec's own §9 items (`total` of `True`, an escalation row without `failed_phase`, a whitespace-only reason given
straight to `compose_escalated`, a cut `[[` link in a run-end body) are carried from `am` unguarded, by the spec's
decision; this plan does not change them.

## File Structure

| File | Task | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/comment.py` (new) | 1 | `Comment(card_id, key, body)`, a frozen value |
| `tests/modules/runs/domain/test_comment.py` (new) | 1 | its invariant (frozen, equal by fields) |
| `unlit/modules/runs/application/logic/comments.py` (new) | 2-6 | `CAP`, `ELLIPSIS`, `key`, `agent_reason`, the five composers and their private helpers |
| `tests/modules/runs/application/logic/test_comments.py` (new) | 2-6 | the composers' unit tests, grown one task at a time |
| `docs/project/engine-test-map/test_comments.md` (new) | 7 | the map of `am`'s 61 tests |
| `docs/project/engine-test-map/README.md` (modify) | 7 | one row under "Milestone 5: the files mapped" |

Both new source paths were checked with `uv run xarch where`: `domain/` (unit tier, `tests/modules/runs/domain/test_comment.py`)
and `application/logic/` (unit tier, `tests/modules/runs/application/logic/test_comments.py`), as the spec's §3 table says.

The logic file and its test file are built by appending. Each task gives the **whole import block** to put at the top of
each file (replace the previous one) and the code to **append at the end** of each file, separated from what is above
by two blank lines. Do not reorder what earlier tasks wrote.

---

### Task 1: The `Comment` value

**Files:**
- Create: `unlit/modules/runs/domain/comment.py`
- Test: `tests/modules/runs/domain/test_comment.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.modules.runs.domain.comment.Comment`, a frozen dataclass with fields `card_id: str`, `key: str`,
  `body: str` in that order. Tasks 3-6 build it with keyword arguments.

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/modules/runs/domain/comment.py`
Expected: `part: domain/ in module 'runs'`, `tested by: unit tier: tests/modules/runs/domain/test_comment.py`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/domain/test_comment.py`:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.comment import Comment


def test_comment_is_frozen():
    comment = Comment(card_id="card-476f1040", key="k", body="b")
    with pytest.raises(dataclasses.FrozenInstanceError):
        comment.body = "x"
    assert comment == Comment(card_id="card-476f1040", key="k", body="b")
```

- [ ] **Step 3: Run it to see it fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_comment.py`
Expected: FAIL, `ModuleNotFoundError: No module named 'unlit.modules.runs.domain.comment'`.

- [ ] **Step 4: Write the value**

Create `unlit/modules/runs/domain/comment.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class Comment:
    """One composed outcome comment: the card it goes on, its idempotency key and its text."""

    card_id: str
    key: str
    body: str
```

- [ ] **Step 5: Run the test and the guards**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_comment.py && uv run ruff check && uv run xarch check --strict`
Expected: `1 passed`; `All checks passed!`; `OK: no violations`. If `xarch` reports `no-twins` for `Comment`, stop and
report it: the spec (§8) expects none, and the fix is not to rename fields to dodge the guard.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/comment.py tests/modules/runs/domain/test_comment.py
git commit -m "feat(runs): the Comment value an outcome comment is composed into"
```

---

### Task 2: `CAP`, `ELLIPSIS`, `key` and `agent_reason`

**Files:**
- Create: `unlit/modules/runs/application/logic/comments.py`
- Create: `tests/modules/runs/application/logic/test_comments.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces, in `unlit.modules.runs.application.logic.comments`: `CAP: int = 1500`; `ELLIPSIS: str = "…"`;
  `key(run_id: str, card_id: str, event: str) -> str`; `agent_reason(results: Mapping[str, Any], failed_phase: str) -> str | None`;
  the private `_field(value: Any, name: str) -> Any` (key read on a `Mapping`, else `getattr(value, name, None)`) that
  Tasks 4 and 6 reuse. In the test file: the constants `RUN`, `CARD`, `STORY`, `MILESTONE`, `TOKEN`, `BRANCH`,
  `RELAUNCH`, `RUN_END_KEY`, `VERIFY` and the builders `a_review(*, blockers=())`, `an_implement(*, blocked_reason=None)`,
  which later tasks use.

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/modules/runs/application/logic/comments.py`
Expected: `part: application/logic/ in module 'runs'`, `libraries: none`, `tested by: unit tier: tests/modules/runs/application/logic/test_comments.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/logic/test_comments.py` with this content (the shared constants and builders, the constant and key tests, and the `agent_reason` tests of spec §4.4; `am`'s result models are plain dicts):

```python
import pytest

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS, agent_reason, key

RUN = "r1"
CARD = "card-476f1040"
STORY = "story-60189137"
MILESTONE = "ms-21f4cf06"
TOKEN = "tok-1"
BRANCH = "m12/task-x-476f1040"
RELAUNCH = "unlit run --milestone ms-21f4cf06"
RUN_END_KEY = "unlit-key: r1/ms-21f4cf06/run-end:tok-1"
VERIFY = {"passed": True, "verified": [{"command": "uv run pytest", "ok": True, "tail": "5 passed"}], "detail": ""}


def a_review(*, blockers=()):
    return {
        "findings": ["a", "b"],
        "unresolved_blockers": list(blockers),
        "fix_summary": "fixed both",
        "porcelain": "",
        "commit_count": 3,
        "tagged_count": 1,
        "plan_hash": "abcd1234",
    }


def an_implement(*, blocked_reason=None):
    return {
        "blocked": blocked_reason is not None,
        "blocked_reason": blocked_reason,
        "resumed": False,
        "plan_hash": "abcd1234",
        "report": "did it",
    }


def test_cap_is_1500():
    assert CAP == 1500
    assert ELLIPSIS == "…"


def test_key_joins_run_card_and_event():
    assert key(RUN, CARD, "done") == "r1/card-476f1040/done"
    assert key(RUN, CARD, "escalated:tok-1") == "r1/card-476f1040/escalated:tok-1"


def test_agent_reason_reads_the_critic_reason_for_both_validate_phases():
    critic = {"blockers": True, "reason": "spec misses the error path", "summary": "blocked"}
    assert agent_reason({"validate_spec": critic}, "validate_spec") == "spec misses the error path"
    assert agent_reason({"validate_plan": critic}, "validate_plan") == "spec misses the error path"


def test_agent_reason_reads_blocked_reason_for_implement():
    results = {"implement": an_implement(blocked_reason="plan step 3 contradicts the spec")}
    assert agent_reason(results, "implement") == "plan step 3 contradicts the spec"


def test_agent_reason_joins_unresolved_blockers_for_review():
    results = {"review": a_review(blockers=("missing test", "wrong key"))}
    assert agent_reason(results, "review") == "missing test; wrong key"


def test_agent_reason_reads_plain_mappings_too():
    assert agent_reason({"implement": {"blocked_reason": "x"}}, "implement") == "x"
    assert agent_reason({"review": {"unresolved_blockers": ["a", "b"]}}, "review") == "a; b"


@pytest.mark.parametrize("results, phase", [
    pytest.param({"verify": {"passed": False, "detail": "red"}}, "verify", id="other-phase"),
    pytest.param({}, "implement", id="missing-entry"),
    pytest.param({"implement": an_implement(blocked_reason=None)}, "implement", id="none"),
    pytest.param({"validate_spec": {"blockers": True, "reason": "", "summary": "s"}}, "validate_spec", id="empty-string"),
    pytest.param({"validate_plan": {"blockers": True, "reason": None, "summary": "s"}}, "validate_plan", id="none-reason"),
    pytest.param({"review": a_review(blockers=())}, "review", id="empty-list"),
    pytest.param({"implement": "not a result"}, "implement", id="garbage"),
])
def test_agent_reason_is_none_without_a_failure_field(results, phase):
    assert agent_reason(results, phase) is None


def test_agent_reason_skips_empty_review_blockers():
    results = {"review": {"unresolved_blockers": ["", "missing test", ""]}}
    assert agent_reason(results, "review") == "missing test"
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.comments'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/runs/application/logic/comments.py` (the constants, the key, and the one-field-per-phase reason read):

```python
from collections.abc import Mapping
from typing import Any

CAP = 1500
"""No body a composer returns is longer than this many characters, unless its first and last lines alone are."""


ELLIPSIS = "…"
"""The one character that opens a truncation marker."""


_REASON_FIELDS = {
    "validate_spec": "reason",
    "validate_plan": "reason",
    "implement": "blocked_reason",
    "review": "unresolved_blockers",
}


def key(run_id: str, card_id: str, event: str) -> str:
    """The idempotency key `<run_id>/<card_id>/<event>`."""
    return f"{run_id}/{card_id}/{event}"


def _field(value: Any, name: str) -> Any:
    """`name` read by key off a mapping, else by attribute; `None` when absent. Never raises."""
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)


def agent_reason(results: Mapping[str, Any], failed_phase: str) -> str | None:
    """The agent's own explanation of `failed_phase`'s failure, or `None`.

    One field per phase: `reason` for `validate_spec` and `validate_plan`, `blocked_reason` for `implement`,
    `unresolved_blockers` for `review` (its non-empty items joined with `"; "`). Another phase, a missing entry, an
    unreadable value, or a blank string gives `None`; any other string is returned as it is.
    """
    name = _REASON_FIELDS.get(failed_phase)
    if name is None:
        return None
    value = _field(results.get(failed_phase), name)
    if isinstance(value, (list, tuple)):
        value = "; ".join(str(item) for item in value if item)
    if not isinstance(value, str) or not value.strip():
        return None
    return value
```

- [ ] **Step 5: Run the tests and the guards**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py && uv run ruff check && uv run xarch check --strict`
Expected: `14 passed`; `All checks passed!`; `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): CAP, key and agent_reason, the reason an agent gave for a failed phase"
```

---

### Task 3: `compose_escalated`, escaping and the cap

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py`
- Modify: `tests/modules/runs/application/logic/test_comments.py`

**Interfaces:**
- Consumes: `Comment` (Task 1); `CAP`, `ELLIPSIS`, `key` (Task 2).
- Produces: `compose_escalated(*, run_id: str, card_id: str, token: str, failed_phase: str, detail: str | None, reason: str | None) -> Comment`;
  the private `_unlink(text: str) -> str`, `_cmd(command: str) -> str` and
  `_render(first: str, before: Sequence[str], last: str, *, see: str, quote: tuple[str, str] | None = None, after: Sequence[str] = ()) -> str`
  that Tasks 4-6 call. In the test file: the builder
  `escalated(*, reason, detail="review blockers: 1 unresolved", phase="review", token=TOKEN)`, used again in Task 6.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_comments.py`, replace the import block at the top of the file with:

```python
import pytest

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS, agent_reason, compose_escalated, key
```

Append at the end of `tests/modules/runs/application/logic/test_comments.py` (the escalated golden bodies, the `[[` escaping and the cap of spec §4.3 and §4.5):

```python
def escalated(*, reason, detail="review blockers: 1 unresolved", phase="review", token=TOKEN):
    return compose_escalated(run_id=RUN, card_id=CARD, token=token, failed_phase=phase, detail=detail, reason=reason)


def test_escalated_with_a_reason_golden_body():
    comment = escalated(reason="tests do not cover the empty list")
    assert comment.card_id == CARD
    assert comment.key == "r1/card-476f1040/escalated:tok-1"
    assert comment.body == "\n".join([
        "unlit · escalated · run r1",
        "phase: review",
        "detail: review blockers: 1 unresolved",
        'reason: "tests do not cover the empty list"',
        "next: `unlit resume r1`",
        "why: `unlit logs r1 card-476f1040 --phase review`",
        "unlit-key: r1/card-476f1040/escalated:tok-1",
    ])


def test_escalated_without_a_reason_has_no_quoted_text():
    comment = escalated(reason=None)
    assert comment.body == "\n".join([
        "unlit · escalated · run r1",
        "phase: review",
        "detail: review blockers: 1 unresolved",
        "next: `unlit resume r1`",
        "why: `unlit logs r1 card-476f1040 --phase review`",
        "unlit-key: r1/card-476f1040/escalated:tok-1",
    ])
    assert '"' not in comment.body


def test_escalated_without_a_detail_omits_the_detail_line():
    comment = escalated(reason=None, detail=None)
    assert "detail:" not in comment.body
    assert comment.body.split("\n")[1] == "phase: review"


def test_escalated_keys_are_lease_token_scoped():
    first = escalated(reason=None, token="tok-1")
    second = escalated(reason=None, token="tok-2")
    assert first.key == "r1/card-476f1040/escalated:tok-1"
    assert second.key == "r1/card-476f1040/escalated:tok-2"
    assert first.key != second.key
    assert second.body.split("\n")[-1] == "unlit-key: r1/card-476f1040/escalated:tok-2"


def test_a_10000_char_reason_is_cut_first_and_the_key_line_survives():
    comment = escalated(reason="x" * 10_000, detail="implement blocked", phase="implement")
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert lines[0] == "unlit · escalated · run r1"
    assert lines[1] == "phase: implement"
    assert lines[2] == "detail: implement blocked"
    assert lines[3].startswith('reason: "xxxx')
    assert lines[3].endswith('" … (truncated; see `unlit logs r1 card-476f1040 --phase implement`)')
    assert lines[3].count("x") > 1000
    assert lines[4] == "next: `unlit resume r1`"
    assert lines[5] == "why: `unlit logs r1 card-476f1040 --phase implement`"
    assert lines[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


def test_agent_card_refs_are_broken_so_they_create_no_backlink():
    comment = escalated(reason="see [[4f31e025-aaaa]] for context")
    assert 'reason: "see [ [4f31e025-aaaa]] for context"' in comment.body
    assert "[[" not in comment.body


def test_runs_of_three_brackets_are_fully_broken():
    comment = escalated(reason="[[[x]]]")
    assert 'reason: "[ [ [x]]]"' in comment.body
    assert "[[" not in comment.body


def test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut():
    comment = escalated(reason="[[" * 5000)
    assert len(comment.body) <= CAP
    assert "[[" not in comment.body
    assert comment.body.split("\n")[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


def test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands():
    comment = escalated(reason=None, detail="d" * 5000, phase="implement")
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert lines[0] == "unlit · escalated · run r1"
    assert lines[-4] == "… (truncated; see `unlit logs r1 card-476f1040 --phase implement`)"
    assert lines[-3] == "next: `unlit resume r1`"
    assert lines[-2] == "why: `unlit logs r1 card-476f1040 --phase implement`"
    assert lines[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"


def test_escalated_detail_brackets_are_broken():
    comment = escalated(reason=None, detail="gate saw [[4f31e025-aaaa]]")
    assert "detail: gate saw [ [4f31e025-aaaa]]" in comment.body.split("\n")
    assert "[[" not in comment.body


def test_an_over_cap_detail_drops_the_reason_and_still_fits():
    comment = escalated(reason="short reason", detail="d" * 5000, phase="implement")
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert "short reason" not in comment.body
    assert lines[0] == "unlit · escalated · run r1"
    assert lines[1].startswith("phase: implement")
    assert lines[-4] == "… (truncated; see `unlit logs r1 card-476f1040 --phase implement`)"
    assert lines[-3] == "next: `unlit resume r1`"
    assert lines[-2] == "why: `unlit logs r1 card-476f1040 --phase implement`"
    assert lines[-1] == "unlit-key: r1/card-476f1040/escalated:tok-1"
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py`
Expected: FAIL at collection, `ImportError: cannot import name 'compose_escalated'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/logic/comments.py`, replace the import block at the top of the file with:

```python
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.runs.domain.comment import Comment
```

Append at the end of `unlit/modules/runs/application/logic/comments.py` (escaping, backticks, the capped renderer of spec §4.3, and the escalation composer):

```python
def _unlink(text: str) -> str:
    """`text` with every `[[` broken to `[ [` until none is left."""
    while "[[" in text:
        text = text.replace("[[", "[ [")
    return text


def _cmd(command: str) -> str:
    """`command` in backticks."""
    return f"`{command}`"


def _render(
    first: str,
    before: Sequence[str],
    last: str,
    *,
    see: str,
    quote: tuple[str, str] | None = None,
    after: Sequence[str] = (),
) -> str:
    """The lines `first`, `before`, the quoted line, `after`, `last`, cut to at most `CAP` characters.

    The quoted text (`quote` is `(label, text)`) is escaped, then cut first; when even an empty quote does not fit,
    the quoted line is dropped and the joined `before` lines are cut. A cut is followed by a marker naming `see`.
    `first`, `after` and `last` are never cut.
    """
    marker = f"{ELLIPSIS} (truncated; see {_cmd(see)})"
    if quote is not None:
        label, text = quote
        text = _unlink(text)
        body = "\n".join([first, *before, f'{label}: "{text}"', *after, last])
        if len(body) <= CAP:
            return body
        empty = "\n".join([first, *before, f'{label}: "" {marker}', *after, last])
        room = CAP - len(empty)
        if room > 0:
            cut = f'{label}: "{text[:room]}" {marker}'
            return "\n".join([first, *before, cut, *after, last])
    else:
        body = "\n".join([first, *before, *after, last])
        if len(body) <= CAP:
            return body
    kept = "\n".join([first, marker, *after, last])
    room = CAP - len(kept) - 1
    head = "\n".join(before)[: max(room, 0)]
    return "\n".join([first, head, marker, *after, last])


def compose_escalated(
    *,
    run_id: str,
    card_id: str,
    token: str,
    failed_phase: str,
    detail: str | None,
    reason: str | None,
) -> Comment:
    """A subtask's escalation: its phase, the escaped detail, the agent's quoted reason, and what to run next.

    The key is scoped to the lease `token`, so each lease of one run makes its own comment.
    """
    comment_key = key(run_id, card_id, f"escalated:{token}")
    logs = f"unlit logs {run_id} {card_id} --phase {failed_phase}"
    before = [f"phase: {failed_phase}"]
    if detail:
        before.append(f"detail: {_unlink(detail)}")
    body = _render(
        f"unlit · escalated · run {run_id}",
        before,
        f"unlit-key: {comment_key}",
        see=logs,
        quote=("reason", reason) if reason else None,
        after=[f"next: {_cmd(f'unlit resume {run_id}')}", f"why: {_cmd(logs)}"],
    )
    return Comment(card_id=card_id, key=comment_key, body=body)
```

- [ ] **Step 4: Run the tests and the guards**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py && uv run ruff check && uv run xarch check --strict`
Expected: `25 passed`; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): compose_escalated, with escaped agent text and the 1500-character cap"
```

---

### Task 4: `compose_done`

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py`
- Modify: `tests/modules/runs/application/logic/test_comments.py`

**Interfaces:**
- Consumes: `Comment`; `key`, `_field`, `_cmd`, `_render`.
- Produces: `compose_done(*, run_id: str, card_id: str, results: Mapping[str, Any], branch: str, resumed_at: str | None) -> Comment`.
  In the test file: the frozen dataclass `AResult`, the builders `done_results()` and `done(*, results=None, resumed_at=None)`,
  used again in Task 6.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_comments.py`, replace the import block at the top of the file with:

```python
from dataclasses import dataclass

import pytest

from unlit.modules.runs.application.logic.comments import CAP, ELLIPSIS, agent_reason, compose_done, compose_escalated, key
```

Append at the end of `tests/modules/runs/application/logic/test_comments.py` (the done golden bodies of spec §4.6, and the added `test_agent_reason_and_done_read_attributes_as_well_as_keys`, whose `AResult` proves the attribute read):

```python
@dataclass(frozen=True)
class AResult:
    blocked_reason: str | None = None
    plan_hash: str | None = None
    commit_count: int | None = None
    findings: tuple[str, ...] | None = None
    path: str | None = None


def done_results():
    return {
        "spec": {"path": "docs/superpowers/specs/s.md", "note": None},
        "plan": {"path": "docs/superpowers/plans/p.md", "self_reviewed": True, "note": None},
        "implement": an_implement(),
        "review": a_review(),
        "verify": VERIFY,
    }


def done(*, results=None, resumed_at=None):
    return compose_done(
        run_id=RUN, card_id=CARD, results=results if results is not None else done_results(), branch=BRANCH, resumed_at=resumed_at
    )


def test_done_fresh_golden_body():
    comment = done()
    assert comment.card_id == CARD
    assert comment.key == "r1/card-476f1040/done"
    assert comment.body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "plan: docs/superpowers/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_done_resumed_golden_body():
    comment = done(resumed_at="review")
    assert comment.key == "r1/card-476f1040/done"
    assert comment.body == "\n".join([
        "unlit · done · run r1",
        "(resumed at review)",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "plan: docs/superpowers/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_done_carries_no_agent_text():
    body = done().body
    for agent_text in ("did it", "fixed both", "5 passed", '"'):
        assert agent_text not in body


def test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash():
    results = {
        "plan_check": {"found": True, "path": ".claude/plans/p.md", "validated": True},
        "docs_commit": {"plan_hash": "feedbeef"},
        "review": a_review(),
        "verify": VERIFY,
    }
    assert done(results=results).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: feedbeef",
        "plan: .claude/plans/p.md",
        "verified: `uv run pytest`",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])


def test_done_lists_only_the_verify_commands_that_passed():
    results = {
        **done_results(),
        "verify": {
            "passed": False,
            "verified": [
                {"command": "uv run pytest", "ok": True, "tail": ""},
                {"command": "uv run ruff check", "ok": False, "tail": ""},
            ],
            "detail": "",
        },
    }
    lines = done(results=results).body.split("\n")
    assert "verified: `uv run pytest`" in lines
    assert "ruff" not in "\n".join(lines)


def test_agent_reason_and_done_read_attributes_as_well_as_keys():
    results = {
        "implement": AResult(blocked_reason="plan step 3 contradicts the spec", plan_hash="abcd1234"),
        "review": AResult(commit_count=3, findings=("a", "b")),
        "spec": AResult(path="docs/superpowers/specs/s.md"),
    }
    assert agent_reason(results, "implement") == "plan step 3 contradicts the spec"
    assert done(results=results).body == "\n".join([
        "unlit · done · run r1",
        "branch: m12/task-x-476f1040",
        "commits: 3",
        "Plan-Hash: abcd1234",
        "spec: docs/superpowers/specs/s.md",
        "review findings fixed: 2",
        "unlit-key: r1/card-476f1040/done",
    ])
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py`
Expected: FAIL at collection, `ImportError: cannot import name 'compose_done'`.

- [ ] **Step 3: Write the implementation**

Append at the end of `unlit/modules/runs/application/logic/comments.py` (facts only, each line present only when its source is; `results` is the walk's mapping, not a summary object):

```python
def compose_done(
    *,
    run_id: str,
    card_id: str,
    results: Mapping[str, Any],
    branch: str,
    resumed_at: str | None,
) -> Comment:
    """A subtask's done comment, facts only and never agent text, read from the walk's `results` by phase.

    Each line is present only when its source is: the branch always; the resume point, the review's commit count,
    the Plan-Hash (`implement`'s, else `docs_commit`'s), the spec path, the plan path (`plan`'s, else
    `plan_check`'s), the verify commands that passed, and the number of review findings fixed.
    """
    review = results.get("review")
    lines: list[str] = []
    if resumed_at is not None:
        lines.append(f"(resumed at {resumed_at})")
    lines.append(f"branch: {branch}")
    commits = _field(review, "commit_count")
    if commits is not None:
        lines.append(f"commits: {commits}")
    plan_hash = _field(results.get("implement"), "plan_hash") or _field(results.get("docs_commit"), "plan_hash")
    if plan_hash:
        lines.append(f"Plan-Hash: {plan_hash}")
    spec_path = _field(results.get("spec"), "path")
    if spec_path:
        lines.append(f"spec: {spec_path}")
    plan_path = _field(results.get("plan"), "path") or _field(results.get("plan_check"), "path")
    if plan_path:
        lines.append(f"plan: {plan_path}")
    rows = _field(results.get("verify"), "verified") or []
    verified = [str(_field(row, "command")) for row in rows if _field(row, "ok")]
    if verified:
        lines.append("verified: " + ", ".join(_cmd(command) for command in verified))
    findings = _field(review, "findings")
    if findings is not None:
        lines.append(f"review findings fixed: {len(findings)}")
    comment_key = key(run_id, card_id, "done")
    body = _render(f"unlit · done · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}")
    return Comment(card_id=card_id, key=comment_key, body=body)
```

- [ ] **Step 4: Run the tests and the guards**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py && uv run ruff check && uv run xarch check --strict`
Expected: `31 passed`; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): compose_done, the facts of a finished subtask"
```

---

### Task 5: `compose_canceled` and `compose_base_failed`

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py`
- Modify: `tests/modules/runs/application/logic/test_comments.py`

**Interfaces:**
- Consumes: `Comment`; `key`, `_unlink`, `_cmd`, `_render`; `CANCELED` from `unlit.kernel.logic.canceled`.
- Produces: `compose_canceled(*, run_id: str, card_id: str, before_phase: str | None, branch: str, relaunch: str) -> Comment`;
  `compose_base_failed(*, run_id: str, story_id: str, base_branch: str, detail: str | None) -> Comment`. The module has
  no `compose_cancelled`. In the test file: the builders `canceled(*, before_phase="implement")` and
  `base_failed(*, detail="merge conflict in src/x.py")`, used again in Task 6.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_comments.py`, replace the import block at the top of the file with:

```python
from dataclasses import dataclass

import pytest

from unlit.modules.runs.application.logic import comments
from unlit.modules.runs.application.logic.comments import (
    CAP,
    ELLIPSIS,
    agent_reason,
    compose_base_failed,
    compose_canceled,
    compose_done,
    compose_escalated,
    key,
)
```

Append at the end of `tests/modules/runs/application/logic/test_comments.py` (the canceled and base-failed bodies of spec §4.7 and §4.8):

```python
def canceled(*, before_phase="implement"):
    return compose_canceled(run_id=RUN, card_id=CARD, before_phase=before_phase, branch=BRANCH, relaunch=RELAUNCH)


def base_failed(*, detail="merge conflict in src/x.py"):
    return compose_base_failed(run_id=RUN, story_id=STORY, base_branch="m12/base-story-60189137", detail=detail)


def test_canceled_golden_body():
    comment = canceled()
    assert comment.card_id == CARD
    assert comment.key == "r1/card-476f1040/cancelled"
    assert comment.body == "\n".join([
        "unlit · canceled · run r1",
        "stopped before: implement",
        "branch: m12/task-x-476f1040",
        "relaunch: `unlit run --milestone ms-21f4cf06`",
        "unlit-key: r1/card-476f1040/cancelled",
    ])


def test_cancel_comment_header_is_canceled():
    assert canceled().body.split("\n")[0] == "unlit · canceled · run r1"


def test_cancel_comment_key_keeps_legacy_spelling():
    comment = canceled(before_phase=None)
    assert comment.key == "r1/card-476f1040/cancelled"
    assert comment.body.split("\n")[-1] == "unlit-key: r1/card-476f1040/cancelled"


def test_compose_cancelled_is_gone():
    assert not hasattr(comments, "compose_cancelled")


def test_canceled_without_a_phase_omits_the_stopped_before_line():
    assert canceled(before_phase=None).body == "\n".join([
        "unlit · canceled · run r1",
        "branch: m12/task-x-476f1040",
        "relaunch: `unlit run --milestone ms-21f4cf06`",
        "unlit-key: r1/card-476f1040/cancelled",
    ])


def test_base_failed_golden_body_goes_on_the_story():
    comment = base_failed()
    assert comment.card_id == STORY
    assert comment.key == "r1/story-60189137/base-failed"
    assert comment.body == "\n".join([
        "unlit · base failed · run r1",
        "base branch: m12/base-story-60189137",
        "detail: merge conflict in src/x.py",
        "unlit-key: r1/story-60189137/base-failed",
    ])


def test_base_failed_detail_brackets_are_broken_and_an_over_cap_detail_is_cut():
    comment = base_failed(detail="[[x]] " * 1000)
    lines = comment.body.split("\n")
    assert len(comment.body) <= CAP
    assert "[[" not in comment.body
    assert lines[0] == "unlit · base failed · run r1"
    assert lines[-2] == "… (truncated; see `unlit status r1`)"
    assert lines[-1] == "unlit-key: r1/story-60189137/base-failed"
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py`
Expected: FAIL at collection, `ImportError: cannot import name 'compose_base_failed'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/logic/comments.py`, replace the import block at the top of the file with:

```python
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.kernel.logic.canceled import CANCELED
from unlit.modules.runs.domain.comment import Comment
```

Append at the end of `unlit/modules/runs/application/logic/comments.py` (the cancel comment keeps the key event `cancelled` and says `canceled` in its header; the base failure goes on the story):

```python
def compose_canceled(
    *,
    run_id: str,
    card_id: str,
    before_phase: str | None,
    branch: str,
    relaunch: str,
) -> Comment:
    """A subtask a cancel left in progress: the phase it stopped before, its branch, and the `relaunch` command.

    The key's event is spelled `cancelled`, so a cancel comment already queued or posted under it is this comment.
    """
    lines: list[str] = []
    if before_phase is not None:
        lines.append(f"stopped before: {before_phase}")
    lines.append(f"branch: {branch}")
    lines.append(f"relaunch: {_cmd(relaunch)}")
    comment_key = key(run_id, card_id, "cancelled")
    body = _render(
        f"unlit · {CANCELED} · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=card_id, key=comment_key, body=body)


def compose_base_failed(
    *,
    run_id: str,
    story_id: str,
    base_branch: str,
    detail: str | None,
) -> Comment:
    """A merged base that failed, on the story it roots: the base branch and the escaped detail."""
    lines = [f"base branch: {base_branch}"]
    if detail:
        lines.append(f"detail: {_unlink(detail)}")
    comment_key = key(run_id, story_id, "base-failed")
    body = _render(
        f"unlit · base failed · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=story_id, key=comment_key, body=body)
```

- [ ] **Step 4: Run the tests and the guards**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py && uv run ruff check && uv run xarch check --strict`
Expected: `38 passed`; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): compose_canceled and compose_base_failed"
```

---

### Task 6: `compose_run_end` and the comments every composer shares

**Files:**
- Modify: `unlit/modules/runs/application/logic/comments.py`
- Modify: `tests/modules/runs/application/logic/test_comments.py`

**Interfaces:**
- Consumes: `Comment`; `key`, `_field`, `_unlink`, `_cmd`, `_render`; `CANCELED`, `CANCELED_STATUSES`; every
  composer of Tasks 3-5 and their test builders.
- Produces: `compose_run_end(*, run_id: str, milestone_id: str, token: str, payload: Mapping[str, Any]) -> Comment`.
  The module is now complete as spec §4 describes it.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_comments.py`, replace the import block at the top of the file with:

```python
import re
from dataclasses import dataclass

import pytest

from unlit.modules.runs.application.logic import comments
from unlit.modules.runs.application.logic.comments import (
    CAP,
    ELLIPSIS,
    agent_reason,
    compose_base_failed,
    compose_canceled,
    compose_done,
    compose_escalated,
    compose_run_end,
    key,
)
```

Append at the end of `tests/modules/runs/application/logic/test_comments.py` (the run-end tests of spec §4.9-§4.10, the added `test_an_escalation_row_without_a_subtask_is_skipped`, `test_a_payload_with_garbage_rows_still_composes`, `test_every_comment_speaks_as_unlit`, and `test_a_bodys_last_line_is_its_key` with the five Review Focus rows):

```python
def run_end(payload, *, token=TOKEN):
    return compose_run_end(run_id=RUN, milestone_id=MILESTONE, token=token, payload=payload)


@pytest.mark.parametrize("payload, expected", [
    pytest.param(
        {
            "done": True,
            "run_id": RUN,
            "completed": ["sub-1", "sub-2", "sub-3"],
            "total": 3,
            "integrated": {"branch": "m12-integrate", "worktree": "/w", "merged": [], "resolved": []},
            "warnings": [],
        },
        ["unlit · done · run r1", "done: 3 of 3", "integrated: m12-integrate", "next: `git merge m12-integrate`"],
        id="done",
    ),
    pytest.param(
        {
            "escalated": True,
            "run_id": RUN,
            "level": 0,
            "story": "st-1",
            "subtask": "sub-1",
            "failed_phase": "review",
            "detail": "review blockers: 1 unresolved",
            "stopped": [{"story": "st-2", "subtask": "sub-2", "before_phase": "implement"}],
            "completed": ["sub-0"],
            "total": 4,
            "warnings": [],
        },
        ["unlit · escalated · run r1", "done: 1 of 4", "escalated: [[sub-1]] at review", "parked: [[sub-2]]",
         "next: `unlit resume r1`"],
        id="escalated",
    ),
    pytest.param(
        {
            "paused": True,
            "run_id": RUN,
            "stopped": [{"story": "st-2", "subtask": "sub-2", "before_phase": "implement"}],
            "completed": ["sub-0", "sub-1"],
            "pending": ["st-3"],
            "resume": "unlit resume r1",
            "total": 5,
            "warnings": [],
        },
        ["unlit · paused · run r1", "done: 2 of 5", "parked: [[sub-2]]", "next: `unlit resume r1`"],
        id="paused",
    ),
    pytest.param(
        {
            "cancelled": True,
            "run_id": RUN,
            "stopped": [
                {"story": "st-2", "subtask": "sub-2", "before_phase": "verify"},
                {"story": "st-3", "subtask": None, "before_phase": None},
            ],
            "completed": [],
            "pending": [],
            "total": 2,
            "warnings": [],
        },
        ["unlit · canceled · run r1", "done: 0 of 2", "parked: [[sub-2]], [[st-3]]",
         "next: `unlit run --milestone ms-21f4cf06`"],
        id="canceled",
    ),
])
def test_run_end_golden_bodies(payload, expected):
    comment = run_end(payload)
    assert comment.card_id == MILESTONE
    assert comment.key == "r1/ms-21f4cf06/run-end:tok-1"
    assert comment.body == "\n".join([*expected, RUN_END_KEY])


def test_run_end_reports_an_integrate_failure():
    payload = {
        "escalated": True,
        "phase": "verify",
        "story": None,
        "files": [],
        "detail": "verification failed: uv run pytest",
        "run_id": RUN,
        "completed": ["sub-1", "sub-2", "sub-3"],
        "total": 3,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · escalated · run r1",
        "done: 3 of 3",
        "integrate failed at verify: verification failed: uv run pytest",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


def test_run_end_names_the_story_an_integrate_conflict_stopped_at():
    payload = {
        "escalated": True,
        "phase": "resolve",
        "story": "st-2",
        "files": ["src/x.py"],
        "detail": "conflict in src/x.py",
        "run_id": RUN,
        "completed": [],
        "total": 2,
        "warnings": [],
    }
    assert "integrate failed at resolve on [[st-2]]: conflict in src/x.py" in run_end(payload).body.split("\n")


def test_run_end_of_a_cancel_that_escalated_names_the_escalated_card():
    payload = {
        "cancelled": True,
        "run_id": RUN,
        "stopped": [],
        "completed": ["sub-0"],
        "pending": [],
        "escalations": [{"level": 0, "story": "st-1", "subtask": "sub-1", "failed_phase": "implement", "detail": "blocked"}],
        "total": 3,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 1 of 3",
        "escalated: [[sub-1]] at implement",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("cancel_key", ["cancelled", "canceled"])
@pytest.mark.parametrize("payload, expected", [
    pytest.param(
        {
            "run_id": RUN,
            "stopped": [
                {"story": "st-2", "subtask": "sub-2", "before_phase": "verify"},
                {"story": "st-3", "subtask": None, "before_phase": None},
            ],
            "completed": [],
            "pending": [],
            "total": 2,
            "warnings": [],
        },
        ["unlit · canceled · run r1", "done: 0 of 2", "parked: [[sub-2]], [[st-3]]",
         "next: `unlit run --milestone ms-21f4cf06`"],
        id="parked",
    ),
    pytest.param(
        {
            "escalated": True,
            "phase": "verify",
            "run_id": RUN,
            "stopped": [],
            "completed": ["sub-0"],
            "pending": [],
            "escalations": [{"level": 0, "story": "st-1", "subtask": "sub-1", "failed_phase": "implement", "detail": "blocked"}],
            "total": 3,
            "warnings": [],
        },
        ["unlit · canceled · run r1", "done: 1 of 3", "escalated: [[sub-1]] at implement",
         "next: `unlit run --milestone ms-21f4cf06`"],
        id="escalated",
    ),
    pytest.param(
        {"done": True, "run_id": RUN, "completed": ["sub-0"], "total": 1, "warnings": []},
        ["unlit · canceled · run r1", "done: 1 of 1", "next: `unlit run --milestone ms-21f4cf06`"],
        id="done",
    ),
])
def test_run_end_comment_reads_either_cancel_key(cancel_key, payload, expected):
    comment = run_end({cancel_key: True, **payload})
    assert comment.card_id == MILESTONE
    assert comment.key == "r1/ms-21f4cf06/run-end:tok-1"
    assert comment.body == "\n".join([*expected, RUN_END_KEY])


@pytest.mark.parametrize("false_key, true_key", [("cancelled", "canceled"), ("canceled", "cancelled")])
def test_run_end_comment_reads_a_cancel_when_the_other_key_is_false(false_key, true_key):
    payload = {false_key: False, true_key: True, "run_id": RUN, "completed": [], "total": 1}
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 0 of 1",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("falsy", [False, None, 0])
def test_run_end_comment_ignores_a_false_cancel_key(falsy):
    payload = {"canceled": falsy, "paused": True, "run_id": RUN, "completed": [], "total": 1}
    assert run_end(payload).body == "\n".join([
        "unlit · paused · run r1",
        "done: 0 of 1",
        "next: `unlit resume r1`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("cancel_key", ["cancelled", "canceled"])
def test_run_end_of_a_cancel_with_an_integrated_branch_relaunches(cancel_key):
    payload = {
        cancel_key: True,
        "done": True,
        "run_id": RUN,
        "completed": ["sub-0"],
        "integrated": {"branch": "m3-integrate"},
        "total": 1,
        "warnings": [],
    }
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 1 of 1",
        "integrated: m3-integrate",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


@pytest.mark.parametrize("cancel_key", ["cancelled", "canceled"])
@pytest.mark.parametrize("truthy", [1, "yes"])
def test_run_end_reads_a_truthy_non_bool_cancel_flag_as_canceled(cancel_key, truthy):
    payload = {cancel_key: truthy, "run_id": RUN, "completed": [], "total": 1}
    assert run_end(payload).body == "\n".join([
        "unlit · canceled · run r1",
        "done: 0 of 1",
        "next: `unlit run --milestone ms-21f4cf06`",
        RUN_END_KEY,
    ])


def test_run_end_without_a_total_reports_the_count_alone():
    body = run_end({"paused": True, "run_id": RUN, "completed": ["sub-0"]}).body
    assert body.split("\n")[1] == "done: 1"


def test_run_end_keys_are_lease_token_scoped():
    first = run_end({"done": True}, token="tok-1")
    second = run_end({"done": True}, token="tok-2")
    assert first.key == "r1/ms-21f4cf06/run-end:tok-1"
    assert second.key == "r1/ms-21f4cf06/run-end:tok-2"


def test_run_end_escapes_brackets_in_an_integrate_detail():
    payload = {"escalated": True, "phase": "verify", "story": None, "detail": "see [[x]]", "completed": []}
    body = run_end(payload).body
    assert "integrate failed at verify: see [ [x]]" in body
    assert "[[" not in body


def test_run_end_of_an_unknown_payload_does_not_raise():
    assert run_end({}).body == "\n".join(["unlit · ended · run r1", "done: 0", RUN_END_KEY])


def test_an_escalation_row_without_a_subtask_is_skipped():
    payload = {
        "escalated": True,
        "escalations": [{"subtask": None, "failed_phase": "x"}, {"subtask": "sub-2", "failed_phase": "verify"}],
        "completed": [],
    }
    assert "escalated: [[sub-2]] at verify" in run_end(payload).body.split("\n")


def test_a_payload_with_garbage_rows_still_composes():
    payload = {"escalated": True, "stopped": ["sub-2", "sub-3"], "integrated": "m12-integrate", "escalations": [], "completed": []}
    assert run_end(payload).body == "\n".join([
        "unlit · escalated · run r1",
        "done: 0",
        "next: `unlit resume r1`",
        RUN_END_KEY,
    ])


EVERY_COMPOSER = [
    pytest.param(escalated(reason="tests do not cover the empty list"), id="escalated"),
    pytest.param(done(), id="done"),
    pytest.param(canceled(), id="canceled"),
    pytest.param(base_failed(), id="base-failed"),
    pytest.param(run_end({"done": True, "completed": ["sub-1"], "total": 1, "integrated": {"branch": "m12-integrate"}}), id="run-end-done"),
    pytest.param(run_end({"escalated": True, "subtask": "sub-1", "failed_phase": "review", "completed": []}), id="run-end-escalated"),
    pytest.param(run_end({"canceled": True, "completed": []}), id="run-end-canceled"),
    pytest.param(run_end({}), id="run-end-ended"),
]


@pytest.mark.parametrize("comment", EVERY_COMPOSER)
def test_every_comment_speaks_as_unlit(comment):
    lines = comment.body.split("\n")
    assert lines[0].startswith("unlit · ")
    assert lines[-1].startswith("unlit-key: ")
    assert not any(re.search(r"\bam\b", line) for line in lines)
    assert "am-key" not in comment.body


@pytest.mark.parametrize("comment", [
    *EVERY_COMPOSER,
    pytest.param(escalated(reason="x" * 10_000, detail="implement blocked", phase="implement"), id="escalated-over-cap"),
    pytest.param(base_failed(detail="[[x]] " * 1000), id="base-failed-over-cap"),
    pytest.param(compose_escalated(run_id="r" * 2000, card_id=CARD, token=TOKEN, failed_phase="review", detail=None, reason="why"),
                 id="frame-alone-over-cap"),
    pytest.param(run_end({"paused": True, "stopped": [{"subtask": f"sub-{n}"} for n in range(300)], "completed": []}),
                 id="run-end-over-cap"),
    pytest.param(done(results={**done_results(), "verify": {"verified": [{"command": f"check-{n}", "ok": True} for n in range(300)]}}),
                 id="done-over-cap"),
    pytest.param(escalated(reason="first\nunlit-key: r1/other/done"), id="reason-forging-a-key-line"),
    pytest.param(base_failed(detail="d" * 3000 + "\nunlit-key: r1/other/done"), id="detail-forging-a-key-line-over-cap"),
])
def test_a_bodys_last_line_is_its_key(comment):
    assert comment.body.split("\n")[-1] == f"unlit-key: {comment.key}"
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py`
Expected: FAIL at collection, `ImportError: cannot import name 'compose_run_end'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/runs/application/logic/comments.py`, replace the import block at the top of the file with:

```python
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.kernel.logic.canceled import CANCELED, CANCELED_STATUSES
from unlit.modules.runs.domain.comment import Comment
```

Append at the end of `unlit/modules/runs/application/logic/comments.py` (the outcome precedence, the integrate failure, the lines and the next command of spec §4.9):

```python
_RUN_OUTCOMES = ("escalated", "paused", "done")


def _ref(card_id: str) -> str:
    """`card_id` as a board link."""
    return f"[[{card_id}]]"


def _escalation(payload: Mapping[str, Any]) -> tuple[Any, Any] | None:
    """The escalated subtask and its phase: the top level's, else the first `escalations` row with a subtask."""
    subtask = payload.get("subtask")
    if subtask and payload.get("failed_phase"):
        return subtask, payload["failed_phase"]
    for row in payload.get("escalations") or []:
        if _field(row, "subtask"):
            return _field(row, "subtask"), _field(row, "failed_phase")
    return None


def _next_command(outcome: str, *, integrate_failed: bool, run_id: str, milestone_id: str, integrated: Any) -> str | None:
    """What a person runs next: relaunch the milestone, resume the run, merge the integrated branch, or nothing."""
    if outcome == CANCELED or integrate_failed:
        return f"unlit run --milestone {milestone_id}"
    if outcome in ("escalated", "paused"):
        return f"unlit resume {run_id}"
    if outcome == "done" and integrated:
        return f"git merge {integrated}"
    return None


def compose_run_end(
    *,
    run_id: str,
    milestone_id: str,
    token: str,
    payload: Mapping[str, Any],
) -> Comment:
    """The milestone card's run-end comment, read from the milestone run's outcome `payload`.

    The outcome is `canceled` when `canceled` or `cancelled` holds a truthy value, else the first truthy of
    `escalated`, `paused`, `done`, else `ended`. An `escalated` payload with a `phase` key and no `failed_phase` key is
    an integrate failure. Lines: the done count (`of <total>` when `total` is an `int`), the escalated card, the
    parked cards, the integrated branch, the integrate failure, and the next command. A payload of any shape composes;
    an unreadable value reads as absent. The key is scoped to the lease `token`.
    """
    if any(payload.get(name) for name in CANCELED_STATUSES):
        outcome = CANCELED
    else:
        outcome = next((name for name in _RUN_OUTCOMES if payload.get(name)), "ended")
    integrate_failed = outcome == "escalated" and "phase" in payload and "failed_phase" not in payload
    completed = payload.get("completed") or []
    total = payload.get("total")
    lines = [f"done: {len(completed)} of {total}" if isinstance(total, int) else f"done: {len(completed)}"]
    escalation = _escalation(payload)
    if escalation is not None:
        card, phase = escalation
        lines.append(f"escalated: {_ref(card)} at {phase}")
    parked = [_field(row, "subtask") or _field(row, "story") for row in payload.get("stopped") or []]
    parked = [card for card in parked if card]
    if parked:
        lines.append("parked: " + ", ".join(_ref(card) for card in parked))
    integrated = _field(payload.get("integrated"), "branch")
    if integrated:
        lines.append(f"integrated: {integrated}")
    if integrate_failed:
        story = payload.get("story")
        where = f"{payload['phase']} on {_ref(story)}" if story else str(payload["phase"])
        detail = payload.get("detail")
        line = f"integrate failed at {where}"
        lines.append(f"{line}: {_unlink(str(detail))}" if detail else line)
    following = _next_command(
        outcome, integrate_failed=integrate_failed, run_id=run_id, milestone_id=milestone_id, integrated=integrated
    )
    if following:
        lines.append(f"next: {_cmd(following)}")
    comment_key = key(run_id, milestone_id, f"run-end:{token}")
    body = _render(
        f"unlit · {outcome} · run {run_id}", lines, f"unlit-key: {comment_key}", see=f"unlit status {run_id}"
    )
    return Comment(card_id=milestone_id, key=comment_key, body=body)
```

- [ ] **Step 4: Run the tests and the guards**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_comments.py && uv run ruff check && uv run xarch check --strict`
Expected: `91 passed`; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Check the logic file against the spec once, whole**

Read `unlit/modules/runs/application/logic/comments.py` top to bottom and confirm: no `am ·`, `am-key`, `am resume`, `am logs`, `am status` or `am run` text is
left (`grep -nE "\bam\b|am-key" unlit/modules/runs/application/logic/comments.py` prints nothing); every public name (`CAP`, `ELLIPSIS`, `key`, `agent_reason`,
`compose_escalated`, `compose_done`, `compose_canceled`, `compose_base_failed`, `compose_run_end`) has a docstring
stating its contract; there is no `#` comment.


- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/comments.py tests/modules/runs/application/logic/test_comments.py
git commit -m "feat(runs): compose_run_end, the milestone's run-end comment"
```

---

### Task 7: The test map

**Files:**
- Create: `docs/project/engine-test-map/test_comments.md`
- Modify: `docs/project/engine-test-map/README.md` (the table under `## Milestone 5: the files mapped`)

**Interfaces:**
- Consumes: every test name of Tasks 1-6 (the meta-test `tests/architecture/test_map_rows_name_real_tests.py` checks each
  non-`left` row names a test that exists; `tests/architecture/test_findings_name_their_closing.py` checks each Findings
  entry ends with its closing).
- Produces: the map of `am`'s `tests/test_comments.py`: 61 rows, 45 mapped (23 `moved`, 9 `reshaped`, 13 `carried`),
  16 `left` for card 03.5.2.2, 5 added.

- [ ] **Step 1: Write the map**

Create `docs/project/engine-test-map/test_comments.md`:

```markdown
# Test map: `am` `tests/test_comments.py`

Source: `am` at `74cc2a0`, `tests/test_comments.py`, which tests `src/agent_manager/comments.py`. Card `96279f00` maps
the composers (l. 1-367); card 03.5.2.2 maps the outbox (`enqueue`, `flush`).

Abbreviations: `C` is `tests/modules/runs/application/logic/test_comments.py`, `D` is
`tests/modules/runs/domain/test_comment.py`.

## Findings

1. `compose_done` takes the walk's `results` mapping and not `SubtaskSummary`: `runs`' logic may import nothing of
   `workflow`. The caller passes `summary.results`; that it does is proved where `compose_done` is first called (the
   card run, story S6). Milestone 5 (story S6).
2. Queuing and posting (`enqueue`, `flush`), the post's author `unlit`, and recognising an already-posted comment by its
   last `unlit-key:` line are not proved here. Milestone 5 (card 03.5.2.2).
3. The rename to `unlit` (`unlit · …`, `unlit-key:`, `unlit resume|logs|status|run`) is the design's (P3 §5), and
   `as_unlit` (`tests/scenario/masking.py`) rewrites `am-key:` and the word `am` in the recordings, so the replay needs
   no deviation for it. None, by design.

## Where each name went

- `Comment` → `unlit/modules/runs/domain/comment.py`.
- `CAP`, `ELLIPSIS`, `key`, `agent_reason`, `compose_escalated`, `compose_done`, `compose_canceled`,
  `compose_base_failed`, `compose_run_end` and their private helpers (`_REASON_FIELDS`, `_field`, `_unlink`, `_cmd`,
  `_render`, `_RUN_OUTCOMES`, `_ref`, `_escalation`, `_next_command`) →
  `unlit/modules/runs/application/logic/comments.py`.
- `models.CANCELED`, `models.CANCELED_STATUSES` → `unlit/kernel/logic/canceled.py` (already there).
- `enqueue`, `_post_one`, `_warning`, `flush` → card 03.5.2.2.

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_cap_is_1500:55` | moved | `C::test_cap_is_1500` | also asserts `ELLIPSIS` is the one character `…` |
| `test_comment_is_frozen:59` | carried | `D::test_comment_is_frozen` | |
| `test_key_joins_run_card_and_event:65` | carried | `C::test_key_joins_run_card_and_event` | |
| `test_agent_reason_reads_the_critic_reason_for_both_validate_phases:70` | reshaped | `C::test_agent_reason_reads_the_critic_reason_for_both_validate_phases` | `CriticResult` is a dict |
| `test_agent_reason_reads_blocked_reason_for_implement:76` | reshaped | `C::test_agent_reason_reads_blocked_reason_for_implement` | `ImplementResult` is a dict |
| `test_agent_reason_joins_unresolved_blockers_for_review:81` | reshaped | `C::test_agent_reason_joins_unresolved_blockers_for_review` | `ReviewResult` is a dict |
| `test_agent_reason_reads_plain_mappings_too:86` | carried | `C::test_agent_reason_reads_plain_mappings_too` | |
| `test_agent_reason_is_none_without_a_failure_field:104` | reshaped | `C::test_agent_reason_is_none_without_a_failure_field` | the seven cases, results as dicts |
| `test_escalated_with_a_reason_golden_body:119` | moved | `C::test_escalated_with_a_reason_golden_body` | |
| `test_escalated_without_a_reason_has_no_quoted_text:136` | moved | `C::test_escalated_without_a_reason_has_no_quoted_text` | |
| `test_escalated_without_a_detail_omits_the_detail_line:151` | carried | `C::test_escalated_without_a_detail_omits_the_detail_line` | |
| `test_escalated_keys_are_lease_token_scoped:157` | moved | `C::test_escalated_keys_are_lease_token_scoped` | |
| `test_a_10000_char_reason_is_cut_first_and_the_key_line_survives:166` | moved | `C::test_a_10000_char_reason_is_cut_first_and_the_key_line_survives` | |
| `test_agent_card_refs_are_broken_so_they_create_no_backlink:183` | carried | `C::test_agent_card_refs_are_broken_so_they_create_no_backlink` | |
| `test_runs_of_three_brackets_are_fully_broken:189` | carried | `C::test_runs_of_three_brackets_are_fully_broken` | |
| `test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut:195` | moved | `C::test_an_over_cap_reason_of_only_brackets_stays_escaped_after_the_cut` | |
| `test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands:202` | moved | `C::test_an_over_cap_detail_with_no_reason_is_cut_and_keeps_the_commands` | |
| `test_done_fresh_golden_body:242` | reshaped | `C::test_done_fresh_golden_body` | `results` dict for `SubtaskSummary` |
| `test_done_resumed_golden_body:261` | reshaped | `C::test_done_resumed_golden_body` | `results` dict for `SubtaskSummary` |
| `test_done_carries_no_agent_text:280` | reshaped | `C::test_done_carries_no_agent_text` | `report`, `fix_summary`, `tail` in the input dicts |
| `test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash:286` | reshaped | `C::test_done_after_a_skipped_planning_reads_the_found_plan_and_docs_commit_hash` | `results` dict for `SubtaskSummary` |
| `test_canceled_golden_body:309` | moved | `C::test_canceled_golden_body` | |
| `test_cancel_comment_header_is_canceled:330` | moved | `C::test_cancel_comment_header_is_canceled` | |
| `test_cancel_comment_key_keeps_legacy_spelling:341` | moved | `C::test_cancel_comment_key_keeps_legacy_spelling` | |
| `test_compose_cancelled_is_gone:353` | carried | `C::test_compose_cancelled_is_gone` | |
| `test_base_failed_golden_body_goes_on_the_story:357` | moved | `C::test_base_failed_golden_body_goes_on_the_story` | |
| `test_run_end_golden_bodies:467` | moved | `C::test_run_end_golden_bodies` | four cases |
| `test_run_end_reports_an_integrate_failure:474` | moved | `C::test_run_end_reports_an_integrate_failure` | |
| `test_run_end_names_the_story_an_integrate_conflict_stopped_at:497` | carried | `C::test_run_end_names_the_story_an_integrate_conflict_stopped_at` | |
| `test_run_end_of_a_cancel_that_escalated_names_the_escalated_card:512` | moved | `C::test_run_end_of_a_cancel_that_escalated_names_the_escalated_card` | |
| `test_run_end_comment_reads_either_cancel_key:597` | moved | `C::test_run_end_comment_reads_either_cancel_key` | 2 × 3 cases |
| `test_run_end_comment_reads_a_cancel_when_the_other_key_is_false:607` | moved | `C::test_run_end_comment_reads_a_cancel_when_the_other_key_is_false` | |
| `test_run_end_comment_ignores_a_false_cancel_key:620` | moved | `C::test_run_end_comment_ignores_a_false_cancel_key` | |
| `test_run_end_of_a_cancel_with_an_integrated_branch_relaunches:633` | moved | `C::test_run_end_of_a_cancel_with_an_integrated_branch_relaunches` | |
| `test_run_end_reads_a_truthy_non_bool_cancel_flag_as_canceled:656` | moved | `C::test_run_end_reads_a_truthy_non_bool_cancel_flag_as_canceled` | |
| `test_run_end_without_a_total_reports_the_count_alone:668` | carried | `C::test_run_end_without_a_total_reports_the_count_alone` | |
| `test_run_end_keys_are_lease_token_scoped:673` | carried | `C::test_run_end_keys_are_lease_token_scoped` | |
| `test_run_end_escapes_brackets_in_an_integrate_detail:680` | carried | `C::test_run_end_escapes_brackets_in_an_integrate_detail` | |
| `test_run_end_of_an_unknown_payload_does_not_raise:687` | moved | `C::test_run_end_of_an_unknown_payload_does_not_raise` | |
| `test_agent_reason_skips_empty_review_blockers:692` | carried | `C::test_agent_reason_skips_empty_review_blockers` | |
| `test_escalated_detail_brackets_are_broken:697` | carried | `C::test_escalated_detail_brackets_are_broken` | |
| `test_an_over_cap_detail_drops_the_reason_and_still_fits:703` | moved | `C::test_an_over_cap_detail_drops_the_reason_and_still_fits` | |
| `test_done_lists_only_the_verify_commands_that_passed:716` | reshaped | `C::test_done_lists_only_the_verify_commands_that_passed` | a new `results` dict, nothing mutated |
| `test_canceled_without_a_phase_omits_the_stopped_before_line:731` | moved | `C::test_canceled_without_a_phase_omits_the_stopped_before_line` | |
| `test_base_failed_detail_brackets_are_broken_and_an_over_cap_detail_is_cut:749` | moved | `C::test_base_failed_detail_brackets_are_broken_and_an_over_cap_detail_is_cut` | |
| `test_enqueue_queues_one_pending_row_per_key:821` | left | — | card 03.5.2.2 |
| `test_a_legacy_queued_cancel_comment_is_not_queued_again:852` | left | — | card 03.5.2.2 |
| `test_enqueue_on_a_taken_over_store_raises_and_writes_no_row:870` | left | — | card 03.5.2.2 |
| `test_flush_posts_pending_rows_oldest_first_as_am:964` | left | — | card 03.5.2.2 |
| `test_flush_calls_the_board_only_under_its_write_lock_once_per_row:989` | left | — | card 03.5.2.2 |
| `test_flush_filters_by_run_and_cards:1007` | left | — | card 03.5.2.2 |
| `test_flush_with_nothing_pending_never_touches_the_board:1028` | left | — | card 03.5.2.2 |
| `test_a_crash_between_post_and_mark_never_double_posts:1037` | left | — | card 03.5.2.2 |
| `test_flush_recognises_a_posted_body_with_trailing_whitespace:1060` | left | — | card 03.5.2.2 |
| `test_flush_recognises_a_legacy_cancel_comment_already_on_the_board:1075` | left | — | card 03.5.2.2 |
| `test_flush_ignores_comments_whose_last_line_is_another_key:1097` | left | — | card 03.5.2.2 |
| `test_board_down_leaves_rows_pending_with_warnings_then_posts_them_later:1117` | left | — | card 03.5.2.2 |
| `test_a_board_lock_timeout_is_a_counted_board_failure:1141` | left | — | card 03.5.2.2 |
| `test_three_failures_abandon_a_row_with_one_warning:1156` | left | — | card 03.5.2.2 |
| `test_one_failing_card_does_not_block_the_others:1182` | left | — | card 03.5.2.2 |
| `test_a_lost_lease_while_marking_propagates_and_counts_no_failure:1198` | left | — | card 03.5.2.2 |

## Added

- `C::test_agent_reason_and_done_read_attributes_as_well_as_keys`: a frozen dataclass as the `implement`, `review` and
  `spec` results: `agent_reason` and `compose_done` read attributes as they read keys.
- `C::test_every_comment_speaks_as_unlit`: every composer's first line starts `unlit · `, its last `unlit-key: `, and no
  line holds the word `am` or `am-key`.
- `C::test_a_bodys_last_line_is_its_key`: every composer's last line, over-cap bodies too, is `unlit-key: <key>`.
- `C::test_an_escalation_row_without_a_subtask_is_skipped`: the first `escalations` row with a subtask is the one named.
- `C::test_a_payload_with_garbage_rows_still_composes`: `stopped` rows and `integrated` given as strings compose with no
  `parked:` or `integrated:` line.
```

- [ ] **Step 2: Add the README row**

In `docs/project/engine-test-map/README.md`, under `## Milestone 5: the files mapped`, after the row that starts
`| [test_cli.md](test_cli.md) | \`tests/test_cli.py\`, its milestone-5 rows |`, add:

```markdown
| [test_comments.md](test_comments.md) | `tests/test_comments.py` | `96279f00` | 61 | 45 | 16 | 5 |
```

`docs/project/engine-deviations.md` is not touched (spec §6): no `am` defect is fixed here.

- [ ] **Step 3: Run the meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: PASS. A failure names the map line and the test it cannot find: fix the map's name, not the test.

- [ ] **Step 4: Run every gate**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (about 10 690 tests); `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_comments.md docs/project/engine-test-map/README.md
git commit -m "docs(test-map): map am's test_comments.py, the composers moved and the outbox left"
```

---

## Self-review against the spec

- §1 goal and the two changes (the `unlit` wording; `compose_done` takes `results`): Tasks 3-6 (every golden body says
  `unlit`), Task 4 (`results: Mapping[str, Any]`), pinned across composers by `test_every_comment_speaks_as_unlit`.
- §2 constraints: no port, no service, no `contract/` name; logic imports only `runs`' `domain/` and `kernel/logic/`;
  no `#` comments; contract docstrings. §3 placement: checked with `xarch where` (Task 1 Step 1, Task 2 Step 1).
- §4.1 `Comment`: Task 1. §4.2 `CAP`, `ELLIPSIS`, `key`: Task 2. §4.3 frame, escaping, cap: Task 3 (`_render`,
  `_unlink`), exercised again by Tasks 5 and 6. §4.4 `agent_reason`: Task 2 (dicts) and Task 4 (attributes). §4.5:
  Task 3. §4.6: Task 4. §4.7, §4.8: Task 5. §4.9, §4.10: Task 6.
- §5: every test the spec names exists under its name; the five added tests are in Tasks 4 and 6;
  `test_done_lists_only_the_verify_commands_that_passed` builds a new dict. The Review Focus rows are rows of an added
  test, so the `Added` count stays 5.
- §6 docs: Task 7, with the counts 61 / 45 / 16 / 5 and the three Findings, each ending with its closing.
- §7 out of scope: no `enqueue`, `flush`, outbox port or `RunsBoard`; nothing in `workflow`, `board`, `runstore`,
  `kernel`.
- §8 risks: `no-twins` checked after Task 1; `ELLIPSIS` asserted directly in `test_cap_is_1500` (the map notes it);
  no callbacks; `…` is one character.
- Names across tasks: `escalated`, `done`, `done_results`, `canceled`, `base_failed`, `run_end`, `a_review`,
  `an_implement`, `AResult`, `EVERY_COMPOSER` in the test file; `_field`, `_unlink`, `_cmd`, `_render` in the logic file;
  each is defined in the task its Interfaces block names, before a later task uses it.
- The code of Tasks 1-7, assembled, was run once while planning: 91 tests in the two new files pass, and
  `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.

<!-- task-pipeline: validated -->
