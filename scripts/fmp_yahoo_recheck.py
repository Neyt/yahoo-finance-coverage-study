"""
Targeted re-check for tickers with low/zero Yahoo coverage.

Behavior:
- Load the postprocessed CSV `results/data/fmp_vs_yahoo_full_postprocessed.csv`
- Select tickers where `yahoo_count==0` OR `yahoo_coverage_on_fmplifetime==0`
- For each ticker, try yfinance.Ticker.history(period='max') with up to 5 retries
  and exponential backoff. Record the final row count and any exception message.
- Save results to `results/data/fmp_yahoo_recheck.csv` and print a short summary.

Run (PowerShell):
  conda activate my_quant_lab ; python "workspace_tools\scripts\dev\fmp_yahoo_recheck.py"

This is a diagnostic script — it won't modify other workspace files.
"""

import csv
import time
import traceback
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path("d:/quantum fund 2")
IN_CSV = ROOT / "results" / "data" / "fmp_vs_yahoo_full_postprocessed.csv"
OUT_CSV = ROOT / "results" / "data" / "fmp_yahoo_recheck.csv"

MAX_RETRIES = 5
BACKOFF_BASE = 1.5


def recheck_ticker(ticker: str):
    """Try to download history for ticker with retries. Return dict with results."""
    result = {
        "ticker": ticker,
        "recheck_count": None,
        "first_row_date": None,
        "last_row_date": None,
        "success": False,
        "error": None,
    }

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            # Use Ticker.history which is a bit more explicit and returns a DataFrame
            tk = yf.Ticker(ticker)
            # call without the threads kwarg for yfinance compatibility
            df = tk.history(period="max")

            if df is None:
                # yfinance sometimes returns None
                raise RuntimeError("yfinance returned None")

            rows = len(df)
            result["recheck_count"] = int(rows)
            if rows > 0:
                result["first_row_date"] = str(df.index.min().date())
                result["last_row_date"] = str(df.index.max().date())
                result["success"] = True
                result["error"] = None
                return result

            # zero rows is a valid result — not a transient error
            result["recheck_count"] = 0
            result["success"] = True
            result["error"] = None
            return result

        except Exception as e:
            # Record the exception and retry if attempts remain
            result["error"] = f"attempt_{attempt}: {type(e).__name__}: {str(e)[:400]}"
            if attempt < MAX_RETRIES:
                backoff = BACKOFF_BASE**attempt
                time.sleep(backoff)
                continue
            else:
                # final attempt failed
                result["success"] = False
                # include traceback snippet for debugging
                tb = traceback.format_exc()
                result["error"] = (
                    result["error"] + " | tb: " + tb.splitlines()[-1][:400]
                )
                return result


def main():
    if not IN_CSV.exists():
        print(f"[ERROR] Input CSV not found: {IN_CSV}")
        return

    df = pd.read_csv(IN_CSV, dtype={"ticker": str})

    # Select problem tickers: yahoo_count missing/0 OR yahoo_coverage_on_fmplifetime == 0
    mask = (
        (df["yahoo_count"].isna())
        | (df["yahoo_count"] == 0)
        | (df["yahoo_coverage_on_fmplifetime"] == 0)
    )
    problem = df.loc[mask, "ticker"].dropna().unique().tolist()

    if len(problem) == 0:
        print("[INFO] No tickers with yahoo_count==0 found. Nothing to recheck.")
        return

    print(f"[INFO] {len(problem)} tickers to recheck (showing up to 200)")

    results = []
    # Limit to 200 for safety; user can rerun for full set if desired
    for i, ticker in enumerate(problem[:200], start=1):
        print(f"[{i}/{min(200,len(problem))}] Rechecking {ticker} ...", end=" ")
        res = recheck_ticker(ticker)
        results.append(res)
        status = "OK" if res.get("success") else "FAIL"
        print(status, f"rows={res.get('recheck_count')}")

    # Write results to CSV
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    keys = [
        "ticker",
        "recheck_count",
        "first_row_date",
        "last_row_date",
        "success",
        "error",
    ]
    with OUT_CSV.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        for r in results:
            writer.writerow(r)

    # Print short summary
    summary = pd.read_csv(OUT_CSV)
    total = len(summary)
    zero_rows = int((summary["recheck_count"] == 0).sum())
    succeeded = int(summary["success"].sum())
    failed = total - succeeded
    print("\n[SUMMARY]")
    print(f"  tickers_checked: {total}")
    print(f"  succeeded (any response including 0 rows): {succeeded}")
    print(f"  failed (exceptions after retries): {failed}")
    print(f"  present_but_zero_rows (Yahoo returned empty history): {zero_rows}")
    print(f"  results saved to: {OUT_CSV}")


if __name__ == "__main__":
    main()
