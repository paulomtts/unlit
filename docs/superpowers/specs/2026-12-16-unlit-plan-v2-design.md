# `unlit plan`, version 2: check a proposal and apply it

Date: 2026-12-16. Status: design, written without the owner in the room; the open questions are in section 12.
Replaces `2026-12-16-unlit-plan-design.md` (branch `docs/unlit-plan-spec`, 33 cards), which the owner judged too big:
"Why does it need to be so big though for something we usually do with a skill?"

## 1. Why

A milestone is cut today by a model that follows the prose of two plugin skills (`leave-me-alone:setup-milestone`,
`leave-me-alone:feature`). The skill drafts well. Two things it cannot do:

- **Enforce its rules.** Nothing checks a cut before the cards exist. `unlit check` reads the shape of the board
  afterwards and knows nothing of size, files or the spec. On M09, time per card and review findings grew with the
  lines a card changed (`CLAUDE.md`, "Cutting cards").
- **Apply safely.** The skill creates cards with a run of `unlit add` and `unlit block` calls. A run that stops
  half-way leaves a half-cut milestone, and a second run makes every card again.

So `unlit` gets the deterministic part only. The skill stays the planner: it writes a proposal file, `unlit` judges it
and turns it into cards.

## 2. Scope

In scope:

- a proposal file: the cards of one milestone as a flat JSON list, in the arguments of `unlit add` and `unlit block`;
- `unlit plan check <proposal.json>`: reads the file, prints the findings (each with the path of the field) and the
  metrics, exits non-zero on a finding. It writes nothing;
- `unlit plan apply <proposal.json>`: checks again, creates the cards and their `blocked_by` edges through the board
  contract, each card once however often it is run, then runs the shape check of `unlit check`. `--dry-run` shows what
  it would create;
- a new module `planning` that holds all of it;
- documentation, and a note that tells the two skills what to hand over.

Out of scope, with what each part costs later: section 11.

## 3. Requirements

Each requirement has an id. A proposal's subtasks name the ids they cover (`spec_refs`) and the rule COVERAGE checks
that every id is covered: this spec is written the way a proposal expects a spec to be written.

- **V1**: `unlit plan check <proposal.json>` judges the file and prints every finding with its rule id, the path of
  the field at fault and a message, and the metrics. Exit 0 with no finding; exit 1 on a finding, on a file that
  cannot be read and on a file that is not a proposal. It reads no board and writes nothing.
- **V2**: the proposal has the shape of section 5 and is read strictly: text that is not JSON, an unknown key, a
  missing key or a wrong type is a problem, reported with the path of the field, all problems at once.
- **V3**: rule STRUCTURE (section 6).
- **V4**: rule FILES.
- **V5**: rule SIZE.
- **V6**: rule OVERLAP.
- **V7**: rule DOCS-AFTER-CODE.
- **V8**: rule COVERAGE.
- **V9**: the metrics, in cards: the critical path and the lanes (section 7).
- **V10**: `unlit plan apply <proposal.json>` checks the file as `check` does and refuses it on a finding. Then it
  creates the milestone, the stories and the subtasks with their `blocked_by` edges, through the board contract.
- **V11**: the apply is idempotent by a trailer `Plan-Key: <slug>/<key>` in each card's description. A second apply,
  or one after a refusal half-way, creates only what is missing and no card twice. A card whose key the file no longer
  has is reported as `unplanned`. The apply never updates and never deletes a card.
- **V12**: after an apply, the shape check (`unlit check <milestone>`) runs on the milestone; a refusal is the
  command's failure.
- **V13**: `unlit plan apply --dry-run` lists what an apply would create and block, and writes nothing.
- **V14**: one acceptance test ties the rule STRUCTURE to `unlit check`: a file the check accepts, applied, passes
  `unlit check`; and each shape `unlit check` refuses is a STRUCTURE finding when written as a file.
- **V15**: the project documentation describes the module, the two commands, the file and the rules; a handover note
  says what the two skills replace and where the rule OVERLAP contradicts today's prose.

## 4. The shape of the solution

```
skill (the planner)                unlit plan check <file>             unlit plan apply <file>
  writes proposal.json   ----->      cli/commands/plan.py                cli/commands/plan.py
  fixes the findings     <-----        planning.check(file)                1. planning.apply(file)
  shows the tree                         read (strict)                          check again
  user approves                          STRUCTURE                              read the board's keyed cards
                                         FILES SIZE OVERLAP                     create what is missing
                                         DOCS-AFTER-CODE COVERAGE          2. runs.check(milestone)
                                         metrics                                (the `unlit check` rules)
```

**One new vertical module, `planning`** (`unlit/modules/planning/`). `xarch where
unlit/modules/planning/application/logic/structure_rule.py` answers `application/logic/ in module 'planning'`, tested
in the unit tier at `tests/modules/planning/application/logic/test_structure_rule.py`. The name says what the module
is about; `plan` alone is taken (the `plan` step of a flow, `plan_record_service`, `dry_run_plan` in `runs`). The rules
cannot live in `runs` beside `assert_card_shape`: they judge a file that has no cards yet, and `runs` is already the
largest module. They cannot live in `board`: the board knows nothing of size, files or specs.

How `planning` meets the rest (`docs/project/architecture.md`, section 6): it declares a port in its own words and an
adapter fills it.

| Port | Adapter | Over |
|---|---|---|
| `ProposalFiles` (the text of a proposal file) | `LocalProposalFiles` | `infra/files.py` (`LocalFiles`) |
| `PlanBoard` (the cards that exist; add a card; add an edge) | `BoardPlanBoard` | the `board` controller: `ShowTree`, `AddCard`, `BlockCard` |

`planning` depends on `board` only, and nothing depends on `planning`, so no group of modules depends on itself. The
apply and the shape check are two controllers (`planning`, `runs`); the command sequences them in `cli/`, as
`cli/commands/profile.py` already sequences `profile` and `workflow`. `planning` gets no port to `runs`: the command
is the only place that needs both.

No Pydantic in the module: `checks.pydantic-only-in-engine-domains` forbids it in `planning/domain/`. The types are
frozen dataclasses and the reader is a pure function.

## 5. The proposal

One JSON file, UTF-8. `unlit` takes its path as an argument and does not care where it lives; the skills keep it
beside the plan, tracked, on the docs branch.

```json
{
  "slug": "unlit-plan-v2",
  "spec": "docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md",
  "requirements": ["V1", "V2", "V3"],
  "cards": [
    {"key": "plan", "title": "unlit plan: check and apply a proposal", "description": "…", "parent": null,
     "blocked_by": []},
    {"key": "types", "title": "The proposal types", "description": "…", "parent": "plan", "blocked_by": []},
    {"key": "types-reader", "title": "planning: the proposal types and the reader", "description": "…",
     "parent": "types", "blocked_by": [],
     "files": ["unlit/modules/planning/domain/proposal.py", "tests/modules/planning/application/logic/test_read_proposal.py"],
     "est_lines": 300, "kind": "behavior", "spec_refs": ["V2"]}
  ]
}
```

Decisions:

- **A flat list, in the words of `unlit add` and `unlit block`.** This is the shape the skills already think in:
  `title`, `description`, `parent`, `blocked_by`. A card's level comes from `parent`: `null` is the milestone, a card
  under the milestone is a story, a card under a story is a subtask.
- **No implicit chain.** The order of a story's subtasks comes from their `blocked_by`, as `unlit check` requires on
  the board. The old design nested subtasks and chained them by position; the flat list keeps the file equal to the
  board, so what the check judges is what the apply creates.
- **`key`** is `[a-z][a-z0-9-]*`, at most 40 characters. It is how a card names its parent and its blockers and how an
  apply finds a card it already created. **`slug`** has the same form and names the proposal in the `Plan-Key`.
- **Subtasks carry four more fields**: `files` (every repo-relative path the card creates or changes; a `docs` card
  also names the code files it documents, see DOCS-AFTER-CODE), `est_lines` (the planner's count of the lines of code
  and tests the card changes), `kind` (`behavior`, `docs`, `config` or `refactor`) and `spec_refs` (requirement ids).
  A milestone or a story carries none of them.
- **`requirements`** lists the requirement ids of the spec, written by the planner. `unlit` does not parse the spec:
  the old design read ids out of the Markdown with a pattern, which is a card of its own and guesses. `spec` is kept
  as text and printed on the cards.
- **No `version` and no `computed` block.** The metrics are printed, not stored. A later field is added as an optional
  key; old files stay valid.
- **Approval is on the file.** The skill shows the tree, the user approves, and `unlit plan apply` takes the file as
  it is.
- The types are `CardDraft` and `Proposal` in `planning/domain/proposal.py`. A problem of the reader is a
  `ProposalProblem(path, message)`; paths look like `cards[2].files[0]`, `requirements[1]`, `slug`, and `$` for the
  whole document.

## 6. The rules

Every rule is one pure function in `planning/application/logic/`, one file per rule, from a `Proposal` to a list of
`Finding(rule, path, message)`. `judge_proposal` runs STRUCTURE first. When STRUCTURE reports, nothing else runs and
there are no metrics: every other rule walks the tree that STRUCTURE proves. Otherwise the other rules run in the
order of the table and the metrics are computed.

| Rule id | What it requires |
|---|---|
| `STRUCTURE` | Keys are unique. Exactly one card has `parent` `null` (the milestone) and it has no `blocked_by`. Every other `parent` names a card of the file; no card sits under a subtask. Every `blocked_by` entry names another card of the file, at the same level, and for a subtask in the same story. No cycle among the stories, none among a story's subtasks; the finding names the trail. Every story has at least one subtask. A story's subtasks are one chain: exactly one has no blocker, every other one is blocked by exactly one sibling, and no sibling blocks two. A subtask has `kind` and `est_lines`; a milestone or a story has none of the four subtask fields. |
| `FILES` | A subtask names at least one file. Each entry is repo-relative: not empty, POSIX separators, not absolute, no `..` or `.` segment, and no entry twice in one card. |
| `SIZE` | `est_lines` is at most 300. A subtask names at most 10 files; `__init__.py` files and files under `tests/` are not counted (section 12, Q2). The two numbers are written once, in `planning/domain/limits.py`. |
| `OVERLAP` | Two stories with no dependency path between them (neither is reached from the other over `blocked_by`) name no file in common. The finding names the two stories and the file and says: add a `blocked_by` edge between the stories or merge them. The composition root is not exempt. |
| `DOCS-AFTER-CODE` | A `docs` subtask comes after the code it names: for each file it names that a subtask of another kind also names, that subtask is earlier in the same chain or in a story the `docs` card's story is blocked by, directly or through others. |
| `COVERAGE` | Every id in `requirements` is in some subtask's `spec_refs`; a `spec_refs` entry that is not in `requirements` is a finding too. |

Decisions:

- **STRUCTURE and `unlit check` are held twice, not shared.** A module may not import another module, and
  `assert_card_shape` reads the cards of a board (`CardNode`, statuses), which a file does not have. So the shape is
  judged at the two moments it can be broken: before any card exists, by STRUCTURE on the file, and after the apply,
  by the real `unlit check` on the real cards (V12). The round trip test (V14) ties them in both directions: every
  file of its table that `plan check` accepts passes `unlit check` once applied, and every shape that `unlit check`
  refuses on a board made by hand (subtasks not chained, a card under a subtask, a story with no subtask) gives a
  STRUCTURE finding when the same shape is written as a file. A change to one side that the other does not follow
  turns that test red.
- **The chain is stricter than `unlit check`.** `unlit check` orders siblings by Kahn's algorithm and breaks a tie by
  creation time; it accepts an extra edge (the third subtask blocked by the first and the second). The file accepts
  only a plain path, so its order is unique and no tie-break has to be copied.
- **OVERLAP contradicts today's `setup-milestone` prose**, which says overlapping files are a merge-time concern and
  never a reason for an edge. The rule says the opposite on purpose: a conflict at integrate costs an agent run and
  often a person, and the planner can see the overlap before any card exists. The docs card states it (V15). In this
  repository every story that adds a port touches `unlit/bootstrap/app.py`, so the rule will serialize such stories;
  that is accepted for the first version and measured.
- **R1 and R4 of the old design are not rules.** "No `and` in a title" and "a behavior card names its tests" stay
  prose in the skills: they are judgment about words, and the tests of a card are not a field of the proposal.

## 7. The metrics

In cards, not minutes. Both are pure functions over a proposal that STRUCTURE accepted.

- **Critical path**: the longest chain of subtasks, counting the story edges. A story weighs its number of subtasks;
  the path is the heaviest chain of stories over `blocked_by`, written as the subtask keys from first to last. A tie
  keeps the chain found first in file order. No number of parallel runs finishes the milestone in fewer cards.
- **Lanes**: the largest set of stories that can run at once: the widest dependency level, where a story is in the
  first level in which all its blockers are placed. These are the levels `unlit run` dispatches
  (`runs/application/logic/story_levels.py`). Written as the story keys of that level.

`check` prints `{"critical_path": [...], "critical_cards": n, "lanes": [...], "lane_count": n}`.

## 8. The two commands

`unlit plan check PROPOSAL [--pretty]`

- accepted: `{"ok": true, "data": {"proposal": "<path>", "findings": [], "metrics": {…}}}`, exit 0;
- findings: `{"ok": false, "error": {"type": "ProposalInvalid", "message": "<n> finding(s) in <path>", "findings":
  [{"rule", "path", "message"}], "metrics": {…} or null}}`, exit 1;
- not a proposal: type `ProposalMalformed`, `problems: [{"path", "message"}]`, exit 1;
- not readable: type `ProposalUnreadable`, exit 1.

`unlit plan apply PROPOSAL [--repo-dir DIR] [--dry-run] [--pretty]`

- with `--dry-run`: `{"would_create": [{"key", "title", "parent", "blocked_by"}], "would_block": [{"key", "by"}],
  "kept": [...], "unplanned": [...]}`; nothing is written and the shape check does not run;
- without: the apply, then `runs.check` on the milestone's card id. Passed: `{"milestone_id", "created", "blocked",
  "kept", "unplanned", "check": "passed"}`, exit 0. A refusal of the shape check: the check's type and message, with
  `milestone_id` and `created`, exit 1;
- a refusal of the board half-way: type `PlanBoardRefused`, the board's message and `created` (what exists now), exit
  1. Applying again completes the rest.

Both commands use the envelope of the board commands (`show` and `fail` of `cli/terminal.py`, exit 1), because `fail`
carries the list of findings. `unlit check` itself exits 3; section 12, Q5.

## 9. The apply

- **The key.** Each card's description ends with a blank line and `Plan-Key: <slug>/<key>`, the milestone's too. The
  board contract has no key field; a trailer needs no schema change, travels with exports, and follows the `Plan-Hash`
  trailer the engine already uses on commits.
- **The text of a card.** The `description` of the file as written. A subtask's text then lists `Kind:`, `Files:` (one
  per line), `Est-Lines:` and `Spec: <spec> (<ids>)`, so the card stands alone and a later calibration finds the
  estimate on the board. The trailer is the last line.
- **Reading.** The apply reads the whole board of the repository once (`ShowTree`) and keys every card that has a
  trailer, whatever its status. A key on two cards keeps the first.
- **Planning.** A pure function turns the proposal and the keyed cards into ordered steps: the milestone, the stories
  with blockers first, then each story's subtasks in chain order. A card whose key exists is kept as it is, title and
  description included; a blocker edge the file has and the kept card lacks becomes a step.
- **Performing.** The steps run in order; each created card's board id is remembered for the cards that name it. A
  refusal of the board stops the apply; what was created stays, and the next apply creates only the rest.
- **Never.** The apply updates no card and deletes none. A card of this slug whose key the file no longer has is
  reported as `unplanned`.
- **Not covered.** The board contract does not hand out its write lock, so two applies of one file at the same moment
  can create a card twice. One apply at a time is the documented use.

## 10. Guards

- `dead-code` refuses a port that no other file of the app names. Every card that adds a port adds, in the same card,
  the service that is typed by it and the adapter that implements it.
- `dead-code` (strict) lists a file that no test of its tier reaches. Every card adds the test of each file's tier:
  unit for `domain/`, `application/logic/` and `adapters/`; integration, through the controller, for `ports/`,
  `services/`, `controller.py` and `contract/`; rendering for `cli/`.
- `scenario-coverage` asks, for each union `<Name>Result` in `contract/`, a table test
  `tests/modules/planning/application/test_<name>.py` with columns `given`, `when`, `then` and a row with an `id` per
  variant. The unions are `CheckProposalResult`, `PreviewApplyResult` and `ApplyProposalResult`.
- `stand-ins`: the two ports are read ports and no edge, so they get no fake. The tests run the real adapters: real
  files and the real board in the sandbox.
- `no-twins`, `no-duplicates`: a new type or function that a guard reports as a copy of one in another module is not
  renamed to pass. The card stops and escalates.
- A new module needs its full skeleton (`architecture.md`, section 1). The first card creates it, as milestone 1 of
  phase 03 did for `harness` (commit `48ae9e1b`): the package files and an empty `application/controller.py`.

## 11. Out of scope, and what each part costs later

| Dropped | What it was | Cost to add later |
|---|---|---|
| The planner agent in `unlit` (`unlit plan <spec>`) | A role bundle `milestone_planner`, a result model, the gate `proposal_valid` on the engine's retry, a one-phase workflow, a `draft` use case, the command, a stand-in for the agent in the acceptance tests. Needs a port `workflow -> planning` and a `save` use case that writes the file. | About 6 cards, plus 1 for `save`. Nothing here blocks it: the gate would wrap `planning.check`. PyGents stays out of `planning`. |
| Calibration (`unlit stats`) | A table `card_sizes` in `runs.db`, the measure when a walk ends `done`, a stats reader, the fit of minutes against lines, the command, and the estimator reading the fit. | About 6 cards across `runstore`, `workflow` and `cli`. `est_lines` is already on every subtask card (`Est-Lines:`), so the estimate side of the data exists from the first apply. |
| Minutes and slots | An estimator `minutes = a + b * lines`, the slot schedule (wall minutes per number of slots), the budget read from `run.max_concurrent`. | About 3 cards. Worth little before calibration: the fixed numbers were placeholders. The metrics here count cards, so minutes replace the weight of a story and nothing else changes. |
| R1, titles | No `and`, `&`, `;` in a title, length limits. | Half a card (one rule file, one test file). Stays prose in the skills. |
| R4, tests named | A behavior card names its tests, each in one of its files. | Half a card and one optional field `tests` on a subtask. Old files stay valid. |
| Reading requirement ids out of the spec | A pattern over the Markdown. | One card. Today the planner lists the ids in `requirements`. |
| Updating or deleting cards from a changed file, adopting a milestone made by hand, a key field on the board, a board lock around the apply, a CI step | | Not planned. A milestone made by hand is adopted by adding the trailer to its description with `unlit update`. |

## 12. Open questions, with the answer this spec assumes

- **Q1. 13 cards or 15?** The approved cut has 13 cards. By this plan's count two of them pass 300 lines because the
  guards make a port, its adapter, its service, the controller, the contract and their tests land together: B1 (the
  `check` use case with `judge_proposal`, about 360 lines) and B3 (the read side of the apply, about 480 lines). The
  rule SIZE would refuse both. Assumed: each splits in two, a pure half and a wired half, so the milestone has 15
  cards and the critical path is 13. The plan keeps 13 tasks; Tasks 7 and 9 have two parts, each green on its own.
- **Q2. What does "at most 10 files" count?** A use-case card in this repository touches 13 or 14 files, most of them a
  few lines (a port, a command, a result, a test rig). Assumed: SIZE counts the files of a card without `__init__.py`
  files and without files under `tests/`; lines stay the hard measure, as M09 measured lines. The alternative is a
  plain count of every file, which this plan's own cards B1, B3 and B4 would not pass.
- **Q3. Does DOCS-AFTER-CODE read `files`?** As asked, the rule follows the files a `docs` card names, so a `docs`
  card must list the code files it documents beside the pages it writes. A `docs` card that names only its pages is
  not held back by this rule. Assumed: yes, and the handover note tells the skills to list those files. The
  alternative is the old rule (a `docs` card follows every card that shares one of its `spec_refs`).
- **Q4. Is a plain path too strict for a story's subtasks?** `unlit check` also accepts extra edges among siblings.
  Assumed: the file accepts a plain path only (section 6).
- **Q5. Which exit code?** `unlit check` exits 3 on a refusal, the board commands exit 1. Assumed: 1 for both `plan`
  commands, since the brief asks only for non-zero and `fail` carries the findings.
- **Q6. Lanes as the widest level, or as the largest set of stories with no path between them?** The two differ on
  some graphs. Assumed: the widest level, because that is what a run dispatches at once.
- **Q7. A canceled or archived card with a `Plan-Key`.** Assumed: it counts as existing and is not created again; the
  shape check afterwards ignores out-of-play cards as it always does.
- **Q8. Where do the rows of the new tests go in `docs/project/engine-test-map/`?** The map lists `am` tests and
  `planning` has none. Assumed: one file with an `## Added` table, if the meta-tests accept a file without an `am`
  source; else a section of the map's `README.md`.
