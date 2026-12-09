#!/usr/bin/env bash
# Creates the milestone "M06 checker loop" on unlit's board: 3 stories, 13 subtask cards.
# Spec: docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md (section 14 is this cut).
# Plan: docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md
#
# Run it once, from the repository's root, where `unlit init` (or `unlit import`) registered the project.
# UNLIT names the command to call (default `unlit`), for example UNLIT="uv run unlit".
# It prints the milestone's id on its last line. It refuses to run when a root card titled "M06 ..." exists.
# Then: unlit check <id>  and  unlit run --milestone <id> --branch-prefix m06 --dry-run --pretty
set -euo pipefail

UNLIT=${UNLIT:-unlit}
SPEC=docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md
PLAN=docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md

id_of() { python3 -c 'import json, sys; print(json.load(sys.stdin)["data"]["id"])'; }
add() { $UNLIT add "$@" | id_of; }
block() { $UNLIT block "$1" --by "$2" >/dev/null; }

if $UNLIT tree | python3 -c '
import json, sys
roots = json.load(sys.stdin)["data"]
sys.exit(0 if any(root["title"].startswith("M06") for root in roots) else 1)'; then
  echo "a root card titled M06 ... already exists; nothing was created" >&2
  exit 1
fi

RULES=$(cat <<EOF
Spec: \`$SPEC\` (read it first; its sections 3 to 9 bind every card). Plan: \`$PLAN\` (this card's part lists its files and names its tests).

Rules for every card of this milestone:
- Read \`CLAUDE.md\` and \`AGENTS.md\` of this repository first, then the spec above. The spec decides every case and pins every text; where this card and the spec disagree, the spec wins, and you say so. Where the spec and the code disagree about what exists today, the code wins, and you say so.
- The first contract of the milestone: a run with no checker configured behaves exactly as today. Every argument, field and key this milestone adds defaults to "no checker", and with that default the fourteen phases of \`task\`, every workflow digest, every event, the stored run row and a walk's binding table are what they are now. A card that cannot keep this stops and says so.
- The engine names no checker. Do not write \`xarch\` anywhere under \`unlit/\`, and in tests only where it already is.
- Placement follows the profile. Run \`uv run xarch where <path>\` before creating any file, source or test. A pure rule with no I/O goes to \`application/logic/\` and is unit-tested in the folder that mirrors it; a sequence that calls a port is a service, tested through fakes (\`tests/fakes/\`).
- \`unlit/bootstrap/\` gets no new file and no new class. Only the cards that say so edit a file there, and only as they say. If the work seems to need more there, stop and say so.
- The test of a verdict or a refusal is written before its code, fails for the right reason, then passes. Tests follow \`docs/project/testing.md\`: each in the tier its folder gives it and in that tier's shape; no test reaches a private name; nothing is skipped or marked as expected to fail; no test asserts on the wall clock.
- Frozen contracts: the envelope \`{"ok": true, "data"}\` / \`{"ok": false, "error": {"type", "message"}}\`, the exit codes, the event line and its ten kinds, every existing refusal's text, every existing help text. This milestone adds no command, no flag, no exit code and no event kind.
- Nothing under \`tests/scenario/\` is edited, created or deleted. Its files may be read, and \`tests/scenario/fake_claude.py\` may be copied by a test at run time.
- An existing test that turns red is read before it is touched. The spec (section 9) names the tests this milestone turns, each an exact pin of a table that grows; any other red test means something is wrong: stop and say so. Never weaken or delete an assertion. Say which tests you changed and why.
- No \`#\` comments in \`unlit/\` or \`tests/\`; docstrings state the contract only (what a caller can rely on), not history or implementation. Never loosen the profile, a guard, a gate or an existing test. If a rule or a guard blocks the work, stop and say so; do not work around it.
- A card is finished by code, tests and docs in its own worktree. It starts no run, calls no board or engine command on the real board, installs nothing, and touches nothing outside its worktree.
- Out of scope for the whole milestone (spec, sections 12 and 13): any change to \`xarch\`, a \`[check]\` table in this repository's \`unlit.toml\`, a \`--check\` flag, a report mode, patterns in \`check.protected\`, a time limit for \`fix\` in the profile, anything of roadmap phases 07 to 09, any move out of \`bootstrap/\`, \`docs/roadmap.html\`.
- Gates: \`uv run pytest -q\`, \`uv run ruff check\`, \`uv run xarch check --strict\`. Every card leaves all three green on its own.
EOF
)

milestone=$(add --title "M06 checker loop" --description "A repository names checker commands in its profile; a run checks each subtask before it verifies it, hands the findings to a fixer and checks again, a capped number of times, and does the same once on the integrated branch. The fixer cannot change a protected path (roadmap items 6.1 to 6.3).
Spec: $SPEC
Plan: $PLAN")

s1=$(add --parent "$milestone" --title "S1 The loop in the workflow" --description "The findings document, a step that loops back to an agent phase, the check service with its protected paths, the fixer role, the checked \`task\` and the \`repair\` workflow, and a walk that carries its checker. All in the module \`workflow\`. It needs nothing from story S2.
Spec: $SPEC (sections 3 to 6)")

s2=$(add --parent "$milestone" --title "S2 The profile and the run's settings" --description "The \`[check]\` table of \`unlit.toml\`, and its way through \`runs\` into the run row. It needs nothing from story S1.
Spec: $SPEC (section 7)")

s3=$(add --parent "$milestone" --title "S3 Runs drive the checker" --description "A run's walks get the run's checker, a milestone run checks the integrated branch, the loop is proved through the real wiring, and the docs. It needs the code of S1 and of S2.
Spec: $SPEC (sections 8 to 10)")

c11=$(add --parent "$s1" --title "06.1.1 workflow: the findings document" --description "Subtask of story S1 ($s1).

Add the pure rules that read what a checker prints and say what a check found (spec, section 3: read it whole; it pins every text).
- \`unlit/modules/workflow/application/logic/findings.py\`: \`read_findings(stdout)\` answers the findings of one document as rows \`{\"message\", \"file\", \"line\", \"rule\", \"fix\", \"hint\"}\` (an absent or \`null\` value is \`None\`; unknown keys are ignored) and raises \`ValueError\`, its message the reason, for anything that is not a findings document; \`finding_rows(command, findings)\` puts \`command\` first in each row; \`findings_brief(rows, where)\` is the brief of section 3.1 (\`FINDINGS_SHOWN = 20\`; the last line only when \`where\`, an attempt folder, is given); \`check_report(rows, protected, where)\` is the report: exactly \`clean\`, \`count\`, \`findings\`, \`detail\`, \`protected\`, in that order, \`detail\` empty when clean.
- \`unlit/modules/workflow/application/logic/check_gates.py\`: \`check_is_clean(check)\` (whether \`check\` is a mapping whose \`clean\` is \`True\`) and \`no_findings_gate(result)\` (\`None\` when clean, else \`{\"blocked\": \"check\", \"detail\": <the report's detail>}\`; a result that is not a mapping is blocked, with a detail that says so).
Nothing calls these yet: card 06.1.3 does. No I/O, no clock.

Tests first, unit, in \`tests/modules/workflow/application/logic/test_findings.py\` and \`test_check_gates.py\` (the plan lists the cases): every accepted shape, every refused shape with its reason, the rows' keys and order, each form of a brief line, the cap at 20 and the \`... and <n> more.\` line, the report's keys.

Not this card: running a command, the exit code's meaning, the protected paths.

$RULES")

c12=$(add --parent "$s1" --title "06.1.2 workflow: a step loops back to an agent phase" --description "Subtask of story S1 ($s1).

Give \`Step\` an \`on_fail: Goto | None = None\` that works as \`AgentPhase.on_fail\` does (spec, section 4: read it whole). Read first: \`unlit/modules/workflow/domain/phases.py\`, \`agent_phase\` and \`step_phase\` in \`unlit/modules/workflow/adapters/workflow_compiler.py\`, and \`unlit/modules/workflow/application/services/step_runner.py\`.
- \`domain/phases.py\`: the field, placed last in \`Step\`; \`Step.loop_back(loop)\`; in \`validate\`, a step's \`on_fail\` with \`max_loops < 1\` or naming a phase that is not earlier is refused with the two messages the agent phase has, and \`best_effort\` with \`on_fail\` is refused with \"\`best_effort\` and \`on_fail\` do not go together\"; in \`digest\`, a step's record gets \`repr(on_fail)\` as one more part ONLY when \`on_fail\` is not \`None\`; \`fresh_loop_after\` reads a step with an \`on_fail\` exactly as it reads an agent phase with one (as a member, and as the later phase that keeps an earlier one out).
- \`domain/step_run.py\`: \`StepOutcome.gate_failed: bool = False\`.
- \`application/services/step_runner.py\`: \`run\` sets \`gate_failed=True\` only when a gate returned a failing verdict; a raising step, a broken gate, a binding error and a result that is not a mapping keep \`False\`.
- \`adapters/workflow_compiler.py\`, \`step_phase\`: when the outcome is not ok, \`gate_failed\` is true and \`p.loop_back(loop)\` gives a \`Goto\`, yield the item \`{\"for\": goto.phase, \"from\": phase, \"detail\": outcome.detail}\` and the turn of \`goto.phase\` at \`loop + 1\`, as \`agent_phase\` does, and return. Otherwise today's branch (escalate, or the best-effort warning). After a passing step, the next turn's loop is \`0\` when the step is in \`fresh_loop_after\`, else \`loop\`.
Bring every touched docstring up to date. No declared workflow uses the field yet: card 06.1.5 does.

Tests first (the plan names each): \`tests/modules/workflow/domain/test_phases.py\` and \`test_step_run.py\`, \`tests/modules/workflow/application/services/test_step_runner.py\`, \`tests/modules/workflow/adapters/test_workflow_compiler.py\`. Two of them carry the milestone's first contract and must be written before any code changes: the digest of a workflow whose steps have no \`on_fail\` is, byte for byte, what the docstring's layout gives today (build the expected bytes by hand in the test), and a workflow of the \`task\` workflow's shape walks exactly as before.

Not this card: any checker, the declared workflows.

$RULES")

c13=$(add --parent "$s1" --title "06.1.3 workflow: the check service and the protected paths" --description "Subtask of story S1 ($s1).

Add the service a check step runs and the two gates of the fixer (spec, sections 3, 5.1 and 6: read them whole; they pin every text). Read first: \`unlit/modules/workflow/application/services/verify.py\` and \`merge_gate_service.py\` (the two shapes to follow), \`application/logic/command_plan.py\`, and the ports \`CommandRunner\`, \`SuiteLogs\`, \`Files\`, \`GitPort\`.
- \`unlit/modules/workflow/domain/errors.py\`: \`CheckError(message, *, argv)\`, shaped like \`VerifyError\`: a checker that could not be run or did not speak the findings document.
- \`unlit/modules/workflow/application/logic/protected_paths.py\`: \`PROFILE_FILE = \"unlit.toml\"\`; \`protected_entries(protected)\` (each entry without its trailing \`/\`, the profile file always first, each once, in order); \`changed_paths(before, after)\` (the paths added, removed or with another digest, sorted).
- \`unlit/modules/workflow/application/services/check_service.py\`: \`CheckService(runner, logs, files, git)\`.
  - \`run(checks, worktree, protected=(), *, log_dir=None, run_id=None, card=None)\`: refuses a worktree that is not an existing absolute folder and a malformed command with \`ValueError\` before anything runs; plans \`checks\` with \`plan_commands\`; runs EVERY command in order in the worktree with the id overlay \`verify\` uses; reads each by the table of section 3 (\`read_findings\` and \`finding_rows\` from card 06.1.1) and raises \`CheckError\` with the pinned text for a broken one; with \`log_dir\`, starts and appends the suite logs as \`verify\` does and writes the report's \`findings\` as \`findings.json\` in that folder; takes the fingerprint of section 6.2 through \`Files\` (every regular file at or under an entry of \`protected_entries(protected)\`, the key its path relative to the worktree, the value the sha256 of its bytes; a missing entry gives no key; a folder that resolves outside the worktree is not entered); answers \`check_report(...)\`.
  - \`protected_untouched_gate(check, worktree, protected)\` and \`fix_committed_gate(worktree)\`: section 6.3, with its two verdicts and texts. Neither reads an agent's result. A \`GitError\` propagates: never a pass.
Nothing calls the service yet: card 06.1.5 does. Extend a fake under \`tests/fakes/\` only where it lacks what these tests need, with the fake's own test.

Tests first: \`tests/modules/workflow/application/logic/test_protected_paths.py\` (unit) and \`tests/modules/workflow/application/services/test_check_service.py\` (over the fakes; the plan names each test).

Not this card: the fixer, any workflow, any wiring.

$RULES")

c14=$(add --parent "$s1" --title "06.1.4 workflow: the fixer role and its inputs" --description "Subtask of story S1 ($s1).

Add the role, the result and the prompt inputs of the phase \`fix\` (spec, section 5.2). Read first: the bundle \`unlit/modules/workflow/adapters/bundles/resolver/\` (its three files are the model), \`unlit/modules/workflow/domain/results.py\` (\`ResolveResult\`) and \`unlit/modules/workflow/application/logic/prompt.py\`.
- \`unlit/modules/workflow/adapters/bundles/fixer/\`: \`policy.toml\` (the resolver's tools, \`max_attempts\` and \`[default_model]\`), \`VENDORED.lock\` (\`vendored = []\`), and \`system.md\`, which says, in the resolver text's plain style: a check found problems in the work on this branch and the brief lists them; fix the code so the check passes, never the check; the \`feedback\` section, when the brief has one, is the newest check and the \`findings\` section the first one; run the commands under \`checks\` to see the current state before and after; never create, change or delete a path listed under \`protected\` (the engine compares those files itself and refuses the whole fix if one differs); change nothing the findings do not need; run the commands under \`verification\`; commit the work with \`git add\` and \`git commit\` and leave the tree clean, because uncommitted work is refused; never rewrite or discard history; then write the result file, saying honestly whether it is fixed; and the resolver text's closing paragraph about running headless and one-shot, word for word.
- \`domain/results.py\`: \`FixResult\` (\`fixed: bool\`, \`summary: str\`), with a docstring like \`ResolveResult\`'s: the claim is the agent's, the check decides.
- \`application/logic/prompt.py\`: three entries in the table. \`findings\` reads the context key \`check\`, which must be a mapping holding a \`findings\` list (\`EngineError\` otherwise, in the style of \`_phase_field\`), and renders that list as JSON; its producer is \`check\`. \`checks\` and \`protected\` render the context keys of those names as JSON.

Tests first (the plan names each file): the bundle is shipped and loads, its policy, and its text names the protected-paths rule and the commit rule; \`FixResult\`; the three inputs. Three exact pins grow and are yours to grow, nothing else of those tests: \`SHIPPED\` in \`tests/modules/workflow/adapters/test_packaged_role_files.py\`, \`ROLES\` in \`tests/modules/workflow/application/services/declared_workflows.py\`, and \`THIRTEEN_INPUTS\` in \`tests/modules/workflow/application/logic/test_prompt.py\` (rename it for its new count). If the role bundles are listed anywhere that packages them (\`pyproject.toml\`), check that the new folder ships.

Not this card: the phase \`fix\` itself, the declared workflows.

$RULES")

c15=$(add --parent "$s1" --title "06.1.5 workflow: the checked task and the repair workflow" --description "Subtask of story S1 ($s1).

Declare the checked workflows (spec, sections 5.3 and 5.4, and the \`DescribeWorkflows\` line of 5.5). Read first: \`unlit/modules/workflow/application/services/declared_workflows_service.py\` and its tests \`test_task_declared.py\`, \`test_integrate_declared.py\`, \`test_declared_workflows_service.py\`.

BEFORE changing any code, write \`test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had\` in \`tests/modules/workflow/application/services/test_task_declared.py\`: it pins the digest of \`task()\` and of \`integrate()\` as two literals taken from the code as it is, and it must still pass when the card is done.

- \`DeclaredWorkflowsService\`: the constructor takes \`checks: CheckService\` (from card 06.1.3).
  - \`task(max_fixes: int | None = None)\`: with \`None\`, today's workflow. With a number, the same phases with \`check\`, \`fix\` and \`recheck\` between \`review\` and \`verify\`, declared exactly as section 5.3 shows; \`recheck\` has \`on_fail=Goto(\"fix\", max_fixes - 1)\` when \`max_fixes > 1\` and none when it is 1.
  - \`repair(max_fixes: int)\`: the workflow named \`repair\`, of \`fix\` then \`recheck\`, the same two declarations (one private builder for both workflows).
  - \`describe(max_fixes: int | None = None)\`: with \`None\`, today's answer; with a number, the checked \`task\`, \`integrate\`, then \`repair\`.
- \`unlit/modules/workflow/contract/commands.py\`: \`DescribeWorkflows(max_fixes: int | None = None)\`; \`WorkflowController.describe_workflows\` passes it on.
- Wiring, in this card so the tree is green with it alone: \`_workflow\` in \`unlit/bootstrap/app.py\` builds \`CheckService\` from the runner, logs, files and git it already has and gives it to \`DeclaredWorkflowsService\` (these lines only); the test helpers that build that service (\`tests/modules/workflow/application/helpers.py\`, \`tests/modules/workflow/application/services/declared_workflows.py\`, \`tests/modules/workflow/walk_rig.py\`) do the same.
No walk asks for a cap yet: card 06.1.6 does.

Tests first: \`tests/modules/workflow/application/services/test_checked_declared.py\` (new; the plan names each test), the digest pin above, and \`tests/modules/workflow/application/test_describe_workflows.py\` (a new test with a cap; the existing ones stay as they are).

Not this card: \`WalkSubtask\`, the walk, \`runs\`.

$RULES")

c16=$(add --parent "$s1" --title "06.1.6 workflow: a walk carries its checker" --description "Subtask of story S1 ($s1).

Let a walk be given a checker, and add the use case that checks a worktree (spec, section 5.5). Read first: \`unlit/modules/workflow/application/services/walk_service.py\`, \`unlit/modules/workflow/contract/commands.py\` and \`results.py\`, \`verify_suite\` in \`unlit/modules/workflow/application/controller.py\`, and \`tests/modules/workflow/walk_rig.py\`.
- \`unlit/modules/workflow/contract/\`: \`CheckSettings(commands: tuple[str, ...], max_fixes: int = 2, protected: tuple[str, ...] = ())\`; \`WalkSubtask.checks: CheckSettings | None = None\`; \`WalkSubtask.workflow\` also accepts \`\"repair\"\`; \`CheckWorktree(worktree: Path, checks: CheckSettings)\`; the results \`WorktreeChecked(report)\` and \`CheckUnrunnable(message)\`, and the union \`CheckWorktreeResult\` (with \`StepRefused\`); all exported from \`contract/__init__.py\`.
- \`WalkService.walk\`: \`task\` is \`workflows.task(None if cmd.checks is None else cmd.checks.max_fixes)\`; \`repair\` is \`workflows.repair(cmd.checks.max_fixes)\` and, without \`cmd.checks\`, an \`EngineError\` (no phase) before anything runs; \`integrate\` as today. When \`cmd.checks\` is set, the binding gets, after every key it has today, \`checks\` (the commands, a list) and \`protected\` (\`protected_entries(cmd.checks.protected)\`, a list). When it is \`None\`, the binding is today's, key for key: pin that with a test written before the code changes.
- \`WorkflowController.check_worktree(cmd)\`: \`WorktreeChecked\` with \`CheckService.run(cmd.checks.commands, cmd.worktree, cmd.checks.protected)\`'s report; \`CheckError\` becomes \`CheckUnrunnable(str(error))\`, a \`ValueError\` \`StepRefused(str(error))\`; anything else propagates. The controller takes the service as the keyword argument \`checks\`; \`_workflow\` in \`unlit/bootstrap/app.py\` and \`tests/modules/workflow/application/helpers.py\` pass it (those lines only).

Tests first, integration, over the walk rig (extend the rig only as far as its fake command runner and fake launcher need to play a checker and a fixer): \`tests/modules/workflow/application/test_walk_checked.py\` and \`test_check_worktree.py\`; the plan names each test. They are the proof of roadmap items 6.2 and 6.3 inside the module: a clean check skips \`fix\` and \`recheck\`; one fix, then \`done\`, with \`verify\` run after it; the fixer's brief holds the findings, and on a second round the feedback; at the cap the subtask is \`escalated\` at \`recheck\` and its detail holds the findings; a changed protected path, and a fix left uncommitted, each end \`escalated\` at \`fix\`; a broken checker ends \`escalated\` at \`check\`; a resume keeps the loop count; \`repair\` walks from a report seeded under \`check\`.

Not this card: anything under \`unlit/modules/runs/\`, the two walker and steps classes in \`unlit/bootstrap/\`.

$RULES")

c21=$(add --parent "$s2" --title "06.2.1 profile: the check table" --description "Subtask of story S2 ($s2).

Add the table \`[check]\` to the repository profile (spec, section 7.1). The module is \`profile\` (\`unlit/modules/profile/\`, tests under \`tests/modules/profile/\`). Read first: \`domain/settings.py\`, \`domain/published.py\`, \`application/logic/read_profile.py\` and their tests.
- \`domain/settings.py\`: a rule for a list of non-empty relative paths with no \`..\` part (its \`type\` and \`accepts\` in the style of the others), and three settings after \`docs.plans\`: \`check.commands\` (a list of non-empty strings, default \`()\`, \"the commands that check a subtask's work and print findings\"), \`check.max_fixes\` (an integer from 1 to 5, default 2, \"how many times the fixer may run for one subtask\"), \`check.protected\` (the new rule, default \`()\`, \"the paths the fixer may not change\").
- \`domain/published.py\`: \`Profile.check_commands\`, \`check_max_fixes\`, \`check_protected\`; \`as_document\` gains \`\"check\": {\"commands\", \"max_fixes\", \"protected\"}\` after \`docs\`.
- \`application/logic/read_profile.py\`: the table \`check\` is read after \`docs\`; its table problems come after \`docs\`' and its value problems after \`docs.plans\`', so every existing order of problems holds. Bring the docstring up to date.
The starter text (\`starter.py\`) does not change. \`unlit.toml\` of this repository does not change.

Tests first, mirroring each file, and in \`tests/acceptance/test_profile.py\`: the defaults; each key accepted; each refusal with its text (a value that is not a list, an empty string in a list, an absolute path, a \`..\` part, \`max_fixes\` 0 and 6 and \`true\`, an unknown key of the table, \`check\` not a table); the problems of \`check\` after every other; \`unlit profile explain\` lists the three keys and explains each; the checked document shows the table. Existing tests that pin the whole list of keys or the whole document grow by these entries, and by nothing else.

Not this card: \`runs\`, any run setting.

$RULES")

c22=$(add --parent "$s2" --title "06.2.2 runs: the checker settings a run starts with" --description "Subtask of story S2 ($s2).

Carry the profile's checker into the settings a run starts with (spec, section 7.2, its first two points). The module is \`runs\`. Read first: \`unlit/modules/runs/domain/settings.py\`, \`application/logic/new_run_settings.py\` and \`resumed_run_settings.py\`, \`adapters/profile_run_settings.py\`, and their tests.
- \`unlit/modules/runs/domain/models.py\`: \`CheckConfig\`, a frozen record like its neighbours: \`commands: list[str]\` (at least one, each non-empty), \`max_fixes: int\` (1 to 5, default 2), \`protected: list[str]\` (default empty). Exported from \`domain/published.py\` and \`contract/__init__.py\` where \`RunConfig\` is.
- \`unlit/modules/runs/domain/settings.py\`: \`ProfileValues.check: CheckConfig | None = None\` and \`RecordedSettings.check: CheckConfig | None = None\`, each documented.
- \`new_run_settings\`: \`check\` is the profile's (there is no flag). \`resumed_run_settings\`: \`check\` is the recorded one.
- \`adapters/profile_run_settings.py\`: \`check\` is \`None\` when the profile's \`check_commands\` is empty, else a \`CheckConfig\` of the three values (from card 06.2.1).
Nothing reads \`RecordedSettings.check\` yet: card 06.2.3 does.

Tests first (the plan names each file): the record's bounds and its JSON round trip; a new run takes the profile's checker and \`None\` when it has none; a resume keeps the recorded one whatever the flags; the adapter's two cases.

Not this card: \`RunConfig\`, \`StartRun\`, the run command.

$RULES")

c23=$(add --parent "$s2" --title "06.2.3 runs: a run records its checker settings" --description "Subtask of story S2 ($s2).

Carry the settled checker from the \`run\` command into the run row (spec, section 7.2, its last two points). Follow \`max_limit_wait_hours\`, which already travels this whole way: \`grep -rn max_limit_wait_hours unlit/cli unlit/modules/runs/application\` lists every place, and \`checks\` goes beside it in each (the flag parsing and \`resume\` excepted: there is no flag, and a resume keeps the run row's own value).

BEFORE changing any code, write \`test_a_config_without_a_checker_dumps_without_the_key\` in \`tests/modules/runs/domain/test_models.py\`: \`RunConfig().model_dump(mode=\"json\")\` equals a literal of today's eleven keys, and so does \`model_dump()\`. It must still pass when the card is done: the recordings under \`tests/scenario/recordings/\` hold this object key for key in every \`run_upsert\` event.

- \`unlit/modules/runs/domain/models.py\`: \`RunConfig.check: CheckConfig | None = None\`, documented. A dump of a config whose \`check\` is \`None\` has no \`check\` key, in both dump modes; a stored payload without the key loads as \`None\`; one with it round-trips.
- \`unlit/modules/runs/contract/commands.py\`: \`StartRun.checks: CheckConfig | None = None\`, named in its docstring among the run-only values a dry run does not read.
- \`unlit/modules/runs/application/controller.py\`: \`_arguments\` carries \`checks\`.
- Each run service and detach service that takes \`max_limit_wait_hours\` takes \`checks: CheckConfig | None = None\` and hands it on; the three preflights (\`card_preflight_service.py\`, \`story_preflight_service.py\`, \`milestone_preflight_service.py\`) write it into the \`RunConfig\` they build. Bring each touched docstring up to date.
- \`unlit/cli/commands/run.py\`: \`checks=settled.settings.check\` where \`StartRun\` is built. No option is added and no help text changes.

Tests first: the three \`RunConfig\` tests; in each preflight's test, the recorded config holds the checker given and none by default; in \`tests/modules/runs/application/test_run.py\`, one row per target kind that the checker reaches the recorded run; in \`tests/cli/commands/test_run.py\`, the command sends the settled checker. A test helper that builds a service with every argument grows by this one.

The three gates do not collect \`tests/scenario/\`. Also run \`uv run pytest tests/scenario/test_replay_runs.py -q -k \"one_card_run or wiring_card_run\"\` and leave it green; say in your report that you ran it and what it printed. If a replay differs because of this card, stop and say so: the spec expects none.

Not this card: anything that reads \`RunConfig.check\` (story S3 does), \`resume\`.

$RULES")

c31=$(add --parent "$s3" --title "06.3.1 runs: a subtask's walk is checked" --description "Subtask of story S3 ($s3).

Give every \`task\` walk of a run the run's checker, and ask for the workflow digests by the run's cap (spec, section 8, its last paragraph, and section 8.1). Read first: \`unlit/bootstrap/workflow_subtask_walker.py\`, \`_runs\` in \`unlit/bootstrap/app.py\`, \`unlit/modules/runs/application/services/milestone_engine_service.py\` (its constructor and \`recorded\`), \`task_resume_service.py\`, \`milestone_resume_service.py\` and \`application/logic/checkpoint_digest.py\`.
- \`unlit/modules/runs/application/logic/check_cap.py\`: \`check_cap(config)\`: \`None\` when \`config.check\` is \`None\`, else its \`max_fixes\`.
- \`MilestoneEngineService\`: \`digests\` becomes \`Callable[[int | None], Mapping[str, str]]\`. Construction asks it once with \`None\` for the check it makes today (the same \`ValueError\`); \`recorded\` reads a resume's checkpoints against \`digests(check_cap(pre.run_record.config))\`.
- \`TaskResumeService\`: \`task_digest\` becomes \`Callable[[int | None], str]\`, asked with \`check_cap(run.config)\`.
- \`_runs\` in \`unlit/bootstrap/app.py\`: the two callables, each over \`workflow.describe_workflows(DescribeWorkflows(cap))\`; \`phases\` stays built from \`DescribeWorkflows()\`, so the names \`--harness-timeout\` accepts do not change. These lines only.
- \`unlit/bootstrap/workflow_subtask_walker.py\` (an existing class; no new one): the constructor turns \`run.config.check\` into the workflow's \`CheckSettings\` (or \`None\`), and \`walk_task\` passes it as \`checks\`. \`walk_integrate\` passes none.
The tests of the two services change the shape of the one constructor argument in their helpers and no assertion.

Tests first (the plan names each): \`check_cap\`; a resume of a checked run reads its checkpoints against the checked digest, and a checkpoint saved under the unchecked one is \`CheckpointMismatchError\`, for both services; construction still refuses a missing workflow; through the real wiring (\`tests/acceptance/\`, in the file nearest to it), a run row with a checker gives its walk \`checks\` and one without gives \`None\`.

Not this card: Integrate, the acceptance test of the loop (card 06.3.3).

$RULES")

c32=$(add --parent "$s3" --title "06.3.2 runs: the check after Integrate" --description "Subtask of story S3 ($s3).

Check the integrated branch after the last merge and before the final verification, and walk the fixer when the check finds something (spec, section 8: read it whole; it pins the four outcomes and their texts). Read first: \`unlit/modules/runs/application/services/integration_service.py\` and its test, \`application/logic/milestone_integration.py\`, the ports \`WorkflowSteps\` and \`SubtaskWalker\`, and their two implementations in \`unlit/bootstrap/\`.

BEFORE changing any code, write \`test_without_a_checker_integrate_makes_the_calls_it_made\` in \`tests/modules/runs/application/services/test_integration_service.py\`, pinning the fakes' call lists for a merge with no conflict and for one with a conflict. It must still pass when the card is done.

- \`unlit/modules/runs/domain/steps.py\`: \`CheckVerdict(kind, report, detail)\`, \`kind\` one of \`clean\`, \`findings\`, \`broken\`.
- Ports: \`WorkflowSteps.check(worktree, checks) -> CheckVerdict\` (\`ValueError\` for a refused input) and \`SubtaskWalker.walk_repair(*, story_id, subtask, repo_dir, commands, extra_context, stop) -> WalkEnd\`, each with its contract in the docstring. \`tests/fakes/fake_workflow_steps.py\` and \`fake_subtask_walker.py\` get the two methods.
- Their implementations, in the two existing classes and nowhere else: \`WorkflowControllerSteps.check\` over \`CheckWorktree\` (\`WorktreeChecked\` with a clean report is \`clean\`, with findings \`findings\` and the report; \`CheckUnrunnable\` is \`broken\` with its message; \`StepRefused\` a \`ValueError\`), and \`WorkflowSubtaskWalker.walk_repair\` over \`WalkSubtask(workflow=\"repair\", ..., checks=<the run's>, resume_from=None)\`.
- \`application/logic/milestone_integration.py\`: \`check_subtask(branch, base_branch, worktree)\` (the \`started\` subtask whose card id is \`check\`) and the two details of section 8, as pure functions.
- \`IntegrationService.integrate\` gains \`checks: CheckConfig | None = None\` and, when it is set, the four-way step of section 8 between the last merge and the final verification. The walk's \`extra_context\` holds the report under \`check\` and what the resolver's walk gets for the suite. An escalation names no story and re-records the story \`integrate\` as every other does. The final verification is not changed.
- \`MilestoneEngineService\` passes \`checks=pre.run_record.config.check\`.
Bring \`integrate\`'s docstring up to date.

Tests first (the plan names each), over the fakes: the pin above; a clean check records nothing and verifies; findings walk the repair, then verify; a repair that does not end \`done\` escalates with the pinned detail; a broken checker escalates with its detail; the order of the calls; a repair after a conflict records the story \`integrate\` once; the engine hands the run's checker to Integrate; the unit tests of the new logic.

Not this card: a resumed repair walk (it is never resumed), the resolver's walks, the acceptance test.

$RULES")

c33=$(add --parent "$s3" --title "06.3.3 acceptance: the loop through the real wiring" --description "Subtask of story S3 ($s3).

Prove the milestone's sentence through \`bootstrap/\`, with a stand-in checker and a stand-in fixer (spec, section 10, the acceptance row; the plan's part of this card describes both stand-ins). Read first: \`tests/acceptance/test_card_recovery.py\` (the shape to follow: a repository, a board, the app on a temporary data folder, a stand-in \`claude\` on \`PATH\`) and \`tests/scenario/fake_claude.py\` (how a stand-in learns its phase, its result path and its schema from the brief). Do not edit either.

Write \`tests/acceptance/test_checker_loop.py\`, with its own fixtures and whatever stand-in files it needs beside it (run \`uv run xarch where\` for each):
- the checker is a script the fixture commits into the test repository: it prints one finding and exits 1 until a marker file exists in its working folder, then prints \`{\"findings\": []}\` and exits 0. The fixture's \`unlit.toml\` names it under \`[check]\`, with \`max_fixes = 2\`;
- the fixer is the executable \`claude\` on \`PATH\`: for the phase \`fix\` it works itself (reads the brief, writes a \`FixResult\` where the brief says) and, by a switch that is never in the brief (an environment variable or a marker file, as the scripted stand-in does it), either creates the marker and commits it, or does nothing, or edits \`unlit.toml\` and commits; every other phase it hands, with its arguments unchanged, to a copy of \`tests/scenario/fake_claude.py\` made at run time.

The tests:
- \`test_a_finding_is_fixed_in_one_loop_and_the_card_is_done\`: \`run --card\` ends \`done\`, exit 0; the run's phases, read through \`unlit status\` or the events, are the fourteen plus \`check\`, \`fix\`, \`recheck\`, in order, \`fix\` once; the marker's commit is on the card's branch;
- \`test_a_finding_that_stays_escalates_with_the_finding_in_the_envelope\`: \`escalated\` at \`recheck\` after \`fix\` ran twice; the envelope's detail holds the finding's message; \`findings.json\` is in the attempt folder;
- \`test_a_fixer_that_edits_the_profile_escalates_at_fix\`: \`escalated\` at \`fix\`, the detail names \`unlit.toml\`, and \`recheck\` and \`verify\` never started;
- \`test_a_repository_with_no_checker_runs_the_fourteen_phases\`: the same card with no \`[check]\` table runs exactly today's phases;
- \`test_a_finding_of_the_integrated_branch_is_fixed_before_the_final_verification\`: a milestone of two stories whose finding exists only once both are merged (the checker reports while two files both exist and no marker does); the run ends \`done\`, the story \`integrate\` holds the subtask \`check\` with \`fix\` and \`recheck\`, and the integration branch holds the marker.
Keep each test's run small: one story, one card, the shortest suite.

No file under \`unlit/\` changes. If a test finds a defect in the code of this milestone, fix it with a test of its own in the tier that owns the code, and say so in your report.

Not this card: the README, a scenario recording.

$RULES")

c34=$(add --parent "$s3" --title "06.3.4 docs: the checker loop" --description "Subtask of story S3 ($s3).

Document what this milestone built.
- \`README.md\`, in \`## Repository profile\`: the \`[check]\` table with its three keys, their defaults and what each means, and that \`unlit.toml\` itself is always protected.
- \`README.md\`, in \`## Runs\`, a new section \`### The checker loop\`: what a checker command is and the findings document it prints, with one real example and the table of what an exit code and an output mean; what a run does at a subtask (\`check\`, \`fix\`, \`recheck\`, then \`verify\`) and after Integrate; the cap; the protected paths, and that a fixer that changes one, or leaves its work uncommitted, escalates the subtask; where the findings are when a run escalates (the detail, and \`findings.json\` in the attempt folder); that a repository with no \`check.commands\` runs as before; that a checker must print the document also when it finds nothing, and must write nothing into the tree that the repository does not ignore.
- \`docs/project/engine-deviations.md\`: a new last section, \`## A configured checker adds a check and fix loop\`, in that file's style with its five bullets (read three of its sections first): what the tool this engine was brought over from does (a step cannot send its failure back, and there is no checker), what \`unlit\` does, what it differs from (no recording: a run with no checker is unchanged, and no recorded run has one), the tests that pin it, the commit, and that the replay expects nothing different.

Write it from the code, not from the spec: read \`unlit/modules/workflow/application/services/check_service.py\`, \`declared_workflows_service.py\`, \`application/logic/findings.py\`, \`unlit/modules/runs/application/services/integration_service.py\`, \`unlit/modules/profile/domain/settings.py\` and their tests, and take each example's text from a test that pins it. If the code and the spec differ, the docs say what the code does and your report names the difference.

No code changes, no help text changes, no other doc, and not \`docs/roadmap.html\`. This card has no test of its own; the three gates stay green.

$RULES")

# Story S3 needs the code of both; S1 and S2 need nothing from each other and share no file.
block "$s3" "$s1"
block "$s3" "$s2"
# Every story's subtasks are one chain.
block "$c12" "$c11"
block "$c13" "$c12"
block "$c14" "$c13"
block "$c15" "$c14"
block "$c16" "$c15"
block "$c22" "$c21"
block "$c23" "$c22"
block "$c32" "$c31"
block "$c33" "$c32"
block "$c34" "$c33"

echo "milestone  $milestone  M06 checker loop" >&2
echo "  S1 $s1  [$c11 <- $c12 <- $c13 <- $c14 <- $c15 <- $c16]" >&2
echo "  S2 $s2  [$c21 <- $c22 <- $c23]" >&2
echo "  S3 $s3  [$c31 <- $c32 <- $c33 <- $c34]  blocked by S1, S2" >&2
echo "$milestone"
