# NSE Order-Book Data Access Options

Verified on 20 October 2026. No application, email, account creation, purchase or
subscription was made.

## Decision table

| Route | Verified evidence | Permission/access status | Fit for this project | Required next action |
|---|---|---|---|---|
| NSE Data Seeking Request | NSE's [research page](https://www.nseindia.com/static/research/research-initiatives) says academic/noncommercial applicants should complete the [Data Seeking Request Form](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20Seeking%20Request%20Form-20250319.pdf) and send it to `nseri@nse.co.in`. | Application and NSE approval required; provision and terms are not guaranteed. | **Preferred first route** for the narrow 25-session/five-symbol request. | Faculty verifies scope, institution issues bona fide letter, applicant signs and submits. |
| NSE Research Initiative 2.0 / NSE Data Room | Official page invites market-microstructure and HFT research. Proposals are reviewed quarterly; Data Room access is time-bound and subject to independent external review. It identifies `dl-epr-all@nse.co.in` for details. | Proposal approval required. Official requirements include 2-page short-project proposal, bona fide certificates, academic credentials, CVs and fresh/original-idea undertaking. | **Best controlled-compute route** if files cannot be released. The proposal in this package matches the short-project structure. | Faculty-led institutional application; confirm whether existing C++ tools can run in NDR and what outputs may leave. |
| Educational historical order-and-trade subscription | Official [product page](https://www.nseindia.com/static/market-data/eod-historical-data-subscription) says CM includes order, trade and index information and links the [agreement/undertaking](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/NDAL-v.2024-Historical%20Order%20and%20Trade%20Data%20Agreement.docx), sample and current [v1.19 specification](https://nsearchives.nseindia.com/web/mediaattachment/2026-09/NSE_Hist_Order_Trade_Data_1.19_20260902144045.pdf). The [April 2026 domestic tariff](https://nsearchives.nseindia.com/web/mediaattachment/2026-04/Download_Pricing_file_-_Domestic_clients_20260424122229.pdf) lists CM Historical Order and Trade Data for students/researchers at **₹6,25,000 per annum plus tax**. | Institution must execute the relevant agreement/undertaking. A reduced fee or waiver is possible under policy but not promised. | Technically suitable but disproportionately broad/costly for 25 sessions unless NSE offers a scoped quote. | Only the institution may seek a written quote and exact licence from NSE Data Sales; no commitment is authorized here. |
| IIM Ahmedabad Vikram Sarabhai Library | The library's current [database listing](https://library.iima.ac.in/a-to-z-databases/N.html) identifies restricted-access NSE CM order data for 2019–2020 and CM/F&O trade data for 2022. | Verified institutional holding; restricted to eligible library users under its licence. Public listing is not permission for this project, copying or onward sharing. | Potentially suitable for methods validation if an author is an eligible IIMA affiliate and the local licence permits computation. Its dates differ from the proposed request. | Ask the applicant's own librarian/faculty whether an equivalent licensed holding or inter-institution arrangement exists. IIMA access must be confirmed by IIMA; do not request files informally. |
| Applicant university library/data lab | No institution was identified in the repository or request, so entitlement cannot be verified. | Unknown. | Could be the fastest lawful path if the university already licenses NSE order data. | Faculty/library should search licences for “NSE Historical Order and Trade”, not merely Bloomberg/Refinitiv/CMIE price data, and obtain written permitted-use/export terms. |
| Public repositories/download links | No verified academic repository with an explicit licence granting complete multi-day NSE order-event use was found. Public samples and unlicensed links do not establish rights or completeness. | Not acceptable. | Unsuitable. | Do not acquire or use unless provenance, completeness and licence are independently documented. |

## What official policy establishes

NSE's [Data Sharing and Usage Policy](https://www.nseindia.com/static/market-data/nse-data-policy) requires a relevant agreement controlling receipt, transmission, handling and dissemination; prohibits redistribution except as agreed; routes researcher requests through EPR; and requires a confidentiality declaration. It says the Board may consider reduced fees or waivers for noncommercial users—this is discretion, not entitlement.

The official [research-data list](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20list%20under%20NSE%20Data%20Sharing%20Policy%20for%20Research%20and%20Analysis_20250728.pdf) classifies tick-by-tick historical orders and trades **without client and broker information** as chargeable voluminous research data. Its footnote defines historical tick data as at least six months old. Identifying client/member data and other excluded granular forms are restricted. The proposal therefore requests no identities and uses January–February 2025.

## Due-diligence questions for any university holding

Before touching files, obtain written answers to:

1. Does the licence include **order additions, modifications, cancellations and trades**, rather than trades or snapshots alone?
2. Which CM dates, instruments, series, stream parts and schema versions are complete?
3. Who may access it: current students, named researchers, faculty collaborators, or on-site users only?
4. May data be copied to a project server, or must computation remain in a library/Data Room environment?
5. May the C++ parser and derived book state be used there?
6. Which aggregates, figures, code and diagnostics may be published or retained?
7. Are checksums, security masters, tick/lot rules and session metadata included?
8. What deletion, expiry, breach reporting and publication-review obligations apply?

Trade databases, OHLCV services, terminal access and four-times-daily depth
snapshots are not substitutes for lifecycle-complete order-event data.

## Required user actions and stopping point

Access requires faculty/institutional involvement and NSE or licence-holder
approval. The user should now:

1. appoint a faculty principal investigator/supervisor;
2. ask the university library/data office whether it holds licensed NSE CM order
   data and provide this document's due-diligence questions;
3. obtain bona fide certificates, CVs, academic credentials and institutional
   storage/security approval;
4. have the faculty team choose the narrow Data Seeking Request or NDR proposal
   route, then verify and sign the prepared drafts; and
5. submit through the official channel themselves and retain NSE's written terms.

No further acquisition should occur until written authorization states the exact
dataset, users, environment, permitted uses and retention/export rules.
