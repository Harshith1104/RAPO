# B3.1 — Official identities and observed coverage

Version 1 · genuine open-session observation on 23 October 2026. Values below are captured evidence, **not current-price promises**.

The public [official Upstox NSE master](https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz) was retrieved successfully in one bounded request; [instrument specifications](https://upstox.com/developer/api-documentation/instruments/) identify the official source. Original gzip SHA-256:

`8333ad5c533726252fd0123eb49d2f4a354a8073b4100f15aba2598151587980`

Original bytes, content-addressed projection and retrieval time are preserved under [mapping](outputs/b3_1/v1/mapping/current.json); [acquisition receipt](outputs/b3_1/v1/master_acquisition.json). All 40 research symbols map uniquely to current NSE/NSE_EQ/EQ identities. No missing or ambiguous current instruments were found in this master.

## Instrument-by-instrument evidence

[Browser run 4 coverage](outputs/b3_1/v1/browser-v4/coverage.json) traces every displayed quote ID to read-only SQLite quote/evidence records, official key, ISIN, actual provider timestamp and connection generation. All 40 rendered prices match exact integer-paise storage; all 40 received snapshots and changing genuine provider prices, and were paper-eligible when individually inspected.

“Sent” means binary subscription intent, **not an invented provider acknowledgment**. “Snapshot” means actual accepted delivery (including the initial Protobuf tag). Changing-provider counts are observed per-symbol metrics at the visit, not browser refresh counts or a promise of continuous delivery. Explicit time-series browser change sampling was additionally performed for RELIANCE and ADANIPORTS; the table does not claim such sampling for every other stock.

| Symbol | Official key / current ISIN | Subscription | Provider snapshot | Changing provider updates | Browser INR | Paper eligible / blocker |
|---|---|---|---|---|---|---|
| ADANIPORTS | `NSE_EQ|INE742F01042` | Sent | Observed; initial tag | 2 price changes | ₹1,703.00 | Yes / none |
| APOLLOHOSP | `NSE_EQ|INE437A01024` | Sent | Observed; initial tag | 3 price changes | ₹7,706.50 | Yes / none |
| ASIANPAINT | `NSE_EQ|INE021A01026` | Sent | Observed; initial tag | 1 price changes | ₹2,275.00 | Yes / none |
| AXISBANK | `NSE_EQ|INE238A01034` | Sent | Observed; initial tag | 2 price changes | ₹1,213.60 | Yes / none |
| BAJAJ-AUTO | `NSE_EQ|INE917I01010` | Sent | Observed; initial tag | 1 price changes | ₹10,009.00 | Yes / none |
| BAJAJFINSV | `NSE_EQ|INE918I01026` | Sent | Observed; initial tag | 1 price changes | ₹1,652.70 | Yes / none |
| BAJFINANCE | `NSE_EQ|INE296A01032` | Sent | Observed; initial tag | 7 price changes | ₹919.00 | Yes / none |
| BHARTIARTL | `NSE_EQ|INE397D01024` | Sent | Observed; initial tag | 7 price changes | ₹1,880.10 | Yes / none |
| BRITANNIA | `NSE_EQ|INE216A01030` | Sent | Observed; initial tag | 2 price changes | ₹4,520.20 | Yes / none |
| CIPLA | `NSE_EQ|INE059A01026` | Sent | Observed; initial tag | 2 price changes | ₹1,327.10 | Yes / none |
| COALINDIA | `NSE_EQ|INE522F01014` | Sent | Observed; initial tag | 4 price changes | ₹396.20 | Yes / none |
| DIVISLAB | `NSE_EQ|INE361B01024` | Sent | Observed; initial tag | 6 price changes | ₹8,871.50 | Yes / none |
| DRREDDY | `NSE_EQ|INE089A01031` | Sent | Observed; initial tag | 4 price changes | ₹1,220.60 | Yes / none |
| EICHERMOT | `NSE_EQ|INE066A01021` | Sent | Observed; initial tag | 6 price changes | ₹7,003.50 | Yes / none |
| GRASIM | `NSE_EQ|INE047A01021` | Sent | Observed; initial tag | 7 price changes | ₹2,878.40 | Yes / none |
| HCLTECH | `NSE_EQ|INE860A01027` | Sent | Observed; initial tag | 5 price changes | ₹1,423.00 | Yes / none |
| HDFCBANK | `NSE_EQ|INE040A01034` | Sent | Observed; initial tag | 5 price changes | ₹691.10 | Yes / none |
| HINDALCO | `NSE_EQ|INE038A01020` | Sent | Observed; initial tag | 4 price changes | ₹867.00 | Yes / none |
| HINDUNILVR | `NSE_EQ|INE030A01027` | Sent | Observed; initial tag | 5 price changes | ₹1,801.80 | Yes / none |
| ICICIBANK | `NSE_EQ|INE090A01021` | Sent | Observed; initial tag | 20 price changes | ₹1,383.80 | Yes / none |
| INDUSINDBK | `NSE_EQ|INE095A01012` | Sent | Observed; initial tag | 4 price changes | ₹835.05 | Yes / none |
| INFY | `NSE_EQ|INE009A01021` | Sent | Observed; initial tag | 23 price changes | ₹1,159.00 | Yes / none |
| ITC | `NSE_EQ|INE154A01025` | Sent | Observed; initial tag | 6 price changes | ₹256.95 | Yes / none |
| JSWSTEEL | `NSE_EQ|INE019A01038` | Sent | Observed; initial tag | 8 price changes | ₹1,191.30 | Yes / none |
| KOTAKBANK | `NSE_EQ|INE237A01036` | Sent | Observed; initial tag | 5 price changes | ₹429.50 | Yes / none |
| LT | `NSE_EQ|INE018A01030` | Sent | Observed; initial tag | 14 price changes | ₹3,637.00 | Yes / none |
| MARUTI | `NSE_EQ|INE585B01010` | Sent | Observed; initial tag | 11 price changes | ₹11,224.00 | Yes / none |
| NESTLEIND | `NSE_EQ|INE239A01024` | Sent | Observed; initial tag | 7 price changes | ₹1,158.30 | Yes / none |
| NTPC | `NSE_EQ|INE733E01010` | Sent | Observed; initial tag | 2 price changes | ₹295.45 | Yes / none |
| ONGC | `NSE_EQ|INE213A01029` | Sent | Observed; initial tag | 6 price changes | ₹225.08 | Yes / none |
| POWERGRID | `NSE_EQ|INE752E01010` | Sent | Observed; initial tag | 5 price changes | ₹245.15 | Yes / none |
| RELIANCE | `NSE_EQ|INE002A01018` | Sent | Observed; initial tag | 25 price changes | ₹1,184.40 | Yes / none |
| SBIN | `NSE_EQ|INE062A01020` | Sent | Observed; initial tag | 27 price changes | ₹954.15 | Yes / none |
| SUNPHARMA | `NSE_EQ|INE044A01036` | Sent | Observed; initial tag | 8 price changes | ₹1,742.50 | Yes / none |
| TATASTEEL | `NSE_EQ|INE081A01020` | Sent | Observed; initial tag | 8 price changes | ₹167.04 | Yes / none |
| TCS | `NSE_EQ|INE467B01029` | Sent | Observed; initial tag | 24 price changes | ₹2,535.10 | Yes / none |
| TECHM | `NSE_EQ|INE669C01036` | Sent | Observed; initial tag | 7 price changes | ₹1,794.30 | Yes / none |
| TITAN | `NSE_EQ|INE280A01028` | Sent | Observed; initial tag | 21 price changes | ₹4,256.90 | Yes / none |
| ULTRACEMCO | `NSE_EQ|INE481G01011` | Sent | Observed; initial tag | 9 price changes | ₹10,961.00 | Yes / none |
| WIPRO | `NSE_EQ|INE075A01022` | Sent | Observed; initial tag | 7 price changes | ₹189.84 | Yes / none |

## Identity exceptions that are not silently resolved historically

Four current exact-ticker official identities differ from archived research ISINs:

| Symbol | Archived research ISIN | Current official ISIN |
|---|---|---|
| BAJFINANCE | INE296A01024 | INE296A01032 |
| DRREDDY | INE089A01023 | INE089A01031 |
| KOTAKBANK | INE237A01028 | INE237A01036 |
| NESTLEIND | INE239A01016 | INE239A01024 |

The UI and authorized paper account use the unique current official identity. Historical continuity/corporate-action interpretation remains **unverified**; archived datasets and identifiers are unchanged. Exact unchanged-ISIN renames are handled separately; company-name guesses never resolve an ambiguity.

## Scope

One shared upstream connection subscribed 40 unique keys throughout run 4's route audit; no navigation-driven upstream resubscription occurred. Later intentional backend restart independently tests restoration. The application cap is 40, not a claim about market-wide service capacity. Only the configured private local display and approximate virtual ledger were exercised; no public redistribution rights, historical executable certification, brokerage access or exchange fills are implied.

