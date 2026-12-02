"""Helper for the local one-time fetch: preflight + smoke test + full run.
Usage: uv run --no-sync python scripts/fetch_local.py [--start 2010-01] [--workers 4]
It never deletes the checkpoint - re-running resumes where it stopped.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def run(cmd, **kw):
    print("+ " + " ".join(cmd), flush=True)
    return subprocess.run(cmd, **kw)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2010-01")
    ap.add_argument("--out", default="data/hungary_comext_monthly.parquet")
    ap.add_argument("--workers", type=int, default=4)
    smoke_options = ap.add_mutually_exclusive_group()
    smoke_options.add_argument("--skip-smoke", action="store_true")
    smoke_options.add_argument("--smoke-only", action="store_true")
    args = ap.parse_args()

    print("== 1. Preflight ==")
    print(f"Python: {sys.version.split()[0]}")
    try:
        import pandas, requests  # noqa: F401
        print("pandas + requests: OK")
    except ImportError as e:
        print(f"HIÁNYZÓ FÜGGŐSÉG: {e}\nFuttasd: uv sync --locked --no-dev --no-install-project")
        raise SystemExit(1)
    try:
        import pyarrow  # noqa: F401
        print("pyarrow: OK")
    except ImportError:
        print("HIÁNYZÓ: pyarrow — futtasd: uv sync --locked --no-dev --no-install-project")
        raise SystemExit(1)

    out_abs = os.path.abspath(args.out)
    os.makedirs(os.path.dirname(out_abs), exist_ok=True)
    free_gb = shutil.disk_usage(os.path.dirname(out_abs)).free / 1e9
    print(f"Szabad lemez: {free_gb:.1f} GB (min. 0.5 GB ajánlott)")
    if free_gb < 0.5:
        print("FIGYELMEZTETÉS: kevés szabad hely!")
    if os.path.exists(out_abs + ".checkpoint.json"):
        print("Checkpoint találva — a futás a megszakadt ponttól folytatódik.")

    if not args.skip_smoke:
        print("\n== 2. Smoke test (1 hónap, 2 partner) ==")
        with tempfile.TemporaryDirectory(prefix="comext-smoke-") as temp_dir:
            smoke_out = os.path.join(temp_dir, "smoke.parquet")
            r = run([sys.executable, os.path.join(ROOT, "scripts", "fetch_full.py"),
                     "--start", "2025-01", "--end", "2025-01",
                     "--partners", "DE,AT", "--out", smoke_out,
                     "--workers", "2"])
            if r.returncode != 0:
                print("\nSmoke test SIKERTELEN — ne indítsd el a teljes letöltést.")
                print("Ellenőrizd a hálózatot / proxyt / COMEXT elérhetőségét.")
                raise SystemExit(1)
            smoke = pandas.read_parquet(smoke_out)
            totals = smoke[
                (smoke["month"] == "2025-01") & (smoke["product"] == "TOTAL")
                & smoke["value_eur"].notna()
            ]
            found = set(zip(totals["partner"], totals["flow"]))
            if not {("DE", 1), ("DE", 2), ("AT", 1), ("AT", 2)} <= found:
                raise SystemExit("Smoke test SIKERTELEN — hiányoznak a partner/forgalom összesítések.")
        print("Smoke test OK.")

    if args.smoke_only:
        return

    print(f"\n== 3. Teljes letöltés: {args.start} -> legfrissebb ==")
    print("Ez 20–60 perc lehet. Ne zárd be a terminált. Ctrl+C esetén újrafuttatható.")
    r = run([sys.executable, os.path.join(ROOT, "scripts", "fetch_full.py"),
             "--start", args.start, "--out", args.out,
             "--workers", str(args.workers)])
    if r.returncode != 0:
        print("\nA futás megszakadt — futtasd újra ugyanezt a parancsot, a checkpointtől folytatódik.")
        raise SystemExit(r.returncode)
    print("\nKÉSZ. Ellenőrizd: python -c \"import pandas as pd; df=pd.read_parquet('data/hungary_comext_monthly.parquet'); print(df.shape, df['month'].min(), df['month'].max())\"")


if __name__ == "__main__":
    main()
