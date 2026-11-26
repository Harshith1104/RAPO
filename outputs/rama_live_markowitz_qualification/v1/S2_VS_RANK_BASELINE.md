# Only the saved Rank shadow target is currently admissible

The previously admitted S1 comparator assigns **9% each** to ASIANPAINT, BRITANNIA, HDFCBANK, INDUSINDBK, MARUTI, CIPLA, HINDALCO, ICICIBANK, BAJAJ-AUTO, GRASIM, **10% cash**, and zero to EICHERMOT, LT, JSWSTEEL, INFY and DIVISLAB. These are shadow target weights, not actual portfolio holdings or executed positions. They retain the original30October cutoff and2November decision scope.

S2 has no admissible allocation. Consequently S2-minus-S1 weights, L1 distance, one-way reallocation, concentration, estimated return, common-matrix estimated risk and illustrative10/25/50bp cost amounts remain **null / NOT_ESTIMABLE**. No BUY/SELL preview is emitted. Missing values must not be interpreted as zero allocation differences or costs. The baseline is not an optimizer fallback.

Archived primary S2 constraints are long-only, fixed90% equity/10%cash,10%stock cap, gamma10, L2 penalty0.02, target-distance penalty0.0001, and maximum target distance0.9 from its independent all-cash research snapshot. The L2 reference is covariance-derived minimum variance. The operational portfolio-preview guard separately remains **0.2** maximum target distance and stock HHI<=0.09. A90% deployment from an all-cash account would breach that operational distance guard. This audit does not replace either constraint or invent staged rebalancing.

The API reports a separate read-only authorized-account snapshot where available; it assumes neither initialization nor source-qualified current valuation. Account holdings, live quotes, account epoch/revision, executable preview prerequisites and explicit supervised execution permission would be needed in a later paper-execution workflow. No such prerequisite was requested or mutated here.
