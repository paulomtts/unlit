# Guard: map rows name real tests

> What does this guard refuse, and why?

## Refuses

A row of a map under `docs/project/engine-test-map/` whose verdict is not `left` and whose `unlit` test cell names a
`tests/...py::name` (in full, by the map's alias, or by a unique file name) that does not exist: no such file, a file
that does not parse, or no function, class or method of that name in it.

## Why

The maintainer reads the map to land a milestone. A row that names a test that no longer exists says a behaviour is
proved when no test proves it, and a dead name hides that gap.

## Caught by

`tests/architecture/test_map_rows_name_real_tests.py`

## Standard

Review only.

## When it fires

The message lists every problem, one per line, as `<map>:<row line>: <reference>: <reason>`. For each, find the test
that now proves the row (from the row's `am` test, its note, and `git log -S'<old name>'`), put its name in the cell,
and keep the note true. Never drop the row's reference, never change its verdict to `left` to silence it, and never
loosen the guard. A row whose test cannot be found is a finding for the maintainer.
