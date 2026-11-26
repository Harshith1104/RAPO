# Capability-specific execution readiness

Audit date: 21 October 2026 (Asia/Calcutta). NSE is acknowledged as the origin of its policy, circular and archive content. Local supplier data retain their original non-commercial research licence. No historical quotes recovered by inference.

EXECUTION GATE: BLOCKED for the entire requested pilot period. 40-stock expansion: NOT STARTED because the pilot failed. The five pilot names are a subset of the existing 40-stock universe; expansion would mean the remaining 35, not 40 additional stocks.

| symbol | sessions | official_price_verified | rejected |
| --- | --- | --- | --- |
| RELIANCE | 1731 | 0 | 2 |
| HDFCBANK | 1731 | 0 | 2 |
| ICICIBANK | 1731 | 0 | 2 |
| INFY | 1731 | 0 | 2 |
| TCS | 1731 | 0 | 2 |

Certification status definitions:

- VERIFIED_EXECUTABLE_PRICE: exact original official cash OHLC row with original bytes, session, series, ISIN and hash revalidated; does not prove any strategy could fill at an OHLC summary price. None achieved.
- VERIFIED_ANALYTICAL_RETURN: independent adjustment/quote-chain validation; none achieved.
- PARTIALLY_VERIFIED: vendor positive valid OHLC and internal adjusted-return arithmetic only; not admissible through strict execution/analytical loaders.
- UNVERIFIED: valid vendor quote but return chain incomplete/unsupported; no capability granted.
- REJECTED: missing/invalid quote; neither filling nor zero-return substitution.

CertifiedStore accepts a capability name, NOT a verified flag. It reparses original official bytes and checks ordinary official URL, receipt hash, session, unique EQ symbol row, OHLC and integer volume on every execution read. Edited manifest display booleans cannot grant capability. Strict analytical_return and total_return reads reject because their independent evidence chains are not present. The internal-only export is explicitly a weaker research diagnostic, not a backtest input. This is accidental-flag/tampering detection, not cryptographic authenticity against a malicious actor able to replace the whole local evidence/receipt store; no signed exchange feed was recovered.

Even a recovered isolated official bar would not authorize executions: instrument identity, session eligibility, complete action chain, availability, trade/volume units, suspensions, fees and fill-model assumptions remain separate gates. Daily open/high/low/close does not reconstruct an executable intraday path or guarantee liquidity. No existing simulator bypass flag was set.

Disk free before: 325,657,702,400 bytes; download cap 24,000,000 bytes. Five existing normalized inputs reused without duplicate copies; no successful official quote download. Hash inventory also includes all existing source data and previous research.

To unblock: obtain lawful original cash bhavcopies plus symbol/series/ISIN masters and complete action/announcement/payment/vintage evidence for the selected period; retain original files, URLs, rights, retrieval clocks and hashes; compare all OHLC and volume, reconcile action units and mark availability, recertify every required session, then consider a separately authorized expansion. Official history can be supplied by the user if ordinary access fails; this phase requests no credentials, email, purchase or subscription. Exact archive failures and skipped dates are in official_fetch_receipt.json.
