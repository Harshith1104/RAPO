# Free NSE Data Quality Report

## Result

The daily pilot is usable for research only inside the explicitly admitted
window **2017-01-02 through 2025-12-31**. Full raw history is retained for audit,
but the loader excludes dates outside that interval for qualified requests.

| Metric | 40 equities | NIFTY 50 | India VIX |
|---|---:|---:|---:|
| Raw observations | 262,494 | 4,682 | 4,563 |
| Raw first date | 1996-01-01 (earliest) | 2007-09-17 | 2008-03-03 |
| Raw last date | 2026-10-16 | 2026-10-16 | 2026-10-16 |
| Qualified observations | 88,960 | 2,220 | 2,206 |
| Qualified missing-session percentage | 0.089969% each | 0.179937% | 0.764732% |
| Qualified structural failures | 0 | 0 | 0 |
| Quality result | 40 Qualified | Qualified | Qualified |

All 40 equities share 2,224 admitted dates, allowing an inner-joined five-symbol
smoke panel of 2,224 rows with no missing values.

## Why full raw history is not admitted

Across the complete equity files, the audit records:

- 3 invalid-price rows;
- 386 OHLC inconsistencies;
- 3,416 observations conflicting with the historical NSE calendar;
- 101 price jumps above 30%, of which 61 lack a same-row split marker;
- 1,494 supplied dividend or split events;
- zero duplicate timestamps and zero negative volumes.

Some calendar conflicts may reflect gaps in third-party historical calendars,
but clear failures exist. In particular, the files contain 2026 observations on
dates identified as market holidays by NSE, including 1 May, 28 May, 26 June,
14 September and 2 October. Therefore 2026 is preserved but not qualified.

Recognized special sessions—2010-02-06, the 2019 and 2020 Muhurat sessions, and
the 2025-02-01 Budget session—are labelled `special_trading_session`, not treated
as weekend corruption. The 2017–2025 window has no unexplained non-session rows.

## Quality policy

A qualified window requires:

- at least 1,250 observations and five years of chronological coverage;
- no duplicate timestamps;
- no unexplained weekend or exchange-holiday observations;
- no more than 5% missing scheduled sessions;
- at least 99% structurally valid OHLCV rows.

Qualified loading also removes any row carrying a structural flag. Raw files and
normalized Parquet retain every source value, raw timestamp and quality flag, so
no correction or outlier removal is silent.

Adjusted close is stored separately from unadjusted OHLC. It is never substituted
automatically. The corporate-action catalogue is retained as an auxiliary source;
future-announced actions and non-equity records mean it must be filtered by symbol,
series, action date and research as-of date before use.

Cross-source price comparison was not claimed because no second intraday/daily
source with sufficiently clear permission was acquired.
