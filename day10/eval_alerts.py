"""Day 10: score the alert classifier against the answer key in day10/expected.json.

Runs classify() on every alert in day10/alerts/, compares the class with the expected one,
and prints a score. Exits with code 1 if any alert is wrong, so it can gate CI like a test.

Usage:
    python day10/eval_alerts.py
    python day10/eval_alerts.py --actions      # also print every action, not just the misses
"""

import argparse
import json
import sys

# classify_alert.py sits next to this file, so it imports directly.
from classify_alert import ALERTS_DIR, ROOT, classify, resource_name, validate

EXPECTED_FILE = ROOT / "day10" / "expected.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--actions", action="store_true", help="print the action for every alert")
    args = parser.parse_args()

    expected = json.loads(EXPECTED_FILE.read_text(encoding="utf-8"))
    files = {p.name: p for p in sorted(ALERTS_DIR.glob("*.json"))}

    # The answer key and the alert folder must list the same files, or the score means nothing.
    if set(expected) != set(files):
        print(f"expected.json and {ALERTS_DIR.name}/ do not match:")
        for name in sorted(set(files) - set(expected)):
            print(f"  no expected class for {name}")
        for name in sorted(set(expected) - set(files)):
            print(f"  no alert file for {name}")
        sys.exit(1)

    passed = 0
    tokens = 0
    for name, path in files.items():
        alert = json.loads(path.read_text(encoding="utf-8"))
        want = expected[name]
        try:
            data, reply = classify(alert)
        except json.JSONDecodeError as err:
            print(f"❌ {name:<32} reply was not valid JSON ({err})")
            continue
        tokens += reply.prompt_tokens + reply.completion_tokens

        problems = validate(data)
        if problems:
            print(f"❌ {name:<32} invalid reply: {'; '.join(problems)}")
            continue

        got = data["class"]
        if got == want:
            passed += 1
            print(f"✅ {name:<32} {got}")
        else:
            print(f"❌ {name:<32} got {got!r}, expected {want!r}")
            print(f"   {'':<32} reason: {data['reason']}")
        if args.actions or got != want:
            print(f"   {'':<32} action ({resource_name(alert)}): {data['action']}")

    total = len(files)
    print(f"\nScore: {passed}/{total}  ({tokens:,} tokens)")
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    # Windows terminals may not be UTF-8; make sure the ✅/❌ marks print instead of crashing.
    sys.stdout.reconfigure(encoding="utf-8")
    main()
