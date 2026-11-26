# Free NSE Data Setup and Run

## Environment

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pip install -r requirements_research_data.txt
```

Downloaded market data, normalized Parquet, receipts, quality JSON and credentials
are excluded by `.gitignore`.

## Reproduce the permitted daily pilot

```bash
.venv/bin/python scripts/acquire_free_nse_pilot.py
.venv/bin/python scripts/build_free_nse_catalogue.py
```

The acquisition is pinned to commit
`71cce270fbdcca7f94f360f41f3e423725c9734a`, checks disk space, refuses silent
overwrites, resumes partial files and verifies every final size and SHA-256.

## Research loader

```python
from research_pipeline import ResearchDataStore

store = ResearchDataStore("FREE_NSE_DATA_MANIFEST.json")
reliance = store.load_bars(
    "RELIANCE", start="2020-01-01", end="2024-12-31", as_of="2024-12-31"
)
closes = store.synchronize(
    ["RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS"],
    field="close", start="2020-01-01", end="2024-12-31", as_of="2024-12-31"
)
metadata = store.metadata("RELIANCE")
```

Qualified loading automatically clamps results to the manifest's admitted window
and hides structurally flagged rows. Use `qualified_only=False` only for explicit
data-forensics work; it exposes unqualified source history.

## Kaggle credential setup

No credentials are currently configured. To enable a small per-file pilot:

1. Sign in to Kaggle and open **Settings → API → Create New Token**.
2. Save the downloaded token locally without printing it.
3. Install it with owner-only permissions:

```bash
mkdir -p ~/.kaggle
mv ~/Downloads/kaggle.json ~/.kaggle/kaggle.json
chmod 600 ~/.kaggle/kaggle.json
.venv/bin/kaggle datasets files hk7797/stock-market-india
```

After credentials exist, first request one published CSV rather than the entire
6.216 GB dataset, for example:

```bash
.venv/bin/kaggle datasets download \
  -d hk7797/stock-market-india \
  -f 'FullDataCsv/AARTIIND__EQ__NSE__NSE__MINUTE.csv' \
  -p research_data/raw/kaggle_stock_market_india
```

Do not run a full-dataset download until the user explicitly approves more than
5 GiB of new storage. Never commit `kaggle.json`.

## Tests executed

```bash
.venv/bin/python -m unittest discover -s tests -v
ctest --test-dir hft_engine/build-release --output-on-failure
```

Actual result on 2026-10-20: 36/36 Python tests passed (17 new data-pipeline and
19 preserved model tests), and all 5 existing C++ Release CTest targets passed.

## Capability separation

- `research_data/normalized/intraday_1m/`: future bar research only.
- `research_data/normalized/daily/`: daily research data used by this API.
- `hft_engine/data/`: separate order-event reconstruction and execution data.

No candle adapter creates fictitious order IDs, queue positions or exchange events.
