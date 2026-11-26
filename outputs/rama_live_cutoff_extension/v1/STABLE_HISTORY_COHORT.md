# Complete required15-stock daily histories

The required cohort was fixed before acquisition as the first15 names in the existing B48 fixed16 evidence-only order. No stock was substituted after receiving data or inspecting scores/outcomes. The original ICICIBANK pilot is reused;14 other stocks were acquired through42 explicit bounded authenticated read-only GETs (two daily-history observations and one action request each). The existing secure loader was used; no credential values or arbitrary upstream error bodies were logged.

New received candles: **5,460 observations**. Reused ICICIBANK candles: **390 observations**. Total cohort evidence: **5,850 observations /2,925 distinct stock-sessions**,195 sessions per stock in each response. Actual current input window contains190 closes per name. No LTPC websocket or quote stream was collected. Provider permissions and the old active mapping pointer are unchanged.

| Stock | Sessions in each source response | Gap seconds | Current window closes | Valid masked returns | Result |
|---|---:|---:|---:|---:|---|
|INFY|195|2.274729|190|187|PASS|
|HDFCBANK|195|2.283010|190|187|PASS|
|ASIANPAINT|195|2.283494|190|187|PASS|
|BAJAJ-AUTO|195|2.276983|190|185|PASS|
|BRITANNIA|195|2.289013|190|187|PASS|
|CIPLA|195|2.256884|190|187|PASS|
|DIVISLAB|195|2.337722|190|187|PASS|
|EICHERMOT|195|2.274876|190|187|PASS|
|GRASIM|195|2.415723|190|187|PASS|
|HINDALCO|195|2.281142|190|187|PASS|
|ICICIBANK|195|2.277562|190|187|PASS|
|INDUSINDBK|195|2.235955|190|187|PASS|
|JSWSTEEL|195|2.264070|190|187|PASS|
|LT|195|2.253641|190|187|PASS|
|MARUTI|195|2.262777|190|187|PASS|

Full normalized OHLCV content, dates and keys agree between each pair. Observations are separated by at least two seconds and occur after30October close plus30minutes. This is the existing conservative stable-observation policy, not an exchange-finality guarantee or independent source diversity. The two observations originate from the same authenticated provider. Separately, independent official cutoff OHLCV agrees for all15.

Chronology is compared against the admitted repaired calendar, including its earlier special-session corrections. Every requested16January–30October session is present, without duplicate/future dates. The190-close model window is23January–30October; returns never bridge missing or action-rejected intervals. At least126 valid returns in189 slots and all15 finite frozen features are required. The current admitted counts are185–187; this is not a loosened consecutive-history rule. Source observation timestamps and the subsequent scope review precede the actual inference timestamp. No old prediction timestamp was reused.
