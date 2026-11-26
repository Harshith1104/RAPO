# Phase A3.3 cost and risk report

## Cost convention

The base case is explicitly an illustrative current-like sensitivity, not a
universal 2017-2025 historical tax schedule:

| Component | Buy | Sell | Treatment |
|---|---:|---:|---|
| Brokerage | 0 bps | 0 bps | zero-broker sensitivity |
| STT | 10 bps | 10 bps | delivery-style assumption |
| NSE transaction charge | 0.297 bps | 0.297 bps | point-in-time rate |
| SEBI charge | 0.01 bps | 0.01 bps | turnover rate |
| Stamp duty | 1.5 bps | 0 | buy only |
| GST | 18% | 18% | applied only to brokerage/exchange/SEBI components |
| Slippage | 5 bps | 5 bps | research sensitivity |

NSE's September 2024 circular states a cash-market charge of INR 2.97 per lakh
from 2024-10-01. NSE's investor levy page reports SEBI fees of INR 10 per crore,
0.015% delivery stamp duty on the buyer, and 0.100% delivery STT on the seller.
The model deliberately remains conservative at 0.100% STT on both sides.

Sources:

- https://nsearchives.nseindia.com/content/circulars/FA64232.pdf
- https://www.nseindia.com/static/invest/first-time-investor-sebi-turnover-fees-stt-other-levies

Because a complete effective-dated 2017-2025 schedule and broker contract were
not verified, these rates are not described as realized historical costs.

## Cost sensitivity

| Strategy | Zero-cost annual | Base annual | High-impact annual |
|---|---:|---:|---:|
| Equal weight | 12.49% | 12.31% | 12.09% |
| Momentum | 5.18% | 4.33% | 3.30% |
| Multi-factor | 10.50% | 9.43% | 8.12% |
| Momentum + HMM | 2.65% | 1.77% | 0.70% |
| Multi-factor + HMM | 8.97% | 7.92% | 6.62% |

The high-impact case uses 15 bps slippage plus 10 bps impact per side, while
retaining statutory-like components.

## Execution and risk controls

All 7,050 final-ledger trades executed after their decision date. Maximum
observed participation was 0.0701% of trailing ADV, below the 1% cap. Target
weights were nonnegative, summed to at most 1, and never exceeded 10% (within
floating-point tolerance). Funding scale events were logged rather than
overdrawing cash. Total ledger costs exactly reconcile to strategy summaries.

Daily bars cannot prove fill availability at the reported open, model queueing,
or estimate security-specific impact. Realized weights can drift between
monthly rebalances. Sector caps were omitted because trusted point-in-time
sector metadata was not available. No universal ex-ante volatility cap was
imposed on the simple baselines; the active risk controls are concentration,
cash/no leverage, liquidity, turnover, MVO risk aversion, and regime exposure.
