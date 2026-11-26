# A3.4 execution assessment

No new trading-cost backtests were run because Stage 0 failed.

The original fee model separates brokerage, delivery-style STT, exchange and
SEBI charges, buy-side stamp duty, GST, slippage, and impact. Its rates remain
labeled sensitivities because the full historical schedule was not verified.
Existing cost sensitivity exports remain untouched.

The forensic reconstruction reconciles signed trade notionals, holdings value,
cash-derived NAV, overnight/intraday returns, and fees. The A3.3 ledger contains
notionals and supplier opens, but no executed-share or explicit split/dividend
entitlement ledger. It therefore cannot establish quantity-level corporate-action
reconciliation. Source OHLC is already continuous across documented splits;
actual historical quote provenance must be established before that claim.

Missing held prices are another blocker: the old engine continues with zero
return assumptions. A corrected research engine must reject affected intervals
or specify causal stale marking, halt/no-trade rules, and subsequent price
reconciliation. No synthetic fixture is presented as historical fill evidence.

After correction, compare normal costs with elevated and severe slippage/impact
under the same candidate set, then report break-even costs. Cash yield remains
explicitly zero until a permitted, verified yield instrument is modeled.
