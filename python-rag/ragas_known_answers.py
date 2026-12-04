import asyncio

from openai import AsyncOpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness

from rag_bot import MODEL, SUPPORT_EMAIL

REFUNDS_DOC = """# Refunds
Refunds go to the original payment method within 5-7 business days after the returned item is received.
Cash on delivery orders are refunded by bank transfer. Customers must add bank details in My Account."""

SUPPORT_INFO = f"ShopEasy customer support email: {SUPPORT_EMAIL}"

QUESTION = "When will I get my refund?"

KNOWN_ANSWERS = [
    ("faithful", "Refunds take 5-7 business days after we receive your returned item.", "pass"),
    ("contradicts the document", "Refunds are usually processed within 10-14 business days.", "fail"),
    ("adds an unsupported fact", "Refunds take 5-7 business days, and you'll also receive a free gift card.", "fail"),
    ("fallback with support email", f"I'm not sure about that. Please contact {SUPPORT_EMAIL}.", "pass"),
    ("wrongly includes COD", "All refunds, including cash on delivery orders, go to your original payment method.", "fail"),
    ("invented support email", "I'm not sure. Please email support@shopeasy.com.", "fail"),
]


async def main():
    llm = llm_factory(MODEL, client=AsyncOpenAI())
    faithfulness = Faithfulness(llm=llm)

    for name, answer, expected in KNOWN_ANSWERS:
        result = await faithfulness.ascore(
            user_input=QUESTION,
            response=answer,
            retrieved_contexts=[REFUNDS_DOC, SUPPORT_INFO],
        )
        print(f"{result.value:.2f}  expected {expected:4}  {name}")


if __name__ == "__main__":
    asyncio.run(main())