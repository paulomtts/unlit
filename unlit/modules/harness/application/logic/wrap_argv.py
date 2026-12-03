from unlit.modules.harness.domain.launcher_form import LauncherForm


def wrap_argv(mode: str, argv: list[str]) -> list[str]:
    """The argv that runs `argv` under launcher `mode`: the mode's prefix, then `argv` word for word, as a new list;
    never a shell string. Spawns nothing.

    Refused in this order: an empty `argv` (`ValueError`, whatever the mode), then `container` and any name that is not
    a launcher mode (`UnsupportedLauncherError`).
    """
    if not argv:
        raise ValueError("launcher argv is empty: there is no program to run")
    return LauncherForm.of(mode).wrap(argv)
