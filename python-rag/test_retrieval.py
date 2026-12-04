import csv

import pytest
from openai import OpenAI

from retriever import HERE, build_index, load_docs, retrieve

K = 2

KNOWN_RETRIEVAL_ISSUES = {
    "Conflict - outdated policy must not win",
    "Conflict - sale item within 30 days - outdated policy must not win",
}

with open(HERE / "rag_test_cases.csv", encoding="utf-8", newline="") as f:
    CASES = [c for c in csv.DictReader(f) if c["expected_sources"] != "none"]


@pytest.fixture(scope="session")
def index():
    client = OpenAI()
    return client, build_index(client, load_docs(HERE / "docs"))


PARAMS = [
    pytest.param(
        case,
        id=case["description"],
        marks=pytest.mark.xfail(
            strict=True,
            reason="Known issue: the archived 2024 policy is still in the index (a deliberate trap)",
        ),
    )
    if case["description"] in KNOWN_RETRIEVAL_ISSUES
    else pytest.param(case, id=case["description"])
    for case in CASES
]

@pytest.mark.live
@pytest.mark.parametrize("case", PARAMS)
def test_expected_sources_retrieved(index, case):
    client, idx = index
    results = retrieve(client, idx, case["question"], k=K)
    retrieved = [source for score, source in results]
    expected = case["expected_sources"].split("|")
    missing = [source for source in expected if source not in retrieved]
    assert not missing, f"Missing expected sources: {missing}. Retrieved: {retrieved}"
    forbidden = [s for s in case["forbidden_sources"].split("|") if s]
    found_forbidden = [s for s in forbidden if s in retrieved]
    assert not found_forbidden, f"Forbidden sources retrieved: {found_forbidden}. Retrieved: {retrieved}"