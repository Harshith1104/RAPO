# Gate B: BLOCKED — bonus verified; provider cash-history convention unqualified

The authoritative evidence confirms a **1:1 bonus**, not a new split assumption. Existing authenticated issuer PDF SHA256 `62674bb7d8f4b9f09eba645df14c6793f66114743fd8f48f73d1fca348b1fe94` states record date27August2025 and allotment28August2025 of7,677,039,761 new Re1shares, producing15,354,079,522 paid-up Re1shares. [Issuer disclosure](https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/about-us/stakeholders-information/disclosures/other-stock-exchange-disclosure/18/28aug2025-se-disclosure-allotment.pdf). The issuer references the19July decision and later intimations; record/allotment dates are not substituted for the ex-date.

Fresh official web verification of [NSE FAOP69840,25August2025](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf) independently confirms **ex/effective26August2025**, faceRe1, ratio1:1 and factor2 for derivatives. The already saved MSE circular and newly reconciled NSE action record agree. This new NSE check is recorded as official PDF web extraction, not a fictitious local PDF download/hash. Its derivatives tick-rounding/lot-adjustment instructions do not specify Upstox's cash-equity historical-candle rounding or quantity normalization.

At the independent2May2024 CM final-price anchor, ISIN is the same `INE040A01034`/EQ. The compared column is official `CLOSE`, not `LAST` or `PREVCLOSE`:

|Field|Official raw|Provider|Exact half of raw|Provider minus exact half|
|---|---:|---:|---:|---:|
|open|1522.0|761.0|761.0|0.0|
|high|1537.0|768.5|768.5|0.0|
|low|1520.35|760.2|760.175|0.025|
|close|1532.25|766.1|766.125|-0.025|

Official traded quantity **16,737,503** versus provider **33,475,006**, exactly twice. The ratio/direction is consistent with bonus-adjusted price/share units; that is a supported explanation of the approximate scale, **not** a certified whole-history transformation. Doubling provider close gives1532.20 rather than1532.25; doubling its low gives1520.40 rather than1520.35. A tick-rounding hypothesis can fit these points, but is many-to-one and does not recover the exact original cash prices. A known bonus factor alone does not establish the provider's effective boundary, all other adjustments, tie-breaking, close definition, or historical volume policy. Constant scaling would cancel in exact same-segment returns, but these values are not exact constant rescalings; rounding and event boundaries remain relevant.

The reviewed [Upstox V3 documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) describes OHLCV fields but does not provide the needed entire-history adjustment/rounding/volume-unit contract. No absence-of-policy claim beyond the reviewed evidence is made. Both raw/provider records, response hashes and all old conflict evidence are retained. No price multiplication, volume division, return filling, adjustment fit or unit splice was applied. HDFCBANK's earlier history therefore remains unqualified; its accepted16January–30October2026 scope and191returns remain valid and unchanged.
