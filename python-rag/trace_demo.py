from openai import OpenAI

from rag_bot import answer, langfuse
from retriever import HERE, build_index, load_docs

QUESTIONS = [
    "Can I return a sale item within 30 days?",
    "Do you have any discount codes?",
    "Where is your nearest store?",
]

client = OpenAI()
index = build_index(client, load_docs(HERE / "docs"))

for question in QUESTIONS:
    result = answer(client, index, question)
    print(f"{question}\n  → {result['answer']}\n")

langfuse.flush()