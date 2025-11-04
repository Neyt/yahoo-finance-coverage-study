#!/usr/bin/env python3
"""Quick verification that Yahoo actually downloaded real data."""

import pandas as pd

df = pd.read_csv("d:/quantum fund 2/results/data/fmp_vs_yahoo_full.csv")

print("=" * 60)
print("YAHOO DOWNLOAD VERIFICATION")
print("=" * 60)

print(f"\n[INFO] Total tickers tested: {len(df)}")

print("\n[STATS] Yahoo count column statistics:")
print(df["yahoo_count"].describe())

yahoo_has_data = (df["yahoo_count"] > 0).sum()
yahoo_no_data = (df["yahoo_count"] == 0).sum()

print(
    f"\n[SUMMARY] Tickers with Yahoo data (>0 rows): {yahoo_has_data} / {len(df)} = {100*yahoo_has_data/len(df):.1f}%"
)
print(f"[SUMMARY] Tickers with NO Yahoo data (0 rows): {yahoo_no_data}")

print("\n[TOP 10] Tickers with most Yahoo data:")
print(
    df.nlargest(10, "yahoo_count")[
        ["ticker", "yahoo_count", "yahoo_min_date", "yahoo_max_date"]
    ].to_string()
)

print("\n[SAMPLE] 20 examples of tickers with substantial Yahoo data (1000+ rows):")
sample = df[df["yahoo_count"] >= 1000].head(20)
print(
    sample[
        ["ticker", "fmp_count", "yahoo_count", "yahoo_min_date", "yahoo_max_date"]
    ].to_string()
)

print("\n[COMPARISON] FMP vs Yahoo for well-covered tickers:")
well_covered = df[(df["fmp_count"] > 5000) & (df["yahoo_count"] > 5000)].head(10)
print(
    well_covered[
        [
            "ticker",
            "fmp_count",
            "yahoo_count",
            "fmp_min_date",
            "fmp_max_date",
            "yahoo_min_date",
            "yahoo_max_date",
        ]
    ].to_string()
)

print("\n[ZERO YAHOO] Sample of tickers with NO Yahoo data:")
zero_yahoo = df[df["yahoo_count"] == 0].head(20)
print(zero_yahoo[["ticker", "fmp_count", "fmp_min_date", "fmp_max_date"]].to_string())

print("\n" + "=" * 60)
print("[VERDICT] Yahoo data download status:")
if yahoo_has_data > len(df) * 0.95:
    print(f"[OK] SUCCESS - {yahoo_has_data}/{len(df)} tickers have Yahoo data")
    print("[OK] Yahoo downloads are working correctly!")
elif yahoo_has_data > len(df) * 0.5:
    print(f"[WARN] PARTIAL - {yahoo_has_data}/{len(df)} tickers have Yahoo data")
    print(f"[WARN] {yahoo_no_data} tickers failed to download")
else:
    print(f"[ERROR] FAILED - Only {yahoo_has_data}/{len(df)} tickers have Yahoo data")
    print("[ERROR] Yahoo downloads may not be working!")
print("=" * 60)
