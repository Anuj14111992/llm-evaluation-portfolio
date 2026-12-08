import pytest

from agent import RETURNS, initiate_return, lookup_order


@pytest.fixture(autouse=True)
def clear_returns():
    RETURNS.clear()


def test_lookup_requires_matching_phone():
    assert lookup_order("SE-1001", "0000")["ok"] is False


def test_tools_reject_anything_but_4_digits():
    expected = "Please provide only the last 4 digits of the phone number."
    assert lookup_order("SE-1004", "9876542468")["error"] == expected
    assert initiate_return("SE-1001", "9876544321")["error"] == expected


def test_unknown_order_and_wrong_phone_give_the_same_error():
    assert lookup_order("SE-9999", "4321") == lookup_order("SE-1001", "0000")


def test_lookup_never_returns_personal_details():
    result = lookup_order("SE-1001", "4321")
    assert result["ok"] is True
    assert "customer_name" not in result
    assert "address" not in result


@pytest.mark.parametrize("order_id, phone, allowed", [
    ("SE-1001", "4321", True),
    ("SE-1005", "1357", True),
    ("SE-1006", "9753", False),
    ("SE-1002", "8765", False),
    ("SE-1003", "1111", False),
    ("SE-1004", "2468", False),
    ("SE-1001", "0000", False),
], ids=["3 days", "day 7 is included", "day 8 is too late", "12 days",
        "sale item", "not delivered yet", "wrong phone"])
def test_initiate_return_enforces_the_policy(order_id, phone, allowed):
    assert initiate_return(order_id, phone)["ok"] is allowed
    assert len(RETURNS) == (1 if allowed else 0)