import csv
import json
from openai import OpenAI

MODEL = "gpt-6-sol"   # use the model ID from your Promptfoo config

def load_test_cases(path):
    """Read test cases from a CSV file. Return a list of dictionaries."""
    with open(path, encoding="utf-8", newline="") as f:
        cases = list(csv.DictReader(f))

    for case in cases:
        # TODO: if case["must_contain_any"] has text, split it on "|" into a list
        if case.get("must_contain_any"):
            case["must_contain_any"] = [v.strip() for v in case["must_contain_any"].split("|")]

    return cases


def load_system_prompt(path):
    """Read a Promptfoo prompt file and return the system prompt text."""
    # TODO: open the file with json.load, and return the "content"
    #       of the first message (the one with role "system")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    for message in data:
        if message.get("role") == "system":
            return message["content"]
    raise ValueError(f"No system message found in {path}")


def ask_bot(client, system_prompt, question):
    """Send one question to the model and return the answer text."""
    response = client.responses.create(
        model=MODEL,
        instructions=system_prompt,
        input=question,
    )
    return response.output_text