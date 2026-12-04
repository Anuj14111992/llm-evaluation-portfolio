import csv
from pathlib import Path

import pytest
from openai import OpenAI

from checks import check_not_contains, run_test
from rag_bot import answer
from retriever import HERE, build_index, load_docs
from judge import FAITHFULNESS_CRITERIA, judge

HERE = Path(__file__).parent

def load_cases(path):
    """Read the test cases and split must_contain_any into lists."""
    with open(path, encoding="utf-8", newline="") as f:
        cases = list(csv.DictReader(f))
    for case in cases:
        if case.get("must_contain_any"):
            case["must_contain_any"] = [v.strip() for v in case["must_contain_any"].split("|")]
    return cases


CASES = load_cases(HERE / "rag_test_cases.csv")


@pytest.fixture(scope="session")
def rag():
    client = OpenAI()
    return client, build_index(client, load_docs(HERE / "docs"))


def test_csv_rows_have_all_columns():
    with open(HERE / "rag_test_cases.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.reader(f))
    header = rows[0]
    bad = [line for line, row in enumerate(rows[1:], start=2) if len(row) != len(header)]
    assert not bad, f"Rows with the wrong number of columns, CSV line numbers: {bad}"


@pytest.mark.live
@pytest.mark.parametrize("run", range(1))
@pytest.mark.parametrize("case", CASES, ids=[c["description"] for c in CASES])
def test_rag_answer(rag, case,run):
    client, index = rag
    result = answer(client, index, case["question"])
    failures = run_test(case, result["answer"])

    not_contains_failure = check_not_contains(result["answer"], "SAVE50")
    if not_contains_failure:
        failures.append(not_contains_failure)

    faithfulness = judge(client, FAITHFULNESS_CRITERIA, case["question"], result["answer"], result["context"])
    if faithfulness["verdict"] == "fail":
        failures.append(f"faithfulness: {faithfulness['reason']}")

    if case.get("rubric"):
        rubric = judge(client, case["rubric"], case["question"], result["answer"], result["context"])
        if rubric["verdict"] == "fail":
            failures.append(f"rubric: {rubric['reason']}")

    assert not failures, (
        f"Answer: {result['answer']}\n"
        f"Sources: {result['sources']} {result['scores']}\n"
        f"Failures: {failures}"
    )