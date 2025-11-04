"""
Try common Yahoo ticker variants for tickers that returned zero rows.

Reads `results/data/fmp_yahoo_recheck.csv`, for each ticker with recheck_count==0
tries variants like '<TICKER>.WS', '<TICKER>-W', '<TICKER>.W', '<TICKER>.PK', and
'<TICKER>.O' (NASDAQ) to see if Yahoo uses a different symbol. Saves results to
`results/data/fmp_yahoo_variants.csv`.

Run:
  conda activate my_quant_lab ; python workspace_tools\scripts\dev\fmp_yahoo_try_variants.py
"""

import csv
import time
import traceback
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path("d:/quantum fund 2")
RECHECK = ROOT / "results" / "data" / "fmp_yahoo_recheck.csv"
OUT = ROOT / "results" / "data" / "fmp_yahoo_variants.csv"

VARIANTS = ["{t}", "{t}.WS", "{t}-W", "{t}.W", "{t}.PK", "{t}.O"]


def try_variant(v):
    try:
        tk = yf.Ticker(v)
        df = tk.history(period="1d")
        if df is None:
            return 0
        return len(df)
    except Exception:
        return 0


def main():
    if not RECHECK.exists():
        print("[ERROR] Recheck CSV not found. Run fmp_yahoo_recheck.py first.")
        return
    df = pd.read_csv(RECHECK)
    zeros = df[df["recheck_count"] == 0]["ticker"].tolist()
    results = []
    for t in zeros:
        found = None
        for pattern in VARIANTS:
            v = pattern.format(t=t)
            count = try_variant(v)
            if count > 0:
                found = (v, count)
                break
            # be polite
            time.sleep(0.2)
        results.append(
            {
                "ticker": t,
                "found_variant": found[0] if found else "",
                "rows": found[1] if found else 0,
            }
        )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=["ticker", "found_variant", "rows"])
        writer.writeheader()
        for r in results:
            writer.writerow(r)

    print(f"Results written to: {OUT}")


if __name__ == "__main__":
    main()
