"""Shared embedding helpers for day 7 and later.

embed() turns texts into vectors with the Azure embedding deployment;
cosine() scores how close two vectors are. build_index.py and search.py
(and the day 8 agent tool) import these instead of copying them.
"""

import math
import os
import sys

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

EMBED_MODEL = os.getenv("EMBED_MODEL_NAME")
if not EMBED_MODEL:
    sys.exit("EMBED_MODEL_NAME is not set (locally: .env; in CI: a repo variable)")  # fail fast, not a 404 later

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(base_url=os.getenv("MODEL_ENDPOINT"), api_key=os.getenv("MODEL_API_KEY"))
    return _client


def embed(texts: list[str]) -> tuple[list[list[float]], int]:
    """Embed several texts in one call. Returns (vectors in input order, tokens used)."""
    r = _get_client().embeddings.create(model=EMBED_MODEL, input=texts)
    return [item.embedding for item in r.data], r.usage.prompt_tokens


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    len_a = math.sqrt(sum(x * x for x in a))
    len_b = math.sqrt(sum(y * y for y in b))
    return dot / (len_a * len_b)
