"""Day 7: search the past-fix notes by meaning.

Embeds the query (the notes were embedded once by build_index.py), scores it
against every note with cosine similarity, and prints the top matches.

    python day07/search.py "npm ERR! ETIMEDOUT"
    python day07/search.py "No space left on device" --top 5
"""

import argparse
import json
from pathlib import Path

from embed import EMBED_MODEL, cosine, embed

ROOT = Path(__file__).resolve().parent.parent
INDEX_FILE = ROOT / "notes" / "index.json"


def load_index() -> list[dict]:
    if not INDEX_FILE.exists():
        raise SystemExit("No index yet. Run: python day07/build_index.py")
    index = json.loads(INDEX_FILE.read_text(encoding="utf-8"))
    if index["model"] != EMBED_MODEL:
        raise SystemExit(
            f"Index was built with {index['model']}, but .env says {EMBED_MODEL}. "
            "Rebuild: python day07/build_index.py"
        )
    return index["notes"]


def search(query: str, top: int = 3) -> list[tuple[float, dict]]:
    """Return the `top` best notes as (score, note), best first."""
    notes = load_index()
    [query_vec], _ = embed([query])
    scored = [(cosine(query_vec, note["vector"]), note) for note in notes]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:top]


def main() -> None:
    parser = argparse.ArgumentParser(description="Search past-fix notes by meaning.")
    parser.add_argument("query", help="an error line or a question")
    parser.add_argument("--top", type=int, default=3, help="how many notes to show (default 3)")
    args = parser.parse_args()

    print(f"query: {args.query}")
    for rank, (score, note) in enumerate(search(args.query, args.top), start=1):
        title = note["text"].splitlines()[0].lstrip("# ")  # first line of the note
        print(f"  {rank}. {score:.3f}  {note['file']:<36} {title}")


if __name__ == "__main__":
    main()
