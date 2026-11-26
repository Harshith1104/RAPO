# B4.9.1 — NSE circular verification

The root original `CMTR76941.pdf` is authentic against a separately downloaded official copy, not merely its filename/text. Original full path: `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/CMTR76941.pdf`. It was neither renamed nor moved.

- SHA-256: `ce94ee1c54d98eccdf3c30fa0673ae2b6a49ea4ed4a72fb83d826f4359f71d58`; size 161272 bytes.
- NSE/CMTR/76941, circular149/2026, National Stock Exchange of India Limited, Capital Market Segment; issued19October2026; actual special session8November2026 (Sunday).
- PDF1.7,two pages,unencrypted,no JavaScript; pdfinfo/text parsing passed. Both rendered pages were visually inspected. Embedded creation15:14:09IST19October is NOT download evidence. Filesystem birth/mtime24October18:11:03IST and ctime18:11:05IST are filesystem observations, not independent original-download proof.
- One normal HTTP attempt timed out; one ordinary headless Firefox download succeeded. Independent request began `2026-10-24T12:49:14.758069+00:00`, verified `2026-10-24T12:49:18.563265+00:00`; identical SHA-256. No user profile,credential or access-control bypass. Original download time remains unknown. Initial failed-attempt receipt remains preserved; final receipt explicitly supersedes it.

[Official circular](https://nsearchives.nseindia.com/content/circulars/CMTR76941.pdf); [NSE closing-auction specifications](https://www.nseindia.com/static/products-services/closing-auction-session). Bounded official-source review found no superseding notice; that is not proof none exists. Recheck at actual decision and endpoint. Older generic holiday-page “hours later” text is superseded for this documented session; the old B49 blocked report is not edited.

All times below are IST, as extracted from the circular (randomized endpoints are latest scheduled ends).

| Mechanism | Start | End |
| --- | --- | --- |
| Block deal | 13:50 | 14:05 |
| Preopen all orders | 14:05 | 14:10 |
| Preopen limit-only changes;random close last2min | 14:10 | 14:15 |
| Preopen matching/confirmation | 14:15 | 14:17 |
| Preopen buffer | 14:17 | 14:20 |
| CTS CAS securities | 14:20 | 15:15 |
| CAS reference/transition | 15:15 | 15:20 |
| CAS all orders | 15:20 | 15:25 |
| CAS limit-only changes;random close last2min | 15:25 | 15:30 |
| CAS matching/confirmation | 15:30 | 15:35 |
| CAS transition | 15:35 | 15:50 |
| Post close | 15:50 | 16:00 |
| CTS non-CAS securities | 14:20 | 15:30 |
| Special preopen IPO/relisted;random close last10min | 14:05 | 14:50 |
| Normal market for special-preopen stocks | 15:05 | 15:30 |
| Call auction illiquid;random close last1min | 14:25 | 15:10 |
| Trade modification | 14:20 | 16:15 |

In limit-only phases, market orders cannot be modified/cancelled. Preopen and CAS random closure is in the last two minutes; IPO/relisted special preopen in the last ten minutes; illiquid call auction in the last minute. Trades produce settlement obligations; do not relabel trade sessions with settlement dates. CAS uses exchange equilibrium-price formation, not a locally invented15:30last trade. The official CAS explainer describes reference VWAP and equilibrium selection; the circular governs this special-day schedule. No candle was manufactured.

The presently knowable November8 timing blocker is resolved. Real final source prices and current security-specific applicability remain future checks. Receipts: `nse_circular_evidence_receipt.json`, `independent_browser_verification.json`, `local_circular_text.txt`, rendered pages and preserved independent PDF.
