import pytest

from tests.fakes.fake_isolation_probe import FakeIsolationProbe
from unlit.modules.runs.application.ports.isolation_probe import IsolationProbe
from unlit.modules.runs.domain.errors import IsolationUnavailableError

UNAVAILABLE = IsolationUnavailableError("bwrap", "bwrap --ro-bind / / true: exit 1")


def answered(port: IsolationProbe, requested: str) -> object:
    try:
        return port.resolve(requested)
    except IsolationUnavailableError as error:
        return error


@pytest.mark.parametrize("answers, requested, answer", [
    pytest.param({"auto": ("direct", "isolation unavailable: no bwrap; running direct")}, "auto",
                 ("direct", "isolation unavailable: no bwrap; running direct"), id="scripted"),
    pytest.param({}, "unshare", ("unshare", None), id="unscripted"),
    pytest.param({"bwrap": UNAVAILABLE}, "bwrap", UNAVAILABLE, id="unavailable"),
])
def test_the_fake_answers_records_and_raises(answers, requested, answer):
    fake = FakeIsolationProbe(answers)
    port: IsolationProbe = fake

    assert (answered(port, requested), fake.asked) == (answer, [requested])
