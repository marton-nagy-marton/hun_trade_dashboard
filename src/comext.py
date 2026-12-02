"""COMEXT API kliens - Eurostat DS-045409.

Base: https://ec.europa.eu/eurostat/api/comext/dissemination
Dataset: DS-045409, EU trade since 1988 by HS2-4-6 and CN8
Dimenziok sorrendje: freq, reporter, partner, product, flow, indicators, time
"""
import sys
import time
from typing import Dict, List, Optional

import requests


BASE = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"

# COMEXT partnerkodok: EL = Gorogorszag, UK = Egyesult Kiralysag
# HU-t nem kerjuk partnerkent (HU-HU ertelmetlen).


def jsonstat_to_rows(payload: dict) -> List[dict]:
    """JSON-stat 2.0 -> sorok listaja."""
    dims = payload["id"]
    cats = []
    for dim in dims:
        idx = payload["dimension"][dim]["category"]["index"]
        ordered = sorted(idx, key=lambda k: idx[k])
        cats.append(ordered)
    sizes = [len(c) for c in cats]
    rows = []
    for flat_str, value in payload.get("value", {}).items():
        flat = int(flat_str)
        coord = []
        for size in reversed(sizes):
            coord.append(flat % size)
            flat //= size
        coord = list(reversed(coord))
        row = {dim: cats[i][coord[i]] for i, dim in enumerate(dims)}
        row["value"] = value
        rows.append(row)
    return rows


def fetch_comext(
    reporter: str = "HU",
    partner: Optional[List[str]] = None,
    product: Optional[List[str]] = None,
    flow: Optional[List[str]] = None,
    indicators: Optional[List[str]] = None,
    freq: str = "M",
    since: Optional[str] = None,
    until: Optional[str] = None,
    max_retries: int = 6,
    timeout: int = 90,
    session: Optional[requests.Session] = None,
) -> List[dict]:
    """Egy COMEXT lekerdezes, retry-val 413 / 429 / 5xx eseten."""
    sess = session or requests.Session()
    params = {"format": "JSON", "lang": "EN", "freq": freq, "reporter": reporter}
    if partner:
        params["partner"] = partner
    if product:
        params["product"] = product
    if flow:
        params["flow"] = flow
    if indicators:
        params["indicators"] = indicators
    if since:
        params["sinceTimePeriod"] = since
    if until:
        params["untilTimePeriod"] = until

    last_err = None
    for attempt in range(max_retries):
        try:
            r = sess.get(BASE, params=params, timeout=timeout)
            r.raise_for_status()
            payload = r.json()
            if "warning" in payload and payload["warning"].get("status") == 413:
                last_err = RuntimeError(f"COMEXT aszinkron valasz: {payload['warning']}")
                delay = 20 + attempt * 15
            else:
                if "error" in payload:
                    raise RuntimeError(str(payload["error"]))
                return jsonstat_to_rows(payload)
        except requests.HTTPError as e:
            if e.response is None or (
                e.response.status_code not in (413, 429)
                and e.response.status_code < 500
            ):
                raise
            last_err = e
            delay = min(2 ** attempt * 2, 60)
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = e
            delay = min(2 ** attempt * 2, 60)
        if attempt + 1 < max_retries:
            print(f"COMEXT hiba ({attempt + 1}/{max_retries}): {last_err}; "
                  f"ujraprobalas {delay} mp mulva.", file=sys.stderr, flush=True)
            time.sleep(delay)
    raise RuntimeError(f"COMEXT lekerdezes sikertelen {max_retries} probalkozas utan: {last_err}") from last_err


def get_latest_month(session: Optional[requests.Session] = None) -> Optional[str]:
    """Legfrissebb elerheto honap HU / WORLD / TOTAL / kivitel alapjan."""
    sess = session or requests.Session()
    url = BASE
    params = {
        "format": "JSON",
        "lang": "EN",
        "freq": "M",
        "reporter": "HU",
        "partner": "WORLD",
        "product": "TOTAL",
        "flow": "2",
        "indicators": "VALUE_IN_EUROS",
        "lastTimePeriod": "1",
    }
    r = sess.get(url, params=params, timeout=60)
    r.raise_for_status()
    payload = r.json()
    dims = payload.get("dimension", {})
    time_dim = dims.get("time", {}) if isinstance(dims, dict) else {}
    # JSON-stat: dimension.time.category.index -> {kod: pozicio}
    try:
        cat = payload["dimension"]["time"]["category"]["index"]
        if cat:
            return sorted(cat.keys())[-1]
    except Exception:
        pass
    return None
