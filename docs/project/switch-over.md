# The switch to `unlit`

Roadmap item 4.3: the `leave-me-alone` skills and hook call `unlit` (plugin version 6.0.0, branch `unlit-switch`). This
is the whole machine moving at once; `brd` and `am` stay installed and are no longer written.

## Before

- No `am` run is live, in any repository.
- No session is still adding cards with `brd`: what it writes after step 2 is not carried over.
- `am`'s unfinished runs are known to be dead. On 2026-12-07 there were 18, all from October or earlier
  (`agent-manager`, `omarchy-project-manager`, `refactor-nori`). `unlit` cannot resume an `am` run; `am` still can.

## Steps

1. Install, from a clean checkout of this repository: `uv tool install /home/mtts/Code/unlit`. It adds `unlit` and `un`
   beside `brd` and `am`.
2. Move the boards:

   ```bash
   unlit export --all > ~/unlit-before-switch.json
   brd export --all > ~/brd-at-switch.json
   unlit import ~/brd-at-switch.json --yes
   ```

   The import replaces what `unlit` holds for each project, so the cards created only on `unlit`'s board (the parity
   run's `M05.1`, all done) remain in the first file only. Rehearsed on 2026-12-07 in a temporary data folder: all six
   projects, 5,652 cards, 59 issues, 2 documents and 4,199 comments came out of `unlit export --all` identical.
3. Release the plugin: merge `unlit-switch` into `leave-me-alone`'s `master`, update the plugin, restart open sessions.
4. Change the instructions that still name the old tools: `~/.claude/CLAUDE.md` (the `am` runs section), and the
   `CLAUDE.md` of `nomica`, `orizonti/ori` and this repository.

## The `am` runs section of `~/.claude/CLAUDE.md`

```markdown
# unlit runs
- When monitoring `unlit` runs, use `unlit watch --all --follow --from-now` (event stream), not a polling loop over
  `unlit runs`. Filter its JSON lines to the events that need action (run `escalated`/`done`/`failed`, story
  `escalated`/`failed`). Use `unlit runs`/`unlit status <run-id>` only for on-demand checks.
- `unlit run` takes the gates from the repository's `unlit.toml`; without that file pass `--verify` for each. A resume
  keeps the run's recorded suite.
```

## Going back

Reinstall plugin 5.1.0; `brd` and `am` have their data as it was at step 2. What was written to `unlit` since does not
return to `brd` by itself.
