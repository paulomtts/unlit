"""Unit: what `runstore`'s domain hands out as it is."""

from unlit.modules.runstore.domain import errors, published


def test_the_lost_lease_error_is_the_domain_s_own_class():
    assert (
        published.LeaseLostError is errors.LeaseLostError,
        issubclass(published.LeaseLostError, Exception),
        issubclass(published.LeaseLostError, BaseException),
    ) == (True, False, True)
