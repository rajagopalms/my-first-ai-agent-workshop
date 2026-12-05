import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "day08"))
from answer_format import missing_labels

# Shortened from the real Day 9 comment on fail/unknown-error (run 47467866771).
GOOD = """Run: 47467866771 on branch fail/unknown-error
Failing step: Run kubectl get pods
Cause: The connection to the Kubernetes server at localhost:8080 was refused.
Evidence: The connection to the server localhost:8080 was refused
Fix: Set up a kubeconfig on the runner before calling kubectl.
Past fix: none known
Confidence: low
Other runs: none"""


def test_good_answer_has_all_labels():
    assert missing_labels(GOOD) == []


def test_missing_confidence_is_caught():
    answer = "\n".join(line for line in GOOD.splitlines() if not line.startswith("Confidence:"))
    assert missing_labels(answer) == ["Confidence:"]


def test_label_in_the_middle_of_a_line_does_not_count():
    # "Past fix:" only inside the Fix line must not pass as the Past fix line.
    answer = GOOD.replace("Past fix: none known", "").replace("Fix: Set", "Fix: see Past fix: none. Set")
    assert missing_labels(answer) == ["Past fix:"]
