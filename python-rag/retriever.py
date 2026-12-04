import csv
import math
from pathlib import Path

from openai import OpenAI

EMBEDDING_MODEL = "text-embedding-3-small"
HERE = Path(__file__).parent


def load_docs(folder):
    """Read every .md file in a folder. Return a list of {"source", "text"}."""
    docs = []
    for path in sorted(Path(folder).glob("*.md")):
        docs.append({"source": path.name, "text": path.read_text(encoding="utf-8")})
    return docs


def embed(client, texts):
    """Turn a list of texts into a list of embeddings, in one API call."""
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=texts)
    return [item.embedding for item in response.data]


def cosine_similarity(a, b):
    """Higher means more similar."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def build_index(client, docs):
    """Embed every document once. Return the docs with their embeddings."""
    embeddings = embed(client, [d["text"] for d in docs])
    return [{**doc, "embedding": emb} for doc, emb in zip(docs, embeddings)]


def retrieve(client, index, question, k=2):
    """Return the k most similar documents as (score, source) pairs, best first."""
    question_embedding = embed(client, [question])[0]
    scored = [
        (cosine_similarity(question_embedding, doc["embedding"]), doc["source"])
        for doc in index
    ]
    scored.sort(reverse=True)
    return scored[:k]


if __name__ == "__main__":
    client = OpenAI()
    index = build_index(client, load_docs(HERE / "docs"))
    with open(HERE / "rag_test_cases.csv", encoding="utf-8", newline="") as f:
        cases = list(csv.DictReader(f))

    for case in cases:
        print(f"\n{case['question']}")
        print(f"  expected: {case['expected_sources']}")
        for score, source in retrieve(client, index, case["question"], k=3):
            print(f"  {score:.3f}  {source}")