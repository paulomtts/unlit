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
