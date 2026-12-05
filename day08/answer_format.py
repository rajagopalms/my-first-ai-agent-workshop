"""Day 9: check that the agent's answer keeps its labelled lines.

The answer is posted as a commit comment, and readers rely on lines such as
"Past fix:" and "Confidence:". A prompt edit could silently drop one, so CI
checks the answer before posting it.

Kept apart from agent.py on purpose: importing agent.py pulls in the model,
GitHub and embedding setup, which pytest in ci.yml doesn't have.

Usage (as in triage.yml):
    python day08/answer_format.py triage.md    # exit 1 if a label is missing
"""

import sys
from pathlib import Path

# Same labels, same order as the answer format in agent.py's SYSTEM_PROMPT.
LABELS = ["Run:", "Failing step:", "Cause:", "Evidence:", "Fix:", "Past fix:", "Confidence:", "Other runs:"]


def missing_labels(answer: str) -> list[str]:
    """Return the labels that don't start any line of the answer (empty list = format OK)."""
    lines = [line.strip() for line in answer.splitlines()]
    return [label for label in LABELS if not any(line.startswith(label) for line in lines)]


if __name__ == "__main__":
    answer = Path(sys.argv[1]).read_text(encoding="utf-8")
    if missing := missing_labels(answer):
        sys.exit(f"Answer is missing labelled lines: {missing}")
    print("Answer format OK")
