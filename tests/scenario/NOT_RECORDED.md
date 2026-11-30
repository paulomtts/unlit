# Not recorded

What cannot be recorded against `am`, one entry each, with the reason. A seam entry's heading is
`## launcher: <pin test>`, naming the test of `am`'s `tests/harness/test_launcher.py` (at `74cc2a0`) that the launcher
driver cannot reproduce from outside `am`.

## launcher: test_kill_tree_is_public_and_the_old_name_is_an_alias

It asserts the private alias `_kill_tree`. The public `kill_tree` is recorded by `kill_tree_spares_the_own_group`.

## launcher: test_only_the_grandchild_kill_launcher_test_is_soak

It checks `am`'s own test marks, not launcher behaviour.

## launcher: test_every_launcher_literal_member_is_accounted_for

It compares two of `am`'s own definitions, a type's members and a map. The map is recorded by `launchers_map`.

## launcher: test_the_isolating_launchers_hand_run_direct_the_wrapped_argv

It needs `run_direct` monkeypatched. The wrapped `Outcome.argv` is recorded by the real
`bwrap_exit_zero_captures_stdout` and `unshare_exit_zero_captures_stdout`.

## launcher: test_the_isolating_launchers_receive_the_bridge_spawn_hook

It needs `run_direct` monkeypatched to see what it is handed.

## launcher: test_an_empty_argv_never_reaches_run_direct

Its "never reaches" half needs a monkeypatch. The refusal is recorded by `bwrap_empty_argv_is_refused` and
`unshare_empty_argv_is_refused`.

## launcher: test_probe_without_a_runner_uses_the_default_runner

It needs a monkeypatch, and the default runner's answer depends on the host.
