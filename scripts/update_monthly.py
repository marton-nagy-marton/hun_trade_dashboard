"""Havi frissites: csak az utolso N honap ujratoltese, a Parquet-ben csere.
Alap: N=4 (3 honap feluliras + 1 honap atfedes a reviziok miatt).
Hasznalat: uv run --no-sync python scripts/update_monthly.py --out data/hungary_comext_monthly.parquet --months 4
"""
import argparse
import os
import sys
from datetime import date

import pandas as pd
import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.comext import fetch_comext, get_latest_month  # noqa: E402
from src.reference import FETCH_PARTNER_CODES, PRODUCT_CODES  # noqa: E402
from scripts.fetch_full import fetch_one, month_range  # noqa: E402


def add_months(ym: str, delta: int) -> str:
    y, m = map(int, ym.split("-"))
    idx = y * 12 + (m - 1) + delta
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data/hungary_comext_monthly.parquet")
    ap.add_argument("--months", type=int, default=4)
    ap.add_argument("--end", default=None)
    args = ap.parse_args()

    if not os.path.exists(args.out):
        print(f"Nincs {args.out} - futtasd eloszor a fetch_full.py-t.", file=sys.stderr)
        raise SystemExit(1)

    session = requests.Session()
    end = args.end or get_latest_month(session)
    if not end:
        raise SystemExit("Nem sikerult meghatarozni a legfrissebb honapot.")
    start = add_months(end, -(args.months - 1))
    print(f"Frissites: {start} .. {end}")

    months = month_range(start, end)
    all_new = []
    for p in FETCH_PARTNER_CODES:
        rows = fetch_one((p, months, requests.Session()))
        all_new.extend(rows)
        print(f"{p}: {len(rows)} sor")

    new_df = pd.DataFrame(all_new)
    if new_df.empty:
        print("Nincs uj adat.")
        return
    new_df["month"] = new_df["month"].astype(str)

    old = pd.read_parquet(args.out)
    old = old[~old["month"].isin(months)]
    combined = pd.concat([old, new_df], ignore_index=True)
    combined = combined.drop_duplicates(subset=["month", "partner", "product", "flow"], keep="last")
    combined = combined.sort_values(["month", "partner", "product", "flow"]).reset_index(drop=True)
    combined["partner"] = combined["partner"].astype("category")
    combined["product"] = combined["product"].astype("category")
    combined.to_parquet(args.out, index=False, compression="snappy")
    print(f"Kesz: {len(combined):,} sor, honapok: {combined['month'].min()} .. {combined['month'].max()}")


if __name__ == "__main__":
    main()
