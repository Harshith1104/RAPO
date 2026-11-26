# NSE Phase A2 — Data Source and License Record

## Verification date and authoritative source

Verified on 2026-10-20 from the official [NSE EOD/Historical Data subscription page](https://www.nseindia.com/static/market-data/eod-historical-data-subscription).

The page currently links:

- [Historical Order and Trade Specification v1.19](https://nsearchives.nseindia.com/web/mediaattachment/2026-09/NSE_Hist_Order_Trade_Data_1.19_20260902144045.pdf), dated 03 August 2026. The prompt's v1.18 link is no longer the latest specification.
- [Capital Market order/trade sample ZIP](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Sample_CMsegment.zip).
- The NSE Historical Order & Trade Data Undertaking and subscription information.

Both linked files were accessible through ordinary HTTPS requests. No authentication controls, access restrictions, or rate limits were bypassed.

## Downloaded validation artifacts

The raw artifacts were downloaded to temporary storage for validation and were not copied into this repository.

| Artifact | Size | SHA-256 |
|---|---:|---|
| Specification v1.19 PDF | 1,813,532 bytes | `8521521dbe048338ac1a2f9ba3593972c7c85d09aa8346b4165c431d3f8ea16b` |
| `Sample_CMsegment.zip` | 9,201,101 bytes | `0469792bafa2320814edc526cfb2af50e7144d80c294a535666376b0d647bdb4` |

The ZIP contained:

| File | Records | Bytes | SHA-256 |
|---|---:|---:|---|
| `CASH_Orders_DDMMYYYY.txt` | 300,000 | 26,400,000 | `d91b3c7949db616a0fae05267006295613a1cff4be022b636f690ec0b0e2b108` |
| `CASH_Trades_DDMMYYYY.txt` | 300,000 | 30,300,000 | `d0567d230235847435b7ff71738d1a08f31e6814aba74855c6a406565de0512e` |
| `CASH_Index_DDMMYYYY.txt` | 22,500 | 877,500 | `66b211cf1185e875acc61c5a524f2e55c9a870e98d4e5e37e984c68175a3285b` |

These hashes are local provenance checks, not NSE-published checksums. The historical production product uses `.DAT.gz` files and companion trigger files containing MD5 and size metadata; the engine supports gzip streaming and optional MD5/size verification.

## Sample/schema compatibility

The sample records identify the date as 2024-04-10 and use the historical full CM layout:

- 87 order characters plus LF;
- 100 trade characters plus LF; and
- 38 index characters plus LF.

This is not the current 91/103-byte full layout and is not the 68/82-byte trimmed layout introduced in v1.18. The parser therefore selects `nse-cm-full-pre-v1.13` for this sample. Specification v1.19's chronological layout table is used to select later formats:

- before 2024-07-01: 87/100;
- 2024-07-01 through 2025-06-13: 87/101, except 2025-03-28;
- 2025-03-28 and from 2025-06-16 onward: 91/103;
- trimmed CM from 2026-05-18 onward: 68/82.

Specification v1.19 additionally permits the Closing Auction (`CA`) record indicator. A v1.18 parser rejects that value.

## Licensing and handling

The specification carries an NSE copyright notice and the official page describes Historical Order & Trade Data as a subscription product delivered through NSE channels. Public availability of a sample is not treated as permission to redistribute licensed production data.

Repository policy for this phase:

- do not commit the raw ZIP, extracted raw records, subscribed files, credentials, or trigger files;
- retain only source code, documentation, hashes, and derived validation outputs;
- review the NSE undertaking, subscription terms, and applicable research/publication permissions before sharing raw data or derived datasets externally; and
- keep production downloads outside public source control.

This document records engineering provenance and is not legal advice.

## Manual acquisition

Open the official historical-data page in a browser, expand “End of the day/Historical Order & Trade data,” download the CM sample, and extract it outside the repository. For subscribed production files, follow the NSE-provided SFTP/downloader instructions and validate each `.gz` file against its companion trigger metadata. If access terms or links change, do not scrape around the restriction; obtain the data through NSE's documented channel.
