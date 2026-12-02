"""Egyszeri teljes letoltés: HU havi kivitel/behozatal, nyers partnerkodok, HS2+00+TOTAL.
2010-01-tol a legfrissebb honapig. Kimenet: egyetlen Parquet fajl.
Darabolas: partnerenkent x 24 honapos ablakonkent. Checkpoint-tel ujraindithato.
"""
import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date

import pandas as pd
import requests
from tqdm import tqdm

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.comext import fetch_comext, get_latest_month  # noqa: E402
from src.reference import FETCH_PARTNER_CODES, PRODUCT_CODES  # noqa: E402


def month_range(start: str, end: str):
    """YYYY-MM listaja start..end."""
    y0, m0 = map(int, start.split("-"))
    y1, m1 = map(int, end.split("-"))
    out = []
    y, m = y0, m0
    while (y < y1) or (y == y1 and m <= m1):
        out.append(f"{y:04d}-{m:02d}")
        m += 1
        if m == 13:
            m = 1
            y += 1
    return out


def chunk_months(months, size=24):
    for i in range(0, len(months), size):
        yield months[i:i + size]


def fetch_one(args):
    partner, months_chunk, session = args
    since, until = months_chunk[0], months_chunk[-1]
    rows = fetch_comext(
        reporter="HU",
        partner=[partner],
        product=PRODUCT_CODES,
        flow=["1", "2"],
        indicators=["VALUE_IN_EUROS", "QUANTITY_IN_100KG"],
        freq="M",
        since=since,
        until=until,
        session=session,
    )
    # rows: freq, reporter, partner, product, flow, indicators, time, value
    # Pivot indicators -> oszlopok
    recs = {}
    for r in rows:
        key = (r["time"], r["reporter"], r["partner"], r["product"], r["flow"])
        if key not in recs:
            recs[key] = {"month": r["time"], "reporter": r["reporter"],
                         "partner": r["partner"], "product": r["product"],
                         "flow": int(r["flow"]), "value_eur": None, "quantity_100kg": None}
        if r["indicators"] == "VALUE_IN_EUROS":
            recs[key]["value_eur"] = float(r["value"]) if r["value"] is not None else None
        elif r["indicators"] == "QUANTITY_IN_100KG":
            recs[key]["quantity_100kg"] = float(r["value"]) if r["value"] is not None else None
    return list(recs.values())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2010-01")
    ap.add_argument("--end", default=None, help="Alapertelmezett: legfrissebb COMEXT honap")
    ap.add_argument("--out", default="data/hungary_comext_monthly.parquet")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--chunk-months", type=int, default=24)
    ap.add_argument("--partners", default=None, help="Vesszovel elvalasztott partnerkodok teszteleshez")
    args = ap.parse_args()

    session = requests.Session()
    end = args.end or get_latest_month(session)
    if not end:
        raise SystemExit("Nem sikerult meghatarozni a legfrissebb honapot.")
    print(f"Idoszak: {args.start} .. {end}")
    months = month_range(args.start, end)
    partners = args.partners.split(",") if args.partners else FETCH_PARTNER_CODES

    checkpoint_path = args.out + ".checkpoint.json"
    done = set()
    if os.path.exists(checkpoint_path):
        done = set(tuple(x) for x in json.load(open(checkpoint_path)))

    tasks = []
    for p in partners:
        for ch in chunk_months(months, args.chunk_months):
            key = (p, ch[0], ch[-1])
            if key not in done:
                tasks.append((p, ch, requests.Session()))

    print(f"Feladatok: {len(tasks)} (kesz: {len(done)})")

    all_rows = []
    # Ha mar letezik kimenet, toltjuk be es folytatjuk (ujrainditas eseten)
    if os.path.exists(args.out):
        try:
            old = pd.read_parquet(args.out)
            all_rows = old.to_dict("records")
            print(f"Meglvo sorok betoltve: {len(all_rows)}")
        except Exception:
            pass

    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {ex.submit(fetch_one, t): t for t in tasks}
        for fut in tqdm(as_completed(futs), total=len(futs)):
            partner, ch, _ = futs[fut]
            try:
                rows = fut.result()
                all_rows.extend(rows)
                done.add((partner, ch[0], ch[-1]))
                json.dump(sorted([list(x) for x in done]), open(checkpoint_path, "w"))
            except Exception as e:
                print(f"HIBA {partner} {ch[0]}..{ch[-1]}: {e}", file=sys.stderr)

    df = pd.DataFrame(all_rows)
    df = df.drop_duplicates(subset=["month", "partner", "product", "flow"], keep="last")
    df = df.sort_values(["month", "partner", "product", "flow"]).reset_index(drop=True)
    # Tipusok a gyors szureshez
    df["month"] = df["month"].astype(str)
    df["partner"] = df["partner"].astype("category")
    df["product"] = df["product"].astype("category")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    df.to_parquet(args.out, index=False, compression="snappy")
    print(f"Kesz: {len(df):,} sor -> {args.out}")
    # Checkpoint torlese sikeres futas utan
    if os.path.exists(checkpoint_path):
        os.remove(checkpoint_path)


if __name__ == "__main__":
    main()
