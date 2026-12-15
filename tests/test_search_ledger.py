import pytest

from latency_optimization.desk_agent import call_tool, load_items


@pytest.mark.parametrize("state", ["CA", "ca", "Ca."])
def test_search_ledger_ignores_shop_state_regardless_of_case(state):
    item = next(item for item in load_items("final") if item["id"] == "Q2-001")

    def search(shop):
        return call_tool(item, "search_ledger", {"shop": shop, "flagged_only": True})

    expected = search("Copper State Collision")
    assert expected.startswith("4 rows match;")
    assert search(f"copper state collision, {state}") == expected
