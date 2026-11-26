# Research Proposal

## Order-Event Integrity, Liquidity Dynamics, and Conservative Execution Modelling in the NSE Capital Market

**Applicant:** `[NAME, PROGRAMME, DEPARTMENT]`  
**Faculty supervisor:** `[NAME, TITLE, DEPARTMENT]`  
**Institution:** `[ACCREDITED INSTITUTION]`  
**Project type:** Short-term, noncommercial academic research  
**Proposed duration:** Five months after data access  
**Data window:** 25 CM trading sessions, 2 January–5 February 2025  
**Instruments:** RELIANCE, HDFCBANK, ICICIBANK, INFY and TCS, EQ series

## 1. Motivation and objectives

Empirical market-microstructure conclusions depend on the integrity of the event
stream from which the order book is reconstructed. A trade-only history cannot
measure displayed liquidity supply, cancellation, repricing, queue evolution or
book resiliency. This project asks whether a conservative, audit-preserving
reconstruction of the NSE Capital Market limit order book can support reliable
descriptive analysis and tightly bounded counterfactual execution evaluation.

The objectives are to:

1. reconstruct price-level and order-level book state from complete order and
   trade lifecycles without inventing missing events;
2. quantify data integrity through order/trade reconciliation, reference errors,
   timestamp/order anomalies, locked/crossed states and session completeness;
3. describe spreads, visible depth, imbalance, order-flow composition,
   cancellation activity, trade intensity and post-event resiliency across five
   liquid equities and 25 sessions; and
4. determine when the data can, and cannot, support conservative hypothetical
   execution modelling under explicit quality gates.

This phase will not train predictive strategies, tune an HMM, report trading
profitability or support live/real-money trading.

## 2. Research context and gap

Limit-order-book studies distinguish liquidity provision (adds), repricing
(modifications), withdrawal (cancellations) and consumption (executions). These
events have different economic meanings and jointly determine the observable
book. Studies based only on candles or prints cannot recover historical queue
state, while studies that silently repair broken references risk manufacturing
liquidity and overstating execution quality.

NSE identifies market microstructure and high-frequency/algorithmic trading as
eligible research areas. Its Data Room was created to enable controlled research
on granular market data. The proposed contribution is a reproducible validation
framework for Indian order-event research: every anomaly remains visible, every
session receives a transparent qualification decision, and historical facts are
kept separate from counterfactual fills.

## 3. Data requirement and necessity

The minimum adequate input is complete, timestamped CM order-and-trade data for
all requested sessions. Required event content includes order additions,
modifications and cancellations plus trades referencing the participating buy
and sell orders. Applicable masters, tick/lot rules, session status, file-part
inventory, checksums and schema documentation are requested where available.

Each class is necessary:

- **Adds** establish displayed supply/demand, price levels and initial remaining
  quantity.
- **Modifications** prevent stale price/quantity and false priority assumptions.
- **Cancellations** distinguish intentional withdrawal from execution and are
  essential for order-flow and resiliency measures.
- **Trades** reconcile book depletion, price and quantity against both order
  references.

The selected interval is more than six months before the request date, consistent
with NSE's current definition of historical tick data for the research-data
basket. The scope deliberately excludes client and broker identifiers.

## 4. Methodology

### 4.1 Controlled ingestion

Files will be imported into the existing C++20 research pipeline without
altering source bytes. The process will inventory every expected order/trade
stream, verify official checksums and sizes when supplied, compute SHA-256,
record schema/version and provenance, detect duplicate/missing parts, and
quarantine incomplete or malformed sessions non-destructively.

### 4.2 Deterministic reconstruction

Order and trade streams will be parsed using the effective NSE layout and merged
deterministically by exchange timestamp. Exact-time cross-stream ambiguity will
be flagged because independent files may lack a common exchange sequence. A
passive historical book will apply additions, modifications, cancellations and
executions; it will never synthesize missing orders or rematch observed trades.

### 4.3 Integrity and descriptive analysis

For each instrument-session the study will report parse failures, timestamp
regressions, duplicates, missing modification/cancellation/trade references,
side or instrument mismatches, quantity overruns, tick/lot violations, market
phase, locks/crosses, open/close coverage and residual live orders. Aggregate
trades and executed quantities will be reconciled to source records.

Only sessions meeting the predeclared acceptance criteria will contribute to
descriptive spread, depth, imbalance, cancellation and resiliency summaries.
Rejected data will remain catalogued but excluded.

### 4.4 Execution eligibility

Historical events remain immutable observations. Any later hypothetical passive
execution analysis will require a qualified session and will be blocked during
ambiguous ordering, reference damage, non-regular phases, empty/locked/crossed
books or insufficient depth. A price touch alone will not imply a fill. No such
strategy or profitability analysis is part of the requested acquisition phase.

## 5. Expected contribution and policy relevance

The project will provide transparent evidence about which data-integrity checks
are necessary before NSE order-event data can support research. It will describe
liquidity supply, withdrawal and recovery without exposing participant identity.
The methodology may help researchers distinguish exchange behavior from parser,
ordering or completeness artifacts and improve reproducibility in empirical
market-design and execution-quality studies.

## 6. Deliverables and schedule

| Month | Deliverable |
|---|---|
| 1 | Secure import, manifest, checksum and schema verification |
| 2 | Session reconstruction and source reconciliation |
| 3 | Per-session quality classification and anomaly investigation |
| 4 | Aggregate descriptive microstructure analysis and robustness checks |
| 5 | Academic report, limitations, reproducibility documentation and permitted aggregate outputs |

## 7. Data governance

Access will be restricted to NSE-approved researchers and systems. Raw and
record-level data will not be published, redistributed, used commercially or
included in a public website. The team will follow the controlling NSE agreement
for access location, encryption, retention, derived-output review and deletion.
All authors will sign required confidentiality and conflict declarations. If the
Data Room prohibits export, computation and review will remain within it and only
approved aggregates will leave.

## 8. Requested access decision

The preferred route is time-bound NSE Data Room access or a narrowly scoped
academic provision for the stated 25 sessions and five symbols. If symbol-level
delivery is unavailable, the applicant asks NSE to identify the minimum licensed
CM product and exact institutional price/waiver terms. Approval is sought only
for noncommercial academic research, not ownership or redistribution rights.
