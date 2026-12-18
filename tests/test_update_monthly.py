"""Tests for completeness-gated COMEXT update (synthetic, no network)."""
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update_monthly as um  # noqa: E402


def make_month(month, partners, total_per_partner=100.0, products=None):
    products = products or (["TOTAL"] + [f"{i:02d}" for i in range(1, 100) if i not in (77, 98)])
    rows = []
    for p in partners:
        for prod in products:
            for flow in (1, 2):
                rows.append({"month": month, "partner": p, "product": prod,
                             "flow": flow,
                             "value_eur": total_per_partner
                             if prod == "TOTAL" else 1.0,
                             "quantity_100kg": 1.0})
    return pd.DataFrame(rows)


ALL = um.EU_PARTNERS + um.NONEU_SENTINELS + [f"X{i}" for i in range(60)]


def test_gate_window():
    # Expected 2026-10, month end Oct 31: window Dec 5 .. Dec 25, missed Dec 29+
    assert um.gate_decision(date(2026, 12, 4), "2026-10")["action"] == "skip"
    d = um.gate_decision(date(2026, 12, 19), "2026-10")
    assert d["action"] == "probe" and not d["missed"]
    d = um.gate_decision(date(2026, 12, 30), "2026-10")
    assert d["action"] == "probe" and d["missed"]
    assert um.gate_decision(date(2026, 11, 1), "2026-10",
                            force=True)["action"] == "probe"
    assert um.gate_decision(date(2026, 11, 1), "2026-10",
                            missed_state=True)["action"] == "probe"


def _payload(partner_values):
    # dims partner x flow, JSON-stat flat index partner-major
    partners = list(partner_values)
    value = {}
    for i, p in enumerate(partners):
        for j, v in enumerate(partner_values[p]):
            if v is not None:
                value[str(i * 2 + j)] = v
    return {"id": ["partner", "flow"],
            "dimension": {
                "partner": {"category": {"index":
                                         {p: i for i, p in enumerate(partners)}}},
                "flow": {"category": {"index": {"1": 0, "2": 1}}}},
            "value": value}


def test_probe_partial_eu_missing():
    def query(params):
        if params["partner"] == "WORLD":
            return _payload({"WORLD": [None, None]})
        return _payload({p: ([1.0, 2.0] if p in um.NONEU_SENTINELS
                             else [None, None])
                         for p in params["partner"]})
    r = um.probe_month("2026-10", query=query)
    assert not r["complete"] and not r["world_ok"]
    assert set(r["missing_eu"]) == set(um.EU_PARTNERS)
    assert r["missing_noneu_sentinels"] == []


def test_probe_complete():
    def query(params):
        if params["partner"] == "WORLD":
            return _payload({"WORLD": [10.0, 11.0]})
        return _payload({p: [1.0, 2.0] for p in params["partner"]})
    r = um.probe_month("2026-10", query=query)
    assert r["complete"] and r["world_total_eur"] == {"1": 10.0, "2": 11.0}


def test_validate_complete_and_partial():
    prev_df = make_month("2026-09", ALL)
    prev = um.month_stats(prev_df, "2026-09")
    ok = make_month("2026-10", ALL)
    assert um.validate_month(ok, "2026-10", prev) == []
    partial = make_month("2026-10",
                         [p for p in ALL if p not in um.EU_PARTNERS])
    problems = um.validate_month(partial, "2026-10", prev)
    assert any("EU partners missing" in p for p in problems)
    assert any("rows" in p for p in problems)
    assert um.validate_month(ok, "2026-11", prev) == ["2026-11: no rows"]


def test_validate_rejects_non_ksh_product_00():
    prev = um.month_stats(make_month("2026-09", ALL), "2026-09")
    products = ["TOTAL", "00"] + [f"{i:02d}" for i in range(1, 100)
                                  if i not in (77, 98)]
    df = make_month("2026-10", ALL, products=products)
    problems = um.validate_month(df, "2026-10", prev)
    assert any("KSH chapter set" in p and "'00'" in p for p in problems)


def test_validate_world_mismatch():
    prev = um.month_stats(make_month("2026-09", ALL), "2026-09")
    df = make_month("2026-10", ALL)
    problems = um.validate_month(df, "2026-10", prev,
                                 {"1": 1.0, "2": 1.0})
    assert any("WORLD" in p for p in problems)


def test_merge_drops_incomplete_existing():
    old = pd.concat([make_month("2026-09", ALL),
                     make_month("2026-10", um.NONEU_SENTINELS)],
                    ignore_index=True)
    new = make_month("2026-09", ALL, total_per_partner=101.0)
    merged = um.merge_update(old, new, ["2026-09", "2026-10"])
    assert set(merged["month"]) == {"2026-09"}  # partial Oct repaired away
    assert merged[merged["product"] == "TOTAL"]["value_eur"].iloc[0] == 101.0


def test_month_helpers():
    assert um.add_months("2026-10", 1) == "2026-11"
    assert um.add_months("2026-01", -1) == "2025-12"
    assert um.month_range("2026-11", "2027-02") == [
        "2026-11", "2026-12", "2027-01", "2027-02"]
