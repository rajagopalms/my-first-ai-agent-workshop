"""Day 10: classify Azure Monitor alerts as Information, Action needed or Capacity warning.

The model decides only what needs judgement: the class, a reason and a one-line action.
The resource name and the measured value are read from the alert in code, because
they are fixed fields and code cannot mistype them.

Usage:
    python day10/classify_alert.py                                  # every file in day10/alerts/
    python day10/classify_alert.py day10/alerts/05-sql-dtu.json     # one or more files
    python day10/classify_alert.py --verbose                        # also print reason and tokens
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ALERTS_DIR = ROOT / "day10" / "alerts"
PROMPT_FILE = ROOT / "prompts" / "alert_classify_system.md"

# Reuse the day 2 model helper instead of copying it.
sys.path.insert(0, str(ROOT / "day02"))
from llm import chat

SYSTEM_PROMPT = PROMPT_FILE.read_text(encoding="utf-8")

# Keep these in sync with prompts/alert_classify_system.md.
REQUIRED_KEYS = {"class", "reason", "action"}
CLASSES = {"Information", "Action needed", "Capacity warning"}

OPERATORS = {"GreaterThan": ">", "GreaterThanOrEqual": ">=", "LessThan": "<", "LessThanOrEqual": "<="}


def validate(data) -> list[str]:
    """Return a list of problems. An empty list means the reply is valid."""
    if not isinstance(data, dict):
        return [f"expected a JSON object, got {type(data).__name__}"]
    problems = [f"missing key: {k}" for k in sorted(REQUIRED_KEYS - set(data))]
    problems += [f"unexpected key: {k}" for k in sorted(set(data) - REQUIRED_KEYS)]
    if data.get("class") not in CLASSES:
        problems.append(f"bad class: {data.get('class')!r}")
    return problems


def resource_name(alert: dict) -> str:
    """The resource the alert is about, read from fixed fields."""
    essentials = alert["data"]["essentials"]
    props = alert["data"]["alertContext"].get("properties") or {}
    if "service" in props:  # Service Health: the target is the whole subscription, so name the service
        return f"{props['service']} ({props.get('region', '?')})"
    return essentials["configurationItems"][0]


def _number(metric: str, value) -> str:
    """Format a measured value; byte counts become TiB so people can read them."""
    value = float(value)
    if "Capacity" in metric or "Bytes" in metric:
        return f"{value / 1024**4:.2f} TiB"
    return f"{value:g}"


def signal(alert: dict) -> str:
    """What was measured or what happened, in one short phrase."""
    context = alert["data"]["alertContext"]
    if "condition" in context:  # metric, log and availability alerts
        c = context["condition"]["allOf"][0]
        # Log query alerts have no metricName; the rule name says what the query counts.
        metric = c.get("metricName") or alert["data"]["essentials"]["alertRule"]
        op = OPERATORS.get(c["operator"], c["operator"])
        return f"{metric} {_number(metric, c['metricValue'])} {op} {_number(metric, c['threshold'])}"
    props = context.get("properties") or {}
    if "title" in props:  # Resource Health and Service Health
        return props["title"]
    # Administrative activity log: the operation and whether it worked
    operation = context.get("operationName", "?").split("/")[-2:]
    return f"{'/'.join(operation)} {context.get('status', '')}".strip()


def classify(alert: dict, temperature: float = 0.0):
    """Ask the model for class, reason and action. Returns (parsed JSON, Reply).

    The facts code can read (resource name, measured value) go first, so the model
    copies them instead of working them out: models get arithmetic and IDs wrong.
    """
    user = (
        f"Resource: {resource_name(alert)}\n"
        f"Measured: {signal(alert)}\n\n"
        f"Here is the full alert:\n\n{json.dumps(alert, indent=2)}"
    )
    reply = chat(SYSTEM_PROMPT, user, temperature=temperature, max_tokens=300, json_mode=True)
    return json.loads(reply.text), reply


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="*", help="alert JSON files (default: all in day10/alerts/)")
    parser.add_argument("--verbose", action="store_true", help="also print the reason and token usage")
    # 0 = most repeatable: the same alert should get the same class every time.
    parser.add_argument("--temperature", type=float, default=0.0)
    args = parser.parse_args()

    paths = [Path(f) for f in args.files] or sorted(ALERTS_DIR.glob("*.json"))
    if not paths:
        sys.exit(f"No alert files found in {ALERTS_DIR}")

    for path in paths:
        alert = json.loads(path.read_text(encoding="utf-8"))
        try:
            data, reply = classify(alert, args.temperature)
        except json.JSONDecodeError as err:
            print(f"{path.name}: NOT VALID JSON ({err})")
            continue
        problems = validate(data)
        if problems:
            print(f"{path.name}: INVALID: {'; '.join(problems)}")
            continue
        print(f"{path.name:<32} {data['class']:<17} | {resource_name(alert)} | {signal(alert)} | {data['action']}")
        if args.verbose:
            print(f"{'':<32} reason: {data['reason']}")
            print(f"{'':<32} {reply.usage_line()}")


if __name__ == "__main__":
    main()
