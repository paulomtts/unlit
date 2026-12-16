# Guard: every fake is an edge or is listed as still to remove

> What does this guard refuse, and why?

## Refuses

A top-level `Fake*` class in `tests/fakes/` that is not an edge (`EDGES`) and not listed as still to remove (a
`LEGACY_*` tuple); a listed name whose class is gone; a name listed twice; a `Mock(spec=...)` in
`tests/modules/*/application/` whose spec is not `Reexec` (`EDGE_MOCKS`) or listed in `LEGACY_MOCKS`; and a name in
`LEGACY_MOCKS` that no application test mocks any more.

## Why

Tests run real code and fake only the edges: the outside world, that is child processes and the `claude` CLI, `git`,
the clock and sleeping, and random ids. A fake of `unlit`'s own code, of disk or of SQLite proves the fake, not the
code, and drifts from the real adapter unnoticed.

## Caught by

`tests/architecture/test_fakes_are_edges.py`

## Standard

Review only.

## When it fires

- `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove`, "Extra items in the left set": a new fake. Write the
  test over the real adapter built by `bootstrap/` instead. Never add a fake for own code, disk or SQLite, and never
  add a name to `EDGES` or to a `LEGACY_*` tuple.
- The same test, "Extra items in the right set": a listed fake whose class is gone. Delete its name from its `LEGACY_*`
  tuple in the same commit that deletes the class.
- `test_no_fake_is_listed_twice`: delete the second listing.
- `test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move`: a new mock of a port. Run the real
  adapter instead; never add a name to `EDGE_MOCKS` or `LEGACY_MOCKS`. A spec shown in quotes or as an expression is a
  `spec=` that is not a class name: pass the class.
- `test_every_mock_listed_as_still_to_move_is_still_mocked`: the last mock of a port is gone. Delete its name from
  `LEGACY_MOCKS` in the same commit.

The `LEGACY_*` tuples and `LEGACY_MOCKS` only shrink. The milestone's last task deletes them, with
`test_no_fake_is_listed_twice` and `test_every_mock_listed_as_still_to_move_is_still_mocked`. Never loosen the guard.
