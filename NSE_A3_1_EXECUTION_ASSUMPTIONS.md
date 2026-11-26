# NSE A3.1 Execution Assumptions

## Scientific interpretation

Every strategy order and fill is counterfactual. Historical NSE events are
observations; they do not prove that an unobserved hypothetical order would
have received the modeled execution. A price touch alone is never a fill in the
primary conservative model.

## Quality gate

New strategy orders and fills are blocked when any configured condition is
present:

- non-regular market phase;
- ambiguous cross-stream ordering (current or previously contaminating the
  instrument session);
- missing/duplicate references, execution overrun, or otherwise damaged
  reference integrity;
- timestamp regression or invalid event quantity;
- empty bid or ask;
- crossed or locked top of book;
- visible depth below the configured threshold;
- a session not explicitly prequalified, when prequalification is enabled.

Cancellation processing remains possible during a bad interval so risk can be
reduced. A session-date change expires outstanding hypothetical orders.

## Execution models

### Conservative (primary)

- Initial queue ahead is 100% of visible same-side quantity at the order price,
  plus any configured fixed buffer.
- Only an observed historical trade can advance a passive queue.
- Trade direction must be inferable against the midpoint visible before that
  trade. A midpoint print with unknown direction does not fill.
- Equal-price observed flow first depletes estimated queue ahead. Only residual
  flow can partially fill the hypothetical order.
- Trade-through flow can fill at the observed trade price, subject to remaining
  observed quantity and limits.

This is conservative, not guaranteed pessimistic: cancellations ahead, hidden
liquidity, feed loss, undisclosed priority rules, and hypothetical market impact
remain unknown.

### Reference

- Uses 50% of displayed same-side quantity as queue ahead by default.
- Uses the same prior-mid quote rule and may use the tick rule/last identifiable
  sign when a print is at the midpoint.
- Still requires observed trade flow and caps total modeled fills from one
  historical event by that event's quantity.

This is a labeled research baseline, not an exchange-grade queue reconstruction.

### Optimistic upper bound

- Uses zero initial queue ahead by default.
- Allows otherwise direction-ambiguous observed prints to support an eligible
  fill at the hypothetical limit.
- Such fills are explicitly labeled `optimistic_touch_assumption`.

This model exists only for sensitivity analysis. It must not be presented as
the realistic or primary result.

## Aggressive orders

Marketable limits and market orders execute only against displayed top-of-book
quantity visible when their submission latency expires. They use taker fees and
configured adverse slippage (added for buys, subtracted for sells). Residual
market quantity expires; a residual marketable limit can rest. These fills are
labeled `displayed_liquidity_assumption`, because the historical feed cannot
show the response to the hypothetical order.

## Latency and races

Submission, cancellation, and replacement latencies are independent integer
microsecond parameters. Orders can fill while a cancel or replace is in flight.
A historical trade at the exact cancel/replace effective timestamp is processed
first. A replacement resets estimated queue priority. A replacement that fails
risk validation at effective time leaves the then-current order unchanged.

## Risk and accounting

- Possible long exposure is current position plus all outstanding buys.
- Possible short exposure is current position minus all outstanding sells.
- These are checked independently; opposite-side orders cannot net each other.
- Buy reservations include limit/estimated market notional and the greater
  non-negative maker/taker fee requirement.
- Every fill is checked again for cash and absolute-position limits.
- Maker/taker fees use signed integer ppm. Negative fees are rebates. The
  existing account implementation truncates each fill's fee toward zero.
- Marks use the reconstructed midpoint and are not executable prices.
- End-of-session orders expire. Positions may remain marked or be liquidated at
  the configured touch plus slippage. Touch liquidation is itself an assumption.

## Metrics

- Gross/net P&L and inventory P&L use the account's FIFO lots and current mark.
- Spread capture is the signed fill-to-mid difference times quantity at fill.
- Fill ratio is filled quantity divided by submitted quantity, including
  accepted replacement size increases.
- Cancellation ratio is completed cancels divided by requested cancels.
- Adverse selection is the signed fill mark-out after the configured observation
  horizon; negative is adverse.
- Execution latency is decision-to-fill time. Long resting time is intentionally
  included, so it is not a network-latency measurement.
- Queue uncertainty counts fills whose direction/queue or displayed-liquidity
  support depends on an inference.

## Known limitations

The sample has no authoritative combined order/trade sequence, hypothetical
orders have no genuine NSE queue ID, trade aggressor is not directly supplied,
and displayed depth does not reveal hidden liquidity or the counterfactual
market response. Results are therefore model-dependent research diagnostics.
