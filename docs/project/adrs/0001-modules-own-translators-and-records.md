# ADR 0001: Modules own their translators and their records

## Status

Accepted by the owner on 2026-12-27.

## Context

`runstore` imported the run records of `runs`. So an adapter of `runs` over `runstore` closed an import cycle.
To break it, eight classes that translate between two modules were parked in `bootstrap/`.
`bootstrap/` wires the app and holds no rule. A translator holds one: how one module's answers become another's.

## Decision

A class that translates between two modules lives in `adapters/` of the module whose port it implements.
It calls the other module's controller.
Each module owns the records it validates. The provider never imports its consumer.

For runs, `runs` and `runstore` each have their run records, with the same fields:

- `runs`: `Run` and `RunConfig` in `unlit/modules/runs/domain/models.py`.
- `runstore`: `RunConfig` in `unlit/modules/runstore/domain/run_config.py`, `Run` in
  `unlit/modules/runstore/domain/run_tree.py`.
- A rule both sets need lives in `kernel/logic/`: `unlit/kernel/logic/step_order.py`.
- The adapters of `runs` are in `unlit/modules/runs/adapters/`, for example `RunstoreRunRecords` and
  `WorkflowSubtaskWalker`.
- `unlit/bootstrap/` builds them and translates nothing.
- `tests/modules/runs/adapters/test_runstore_run_records.py` holds the two sets together.

## Consequences

- A new field is added to both record sets; the schema test fails until it is.
- `runs` reaches the board through `workflow`'s use cases.
- `StopSignal` stays in `kernel/`, the one part the tests of `runs`, `runstore`, `workflow` and `harness` may all import.
- The agent phases (`AgentPhases`) reach `runs` through `WorkflowSteps`.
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
- Leaving the translators in `bootstrap/`. Rejected: `bootstrap/` wires and holds no rule, and a translator implements
  one module's port, so its place is that module's `adapters/`. It is the state this decision ends.
