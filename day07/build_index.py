"""Day 7: embed every past-fix note once and save the vectors to a JSON index.

Run again whenever a note is added or changed:
    python day07/build_index.py
"""

import json
import time
from pathlib import Path

from embed import EMBED_MODEL, embed

ROOT = Path(__file__).resolve().parent.parent
NOTES_DIR = ROOT / "notes" / "past-fixes"
INDEX_FILE = ROOT / "notes" / "index.json"


def main() -> None:
    files = sorted(NOTES_DIR.glob("*.md"))
    if not files:
        raise SystemExit(f"No .md notes found in {NOTES_DIR}")

    texts = [f.read_text(encoding="utf-8") for f in files]

    start = time.perf_counter()
    vectors, tokens = embed(texts)  # one call for all notes
    seconds = time.perf_counter() - start

    index = {
        "model": EMBED_MODEL,  # search.py checks this: vectors from different models can't be compared
        "notes": [
            {"file": f.name, "text": text, "vector": vec}
            for f, text, vec in zip(files, texts, vectors, strict=True)
        ],
    }
    INDEX_FILE.write_text(json.dumps(index), encoding="utf-8")

    size_kb = INDEX_FILE.stat().st_size / 1024
    print(f"Embedded {len(files)} notes with {EMBED_MODEL} in {seconds:.1f} s")
    print(f"tokens: {tokens} | vector length: {len(vectors[0])}")
    print(f"saved {INDEX_FILE.relative_to(ROOT)} ({size_kb:.0f} KB)")


if __name__ == "__main__":
    main()
