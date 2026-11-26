# NSE Academic Data Request — Submission Draft

Prepared: 20 October 2026  
Status: **draft only—not submitted**

This document maps directly to NSE's current one-page [Data Seeking Request Form](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20Seeking%20Request%20Form-20250319.pdf). The applicant and faculty supervisor must verify, complete and sign it. NSE directs academic/noncommercial requests to `nseri@nse.co.in`; no message has been sent.

## Form fields

| NSE form field | Proposed entry |
|---|---|
| Name | `[STUDENT / PRINCIPAL INVESTIGATOR NAME]` |
| Institution | `[ACCREDITED UNIVERSITY / DEPARTMENT]` |
| Country | India |
| Mobile number | `[NUMBER]` |
| Email ID | `[INSTITUTIONAL EMAIL]` |
| Title | **Order-event integrity, liquidity dynamics, and conservative execution modelling in the NSE Capital Market** |
| Type of data sought | Tick **Historical tick-by-tick data** and specify **Capital Market historical orders and trades, without client or broker information** |
| Period | **02/01/2025 to 05/02/2025**, comprising all 25 regular CM trading sessions in the interval; accept NSE-confirmed session dates if the official calendar differs |
| Signature/date | `[APPLICANT SIGNATURE]`, `[DATE]` |

## Objective of the study

This noncommercial academic study will evaluate the internal consistency and
reconstructability of an electronic limit order book for five liquid NSE cash
equities. It will measure order-flow composition, liquidity and resiliency,
spread/depth dynamics, cancellations and execution conditions while explicitly
separating observed exchange events from counterfactual execution assumptions.
The work is intended to improve reproducibility and data-quality standards for
Indian-market microstructure research; it will not be used for live trading,
client service, data resale or redistribution.

## Exact data requested

Capital Market historical **order and trade event files** for the EQ series of:

- RELIANCE
- HDFCBANK
- ICICIBANK
- INFY
- TCS

Requested scope: every exchange-provided event for those instruments during the
25 regular sessions from 2 January through 5 February 2025, including order
entry/addition, modification, cancellation and execution/trade records. If the
product is supplied only as complete segment-wide daily files, the institution
can receive those files under NSE's approved controls and restrict analysis to
the named instruments; NSE should specify whether symbol-level delivery is
available.

Please include, if available within the permitted product:

- order and trade files for every requested session and all split stream parts;
- official trigger/control files with byte sizes and checksums;
- the applicable record-layout/specification version;
- symbol/series/ISIN and effective-dated security master;
- tick size, lot size, trading-status and market-phase reference data;
- session calendar and special-session/auction metadata; and
- any permitted reference totals or snapshots useful for reconciliation.

Client, PAN, unique client code and member/broker identities are neither sought
nor needed. The request is intentionally for the non-identifying historical
orders/trades category described by NSE's research data list.

## Data justification

Trades alone reveal executed transactions but not the liquidity that was posted,
repriced or withdrawn before execution. Order additions are required to rebuild
price levels and visible depth; modifications are required to preserve the
correct price/quantity history and priority transitions; cancellations are
required to distinguish withdrawn liquidity from executions; and trades are
required to reconcile depletion against referenced buy and sell orders. Omitting
any one event class produces biased cancellation rates, false depth, broken order
references and an unverifiable queue state.

Complete sessions—not isolated intervals—are needed to test opening state,
event ordering, order lifecycle closure, trade/order reconciliation, missing
references, locked/crossed states and end-of-session residuals. Twenty-five
sessions provide limited day-to-day variation while minimizing data volume and
institutional handling burden. Five liquid securities provide sector variation
without requesting the full market for the research analysis.

## Intended handling and outputs

- Data will be stored in institution-approved access-controlled storage or used
  only inside the NSE Data Room if export is prohibited.
- Raw files, credentials and record-level extracts will not enter public source
  control or be shared outside authorized researchers.
- Publications will contain only permitted aggregate statistics and methodology,
  subject to the agreement, disclosure review and confidentiality terms.
- Access will end and copies will be deleted/returned as NSE directs.
- The applicant is willing to execute the applicable agreement, undertaking,
  confidentiality declaration and conflict-of-interest confirmation.

## Attachments to prepare

1. Signed NSE Data Seeking Request Form.
2. [NSE_RESEARCH_PROPOSAL.md](NSE_RESEARCH_PROPOSAL.md), converted to PDF.
3. Institutional bona fide certificate for every author.
4. Academic credentials and current CV of every author.
5. Faculty supervisor endorsement and institutional data custodian/contact.
6. Fresh/original-research undertaking if applying under NSE-RI 2.0.
7. Conflict-of-interest declaration and proposed security/retention plan.

The applicant should ask NSE to confirm the correct route (direct research
request, NSE-RI/NSE Data Room, or educational subscription), fees or waiver,
permitted users, location of processing, export limits, retention/deletion,
publication review, and whether derived book states may be retained.
