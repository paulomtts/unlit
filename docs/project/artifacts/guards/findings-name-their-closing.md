# Guard: findings name their closing

> What does this guard refuse, and why?

## Refuses

A findings entry of a map under `docs/project/engine-test-map/` (a numbered or `- ` item of a `## Findings` or
`## Milestone N: findings` section, `### Milestone-wide findings` included) whose last sentence is none of the five
closings: ``Closed by card `<id>` ``, `Closed by ...` with a link to `engine-deviations.md`, `Milestone 3`, `4` or `5`
(or `Milestones ...`), `Milestone N, the maintainer's call`, or `None, by design`; and a map with no findings section.

## Why

The maintainer lands a milestone from the findings. An entry that names nothing that closes it is a gap no one owns:
no card proves it, no later milestone is told to, and no choice is recorded.

## Caught by

`tests/architecture/test_findings_name_their_closing.py`

## Standard

Review only.

## When it fires

The message lists every problem, one per line, as `<map>:<entry line>: finding names no closing` or `<map>: no
Findings section`. Give each entry its true closing, in this order: the closing of its `README.md` mirror (the entry
linking `[<map>, Finding N]`); else the closing its own words give (a card it names as closing it, a milestone it says
brings the code, a fixed `am` defect listed in `docs/project/engine-deviations.md`, a recorded choice or fact as `None,
by design`); else the map's milestone and the maintainer's call. Never write a closing the entry does not support to
silence the guard, and never loosen the guard.
