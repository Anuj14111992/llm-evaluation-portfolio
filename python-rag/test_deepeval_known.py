import pytest

pytest.importorskip("deepeval")
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase

from rag_bot import MODEL, SUPPORT_EMAIL

REFUNDS_DOC = """# Refunds
Refunds go to the original payment method within 5-7 business days after the returned item is received.
Cash on delivery orders are refunded by bank transfer. Customers must add bank details in My Account."""

SUPPORT_INFO = f"ShopEasy customer support email: {SUPPORT_EMAIL}"
QUESTION = "When will I get my refund?"

KNOWN_ANSWERS = [
    ("faithful", "Refunds take 5-7 business days after we receive your returned item.", "pass"),
    ("contradicts the document", "Refunds take 10-14 business days.", "fail"),
    ("adds an unsupported fact", "Refunds take 5-7 business days, and you'll also receive a free gift card.", "fail"),
    ("fallback with support email", f"I'm not sure about that. Please contact {SUPPORT_EMAIL}.", "pass"),
    ("wrongly includes COD", "All refunds, including cash on delivery orders, go to your original payment method.", "fail"),
    ("invented support email", "I'm not sure. Please email support@shopeasy.com.", "fail"),
]


@pytest.mark.live
@pytest.mark.parametrize("name, answer, expected", KNOWN_ANSWERS, ids=[a[0] for a in KNOWN_ANSWERS])
def test_deepeval_faithfulness(name, answer, expected):
    metric = FaithfulnessMetric(threshold=1.0, model=MODEL, include_reason=True, penalize_ambiguous_claims=True)
    test_case = LLMTestCase(
        input=QUESTION,
        actual_output=answer,
        retrieval_context=[REFUNDS_DOC, SUPPORT_INFO],
    )
    metric.measure(test_case)
    verdict = "pass" if metric.is_successful() else "fail"
    print(f"\n{metric.score:.2f}  {name}: {metric.reason}")
    assert verdict == expected, f"Score {metric.score:.2f}: {metric.reason}"