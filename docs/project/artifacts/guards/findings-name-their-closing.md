# Guard: findings name their closing

> What does this guard refuse, and why?

## Refuses

A findings entry of a map under `docs/project/engine-test-map/` (a numbered or `- ` item of a `## Findings` or
`## Milestone N: findings` section, each heading optionally followed by a parenthesis, `### Milestone-wide findings`
included) whose last sentence is none of the five closings: ``Closed by card `<id>` ``, `Closed by ...` ending in a link
to `engine-deviations.md`, `Milestone 3`, `4` or `5` (or `Milestones 3 and 5`), `Milestone N, the maintainer's call`,
or `None, by design`; and a map with no findings section. The closing must open the last sentence and end at the end of
it or at a `.`, `,`, `:`, `;` or ` (`, so `Milestone 4 will not fix this.` is refused; links to other maps may follow
it.

## Limit

``Closed by card `<id>` `` is checked for its shape (eight hex digits), not for the card's existence. A test cannot
check it deterministically: the `Card` column of `engine-test-map/README.md` names only the card that built each map,
not every card a finding cites, and CI checks out one commit, so `git log` cannot list the cards. The reviewer of a
map checks each card id against the board.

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
