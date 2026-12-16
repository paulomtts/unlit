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
