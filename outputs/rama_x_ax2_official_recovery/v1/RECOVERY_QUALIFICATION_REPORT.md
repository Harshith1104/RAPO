Recovery integration completed; **AX2 remains blocked before fitting**.

Eight supplied ZIPs pass CRC, single-member/header/date checks. All **128/128**
original missing positions contain unique predefined **EQ** rows with valid ISIN
checksums, finite positive OHLC, valid OHLC ranges, positive integral share volume
and trades, and positive turnover. All 128 ISINs agree with their adjacent annual
source rows. Exact source bytes and CSV-member hashes are in archive_manifest.json.
These are technical content checks; no independent trusted-origin hash was supplied.

The isolated [fact panel](../../../research_data/rama_x_ax2_official_recovery/v1/source_recovery_fact_panel_27728.csv)
has **27,728** stock/session observations: all **27,600** original observations
unchanged, plus 128 new gap observations. It is an observation table in original
units, with explicit unit segments and analysis_admitted=false throughout.
No returns/features were rebuilt; no provider or adjusted-reference value was
spliced into it. Earlier panels, qualifications and seals remain historical records.

The prior **18** provider positions overlap the new 128: **12** exact OHLC/volume
matches (INFY/ICICIBANK), **6** price-and-volume conflicts (HDFCBANK). HDFCBANK
provider volume is exactly twice the exchange-format quantity, prices roughly half
(with rounding). Thus **110** positions are newly available beyond the provider
coverage, **0** content positions remain missing, and all six conflicting originals
remain separately retained. The pattern is consistent with a later adjusted basis;
it is not used to infer a transformation or certify the provider’s adjustment policy.

Dated evidence explains five observed unit/ISIN boundaries. Split ex dates and
record dates differ: BRITANNIA 2018-11-29/30 (2-for-1), HDFCBANK 2019-09-19/20
(2-for-1), EICHERMOT 2020-08-24/25 (10-for-1), TATASTEEL 2022-07-28/29
(10-for-1), JSWSTEEL 2017-01-04/05 (10-for-1). Raw rows retain the old ISIN on
the ex date and switch on the record date, so ISIN alone is not a sufficient unit
boundary. Sources and the limits of each old/new-code mapping are in
dated_split_identity_evidence.csv and public_source_observations.json.

The [NSE BRITANNIA clearing notice](https://nsearchives.nseindia.com/content/circulars/CMPT39438.pdf),
[HDFCBANK notice](https://nsearchives.nseindia.com/content/circulars/CMPT42091.pdf),
[EICHERMOT notice](https://archives.nseindia.com/content/circulars/CMPT45406.pdf) and
[TATASTEEL listing notice](https://archives.nseindia.com/content/circulars/CML53019.pdf)
support those dated positive facts. The older general
[NSE CM dictionary](https://archives.nseindia.com/content/press/Data_details_CM.pdf)
describes traded quantity as shares; it does not certify every historical source
version or provider transformation. Full historical unit/action continuity remains
unqualified. All **150** local action rows were crosschecked: **63** action ISINs
disagree with same-date raw quotes. Positive action facts are preserved; these
ISIN fields are not promoted to a dated master. This does not prove 63 distinct
corporate events or 63 bad price rows.

All eight dates remain genuine special sessions (seven Muhurat, one Budget
Saturday). The missing annual source dates are now covered in the new panel;
the precise earlier ETL omission cause is not established. Original exploratory
returns still have no accepted values at those 128 positions. Six dates have
missing-source flag rows; the first two dates were absent from that flag index.
See eight_session_diagnosis.csv and existing_panel_gap_coverage.csv.

The staged directory has **no download receipts**. Actual originating URLs and
download date/time are unknown. Local verification occurred at
**2026-10-28T10:11:31.504634+00:00**. Expected NSE archive paths are listed explicitly
as **unconfirmed**, not successful retrieval URLs. A bounded direct HTTPS probe
failed DNS; a web archive probe was inaccessible. ZIP/file timestamps were not
used as publication or download proof. Primary action documents were inspected
as web text on 2026-10-28; structured paraphrases are hashed, not misrepresented
as original PDF captures. No restricted source or access control was bypassed.

Frozen gates were reassessed using unchanged AX2 qualified_observation and AX1
require_inputs. Content coverage passes; historical version/availability,
complete action/correction scope, identity/raw share-unit continuity, and completed
bar/cutoff scope do not. **0/16** stocks and **0/27,728** observations qualify for
historical fitting. Per-stock and per-date reason codes are exported. Known split
facts cannot establish absence of other corrections. A dated notice or downloaded
2022 price is not, by itself, a verified historical source-version availability bound.
Documented conservative historical bounds remain allowed under the frozen rules.

**B2 fits 0; V1 fits 0; new model predictions 0; incremental IC/uncertainty not
computed.** The gate rejects before an estimator is reached. No artificial stock
subset, invented missing value, changed protocol, relaxed scope or alpha claim.
The survivor-only fixed16 and prior period-selection exposure remain limitations.
The exact next action is in NEXT_SOURCE_REQUEST.md: version-backed publication/
revision qualification of the already recovered hashes, followed by the same
complete scope for the original annual panel; do not buy/download these 128 prices again.

Verification: **22 unique targeted checks pass** (21 on initial run; one corrected
test-accessor rerun passes with 21 deselected). The initial run’s one test-system
failure, XML and source are preserved; the only edit changes Series.isin method
access to bracket access. **0 unresolved failures, errors, skips or xfails**.
The unchanged sealed **37/37** AX2 receipt and bound implementation were verified
and reused. No broad suite rerun. Details are in test_receipt.json.

Preservation: **5917/5917**
protected files and **130/130** runtime files match, including all eight staged ZIPs.
Frozen Ridge SHA256 `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`.
Genuine ledger **47** events, head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`;
genuine predictions/outcomes **0/0**. Active database hashes, prior seals, protocol,
approval references and recorder **OFF/paused** are unchanged. Candidate9 remains
inactive, unregistered and unapproved. No RAMA-Rank implementation or research
qualification rule was changed, and no trading, backfill or prospective writer ran.
