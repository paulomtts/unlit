# M05.2 card rules: implementation plan

Spec: `docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md` (it decides every case and pins every text;
this plan orders the work). Cards: `docs/superpowers/plans/m052-cards.sh`. Branch prefix: `m052`.

## The cut

```
M05.2 card rules
  S1 The card run's refusal                           (no blocker)
    05.2.1.1 runs: a card run refuses a card that is not a subtask
  S2 The check command                                (no blocker)
    05.2.2.1 runs: the shape check service
    05.2.2.2 runs: the check use case                 (blocked by 05.2.2.1)
    05.2.2.3 cli: the check command                   (blocked by 05.2.2.2)
  S3 The docs                                         (blocked by S1 and S2)
    05.2.3.1 docs: the card run's refusal and the check command
```

Each card is one green branch: `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` pass with it
alone. S1 and S2 run as two lanes off the base branch; S3 starts from the merge of their tips.

Rules that bind every card (the script puts them in every body): read `CLAUDE.md`, `AGENTS.md` and the spec first; run
`uv run xarch where <path>` before making a file; a refusal's test before its code; no `#` comments in `unlit/` or
`tests/`; docstrings state the contract only; recordings never edited; nothing under `tests/scenario/` touched except
the one file card 05.2.2.3 names; an existing test that turns red is read before it is touched and its assertion is
never weakened; no run, board or engine command is started by a card.

## 05.2.1.1 runs: a card run refuses a card that is not a subtask

Spec, section 3.

Files:
- `unlit/modules/runs/application/services/card_preflight_service.py`: after the parent is read, the two refusals in
  the order of 3.3 (the story text without reading a third card; then the third `show`; then the below-a-subtask
  text); the docstring's list of refusals and its count of board reads brought up to date.
- `unlit/modules/runs/domain/errors.py`: `CardShapeError`'s docstring also names a card run's card that is not a
  subtask.
- `docs/project/engine-deviations.md`: the new last section, "A card run refuses a card that is not a subtask".
- `docs/project/engine-test-map/test_cli.md`: the `Added` row of the replaced test names the new one.

Tests, written first:
- `tests/modules/runs/application/services/test_card_preflight_service.py`
  - `test_a_story_is_refused_before_a_third_card_or_the_clock_is_read`: the text of 3.2 whole; board calls
    `["show", "show"]`; nothing written. It replaces `test_a_card_under_a_root_card_is_run_with_that_root_as_its_story`.
  - `test_a_card_below_a_subtask_is_refused_leaving_nothing_written`: one level below and two levels below, the text
    naming the card's own parent; board calls `["show", "show", "show"]`.
  - `test_a_parents_parent_the_board_does_not_show_is_a_board_error`: a row of, or beside,
    `test_a_board_refusal_leaves_nothing_behind`.
  - `test_a_misplaced_card_is_refused_before_a_claim_is_asked`: a live claim on the card loses to the refusal.
  - `test_a_card_run_returns_the_run_it_would_record_and_writes_nothing`: only its pinned board calls and call
    directories grow to three.
- `tests/modules/runs/application/test_run.py`: rows `a card run of a story` and `a card run of a card below a subtask`
  of `test_run` (`RunRefused`, kind `CardShapeError`, nothing recorded, nothing launched), both ids added to the list
  of `test_a_refusal_is_the_same_with_or_without_detach`.
- `tests/modules/runs/application/services/test_detach_run_service.py`: a row `a story` of
  `test_a_card_preflight_refusal_opens_and_detaches_nothing`.
- `tests/acceptance/test_engine_commands.py`: `test_a_card_run_of_a_story_is_refused_and_creates_nothing`, through the
  real wiring on a real board.

Also run, outside the three gates (the report says what it printed):
`uv run pytest tests/scenario/test_replay_runs.py -q -k "one_card_run or wiring_card_run or contract_status or contract_runs or multi_claimed_card_refused or board_claim_refused"`.
If a replay differs because of this card, stop and say so: the spec expects none (its section 3.4 counts every
recorded `--card` command).

## 05.2.2.1 runs: the shape check service

Spec, sections 4.2 to 4.4.

Files:
- `unlit/modules/runs/application/services/shape_check_service.py`: `ShapeCheckService(records, board)` with
  `check(repo_dir, milestone) -> dict[str, object]`. Locate, read `roots` once, pick the judged milestones, judge each
  (`flatten_milestone`, `assert_no_blocker_cycles`, `assert_card_shape`, all reused unchanged), collect the shape
  refusals, answer `{"milestones": [...]}` or raise. A pure piece that falls out goes to `application/logic/` with its
  own unit test.

Tests, written first, in `tests/modules/runs/application/services/test_shape_check_service.py`, over `FakeRunsBoard`
and `FakeRunRecords`:
- `test_a_well_shaped_milestone_passes_and_is_named`
- `test_a_misshapen_milestone_is_refused_with_the_runs_own_text`
- `test_a_named_finished_milestone_is_still_judged`
- `test_no_name_judges_every_open_milestone_in_level_order`
- `test_no_name_skips_a_milestone_that_is_not_open`
- `test_a_board_with_no_open_milestone_passes_with_none`
- `test_every_misshapen_milestone_is_in_the_one_refusal`
- `test_a_cycle_is_raised_at_once_whatever_else_is_misshapen` (rows: stories' order, stories' blockers, a story's
  subtasks, the milestones)
- `test_a_name_that_matches_no_milestone_or_several_is_refused`
- `test_a_repository_that_cannot_be_located_is_refused_before_the_board_is_read`
- `test_a_board_that_is_down_is_its_own_refusal`
- `test_a_check_reads_the_board_once_and_writes_nothing`

## 05.2.2.2 runs: the check use case

Spec, sections 4.3 and 4.4.

Files:
- `unlit/modules/runs/contract/commands.py`: `CheckShape`.
- `unlit/modules/runs/contract/results.py`: `ShapeChecked`, `CheckRefused`, `CheckResult`; exported from
  `unlit/modules/runs/contract/__init__.py`.
- `unlit/modules/runs/application/controller.py`: the keyword `check` and the method `check`.
- `unlit/bootstrap/app.py`: the service built and given to the controller.
- `tests/modules/runs/application/helpers.py`: the one controller helper gives the service.

Tests, written first, in `tests/modules/runs/application/test_check.py`: one Given/When/Then table, a row with an `id`
per variant and per refusal kind (`checked`, `records-refused`, `board-failed`, `milestone-not-found`, `census-order`,
`dependency-cycle`, `card-shape`), and `test_an_error_that_is_no_refusal_propagates`.

## 05.2.2.3 cli: the check command

Spec, sections 4.1 and 4.5.

Files:
- `unlit/cli/commands/check.py`: the command and its `register`.
- `unlit/bootstrap/app.py`: `check_commands.register(cli)` right after `reset`'s.
- `tests/cli/conftest.py`: the `client` fixture registers the command, as it registers `reset`.
- `tests/scenario/replay_help.py`: `HELP_TEXTS[('--help',)]` gains the `check` row, as `unlit --help` prints it under
  the drive's terminal pins. No other key, no other file under `tests/scenario/`.
- `docs/project/engine-deviations.md`: the section "Help and usage text is `unlit`'s own" says the root help lists
  `check`, a command `am` does not have.

Tests, written first:
- `tests/cli/commands/test_check.py`: `test_check_renders_the_controllers_answer` (rows: passed, with a milestone, with
  `--repo-dir`, `--pretty`, refused, refused `--pretty`), `test_check_help_names_its_argument_and_options`.
- `tests/acceptance/test_check.py`, a new file with its own fixtures (a repository, an app on a temporary data folder,
  a board), so that it shares no line with story S1's lane:
  `test_a_check_of_an_unchained_milestone_prints_the_dry_runs_refusal_and_creates_nothing`,
  `test_a_check_of_a_chained_milestone_passes`, `test_a_check_with_no_name_names_every_misshapen_open_milestone`,
  `test_a_check_of_a_board_with_no_open_milestone_passes`.
- `tests/acceptance/test_composition.py`: a new test, `test_the_root_help_lists_check`; the existing test of the
  engine commands is left as it is.

Also run, outside the three gates:
`uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py tests/scenario/test_help_of_checked_only.py -q -k "contract_am or help or expectation"`.

## 05.2.3.1 docs: the card run's refusal and the check command

Spec, section 7 (last bullet). Starts from the merge of S1 and S2.

Files:
- `README.md`, part `## Runs`: in `### The shape a run accepts`, the row of the table for `unlit run --card` says what
  it now refuses, with the two texts; a new section `### Checking a board` for `unlit check` (what it judges, what it
  does not, one real example of a passing and of a refused envelope, and the fix commands).

Written from the code and its tests, not from the spec. No other code change.

## After the milestone (not cards)

- The audit on the integrate branch, as `CLAUDE.md` says.
- Item 5.2 in the `leave-me-alone` repository (spec, section 8).
- `docs/roadmap.html`: items 5.1 and 5.2.
