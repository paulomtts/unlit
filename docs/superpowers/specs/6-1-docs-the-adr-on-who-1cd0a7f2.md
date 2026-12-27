# 6.1 docs: the ADR on who owns translators and records, and testing.md

Card `1cd0a7f2`, Plan-Key `bootstrap-untangle/adr`, requirement `R-DOCS` of the parent spec
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` (on the local branch `docs/bootstrap-untangle-spec`;
read it with `git show docs/bootstrap-untangle-spec:docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`).

## 1. Goal

An agent that is about to add a class between two modules, or a record two modules need, finds the rule and its
reasons on one short page: `docs/project/adrs/0001-modules-own-translators-and-records.md`. `docs/project/testing.md`
names the two `runs` adapters where they now live.

Inherited requirement, parent spec line 52: "`R-DOCS` | The decisions of section 4 are an ADR, and
`docs/project/testing.md` names the adapters where they now live." Where the card and the parent plan differ (the
plan's file name `0001-run-records-in-two-modules.md`, and its "D1 and D2 [...] and D3" scope), the card is right: one
decision, the file name above, D2 to D5 only as consequences.

## 2. What the code holds today (checked on this branch)

The stop condition of the card ("a translator is still in `bootstrap/`") is not met:

- `unlit/bootstrap/` holds `app.py`, `edges.py`, `main.py`, `ports.py`, `settings.py`, `migrations/` and
  `__init__.py`. Its classes are `Settings`, `Edges`, the `*Ports` dataclasses and `App`: wiring, settings and the
  schema migration. No translator.
- `unlit/modules/runs/adapters/` holds ten adapters: `board_runstore_milestone_statuses.py`, `grafo_graph_runner.py`,
  `harness_isolation_probe.py`, `harness_run_detacher.py`, `profile_run_settings.py`, `runstore_outbox_records.py`,
  `runstore_run_records.py`, `workflow_controller_steps.py`, `workflow_runs_board.py`, `workflow_subtask_walker.py`.
  `_runs` in `unlit/bootstrap/app.py` builds them.
- `unlit/modules/runstore/domain/run_config.py` (`RunConfig`, `HarnessAssignment`, `CheckConfig`) and `run_tree.py`
  (`Run`, `StoryRun`, `SubtaskRun`, `PhaseRun`, `Attempt`, `Dispatch`) are `runstore`'s records. Nothing under
  `unlit/modules/runstore/` imports `unlit.modules.runs`.
- `unlit/modules/runs/domain/models.py` and `runstore/domain/run_config.py` both import `config_dump` and
  `step_order_restored` from `unlit/kernel/logic/step_order.py`.
- `tests/modules/runs/adapters/test_runstore_run_records.py` says in its docstring that "the run records of `runs` and
  of `runstore` have the same schema and a full run survives the store and back".
- `unlit/kernel/stop.py` holds `StopSignal`.

So section 1's line of `testing.md` on `bootstrap/` (line 47: "it wires the app and holds no rule; it has no test of
its own") is right and is not changed.

## 3. Observable result

### 3.1 The new ADR

`docs/project/adrs/0001-modules-own-translators-and-records.md`:

- **Form.** First line `# ADR 0001: <title>`, as the template's `# ADR 0000: Decision title`. The template's quote line
  may be dropped. Then exactly these level-2 headings, in this order: `## Status`, `## Context`, `## Decision`,
  `## Consequences`, `## Alternatives` (`docs/project/adrs/0000-template.md`).
- **Length.** 60 lines at most (`wc -l`). Plain short sentences, in the style of `CLAUDE.md`. First reader: an agent.
- **Status.** The section's text is `Proposed.` and nothing else. The words "accepted", "approved" and "approval" do
  not appear anywhere in the file (case-insensitive). The file says nothing about what the owner decided or when.
- **Context.** Says why: `runstore` imported `runs`' records, so an adapter of `runs` over `runstore` closed an import
  cycle, and eight translators were parked in `bootstrap/` (parent spec 6.1, lines 384-389: the six classes of
  `R-MOVED`, `board_module_runs_board.py` and `board_runstore_milestone_statuses.py`).
- **Decision.** ONE decision in two parts (parent spec D1, lines 136-148):
  1. A class that translates between two modules lives in `adapters/` of the module whose port it implements, over the
     other module's controller.
  2. Each module owns the records it validates, so the provider never imports its consumer. For runs: `runs` and
     `runstore` each have their run records, with the same fields; a rule both sets need lives in `kernel/logic/`
     (today `step_order.py`).
- **Paths named**, each in backticks, each existing: `unlit/modules/runs/adapters/`,
  `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/run_config.py`,
  `unlit/modules/runstore/domain/run_tree.py`, `unlit/kernel/logic/step_order.py`, `unlit/bootstrap/`,
  `tests/modules/runs/adapters/test_runstore_run_records.py`. Any class name used (`RunstoreRunRecords`,
  `WorkflowSubtaskWalker`, `WorkflowSteps`, `AgentPhases`, `StopSignal`, `Run`, `RunConfig`) exists in the code.
- **Consequences.** One sentence each, named as consequences and not as decisions:
  - A new field is added to both record sets, and the schema test fails until it is (D1, lines 170-171).
  - `runs` reaches the board through `workflow`'s use cases (D2, lines 179-185).
  - `StopSignal` stays in `kernel/`, where the tests of three modules may import it (D3, lines 206-226).
  - The agent phases reach `runs` through `WorkflowSteps` (D4, lines 228-232).
  - The adapters' unit tests use a private stub of the provider's controller (D5, lines 241-250).
- **Alternatives**, each with why it was rejected (D1, lines 150-166):
  - One record set in `kernel/`: the records carry business meaning, which `kernel/`'s litmus sends to the owning
    module; `Status` needs `canonical_status` from `kernel/logic/` and `kernel/` may import nothing; one module's
    records in `kernel/` is parking.
  - A narrow store schema with an opaque config: it changes behaviour on stored data. `runstore` reads
    `config["isolation_warning"]` and `config["story_id"]`, relies on `RunConfig` to fill the keys an old row lacks,
    and would stop refusing an unknown config key.
  - Record classes handed to `runstore` by `bootstrap/`: the protocols are a third statement of the same fields, no
    gate type-checks them, and `bootstrap/` would choose what validates the store's rows.
  - Leaving the translators in `bootstrap/`: `bootstrap/` wires and holds no rule; a translator implements one module's
    port, so its place is that module's `adapters/`. It is the state this decision ends.

Where the code differs from the parent spec, the ADR says what the code does. Checked: it does not differ on any point
the ADR names (section 2).

### 3.2 `docs/project/testing.md`

- Section 6, the table row whose first cell is "`unlit`'s own code (another module's controller, a service, the graph
  runner)" (line 249): the Examples cell keeps its three names and says that `WorkflowSubtaskWalker` and
  `RunstoreRunRecords` are adapters of `runs`, in `unlit/modules/runs/adapters/`. `BoardModuleBoard` stays as it is
  (it is `workflow`'s, `unlit/modules/workflow/adapters/board_module_board.py`). No other cell of the table changes.
- Section 1, line 47: unchanged (section 2 of this spec).
- No other line of `testing.md` changes.

### 3.3 Error paths

There is no runtime behaviour. The failure modes are document faults, each caught by a check of section 4:

- a path or class name that does not exist (an agent following the ADR is sent nowhere);
- a status other than `Proposed`, or any word of approval;
- a second decision stated as a decision (D2-D5 as rules instead of one-sentence consequences);
- a page longer than 60 lines;
- a broken markdown table row in `testing.md` (wrong number of `|` cells), which renders the table wrong.

## 4. Proof

The card has no code and no test; nothing is added to `tests/`. Its proof is a set of read-only checks the planner puts
in the plan and the verify step can repeat, plus the three gates.

| # | Check | Tier, and why |
|---|---|---|
| 1 | Every backticked full path in the ADR (one that starts with `unlit/` or `tests/`) exists; short ring names such as `kernel/` or `adapters/` are not paths and are not checked | none (a shell check in the plan): the card forbids files under `tests/`, and a doc-link guard would be a new guard in `tests/architecture/`, which is out of bounds |
| 2 | Every class name in the ADR is defined: `grep -rn 'class <Name>\b' unlit/` answers for each | none, same reason |
| 3 | `wc -l <adr>` is 60 or less | none, same reason |
| 4 | `grep -n '^## ' <adr>` prints Status, Context, Decision, Consequences, Alternatives in that order, and `head -1` starts with `# ADR 0001: ` | none, same reason |
| 5 | The line after `## Status` (blank lines skipped) is `Proposed.`; `grep -inE 'accept|approv' <adr>` prints nothing | none, same reason |
| 6 | `git diff --stat` touches only the ADR and `docs/project/testing.md` (the spec and plan files under `docs/superpowers/` aside) | none, same reason |
| 7 | The edited table row of `testing.md` has the same number of `|` as the header row of that table | none, same reason |
| 8 | `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` are green | the existing gates (CLAUDE.md, "Gates"); run by the verify step, not by the implementer |

## 5. Out of scope

- `docs/roadmap.html` (the owner's), `docs/project/architecture.md`, a second ADR.
- Any file under `unlit/` or `tests/`; `architecture/unlit/unlit.yaml`, `ruff.toml`, `pyproject.toml`,
  `tests/recordings/`.
- D2-D5 as decisions of their own; the owner's open question on `StopSignal` (parent spec section 12).
- Sibling cards of story 6 and the code stories S1-S5: the records, the moved adapters and their tests are already in
  the code.

## 6. Stop conditions

Stop and say so if a translator class is found in `unlit/bootstrap/`, if `unlit/modules/runstore/` imports
`unlit.modules.runs`, or if any path of 3.1 does not exist. None holds on this branch.

## 7. Reference draft of the ADR (for the planner; the plan may tighten wording, not drop content)

```markdown
# ADR 0001: Modules own their translators and their records

## Status

Proposed.

## Context

`runstore` imported the run records of `runs`. So an adapter of `runs` over `runstore` closed an import cycle.
To break it, eight classes that translate between two modules were parked in `bootstrap/`.
`bootstrap/` wires the app and holds no rule. A translator holds one: how one module's answers become another's.

## Decision

A class that translates between two modules lives in `adapters/` of the module whose port it implements.
It calls the other module's controller.
Each module owns the records it validates. The provider never imports its consumer.

For runs, `runs` and `runstore` each have their run records, with the same fields:

- `runs`: `unlit/modules/runs/domain/models.py`.
- `runstore`: `unlit/modules/runstore/domain/run_config.py` and `run_tree.py`.
- A rule both sets need lives in `kernel/logic/`: `unlit/kernel/logic/step_order.py`.
- The adapters of `runs` are in `unlit/modules/runs/adapters/`, for example `RunstoreRunRecords`.
- `unlit/bootstrap/` builds them and translates nothing.
- `tests/modules/runs/adapters/test_runstore_run_records.py` holds the two sets together.

## Consequences

- A new field is added to both record sets; the schema test fails until it is.
- `runs` reaches the board through `workflow`'s use cases.
- `StopSignal` stays in `kernel/`, where the tests of three modules may import it.
- The agent phases reach `runs` through `WorkflowSteps`.
- The adapters' unit tests use a private stub of the provider's controller.

## Alternatives

- One record set in `kernel/`. Rejected: the records carry business meaning, which belongs to the owning module.
  `Status` needs `canonical_status` from `kernel/logic/`, and `kernel/` may import nothing.
  One module's records in `kernel/` is parking.
- A narrow store schema with an opaque config. Rejected: it changes behaviour on stored data.
  `runstore` reads `config["isolation_warning"]` and `config["story_id"]`, relies on `RunConfig` to fill keys an
  old row lacks, and would stop refusing an unknown key.
- Record classes handed to `runstore` by `bootstrap/`. Rejected: the protocols are a third statement of the same
  fields, no gate type-checks them, and `bootstrap/` would choose what validates the store's rows.
- Leaving the translators in `bootstrap/`. Rejected: it is the state this decision ends.
```

The `testing.md` row after the edit (one line, as the table needs):

```markdown
| `unlit`'s own code (another module's controller, a service, the graph runner) | the production adapter over the real thing | `WorkflowSubtaskWalker`, `RunstoreRunRecords` (adapters of `runs`, in `unlit/modules/runs/adapters/`), `BoardModuleBoard` |
```

## 8. Hand-off to the planner

One task: write the ADR and edit the row, then run checks 1-7 of section 4; the gates run in the verify step. Est-Lines
0 of code. Never `git commit` in the spec step; the plan's commit step is for the executor and needs the `Plan-Hash`
trailer the workflow adds.
