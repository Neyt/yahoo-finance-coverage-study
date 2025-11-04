#!/usr/bin/env python3
"""Compare historical coverage between local FMP (QSConnect) DuckDB and Yahoo Finance.

Saves a CSV with per-ticker row counts and date ranges for both sources.

Usage examples:
  # quick sample (50 tickers)
  python fmp_vs_yahoo_compare.py --sample 50

  # full run
  python fmp_vs_yahoo_compare.py --out results/data/fmp_vs_yahoo_full.csv

This script expects the QSConnect DuckDB at:
  d:\\quantum fund 2\\data\\qsconnect\\database\\qsconnect.duckdb

It uses yfinance to download data from Yahoo. Runs faster if your conda env has:
  duckdb, pandas, yfinance, tqdm

Save outputs to results/data/
"""
from __future__ import annotations

import argparse
import concurrent.futures
import csv
import datetime as dt
import os
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import duckdb
    import pandas as pd
    import yfinance as yf
    from tqdm import tqdm
except Exception as e:
    print(
        "Missing dependencies. Please install duckdb, pandas, yfinance, tqdm in your environment."
    )
    print(e)
    sys.exit(1)


ROOT = Path("d:/quantum fund 2")
DB_PATH = ROOT / "data" / "qsconnect" / "database" / "qsconnect.duckdb"
OUT_DIR = ROOT / "results" / "data"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def discover_tickers_from_duckdb(db_path: Path) -> List[str]:
    """Try to find a table with a ticker-like column and return distinct tickers.

    This is defensive: it lists tables and looks for columns named 'symbol' or 'ticker'.
    """
    con = duckdb.connect(database=str(db_path))
    try:
        tables = [
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema='main'"
            ).fetchall()
        ]
    except Exception:
        tables = [
            r[0]
            for r in con.execute(
                "SELECT table_name FROM information_schema.tables"
            ).fetchall()
        ]

    candidate_cols = ["symbol", "ticker", "id", "asset"]
    # Prefer direct historical prices table if present
    preferred = ["historical_prices_fmp", "historical_prices"]
    for p in preferred:
        if p in tables:
            try:
                cols = [
                    c[1].lower()
                    for c in con.execute(f"PRAGMA table_info('{p}')").fetchall()
                ]
                if "symbol" in cols:
                    return p, "symbol"
            except Exception:
                pass

    for t in tables:
        try:
            # PRAGMA table_info returns tuples like (cid, name, type, notnull, dflt_value, pk)
            cols = [
                c[1].lower()
                for c in con.execute(f"PRAGMA table_info('{t}')").fetchall()
            ]
        except Exception:
            continue
        for col in candidate_cols:
            if col in cols:
                q = f"SELECT DISTINCT {col} FROM '{t}' WHERE {col} IS NOT NULL"
                try:
                    rows = con.execute(q).fetchall()
                except Exception:
                    continue
                tickers = [r[0] for r in rows if isinstance(r[0], str) and r[0].strip()]
                if tickers:
                    print(f"Found {len(tickers)} tickers in table {t} column {col}")
                    return sorted(set(tickers))

    # fallback: try a common table name
    for t in [
        "prices",
        "historical_prices",
        "bundle_prices",
        "bundle_historical_prices",
    ]:
        try:
            rows = con.execute(f"SELECT DISTINCT symbol FROM '{t}' LIMIT 1").fetchall()
            if rows:
                tickers = [
                    r[0]
                    for r in con.execute(
                        f"SELECT DISTINCT symbol FROM '{t}'"
                    ).fetchall()
                ]
                return sorted(set([t for t in tickers if isinstance(t, str)]))
        except Exception:
            continue

    raise RuntimeError(
        f"Could not discover tickers automatically in {db_path}. Please provide a ticker list."
    )


def fmp_stats_for_ticker(
    con: duckdb.DuckDBPyConnection,
    table_col: Tuple[str, str],
    ticker: str,
    date_col_candidates: List[str],
) -> Dict:
    table, col = table_col
    # try to find date column
    date_col = None
    for dc in date_col_candidates:
        try:
            q = f"SELECT MIN({dc}), MAX({dc}), COUNT(*) FROM '{table}' WHERE {col} = ?"
            res = con.execute(q, [ticker]).fetchone()
            if res and res[2] > 0:
                date_col = dc
                return {
                    "fmp_count": int(res[2]),
                    "fmp_min_date": res[0],
                    "fmp_max_date": res[1],
                }
        except Exception:
            continue
    # fallback: just count rows
    try:
        q = f"SELECT COUNT(*) FROM '{table}' WHERE {col} = ?"
        res = con.execute(q, [ticker]).fetchone()
        return {"fmp_count": int(res[0])}
    except Exception:
        return {"fmp_count": 0}


def download_yahoo_stats(ticker: str, start: str, end: str) -> Dict:
    try:
        df = yf.download(ticker, start=start, end=end, progress=False, threads=False)
        if isinstance(df, pd.DataFrame) and not df.empty:
            return {
                "yahoo_count": int(len(df)),
                "yahoo_min_date": str(df.index.min().date()),
                "yahoo_max_date": str(df.index.max().date()),
            }
        else:
            return {"yahoo_count": 0}
    except Exception as e:
        return {"yahoo_count": 0, "error": str(e)}


def find_table_and_col(db_path: Path) -> Tuple[str, str]:
    con = duckdb.connect(database=str(db_path))
    tables = [
        r[0]
        for r in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema='main'"
        ).fetchall()
    ]
    candidate_cols = ["symbol", "ticker", "id", "asset"]
    # Prefer price table if available
    for pref in ("historical_prices_fmp", "historical_prices"):
        if pref in tables:
            try:
                cols = [
                    c[1].lower()
                    for c in con.execute(f"PRAGMA table_info('{pref}')").fetchall()
                ]
                for col in candidate_cols:
                    if col in cols:
                        return pref, col
            except Exception:
                pass

    for t in tables:
        try:
            cols = [
                c[1].lower()
                for c in con.execute(f"PRAGMA table_info('{t}')").fetchall()
            ]
        except Exception:
            continue
        for col in candidate_cols:
            if col in cols:
                return t, col
    raise RuntimeError("No suitable table/column found in duckdb")


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--sample", type=int, default=0, help="If >0 use a sample of this many tickers"
    )
    p.add_argument("--out", type=str, default=str(OUT_DIR / "fmp_vs_yahoo.csv"))
    p.add_argument("--start", type=str, default="2000-01-01")
    p.add_argument("--end", type=str, default=dt.date.today().isoformat())
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()

    if not DB_PATH.exists():
        print(f"DuckDB not found at {DB_PATH}. Please provide a ticker list instead.")
        sys.exit(1)

    print(f"Opening DuckDB at {DB_PATH}")
    con = duckdb.connect(database=str(DB_PATH))
    table, col = find_table_and_col(DB_PATH)
    print(f"Using table '{table}' column '{col}' for tickers")

    # get tickers
    tickers = [
        r[0]
        for r in con.execute(
            f"SELECT DISTINCT {col} FROM '{table}' WHERE {col} IS NOT NULL"
        ).fetchall()
    ]
    tickers = [t for t in tickers if isinstance(t, str) and t.strip()]
    tickers = sorted(set(tickers))
    print(f"Discovered {len(tickers)} tickers from FMP bundle")
    if args.sample and args.sample > 0:
        tickers = tickers[: args.sample]
        print(f"Using sample of {len(tickers)} tickers")

    # find date-like columns for stats
    date_col_candidates = ["date", "day", "timestamp"]

    rows = []
    # prepare fmp stats for all tickers (fast in one query?) we'll loop
    for t in tickers:
        fmp = fmp_stats_for_ticker(con, (table, col), t, date_col_candidates)
        rows.append({"ticker": t, **fmp})

    # download yahoo in parallel
    start = args.start
    end = args.end
    print(
        f"Downloading Yahoo data for {len(tickers)} tickers from {start} to {end} with {args.workers} workers"
    )

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
        futures = {
            ex.submit(download_yahoo_stats, r["ticker"], start, end): r for r in rows
        }
        for fut in tqdm(concurrent.futures.as_completed(futures), total=len(futures)):
            r = futures[fut]
            try:
                res = fut.result()
            except Exception as e:
                res = {"yahoo_count": 0, "error": str(e)}
            r.update(res)

    # compute coverage percent relative to expected trading days (approx)
    expected_days = pd.bdate_range(start=start, end=end).size
    for r in rows:
        r["fmp_count"] = int(r.get("fmp_count", 0) or 0)
        r["yahoo_count"] = int(r.get("yahoo_count", 0) or 0)
        r["fmp_coverage_pct"] = (
            round(100.0 * r["fmp_count"] / expected_days, 2) if expected_days else None
        )
        r["yahoo_coverage_pct"] = (
            round(100.0 * r["yahoo_count"] / expected_days, 2)
            if expected_days
            else None
        )

    out_path = Path(args.out)
    fieldnames = [
        "ticker",
        "fmp_count",
        "fmp_min_date",
        "fmp_max_date",
        "yahoo_count",
        "yahoo_min_date",
        "yahoo_max_date",
        "fmp_coverage_pct",
        "yahoo_coverage_pct",
    ]
    with out_path.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in rows:
            writer.writerow({k: r.get(k, "") for k in fieldnames})

    df = pd.DataFrame(rows)

    # summary
    def pct_ge(df, col, threshold):
        return int((df[col] >= threshold).sum()) / len(df) * 100

    print("\nSummary:")
    print(f"Tickers tested: {len(df)}")
    print(f"Expected trading days between {start} and {end}: {expected_days}")
    for th in [50, 60, 70, 80, 90, 95]:
        print(
            f"% tickers with FMP coverage >= {th}%: {pct_ge(df, 'fmp_coverage_pct', th):.2f}%"
        )
        print(
            f"% tickers with Yahoo coverage >= {th}%: {pct_ge(df, 'yahoo_coverage_pct', th):.2f}%"
        )

    print(f"Saved results to {out_path}")


if __name__ == "__main__":
    main()
