# Test map: `am` `tests/store/test_projects.py`

Source: `am` at `74cc2a0`, `tests/store/test_projects.py`. Card `182836c9`.

## Findings

1. `resolve` is renamed `register`: the adapter part's `uses.never` forbids any `.resolve()` call in adapters and
   their tests. None, by design.
2. `DbProjects` takes the `SqliteClient`, not a connection, and works on the calling thread's connection: inside the
   caller's `connect()` block it joins the caller's transaction; alone, its insert is rolled back
   (`test_register_outside_a_callers_block_leaves_no_row`). Same "never commits". None, by design.
3. The tests open `runs.db` with `Migration(1, RUN_PROJECTS)` only. The real schema is `RunsDatabase`'s `SCHEMA`
   (card `37cf6efa`); joining `DbProjects` to it is [test_db.md](test_db.md) Finding 4. Closed by card `0eefeca7`.

## Where each name went

| `am` name | `unlit` place |
|---|---|
| `store/projects.py`: `resolve`, `lookup` | `unlit/modules/runstore/adapters/db_projects.py`: `DbProjects.register`, `DbProjects.lookup` |
| `store/projects.py`: `_repo_key` | inside `DbProjects`, as `str(LocalFiles.real_path(repo_dir))` |
| `store/db.py`: the `projects` DDL (`store/db.py:21-25`) | `unlit/infra/sql/tables/run_projects.py`: `RUN_PROJECTS` |
| `store/db.py`: `iso` | inline `now.isoformat()` in `DbProjects.register` (same output) |

## Tests

"moved" here allows the rename `resolve` → `register`.

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_projects_is_a_leaf_module_of_the_store_package:30` | left | | module layout is held by `xarch check --strict`, not by a test |
| `test_projects_imports_only_the_stdlib_and_store_db:39` | left | | held by the adapter part's `imports.may` and `imports.libraries` under `xarch check --strict` |
| `test_projects_never_commits_or_opens_a_transaction:66` | left | | the source scan is not carried; the behaviour is proved by `test_register_never_commits` and `test_register_outside_a_callers_block_leaves_no_row` |
| `test_resolve_creates_a_row_and_returns_its_id:84` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_register_creates_a_row_and_returns_its_id` | |
| `test_resolve_is_idempotent:93` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_register_is_idempotent_and_keeps_the_first_created_at` | |
| `test_resolve_normalises_the_path:104` | reshaped | `tests/modules/runstore/adapters/test_db_projects.py::test_spellings_of_one_folder_share_one_id` | one row per spelling |
| `test_two_directories_get_two_ids:118` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_two_folders_get_two_ids` | |
| `test_resolve_never_commits:130` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_register_never_commits` | |
| `test_lookup_is_read_only:144` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_lookup_is_read_only` | |
| `test_resolve_adopts_a_row_another_connection_inserted_first:159` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_register_adopts_a_row_another_connection_inserted_first` | |
| `test_resolve_stores_a_directory_that_does_not_exist:175` | moved | `tests/modules/runstore/adapters/test_db_projects.py::test_register_stores_a_folder_that_does_not_exist` | |
| — | added | `tests/modules/runstore/adapters/test_db_projects.py::test_register_outside_a_callers_block_leaves_no_row` | pins Finding 2 |
