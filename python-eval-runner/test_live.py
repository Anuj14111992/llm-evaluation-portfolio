import pytest
from openai import OpenAI
from checks import run_test
from pathlib import Path
from bot import load_test_cases, load_system_prompt, ask_bot

HERE = Path(__file__).parent

CASES = load_test_cases(HERE / "data" / "test_cases.csv")


@pytest.fixture(scope="session")
def client():
    return OpenAI()


@pytest.fixture(scope="session")
def system_prompt():
    return load_system_prompt(HERE.parent / "shopeasy-eval" / "prompt_v3.json")


@pytest.mark.live
@pytest.mark.parametrize("case", CASES, ids=[c["description"] for c in CASES])
def test_live_answer(client, system_prompt, case):
    answer = ask_bot(client, system_prompt, case["question"])
    failures = run_test(case, answer)
    assert not failures, f"Answer: {answer}\nFailures: {failures}"