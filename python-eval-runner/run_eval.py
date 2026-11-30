import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from openai import OpenAI

from bot import MODEL, ask_bot, load_system_prompt, load_test_cases
from checks import run_test

HERE = Path(__file__).parent


def parse_args():
    parser = argparse.ArgumentParser(description="Run ShopEasy LLM evals against the live model.")
    parser.add_argument("--cases", type=Path, default=HERE / "data" / "test_cases.csv",
                        help="CSV file of test cases")
    parser.add_argument("--prompt", type=Path, default=HERE.parent / "shopeasy-eval" / "prompt_v3.json",
                        help="Promptfoo prompt file containing the system prompt")
    parser.add_argument("--repeat", type=int, default=1,
                        help="run each test this many times")
    parser.add_argument("--output", type=Path, default=HERE / "results" / "results.json",
                        help="where to save the JSON report")
    return parser.parse_args()


def smoke_test(client, system_prompt):
    """Make one call before the suite. Stop early if setup is broken."""
    try:
        ask_bot(client, system_prompt, "Hello")
    except Exception as e:
        print(f"Setup check failed, no tests were run: {e}")
        sys.exit(2)


def run_case(client, system_prompt, case):
    """Ask one question and check the answer. Return status, answer, and failures."""
    try:
        answer = ask_bot(client, system_prompt, case["question"])
    except Exception as e:
        return {"status": "error", "answer": None, "failures": [str(e)]}
    failures = run_test(case, answer)
    return {"status": "pass" if not failures else "fail", "answer": answer, "failures": failures}


def main():
    args = parse_args()
    client = OpenAI()
    system_prompt = load_system_prompt(args.prompt)
    cases = load_test_cases(args.cases)
    if not cases:
        print(f"No test cases found in {args.cases}, no tests were run.")
        sys.exit(2)
    smoke_test(client, system_prompt)

    results = []
    for case in cases:
        for run in range(1, args.repeat + 1):
            outcome = run_case(client, system_prompt, case)
            results.append({
                "description": case["description"],
                "question": case["question"],
                "run": run,
                **outcome,
            })
            print(f"{outcome['status'].upper()}: {case['description']} (run {run})")
            for failure in outcome["failures"]:
                print(f"   - {failure}")

    # TODO 1: Count passed, failed, and errors, and print one summary line.
    passed = sum(1 for r in results if r["status"] == "pass")
    failed = sum(1 for r in results if r["status"] == "fail")
    errors = sum(1 for r in results if r["status"] == "error")
    print(f"\nSummary: {passed} passed, {failed} failed, {errors} errors")

    # TODO 2: Save a report to args.output, with this shape:
    #   {"model": MODEL, "prompt_file": ..., "timestamp": ..., "results": results}
    #   Hints:
    #   - Create the folder first: args.output.parent.mkdir(parents=True, exist_ok=True)
    #   - Timestamp: datetime.now().isoformat(timespec="seconds")
    #   - json can't save a Path object, so use str(args.prompt)
    report = {
        "model": MODEL,
        "prompt_file": str(args.prompt),
        "timestamp": datetime.now().isoformat(timespec="seconds"),
        "results": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print(f"Report saved to {args.output}")

    # TODO 3: Exit with code 0 if every result passed, otherwise 1.
    if failed > 0 or errors > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()