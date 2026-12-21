# RC.77 guard: every fake is an edge — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `FakeBoardPort` and every `LEGACY_*` tuple are gone, and the guard `test_fakes_are_edges.py` has its final form:
every fake is an edge.

**Architecture:** the earlier cards moved every test onto real code, so `tests/fakes/fake_board_port.py` has no user. The
guard loses its lists of fakes and mocks still to remove first, which turns it red on `FakeBoardPort`; deleting the file
turns it green. The guard's write-up changes in the same commit.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card (`25fc6c2a`), summarized below, is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections
4 and 6) and `git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story H, Task 77).

## The card

Deliverable: `FakeBoardPort` and every `LEGACY_*` tuple gone; the guard's final form.

1. `grep -rlw FakeBoardPort tests` names only `tests/fakes/`. A user left is a batch task not finished: stop and report it.
   (`tests/architecture/test_fakes_are_edges.py` also names it, in `LEGACY_SHARED`; that listing is no user.)
2. Delete `tests/fakes/fake_board_port.py`. In the guard, delete every `LEGACY_*` tuple and `LEGACY_MOCKS`. The tests
   become `test_every_fake_is_an_edge` and `test_an_integration_test_mocks_only_a_fire_only_edge`;
   `test_no_fake_is_listed_twice` goes with the tuples it read.
3. `tests/fakes/` holds the ten edge fakes, `edges.py`, `scripted_agent.py` and `__init__.py`; no
   `tests/modules/*/application/ports/` is left.
4. The three gates are green; the commit is `guard: every fake is an edge`.

Out of scope: the other documents (Task 78), timing (Task 79).

**Where the code differs from the card, and wins:**

- The card writes `assert fake_classes() == set(EDGES)`. `tests/fakes/edges.py` holds the class `FakeEdges`, the bundle of
  the edge fakes, which the milestone's spec itself names (section 5.3). It is no edge, and the guard lists it in `BUNDLES`
  and checks its fields in `test_the_edge_bundle_holds_only_edges`. The assertion is therefore
  `fake_classes() == set(EDGES) | set(BUNDLES)`, and `BUNDLES` and its tests stay as they are.
- The guard also has `test_every_mock_listed_as_still_to_move_is_still_mocked`, which the card does not name. It reads only
  `LEGACY_MOCKS`, so it goes with it.

The whole change except the write-up and the commit was made in this worktree before the plan was written, then undone. The
outputs of Steps 3, 5 and 6 are the ones seen; `ruff check` and `xarch check --strict` were clean, and the whole suite
collected without an error. The whole suite was not run to its end: on a busy machine it was stopped at 47 % after 20
minutes, with no failure until then. The verify step is its first full run.

## Global Constraints

- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; tool directives stay. Docstrings state the contract only.
- `tests/scenario/` and `tests/soak/` are not edited. `architecture/unlit/unlit.yaml` and
  `tests/architecture/test_rules.py` are not edited. `guards.dead-code.known` is not extended.
- No guard, gate or existing test is loosened. No name is added to `EDGES`, `BUNDLES` or `EDGE_MOCKS`. No fake is added.
- A test id that goes is named in the commit body under `Dropped:`.
- The repository is public: no private project name, no personal path, no personal detail.
- Push nothing; start no `unlit` run. Never use `pkill`, `killall` or `kill` with a pattern.

## Review Focus

1. A new `Fake*` class for `unlit`'s own code in `tests/fakes/`: the guard must fail and name it. Pinned by
   `test_every_fake_is_an_edge`; Step 6 shows it.
2. A `Mock(spec=...)` of a port other than `Reexec` in an application test: the guard must fail and name it. Pinned by
   `test_an_integration_test_mocks_only_a_fire_only_edge`; Step 6 shows it. No application test mocks by `spec=` today, so
   this test compares an empty set: the probe is the only sight of it failing.
3. An edge of `EDGES` whose class is renamed or deleted: the guard must fail, so the list cannot go stale. Pinned by the
   equality in `test_every_fake_is_an_edge` (`==`, never `<=`); Step 6 shows it.
4. A fake of own code carried in by the bundle: pinned by the existing `test_the_edge_bundle_holds_only_edges`, not edited.
5. A test that still imports the deleted module: its file fails at collection. Pinned by the whole suite, which the verify step runs.

## File Structure

| File | Change |
|---|---|
| `tests/architecture/test_fakes_are_edges.py` | the `LEGACY_*` tuples, `legacy()` and the two tests that only read them go; two tests take their final name and form |
| `tests/fakes/fake_board_port.py` | deleted |
| `docs/project/artifacts/guards/fakes-are-edges.md` | rewritten for the final form |

---

### Task 1: The guard's final form

**Files:**
- Modify: `tests/architecture/test_fakes_are_edges.py`
- Delete: `tests/fakes/fake_board_port.py`
- Modify: `docs/project/artifacts/guards/fakes-are-edges.md`

**Interfaces:**
- Consumes: nothing.
- Produces: the module-level tuples `EDGES`, `BUNDLES`, `EDGE_MOCKS`; `fake_classes() -> set[str]`;
  `mocked_specs() -> set[str]`; the tests `test_every_fake_is_an_edge` and
  `test_an_integration_test_mocks_only_a_fire_only_edge`.

- [ ] **Step 1: See that no test uses the fake**

Run: `grep -rlwE "FakeBoardPort|fake_board_port" tests --include='*.py'`

Expected, in any order, exactly:

```
tests/fakes/fake_board_port.py
tests/architecture/test_fakes_are_edges.py
```

Any other file is a batch task not finished: stop and report it.

- [ ] **Step 2: Put the guard in its final form**

In `tests/architecture/test_fakes_are_edges.py`, make these five edits. Everything else in the file stays.

(a) Replace the module docstring (lines 1-2) with:

```python
"""Guard: every `Fake*` class in `tests/fakes/` is an edge or a bundle of edges only, and an integration test mocks by
`spec=` only the fire-only edge `Reexec`."""
```

(b) Delete everything from `LEGACY_RUNS = ()` to the closing `)` of `_LEGACY_TUPLES`, except `EDGE_MOCKS`. What stands
between the end of `EDGES` and `def _top_level_fakes` is then exactly:

```python

BUNDLES = ("FakeEdges",)

EDGE_MOCKS = ("Reexec",)


```

(c) Delete the function `legacy`:

```python
def legacy() -> set[str]:
    """Every fake listed as still to remove, across the `LEGACY_*` tuples."""
    return {name for names in _LEGACY_TUPLES for name in names}
```

(d) Delete these four tests:

```python
def test_every_fake_is_an_edge_or_is_listed_as_still_to_remove():
    assert fake_classes() == set(EDGES) | legacy() | set(BUNDLES)


def test_no_fake_is_listed_twice():
    listed = [name for names in (EDGES, BUNDLES, *_LEGACY_TUPLES) for name in names]
    assert [name for name in listed if listed.count(name) > 1] == []


def test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move():
    assert mocked_specs() - set(EDGE_MOCKS) - set(LEGACY_MOCKS) == set()


def test_every_mock_listed_as_still_to_move_is_still_mocked():
    assert set(LEGACY_MOCKS) - mocked_specs() == set()
```

(e) In their place, between `mocked_specs` and the parametrized `test_a_top_level_fake_class_is_found`, write:

```python
def test_every_fake_is_an_edge():
    assert fake_classes() == set(EDGES) | set(BUNDLES)


def test_an_integration_test_mocks_only_a_fire_only_edge():
    assert mocked_specs() <= set(EDGE_MOCKS)
```

Run: `grep -niE "legacy|still to" tests/architecture/test_fakes_are_edges.py`
Expected: no output.

- [ ] **Step 3: See the guard fail on the fake that is left**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py`

Expected: `1 failed, 16 passed`; `test_every_fake_is_an_edge` fails with

```
E         Extra items in the left set:
E         'FakeBoardPort'
```

- [ ] **Step 4: Delete the fake**

```bash
git rm tests/fakes/fake_board_port.py
```

- [ ] **Step 5: See the guard pass**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: `17 passed`.

- [ ] **Step 6: See the guard catch what it must refuse**

Each probe is undone by its own last command. Run them one at a time.

A fake of own code:

```bash
printf 'class FakeCardRepo:\n    pass\n' > tests/fakes/fake_card_repo.py
uv run pytest -q tests/architecture/test_fakes_are_edges.py
rm tests/fakes/fake_card_repo.py
```

Expected: `1 failed, 16 passed`; `test_every_fake_is_an_edge`, extra item in the left set `'FakeCardRepo'`.

A mock of a port that is not `Reexec`:

```bash
printf 'from unittest.mock import Mock\n\nMock(spec=GitPort)\n' > tests/modules/runs/application/probe_mock.py
uv run pytest -q tests/architecture/test_fakes_are_edges.py
rm tests/modules/runs/application/probe_mock.py
```

Expected: `1 failed, 16 passed`; `test_an_integration_test_mocks_only_a_fire_only_edge`, with
`assert {'GitPort'} <= {'Reexec'}`.

An edge whose class is gone:

```bash
sed -i 's/^class FakePolls/class GonePolls/' tests/fakes/fake_polls.py
uv run pytest -q tests/architecture/test_fakes_are_edges.py
git checkout -- tests/fakes/fake_polls.py
```

Expected: `1 failed, 16 passed`; `test_every_fake_is_an_edge`, extra item in the right set `'FakePolls'`.

Then run: `git status --short`
Expected, exactly:

```
 M tests/architecture/test_fakes_are_edges.py
D  tests/fakes/fake_board_port.py
```

- [ ] **Step 7: Rewrite the guard's write-up**

Replace the whole of `docs/project/artifacts/guards/fakes-are-edges.md` with:

```markdown
# Guard: every fake is an edge

> What does this guard refuse, and why?

## Refuses

A top-level `Fake*` class in `tests/fakes/` that is neither an edge (`EDGES`) nor the bundle that hands the edges to
`bootstrap/` (`BUNDLES`); a name in `EDGES` or `BUNDLES` whose class is gone; a field of the bundle that is not an edge;
and a `Mock(spec=...)` in `tests/modules/*/application/` whose spec is not the fire-only edge `Reexec` (`EDGE_MOCKS`).

## Why

Tests run real code and fake only the edges: the outside world, that is child processes and the `claude` CLI, `git`,
the clock and sleeping, and random ids. A fake of `unlit`'s own code, of disk or of SQLite proves the fake, not the
code, and drifts from the real adapter unnoticed.

## Caught by

`tests/architecture/test_fakes_are_edges.py`

## Standard

Review only.

## When it fires

- `test_every_fake_is_an_edge`, "Extra items in the left set": a new fake. Write the test over the real adapter built by
  `bootstrap/` instead. Never add a fake for own code, disk or SQLite, and never add its name to `EDGES` or `BUNDLES`.
- The same test, "Extra items in the right set": an edge fake was renamed or deleted. Give the class its name back. When
  the edge's port itself is gone, delete the name from `EDGES` in the same commit.
- `test_the_edge_bundle_holds_only_edges`: a field of `FakeEdges` is not an edge fake, the `git` port or a mock. Take the
  field out: `bootstrap/` builds the real thing.
- `test_an_integration_test_mocks_only_a_fire_only_edge`: a mock of a port that is not a fire-only edge. Run the real
  adapter instead; never add a name to `EDGE_MOCKS`. A spec shown in quotes or as an expression is a `spec=` that is not
  a class name: pass the class.

Never loosen the guard.
```

- [ ] **Step 8: Check the folders, then run the gates**

Run: `ls tests/fakes`
Expected (`__pycache__` aside), thirteen files: `__init__.py`, `edges.py`, `fake_clock.py`, `fake_command_runner.py`,
`fake_detacher.py`, `fake_git.py`, `fake_id_source.py`, `fake_polls.py`, `fake_probe_runner.py`, `fake_process_launcher.py`,
`fake_processes.py`, `fake_sleeper.py`, `scripted_agent.py`.

Run: `find tests/modules -path '*application/ports*'`
Expected: no output.

Run: `grep -rlwE "FakeBoardPort|fake_board_port" tests --include='*.py'`
Expected: no output.

Run the architecture tests and the two other gates. Do not run the whole suite here: it takes twenty minutes or more on a
busy machine, longer than this step's limit, and the verify step runs it after review.

```bash
uv run pytest -q tests/architecture
uv run ruff check
uv run xarch check --strict
```

Expected: no failure; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

The pages of `docs/project/engine-test-map/` that still name `FakeBoardPort` (`README.md`, `test_board.md`,
`test_fake_board.md`, `test_rollup.md`) are Task 78's: leave them. No row of the map names a test this card renames or
removes. `git rm` staged the deletion in Step 4, so `git add` does not name that file.

```bash
git add tests/architecture/test_fakes_are_edges.py docs/project/artifacts/guards/fakes-are-edges.md
git commit -F - <<'MSG'
guard: every fake is an edge

FakeBoardPort has no user left and is deleted, and the guard's lists of fakes and mocks still to remove go with it.
BUNDLES stays: FakeEdges, the bundle of the edge fakes, is a Fake* class and no edge, so the guard compares the classes
with EDGES and BUNDLES where the plan wrote EDGES alone.

Dropped (tests/architecture/test_fakes_are_edges.py):
- test_every_fake_is_an_edge_or_is_listed_as_still_to_remove: moved to test_every_fake_is_an_edge
- test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move: moved to
  test_an_integration_test_mocks_only_a_fire_only_edge
- test_no_fake_is_listed_twice: read only the deleted tuples
- test_every_mock_listed_as_still_to_move_is_still_mocked: read only the deleted LEGACY_MOCKS

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

Run: `git status --short`
Expected: no output.
