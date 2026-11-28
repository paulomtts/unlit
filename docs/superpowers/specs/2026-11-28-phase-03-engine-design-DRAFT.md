# Phase 03: Port the run engine — draft, one decision needed

Date: 2026-11-28. Status: **draft, not started.** Written while the maintainer was away. Phase 03
was not launched because it rests on one choice that sets the shape of 25,000 lines and is the
maintainer's to make. Everything else here is preparation so the phase can start the day that
choice is made.

Inventory of the source: `docs/superpowers/specs/2026-11-28-am-inventory.md`.

## What is being ported

`/home/mtts/Code/agent-manager`: 24,677 lines of source in 66 files, 101,416 lines of tests in 109
files (4,030 tests) across six tiers. Runtime dependencies: `typer`, `pydantic`, `pygents` (only in
`runtime/`), `grafo` (only in `orchestrate.py`). It has threads (one store writer under a lease
fence), asyncio bridged to threads, process groups and signals, `fork`/`setsid` for detached runs,
file locks, and exactly-once checkpointing for resume.

It also has its own layering document, `docs/standards/architecture.md`: about 30 layers, with a
list of known violations and the moves that would fix them (splitting `cli.py` and
`orchestrate.py`, which import each other).

## The decision

How does this code enter a repository whose architecture is xarch's `cli` profile?

| | A. Rewrite into the rings | B. Port as it is, under a profile that describes it |
|---|---|---|
| What happens | Each piece is rebuilt as domain, ports, services, controller, adapters, as the board is in phase 02. | The project-owned profile gains parts that mirror `am`'s own layers. Files move over with their tests, behaviour unchanged; the known violations are fixed as the moves `am`'s document already lists. |
| Size of change | Every file and every test is rewritten. | Imports and names change; the logic and most tests do not. |
| Risk | High. The hard parts (writer thread, lease fence, resume, signals) are exactly where a rewrite goes wrong, and their tests would be rewritten at the same time, so nothing independent says the behaviour held. | Lower. The 4,030 tests keep proving the behaviour while the code moves. |
| Fit with the roadmap | Phase 02's choice, applied again. | The roadmap's own item 3.6 ("the project's own xarch profile, when a test needs a tier `cli` lacks") and the earlier rule "port behaviour-unchanged with tests first, then change". |
| Cost | Weeks of agent time; parity hard to show. | The profile has to be written and approved first: which parts exist, what each may import, which test tiers. One repository then holds two styles (rings for `profile`, `projects`, `board`; layers for the engine) until a later phase reshapes the engine. |

**Recommended: B.** The engine's value is behaviour that took many fixes to get right, and its
tests are the only proof of it. Moving code under a profile that states `am`'s existing layering
keeps that proof. Reshaping the engine into rings can follow, piece by piece, once it runs here.

Why this was not decided for the maintainer: the profile is theirs to approve (`AGENTS.md`), B
adds parts to it (the first real change to the rules, where phase 02 only added a test tier), and
a wrong choice is not a detail: it is undone by redoing the phase.

Why the board (phase 02) did go ahead as a rewrite: `brd` has no layering to describe, is five
times smaller, has no concurrency, and its behaviour is carried by command-level tests that
survive a rewrite.

## Ready for either choice

- **Order of work**, bottom layer first, from the inventory's section 9: kernel types; pure core
  (census, DAG, reducers, workflow data, role bundles); locks and detach; store read side; store
  writer; harness adapters; board adapter, rollup and comments; deterministic steps; runtime
  engine and dispatch; run drivers; orchestration; the commands; end-to-end tests.
- **What phase 02 already settles for it**: the acceptance tier (so `e2e_fake` scenarios have a
  home), `build_app(settings)`, the clock and id ports, the SQLite client, the store's folder.
- **Left out of the port in either case** (to confirm): the legacy import (`store/legacy`,
  `migrate`), since no older `unlit` store exists; the five paid `e2e` tests stay opt-in.
- **Items the roadmap already lists**: 3.7 board interface and fake from
  `docs/project/board-contract.md` (first); 3.1 to 3.4; 3.5 commands read `unlit.toml`, flags
  override; 3.6 the profile.
- **Open besides A or B**: `pygents` and `grafo` become runtime dependencies of `unlit` (today it
  has one, `typer`); `pydantic` too. Under B they are allowed only in the parts that use them.

## If B is chosen, the first three cards

1. The profile: add the engine's parts and tiers (`git`, `e2e_fake`, `soak`), with `am`'s
   layering document as the source, and `xarch profile check` showing what changed.
2. The board interface and its in-memory fake (item 3.7), with the write lock.
3. Kernel types and the pure core, with their tests, as the pattern for the rest.
