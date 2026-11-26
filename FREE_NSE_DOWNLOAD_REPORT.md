# Free NSE Download Report

## Completed acquisition

The permitted pilot was fetched selectively from the pinned
`aswinv90/indian-market-historical-data` commit. No repository clone or full
dataset mirror was made.

| Item | Result |
|---|---:|
| Files downloaded/verified | 46 |
| Actual downloaded bytes | 13,688,083 (13.05 MiB) |
| NSE equity Parquet files | 40 |
| Index Parquet files | 2 |
| Corporate-action records | 43,797 |
| Empty/unreadable files | 0 |
| Checksum failures | 0 |
| Duplicate-content groups | 0 |
| Quarantined files | 0 |

Every receipt entry records the pinned URL, Git blob SHA-1, local size and
computed SHA-256. A second acquisition run validates and skips identical files;
it does not overwrite them. Interrupted transfers use `.part` files and resume
where the server supports ranges.

Receipt:
`research_data/manifests/indian_daily_download_receipt.json`

## Not downloaded

| Source | Status | Exact blocker |
|---|---|---|
| Kaggle Stock Market India | Authentication required | No local Kaggle credential. Full dataset is 6.216 GB and needs explicit storage approval; a small authenticated per-file pilot does not. |
| NIFTY-500 intraday Parquet | Permission unclear | No license or upstream provenance. Five requested symbols were confirmed present but were not fetched. |
| Alternative NSE Drive | Permission unclear | Repository disclaims ownership and supplies no license. Claimed 6.5 GB bulk collection was not accessed. |

No paid data was acquired, no access restriction was bypassed, and no dataset is
packaged for redistribution.

## Consolidated outcome

| Data source | Actual downloaded size | Instruments | Actual/verified dates | Frequency | Valid admitted observations | Missing data | Quality/status | License / research permission | Research readiness |
|---|---:|---|---|---|---:|---|---|---|---|
| `aswinv90` daily pilot | 13,688,083 bytes | 40 NSE equities, NIFTY 50, India VIX | Raw earliest 1996-01-01; raw latest 2026-10-16; qualified 2017-01-02–2025-12-31 | 1 day | 93,386 | Equities 0.089969%; NIFTY 50 0.179937%; India VIX 0.764732% scheduled sessions | Downloaded successfully; 42/42 catalog entries qualified for bounded window | Personal/noncommercial/educational research with attribution; no public/commercial redistribution | Daily research ready within gate |
| Kaggle Stock Market India | 0 | Publisher claims 150 stocks + 9 indices; not locally verified | Not locally verified | 1 minute | 0 | Not measured | Authentication required | Kaggle reports CC BY-NC-SA 4.0 | Not ready |
| NIFTY-500 intraday Parquet | 0 | 554 repository blobs; five requested symbols confirmed present | Not locally verified | 1 minute | 0 | Not measured | Permission unclear | No license/upstream provenance | Not ready |
| Alternative NSE Drive | 0 | Publisher claims NIFTY 50 + Next 50 + 2 indices | Not locally verified | 1m–1d | 0 | Not measured | Permission unclear | No license; linker disclaims ownership | Not ready |
