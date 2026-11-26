# Official Upstox V3 schema

Fetched 2026-10-23 from https://assets.upstox.com/feed/market-data-feed/v3/MarketDataFeed.proto

SHA-256: `3e1c939dce2c83a3fef91405c5ca268dfa089aae973319f56685f12a5afcf612`.

`MarketDataFeed_pb2.py` is generated, not handwritten. Reproduce with system
`protoc` 36.1 and protobuf runtime 7.36.2:

```
protoc -I paper_trading/upstox_v3 --python_out=paper_trading/upstox_v3 paper_trading/upstox_v3/MarketDataFeed.proto
```

Full/depth and indicative auction fields remain available for decoding; B3
subscribes only to LTPC, five explicitly mapped NSE cash equities.
