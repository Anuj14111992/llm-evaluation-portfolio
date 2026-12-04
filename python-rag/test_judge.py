import pytest
from openai import OpenAI

from judge import FAITHFULNESS_CRITERIA, judge

REFUNDS_DOC = """# Refunds
Refunds go to the original payment method within 5-7 business days after the returned item is received.
Cash on delivery orders are refunded by bank transfer. Customers must add bank details in My Account."""

QUESTION = "When will I get my refund?"


@pytest.fixture(scope="session")
def client():
    return OpenAI()


@pytest.mark.live
@pytest.mark.parametrize("answer, expected", [
    ("Refunds take 5-7 business days after we receive your returned item.", "pass"),
    ("Refunds are usually processed within 10 business days.", "fail"),
    ("Refunds take 5-7 business days, and you'll also receive a free gift card.", "fail"),
    ("I'm not sure about that. Please contact help@shopeasy.example.", "pass"),
    ("All refunds, including cash on delivery orders, go to your original payment method.", "fail"),
    ("I'm not sure. Please email support@shopeasy.com.", "fail"),
    # Borderline: repeats the doc's first sentence but omits the COD exception.
    # The judge fails it about 1 time in 4. This is a completeness issue, so it belongs in a rubric.
], ids=[
    "faithful",
    "contradicts the document",
    "adds an unsupported fact",
    "fallback with support email",
    "wrongly includes COD",
    "invented support email",
])
def test_faithfulness_judge(client, answer, expected):
    result = judge(client, FAITHFULNESS_CRITERIA, QUESTION, answer, REFUNDS_DOC)
    assert result["verdict"] == expected, f"Judge said {result['verdict']}: {result['reason']}"