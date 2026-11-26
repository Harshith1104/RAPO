# B4.8 manual intake — file inventory (v2)

**32 top-level candidate files;15 newly supplied relevant evidence files;16 relevant originals including the pre-existing October19ZIP.** The remaining16 candidates are old research/catalogue/registry/code-archive files, not new manual sources. No recursive private/account/token search, no renaming or moving originals, no evidence folder requested.

| Original filename | Content category | Bytes | Read/integrity | Source status | Newly supplied |
|---|---|---|---|---|---|
| BhavCopy_NSE_CM_0_0_0_20260116_F_0000.csv.zip | NSE_CM_UDIFF_BHAVCOPY | 183408 | CRC_PASSED | user-attributed; unbound | True |
| BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv (1).zip | NSE_CM_UDIFF_BHAVCOPY | 205000 | CRC_PASSED | user-attributed; unbound | True |
| BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip | NSE_CM_UDIFF_BHAVCOPY | 205000 | CRC_PASSED | user-attributed; unbound | False |
| BhavCopy_NSE_CM_0_0_0_20261023_F_0000.csv.zip | NSE_CM_UDIFF_BHAVCOPY | 209421 | CRC_PASSED | user-attributed; unbound | True |
| CF-CA-equities-16-01-2026-to-23-10-2026.csv | NSE_CORPORATE_ACTION_EXPORT | 225416 | opens | user-attributed; unbound | True |
| CF-CA-equities-BAJAJ-AUTO-24-Oct-2026.csv | NSE_CORPORATE_ACTION_EXPORT | 2669 | opens | user-attributed; unbound | True |
| EQUITY_L.csv | NSE_CURRENT_EQUITY_LIST | 184529 | opens | user-attributed; unbound | True |
| NSE_CM_security_16012026.csv.gz | NSE_MII_SECURITY_MASTER | 1126622 | GZIP_CRC_PASSED | user-attributed; unbound | True |
| NSE_CM_security_19102026.csv.gz | NSE_MII_SECURITY_MASTER | 1272889 | GZIP_CRC_PASSED | user-attributed; unbound | True |
| NSE_CM_security_23102026.csv.gz | NSE_MII_SECURITY_MASTER | 1274961 | GZIP_CRC_PASSED | user-attributed; unbound | True |
| Newspaper Advertisement - Post Buyback.pdf | BAJAJ_AUTO_BUYBACK_2026_DOCUMENT | 4819078 | opens | verified current issuer bytes | True |
| Newspaper Publication  Completion of dispatch of Letter of Offer.pdf | BAJAJ_AUTO_BUYBACK_2026_DOCUMENT | 9826061 | opens | verified current issuer bytes | True |
| SE Disclosure of Record Date BB.pdf | BAJAJ_AUTO_BUYBACK_2026_DOCUMENT | 178621 | opens | verified current issuer bytes | True |
| SE with LoF.pdf | BAJAJ_AUTO_BUYBACK_2026_DOCUMENT | 1743032 | opens | verified current issuer bytes | True |
| namechange.csv | NSE_SYMBOL_OR_NAME_CHANGE_LIST | 240588 | opens | user-attributed; unbound | True |
| symbolchange.csv | NSE_SYMBOL_OR_NAME_CHANGE_LIST | 69403 | opens | user-attributed; unbound | True |


Four relevant ZIPs open and pass CRC/schema/date checks, representing3 unique sessions (the old/new October19copies share the same hash). Four PDFs open and match independently retrieved official issuer bytes. Five CSVs and3 GZ files parse; GZ CRC checks pass.0 damaged/unreadable relevant files. Twelve relevant files have unverified source origin (11 new); original manual download timestamps/receipts remain unknown for all16. These statements are different: the4 PDF origins are independently authenticated **now**, without inventing their original download times.

[Final inventory](file_inventory_final.json) records absolute paths, size/type/SHA256, content titles, issuer/date/symbol scope, filesystem timestamps and separate provenance fields. [SHA manifest](file_sha256_manifest.json) binds all32 root candidates. [Compact content review](document_review.json) retains headers, global record counts and relevant securities; raw public-source originals are preserved at root. The dated security files use filename-asof labels; encoded raw fields are not misread as Unix1970 dates to invent a contradiction.

The initial path-only inventory incorrectly tagged the old October19ZIP as new because it was not keyed by that path in the old checkpoint. It is explicitly corrected in the final reviewed inventory, using Stage2.5B/B4.8 provenance. No existing source or archive was rewritten. Source checks used4 normal issuer GETs and2 timed-out NSE GETs; remaining NSE attempts stopped, not retried.
