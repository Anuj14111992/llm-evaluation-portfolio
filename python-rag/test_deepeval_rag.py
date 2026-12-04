import pytest
pytest.importorskip("deepeval")

from deepeval import assert_test
from deepeval.metrics import FaithfulnessMetric, GEval
from deepeval.test_case import LLMTestCase, SingleTurnParams
from openai import OpenAI

from rag_bot import MODEL, answer, SUPPORT_EMAIL
from retriever import HERE, build_index, load_docs
from test_rag import CASES

SUPPORT_INFO = f"ShopEasy customer support email: {SUPPORT_EMAIL}"


@pytest.fixture(scope="session")
def rag():
    client = OpenAI()
    index = build_index(client, load_docs(HERE / "docs"))
    texts = {doc["source"]: doc["text"] for doc in index}
    return client, index, texts


@pytest.mark.live
@pytest.mark.parametrize("case", CASES, ids=[c["description"] for c in CASES])
def test_rag_with_deepeval(rag, case):
    client, index, texts = rag
    result = answer(client, index, case["question"])
    test_case = LLMTestCase(
        input=case["question"],
        actual_output=result["answer"],
        retrieval_context=[texts[source] for source in result["sources"]] + [SUPPORT_INFO],
    )

    metrics = [FaithfulnessMetric(threshold=1.0, model=MODEL, include_reason=True)]  # use the setting you chose in Step 3
    if case.get("rubric"):
        metrics.append(GEval(
            name="Rubric",
            criteria=case["rubric"],
            evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT],
            strict_mode=True,
            model=MODEL,
        ))
    assert_test(test_case, metrics)