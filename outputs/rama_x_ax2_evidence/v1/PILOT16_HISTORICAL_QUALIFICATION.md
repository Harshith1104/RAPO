# Updated fixed 16-stock qualification

| Symbol | Recovered gap content | Still missing payloads | Observed ISIN transitions | Retrospective action records | Qualified rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| INFY | 6 | 2 | 0 | 17 | 0 |
| HDFCBANK | 6 | 2 | 1 | 8 | 0 |
| ASIANPAINT | 0 | 8 | 0 | 15 | 0 |
| BAJAJ-AUTO | 0 | 8 | 0 | 7 | 0 |
| BRITANNIA | 0 | 8 | 1 | 15 | 0 |
| CIPLA | 0 | 8 | 0 | 8 | 0 |
| DIVISLAB | 0 | 8 | 0 | 8 | 0 |
| EICHERMOT | 0 | 8 | 1 | 8 | 0 |
| GRASIM | 0 | 8 | 0 | 8 | 0 |
| HINDALCO | 0 | 8 | 0 | 7 | 0 |
| ICICIBANK | 6 | 2 | 0 | 6 | 0 |
| INDUSINDBK | 0 | 8 | 0 | 6 | 0 |
| JSWSTEEL | 0 | 8 | 1 | 8 | 0 |
| LT | 0 | 8 | 0 | 13 | 0 |
| MARUTI | 0 | 8 | 0 | 7 | 0 |
| TATASTEEL | 0 | 8 | 1 | 9 | 0 |

Each stock has 1,733 scheduled positions and 1,725 original raw records. The exact
27,728 symbol/date qualification records are in per_stock_per_date_qualification.csv;
all 128 gap requests are in pilot_gap_qualification_128.csv. The 110 remaining
payload positions are separately enumerated. No stock or period was chosen after
viewing outcomes. These are fixed surviving names, not a delisting-complete or
historically investible full-NSE universe.

Six HDFCBANK records were overlooked by the earlier narrow recovery manifest:
outputs/b4/v1/acquisition.json authenticates its successful daily response. All
six actual OHLCV values, source hashes and 2026 observation times are exported
without editing the old AX2 panel. Together with INFY/ICICIBANK, that gives 18
unique gap contents, 6 per stock on the six dates from 2019 onward. All available
versions agree. The old sealed 12/116 result is retained as its narrower search
result; this additive manifest now establishes 18/110.

The original 27,600 raw rows remain untouched. Four existing local NSE-format
archives corroborate 64/64 sampled pilot OHLC/volume/ISIN rows, without assigning
historical availability from today's bytes. The 150 retrospective action records
and five source-observed ISIN transitions are explicitly scope-unqualified in
separate registers. They can support conservative retrospective exclusion, not
future-known predictor facts or complete action absence.

Every row retains explicit missing version/availability, effective identity,
price/share-volume unit continuity, complete action scope and completion-availability
reasons. Additional row reasons distinguish insufficient 190-close warmup, missing
21-slot volume content, observed transitions, known action dates, missing outcome
content and endpoints outside the panel. Content-window diagnostics do not imply
that all 190 returns must be nonmissing: the frozen baseline retains its 126-valid
history rule. No qualification rule was tightened or loosened to claim execution.
