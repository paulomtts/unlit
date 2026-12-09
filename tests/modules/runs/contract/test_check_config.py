"""Contract: the checker settings of a run, as `runs` hands them out."""

from unlit.modules.runs import contract
from unlit.modules.runs.domain import published


def test_the_contract_hands_out_the_check_config():
    assert (contract.CheckConfig is published.CheckConfig, "CheckConfig" in contract.__all__) == (True, True)
