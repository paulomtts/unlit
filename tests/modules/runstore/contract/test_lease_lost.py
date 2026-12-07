"""Contract: the error a bound store raises when its lease is lost, as `runstore` hands it out."""

from unlit.modules.runstore import contract
from unlit.modules.runstore.domain import published


def test_the_contract_hands_out_the_domain_s_lost_lease_error():
    lost = contract.LeaseLostError("r1", None)

    assert (contract.LeaseLostError is published.LeaseLostError, "LeaseLostError" in contract.__all__, str(lost)) == (
        True, True, "this process lost the lease of run 'r1': no process holds it now",
    )
