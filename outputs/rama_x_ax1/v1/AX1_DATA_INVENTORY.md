# AX1 — Point-in-time data inventory and measured coverage

| Dataset/use | Class | Measured status |
| --- | --- | --- |
| Strict AX1PITforecast observations | A—verified and usable | **0**currently qualified; this does not say all underlying prices are false |
| Existing screened price returns | B—verified but limited | 67336 observations, 40 stocks, 1733 canonical sessions; hash-screened retrospective exploratory scope |
| Actual supplied OHLCV | B—verified but limited | 69000 rows/1725 sessions; positive integer volume in all 69000 rows; no inferred substitutes |
| Whole historical availability/action/identity/basis support | C—incomplete or ambiguous | Native data has no publication/observation timestamp fields; 475 action records for 40 stocks are retrospective and lack publication timestamps |
| Historical sector assignments | D—unavailable in repository | No dated sector/industry/constituent file found; no current labels backfilled |
| Two original 2023NSEarchives | B—limited corroboration | 10/10 pilot volume andISINsamples match exactly; not a full rolling-volume/vintage certificate |

There are 69320 expected symbol/session quote slots, 69000 actual rows and 320 missing raw records over 8 entire sessions. `per_asset.csv`measures every stock;`required_observations.parquet`lists the exact 69320 symbol/date requirements and which 320 lackraw bars. Raw prices have no duplicate symbol/date/series keys. Existing screening/action/gap flags are preserved; no forward filling or adjustment inversion. The actual structural normalization coverage is **51804 volume windows**, not that many qualified features. No volume model/feature experiment was executed on those windows.

Source receipt and all 22 original data-file hashes are verified through the existing loader. Prior publisher permission review records private educational exploratory use; underlying exchange redistribution/commercial authority remains unresolved. A public link does not establish usage rights. Original acquisition/first observation in 2026 is never reassigned to 2017–2023 publication time.

The AX1 gate does not require B49 approval or a new VERIFIED_ANALYTICAL_RETURNcertificate. It requires support for the temporal/action/unit assumptions of the proposed calculation. An archived observation or documented conservative availability upper bound could support a timestamp; an unauthenticated original-download time is not demanded for its own sake. This repository presently supplies neither such historical bounds nor dated sector mapping for these experiments. Old FREE_SOURCE_EXPLORATORY_RETURNpermissions remain intact for retrospective diagnostics and archived result checks.
