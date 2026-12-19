"""Offline tests for the Day 10 classifier helpers and the Day 11 digest.

No model calls: classify() is replaced by a fake that answers from day10/expected.json,
so these run in CI in under a second and cost nothing. The model's own accuracy is
measured separately by day10/eval_alerts.py.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "day10"))
sys.path.insert(0, str(ROOT / "day11"))
import digest
from classify_alert import ALERTS_DIR, resource_name, signal, validate

EXPECTED = json.loads((ROOT / "day10" / "expected.json").read_text(encoding="utf-8"))


def load(name: str) -> dict:
    return json.loads((ALERTS_DIR / name).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- answer key


def test_answer_key_covers_every_alert_file():
    # A new alert without an expected class would make the eval score meaningless.
    assert set(EXPECTED) == {p.name for p in ALERTS_DIR.glob("*.json")}


# ---------------------------------------------------------------- validate()


def test_valid_reply_has_no_problems():
    assert validate({"class": "Information", "reason": "r", "action": "No action"}) == []


@pytest.mark.parametrize("reply, problem", [
    ({"class": "Information", "reason": "r"}, "missing key: action"),
    ({"class": "Information", "reason": "r", "action": "a", "resource": "x"}, "unexpected key: resource"),
    ({"class": "Capacity Warning", "reason": "r", "action": "a"}, "bad class: 'Capacity Warning'"),  # wrong case
])
def test_invalid_replies_are_caught(reply, problem):
    assert problem in validate(reply)


# ---------------------------------------------------------------- facts read by code


@pytest.mark.parametrize("name, resource, measured", [
    ("04-app-plan-memory.json", "asp-shop-prod", "MemoryPercentage 88.4 > 85"),
    ("12-backup-storage.json", "stshopbackups", "UsedCapacity 4.62 TiB > 4.50 TiB"),  # bytes shown as TiB
    ("03-vm-db-disk.json", "vm-shop-db-01", "vm-disk-free-low 6.2 < 10"),  # log alert: rule name
    ("09-sql-maintenance.json", "SQL Database (Central India)",  # not the subscription GUID
     "Planned maintenance: Azure SQL Database - Central India"),
    ("07-vm-test-deallocate.json", "vm-shop-test-02", "deallocate/action Succeeded"),
])
def test_resource_and_signal(name, resource, measured):
    alert = load(name)
    assert resource_name(alert) == resource
    assert signal(alert) == measured


@pytest.mark.parametrize("name, recovery", [
    ("01-vm-web-cpu.json", False),
    ("02-vm-web-cpu-again.json", True),         # monitorCondition: Resolved
    ("08-vm-web-02-health.json", False),
    ("15-vm-web-02-health-again.json", True),   # says Fired, but currentHealthStatus: Available
])
def test_is_recovery(name, recovery):
    assert digest.is_recovery(load(name)) is recovery


# ---------------------------------------------------------------- digest


@pytest.fixture
def fake_classify(monkeypatch):
    """Replace the model with the answer key, looked up by each alert's alertId."""
    by_alert = {}
    for name, cls in EXPECTED.items():
        a = load(name)
        by_alert[a["data"]["essentials"]["alertId"]] = cls

    def fake(alert):
        cls = by_alert[alert["data"]["essentials"]["alertId"]]
        return {"class": cls, "reason": "fake", "action": "fake action"}, SimpleNamespace(
            prompt_tokens=0, completion_tokens=0)

    monkeypatch.setattr(digest, "classify", fake)


def rows_for(names):
    return [digest.to_row(n, load(n))[0] for n in names]


def test_recoveries_merge_into_their_problems(fake_classify):
    rows = digest.pair_recoveries(rows_for(sorted(EXPECTED)))
    assert len(rows) == 13  # 15 alerts, two recoveries merged

    web02 = [r for r in rows if r["resource"] == "vm-shop-web-02"]
    assert len(web02) == 1
    assert web02[0]["class"] == "Resolved"
    assert web02[0]["action"] == "14:11 to 14:48 (37 min), was Action needed"

    web01 = [r for r in rows if r["resource"] == "vm-shop-web-01"]
    assert web01[0]["action"] == "09:14 to 09:52 (38 min), was Capacity warning"


def test_recovery_without_its_problem_stays(fake_classify):
    # The problem started yesterday: only the recovery is in today's alerts.
    rows = digest.pair_recoveries(rows_for(["02-vm-web-cpu-again.json"]))
    assert len(rows) == 1
    assert rows[0]["class"] == "Information"


def test_digest_counts_and_sections(fake_classify):
    rows = digest.pair_recoveries(rows_for(sorted(EXPECTED)))
    text = digest.build_digest(rows, "2026-12-18", tokens=0, alert_count=15)
    assert "**15 alerts, 13 items:** 3 need action, 5 capacity warnings, 2 resolved on their own, 3 for information." in text
    assert text.index("Action needed") < text.index("Capacity warning") < text.index("Resolved during the day")
    assert "<details>" in text  # Information is collapsed


def test_unclassified_alert_is_shown_first_not_dropped(fake_classify):
    rows = rows_for(["06-checkout-5xx.json", "04-app-plan-memory.json"])
    rows[1]["class"] = digest.UNCLASSIFIED
    text = digest.build_digest(rows, "2026-12-18", tokens=0, alert_count=2)
    assert "1 not classified" in text
    assert "asp-shop-prod" in text
    assert text.index("Could not classify") < text.index("Action needed")
