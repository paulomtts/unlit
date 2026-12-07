# 03.5.4.5 runs: the board preflight

Card `321468e4`, story S4 ("Planning and preflight") of milestone 5, after card `8d0b27ae` (the story and card
preflight, done). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as
**M5**), and the phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections
5, 6 and 7. The sibling specs `docs/superpowers/specs/03-5-4-3-runs-the-977475a8.md` (**S43**) and
`docs/superpowers/specs/03-5-4-4-runs-the-story-8d0b27ae.md` (**S44**) built the ports, fakes and preflight shape this
card stands on. Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py`
l. 2710-2984 (`BoardStatus`, `board_prefixes`, `MilestoneBlockersError`, `_blocker_branch`, `milestone_bases`,
`board_claims`, `milestone_status`, `_local_branch_exists`, `BoardPreflight`, `preflight_board`); tests
`tests/test_orchestrate.py` (read only, never imported). `orch:N` is a line of that `orchestrate.py`, `t:N` the line of a
`def test_` in `test_orchestrate.py`.

## 1. Goal

Bring over stage 1 of a board run: the pure rules that key every milestone to its branch prefix, choose the branch each
open milestone stacks on, union the board's claim keys and read a milestone run's payload as a board status; the
`BoardPreflight` value; and the service that reads the board once and makes every refusal of a board run before anything
is started or written. Replace this card's `left` rows of `docs/project/engine-test-map/test_orchestrate.md`.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `BoardStatus` (`orch:2710`) | how one milestone of a board run ended | `runs/domain/models.py`: `BoardStatus` |
| `board_prefixes` (`orch:2715`) | each milestone's prefix, then its direct blocker roots' | `logic/board_prefixes.py`: `board_prefixes` |
| `MilestoneBlockersError` (`orch:2766`) | a milestone that would stack on two branches | `runs/domain/errors.py`: `MilestoneBlockersError` |
| `_blocker_branch` (`orch:2776`) | a needed blocker's `<prefix>-integrate` | private helper of `logic/milestone_bases.py` (not exported, not tested by name) |
| `milestone_bases` (`orch:2792`) | the branch each open milestone stacks on | `logic/milestone_bases.py`: `milestone_bases` |
| `board_claims` (`orch:2848`) | every open milestone's claim keys, deduplicated | `logic/board_claims.py`: `board_claims` |
| `milestone_status` (`orch:2864`) | a milestone run's payload read as a board status | `logic/milestone_status.py`: `milestone_status` |
| `_local_branch_exists` (`orch:2884`) | is `<branch>` a local branch of `root` | **not a function**: the existing `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")` (§4.6, Finding B1) |
| `BoardPreflight` (`orch:2918`) | what stage 1 of a board run read and decided | `runs/domain/preflight.py`: `BoardPreflight` |
| `preflight_board` (`orch:2941`) | stage 1 of a board run | `services/board_preflight_service.py`: `BoardPreflightService.preflight` |

`logic/` is `unlit/modules/runs/application/logic/`, `services/` is `unlit/modules/runs/application/services/`,
`ports/` is `unlit/modules/runs/application/ports/` throughout.

## 2. Inherited constraints

- **Placement by the profile** (M5 §3 l. 56-60): pure rules go to `domain/` or `application/logic/`, one rule per file
  in `logic/` (the profile's role text: "pure functions over the module's domain objects, one file per rule"); the
  sequence that calls ports is a service (M5 §3 l. 81-84). Services may not call `Path.resolve`, `.expanduser()` or
  `os.getcwd` (`xarch where`), so `am`'s `runs.resolve_repo_dir(repo_dir)` cannot run in the service: it takes an
  absolute `root` and refuses a relative one with `ValueError`, as the milestone and story preflights do
  (`test_orchestrate.md` Findings 18 and 22).
- **Ports named for what `runs` needs** (M5 §3 l. 61-78). This card uses three existing ports and adds none: `RunsBoard`
  (`roots`), `RunRecords` (`live_claim`) and `WorkflowSteps` (`ref_exists`). `runs` reaches git only through `workflow`
  (M5 §10 Call 2, l. 205-206): the branch lookup is `WorkflowSteps.ref_exists`, already used by `StoryCensusService`
  for the same `refs/heads/<branch>` question, so no git port and no new `workflow` use case is needed.
- **A port lands in the card whose own code first uses it** (M5 §3 l. 79-80). No port and no port method is added, so
  the dead-code guard on ports is not at risk. `milestone_status` and `BoardStatus` have no non-test caller until the
  board run (card `87bdacd7`); `logic/controlled_payload.py` and `logic/bases_payload.py` are the precedent that
  `xarch check --strict` accepts a `logic/` rule used only by tests. If the guard refuses it anyway, the executor stops
  and says so (the card's rules); it does not work around it.
- **Other modules only through their `contract/`** (M5 §3 l. 62-63; P3 §6): `runs` imports nothing from `runstore`,
  `workflow`, `board` or `harness` inside `unlit/`. `unlit.kernel.logic.canceled` (`CANCELED`, `LEGACY_CANCELED`,
  `CANCELED_STATUSES`) is the kernel's and may be imported by `logic/` and `domain/`.
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; Call 8, l. 218-219), except an obvious defect, fixed and
  recorded in `docs/project/engine-deviations.md` (`CLAUDE.md`). This card finds none to fix (§8).
- **The engine speaks as `unlit`** (P3 §5; M5 §4 l. 95-97). No refusal text of this card holds `am`, `brd`, `AM_` or
  `am-key:`, so every message is carried byte for byte; in particular `MilestoneBlockersError`'s message, which the
  frozen recording `tests/scenario/recordings/board_two_blockers_refused.json` holds. The claim refusal's text is
  `ClaimedError`'s, already `unlit`'s.
- **Stage 1 starts nothing and writes nothing** (`orch:2955-2957`): no write through any port, no git refresh, no store
  opened, no event loop. Its only reads are the board (once), the branch lookups and the claims.
- **Tests** (M5 §6 l. 124-135; `docs/project/testing.md`): each in the tier its folder gives it and in that tier's shape;
  unit tests import no fakes and touch nothing; integration tests use only `tests/fakes/`; no private names (the
  `_blocker_branch` helper is reached only through `milestone_bases`); nothing skipped or xfailed; no wall clock
  (`FakeClock`, `clock.reads` counted). `am`'s monkeypatched seams (`board.roots`, `cli.refuse_claimed`,
  `_local_branch_exists`, `_run_milestone_async`) become `FakeRunsBoard` over `FakeBoardPort`, `FakeRunRecords(claims=...)`
  and `FakeWorkflowSteps(refs=...)`.
- **The test map** (M5 §6 l. 129-132): this card replaces every `left | card 03.5.4.5` row of `test_orchestrate.md`;
  every Findings entry it adds ends with a closing the meta-test accepts.
- **Project rules** (`CLAUDE.md`): no `#` comments; contract-only docstrings (no `am`, no history, no card ids); never
  loosen a guard, gate or test; nothing under `tests/scenario/` changes; the `am` pin is read, never edited.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

## 3. Placement (checked with `uv run xarch where`)

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runs/domain/models.py` (add `BoardStatus`) | `domain/` | through `MS` |
| `unlit/modules/runs/domain/errors.py` (add `MilestoneBlockersError`) | `domain/` | `tests/modules/runs/domain/test_errors.py` (unit) |
| `unlit/modules/runs/domain/preflight.py` (add `BoardPreflight`) | `domain/` | `tests/modules/runs/domain/test_preflight.py` (unit) |
| `unlit/modules/runs/application/logic/board_prefixes.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_board_prefixes.py` (unit) |
| `unlit/modules/runs/application/logic/milestone_bases.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_milestone_bases.py` (unit) |
| `unlit/modules/runs/application/logic/board_claims.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_board_claims.py` (unit) |
| `unlit/modules/runs/application/logic/milestone_status.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_milestone_status.py` (unit) |
| `unlit/modules/runs/application/services/board_preflight_service.py` (new) | `application/services/` | `tests/modules/runs/application/services/test_board_preflight_service.py` (integration) |
| `docs/project/engine-test-map/test_orchestrate.md` | docs | the three meta-tests |

`xarch where` was run for `logic/board_prefixes.py`, its test, the service and its test; the executor runs it once more
for each new file before creating it and follows its answer if it differs from this table. Imports allowed: `logic/` its
own `logic/`, `domain/`, `kernel/`, `kernel/logic/`; services those plus `application/services/`, `application/ports/`,
`contract/`; `domain/` its own `domain/`, `kernel/`, `pydantic`. Unit tests may not import fakes; integration tests may.

## 4. Observable behaviour

### 4.1 `BoardStatus` (`runs/domain/models.py`, after `Launcher`)

`BoardStatus = Literal["done", "escalated", "stopped", "canceled", "blocked"]`, docstring "How one milestone of a board
run ended: its own run's outcome, or `blocked` when a blocker did not finish `done` and it was never dispatched." It
holds `CANCELED` (`"canceled"`) and never `LEGACY_CANCELED` (`"cancelled"`).

### 4.2 `MilestoneBlockersError` (`runs/domain/errors.py`, after `DependencyCycleError`)

`MilestoneBlockersError(ValueError)`, no custom `__init__`, the message the caller's. Docstring (contract only): "A
milestone would have to stack on two or more blockers at once: its base is one branch, so the blockers must be chained
instead." A `ValueError`, so the command's envelope treats it as a refusal (exit 3), as `DependencyCycleError`. The class
name is kept: the envelope's `type` is the class name.

### 4.3 `BoardPreflight` (`runs/domain/preflight.py`, after `CardPreflight`)

Frozen dataclass, equal by value. Fields, in this order: `root: Path`, `base_branch: str`, `max_concurrent: int`,
`levels: list[list[CardNode]]`, `milestones: list[CardNode]`, `prefixes: dict[str, str]`, `bases: dict[str, str]`,
`levels_payload: list[dict[str, Any]]` (`CardNode` from `runs/domain/published.py`). Docstring (contract only): what
stage 1 of a board run read and decided, everything the engine reads afterwards so it never reads the board again;
`milestones` is `levels` flattened in level order; `levels_payload` is the run's `levels` value; a board run has no run
id.

### 4.4 The rules (`logic/`)

**`board_prefixes(milestones: Sequence[CardNode], branch_prefix_of: Callable[[CardNode], str], *, roots:
Sequence[CardNode] = ()) -> dict[str, str]`** (`orch:2715-2763`, behaviour and docstring contract carried):

- Keys each of `milestones`, in input order, then each card of `roots`, in `roots` order, that one of `milestones` lists
  in `blocked_by`, has no key yet, whatever its status. Only direct blockers; a `roots` card nobody given blocks on is
  never passed to `branch_prefix_of`; a `blocked_by` id not in `roots` is ignored; a blocker named twice (by one
  milestone, by two, or listed twice in `roots`) is derived once. With no `roots`, the result is the given milestones'
  alone, and with `roots` holding only open milestones already given it is the same mapping, in the same order, each card
  derived once.
- `branch_prefix_of(card)` returning anything but a non-blank `str` (`""`, `"   "`, `None`) → `ValueError(f"milestone
  {card.id} has no branch prefix (got {prefix!r})")`, for a given milestone and a blocker root alike.
- Two keyed cards sharing a prefix → `ValueError(f"milestones {first_id} and {card.id} share the branch prefix
  {prefix!r}")`, `first_id` the card that took it first; a blocker root sharing a given milestone's prefix included.
- An exception `branch_prefix_of` raises propagates unchanged.

**`milestone_bases(milestones: Sequence[CardNode], prefixes: Mapping[str, str], branch_exists: Callable[[str], bool],
base_branch: str) -> dict[str, str]`** (`orch:2776-2845`):

- Keys exactly the `milestone_is_open` cards of `milestones`, in input order (a card given twice keyed once, from its
  first occurrence); so the keys equal the ids `board_levels(milestones)` dispatches, as a set.
- For each, the distinct ids of `blocked_by` in order (`dict.fromkeys`); an id that is not a card of `milestones` is
  ignored. Each blocker is exactly one of: open (`milestone_is_open`) → a candidate on `<prefix>-integrate`
  (`integration_branch`), `branch_exists` not asked; landed (`is_landed`: `merged`, `canceled`, `archived`, any case) →
  ignored, `branch_exists` not asked, no prefix needed; otherwise (unlanded: `done` in any case, or in play with nothing
  open under it, e.g. `todo` with every child done) → a candidate only when `branch_exists("<prefix>-integrate")` is
  `True`, asked once per (milestone, blocker) pair.
- A needed blocker (open, or unlanded so its branch must be named) with no prefix in `prefixes`, or a prefix that is not a
  non-blank `str` → `ValueError(f"milestone {milestone_id}'s blocker {blocker_id} has no branch prefix (got
  {prefix!r})")`, never `MilestoneBlockersError`.
- No candidate → `base_branch`; one → its branch; two or more → `MilestoneBlockersError` for the first such milestone in
  input order, with exactly the message
  `milestone <id> is blocked by <n> milestones that are not landed (<ids, ", "-joined, in blocked_by order>); a milestone
  stacks on at most one: chain them (A <- B <- C)`, followed, when any candidate is unlanded, by `, or mark <unlanded
  ids, ", "-joined> merged if that work has already landed`. An open blocker is never in the "mark merged" list.
- Classification does not depend on input order (a chain given C, B, A gets the same bases, keyed C, B, A). Neither
  input is mutated. A blocker cycle is not this rule's to refuse.

**`board_claims(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]`** (`orch:2848-2861`): for
each card in order, `milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id])`, concatenated, each
key's first occurrence kept in place (`list(dict.fromkeys(...))`). A card given twice adds nothing the second time.

**`milestone_status(payload: Mapping[str, Any]) -> BoardStatus`** (`orch:2864-2881`): `payload["done"] is True` →
`"done"`; else any of `CANCELED_STATUSES` (`canceled`, `cancelled`) whose value `is True` → `CANCELED` (`"canceled"`,
never the legacy spelling); else `escalated is True` → `"escalated"` (a paused escalation included); else `paused is
True` → `"stopped"`; any other shape (a truthy non-`True` value such as `"yes"` included) → `"escalated"`.

### 4.5 `BoardPreflightService` (`services/board_preflight_service.py`)

```python
class BoardPreflightService:
    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps, clock: Clock) -> None: ...

    def preflight(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
    ) -> BoardPreflight: ...
```

`Clock` is `unlit.kernel.time.Clock`. In this order; an earlier refusal wins, and every refusal leaves nothing behind:
nothing written through any port, no `refresh_repository`, the clock unread (except `ClaimedError`'s one read):

1. `max_concurrent < 1` → `ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")`.
2. `base_branch` `None` or `""` → `ValueError("a board run needs a base branch")`.
3. `root` relative → `ValueError(f"preflight needs an absolute root, got {root!r}")`.
   Steps 1-3 run before the board is read (`board.board.calls == []`).
4. `all_roots = board.roots(repo_dir=root)`, read once (`BoardError` propagates).
5. `levels = board_levels(all_roots)` (`DependencyCycleError` for a cycle among open milestones);
   `milestones = [card for level in levels for card in level]`.
6. `prefixes = board_prefixes(milestones, branch_prefix_of, roots=all_roots)` (`ValueError`).
7. `bases = milestone_bases(all_roots, prefixes, branch_exists, base_branch)` where `branch_exists(branch)` is
   `steps.ref_exists(root, f"refs/heads/{branch}")` (`MilestoneBlockersError`, the no-prefix `ValueError`, or a
   `WorkflowStepError` from the lookup, which is never read as "absent").
8. `levels_payload = [{"level": i, "milestones": [card.id for card in level]} for i, level in enumerate(levels)]`.
9. Only when `milestones` is non-empty: `holder = records.live_claim(board_claims(milestones, prefixes),
   excluding=None)`; a holder → `ClaimedError(holder, clock.now())`. With nothing open, `live_claim` is not asked.
10. Answer `BoardPreflight(root, base_branch, max_concurrent, levels, milestones, prefixes, bases, levels_payload)`.

So, observably: every lookup the steps' journal holds is `("ref_exists", root, "refs/heads/<prefix>-integrate")` of an
unlanded, not-open direct blocker of an open milestone, each once; an open or landed blocker is never looked up; the
claim keys are the open milestones' in level order (not board order); `bases` is keyed in board order.

### 4.6 The local-branch lookup

There is no `_local_branch_exists`. The service asks `WorkflowSteps.ref_exists` with the fully qualified
`refs/heads/<branch>`, so a tag or a remote-tracking ref with the same short name is not a local branch, and git's exit 1
is `False` while any other git failure is `WorkflowStepError` (the port's contract, `ports/workflow_steps.py:16-21`;
`workflow`'s `CheckRef` adapter, `repository_git_service.py:24-37`, proved by
`tests/modules/workflow/application/test_check_ref.py`). That the real git answers only for local branches is not
provable in `uv run pytest -q` (no tier there runs git): Finding B1.

## 5. Fakes

None changes. `FakeBoardPort` (seed root milestones with `add_card(title, card_id=..., status=..., blocked_by=...)`, a
story and a subtask under each; a root blocked by an open root reads `blocked`, which `milestone_is_open` counts as open)
behind `FakeRunsBoard` (`down=True` for a board that is down); `FakeRunRecords(claims=[ClaimHolder(...)])`;
`FakeWorkflowSteps(refs={"refs/heads/<b>": bool | Exception})`, whose unscripted ref raises `LookupError`, so a test
scripts exactly the lookups it allows; `FakeClock`. The executor checks the order `FakeBoardPort.roots` lists roots in
(insertion or `created_at`) and seeds so that "board order is not level order" holds.

`FakeRunRecords.live_claim` journals nothing, so "the claim check was not reached" is proved as S44 did: give it a holder
for every key the board could claim and still get the earlier refusal; "it was reached with these keys" by which holder
wins (`live_claim` answers the first held key in the order asked).

## 6. Tests

Aliases for `test_orchestrate.md` (all free in that map today): `BX` is
`tests/modules/runs/application/logic/test_board_prefixes.py`, `MB` is
`tests/modules/runs/application/logic/test_milestone_bases.py`, `BC` is
`tests/modules/runs/application/logic/test_board_claims.py`, `MS` is
`tests/modules/runs/application/logic/test_milestone_status.py`, `BF` is
`tests/modules/runs/application/services/test_board_preflight_service.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py` (`DE` is already defined).

Unit tests build `CardNode`s directly (a local helper in each test file, or `a_milestone_root` of
`tests/modules/runs/builders.py`; a milestone with one story and one subtask, `done_children` setting both `done`), take
`branch_exists` as a plain recording function, and never import a fake. The prefix function of `am`'s tests,
`p<short_id>`, is `f"p{short_id(card.id)}"` with `unlit.kernel.logic.short_id.short_id`.

### 6.1 Unit: why this tier

The four rules and the two domain values are pure: no port, no I/O, no clock. Their behaviour is a table of inputs to
outputs, which the unit tier proves fastest and most exactly.

- `DE`: `MilestoneBlockersError` is a `ValueError` whose `str` is the message given.
- `DP`: a `BoardPreflight` is frozen and equal by value (one test, as for `CardPreflight`).
- `BX` (one per `am` row): maps each milestone to its caller's prefix in order; refuses a blank prefix (parametrized
  `""`, `"   "`, `None`); refuses two milestones on one prefix (`share the branch prefix 'm14'`); keys a done blocker
  root after the given milestones; keys a blocker root of any non-open status (parametrized `done`, `merged`,
  `canceled`, `archived`, `todo` with done children; each asserted not open first); never derives a root nobody blocks
  on (its derivation would raise, and it is absent from the recorded calls); keys only direct blockers (A done <- B done
  <- C open: keys C, B); ignores a blocker id that is not a root; keys a blocker named twice once (one derivation);
  refuses a blank prefix for a blocker root (`milestone <blocker id> has no branch prefix`); refuses a blocker root
  sharing an open milestone's prefix (`milestones <blocked> and <blocker> share the branch prefix 'm14'`); with roots but
  no non-open blocker, the result is the no-`roots` result, same order, each derived once (parametrized independent /
  open blocker).
- `MB` (one per `am` row, plus `t:7153`): unblocked open milestones on the base in input order, no lookup; no open
  milestones is empty; a landed blocker (`merged`, `canceled`, `archived`) ignored with no lookup even when its branch
  exists; one open blocker stacked on with no lookup; a done blocker whose branch exists stacked on, one lookup; a done
  blocker without its branch treated as landed, one lookup; two open blockers refused (a `ValueError`, names the
  milestone and both blockers, `chain`, no `merged`); an open plus a done-with-branch refused (the done one named twice,
  the open once, `merged` present); one open blocker with the others satisfied (done without branch, merged) stacked on
  it, one lookup of the done one; an open chain stacks in order; a chain whose head is done with its branch; a blocker
  that is not a milestone ignored, no lookup; a duplicated blocker counted once; statuses in any case (`MERGED` landed and
  unasked, `Done` asked); non-open milestones get no key, equal to `board_levels`' ids; a needed blocker with no prefix
  (parametrized open, done) is a `ValueError` and not a `MilestoneBlockersError`, naming both ids and `no branch prefix`;
  a blank prefix for a needed blocker (parametrized `""`, `"   "`, `None`) likewise; no prefix needed for a landed
  blocker; a `todo` blocker with nothing open treated like done (parametrized present / absent, one lookup); a repeated
  milestone checks its blocker once; classification independent of input order; the first offending milestone refused,
  its blockers in `blocked_by` order, the second offender not named; the inputs left alone (deep copies compared); the
  exact message of §4.4 asserted byte for byte for both forms (without and with the `mark ... merged` tail) — the form
  `board_two_blockers_refused` recorded; and `t:7153` reshaped: a blocker keeps its prefix once done (a prefix function
  that reads only the title and id gives the same prefix while open and once done) and `milestone_bases` stacks its
  dependent on `<that prefix>-integrate`.
- `BC`: unions each milestone's claims, first occurrence first (`[one, two, one]` gives exactly the six keys of
  `t:7170`); equals `milestone_claims(id, flatten_milestone(card).stories, prefix)` for one milestone.
- `MS`: reads a milestone payload (the six rows of `t:7206`, `"unlit resume r"` as the paused payload's resume text);
  reads either cancel key (the eight rows of `t:7223`); never returns the legacy spelling (`get_args(BoardStatus)` holds
  `CANCELED` and not `LEGACY_CANCELED`; `{"cancelled": True}` reads `CANCELED`).

### 6.2 Integration: `BF`, and why this tier

The service is a sequence over three ports; what it must prove is the order of its reads and refusals and that it
leaves nothing behind, which only the fakes' journals and counters show. Each test seeds a `FakeBoardPort` behind
`FakeRunsBoard` in a module-level `Rig` dataclass and factory, as `test_story_preflight_service.py` does (nothing
imported from another test file except `board_seeds` and `builders`). `ROOT = Path("/w/repo")`. "Nothing behind" means
`records.journal == []`, `board.board.writes == []`, no `refresh_repository` in `steps.journal`, `clock.reads == 0`
(`1` for `ClaimedError`).

- returns the state the engine runs on (`t:8186`): a done blocker A (branch present), B <- A, C <- B, listed C, B, A:
  `root`, `base_branch`, `max_concurrent == 2`, `milestones` B, C, `levels` `[[B], [C]]`, `prefixes` keyed B, C, A,
  `bases == {B: "pA-integrate", C: "pB-integrate"}`, `levels_payload` of §4.5 step 8, `steps.journal ==
  [("ref_exists", ROOT, "refs/heads/pA-integrate")]`, nothing behind but no clock read;
- bad arguments refused before the board is read (parametrized `max_concurrent=0`, `max_concurrent=-1`,
  `base_branch=None`, `base_branch=""`, a relative root): `ValueError` with the §4.5 text, `board.board.calls == []`,
  nothing behind;
- each board problem refused before the claim check (parametrized; a holder on every possible key given, the earlier
  refusal still raised, nothing behind): a cycle (`DependencyCycleError`); a shared prefix and a blank prefix
  (`""`, `"   "`, `None`) for an open milestone (`ValueError`, `branch prefix`); a blank prefix for a done blocker root
  (`has no branch prefix`); two open blockers (`MilestoneBlockersError`, `chain them`); an open and an unlanded blocker
  with its branch (`MilestoneBlockersError`, `mark <id> merged`);
- the refusal order: a cycle before two blockers; a shared prefix before two blockers (a `ValueError` that is not a
  `MilestoneBlockersError`); two blockers before the claims check;
- the claim check: a live holder on one key → `ClaimedError` with that `key` and the holder's `run_id`, nothing behind
  but one clock read; the keys asked are `board_claims(milestones, prefixes)` in level order: with B <- A listed B, A
  and holders on both milestone cards, the refusal names A's card;
- the bases through the board: an open blocker's branch, no lookup; a three-milestone chain listed C, B, A stacks each
  on the one before, `milestones` A, B, C; an unlanded done blocker's branch used only when present (parametrized
  present / absent, one lookup with `ROOT` and `refs/heads/...`, `levels_payload == [{"level": 0, "milestones":
  [later]}]`); a landed blocker (parametrized `merged`, `canceled`, `archived`) never looked up even with its ref
  scripted present;
- a `WorkflowStepError` from the lookup propagates (the same object), the lookup asked once, the claim check not
  reached, nothing behind;
- a board with nothing open: empty `milestones`, `levels`, `levels_payload`, `bases`; the claim check skipped (a holder
  on every key, no `ClaimedError`); nothing behind and no clock read;
- writes nothing and starts nothing on success (`t:8332` reshaped): nothing behind but the clock unread, `steps.journal`
  holds only `ref_exists` entries;
- a board that is down → `BoardError`, nothing behind;
- Review focus: a milestone blocked by an id that is a story card, not a root, stacks on the base with no lookup.

## 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

- Add `BX`, `MB`, `BC`, `MS`, `BF`, `DP` to the abbreviations.
- "Where each name went": add `BoardStatus` → `runs/domain/models.py`; `board_prefixes`, `milestone_bases` (with
  `_blocker_branch` inside it), `board_claims`, `milestone_status` → their `logic/` files; `MilestoneBlockersError` →
  `runs/domain/errors.py`; `BoardPreflight` → `runs/domain/preflight.py`; `preflight_board` →
  `BoardPreflightService.preflight`. The `_local_branch_exists` row (l. 139) adds "and by `BoardPreflightService`".
- Replace every `left | card 03.5.4.5` row (`t:732`, `t:6980`-`t:7186` 15 rows, `t:7206`-`t:7227` 3, `t:7252`-`t:7573`
  23, `t:7669`, `t:7687`, `t:7699`, `t:7722`, `t:7745`, `t:7993`-`t:8147` 10, `t:8186`-`t:8332` 7, `t:8478`, `t:8489`)
  with the test of §6 that proves it: `moved`, or `reshaped` with a note: `board_seams` → the fakes;
  `board_seams.claims == []` → a holder on every key and the earlier refusal still raised;
  `runs.resolve_repo_dir(root)` → the absolute `ROOT` (Finding B2); `cli.refuse_claimed` raising → a
  `FakeRunRecords` holder; `GitError(exit_code=128)` → a scripted `WorkflowStepError`; `cli.board_prefix_of(None)`
  (`t:7153`) → a title-and-id prefix function (Finding B3).
- `t:732`: `reshaped`, naming `CP::test_a_cancel_payload_leads_with_the_canceled_status` and the `MS` cancel-key test;
  the note keeps "the run-end comment is card 03.5.2.1's `compose_run_end`". Finding 6 gains the `MS` test's name.
- The `run_board` rows (`t:7669`-`t:8147`) also assert what was dispatched (`runs.calls == []`, each milestone's
  `base_branch` kwarg, the dispatch order); the preflight half is `BF`'s, the dispatch half Finding B4.
- `t:8478`: `reshaped` to the `BF` test asserting the lookup is `refs/heads/<branch>` and to `test_check_ref` (exit 1
  absent); the real-git half Finding B1. `t:8489`: `reshaped` to `BF`'s lookup-failure test and `test_check_ref`'s
  exit-128 row.
- Add to `## Added` the tests no row names: `DE`'s `MilestoneBlockersError` test, `DP`'s, `MB`'s byte-exact messages,
  `BF`'s board-down, relative-root, `max_concurrent=-1` rows and the Review-focus test.

New Findings. The map's entries are numbered lists (`- ` or `N. `, as `test_findings_name_their_closing.py` reads them),
and the last present is 22: B1-B4 below are this spec's labels, written in the map as 23-26 in that order, and every
row note and Finding that cites "B1".."B4" cites the number instead. Each entry's last sentence must be one of the
closings that meta-test accepts (`Closed by card \`<8 hex>\``, a deviations link, `None, by design`); "the replay" alone
is not one, so a replay closing names the replay's card:

- B1. `_local_branch_exists` is not built: the lookup is `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")`, whose
  adapter is proved over a scripted git (`test_check_ref`); that a real git answers `False` for a same-named tag or
  remote-tracking ref and fails with exit 128 outside a repository is proved by real git only in the board scenarios
  (the replay, card `5ca8f66f`). Closed by card `5ca8f66f`.
- B2. The board preflight takes an absolute root and refuses a relative one, as the milestone and story preflights do;
  resolving `--repo-dir` is the command's (Finding 18). Closed by card `76c49443`.
- B3. `board_prefix_of` (how `run --board` derives each milestone's prefix from `--branch-prefix` and the card) is not
  built: the preflight takes the derivation as `branch_prefix_of`, and its only caller is the command. Closed by card
  `76c49443`.
- B4. What a board run dispatches after its preflight (each milestone run, its `base_branch`, the order, nothing
  dispatched after a refusal) is the board run's. Closed by card `87bdacd7`.

`docs/project/engine-test-map/README.md` l. 1291 already maps `_local_branch_exists` to `CheckRef`; it is not touched.

## 8. Deviations

None. The relative-root refusal is the cut of Findings 18 and 22, not a behaviour a recording can see (the command
resolves first). A broken repository during the lookup surfaces as `WorkflowStepError` rather than `GitError`, the
translation `WorkflowSteps` already makes for the story census (`test_orchestrate.md` row `t:9490`); no recording
reaches it. `board_prefixes`' `isinstance(prefix, str)` check is kept: the callable is the caller's and may return
`None`. `docs/project/engine-deviations.md` is not touched.

## 9. Out of scope

- `run_board`, `_run_board_async`, `run_board_engine`, the board's payload and the board status write and comments that
  consume `milestone_status`: card `87bdacd7` (03.5.6.4). Its rows stay `left | card 03.5.6.4`.
- `board_prefix_of`, `dry_run_board` and the `run --board` command, its flags and envelope: cards `6770729a`,
  `76c49443` (and the dry runs' card of S7).
- The detached board run: card `bfe79a91`.
- The adapters of `RunsBoard`, `RunRecords` (`live_claim`'s liveness) and `WorkflowSteps`: card `67fd98f3`.
- The board scenario replay (`board_*`, `detached_board*`): card `5ca8f66f`. Nothing under `tests/scenario/` is read
  as input or changed here.
- Any change to `workflow`'s contract or controller, to `RunsBoard`, `RunRecords`, `WorkflowSteps` or any fake.

## 10. Review focus (for the planner)

The inputs this spec implies that the `am` tests do not pin, most likely first; each gets its test in the owning task:

1. A milestone whose `blocked_by` names a story card id (not a root): ignored by `board_prefixes`, `board_levels` and
   `milestone_bases`; stacks on the base, no lookup (`BF`, §6.2 last item).
2. A done blocker whose prefix derivation raises (an underivable title): it is a direct blocker, so the derivation is
   asked and its exception propagates before any lookup or claim (`BX`: a raising `branch_prefix_of` on a blocker root
   propagates unchanged).
3. `max_concurrent` negative, not only zero: refused with the same text (`BF` bad-arguments row).
4. Both cancel keys with only the legacy one `True` and `done` absent: `canceled` (`MS` row already in §6.1).
5. A board whose only open milestone is blocked by a landed milestone with a stale integrate branch: on the base, no
   lookup (`MB` landed row with the branch present; `BF` landed rows with the ref scripted present).
