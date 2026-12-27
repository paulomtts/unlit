# Test map: `am` `tests/runtime/test_state.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_state.py`, which tests `src/agent_manager/runtime/state.py`. Card
`efdcbfa8`.

## Findings

1. **That `Adoption`'s fields are runstore's `TurnFloor`'s is proved through `FloorEntry`.** `workflow` may not import
   runstore's `domain/`, and `TurnFloor` is not in runstore's `contract/`; runstore's published `FloorEntry` stands
   between them. `tests/modules/workflow/adapters/test_runstore_journal.py::test_an_adoption_has_the_floor_entrys_fields`
   pins `Adoption` against `FloorEntry`, and
   `tests/modules/runstore/adapters/test_store_run_journal.py::test_a_floor_entry_has_the_turn_floors_fields` pins
   `FloorEntry` against `TurnFloor`. Closed by card `3a6bd80f`.
2. **`RunDeps` is in `domain/`; `current_run` is in `adapters/`.** `take_adoption` is a state transition of the value,
   which is `domain/`'s litmus. `current_run`, the process-wide context variable, is no domain rule and only adapters
   read it, so it is `unlit/modules/workflow/adapters/current_run.py`, moved there by item 6 of
   `phase-03-review.md` (removed from the tree; `git show e8bf4cad:docs/project/phase-03-review.md`). None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/state.py`: `Adoption` | `unlit/modules/workflow/domain/adoption.py` |
| `runtime/state.py`: `RunDeps`, `RunDeps.take_adoption` | `unlit/modules/workflow/domain/run_state.py` |
| `runtime/state.py`: `current_run` | `unlit/modules/workflow/adapters/current_run.py` |

## Tests

`A` is `tests/modules/workflow/domain/test_adoption.py`; `R` is `tests/modules/workflow/domain/test_run_state.py`; `C` is
`tests/modules/workflow/adapters/test_current_run.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_an_adoption_is_built_from_a_turn_floor_and_is_frozen:18` | reshaped | `A::test_an_adoption_holds_a_turn_and_is_frozen` | built by its own values, not from a `TurnFloor`, and its field names are pinned instead (Finding 1) |
| `test_run_deps_start_with_no_adoption:26` | moved | `R::test_run_deps_start_with_no_adoption` | also pins the other defaults, and that `warnings` and `skipped` are not shared |
| `test_take_adoption_returns_a_match_once:30` | moved | `R::test_take_adoption_returns_a_match_once` | |
| `test_take_adoption_clears_on_a_mismatch:40` | moved | `R::test_take_adoption_clears_on_a_mismatch[the same phase on another loop is a mismatch, another phase on the same loop is a mismatch]` | the same 2 rows, each with an id |
| `test_take_adoption_with_nothing_carried_returns_none:47` | moved | `R::test_take_adoption_with_nothing_carried_returns_none` | |

## Added

- `C::test_a_task_sees_the_run_set_before_it_starts`: `current_run` is unset in a fresh context, and a task started
  after a `set` reads the value set; untested in `am`.
