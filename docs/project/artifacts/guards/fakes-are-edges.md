# Guard: every fake is an edge

> What does this guard refuse, and why?

## Refuses

A top-level `Fake*` class in `tests/fakes/` that is not an edge (`EDGES`) or the edge bundle (`BUNDLES`); an edge whose
class is gone; and a `Mock(spec=...)` in `tests/modules/*/application/` whose spec is not `Reexec` (`EDGE_MOCKS`).

## Why

Tests run real code and fake only the edges: the outside world, that is child processes and the `claude` CLI, `git`,
the clock and sleeping, and random ids. A fake of `unlit`'s own code, of disk or of SQLite proves the fake, not the
code, and drifts from the real adapter unnoticed.

## Caught by

`tests/architecture/test_fakes_are_edges.py`

## Standard

Review only.

## When it fires

- `test_every_fake_is_an_edge`, "Extra items in the left set": a new fake. Write the test over the real adapter built
  by `bootstrap/` instead. Never add a fake for own code, disk or SQLite, and never add a name to `EDGES`.
- The same test, "Extra items in the right set": an edge fake whose class is gone. Restore it; the edge list is fixed.
- `test_an_integration_test_mocks_only_a_fire_only_edge`: a new mock of a port. Run the real adapter instead; never add
  a name to `EDGE_MOCKS`. A spec shown in quotes or as an expression is a `spec=` that is not a class name: pass the
  class.

Never loosen the guard.
