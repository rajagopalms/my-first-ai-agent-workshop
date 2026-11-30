"""Day 7 warm-up: do texts with similar meaning get similar vectors?

Embeds one query and three other texts, then prints how close each one is
to the query (cosine similarity: 1.0 = same direction, about 0 = unrelated).

Run from the repo root:  python day07/cosine_demo.py
"""

import math
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

EMBED_MODEL = os.getenv("EMBED_MODEL_NAME")
if not EMBED_MODEL:
    sys.exit("EMBED_MODEL_NAME is missing from .env")  # fail fast, not a 404 later

QUERY = "npm ERR! ETIMEDOUT"
TEXTS = [
    "connection timed out while installing packages from the registry",
    "pytest assertion failed: expected JSON in prompt",
    "Error: setup-python could not find version 3.31",
]


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))  # how much they point the same way
    len_a = math.sqrt(sum(x * x for x in a))  # length of each vector
    len_b = math.sqrt(sum(y * y for y in b))
    return dot / (len_a * len_b)  # remove size, keep only direction


def main() -> None:
    client = OpenAI(base_url=os.getenv("MODEL_ENDPOINT"), api_key=os.getenv("MODEL_API_KEY"))

    # One call for all four texts: input accepts a list, results come back in order.
    r = client.embeddings.create(model=EMBED_MODEL, input=[QUERY, *TEXTS])
    query_vec = r.data[0].embedding
    print(f"vector length: {len(query_vec)} | tokens: {r.usage.prompt_tokens}")
    print(f"self check: {cosine(query_vec, query_vec):.3f}  (must be 1.000)\n")

    print(f"query: {QUERY}")
    for text, item in zip(TEXTS, r.data[1:], strict=True):
        print(f"  {cosine(query_vec, item.embedding):.3f}  {text}")


if __name__ == "__main__":
    main()
