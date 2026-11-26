# A3.5 — bounded free-data discovery

Completed inventory, local validation and metadata discovery. No newly downloaded market-data session and no new freely usable, qualified multi-day NSE CM MBO source was verified. This is a bounded negative finding, not proof none exists.

Five local bhavcopy archives pass CRC, filename/header/date and five-stock EQ structural checks. Four are 2023 sessions; the fifth is 19-Oct-2026. Twenty 2023 observations were reconciled; five 2026 observations have no qualified vendor comparator. The two newly supplied June files do not have required provenance sidecars. Prior ten exact reference capabilities remain; no new certification is granted.

The consolidated inventory is `dataset_inventory.json`, supplemented by `dataset_inventory_detail.json` for exact original quality/missingness fields, raw-file hashes and all prior source/licence entries; original hashes are in `protected_before.json`. It covers vendor normalized files, corporate actions, exploratory returns, official ZIPs, C++ catalogue, strict return manifest and loader pointers. Raw vendor/archived-result hashes remain in the protected inventory and existing download receipt. Vendor history extends beyond the qualified 2017–2025 loader window; file coverage is not research permission.

## Source comparison

| Source | Class / status | Market rows inspected | Permission / blocker |
| --- | --- | --- | --- |
| NSE | DAILY_OHLCV; FREE_DAILY_OHLCV_ACCESS_UNVERIFIED | 0 | no static ordinary export URL exposed by accessible UI; annual backend limit unverified |
| NSE/user-supplied | DAILY_OHLCV; FREE_DAILY_OHLCV_LOCAL_EVIDENCE | 25 | new June14/16 sidecars absent; UDiFF gate unchanged; complete action reviews absent |
| TejHQ | DAILY_OHLCV_AND_DERIVED; ACCESS_LICENSE_UNVERIFIED | 0 | resolve exchange-derived reuse rights before pilot; complex-action factor handling not certification-ready |
| NSE | MBO_SAMPLE_INCOMPLETE; FREE_SAMPLE_NOT_QUALIFIED_MBO | 600000 (prior audit reused) | partial sample; missing references/crossed books/unknown full session; no new distinct CM MBO sample found on product page |
| NSE | TRADE_PRINTS_CANDIDATE; ACCESS_LICENSE_UNVERIFIED | 0 | actual dates/schema/counts unknown; trade-only does not reconstruct additions/cancellations |
| ShabbirHasan1/NSE-Data | LTP_OR_MBP_UNVERIFIED_AND_INTRADAY_BARS; ACCESS_LICENSE_UNVERIFIED | 0 | no data-file schema inspected without permission; no evidence of genuine order lifecycle IDs |
| QuantDev-stack/TickBytes | MBP5_PLUS_LTP_AND_INTRADAY_BARS_DOCUMENTED; ACCESS_LICENSE_UNVERIFIED | 0 | 54 CSV sample paths; publisher 50-row claim not actual counted rows; actual sessions unknown; cash-equity scope unsupported |
| Upstox V3 | MBP5_OR_MBP30_NOT_MBO; AUTHENTICATED_ACCESS_AND_RETENTION_UNVERIFIED | 0 | target instrument D30 entitlement and retention unresolved; 30-level subscription limit50 under Plus |
| NSE EPR / Research Initiative 2.0 / Data Room | MBO_POSSIBLE_SUBJECT_TO_APPROVAL; ACADEMIC_APPROVAL_REQUIRED | 0 | existing enquiry awaiting response; eligibility, exact data and export/retention terms unconfirmed |
| IIMA Vikram Sarabhai Library | CM_ORDER_2019_2020_AND_TRADES_2022_LISTED; ACADEMIC_APPROVAL_REQUIRED | 0 | user institution unspecified; never request informal copies |
| xxparthparekhxx/indian-stock-market-minute-data | INTRADAY_OHLCV; ACCESS_LICENSE_UNVERIFIED | 0 | no order IDs/lifecycle; permissions and adjustment conventions unverified |
| hk7797/stock-market-india | INTRADAY_OHLCV_CANDIDATE; ACCESS_LICENSE_UNVERIFIED | 0 | actual files/schema/licence unavailable in bounded review |

The full matrix, including URLs, dates, authentication, origin, licence, Python/C++ compatibility and certification, is `source_registry.json` / `orderbook_source_matrix.csv`.

Locally captured metadata/documentation: 23 successful captures, 918,894 bytes; no external market file acquired. Git status was attempted before modifications and returned 'not a git repository'. A hash baseline substitutes for Git, not for licensing or authenticity.

Priority: supply source-bound provenance for June14/16, complete the official interval action/identity review, then pursue the faculty enquiry already sent. Metadata-only sources stay blocked pending rights review. No paid purchase, contact, credential request or collector activation occurred.

Version: recovery-v1, reviewed 22 October 2026. Evidence and machine-readable outputs: `outputs/nse_a3_5_data_recovery/v1/`. Existing research/capabilities are unchanged; no market-data model training, allocations, strategy evaluation or P&L was run. Local derived evidence is not approved for public raw-data redistribution.
