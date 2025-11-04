# Yahoo Finance vs FMP: Historical Data Coverage Comparison

A comprehensive empirical study comparing historical price data coverage between Financial Modeling Prep (FMP) and Yahoo Finance across 2,000 US-traded stocks over 25+ years (2000-2025).

## 📊 Key Findings

- **Yahoo Finance**: 46.7% of tickers had ≥50% coverage (strict baseline); ~96-97% lifetime-normalized coverage
- **FMP**: 37.55% of tickers had ≥50% coverage (strict baseline); ~96-97% lifetime-normalized coverage
- **Surprising Result**: Yahoo Finance (free) showed higher coverage than FMP (paid) in strict baseline tests
- **Important**: When normalized to each ticker's actual trading lifetime, both sources show excellent coverage
- **Coverage Gaps**: 63 tickers (3.2%) had zero Yahoo coverage—primarily warrants, delisted stocks, and special securities

## 🎯 Study Objectives

1. Validate FMP database comprehensiveness for 23-year backtests
2. Evaluate Yahoo Finance as a backup or primary data source
3. Identify realistic coverage expectations for historical data
4. Discover systematic gaps (survivorship bias, delisted stocks, etc.)

## 📁 Repository Structure

```
yahoo-finance-coverage-study/
├── README.md                          # This file
├── requirements.txt                   # Python dependencies
├── blog_post.md                       # Full 8,000+ word study report
├── scripts/
│   ├── fmp_vs_yahoo_compare.py       # Main comparison pipeline
│   ├── fmp_vs_yahoo_postprocess.py   # Lifetime-normalized analysis
│   ├── fmp_yahoo_recheck.py          # Retry diagnostic for missing tickers
│   ├── fmp_yahoo_try_variants.py     # Symbol variant probe
│   └── verify_yahoo_downloads.py     # Verification script
├── data/
│   ├── fmp_vs_yahoo_full.csv                    # Raw comparison (2,000 tickers)
│   ├── fmp_vs_yahoo_full_postprocessed.csv      # With lifetime metrics
│   ├── fmp_yahoo_recheck.csv                    # Retry results
│   └── fmp_yahoo_variants.csv                   # Variant probe results
└── .gitignore
```

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Access to a DuckDB database with FMP historical prices (or modify to use your own ticker list)
- Internet connection for Yahoo Finance downloads

### Installation

```bash
git clone https://github.com/YourUsername/yahoo-finance-coverage-study.git
cd yahoo-finance-coverage-study
pip install -r requirements.txt
```

### Usage

#### 1. Run Full Comparison (2,000 tickers)

```bash
python scripts/fmp_vs_yahoo_compare.py \
    --out data/fmp_vs_yahoo_full.csv \
    --workers 16
```

**Time**: ~2-3 minutes with 16 parallel workers

#### 2. Run Sample Test (50 tickers)

```bash
python scripts/fmp_vs_yahoo_compare.py \
    --sample 50 \
    --out data/fmp_vs_yahoo_sample.csv
```

**Time**: ~10-15 seconds

#### 3. Postprocess Results (Lifetime-Normalized Coverage)

```bash
python scripts/fmp_vs_yahoo_postprocess.py
```

**Outputs**:
- `data/fmp_vs_yahoo_full_postprocessed.csv`
- Histogram and CDF plots
- Short markdown report

#### 4. Diagnostics (Optional)

```bash
# Retry tickers with zero Yahoo coverage
python scripts/fmp_yahoo_recheck.py

# Try common symbol variants for missing tickers
python scripts/fmp_yahoo_try_variants.py

# Verify downloads were successful
python scripts/verify_yahoo_downloads.py
```

## 📈 Study Results Summary

### Strict Global Baseline (2000-2025 Window)

| Coverage Threshold | FMP (% tickers) | Yahoo (% tickers) |
|-------------------|-----------------|-------------------|
| ≥ 50%             | 37.55%          | 46.70%            |
| ≥ 60%             | 34.60%          | 43.35%            |
| ≥ 70%             | 31.45%          | 40.15%            |
| ≥ 80%             | 26.55%          | 34.70%            |
| ≥ 90%             | 24.20%          | 31.60%            |
| ≥ 95%             | 22.40%          | 29.65%            |

**Note**: This metric penalizes stocks that didn't exist for the full 25-year period.

### Lifetime-Normalized Results (Better Metric)

When normalized to each ticker's actual trading lifetime:
- **FMP**: ~96.4% average coverage over each stock's lifetime
- **Yahoo**: ~96.6% average coverage over the same lifetime
- **Difference**: Less than 0.5 percentage points

### Example: High-Coverage Tickers

| Ticker | FMP Count | Yahoo Count | FMP Lifetime Coverage | Yahoo Coverage (on FMP lifetime) |
|--------|-----------|-------------|----------------------|----------------------------------|
| AAPL   | 6,488     | 6,498       | 96.40%               | 96.55%                           |
| MSFT   | 6,488     | 6,498       | 96.40%               | 96.55%                           |
| GOOGL  | 6,488     | 6,498       | 96.40%               | 96.55%                           |

## 🔍 Key Insights

### 1. Coverage Metrics Matter

Don't use strict global baseline for coverage analysis. Lifetime-normalized metrics provide a fairer comparison.

### 2. Warrants Are a Yahoo Coverage Gap

If your universe includes warrants (tickers ending in `W`):
- FMP covers them (339+ rows for warrant tickers in our study)
- Yahoo often doesn't (most warrants returned zero data)

### 3. Free ≠ Lower Quality

Yahoo Finance (free) performed as well as or better than FMP (paid) in our tests.

### 4. Local Database Advantages

Why we prefer local FMP database:
- **Speed**: No network latency
- **Reproducibility**: Same data every time
- **Reliability**: No API rate limits or downtime
- **Cost**: One-time download vs. per-request charges

### 5. Symbol Mapping Is Critical

Many "missing ticker" issues are symbol mapping problems, not data availability issues.

## 🛠️ Customization

### Use Your Own Ticker List

Edit `scripts/fmp_vs_yahoo_compare.py` around line 100:

```python
# Replace auto-discovery with your list
tickers = ['AAPL', 'MSFT', 'GOOGL', 'AMZN', 'TSLA']
```

### Change Date Range

```bash
python scripts/fmp_vs_yahoo_compare.py \
    --start 2010-01-01 \
    --end 2020-12-31
```

### Adjust Worker Count (Rate Limiting)

```bash
# Conservative (slower but polite)
python scripts/fmp_vs_yahoo_compare.py --workers 4

# Aggressive (faster but may hit limits)
python scripts/fmp_vs_yahoo_compare.py --workers 32
```

## 📚 Documentation

- **Full Study Report**: See [`blog_post.md`](blog_post.md) for the complete 8,000+ word analysis
- **Methodology**: Detailed explanation of metrics, baselines, and implementation
- **Lessons Learned**: 6 critical takeaways from the study
- **Caveats**: Important limitations and considerations
- **Future Work**: Recommended next steps for improvement

## 🤝 Contributing

Contributions are welcome! Areas for improvement:

1. **Exchange-aware symbol mapping** - Handle international exchanges
2. **Multi-provider comparison** - Add Alpha Vantage, Polygon.io, Quandl
3. **Data accuracy validation** - Point-by-point OHLCV comparison
4. **Survivorship bias analysis** - Quantify impact on backtest results
5. **Intraday data comparison** - Extend study to minute/tick bars

## 📝 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

- **Yahoo Finance** (`yfinance` library) - Free historical data API
- **Financial Modeling Prep** - Premium financial data provider
- **DuckDB** - Fast embedded database for local data storage

## 📧 Contact

Questions or feedback? Open an issue or contact the Quantum Fund Research Team.

---

**Study Date**: November 3, 2025  
**Version**: 1.0  
**Study ID**: fmp_vs_yahoo_2025_11_03
