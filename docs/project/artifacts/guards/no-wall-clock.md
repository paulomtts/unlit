# Guard: no wall clock in the tests

> What does this guard refuse, and why?

## Refuses

An `assert` in `tests/` (not `tests/scenario/`) that reads the wall clock (`time.monotonic()`, `time.time()`,
`time.perf_counter()`, `datetime.now()` and their kin, directly or through a name or attribute (`self.start`) set from
one by an assignment, a `for` target or a `with` target in the same function or an enclosing one, unless the enclosing one's name is rebound there as a parameter or local) or caps an `elapsed`,
`duration` or `*_seconds` value with a literal (`elapsed < 2`; a floor such as `duration > 0` is allowed), and a
`while` loop on the wall clock, anywhere outside `wait_until` in `tests/modules/runstore/wait.py`.

## Why

A budget fails on a slow or loaded machine and passes on a fast one, so it proves the machine, not the code. A deadline
loop scattered in tests hides a budget among the waits.

## Caught by

`tests/architecture/test_no_wall_clock.py`

## Standard

Review only.

## When it fires

The message lists every offence, one per line, as `<file>:<line>: assert reads the wall clock`, `<file>:<line>: assert
compares a duration with a literal budget` or `<file>:<line>: deadline loop outside wait_until`. To wait for another
thread, call `wait_until` (or a `join` or `Event.wait` with a timeout). For a budget, count the work (calls, pauses,
rows) or inject a clock (`FakeClock`, as `BusyRetry` is given one: see `docs/project/engine-test-map/README.md`
l. 303). Never loosen the guard, and never add a second exempt helper.
