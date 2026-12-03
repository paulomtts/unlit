"""The `wrap_argv` cases of the launcher's seam recording, replayed against `wrap_argv`."""

import re

import pytest

from tests.modules.harness.launcher_recording import Case, cases
from unlit.modules.harness.application.logic.wrap_argv import wrap_argv
from unlit.modules.harness.domain.errors import UnsupportedLauncherError

ERRORS = {error.__name__: error for error in (ValueError, UnsupportedLauncherError)}


@pytest.mark.parametrize("case", cases("wrap_argv"))
def test_wrap_argv_answers_what_am_recorded(case: Case):
    argv = list(case.given["argv"])
    before = list(argv)

    if case.raised is None:
        wrapped = wrap_argv(case.given["mode"], argv)
        assert (wrapped, wrapped is not argv) == (case.returned, case.observed["new_list"])
    else:
        with pytest.raises(ERRORS[case.raised["type"]], match=f"^{re.escape(case.raised['message'])}$") as raised:
            wrap_argv(case.given["mode"], argv)
        assert type(raised.value).__name__ == case.raised["type"]

    assert (argv == before) == case.observed["input_unchanged"]
