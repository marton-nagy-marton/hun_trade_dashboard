"""COMEXT monthly update with completeness gating.

Design (mirrors hungary_foreign_trade_dashboard data-update.yml):
  gate    stdlib-only. Reads data/vintage/comext_monthly.json, decides from
          the calendar whether we are inside the publishing window for the
          expected month. Outside the window: no network, exit in seconds.
  probe   stdlib-only. Cheap COMEXT queries (WORLD TOTAL, EU-26 TOTAL,
          non-EU sentinels) answering "is the expected month COMPLETE?"
          Intrastat (EU) lands later than Extrastat (non-EU); a month with
          only non-EU partners is NOT complete and is never fetched/written.
  update  full fetch of trailing N months, validated month-by-month before
          any write; incomplete fetched month -> abort, old parquet kept.
          Existing incomplete months inside the replace window are dropped
          (repair of a previously committed partial month). Atomic write.
  alert   handled by the workflow: missed-release / failure issues are
          opened deduped and auto-closed on success (see workflow YAML).

Publishing window: COMEXT detailed monthly data for month M lands roughly
t+40..t+55 days after month end (Intrastat last). We probe daily from
t+35, expect completion by t+55, and treat t+58 as missed (issue opened,
daily retry continues until the complete month lands).

Usage:
  python3 scripts/update_monthly.py --gate [--today YYYY-MM-DD]
  python3 scripts/update_monthly.py --probe [--month YYYY-MM]
  uv run python scripts/update_monthly.py --update --months 4 \
      --out data/hungary_comext_monthly.parquet
Gate/probe print exactly one JSON object on the last stdout line.
"""
from __future__ import annotations

import argparse
import calendar
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, timedelta

BASE = ("https://ec.europa.eu/eurostat/api/comext/dissemination/"
        "statistics/1.0/data/DS-045409")
VINTAGE_PATH = "data/vintage/comext_monthly.json"
WINDOW_START_LAG = 35   # days after period end: start daily probing
WINDOW_END_LAG = 55     # expected complete by then
MISSED_LAG = 58         # window end + grace: open missed-release issue

EU_PARTNERS = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR",
               "DE", "GR", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
               "PT", "RO", "SK", "SI", "ES", "SE"]
NONEU_SENTINELS = ["US", "CN", "GB", "CH", "UA", "XS", "TR", "KR"]


# ---------------------------------------------------------------- months
def add_months(ym: str, delta: int) -> str:
    y, m = map(int, ym.split("-"))
    idx = y * 12 + (m - 1) + delta
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def month_end(ym: str) -> date:
    y, m = map(int, ym.split("-"))
    return date(y, m, calendar.monthrange(y, m)[1])


def month_range(start: str, end: str) -> list[str]:
    out, cur = [], start
    while cur <= end:
        out.append(cur)
        cur = add_months(cur, 1)
    return out


# ------------------------------------------------------------------ gate
def gate_decision(today: date, expected: str, missed_state: bool = False,
                  force: bool = False) -> dict:
    """Pure calendar logic; no network. action: skip|probe."""
    end = month_end(expected)
    w_start = end + timedelta(days=WINDOW_START_LAG)
    w_end = end + timedelta(days=WINDOW_END_LAG)
    missed_after = end + timedelta(days=MISSED_LAG)
    in_window = w_start <= today <= w_end
    past = today > w_end
    missed = today > missed_after
    if force:
        action, reason = "probe", "manual force"
    elif missed_state:
        action, reason = "probe", "missed-release retry (persisted state)"
    elif in_window:
        action, reason = "probe", "inside publishing window"
    elif past:
        action, reason = "probe", "past publishing window, still expected"
    else:
        action, reason = "skip", f"before publishing window (opens {w_start})"
    return {"action": action, "reason": reason, "expected_month": expected,
            "window_start": str(w_start), "window_end": str(w_end),
            "missed": bool(missed and action == "probe")}


def load_vintage(path: str = VINTAGE_PATH) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


# ----------------------------------------------------------------- probe
class ComextQueryError(RuntimeError):
    """COMEXT probe query failed after any applicable retries.

    ``transient`` distinguishes 429/5xx/timeout/network failures (retry
    tomorrow / alert only if persistent) from non-transient HTTP errors
    such as 400/404 (a bug or changed API, alert immediately).
    """

    def __init__(self, message, *, status=None, transient=False, attempts=1):
        super().__init__(message)
        self.status = status
        self.transient = transient
        self.attempts = attempts

    def as_dict(self) -> dict:
        return {"error": str(self), "http_status": self.status,
                "transient": self.transient, "attempts": self.attempts}


def _retry_after_seconds(headers, cap: float = 30.0):
    try:
        value = headers.get("Retry-After") if headers is not None else None
        return min(max(float(value), 0.0), cap) if value is not None else None
    except (TypeError, ValueError):
        return None  # HTTP-date form: fall back to exponential backoff


def _comext_query(params: dict, timeout: int = 30, attempts: int = 4,
                  sleep=time.sleep, opener=urllib.request.urlopen) -> dict:
    """One COMEXT JSON query with paced retry/backoff on transient errors.

    Retries HTTP 429 and 5xx, timeouts and network errors.  Other HTTP
    errors fail immediately.  Delays honour Retry-After (capped at 30s),
    else 2s/5s/10s.  Raises ComextQueryError; never returns partial data.
    """
    qs = urllib.parse.urlencode(params, doseq=True)
    last = None
    for attempt in range(1, attempts + 1):
        req = urllib.request.Request(f"{BASE}?{qs}",
                                     headers={"Accept": "application/json"})
        try:
            with opener(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            transient = exc.code == 429 or exc.code >= 500
            last = ComextQueryError(
                f"COMEXT HTTP {exc.code} {exc.reason}",
                status=exc.code, transient=transient, attempts=attempt)
            if not transient:
                raise last from exc
            delay = _retry_after_seconds(exc.headers)
        except (urllib.error.URLError, TimeoutError, ConnectionError,
                OSError) as exc:
            # URLError covers DNS/connect failures; timeouts surface as
            # TimeoutError/socket.timeout (an OSError) depending on phase.
            last = ComextQueryError(
                f"COMEXT network error: {exc}",
                status=None, transient=True, attempts=attempt)
            delay = None
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            last = ComextQueryError(
                f"COMEXT invalid JSON response: {exc}",
                status=None, transient=True, attempts=attempt)
            delay = None
        if attempt < attempts:
            if delay is None:
                delay = (2.0, 5.0, 10.0)[min(attempt - 1, 2)]
            print(f"COMEXT probe attempt {attempt}/{attempts} failed "
                  f"({last}); retrying in {delay:g}s",
                  file=sys.stderr, flush=True)
            sleep(delay)
    raise last


def _values_by(payload: dict, dim: str) -> dict:
    """JSON-stat -> {category: [values]} for one dimension, others summed
    only in the sense of listing; caller uses TOTAL/single-product queries
    where each (partner, flow) cell is unique."""
    dims = payload.get("id", [])
    cats = []
    for d in dims:
        idx = payload["dimension"][d]["category"]["index"]
        if isinstance(idx, list):
            cats.append(list(idx))
        else:
            cats.append(sorted(idx, key=lambda k: idx[k]))
    sizes = payload.get("size") or [len(c) for c in cats]
    pos = dims.index(dim)
    out: dict[str, list] = {}
    for flat_str, value in payload.get("value", {}).items():
        flat = int(flat_str)
        coord = []
        for size in reversed(sizes):
            coord.append(flat % size)
            flat //= size
        coord.reverse()
        if value is not None:
            out.setdefault(cats[pos][coord[pos]], []).append(value)
    return out


def probe_month(month: str, query=_comext_query) -> dict:
    """Complete iff WORLD TOTAL both flows, every EU partner TOTAL, and
    every non-EU sentinel TOTAL are present with values. Two requests."""
    base = {"format": "JSON", "lang": "EN", "freq": "M", "reporter": "HU",
            "product": "TOTAL", "flow": ["1", "2"],
            "indicators": "VALUE_IN_EUROS", "time": month}
    try:
        world = query({**base, "partner": "WORLD"})
        world_vals = _values_by(world, "flow")
        partners = query({**base, "partner": EU_PARTNERS + NONEU_SENTINELS})
        by_partner = _values_by(partners, "partner")
    except ComextQueryError as exc:
        # Unknown is not incomplete: completeness was not established,
        # so nothing may be fetched, but a transient COMEXT 5xx must
        # not crash the gate or masquerade as missing EU data.
        return {"month": month, "status": "error", "complete": False,
                "probe_ok": False, "world_ok": None,
                "missing_eu": None, "missing_noneu_sentinels": None,
                "world_total_eur": {"1": None, "2": None},
                **exc.as_dict()}
    # Positive values required: a future/empty month can return
    # categories with zero values and must not read as complete.
    def _positive(vals):
        return sum(1 for v in vals if isinstance(v, (int, float)) and v > 0)
    missing_eu = [p for p in EU_PARTNERS if _positive(by_partner.get(p, [])) < 2]
    missing_noneu = [p for p in NONEU_SENTINELS
                     if _positive(by_partner.get(p, [])) < 1]
    world_ok = all(_positive(world_vals.get(f, [])) >= 1 for f in ("1", "2"))
    complete = world_ok and not missing_eu and not missing_noneu
    return {"month": month,
            "status": "complete" if complete else "incomplete",
            "complete": complete, "probe_ok": True, "world_ok": world_ok,
            "missing_eu": missing_eu, "missing_noneu_sentinels": missing_noneu,
            "world_total_eur": {f: (world_vals.get(f) or [None])[0]
                                for f in ("1", "2")}}


# ------------------------------------------------------------ validation
def validate_month(df, month: str, prev_stats: dict | None,
                   world_total: dict | None = None) -> list[str]:
    """Return list of completeness failures for one fetched month (empty=ok).
    df: pandas DataFrame with month/partner/product/flow/value_eur."""
    problems = []
    sub = df[df["month"] == month]
    if sub.empty:
        return [f"{month}: no rows"]
    partners = set(sub["partner"].astype(str))
    missing_eu = [p for p in EU_PARTNERS if p not in partners]
    if missing_eu:
        problems.append(f"{month}: EU partners missing {missing_eu}")
    products = set(sub["product"].astype(str))
    # KSH chapter set (01-97, 99) + TOTAL; COMEXT "00" is not in the
    # KSH data and must never enter the dashboard universe.  Special
    # partners may be present in the raw fetch (WORLD validation) but
    # are excluded at dashboard load.
    expected_products = {"TOTAL"} | {
        f"{i:02d}" for i in range(1, 100) if i not in (77, 98)}
    if products != expected_products:
        problems.append(
            f"{month}: products {sorted(products)} != KSH chapter set "
            f"+ TOTAL (missing {sorted(expected_products - products)}, "
            f"unexpected {sorted(products - expected_products)})")
    if set(sub["flow"].astype(int)) != {1, 2}:
        problems.append(f"{month}: flows {sorted(set(sub['flow']))}")
    if sub.duplicated(subset=["month", "partner", "product", "flow"]).any():
        problems.append(f"{month}: duplicate keys")
    total = sub[sub["product"] == "TOTAL"]
    if total["value_eur"].isna().any():
        problems.append(f"{month}: null TOTAL values")
    if prev_stats:
        if len(sub) < 0.80 * prev_stats["rows"]:
            problems.append(
                f"{month}: rows {len(sub)} < 80% of previous "
                f"{prev_stats['rows']}")
        if len(partners) < 0.80 * prev_stats["partners"]:
            problems.append(
                f"{month}: partners {len(partners)} < 80% of previous "
                f"{prev_stats['partners']}")
        for flow in (1, 2):
            tot = total[total["flow"] == flow]["value_eur"].sum()
            prev = prev_stats["total_eur"].get(flow)
            if prev and not (0.4 * prev <= tot <= 2.0 * prev):
                problems.append(
                    f"{month}: flow {flow} total {tot:,.0f} outside "
                    f"[0.4,2.0]x previous {prev:,.0f}")
    if world_total:
        for flow in (1, 2):
            if world_total.get(str(flow)):
                w = world_total[str(flow)]
                tot = total[total["flow"] == flow]["value_eur"].sum()
                if abs(tot - w) > 0.02 * w:
                    problems.append(
                        f"{month}: flow {flow} partner sum {tot:,.0f} "
                        f"differs from WORLD {w:,.0f} by >2%")
    return problems


def month_stats(df, month: str) -> dict:
    sub = df[df["month"] == month]
    total = sub[sub["product"] == "TOTAL"]
    return {"rows": len(sub),
            "partners": sub["partner"].nunique(),
            "total_eur": {int(f): float(total[total["flow"] == f]
                                        ["value_eur"].sum())
                          for f in (1, 2)}}


def merge_update(old, new, months: list[str]):
    """Replace `months` in old with new; months absent from new (dropped as
    incomplete) disappear from the result — the repair path. Caller must
    have validated every month present in new."""
    import pandas as pd
    kept = old[~old["month"].isin(months)]
    combined = pd.concat([kept, new], ignore_index=True)
    combined = combined.drop_duplicates(
        subset=["month", "partner", "product", "flow"], keep="last")
    return combined.sort_values(
        ["month", "partner", "product", "flow"]).reset_index(drop=True)


# ---------------------------------------------------------------- update
def run_update(out: str, months_n: int, end: str) -> dict:
    """Fetch trailing months ending at `end` (already probe-complete),
    validate each, write atomically. Raises on any incompleteness;
    existing file untouched in that case."""
    import pandas as pd
    import requests
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
    from src.reference import FETCH_PARTNER_CODES, PRODUCT_CODES
    from scripts.fetch_full import fetch_one

    months = month_range(add_months(end, -(months_n - 1)), end)
    old = pd.read_parquet(out)
    old["month"] = old["month"].astype(str)

    frames = []
    for p in FETCH_PARTNER_CODES:
        rows = fetch_one((p, months, requests.Session()))
        if rows:
            frames.append(pd.DataFrame(rows))
    new = pd.concat(frames, ignore_index=True)
    new["month"] = new["month"].astype(str)

    # Validate sequentially; reference stats from the month before the
    # window in the existing file, then each validated fetched month.
    ref_month = add_months(months[0], -1)
    prev = month_stats(old, ref_month) if ref_month in set(old["month"]) \
        else None
    world_probe = probe_month(end)
    if not world_probe["probe_ok"]:
        raise SystemExit(
            f"COMEXT probe failed during update, nothing written: "
            f"{world_probe.get('error')}")
    world = world_probe["world_total_eur"]
    problems: list[str] = []
    for m in months:
        problems += validate_month(
            new, m, prev, world if m == end else None)
        if m in set(new["month"]):
            prev = month_stats(new, m)
    if problems:
        raise SystemExit("Incomplete month(s), nothing written:\n"
                         + "\n".join(problems))

    combined = merge_update(old, new, months)
    combined["partner"] = combined["partner"].astype("category")
    combined["product"] = combined["product"].astype("category")
    tmp = out + ".tmp"
    combined.to_parquet(tmp, index=False, compression="snappy")
    os.replace(tmp, out)
    return {"latest_complete_month": end,
            "expected_next_month": add_months(end, 1),
            "rows": len(combined), "months_replaced": months}


def write_vintage(state: dict, path: str = VINTAGE_PATH) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    os.replace(tmp, path)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--gate", action="store_true")
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--update", action="store_true")
    ap.add_argument("--month", default=None, help="expected month override")
    ap.add_argument("--today", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--months", type=int, default=4)
    ap.add_argument("--out", default="data/hungary_comext_monthly.parquet")
    ap.add_argument("--vintage", default=VINTAGE_PATH)
    args = ap.parse_args(argv)

    vintage = load_vintage(args.vintage)
    expected = args.month or vintage["expected_next_month"]

    if args.gate:
        today = date.fromisoformat(args.today) if args.today else date.today()
        decision = gate_decision(
            today, expected,
            missed_state=bool(vintage.get("missed_release")),
            force=args.force)
        print(json.dumps(decision))
        return 0
    if args.probe:
        # Probe failure is reported in-band as status="error" with exit
        # 0: the workflow decides (warn + retry tomorrow for transient
        # scheduled failures; alert if manual/persistent/non-transient).
        # A traceback here would lose the JSON contract and the gate
        # outputs needed for issue handling.
        print(json.dumps(probe_month(expected)))
        return 0
    if args.update or not (args.gate or args.probe):
        # Default (no flag) is the legacy invocation
        # `update_monthly.py --out ... --months 4`: same completeness
        # gate, so an old workflow can never fetch a partial month.
        probe = probe_month(expected)
        if not probe["complete"]:
            print(json.dumps({"updated": False, **probe}))
            # Explicit --update runs only after a complete gate probe,
            # so incomplete/error here is a real failure (exit 2 ->
            # workflow update-failure issue, issues not auto-closed).
            # Legacy invocation: incomplete is the normal waiting state
            # (exit 0), but a probe error is a failure (exit 2).
            if args.update or not probe["probe_ok"]:
                return 2
            return 0
        result = run_update(args.out, args.months, expected)
        write_vintage({
            "dataset": "comext_monthly",
            "latest_complete_month": result["latest_complete_month"],
            "expected_next_month": result["expected_next_month"],
            "missed_release": None,
            "last_success_at": date.today().isoformat(),
            "rows": result["rows"],
        }, args.vintage)
        print(json.dumps({"updated": True, **result}))
        return 0
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
