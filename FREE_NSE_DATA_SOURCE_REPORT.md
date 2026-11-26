# Free NSE Data Source Report

Discovery was performed on 2026-10-20. Repository commits and Kaggle version
metadata are pinned below; a public URL was never treated as proof of permission.

| Source | Discovery result | Published content | License / permission finding | Acquisition decision |
|---|---|---|---|---|
| [Kaggle `hk7797/stock-market-india`](https://www.kaggle.com/datasets/hk7797/stock-market-india) | **Authentication required** | API version 6, last updated 2021-01-02; 6,216,364,607 bytes; 150 NSE stocks and 9 indices described from January 2017; HDF5 plus per-symbol CSV | Kaggle API reports CC BY-NC-SA 4.0. Noncommercial, attribution, and share-alike restrictions apply; underlying-data redistribution rights still require care. | Not downloaded. No credentials exist. A full acquisition also exceeds the 5 GiB approval threshold. The API confirms per-file pilots are possible after authentication. |
| [rahulkanadia/IndianMarkets_DataBackfill](https://github.com/rahulkanadia/IndianMarkets_DataBackfill) | **Permission unclear** | Commit `af4d583e9bc0b5d7567b33bd5ec575cee5cbae3a`; 554 direct Git blobs totalling 5,869,464,065 bytes; README claims one-minute data through 2025-12-31 | No `LICENSE` and no upstream provider/provenance in the README. Public Git hosting is not a usage grant. | No files downloaded, including the requested five-stock pilot. Obtain written permission and provenance first. |
| [aswinv90/indian-market-historical-data](https://github.com/aswinv90/indian-market-historical-data) | **Downloaded successfully — controlled pilot** | Commit `71cce270fbdcca7f94f360f41f3e423725c9734a`; daily NSE/BSE prices, indices and corporate actions. Update code identifies `yfinance`/Yahoo as the price pipeline. | Repository `LICENSE` permits personal, noncommercial and educational research with attribution. It prohibits commercial use/offerings without written permission. This does not authorize public website redistribution. | Downloaded 40 NSE equities, NIFTY 50, India VIX, corporate actions, index catalogue, README and LICENSE. |
| [debaonline4u/NSE-Data](https://github.com/debaonline4u/NSE-Data) | **Permission unclear** | Commit `d2b152d36c8d246fceb90707562870db619c7097`; repository contains 48 small daily files and links a claimed 6.5 GB Drive collection with 1m–daily intervals | No license. README explicitly says the maintainer found the Drive and does not own it. | Drive collection not inspected or downloaded; no quota bypass, third-party mirror, or bulk transfer attempted. |

The NIFTY-500 files are normal Git blobs rather than Git LFS pointers, but that
technical accessibility does not resolve the missing license. Likewise, the
alternative repository's research intent does not constitute permission from the
underlying owner.

## Local prerequisites and capacity

- Free space before acquisition: 304 GiB.
- Official Kaggle CLI installed in `.venv`: version 2.2.4.
- No `~/.kaggle/kaggle.json` or equivalent credentials were found.
- `pyarrow`, `h5py`, and `pandas-market-calendars` were installed from
  `requirements_research_data.txt`.
- NSE order-event data under `hft_engine/` remains separate and unchanged.

## Status taxonomy

The manifest supports **Downloaded successfully**, **Available but not
downloaded**, **Authentication required**, **Permission unclear**, **Unavailable**
and **Failed validation**. This discovery produced one downloaded source, one
authentication-required source and two permission-unclear sources; none were
mislabelled merely because a URL was reachable.
