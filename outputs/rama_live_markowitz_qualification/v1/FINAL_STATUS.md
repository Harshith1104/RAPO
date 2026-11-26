# SHADOW_ONLY — Rank admitted; current S2 and S3 BLOCKED

- Current S2 actually computed: **NO**. No current means, covariance or optimizer weights; no `CURRENT_S2_PORTFOLIO.csv`.
- Return calibration qualified: **NO for current use**. A frozen replayable candidate exists; source/label and risk-pool compatibility remain unestablished. No inference-time future labels or retraining are required merely to apply it.
- Covariance qualified: **NO**.191 valid returns for14 stocks and189 for BAJAJ-AUTO versus600 each;168 synchronous rows;0risk-eligible stocks.
- Admissible weights: the **existing Rank Top-10 shadow target only**,9%each and10%cash, for the30October cutoff/2November session. They are not current account holdings or approved orders.
- Current S3 qualified/computed: **NO**. Missing S2 inputs plus compatible30-stock regime observations and causal filtering continuity. Independent HMM benefit NOT_ESTABLISHED.
- Real Upstox data consumed: **YES, saved observations reused** (5,850 candle observations /2,925 distinct stock-sessions). New requests0; current quotes0; credentials read0; new Rank inference0.
- Orders: **0virtual,0brokerage**. No fitting, scheduling, automated rebalance or genuine recording.
- Validation: **156Python,100frontend,20browser checks passed**,0failed; TypeScript/build passed.6,824protected files and130runtime files preserved; ledger47events/unchanged head/0predictions/0outcomes, recorderOFF, candidate9inactive.

The actual QuantLab Live Strategies UI/API now exposes these separate gates, all15 saved scores, the admitted Rank target and honest null S2/S3 comparisons. See `VIEW_LIVE_STRATEGIES.md` to launch it. No risk reduction, alpha, realized performance or execution is claimed. `NEXT_UNBLOCKING_ACTIONS.md` specifies the exact history, calibration and supervised virtual-execution prerequisites.
