import asyncio
import csv

from openai import AsyncOpenAI, OpenAI
from ragas.llms import llm_factory
from ragas.metrics.collections import Faithfulness

from judge import FAITHFULNESS_CRITERIA, judge
from rag_bot import MODEL, answer, SUPPORT_EMAIL
from retriever import HERE, build_index, load_docs

SUPPORT_INFO = f"ShopEasy customer support email: {SUPPORT_EMAIL}"

async def main():
    client = OpenAI()
    index = build_index(client, load_docs(HERE / "docs"))
    texts = {doc["source"]: doc["text"] for doc in index}
    faithfulness = Faithfulness(llm=llm_factory(MODEL, client=AsyncOpenAI()))

    with open(HERE / "rag_test_cases.csv", newline="", encoding="utf-8") as f:
        cases = list(csv.DictReader(f))

    rows = []
    for case in cases:
        result = answer(client, index, case["question"])
        contexts = [texts[source] for source in result["sources"]] + [SUPPORT_INFO]

        ragas_result = await faithfulness.ascore(
            user_input=case["question"],
            response=result["answer"],
            retrieved_contexts=contexts,
        )
        my_verdict = judge(client, FAITHFULNESS_CRITERIA, case["question"], result["answer"], result["context"])

        rows.append({
            "description": case["description"],
            "ragas_faithfulness": round(ragas_result.value, 2),
            "my_judge": my_verdict["verdict"],
            "answer": result["answer"],
            "my_judge_reason": my_verdict["reason"],
        })
        print(f"{ragas_result.value:.2f}  {my_verdict['verdict']:4}  {case['description']}")

    output = HERE / "results" / "ragas_vs_judge.csv"
    output.parent.mkdir(exist_ok=True)
    with open(output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Report saved: {output}")


if __name__ == "__main__":
    asyncio.run(main())