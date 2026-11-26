# B3 Upstox connectivity — v1, 2026-10-23

**Genuine authentication, V3 socket, five-equity snapshots, intraday price changes and Firefox rendering verified.** This is not a mock-only result. Full phase acceptance remains conditional on the preservation discrepancy described in `B3_FINAL_GATE_DECISION.md`.

## Bounded first gate

The private token was present. An authenticated GET to `/v2/market/status/NSE` returned HTTP 200. GET `/v3/feed/market-data-feed/authorize` returned HTTP 200 and a validated `wss` endpoint. The socket connected and disconnected cleanly without subscribing to the forty-stock universe. No retries or trading APIs were used in this probe. A subsequent preparation probe at 06:05:54 UTC reported `NORMAL_OPEN` and resolved five instruments.

No credential, bearer header or signed socket URL is recorded here. The signed endpoint is single-use; each reconnection requests a new endpoint.

## Real observations

RELIANCE, HDFCBANK, ICICIBANK, INFY and TCS were received and decoded from the authenticated provider feed, with NSE equity instrument identities, LTP, previous close, provider event time, last-trade time and backend receipt time. Genuine changing prices were observed during the open session. Browser evidence and order timestamps are in [acceptance.json](outputs/b3/v1/browser-v5/acceptance.json).

| Evidence | Result |
| --- | --- |
| Read-only authentication | Real PASS |
| Authorized V3 socket | Real PASS |
| Official instrument mapping | Five pilot equities PASS |
| Official Protobuf decoding and snapshots | Real PASS |
| Intraday price changes | Real provider and Firefox PASS |
| BUY five / SELL two | Actual browser, virtual account PASS |
| Reauthorization after backend restart | Real PASS |
| Real closed/holiday/auction session behavior | Not observed; synthetic protocol tests only |

## Official sources checked

- [Analytics Token](https://upstox.com/developer/api-documentation/analytics-token/): read-only token; supported market-data APIs. No real trading operation is enabled.
- [Feed V3](https://upstox.com/developer/api-documentation/v3/get-market-data-feed/): binary subscription, Protobuf, initial market status/snapshot and LTPC mode. Pilot is five subscriptions and one upstream socket, below the documented normal limits.
- [V3 authorization](https://upstox.com/developer/api-documentation/get-market-data-feed-authorize-v3/): one-use endpoint and WebSocket heartbeat behavior.
- [Instrument master](https://upstox.com/developer/api-documentation/instruments/) and [instrument search](https://upstox.com/developer/api-documentation/instrument-search/): official identity sources; the actual acquisition used the NSE JSON master, not guessed keys.
- [Exchange status](https://upstox.com/developer/api-documentation/get-market-status/): authenticated current status, including CAS metadata.

These sources do not establish unrestricted redistribution or historical archive rights. Display is localhost-only; optional audit recording requires explicit permission confirmation.
