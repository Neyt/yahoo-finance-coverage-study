"""Post-process FMP vs Yahoo comparison CSV.

Computes lifetime-normalized coverage (normalized to each ticker's FMP min/max period),
produces summary statistics and simple plots, and writes a markdown report.

Outputs:
- results/mlartifacts/fmp_vs_yahoo_coverage_hist_fmpnorm.png
- results/mlartifacts/fmp_vs_yahoo_coverage_cdf_fmpnorm.png
- results/mlartifacts/fmp_vs_yahoo_report.md

Run from workspace root (script will use absolute paths under repo):
    conda activate my_quant_lab ; python fmp_vs_yahoo_postprocess.py
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(r"d:/quantum fund 2")
IN_CSV = ROOT / "results" / "data" / "fmp_vs_yahoo_full.csv"
OUT_DIR = ROOT / "results" / "mlartifacts"
OUT_DIR.mkdir(parents=True, exist_ok=True)


def parse_dates(df, cols):
    for c in cols:
        df[c] = pd.to_datetime(df[c], errors="coerce")


def business_days_inclusive(start, end):
    if pd.isna(start) or pd.isna(end) or end < start:
        return 0
    # pandas bdate_range counts business days inclusive
    return len(pd.bdate_range(start, end))


def main():
    if not IN_CSV.exists():
        raise SystemExit(f"Input CSV not found: {IN_CSV}")

    df = pd.read_csv(IN_CSV)
    # Expect columns: ticker, fmp_count, fmp_min_date, fmp_max_date, yahoo_count, yahoo_min_date, yahoo_max_date, fmp_coverage_pct, yahoo_coverage_pct
    parse_dates(
        df, ["fmp_min_date", "fmp_max_date", "yahoo_min_date", "yahoo_max_date"]
    )

    # Compute FMP lifetime expected business days
    df["fmp_expected_bd"] = df.apply(
        lambda r: business_days_inclusive(r["fmp_min_date"], r["fmp_max_date"]), axis=1
    )

    # Normalized coverage: fraction of expected FMP days covered by each source
    df["fmp_coverage_lifetime"] = np.where(
        df["fmp_expected_bd"] > 0, df["fmp_count"] / df["fmp_expected_bd"], np.nan
    )
    df["yahoo_coverage_on_fmplifetime"] = np.where(
        df["fmp_expected_bd"] > 0, df["yahoo_count"] / df["fmp_expected_bd"], np.nan
    )

    # Clip to [0,1]
    df["fmp_coverage_lifetime"] = df["fmp_coverage_lifetime"].clip(0, 1)
    df["yahoo_coverage_on_fmplifetime"] = df["yahoo_coverage_on_fmplifetime"].clip(0, 1)

    # Summary stats
    summary = {}
    for col in ["fmp_coverage_lifetime", "yahoo_coverage_on_fmplifetime"]:
        s = df[col].dropna()
        summary[col] = {
            "count": int(s.size),
            "mean": float(s.mean()),
            "median": float(s.median()),
            "std": float(s.std()),
            "min": float(s.min()),
            "max": float(s.max()),
        }

    # Threshold table
    thresholds = [0.5, 0.6, 0.7, 0.8, 0.9, 0.95]
    thresh_tbl = []
    for t in thresholds:
        row = {"threshold": t}
        for col in ["fmp_coverage_lifetime", "yahoo_coverage_on_fmplifetime"]:
            pct = (df[col] >= t).mean() * 100
            row[col] = float(pct)
        thresh_tbl.append(row)

    # Plots: histogram and CDF
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.hist(
        df["fmp_coverage_lifetime"].dropna(),
        bins=50,
        alpha=0.6,
        label="FMP (lifetime-normalized)",
    )
    ax.hist(
        df["yahoo_coverage_on_fmplifetime"].dropna(),
        bins=50,
        alpha=0.6,
        label="Yahoo on FMP lifetime",
    )
    ax.set_xlabel("Coverage fraction (0..1)")
    ax.set_ylabel("Tickers")
    ax.set_title("Histogram: coverage normalized to FMP lifetime")
    ax.legend()
    hist_path = OUT_DIR / "fmp_vs_yahoo_coverage_hist_fmpnorm.png"
    fig.tight_layout()
    fig.savefig(hist_path)
    plt.close(fig)

    # CDF
    fig, ax = plt.subplots(figsize=(8, 5))
    for col, label in [
        ("fmp_coverage_lifetime", "FMP (lifetime)"),
        ("yahoo_coverage_on_fmplifetime", "Yahoo on FMP lifetime"),
    ]:
        data = np.sort(df[col].dropna())
        if data.size == 0:
            continue
        cdf = np.arange(1, data.size + 1) / data.size
        ax.plot(data, cdf, label=label)
    ax.set_xlabel("Coverage fraction")
    ax.set_ylabel("CDF")
    ax.set_title("CDF of lifetime-normalized coverage")
    ax.grid(True)
    ax.legend()
    cdf_path = OUT_DIR / "fmp_vs_yahoo_coverage_cdf_fmpnorm.png"
    fig.tight_layout()
    fig.savefig(cdf_path)
    plt.close(fig)

    # Write summary markdown
    md = []
    md.append("# FMP vs Yahoo — Lifetime-normalized coverage report\n")
    md.append(f"Generated: {pd.Timestamp.now()}\n")
    md.append("## Key summary (normalized to each ticker's FMP lifetime)\n")
    for k, v in summary.items():
        md.append(f"### {k}\n")
        md.append("\n")
        md.append("- count: {:.0f}".format(v["count"]))
        md.append("- mean: {:.3f}".format(v["mean"]))
        md.append("- median: {:.3f}".format(v["median"]))
        md.append("- std: {:.3f}".format(v["std"]))
        md.append("- min: {:.3f}".format(v["min"]))
        md.append("- max: {:.3f}\n".format(v["max"]))

    md.append(
        "## Threshold table (percentage of tickers meeting threshold on lifetime-normalized coverage)\n"
    )
    md.append("| threshold | fmp_% | yahoo_% |\n|---:|---:|---:|\n")
    for r in thresh_tbl:
        md.append(
            f"| {r['threshold']:.2f} | {r['fmp_coverage_lifetime']:.2f} | {r['yahoo_coverage_on_fmplifetime']:.2f} |\n"
        )

    md.append("\n## Plots\n")
    md.append(f"- Histogram: {hist_path}\n")
    md.append(f"- CDF: {cdf_path}\n")
    md.append("\n## Notes and next steps\n")
    md.append(
        "- Coverage computed relative to each ticker's FMP lifetime (FMP min->max dates). This avoids penalizing tickers that listed late or delisted early.\n"
    )
    md.append(
        "- Consider also computing coverage relative to Yahoo lifetime, or a combined lifetime.\n"
    )
    md.append(
        "- Exclude very short-lived tickers or non-tradeable classes for fairer comparisons.\n"
    )
    md.append(
        "- Add retry/backoff for Yahoo to reduce transient failures; consider using cached/yahoo snapshot if available.\n"
    )

    report_path = OUT_DIR / "fmp_vs_yahoo_report.md"
    report_path.write_text("\n".join(md), encoding="utf8")

    # Save augmented CSV
    out_csv = ROOT / "results" / "data" / "fmp_vs_yahoo_full_postprocessed.csv"
    df.to_csv(out_csv, index=False)

    print("Postprocessing complete.")
    print(f"Saved augmented CSV: {out_csv}")
    print(f"Saved report: {report_path}")
    print(f"Saved plots: {hist_path}, {cdf_path}")


if __name__ == "__main__":
    main()
