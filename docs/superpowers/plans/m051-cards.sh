#!/usr/bin/env bash
# Creates the milestone "M05.1 card-shape rules" on unlit's board: 3 stories, 6 subtask cards.
# Spec: docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md (section 8 is this cut).
#
# Run it once, from the repository's root, where `unlit init` (or `unlit import`) registered the project.
# UNLIT names the command to call (default `unlit`), for example UNLIT="uv run unlit".
# It prints the milestone's id on its last line. It refuses to run when a root card titled "M05.1 ..." exists.
set -euo pipefail

UNLIT=${UNLIT:-unlit}
SPEC=docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md

id_of() { python3 -c 'import json, sys; print(json.load(sys.stdin)["data"]["id"])'; }
add() { $UNLIT add "$@" | id_of; }
block() { $UNLIT block "$1" --by "$2" >/dev/null; }

if $UNLIT tree | python3 -c '
import json, sys
roots = json.load(sys.stdin)["data"]
sys.exit(0 if any(root["title"].startswith("M05.1") for root in roots) else 1)'; then
  echo "a root card titled M05.1 ... already exists; nothing was created" >&2
  exit 1
fi

RULES=$(cat <<EOF
Spec: \`$SPEC\` (read it first; its sections 3 to 7 and 9 bind every card).

Rules for every card of this milestone:
- Read \`CLAUDE.md\` and \`AGENTS.md\` of this repository first, then the spec above. The spec decides every case and pins every text; where this card and the spec disagree, the spec wins, and you say so.
- The module is \`runs\` (\`unlit/modules/runs/\`, tests under \`tests/modules/runs/\`; fakes in \`tests/fakes/\`). Already there, to reuse and not redo or edit: \`order_siblings\`, \`card_status\` (\`is_finished\`, \`is_out_of_play\`), \`story_doneness\`, \`flatten_milestone\`, and \`CardNode\` (\`runs/domain/published.py\`), the node of the board's tree every rule reads.
- Placement follows the profile. Run \`uv run xarch where <path>\` before creating any file, source or test. A pure rule with no I/O goes to \`application/logic/\` and is unit-tested in the folder that mirrors it; a sequence that reads the board or the store is a service, tested through fakes.
- The test of a rule or a refusal is written before its code, fails for the right reason, then passes. Tests follow \`docs/project/testing.md\`: each in the tier its folder gives it and in that tier's shape; no test reaches a private name; nothing is skipped or marked as expected to fail; no test asserts on the wall clock.
- Frozen contracts: the envelope \`{"ok": true, "data"}\` / \`{"ok": false, "error": {"type", "message"}}\`, the exit codes 0, 1 and 3, the event line and its ten kinds. This milestone adds one error type, \`CardShapeError\`, and nothing else a caller sees: no result variant, no exit code, no event, no flag, no help text.
- The recordings under \`tests/scenario/recordings/\` are never edited, and nothing else under \`tests/scenario/\` is modified or deleted, except by card 05.1.3.3, which edits only the files its body names.
- An existing test that turns red is read before it is touched: if it built a misshapen board on purpose to prove something else, give its board the shape the rules ask for and keep its assertion; never weaken or delete an assertion. Say which tests you changed and why.
- No \`#\` comments in \`unlit/\` or \`tests/\`; docstrings state the contract only (what a caller can rely on), not history or implementation. Never loosen the profile, a guard, a gate or an existing test. If a rule or a guard blocks the work, stop and say so; do not work around it.
- A card is finished by code, tests and docs in its own worktree. It starts no run, calls no board or engine command, installs nothing, and touches nothing outside its worktree.
- Out of scope for the whole milestone (spec, section 9): \`run --card\`, a blocker outside a subtask's story refused for itself, any rule that needs judgement, a check command, a check at \`add\` or \`block\` time.
- Gates: \`uv run pytest -q\`, \`uv run ruff check\`, \`uv run xarch check --strict\`. Every card leaves all three green on its own.
EOF
)

milestone=$(add --title "M05.1 card-shape rules" --description "A run refuses a milestone whose cards have the wrong shape (an unchained subtask; a story with no subtask or a card below a subtask) before anything starts, and \`--dry-run\` prints the same refusal.
Spec: $SPEC")

s1=$(add --parent "$milestone" --title "S1 The chain rule" --description "The pure rule that names every unchained subtask of a story. Nothing uses it until story S3.
Spec: $SPEC (section 3.1)")

s2=$(add --parent "$milestone" --title "S2 The depth rule" --description "The pure rule that names every card of a story at the wrong depth: a story with no subtask, a card below a subtask. Nothing uses it until story S3.
Spec: $SPEC (section 3.2)")

s3=$(add --parent "$milestone" --title "S3 The refusal" --description "The two rules joined into one check, the refusal it gives in the milestone, story and board preflight and in the dry runs, the deviation it is, the replay's expectation of it, and the docs. It needs the code of S1 and of S2.
Spec: $SPEC (sections 4 to 7)")

c11=$(add --parent "$s1" --title "05.1.1.1 runs: the chain rule" --description "Subtask of story S1 ($s1).

Add the pure function \`unchained_subtasks(story: CardNode) -> list[str]\` in \`unlit/modules/runs/application/logic/unchained_subtasks.py\`, with its unit tests in \`tests/modules/runs/application/logic/test_unchained_subtasks.py\`. It answers one story's problems under the chain rule (spec, section 3.1), each as the text that section pins, in the order that section gives; \`[]\` when there is none. Nothing calls it yet: card 05.1.3.1 does.

What to prove, one test row each (section 3.1 is the authority):
- a story that is out of play, finished, or has no open live subtask answers \`[]\`, however its subtasks are linked;
- two live subtasks with no edge between them: one problem, naming the later one (by \`order_siblings\`) and the one before it;
- four independent subtasks: three problems, in order;
- a chain answers \`[]\`; so does one subtask alone; so does a chain with an extra edge (the third blocked by the first and the second);
- a finished subtask takes part: a \`done\` first subtask the open second does not name is a problem;
- only a live sibling is a link: a subtask blocked only by a card outside the story, or by a canceled sibling, is unchained unless it is first;
- a chain whose middle card is canceled: the card after it is a problem until it names the card before the canceled one;
- a cycle among the subtasks raises \`CensusOrderError\`, as \`order_siblings\` raises it;
- the story given is not changed.

Not this card: the depth rule (a story with no subtask answers \`[]\` here), the error, any service.

$RULES")

c21=$(add --parent "$s2" --title "05.1.2.1 runs: the depth rule" --description "Subtask of story S2 ($s2).

Add the pure function \`misplaced_cards(story: CardNode) -> list[str]\` in \`unlit/modules/runs/application/logic/misplaced_cards.py\`, with its unit tests in \`tests/modules/runs/application/logic/test_misplaced_cards.py\`. It answers one story's problems under the depth rule (spec, section 3.2), each as the text that section pins: the story's own first, then the deep cards in tree order; \`[]\` when there is none. Nothing calls it yet: card 05.1.3.1 does.

What to prove, one test row each (section 3.2 is the authority):
- an out-of-play story answers \`[]\`, whatever is under it;
- an open story with no child, or whose children are all out of play: \`story ... has no subtask\`;
- a finished story with no subtask answers \`[]\`;
- an open card under a live subtask: \`card ... sits under subtask ...\`, naming its own parent, whether the story and that subtask are open or finished;
- a finished card under a subtask is ignored, and an open card under that finished card is still a problem, naming its own parent;
- an out-of-play card under a subtask hides everything under it; so does an out-of-play subtask;
- two deep cards answer in tree order, after the story's own problem when it has one;
- a story with only well-placed subtasks answers \`[]\`, whatever their \`blocked_by\`;
- the story given is not changed.

Not this card: the chain rule, the error, any service.

$RULES")

c31=$(add --parent "$s3" --title "05.1.3.1 runs: the card-shape check" --description "Subtask of story S3 ($s3).

Add the error \`CardShapeError(ValueError)\` to \`unlit/modules/runs/domain/errors.py\` and the pure function \`assert_card_shape(milestone: CardNode, only: str | None = None) -> None\` in \`unlit/modules/runs/application/logic/assert_card_shape.py\` (spec, section 4). It judges the milestone's stories in the tree's order, only the story whose id is \`only\` when one is given, each with \`misplaced_cards\` and then \`unchained_subtasks\` (both already in \`application/logic/\`, from stories S1 and S2: read them and their tests, change neither), and raises \`CardShapeError\` with the one message section 4 pins when there is any problem. Nothing calls it yet: card 05.1.3.2 does.

Tests first, in \`tests/modules/runs/application/logic/test_assert_card_shape.py\` and \`tests/modules/runs/domain/test_errors.py\`:
- a well-shaped milestone, a milestone with no story, and a root with no children raise nothing;
- one problem and several: the whole message, with its count, the problems joined in story order, a story's depth problems before its chain problems;
- \`only\` judges that story alone: a misshapen sibling raises nothing; an \`only\` naming no story of the milestone raises nothing;
- an out-of-play story is skipped;
- a cycle among one story's subtasks still raises \`CensusOrderError\`;
- the milestone given is not changed.

Not this card: any service, any command.

$RULES")

c32=$(add --parent "$s3" --title "05.1.3.2 runs: the refusal in the preflights" --description "Subtask of story S3 ($s3).

Call \`assert_card_shape\` (\`application/logic/assert_card_shape.py\`, from card 05.1.3.1) in the three places section 4 of the spec names, each exactly after and before the refusals that section's table gives:
- \`MilestonePreflightService\` (a fresh and a resumed milestone run): every story of the milestone;
- \`StoryCensusService.story_census\` (a fresh and a resumed story run, and the story's dry run, which all go through it): the named story only;
- \`BoardPreflightService.read\` (a board run and its dry run): every open milestone in level order, the first misshapen one being the refusal.
\`DryRunService.milestone\` is the next card's: leave it as it is.

A \`ValueError\` already becomes \`RunRefused\` or \`ResumeRefused\` with its class name as the type, so nothing changes under \`runs/contract/\`, in the controller's code or in \`unlit/cli/\`. Bring each touched docstring's list of refusals up to date (the three services, and \`DryRunService.story\` and \`.board\`, whose refusals are these services').

Tests first:
- in \`tests/modules/runs/application/services/\` (\`test_milestone_preflight_service.py\`, \`test_story_census_service.py\`, \`test_story_preflight_service.py\`, \`test_board_preflight_service.py\`, \`test_dry_run_service.py\` for the story and the board preview): the refusal for each of the three shapes; its place (a cycle wins over it; it wins over a claim, and over an open blocker in a story run); a story run is not refused for a misshapen sibling; a board is refused for its first misshapen open milestone and not for a finished one; after it nothing is written, no clock is read, no git is asked;
- in \`tests/modules/runs/application/test_run.py\` and \`test_resume.py\`: one row per kind of run answering \`RunRefused\` / \`ResumeRefused\` with kind \`CardShapeError\`, with nothing recorded and nothing launched.

The deviation: add the section \`## A misshapen milestone is refused before anything starts\` at the end of \`docs/project/engine-deviations.md\`, in that file's style (read three of its sections first): what the tool this engine was brought over from does with each of the three shapes (spec, sections 2 and 6), what \`unlit\` does, what it differs from (after this card: no recording, since no recorded milestone, story or board run has such a board, and the one recorded dry run of one is the next card's), the tests that pin it, the commit, and a line saying the replay expects nothing different yet.

$RULES")

c33=$(add --parent "$s3" --title "05.1.3.3 runs: the refusal in the milestone dry run, and the replay" --description "Subtask of story S3 ($s3).

Call \`assert_card_shape\` in \`DryRunService.milestone\`, after the two cycle refusals and before the preview is returned (spec, section 4), and bring its docstring's list of refusals up to date. Then make the replay expect the one recorded answer this changes (spec, section 6: read it whole before you start).

Tests first:
- \`tests/modules/runs/application/services/test_dry_run_service.py\`: the milestone preview is refused for each of the three shapes, a cycle wins over the refusal, and nothing is read or written after it;
- \`tests/acceptance/test_engine_commands.py\`, through the real wiring on a real board: the dry run of a milestone whose story has four independent subtasks prints the envelope with type \`CardShapeError\`, exits 3 and creates nothing; the same board with the four chained previews one stack of four, each on the one before it.

The replay. The recording \`tests/scenario/recordings/contract_run.json\` holds one command this card changes: \`run --milestone <M> --dry-run\` on a story of four independent subtasks (the row \`dry-run-creates-nothing\` of \`tests/scenario/contract_run.py\`), recorded with a plan and exit 0. Do not edit the recording or \`contract_run.py\`. Edit only these:
- \`tests/scenario/replay_expected.py\`: one new \`Expectation\`, name \`card-shape-refusal\`, its \`deviation\` the anchor of the section card 05.1.3.2 wrote, whose rewrite, in a body whose \`scenario\` is \`contract_run\`, replaces that one command's \`envelope\` and \`exit_code\` with the refusal's (in the masked form the replay compares) and changes nothing else in any body;
- \`tests/scenario/replay_seams.py\`: one \`Seam\` for \`contract_run\` on \`contract_run.RUN_EXPECTS\`, key \`dry-run-creates-nothing\`, so the scenario's own check expects that refusal; the check that the command creates nothing stays;
- \`tests/scenario/test_replay_runs.py\`: the new expectation's rows in \`test_each_expectation_rewrites_only_its_form\` (it rewrites its form; it leaves another scenario's dry run alone);
- \`docs/project/engine-test-map/replay.md\`: the \`contract_run\` row lists the new deviation;
- \`docs/project/engine-deviations.md\`: in the section card 05.1.3.2 wrote, what it differs from now names this recording and this row, the pins and this card's commit, and the last line says what the replay expects.

The three gates do not collect \`tests/scenario/\`. Also run \`uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k \"contract_run or expectation or seam or map\"\` and leave it green (66 tests, about a minute); say in your report that you ran it and what it printed.

$RULES")

c34=$(add --parent "$s3" --title "05.1.3.4 docs: the card-shape rules" --description "Subtask of story S3 ($s3).

Add to \`README.md\` a part \`## Runs\` with one section, \`### The shape a run accepts\`: a milestone is a root card, its stories are its children, a story's subtasks are its children; the two rules a run checks before it starts; which runs check them (a milestone, a story, the board, their dry runs, a resume) and which does not (\`--card\`); the refusal as a person sees it (one real example of the envelope); and how to put a board right (\`unlit block <subtask> --by <the one before it>\`, \`unlit update <card> --parent <story>\`), then \`--dry-run\` to see the plan.

Write it from the code, not from the spec: read \`unlit/modules/runs/application/logic/unchained_subtasks.py\`, \`misplaced_cards.py\`, \`assert_card_shape.py\`, the four services that call it (\`milestone_preflight_service.py\`, \`story_census_service.py\`, \`board_preflight_service.py\`, \`dry_run_service.py\`) and their tests, and take the example's text from a test that pins it. If the code and the spec differ, the README says what the code does and your report names the difference.

No code changes, no help text changes, no other doc. This card has no test of its own; the three gates stay green.

$RULES")

# Story S3 needs the code of both rules; S1 and S2 need nothing from each other.
block "$s3" "$s1"
block "$s3" "$s2"
# Every story's subtasks are one chain (S1 and S2 hold one subtask each).
block "$c32" "$c31"
block "$c33" "$c32"
block "$c34" "$c33"

echo "milestone  $milestone  M05.1 card-shape rules" >&2
echo "  S1 $s1  [$c11]" >&2
echo "  S2 $s2  [$c21]" >&2
echo "  S3 $s3  [$c31 <- $c32 <- $c33 <- $c34]  blocked by S1, S2" >&2
echo "$milestone"
