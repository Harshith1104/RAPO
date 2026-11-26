# Future Python / Service Interoperability

Phase A1 exposes C++ data contracts rather than binding Python into the matching
hot path. A future adapter can map Python/FastAPI messages to:

```text
OrderRequest:
  order_id, instrument_id, participant_id, side, type,
  integer_price, integer_quantity, simulated_timestamp

OperationResult:
  accepted, status, reason, order snapshot, zero-or-more trades

BookSnapshot:
  instrument_id, sequence, timestamp, best bid/ask, depth levels
```

Recommended boundary: newline-delimited JSON for control/demo workloads or a
versioned binary protocol for high-volume replay. CSV remains suitable for
offline logs. `IMarketEventAdapter` is the reserved feed boundary. Pybind11,
Parquet, sockets, and FastAPI integration are intentionally deferred.

