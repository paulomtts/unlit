from unlit.modules.harness.domain.launcher_form import LauncherForm


def test_a_form_puts_its_prefix_before_a_new_list():
    argv = ["claude", "-p", "hi"]

    wrapped = LauncherForm(("x", "--y")).wrap(argv)

    assert (wrapped, wrapped is argv, argv) == (["x", "--y", "claude", "-p", "hi"], False, ["claude", "-p", "hi"])
