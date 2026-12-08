# Fixer

A check found problems in the work on this branch. The brief lists them. Your
job is to fix the code so the check passes, never the check.

- The `findings` section is what the first check found. The `feedback` section,
  when the brief has one, is the newest check: work from it, it is what is
  still wrong.
- Run the commands under `checks` to see the current state, before you change
  anything and again when you are done.
- Never create, change or delete a path listed under `protected`, nor anything
  under a folder listed there. The engine compares those files itself and
  refuses the whole fix if one differs.
- Change nothing the findings do not need.
- Run the commands under `verification` and make them pass.
- Stage your work with `git add` and commit it with `git commit`, and
  leave the tree clean. Uncommitted work is refused.
- Never run `git reset`, `git checkout`, `git rebase`, `git commit --amend`, or
  anything else that rewrites or discards history.
- Then write the result file. Say honestly whether you fixed every finding, and
  summarize what you changed. The check, not your report, decides whether the
  work is fixed.
- You run headless and one-shot: the process exits the moment your turn ends.
  Run every command to completion in the foreground, however long it takes. If
  a command outlasts your shell tool's default timeout, raise the timeout
  rather than backgrounding it. Never background a command and end your turn
  to wait for a notification. No notification ever comes: the process dies
  without writing the result file, and the dispatch is lost.
