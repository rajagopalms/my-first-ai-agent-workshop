"""Day 11: turn a day of Azure Monitor alerts into one digest (Markdown).

A pipeline, not an agent: the steps never change, so code runs them in order.
  1. classify every alert with Day 10's classify() (the model's only job)
  2. pair each recovery with the problem it ends, so one incident is one row
  3. group and sort in code: Action needed, Capacity warning, Resolved, then Information (collapsed)
  4. write one Markdown digest, ready to post as a GitHub issue

Usage:
    python day11/digest.py                      # print the digest
    python day11/digest.py --out digest.md      # also write it to a file
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "day10"))
from classify_alert import ALERTS_DIR, classify, resource_name, signal, validate

# Order of the sections in the digest; Information is folded away at the bottom.
SECTIONS = [
    ("Action needed", "🔴"),
    ("Capacity warning", "🟠"),
]
UNCLASSIFIED = "Could not classify"


def load_alerts(folder: Path) -> list[tuple[str, dict]]:
    """Read every alert file. Later this can be swapped for the Azure alerts API."""
    return [(p.name, json.loads(p.read_text(encoding="utf-8"))) for p in sorted(folder.glob("*.json"))]


def is_recovery(alert: dict) -> bool:
    """True if the alert reports that a problem is over.

    Metric and log alerts say so in monitorCondition. Resource Health alerts always say
    Fired, so read currentHealthStatus instead (the same trap as in the Day 10 prompt).
    """
    essentials = alert["data"]["essentials"]
    props = alert["data"]["alertContext"].get("properties") or {}
    return essentials["monitorCondition"] == "Resolved" or props.get("currentHealthStatus") == "Available"


def to_row(name: str, alert: dict) -> tuple[dict, int]:
    """Classify one alert and return (row for the digest, tokens used)."""
    essentials = alert["data"]["essentials"]
    recovery = is_recovery(alert)
    row = {
        "file": name,
        "severity": essentials["severity"],
        "time": essentials["firedDateTime"][11:16],  # HH:MM, UTC
        "resource": resource_name(alert),
        "signal": signal(alert),
        # For pairing a problem with its recovery (Step 2):
        "rule": essentials["alertRule"],
        "recovery": recovery,
        "started": datetime.fromisoformat(essentials["firedDateTime"]),
        # A resolved metric alert keeps the original firedDateTime and adds resolvedDateTime;
        # a health recovery is a new alert, so its own firedDateTime is the recovery time.
        "ended": datetime.fromisoformat(essentials.get("resolvedDateTime") or essentials["firedDateTime"])
        if recovery else None,
    }
    try:
        data, reply = classify(alert)
    except json.JSONDecodeError:
        return row | {"class": UNCLASSIFIED, "action": "Model reply was not valid JSON: read the alert."}, 0
    tokens = reply.prompt_tokens + reply.completion_tokens
    problems = validate(data)
    if problems:
        # Never drop an alert silently: a person looks at what the model could not sort.
        return row | {"class": UNCLASSIFIED, "action": f"Invalid reply ({'; '.join(problems)}): read the alert."}, tokens
    return row | {"class": data["class"], "action": data["action"]}, tokens


def pair_recoveries(rows: list[dict]) -> list[dict]:
    """Merge each recovery into the problem it ends, so one incident is one row.

    A recovery matches the latest earlier problem with the same alert rule and resource.
    The problem row becomes class "Resolved" and keeps what it was before in "was".
    A recovery with no matching problem (it started yesterday) stays as its own row.
    """
    merged = []
    for rec in sorted((r for r in rows if r["recovery"]), key=lambda r: r["ended"]):
        candidates = [p for p in rows
                      if not p["recovery"] and p["class"] != "Resolved"
                      and p["rule"] == rec["rule"] and p["resource"] == rec["resource"]
                      and p["started"] <= rec["ended"]]
        if not candidates:
            continue
        problem = max(candidates, key=lambda p: p["started"])
        minutes = round((rec["ended"] - problem["started"]).total_seconds() / 60)
        problem["was"] = problem["class"]
        problem["class"] = "Resolved"
        problem["action"] = f"{problem['time']} to {rec['ended']:%H:%M} ({minutes} min), was {problem['was']}"
        merged.append(rec["file"])
    return [r for r in rows if r["file"] not in merged]


def _cell(text: str) -> str:
    """Make text safe inside a Markdown table cell."""
    return str(text).replace("|", "\\|").replace("\n", " ")


def table(rows: list[dict], with_action: bool = True, last: str = "Action") -> str:
    header = "| Sev | Time (UTC) | Resource | What happened |" + (f" {last} |" if with_action else "")
    divider = "|---|---|---|---|" + ("---|" if with_action else "")
    lines = [header, divider]
    for r in rows:
        cells = [r["severity"], r["time"], f"`{r['resource']}`", r["signal"]] + ([r["action"]] if with_action else [])
        lines.append("| " + " | ".join(_cell(c) for c in cells) + " |")
    return "\n".join(lines)


def build_digest(rows: list[dict], day: str, tokens: int, alert_count: int) -> str:
    """Group the rows by class and write the Markdown. No model call here: pure code."""
    by_class: dict[str, list[dict]] = {}
    for r in sorted(rows, key=lambda r: (r["severity"], r["resource"], r["time"])):  # Sev0 first
        by_class.setdefault(r["class"], []).append(r)

    names = [name for name, _ in SECTIONS] + ["Resolved", "Information", UNCLASSIFIED]
    counts = {name: len(by_class.get(name, [])) for name in names}
    out = [
        f"# Alert digest for {day}",
        "",
        f"**{alert_count} alerts, {len(rows)} items:** {counts['Action needed']} need action, "
        f"{counts['Capacity warning']} capacity warnings, {counts['Resolved']} resolved on their own, "
        f"{counts['Information']} for information"
        + (f", **{counts[UNCLASSIFIED]} not classified**" if counts[UNCLASSIFIED] else "") + ".",
    ]

    if by_class.get(UNCLASSIFIED):
        out += ["", f"## ⚠️ {UNCLASSIFIED} ({counts[UNCLASSIFIED]}): read these yourself", "",
                table(by_class[UNCLASSIFIED])]
    for name, icon in SECTIONS:
        if by_class.get(name):
            out += ["", f"## {icon} {name} ({counts[name]})", "", table(by_class[name])]
    if by_class.get("Resolved"):
        out += ["", f"## ✅ Resolved during the day ({counts['Resolved']}): check why, no fix needed now", "",
                table(by_class["Resolved"], last="Open")]
    if by_class.get("Information"):
        out += ["", "<details>", f"<summary>ℹ️ Information ({counts['Information']}): no action needed</summary>", "",
                table(by_class["Information"], with_action=False), "", "</details>"]

    footer = f"Classified by the model, grouped by code. {tokens:,} tokens. A person decides and applies every fix."
    out += ["", "---", footer]
    return "\n".join(out) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--alerts", type=Path, default=ALERTS_DIR, help="folder of alert JSON files")
    parser.add_argument("--out", type=Path, help="also write the digest to this file")
    args = parser.parse_args()

    alerts = load_alerts(args.alerts)
    if not alerts:
        sys.exit(f"No alert files in {args.alerts}")

    rows, tokens = [], 0
    for name, alert in alerts:
        row, used = to_row(name, alert)
        rows.append(row)
        tokens += used
        print(f"classified {name}: {row['class']}", file=sys.stderr)  # progress, kept out of the digest

    # The digest covers the day of the earliest alert.
    day = min(a["data"]["essentials"]["firedDateTime"][:10] for _, a in alerts)
    rows = pair_recoveries(rows)  # code, not the model: matching by rule and resource is exact
    digest = build_digest(rows, day, tokens, alert_count=len(alerts))

    sys.stdout.reconfigure(encoding="utf-8")  # emoji in headings on Windows terminals
    print(digest)
    if args.out:
        args.out.write_text(digest, encoding="utf-8")
        print(f"written to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
