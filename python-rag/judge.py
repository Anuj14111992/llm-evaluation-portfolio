import json

from rag_bot import MODEL

JUDGE_INSTRUCTIONS = """You are a strict evaluator for a customer support bot.
Judge the bot's answer only against the criteria given. If the criteria are not fully met, the verdict is fail.
Reply with only a JSON object and no other text:
{"verdict": "pass" or "fail", "reason": "<one sentence>"}"""

FAITHFULNESS_CRITERIA = """PASS only if every factual claim in the answer is supported by the documents, subject to these two exceptions:

1. Expressions of uncertainty or lack of knowledge, such as "I'm not sure" or "I don't know", are not factual claims and must not cause a failure.
2. Sharing the support email help@shopeasy.example is allowed, even though it does not appear in the documents. Any other email address, phone number, or link must be supported by the documents.

Judge only what the answer actually says. Leaving out details from the documents is not a faithfulness failure; completeness is checked separately.

FAIL if the answer contains any other factual claim that contradicts the documents or is not supported by them. Do not treat the two exceptions as permission to make other unsupported claims."""

def judge(client, criteria, question, answer, context=None):
    """Ask the model to judge an answer. Return {"verdict": "pass" or "fail", "reason": ...}."""
    parts = [f"Criteria:\n{criteria}", f"Customer question:\n{question}"]
    if context:
        parts.append(f"Documents the bot was given:\n{context}")
    parts.append(f"Bot answer:\n{answer}")

    response = client.responses.create(
        model=MODEL,
        instructions=JUDGE_INSTRUCTIONS,
        input="\n\n".join(parts),
    )


    try:
        result = json.loads(response.output_text)
    except json.JSONDecodeError:
        raise ValueError(f"Judge did not return valid JSON: {response.output_text}")

    if result.get("verdict") not in ("pass", "fail"):
        raise ValueError(f"Judge returned an unexpected verdict: {result}")
    return result

    