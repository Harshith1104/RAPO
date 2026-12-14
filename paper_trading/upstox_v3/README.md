# Official Upstox V3 schema

Fetched 2026-12-14 from https://assets.upstox.com/feed/market-data-feed/v3/MarketDataFeed.proto

SHA-256: `f6c32e37320edb95ed1fe1f67ebeeb6f6a96d4edf5cabe9dd1cecb6a4f0e1e53`.

`MarketDataFeed_pb2.py` is generated, not handwritten. Reproduce with system
`protoc` 36.1 and protobuf runtime 7.36.2:

```
protoc -I paper_trading/upstox_v3 --python_out=paper_trading/upstox_v3 paper_trading/upstox_v3/MarketDataFeed.proto
```

Full/depth, indicative auction, and expiring-index fields are generated from
the official schema. RAPO subscribes to the documented `full` mode for its
selected NSE EQ, open paper holdings, and NIFTY 50. It uses equity `vtt` as a
cumulative daily volume counter and derives per-candle volume deltas; index
feeds do not report volume. B3's separate pilot remains LTPC-only.
