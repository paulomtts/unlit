#!/usr/bin/env bash
# Creates the milestone "M05.2 card rules" on unlit's board: 3 stories, 5 subtask cards.
# Spec: docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md (section 7 is this cut).
# Plan: docs/superpowers/plans/2026-12-08-phase-05-card-rules.md
#
# Run it once, from the repository's root, where `unlit init` (or `unlit import`) registered the project.
# UNLIT names the command to call (default `unlit`), for example UNLIT="uv run unlit".
# It prints the milestone's id on its last line. It refuses to run when a root card titled "M05.2 ..." exists.
# Then: unlit run --milestone <id> --branch-prefix m052 --dry-run --pretty
set -euo pipefail

UNLIT=${UNLIT:-unlit}
SPEC=docs/superpowers/specs/2026-12-08-phase-05-card-rules-design.md
PLAN=docs/superpowers/plans/2026-12-08-phase-05-card-rules.md

id_of() { python3 -c 'import json, sys; print(json.load(sys.stdin)["data"]["id"])'; }
add() { $UNLIT add "$@" | id_of; }
block() { $UNLIT block "$1" --by "$2" >/dev/null; }

if $UNLIT tree | python3 -c '
import json, sys
roots = json.load(sys.stdin)["data"]
sys.exit(0 if any(root["title"].startswith("M05.2") for root in roots) else 1)'; then
  echo "a root card titled M05.2 ... already exists; nothing was created" >&2
  exit 1
fi

RULES=$(cat <<EOF
Spec: \`$SPEC\` (read it first; its sections 3 to 6 and 9 bind every card). Plan: \`$PLAN\` (this card's part lists its files and names its tests).

Rules for every card of this milestone:
- Read \`CLAUDE.md\` and \`AGENTS.md\` of this repository first, then the spec above. The spec decides every case and pins every text; where this card and the spec disagree, the spec wins, and you say so. Where the spec and the code disagree about what exists today, the code wins, and you say so.
- The module is \`runs\` (\`unlit/modules/runs/\`, tests under \`tests/modules/runs/\`; fakes in \`tests/fakes/\`). Already there, to reuse and not redo or edit: \`assert_card_shape\`, \`misplaced_cards\`, \`unchained_subtasks\`, \`flatten_milestone\`, \`assert_no_blocker_cycles\`, \`find_milestone\`, \`board_levels\`, \`milestone_is_open\` (all in \`application/logic/\`), \`CardShapeError\` (\`domain/errors.py\`), and \`CardNode\` (\`domain/published.py\`). No text those functions give changes.
- Placement follows the profile. Run \`uv run xarch where <path>\` before creating any file, source or test. A pure rule with no I/O goes to \`application/logic/\` and is unit-tested in the folder that mirrors it; a sequence that reads the board or the store is a service, tested through fakes.
- The test of a refusal or an answer is written before its code, fails for the right reason, then passes. Tests follow \`docs/project/testing.md\`: each in the tier its folder gives it and in that tier's shape; no test reaches a private name; nothing is skipped or marked as expected to fail; no test asserts on the wall clock.
- Frozen contracts: the envelope \`{"ok": true, "data"}\` / \`{"ok": false, "error": {"type", "message"}}\`, the exit codes 0, 1 and 3, the event line and its ten kinds. This milestone adds one command (\`unlit check\`) with its command object and two result variants, and one more use of \`CardShapeError\`. It adds no error type, no exit code, no event, no flag of \`run\`, and changes no existing help text other than the root help's command list.
- The recordings under \`tests/scenario/recordings/\` are never edited, and nothing else under \`tests/scenario/\` is modified or deleted, except by card 05.2.2.3, which edits only the one file its body names.
- An existing test that turns red is read before it is touched. The spec (section 3.4) names the two tests this milestone turns; any other red test means something is wrong: stop and say so. Never weaken or delete an assertion. Say which tests you changed and why.
- No \`#\` comments in \`unlit/\` or \`tests/\`; docstrings state the contract only (what a caller can rely on), not history or implementation. Never loosen the profile, a guard, a gate or an existing test. If a rule or a guard blocks the work, stop and say so; do not work around it.
- A card is finished by code, tests and docs in its own worktree. It starts no run, calls no board or engine command on the real board, installs nothing, and touches nothing outside its worktree.
- Out of scope for the whole milestone (spec, sections 2 and 9): a blocker outside a subtask's story refused for itself, short-id uniqueness, any rule that needs judgement, a check at \`add\` or \`block\` time, a resumed card run judged, a \`--story\` or \`--card\` form of \`check\`, \`unlit prompt\` and the usage guide, the \`setup-milestone\` skill (another repository), \`docs/roadmap.html\`.
- Gates: \`uv run pytest -q\`, \`uv run ruff check\`, \`uv run xarch check --strict\`. Every card leaves all three green on its own.
EOF
)

milestone=$(add --title "M05.2 card rules" --description "\`unlit run --card\` refuses a card that is not a subtask, and \`unlit check\` says whether a board has the shape a run accepts without planning a run (the rest of roadmap item 5.1; item 5.2's skill change follows in another repository).
Spec: $SPEC
Plan: $PLAN")

s1=$(add --parent "$milestone" --title "S1 The card run's refusal" --description "A card run refuses a story and a card below a subtask before anything is claimed or written, and the deviation that is. It needs nothing from story S2.
Spec: $SPEC (section 3)")

s2=$(add --parent "$milestone" --title "S2 The check command" --description "\`unlit check [MILESTONE]\`: the service that judges a board's shape, its use case, and the command. It needs nothing from story S1.
Spec: $SPEC (section 4)")

s3=$(add --parent "$milestone" --title "S3 The docs" --description "The README says what a card run refuses and how to check a board. It needs the code of S1 and of S2.
Spec: $SPEC (section 7)")

c11=$(add --parent "$s1" --title "05.2.1.1 runs: a card run refuses a card that is not a subtask" --description "Subtask of story S1 ($s1).

In \`CardPreflightService.preflight\` (\`unlit/modules/runs/application/services/card_preflight_service.py\`), refuse a card that is not a subtask with \`CardShapeError\` (spec, section 3: read it whole before you start). After the parent is read:
- the parent has no parent: the card is a story. Refuse with the story text of section 3.2, without reading a third card;
- otherwise read the parent's parent with \`show\` (a card the board does not show is the board's \`BoardError\`); when it has a parent, refuse with the below-a-subtask text of section 3.2, naming the card's own parent;
- otherwise go on exactly as today. Both refusals come before the claim check, leave nothing written and the clock unread (the order is section 3.3).
No status is read and the story's chain is not judged. Bring the method's docstring (its list of refusals, its board reads) and \`CardShapeError\`'s docstring up to date. Nothing changes under \`runs/contract/\`, in the controller or in \`unlit/cli/\`: a \`ValueError\` already becomes \`RunRefused\` with its class name as the type.

Tests first (the plan names each):
- \`tests/modules/runs/application/services/test_card_preflight_service.py\`: the story refusal with its whole text, board calls \`[\"show\", \"show\"]\`; the below-a-subtask refusal one and two levels down, board calls three \`show\`; a parent's parent the board does not show is a \`BoardError\`; a live claim on the card loses to the refusal; nothing written and the clock unread in each. Two existing tests turn, as section 3.4 says: \`test_a_card_run_returns_the_run_it_would_record_and_writes_nothing\` pins two board reads that become three (change only that part of its assertion), and \`test_a_card_under_a_root_card_is_run_with_that_root_as_its_story\` pins the behaviour this card reverses (replace it with the story refusal's test);
- \`tests/modules/runs/application/test_run.py\`: rows \`a card run of a story\` and \`a card run of a card below a subtask\` of \`test_run\`, both also in \`test_a_refusal_is_the_same_with_or_without_detach\`;
- \`tests/modules/runs/application/services/test_detach_run_service.py\`: a row of \`test_a_card_preflight_refusal_opens_and_detaches_nothing\`;
- \`tests/acceptance/test_engine_commands.py\`: through the real wiring on a real board, \`run --card\` of a story prints the envelope with type \`CardShapeError\`, exits 3 and creates nothing.

Docs of this card:
- \`docs/project/engine-deviations.md\`: a new last section, \`## A card run refuses a card that is not a subtask\`, in that file's style (read three of its sections first, the one on a misshapen milestone among them): what the tool this engine was brought over from does, what \`unlit\` does, what it differs from (no recording: section 3.4), the tests that pin it, the commit, and that the replay expects nothing different;
- \`docs/project/engine-test-map/test_cli.md\`: the \`Added\` row of the replaced test names the new test and says what it pins.

The three gates do not collect \`tests/scenario/\`. Also run \`uv run pytest tests/scenario/test_replay_runs.py -q -k \"one_card_run or wiring_card_run or contract_status or contract_runs or multi_claimed_card_refused or board_claim_refused\"\` and leave it green; say in your report that you ran it and what it printed. If a replay differs because of this card, stop and say so: the spec expects none.

Not this card: \`unlit check\`, the README, a resumed card run.

$RULES")

c21=$(add --parent "$s2" --title "05.2.2.1 runs: the shape check service" --description "Subtask of story S2 ($s2).

Add \`ShapeCheckService(records: RunRecords, board: RunsBoard)\` in \`unlit/modules/runs/application/services/shape_check_service.py\`, with \`check(repo_dir: Path, milestone: str | None) -> dict[str, object]\` (spec, sections 4.2 to 4.4). It locates the repository (\`records.locate\`, as \`ResetService\` does), reads the board's \`roots\` once (each root carries its whole subtree), and judges:
- a named milestone (\`find_milestone\`), whatever its status;
- with no name, every open milestone in \`board_levels\`' order (a cycle among the milestones is its \`DependencyCycleError\`).
Each judged milestone, in this order: \`flatten_milestone\` (\`CensusOrderError\`), \`assert_no_blocker_cycles\` over its stories (\`DependencyCycleError\`), \`assert_card_shape\`. A cycle is raised at once. \`CardShapeError\`s are collected over every judged milestone and raised as one \`CardShapeError\`: one misshapen milestone gives exactly \`assert_card_shape\`'s text, several give each text in judged order joined by a newline. With no problem it answers \`{\"milestones\": [{\"milestone_id\", \"title\"}, ...]}\` in judged order, \`[]\` when no milestone is open. It raises; it builds no envelope. It reads no clock, no git and no run, takes no claim and no lease, and writes nothing. A pure piece that falls out goes to \`application/logic/\` with its own unit test. Nothing calls the service yet: card 05.2.2.2 does.

Tests first, in \`tests/modules/runs/application/services/test_shape_check_service.py\`, over \`FakeRunsBoard\` and \`FakeRunRecords\` (the plan names each): a well-shaped milestone passes and is named; a misshapen one is refused with the text \`assert_card_shape\` gives for the same tree; a named finished milestone is still judged; no name judges every open milestone in level order and skips one that is not open; a board with no open milestone passes with none; two misshapen milestones are in the one refusal; each kind of cycle is raised at once, whatever else is misshapen; a name that matches no milestone, or several, is \`MilestoneNotFoundError\`; a repository that cannot be located is refused before the board is read; a board that is down is its \`BoardError\`; a check reads the board once and writes nothing.

Not this card: the command object, the results, the controller, the command.

$RULES")

c22=$(add --parent "$s2" --title "05.2.2.2 runs: the check use case" --description "Subtask of story S2 ($s2).

Give \`ShapeCheckService\` (\`application/services/shape_check_service.py\`, from card 05.2.2.1: read it and its tests, change neither) its use case (spec, sections 4.3 and 4.4):
- \`unlit/modules/runs/contract/commands.py\`: \`CheckShape(repo_dir: Path, milestone: str | None = None)\`;
- \`unlit/modules/runs/contract/results.py\`: \`ShapeChecked(data)\`, \`CheckRefused(kind, message)\`, \`CheckResult\`; all exported from \`unlit/modules/runs/contract/__init__.py\`;
- \`unlit/modules/runs/application/controller.py\`: the service as the keyword argument \`check\`, and the method \`check(cmd: CheckShape) -> CheckResult\`. It answers \`ShapeChecked\` with the service's answer; \`RecordsRefusedError\` becomes \`CheckRefused(error.kind, error.message)\`, \`BoardError\` becomes \`CheckRefused(\"BoardError\", str(error))\`, a \`ValueError\` becomes \`CheckRefused(type(error).__name__, str(error))\`; anything else propagates. Its docstring states that contract, in the style of \`reset\`'s;
- \`unlit/bootstrap/app.py\` and \`tests/modules/runs/application/helpers.py\`: the service built and given to the controller, in this card, so the tree is green with it alone.
No command reaches it yet: card 05.2.2.3 does.

Tests first, in \`tests/modules/runs/application/test_check.py\`: one Given/When/Then table, one row with an \`id\` per variant and per refusal kind (\`checked\`, \`records-refused\`, \`board-failed\`, \`milestone-not-found\`, \`census-order\`, \`dependency-cycle\`, \`card-shape\`), and a test that an error that is no refusal propagates. Read \`tests/modules/runs/application/test_reset.py\` for the shape.

Not this card: the command, any help text, the README.

$RULES")

c23=$(add --parent "$s2" --title "05.2.2.3 cli: the check command" --description "Subtask of story S2 ($s2).

Add the command \`unlit check [MILESTONE] [--repo-dir PATH] [--pretty]\` in \`unlit/cli/commands/check.py\` (spec, sections 4.1 and 4.5; read \`unlit/cli/commands/reset.py\` for the shape). Its help line is \`Check that the board has the shape a run accepts, and plan nothing.\` It sends \`CheckShape(repo_dir, milestone)\` to \`RunsController.check\` (from card 05.2.2.2) and renders \`ShapeChecked\` with \`engine_show\` (exit 0) and \`CheckRefused\` with \`engine_fail\` (exit 3). Register it in \`unlit/bootstrap/app.py\` right after \`reset\`'s, and in the \`client\` fixture of \`tests/cli/conftest.py\`.

Tests first (the plan names each):
- \`tests/cli/commands/test_check.py\`: the command renders the controller's answer (passed, with a milestone, with \`--repo-dir\`, \`--pretty\`, refused, refused \`--pretty\`), and its help names its argument and options;
- \`tests/acceptance/test_check.py\`, a new file with its own fixtures (a repository, an app on a temporary data folder, a board; read \`tests/acceptance/test_engine_commands.py\` for the shape, and do not edit that file): \`check\` of a milestone whose story holds unchained subtasks prints the same envelope as that milestone's dry run, exits 3 and creates nothing; the same board chained passes; \`check\` with no name names every misshapen open milestone; \`check\` of a board with no open milestone passes;
- \`tests/acceptance/test_composition.py\`: a new test that the root help lists \`check\`; the existing tests stay as they are.

The root help changes, and the replay pins it. Edit only these:
- \`tests/scenario/replay_help.py\`: \`HELP_TEXTS[('--help',)]\` gains the \`check\` row after \`reset\`'s, exactly as \`unlit --help\` prints it under the drive's terminal pins (\`TERMINAL_PINS\` in \`tests/scenario/drive.py\`). No other key of that file and no other file under \`tests/scenario/\`;
- \`docs/project/engine-deviations.md\`: the section \`## Help and usage text is \`unlit\`'s own\` says the root help lists \`check\`, a command the tool this engine was brought over from does not have. That one section only.

The three gates do not collect \`tests/scenario/\`. Also run \`uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py tests/scenario/test_help_of_checked_only.py -q -k \"contract_am or help or expectation\"\` and leave it green; say in your report that you ran it and what it printed.

Not this card: the README, \`unlit prompt\`, \`run\`'s help.

$RULES")

c31=$(add --parent "$s3" --title "05.2.3.1 docs: the card run's refusal and the check command" --description "Subtask of story S3 ($s3).

Bring the part \`## Runs\` of \`README.md\` up to date with what stories S1 and S2 built:
- in \`### The shape a run accepts\`: the table \"Which runs check them\" says \`unlit run --card\` drives a subtask only and refuses a story or a card below a subtask, with the two texts; \`unlit resume\` of a card run stays not judged; every other sentence of the section that says a card run is not judged is put right;
- a new section \`### Checking a board\`: \`unlit check [MILESTONE]\`, what it judges (one milestone, or every open one; the cycles, then the two rules), what it does not (a branch prefix, a base branch, a claim, a milestone's blockers to stack on), one real example of a passing and of a refused envelope with their exit codes, that it writes nothing, and the fix commands already in \"Putting the board right\".

Write it from the code, not from the spec: read \`unlit/modules/runs/application/services/card_preflight_service.py\`, \`shape_check_service.py\`, \`unlit/modules/runs/application/controller.py\` (\`check\`), \`unlit/cli/commands/check.py\` and their tests, and take each example's text from a test that pins it. If the code and the spec differ, the README says what the code does and your report names the difference.

No code changes, no help text changes, no other doc. This card has no test of its own; the three gates stay green.

$RULES")

# Story S3 documents the code of both; S1 and S2 need nothing from each other.
block "$s3" "$s1"
block "$s3" "$s2"
# Every story's subtasks are one chain (S1 and S3 hold one subtask each).
block "$c22" "$c21"
block "$c23" "$c22"

echo "milestone  $milestone  M05.2 card rules" >&2
echo "  S1 $s1  [$c11]" >&2
echo "  S2 $s2  [$c21 <- $c22 <- $c23]" >&2
echo "  S3 $s3  [$c31]  blocked by S1, S2" >&2
echo "$milestone"
