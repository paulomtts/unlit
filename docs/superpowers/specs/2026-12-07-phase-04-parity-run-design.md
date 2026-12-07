# Phase 04, item 4.1: the parity run

Status: written by the design session (Fable) on 2026-12-07 and approved by the maintainer the same day, with every
recommendation of section 10. It was written against commit `c86989d` (the head of milestone 5, then pull request 37
into `dev`, open). Every claim about a command, a folder, a variable or a file format was checked against that code or
against a trial in a temporary data folder; what could not be checked without an install or a run says so. Nothing was
installed, run or written to a board to write it.

Brought up to date on 2026-12-07, after the approval: pull request 37 landed on `dev` (`2ebb3d6`) and `dev` landed on
`main` through pull request 39 (`f27eee5`); `dev` is at `1cd55e4` and holds the same tree as `main`. The milestone of
section 5 has its spec, `2026-12-07-m051-card-shape-rules-design.md`, and its cards as a script,
`docs/superpowers/plans/m051-cards.sh`. Sections 3, 5, 6, 9 and 10 say what that changed.

The maintainer's decisions of 2026-12-07, which bind this item:

- **Q2 is accepted**: one install serves the board and the engine.
- **`brd` and `am` stay installed and working.** Other sessions on this machine use them, some with live runs. Nothing
  here uninstalls, reinstalls, shadows or reconfigures them (no `brd` or `am` alias: item 4.2 waits), and nothing writes
  to their data (`~/.local/share/brd`, `~/.local/share/agent-manager`).
- **The switch is tested in one session only.** No change to global skills, plugins, hooks or `~/.claude` settings (item
  4.3 waits).

## 1. What this item is

`unlit`, not `am` and `brd`, drives one small real milestone of this repository from cards to an integrate branch whose
three gates pass. It is the first half of phase 04's done-when ("one real milestone is driven end to end by `unlit`");
the second half (skills and hooks) is item 4.3.

It is also the first time `unlit` starts a real `claude`. Everything proved so far used the scripted stand-in; the paid
harness tests were not brought over (phase 03 design, section 5). So the run is a test of the tool as much as a delivery,
and section 9 lists what is known to stand in its way.

Not in this item: aliases (4.2), skills and hooks (4.3), any change to `CLAUDE.md`'s `am` wording, retiring anything.

## 2. What exists (checked)

- **Item 4.4 is done by milestone 5**, though the roadmap still says `not_started`: the composition root reaches the board
  in-process (`unlit/bootstrap/board_module_runs_board.py`, `unlit/modules/workflow/adapters/board_module_board.py`), and
  no code under `unlit/` starts `brd` or `am`.
- **Commands.** `unlit` has all eleven engine commands and the board's. `run` takes `--card`, `--story`, `--milestone`,
  `--board`, `--dry-run`, `--detach`, `--base-branch`, `--branch-prefix`, `--verify`, `--max-concurrent`,
  `--max-limit-wait`, `--isolation`, `--harness-timeout`, `--repo-dir`. `watch` takes `--all --follow --from-now`.
- **Data.** One folder: `$XDG_DATA_HOME/unlit`, else `~/.local/share/unlit` (`unlit/bootstrap/settings.py`). It holds
  the board (`unlit.db`), the run store (`runs.db`), `runs/<run>/`, `boards/`, `backups/` and the process locks. No
  other variable moves it. On this machine it exists and holds one `unlit.db` with no project and no card.
- **Variables read**: `XDG_DATA_HOME`, `HOME`, the author (`UNLIT_AUTHOR`, then `BRD_AUTHOR`, `LOGNAME`, `USER`, `LNAME`,
  `USERNAME`), `UNLIT_VERIFY_JSON`, and `PATH` to find `claude` and the verify commands. A verify command is given
  `UNLIT_RUN_ID` and `UNLIT_CARD_ID`.
- **The agent.** `claude --model <model> --dangerously-skip-permissions -p "Read <prompt file> and follow ..."`
  (`unlit/modules/harness/application/logic/claude.py`), `claude` found on `PATH`, the environment inherited. Models
  come from the role files: `sonnet` or `opus` per role. The role files name no tool: the words `brd`, `am` and `unlit`
  appear in none of them, so an agent is never told to run a board or engine command.
- **Git.** Worktrees go to `<repo>/.claude/worktrees/<branch>`, the folder `am` uses. Branches are
  `<prefix>/task-<stem>`, `<prefix>/base-<id>` and `<prefix>-integrate`, the names `am` uses. A stale branch is kept
  under `refs/unlit/stale/`.
- **Settings.** This repository's `unlit.toml` sets `run.base_branch = "main"` (which now holds milestone 5) and the three gates as
  `verify.commands`; specs and plans default to `docs/superpowers/specs` and `docs/superpowers/plans`. A flag beats the
  profile. `resume` with no `--verify` uses the suite the run recorded.
- **The package.** The script entries are `unlit` and `un`. A wheel built from `c86989d` holds the role files (39 files
  under `bundles/`) and the board migration, so an install that is not editable works.

## 3. Installing `unlit` for the test

A private virtual environment outside every checkout, built from one commit, put on `PATH` in the one session only.

1. Take the hash of `dev`'s head, `<sha>`: `1cd55e4` when this was brought up to date. It holds milestone 5 (pull
   request 37 landed; section 9, B1).
2. Make the environment, for example in `~/.local/opt/unlit-parity/`:
   `uv venv ~/.local/opt/unlit-parity --python 3.13`, then
   `uv pip install --python ~/.local/opt/unlit-parity/bin/python "git+file:///home/mtts/Code/unlit@<sha>"`.
   Not editable, so later work in any checkout cannot change the tool under a live run. (The two commands were not run
   here; the first step of the item is to run them and check `unlit --version`.)
3. In the shepherd's shell only: `export PATH=~/.local/opt/unlit-parity/bin:$PATH`. `unlit` and `un` now resolve there;
   `brd` and `am` still resolve to `~/.local/bin`. The run's agents and verify commands inherit this `PATH`.
4. Leave `XDG_DATA_HOME` alone. The run uses the real `~/.local/share/unlit`, which is `unlit`'s own and empty.

Never during the item: `uv tool install` or `uv tool upgrade` of `brd` or `am`, a file in `~/.local/bin`, an alias, a
shell profile edit. The environment is not reinstalled while an `unlit` run is live (Q2).

## 4. Importing the board

`brd` is only read: `brd export` prints a snapshot and leaves `brd.db` unchanged (size and modification time checked).

1. `cd /home/mtts/Code/unlit && brd export > <scratch>/brd-export.json`. Today: one project (`7165d9f0`, `unlit`), 209
   cards under 10 root cards, 185 comments, no issues, documents, tags or refs.
2. From the same folder: `unlit import <scratch>/brd-export.json`. It registers the current folder as the project and
   keeps the project's id, every card id, status, blocker and comment. It writes no file in the repository.
3. Verify nothing was lost, all three:
   - the import's envelope reports the snapshot's own counts (`cards`, `comments`, `not_found_edges: 0`);
   - `unlit export` and the `brd` snapshot are equal in `cards`, `issues`, `documents`, `comments`, `tags` and `refs`,
     and their `project` entries are equal too when both are taken from `/home/mtts/Code/unlit`;
   - `unlit tree` and `brd tree` print the same tree, and `unlit run --milestone <a finished one> --branch-prefix x
     --dry-run` lists it as already done.

This was tried in a temporary data folder from the spec's worktree: 209 cards and 185 comments came in, and the six
lists were equal; only `root_path` differed, as the folder did.

After the import the two boards go their own ways (section 9, B5).

## 5. The milestone

**Recommended: roadmap item 5.1, cut to its done-when.** "A board with an unchained subtask or a wrong parent is refused
before any harness starts": two card-shape rules and the refusal, in `unlit`'s own preflight.

Why: it is real work the roadmap already wants next; it is small; it touches only this repository; it changes the engine
being tested, which is safe because the installed tool is a fixed copy; and no other session depends on it.

The shape the cut should have, so the run exercises what a milestone run does (parallel lanes, a merged base, Integrate,
rollup, comments), in about three stories and five or six cards:

- two stories with no blockers, one per rule (an unchained subtask; a wrong parent or depth), each a pure rule with its
  tests;
- one story blocked by both: the refusal in the milestone, story and board preflight and in `--dry-run`, then the docs
  and the section in `docs/project/engine-deviations.md` (a board `am` would run is now refused).

Its spec is `2026-12-07-m051-card-shape-rules-design.md` (which rules exactly, their messages, the one recorded answer
they change), and its cut is three stories and six cards, every subtask chained, as the rule being built demands. The
cards are made by `docs/superpowers/plans/m051-cards.sh` with `unlit add` and `unlit block`, following the
`setup-milestone` rules by hand, because that skill writes to `brd` (section 9, B4). The script is run once, after the
import of section 4, from the repository's root; it prints the milestone's id.

Alternatives:

- **Board follow-ups** (`e56e0679`, `in_progress` on the `brd` board): another session is working it with `am`. Out.
- **Driving a finished milestone again** (the audits milestone, 3 stories and 7 cards) from its old base, result thrown
  away: the closest comparison with `am`'s own record, but not real work, and it pays for it in tokens.
- **A docs-only milestone** (the roadmap and README after phase 03): cheapest, but the gates prove nothing about it and
  no two lanes touch code.
- **Item 5.2**: edits a skill other sessions use. Out.
- **Final verification inside the engine** (deferred in phase 03): changes what a run records. Too large for a first run.

## 6. The run

Branch prefix `m051` (check `git branch --list 'm051/*' 'm051-integrate'` is empty; the spec's own branch, `m051-spec`,
is not one of the run's names). Base branch `dev`, which holds milestone 5.

1. **Dry run.** `unlit run --milestone "M05.1" --branch-prefix m051 --base-branch dev --dry-run --pretty`. Read the
   plan: stories S1 and S2 at level 0, each with one subtask on `dev`; S3 at level 1 on `m051/base-<its short id>`,
   merged from S1 and S2, its four subtasks each on the one before it.
2. **One card first.** `unlit run --card <first subtask> --branch-prefix m051 --base-branch dev` with the three gates
   (from the profile, or passed as `--verify`). This is the cheapest proof that a real `claude` plans, implements, is
   reviewed and is verified under `unlit`. Then dry-run the milestone again: the card must show as done and the next
   subtask must be based on its branch. If it does not, that is a finding; start the milestone under a new prefix.
3. **The milestone.** The same `run --milestone` without `--dry-run`, with `--detach` and `--max-concurrent 2`.
4. **One pause and resume, on purpose.** While a story runs: `unlit pause <run>`, wait for the run to park, then
   `unlit resume <run> --verify ...` with the three gates. Resume is the riskiest carried mechanism and the scenarios
   only prove it against the stand-in.

**Watching.** `unlit watch --all --follow --from-now`, filtered to the lines that need action (a run `escalated`, `done`
or `failed`; a story `escalated` or `failed`), as `am` runs are watched. `unlit status <run> --pretty` and
`unlit logs` on demand. The first line of the stream carries the version under the key `am`; that is a carried contract.
The `afk`, `feature` and `setup-milestone` skills are not used in this session: they call `am` and `brd`.

**On an escalation**, read `unlit status`, the attempt's `unlit logs` and the board comment, then decide which it is:

- **The card's** (the agent ran out of time or attempts, a gate fails, a usage limit): handle it as an `am` escalation
  is handled, then `unlit resume <run>` with the three gates.
- **`unlit`'s** (a traceback, a wrong status, a lost event, a refused resume, a board or git state that does not match
  the run): do not patch the installed tool. Write the finding down. Fix it on a branch with a failing test first, land
  it, reinstall the environment at the new commit while no `unlit` run is live, then resume. If the run cannot be resumed
  across the fix, `unlit cancel` or `unlit reset` it and start again under a new prefix; whether a store written by one
  commit resumes under the next was not checked.
- **A collision with `am`** (a git lock error, a worktree that vanished): pause, and take the way back of section 8.

When the run is `done`: the three gates and the scenario tier on `m051-integrate`, then `/audit` on that branch as
`CLAUDE.md` asks for an `am` run, then the pull request into `dev`.

## 7. What parity is checked against, and when it passes

Agents do not repeat themselves, so the content of the work is judged by the gates and the audit, not compared. What is
compared is the tool's behaviour, against three things that can be read without touching `am`'s data: the frozen
contracts (phase 03 design, section 3), the scenario recordings of the milestone families, and what `am` left in this
repository for its own milestones (branch layout in git, comments on the board).

The item passes when all of these hold:

1. The import lost nothing (section 4).
2. The milestone ended `done` under `unlit` alone: every card `done` on `unlit`'s board, each story and the milestone
   rolled up, one outcome comment per outcome with author `unlit` and an `unlit-key:` line.
3. Git is as `am` would leave it: `m051/task-*` branches stacked in card order, the merged base for the two-blocker
   story, `m051-integrate` holding every story, `dev` untouched.
4. The three gates and the scenario tier pass on `m051-integrate`, and the audit's status is `clean` after its fixes.
5. Every command printed the frozen envelope with exit code 0, 1 or 3; `unlit events <run>` is in `gseq` order and holds
   only the ten kinds; `unlit status` agrees with the board and with git.
6. The pause and resume of section 6 repeated no finished phase and lost none.
7. `brd` and `am` are as they were: `brd.db` unchanged by this session, no `am` run of another session disturbed, no file
   added to `~/.local/bin`, `~/.claude` untouched.
8. Every `unlit` defect met is written down with what closed it (a test, a scenario or a deviation section).

An escalation that was the card's does not fail the item. An `unlit` defect does not fail it either, if it was fixed and
the run then finished; a run finished by `am`, or by hand, does.

The result is a short report, `docs/project/parity-run.md`: the run id, the commit installed, each criterion with its
evidence, and the findings.

## 8. Risks beside live `am` runs, and the way back

| Risk | What limits it |
|---|---|
| **Branch names**: both tools derive the same names from a prefix | A prefix no `am` run uses (`m051`); `unlit` works on no branch outside its prefix and its base |
| **Worktree folder**: both use `<repo>/.claude/worktrees/` | The prefix is the first path segment, so the folders differ |
| **The git lock is not shared**: each tool keeps its repository lock in its own data folder, so an `am` run and an `unlit` run in one repository do not wait for each other on `git fetch`, `git worktree prune` and `git worktree add` | Start only when no `am` run is live in this repository and start none there until the run ends; `am` runs in other repositories are not touched. Or use a clone (question 2) |
| **Claims are not shared**: `am` would run a card `unlit` is running | The milestone's cards exist only on `unlit`'s board |
| **An agent runs `brd` or `am` by habit** (global `CLAUDE.md` and the plugin's skills name them; agents inherit both, as they do under `am`) | The role files name no tool; the new cards are unknown to `brd`, so a stray command fails. Checked afterwards by criterion 7 |
| **One Claude usage limit and one machine's memory** for `am`'s runs and this one | `--max-concurrent 2`; `--max-limit-wait` so a limit waits and does not escalate; checkpoints make a resume lose nothing |
| **The session ends mid-run** | `--detach`; the run's log and report lie under `~/.local/share/unlit/runs/<run>/` |
| **The tool changes under the run** | The install is a fixed copy, never editable, never reinstalled during a run |

**The way back**, at any point:

1. `unlit cancel <run>` (or `unlit reset <run>` when nothing drives it).
2. Remove what the run made, and only that: the worktrees under `.claude/worktrees/m051*`, the branches `m051/*` and
   `m051-integrate`, the refs under `refs/unlit/stale/`.
3. Delete the private environment and drop the `PATH` line. `~/.local/share/unlit` may stay (it is read by nothing else)
   or be emptied with `unlit forget`.
4. `brd` and `am` were never touched, so there is nothing to restore. The milestone can be set up in `brd` and run by
   `am` as before.

## 9. Gaps found

**Blocking** (the run cannot start, or cannot be trusted, until each is closed):

- **B1. Closed.** Milestone 5 is landed: pull request 37 on `dev`, pull request 39 on `main`. The install is built from
  `dev`'s head and the run starts from `dev`.
- **B2. `unlit` has never started a real `claude`.** The launch, the result file, the usage-limit reader and isolation
  are proved against the stand-in only. Closed by step 2 of section 6; expect findings there.
- **B3. No lock shared with `am`** in one repository (section 8). Closed by the precondition or by a clone.
- **B4. Closed but for one step.** The milestone has its spec and its cards as a script (section 5). The cards exist
  on `unlit`'s board once the script is run, after the import.
- **B5. The boards part at the import.** Other sessions keep writing this repository's `brd` board, and `unlit import`
  replaces a whole project: it cannot merge a later snapshot into a board that holds the new milestone. Which board is
  the record, and how the two are joined at item 4.3, must be decided before the cards are written (question 3).

**Not blocking:**

- **N1. The data folder moves only with `XDG_DATA_HOME`**, which also moves `brd`'s, `am`'s and `uv`'s folders for the
  process and its agents. So a rehearsal in a throwaway folder is not a fair one. The real folder is empty, so the run
  does not need a rehearsal; a variable of `unlit`'s own would be a small later card.
- **N2. Resume across two installed commits** was not checked (section 6).
- **N3. The roadmap** shows item 4.4 `not_started` and Q2 `open`; both are settled.
- **N4. `CLAUDE.md` and the global instructions speak of `am` runs.** The shepherd applies them to the `unlit` run by
  hand; rewording them is item 4.3.

## 10. Questions for the maintainer

Answered on 2026-12-07: every recommendation below is approved.

1. **Where does the install live?** A private environment on one session's `PATH`, or `uv tool install`, which puts
   `unlit` and `un` in `~/.local/bin` for every session. **Recommended: the private environment**; the other is the
   switch itself.
2. **The same checkout or a clone?** **Recommended: the main checkout, started only when no `am` run is live in this
   repository**, with no `am` run started there until it ends. If that cannot be promised, a clone of the repository
   with its own registered project removes every shared git state, at the price of a second root to relink later
   (`unlit init --relink`).
3. **Which board is the record?** **Recommended: `brd` stays the record for everything but the parity milestone, which
   lives only on `unlit`'s board.** At item 4.3 a fresh `brd` snapshot is imported and the parity milestone is added
   back from an `unlit export` taken first; that join is done once, by hand.
4. **All of item 5.1, or the cut of section 5?** **Recommended: the cut**; anything 5.1 still wants becomes a second
   milestone, run after the switch.
5. **Base branch.** **Recommended: wait for pull request 37, then `dev`**, passed as `--base-branch dev`, and leave
   `unlit.toml` as it is. (Pull request 37 has landed; nothing is waited for.)
6. **One card before the milestone** (section 6, step 2)? **Recommended: yes.** It costs one card's tokens and finds a
   launch defect before three lanes are open.
