# Parity run: `unlit` drives a milestone of its own

Roadmap item 4.1, run on 2026-12-07 under `docs/superpowers/specs/2026-12-07-phase-04-parity-run-design.md`.
**Result: passed.** `unlit` drove the milestone `M05.1 card-shape rules` from cards to `m051-integrate`, with no
escalation and no card finished by hand.

## What ran

- Installed: `unlit` 0.1.0 at commit `0542221`, in a private environment on one session's `PATH`. `brd` and `am` stayed
  installed beside it.
- Board: this repository's `brd` board, imported (209 cards, 186 comments), then the milestone's 3 stories and 6 cards
  added with `unlit`.
- Base branch: `m051-spec`, which is `dev` at `0542221` plus the specs. Prefix `m051`. Harness `claude`, isolation
  `bwrap`, the three gates as `--verify`.
- One card alone first: run `20261207T114451Z-a4e4a317`, `done` in 17 minutes, every phase on its first attempt. It was
  the first time `unlit` started a real `claude`.
- The milestone: run `20261207T120209Z-92315a52`, two lanes, about 1 hour 50 minutes, `done`. Paused on purpose at card
  05.1.2.1's `plan` and resumed with the three gates.

## The criteria

| # | Criterion | Result and evidence |
|---|---|---|
| 1 | The import lost nothing | Met. `unlit export` equals the `brd` snapshot in `cards`, `issues`, `documents`, `comments`, `tags`, `refs` and the project entry; the two `tree` outputs are identical |
| 2 | The milestone ended `done` under `unlit` alone | Met. Every card, story and the milestone is `done`; each subtask has one `unlit` comment with an `unlit-key:` line, the milestone one for the pause and one for the end |
| 3 | Git is as the engine's source would leave it | Met. `m051/task-*` stacked in card order, `m051/base-2bedc329` holds both blockers' tips, `m051-integrate` holds the three stories, `dev` was not moved |
| 4 | The gates and the scenario tier pass and the audit is clean after its fixes | Met. 13,036 tests, `ruff`, `xarch check --strict`, 2,482 scenario tests. Audit: 3 findings confirmed (1 README sentence, 2 duplicated tests), 1 refuted, none unverified; fixed in `d920e6a`, 13,020 tests |
| 5 | Frozen envelope, exit codes and events | Met on what was run: `run`, `status`, `runs`, `events`, `watch`, `pause`, `resume`; events in `gseq` order, 8 of the ten kinds seen; `status` reported no mismatch with the store |
| 6 | The pause and resume repeated no finished phase and lost none | Met. The run parked before `validate_plan` with its lease and claims released; the resume started there. No phase finished twice, none started without finishing |
| 7 | `brd` and `am` are as they were | Met. Their binaries are unchanged, the milestone's cards are unknown to `brd`, no `~/.claude` setting or plugin file changed, and no `am` run ran in this repository during the run |
| 8 | Every `unlit` defect met is written down | Met. The run met none |

The scenario tier of criterion 4 was deleted by milestone M11 on 2026-12-22; the result above stands as the record of the run.

## Not proved

- An escalation under a real `claude`, a usage-limit wait, a `--card` rerun after a failure, `reset` and `cancel`.
- A resume across two installed commits.
- A run in a repository with a live `am` run: the two share no git lock.
- A run of another repository, and one with a remote base branch.

## Left from the work around the run

- The profile's `docs.specs` and `docs.plans` are not applied: specs and plans go under `docs/superpowers/` whatever the
  profile says (`engine-test-map/test_cli.md`, Finding 56).
- The data folder moves only with `XDG_DATA_HOME`, which also moves other tools' data.
