# Verified routes, actual recovery and bounded access results

The concrete acquisition result is **six additional local HDFCBANK gap rows**,
authenticated by the original success receipt, response hash and exact candle
contents. The staging directory stores all 18 unique recovered gap rows and every
available response version, while preserving actual 2026 observation times.
No newly retrieved market payload and no point-in-time qualification is claimed.

source_provenance_manifest.json binds 15 structured source observations with
verified URLs, access times, method, scope and SHA-256 of each local capture.
These are paraphrased inspection records, **not original PDF/HTML byte captures**;
original-file hashes are explicitly null. This distinction avoids inventing byte
authentication from a remote text view. Calendar notices are separate from OHLCV.

The direct HTTPS download probe failed DNS resolution in this restricted local
environment. The web tool could inspect official notices and documentation, but
the single targeted November 2023 ZIP and CSV attempts supplied no usable payload.
Those failures are not labeled HTTP 404, missing exchange data or source denial of
rights, because the tool provided no reliable HTTP status. No bypass, repeated
scraping, unrelated bulk archive download or authentication material was used.

Verified routes:

- [NSE historical reports](https://www.nseindia.com/all-reports): select historical
  CM legacy bhavcopy for the eight exact identifiers in the prepared request.
- [NSE historical data service](https://www.nseindia.com/static/market-data/eod-historical-data-subscription):
  authoritative product/specification and requirements contact. Delivery/version
  guarantees must be confirmed; no subscription, payment or contact was made.
- [NSE data dictionary](https://archives.nseindia.com/content/press/Data_details_CM.pdf):
  defines official close and share quantity, plus symbol/series masters. General
  field semantics do not prove provider-panel adjustment or source vintage.
- [Listed-company actions](https://www.nseindia.com/companies-listing/corporate-filings-actions)
  and [announcements](https://www.nseindia.com/companies-listing/corporate-filings-announcements):
  request dated action exports and original dissemination/revision records.
- [Security/symbol changes](https://www.nseindia.com/static/market-data/securities-available-for-trading):
  current files need historical effective scope before use as continuity evidence.
- [Upstox V3 historical candles](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/):
  documented content/schema alternative matching archived receipts, without a
  historical release-vintage or unadjusted-unit guarantee. No API call was made.

The manifest never labels generated archive-path guesses as verified successful
download links. It provides verified UI/service routes and exact report identifiers.
Existing private-use and source-term limits are retained; no rights are inferred
from an accessible URL.
