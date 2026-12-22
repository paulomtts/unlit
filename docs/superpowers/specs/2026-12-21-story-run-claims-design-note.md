# Story runs claim their whole milestone: design note

Date: 2026-12-21. Status: decided. The owner chose option 3 on 2026-12-21, and it is built on the branch
`fix/story-run-claims-story-only`. See the section "A story run claims its story, and a milestone run claims every
story" in `docs/project/engine-deviations.md`.

## The problem

`unlit run --story A` takes a claim on the milestone card of A. While that run is live,
`unlit run --story B`, for another story B of the same milestone, is refused with `ClaimedError`.
So two stories of one milestone cannot run as separate runs at the same time.

## The cause

`story_claims` in `unlit/modules/runs/application/logic/claim_keys.py:35` starts the key list with
`card_claim(milestone_id)`:

```python
keys = [card_claim(milestone_id), card_claim(story.id)]
```

`StoryCensusService` returns these keys as the run's claims
(`unlit/modules/runs/application/services/story_census_service.py:63`). The lease holds them for the
whole run. Two story runs of one milestone both want `card:<milestone>`, so the second one is refused.

## Bug or design?

It is a design choice, not a bug or a regression.

- The pinned `am` has the same key (`src/agent_manager/orchestrate.py:1561`). It came in with
  `am run --story` (commit `6639083`). The `am` README states the intent: "two story runs of one
  milestone are kept apart by the milestone's card."
- The `unlit` spec copied it on purpose (`docs/superpowers/specs/03-5-4-3-runs-the-977475a8.md`,
  `story_claims`).
- Tests lock it in: `tests/modules/runs/application/logic/test_claim_keys.py`
  (`test_story_claims_lists_the_milestone_the_story_the_remaining_subtasks_then_their_branches` and
  `test_story_claims_of_a_closed_or_finished_story_are_the_milestone_and_story_cards_only`).
- `claim_keys.py` has not changed since it came in (`2ebb3d61`).

So allowing parallel story runs is a change of behaviour. It needs the owner's decision.

## What the milestone claim protects today

I checked what two story runs of one milestone share. Most of it is already safe without the claim:

- Subtask cards and subtask branches. Each story run already claims the card and branch of each of its
  remaining subtasks. Stories do not share subtasks.
- The merged base branch `<prefix>/base-<story>`. It is per story.
- The integrate branch. A story run never claims it and never integrates.
- A milestone run beside a story run. The milestone run claims every remaining subtask card. So a story
  run with work left still collides with it on those cards.
- Comments on the milestone card. The start flush posts each pending comment under the board write lock
  and skips one that is already posted (`comment_outbox_service.py:30`). The run-end comment is keyed
  by run id and lease token, so each run posts its own.
- Story order. A story preflight refuses a story whose blocker story is still open
  (`StoryBlockedError`). So a story never stacks on a sibling that another live run is still building.

## Options

1. **Keep it as it is.** Run the stories of one milestone one after another, or run the whole
   milestone, which already runs stories in parallel lanes (`--max-concurrent`).
2. **Drop `card:<milestone>` from `story_claims`.** A story run claims its story card, its remaining
   subtask cards and their branches. Two story runs of one milestone can run together. A milestone run
   and a story run with work left still collide on the subtask cards. This is a small change: one line,
   plus the two claim-key tests and the preflight test that compare the keys.
3. **Option 2, and a milestone run also claims every story card.** Then a milestone run and a story run
   of the same milestone always collide, even when the story has no work left. This keeps the old
   "milestone run versus story run" guarantee intact in every case.

## Recommendation and decision

Option 3. The owner chose it. It allows parallel story runs, which is what the Nomica work needs. It keeps a milestone run
and any story run of that milestone apart, as today. It is still small: two key lists and their tests.
Record it in `docs/project/engine-deviations.md`, since it differs from `am`, and in the README claims
table.

## Risks

- **A story's start flush and a sibling's.** Both flush pending comments of the milestone card. The
  flush is idempotent under the board lock, so the risk is low. A test should prove two flushes post a
  comment once.
- **Shared git work.** Two runs on one repository both fetch, prune worktrees and cut branches. These
  steps already take the per-project `git` lock
  (`unlit/modules/workflow/adapters/harness_repository_lock.py`), which spans processes. A milestone run with parallel lanes does the
  same today, so this is not new, but a test with two story runs would confirm it.
- **A story with no work left.** Under option 2 it claims only its story card. It then drives nothing,
  so a parallel run is harmless. Option 3 keeps it refused beside a milestone run.
- **Reading runs by milestone.** A story run is recorded as a `milestone` run of its milestone. Two live
  runs can then show the same `milestone_id` in `unlit runs`. I found no code that assumes one live run
  per milestone, but `unlit runs` and `unlit status` should be checked by hand.
- **Frozen recordings.** No recording covers two story runs of one milestone. But 21 replayed recordings
  hold the claim list of a milestone, board or story run, and the new keys differ from them. The recordings stay as
  they are. The replay expects the difference through a new rewrite, `story-cards-claimed`, in
  `tests/scenario/replay_expected.py`.
