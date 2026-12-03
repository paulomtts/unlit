# Test map: `am` `tests/runtime/test_context.py`

Source: `am` at `74cc2a0`, `tests/runtime/test_context.py`, which tests `src/agent_manager/runtime/context.py`. Card
`efdcbfa8`.

## Findings

1. **A `$model` tag names `unlit`'s module path.** The tag of an `ExploreResult` is
   `unlit.modules.workflow.domain.results:ExploreResult`, not `am`'s, so a checkpoint `unlit` writes differs in text
   from one `am` wrote, and `unlit` cannot decode a model `am` tagged. Milestone 5: a replay that compares stored
   checkpoint state expects `unlit` module paths.
2. **`decode` imports nothing.** A `$model` tag is looked up among the modules already loaded, so a checkpoint cannot
   make the engine import a module; a model whose module the engine has not loaded is refused
   ([engine-deviations.md](../engine-deviations.md#a-model-tag-that-names-no-loaded-model-is-an-engineerror)). None,
   by design.
3. **The codec and the pool helpers are static methods of `ContextCodec` and `PoolCodec`.** A file of `domain/` or
   `adapters/` defines classes, never a public function at the top level (`parts.domain.holds`,
   `parts.adapters.holds`). None, by design.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `runtime/context.py`: `encode`, `decode` | `ContextCodec.encode`, `ContextCodec.decode` (and `ContextCodec.model`, the tag lookup) in `unlit/modules/workflow/domain/context_codec.py` |
| `runtime/context.py`: `SUBTASK`, `SKIPPED`, `seed_item`, `binding_table` | `SUBTASK`, `SKIPPED`, `PoolCodec.seed_item`, `PoolCodec.binding_table` in `unlit/modules/workflow/adapters/pool_codec.py` |

## Tests

`C` is `tests/modules/workflow/domain/test_context_codec.py`; `P` is `tests/modules/workflow/adapters/test_pool_codec.py`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_round_trip_through_json:17` | moved | `C::test_round_trip_through_json` | |
| `test_binding_table_rebuilds_seed_results_and_feedback:36` | moved | `P::test_binding_table_rebuilds_seed_results_and_feedback` | a plain test that runs its body with `asyncio.run` |
| `test_binding_table_excludes_the_skipped_item:64` | moved | `P::test_binding_table_excludes_the_skipped_item` | a plain test that runs its body with `asyncio.run` |
| `test_binding_table_ignores_non_mapping_queue_items:76` | moved | `P::test_binding_table_ignores_non_mapping_queue_items` | a plain test that runs its body with `asyncio.run` |
| `test_seed_item_is_the_reserved_subtask_item:87` | moved | `P::test_seed_item_is_the_reserved_subtask_item` | |
| `test_only_runtime_imports_pygents:95` | left | — | held by `xarch check --strict`'s `pygents-only-in-workflow` check (`architecture/unlit/unlit.yaml:393`) |

## Added

- `C::test_encode_tags_each_non_json_type`: the exact tag of each non-JSON type, a model dumped by field name, a tuple
  as a list and a non-`str` key as its `str`; untested in `am`.
- `C::test_decode_leaves_plain_json_alone`: scalars, `None` and untagged nested dicts and lists decode to themselves.
- `C::test_a_model_nested_in_a_class_round_trips_by_its_dotted_qualname`: a tag's qualname is walked part by part, so
  a model declared inside a class round-trips; untested in `am`.
- `C::test_a_strict_model_with_path_datetime_and_tuple_fields_round_trips`: the pin of
  [A model is decoded in JSON mode](../engine-deviations.md#a-model-is-decoded-in-json-mode).
- `C::test_decode_refuses_a_tag_that_names_no_model`: the pin of
  [A model tag that names no loaded model is an `EngineError`](../engine-deviations.md#a-model-tag-that-names-no-loaded-model-is-an-engineerror).
- `C::test_decode_lets_invalid_model_data_fail_validation`: a tag that names a model whose data does not validate raises
  pydantic's `ValidationError`.
- `P::test_a_pooled_result_under_a_reserved_key_never_replaces_the_seed`: the rule `am`'s docstring states and no `am`
  test proves.
- `P::test_binding_table_without_a_seed_raises_key_error`: a pool without the `SUBTASK` item raises `KeyError`.
