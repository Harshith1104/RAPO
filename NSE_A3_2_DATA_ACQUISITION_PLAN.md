# NSE A3.2 Data Acquisition Feasibility Plan

Verified: 2026-10-20. No purchase, subscription, restricted-feed access, or
vendor contact was performed.

## Verified official position

The [NSE historical-data subscription page](https://www.nseindia.com/static/market-data/eod-historical-data-subscription)
states that historical Order & Trade data is available for CM, F&O, CD, and COM;
CM contains order-level, trade-level, and index information. It directs enquiries
to `marketdata@nse.co.in` and currently links specification v1.19 and the free CM
sample. The page was updated 2 September 2026.

The April 2026 [domestic tariff](https://nsearchives.nseindia.com/web/mediaattachment/2026-04/Download_Pricing_file_-_Domestic_clients_20260424122229.pdf)
lists, excluding tax:

- Educational CM historical Order and Trade Data: ₹6,25,000 per annum.
- Educational CM EOD Order and Trade Data: ₹6,25,000 per annum.
- Educational CM Historical Trade Data: ₹22,000 per annum.
- Standard single-site CM Historical Order and Trade Data: ₹12,50,000 per annum.
- Standard single-site CM Historical Trade Data: ₹1,10,000 per annum.
- Standard CM EOD data: ₹1,00,000 per annum/site/medium.

The tariff says product and licensing details must be confirmed with NSE Data
Sales and notes that taxes are additional. This project has no authority to buy
any product.

The [NSE Data Sharing & Usage Policy](https://www.nseindia.com/static/market-data/nse-data-policy)
requires a relevant agreement governing intended use, handling, dissemination,
and redistribution. Research requests are routed through the Economic Policy
Research Department, and researchers must sign confidentiality documentation.
The policy permits the Board to consider waivers or reduced fees but does not
establish that any applicant will receive one.

The [NSE research initiatives page](https://www.nseindia.com/static/research/research-initiatives)
provides two non-commercial routes subject to review: a data-seeking request to
`nseri@nse.co.in`, and proposal-based, time-bound access to the cloud NSE Data
Room through EPR. The site explicitly says Data Room access depends on proposal
approval; it is not a generally available free download. The current contact
listed for details is `dl-epr-all@nse.co.in`.

## Source comparison

| Option | Provider / exact product | Coverage and fields | Resolution | Availability and verified cost | Licence position | Research suitability | Execution simulation |
|---|---|---|---|---|---|---|---|
| Free official sample | NSE Data & Analytics, “Sample Files for CM Order & Trade Data” | One example archive currently representing 10 April 2024; CM order messages, trades, index file; synthetic/test symbols are present | Order/trade jiffy timestamps defined by v1.19-compatible historical schema | Public sample download; no charge shown | Use remains subject to NSE terms; do not redistribute raw archive | Parser, reconstruction, and software demonstration only | Inadequate for statistically meaningful execution research; selected instrument has many locked/blocked observations |
| Official historical order and trade | NSE Data & Analytics, CM Historical Order and Trade Data | CM orders, trades, and index values; instrument/date coverage and delivery period must be confirmed in agreement | Order/trade-level historical timestamps per specification | Subscription enquiry; educational tariff ₹6,25,000/year plus tax; standard single site ₹12,50,000/year plus tax | Relevant agreement/undertaking controls use and redistribution | Preferred direct source if institution funds and approves it | Technically suitable subject to session completeness and per-instrument quality qualification |
| Academic/institutional arrangement | NSE EPR data-seeking process, NSE Research Initiative / NSE Data Room | Granular data scope and period are proposal-dependent; Data Room may keep data inside controlled cloud facility | Potentially granular; exact fields/export rights require approval | Application/review required; no guaranteed discount, free access, downloadable file, or approval | Non-commercial academic use, confidentiality, proposal and operational conditions | Strong potential for supervised academic research | Potentially suitable only if approved data include order/trade events and the execution code can legally run in or receive permitted outputs from the controlled environment |
| Licensed third-party order-level data | Vendor-specific historical product from a vendor with appropriate NSE rights | Must explicitly include event-level additions/modifications/cancels/trades—not merely tick trades, L1/L2 snapshots, or bars | Vendor-specific | Quote required; no current public price verified | Must confirm vendor's NSE licence, historical redistribution rights, permitted users, storage, derived-output publication, and website use | Potentially useful after provenance and schema audit | Unknown until exact fields, queue semantics, completeness, and licence are confirmed. NSE’s authorized real-time vendor list alone is not proof of historical order-level rights |
| Official historical trades only | NSE Data & Analytics, CM Historical Trade Data | Executed trades; no full order lifecycle or reconstructable queue | Trade-level historical timestamps; exact delivery schema by product | Educational ₹22,000/year plus tax; standard single site ₹1,10,000/year plus tax | Relevant agreement applies | Trade-flow, realized volatility, VWAP, and trade-intensity studies | Not suitable for reconstructing a full limit order book or queue-based market-making execution |
| Official daily price/volume | NSE free historical reports, security-wise price-volume archives, bhavcopy; paid EOD products for bulk delivery | OHLC, volume, turnover, delivery and reference fields vary by report | Daily | Many reports are freely available; voluminous/bulk products may be chargeable; confirm terms per download | Website/data policy and report-specific terms apply | Realistic student route for daily return, liquidity, HMM, and portfolio research | Not suitable for intraday queue, spread, depth, or maker-fill simulation |

NSE’s published authorized vendor list includes firms such as Bloomberg,
Global Financial Datafeeds, Refinitiv, Ticker Data, and TrueData for particular
real-time segments. That list does not itself verify that any named vendor may
license historical event-level CM order data for this project. A written quote
and rights confirmation is mandatory before treating such a source as viable.

## Student-project recommendation

1. Continue using the official free sample only for deterministic engineering
   and explicitly illustrative diagnostics.
2. Ask the institution/supervisor—not this software—to consider an EPR/NSE-RI
   proposal or Data Seeking Request describing the microstructure research,
   required fields, dates, compute needs, and non-redistribution plan. Approval
   and price must not be assumed.
3. In parallel, use official daily OHLCV/bhavcopy data for lower-frequency HMM
   and portfolio work, keeping it separate from order-book execution research.
4. If a vendor is considered, request a small contractually licensed evaluation
   set and written answers covering event types, timestamp semantics, order IDs,
   corrections, corporate actions, completeness, checksum/provenance, storage,
   derived-publication rights, and whether data may be used in a public website.
5. Do not buy the ₹6,25,000 product without explicit project authority and an
   institutional licence review. No purchase is authorized in Phase A3.2.

## Minimum acceptance checklist for any acquired dataset

- Written provider/product/licence identifier and authorized users.
- Permitted storage, retention, processing, derived-output, and redistribution.
- CM symbol/series universe, exact dates, holidays, and session schedule.
- Order add/modify/cancel and trade records with stable reference identifiers.
- Specification/schema version and timestamp unit/epoch.
- Companion files and reference data, file sizes, record counts, and provider
  checksums where supplied.
- Evidence that files are complete rather than trades-only or periodic snapshots.
- A quarantinable trial ingestion before catalogue qualification.

Until those conditions are met, the only actually available event-level dataset
is the one-day official sample.
