"""Exclusive reports, source observations and additive seal for this mission."""
import json
import sys
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import xml.etree.ElementTree as ET

import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
sys.path.insert(0,str(OUT))
import integrate as work
from preserve import check,digest,save
from research.rama_x_ax2.core import qualified_observation,preserve_positive_corrections
from research.rama_x_ax1.qualification import require_inputs

def read(p):return json.loads((ROOT/p).read_text())
def report(name,body):
    with (OUT/name).open('x') as f:f.write(body.strip()+'\n')

def cases(p):
    rows=[]
    for c in ET.parse(p).iter('testcase'):
        state='FAILED' if c.find('failure') is not None else 'ERROR' if c.find('error') is not None else 'SKIPPED' if c.find('skipped') is not None else 'PASSED'
        rows.append(dict(id=c.get('classname')+'::'+c.get('name'),state=state))
    return dict(file=str(p.relative_to(ROOT)),sha256=digest(p),counts=dict(Counter(r['state'] for r in rows)),cases=rows)

def main():
    now=datetime.now(timezone.utc).isoformat();r=read(OUT/'qualification_result.json');manifest=read(OUT/'archive_manifest.json')
    first=cases(OUT/'recovery.xml');fixed=cases(OUT/'accessor_corrected.xml')
    assert first['counts']=={'PASSED':21,'FAILED':1} and fixed['counts']=={'PASSED':1}
    failed=next(c for c in first['cases'] if c['state']=='FAILED')
    assert failed['id']==fixed['cases'][0]['id']
    old=(OUT/'initial_test_source.txt').read_text();new=(OUT/'test_recovery.py').read_text()
    assert old.replace('ex.isin==row.old_isin and rec.isin==row.new_isin',"ex['isin']==row.old_isin and rec['isin']==row.new_isin")==new
    receipt=dict(unique_final_passes=22,unresolved_failures=0,errors=0,skips=0,xfails=0,
        first_run=first,corrected_accessor_rerun=fixed,corrected_rerun_deselected=21,
        initial_failure_classification='NEW_TEST_ACCESSOR_ERROR: Series.isin is a method, use bracket access for column named isin',
        initial_test_sha256=digest(OUT/'initial_test_source.txt'),final_test_sha256=digest(OUT/'test_recovery.py'),
        initial_failure_evidence_preserved=True,production_or_data_changed_for_failure=False,assertions_not_weakened=True,
        retained_AX2_receipt=cases(ROOT/'outputs/rama_x_ax2/v1/targeted_peer_verified.xml'),retained_AX2_cases=37,retained_cases_not_rerun=True,
        broad_suite_not_rerun=True,isolation='Copied inspected protected-write fuse; test mutations use isolated /tmp fixtures; network disabled')
    assert receipt['retained_AX2_receipt']['counts']=={'PASSED':37}
    save(OUT/'test_receipt.json',receipt)

    sources=[]
    for e in work.SPLITS:
        sources.append(dict(source_url=e['source'],document_date=e['document_date'],symbol=e['symbol'],accessed_on='2026-10-28',recorded_at=now,
            method='web.run HTTPS primary exchange document text inspection',original_bytes_saved=False,original_file_sha256=None,
            evidence_scope=e['scope'],observation=f"Split ex date {e['ex_date']}; record date {e['record_date']}; {e['shares_per_old']} new shares per old share. Old/new codes and support limitations are in dated_split_identity_evidence.csv.",
            historical_version_availability_qualified=False))
    sources.extend([
        dict(source_url='https://www.msei.in/SX-Content/Circulars/2019/September/Circular-8106.pdf',document_date='2019-09-11',accessed_on='2026-10-28',recorded_at=now,
            observation='Primary MSE notice links HDFCBANK old INE040A01026 and new INE040A01034; split ex 2019-09-19 and record 2019-09-20.',historical_version_availability_qualified=False),
        dict(source_url='https://archives.nseindia.com/content/press/Data_details_CM.pdf',accessed_on='2026-10-28',recorded_at=now,
            observation='Official historical-data schema: closing price is the official close; traded quantity is number of shares, value is rupees; masters identify symbol, series and ISIN. Older layout examples do not certify every recovered version or entire annual transformation.',historical_version_availability_qualified=False),
        dict(source_url='https://www.nseindia.com/static/market-data/eod-historical-data-subscription',accessed_on='2026-10-28',recorded_at=now,
            observation='Official EOD/historical-data route lists marketdata@nse.co.in for requirements. Prepared request only; no contact or purchase.',historical_version_availability_qualified=False),
    ])
    for s in sources:
        s.setdefault('method','web.run HTTPS primary exchange text inspection');s.setdefault('original_bytes_saved',False);s.setdefault('original_file_sha256',None)
    save(OUT/'public_source_observations.json',dict(capture_kind='STRUCTURED_PARAPHRASES_NOT_ORIGINAL_DOCUMENT_BYTES',
        accessed_on='2026-10-28',recorded_at=now,sources=sources,
        inaccessible_sources=['https://nsearchives.nseindia.com/content/circulars/CML45409.pdf','https://archives.nseindia.com/content/circulars/CML45409.pdf',
            'https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/NOV/cm12NOV2023bhav.csv.zip'],
        transport_probe=dict(method='Python urllib HTTPS urlopen, timeout15, one archive URL; no auth/cookies/retries/bypass',
            url='https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/NOV/cm12NOV2023bhav.csv.zip',
            result='URLError: [Errno -3] Temporary failure in name resolution',attempted_on='2026-10-28',exact_attempt_timestamp_not_retained=True),
        raw_archive_origin='User assertion plus technical integrity checks; independent origin/hash comparison and actual download receipts unavailable. Expected archive URLs are not verified successful URLs.',
        original_retrieval_timestamp=None,local_verified_at=manifest['verified_at'],historical_publication_timestamp=None))

    sourcegate=dict(scope='AX1_PIT_EXPLORATORY',source_hashes_verified=True,price_basis_supported=False,identity_scope_supported=False,
        actions_complete=False,action_publication_supported=False,bar_availability_supported=False,calendar_completion_supported=False,
        volume_units_supported=False,volume_availability_supported=False)
    try:require_inputs(sourcegate,sector=False,volume=True)
    except PermissionError as e:gate_error=str(e)
    else:raise AssertionError('FROZEN_GATE_UNEXPECTED_PASS')
    confirmed=preserve_positive_corrections([], [dict(type='split',effective_date=e['ex_date'],symbol=e['symbol'],source_url=e['source'],shares_per_old=e['shares_per_old']) for e in work.SPLITS],
        scope_start='2017-01-01',scope_end='2023-12-31',source_supported=True,complete_export=False)
    assert len(confirmed['confirmed'])==5 and not confirmed['absence_established'] and confirmed['requires_exclusion']
    gates=dict(frozen_functions=['research/rama_x_ax2/core.py:qualified_observation','research/rama_x_ax2/core.py:preserve_positive_corrections',
        'research/rama_x_ax1/qualification.py:require_inputs'],evidence=sourcegate,require_inputs_rejection=gate_error,
        source_content=dict(passed=True,positions=27728,missing=0),source_origin=dict(independent_transport_verified=False,staged_user_assertion=True),
        historical_publication=dict(passed=False,qualified_positions=0,missing='Direct historical observation OR documented conservative availability bound tied to contemporaneous report version/revision policy'),
        correction_completeness=dict(passed=False,existing_positive_action_rows=150,new_dated_split_facts=5,positive_facts=confirmed,missing='Complete scoped action/announcement/revision export, including dividends and corporate reorganizations; no absence inference'),
        identity_continuity=dict(passed=False,all128_gap_neighbor_isins_agree=True,dated_split_boundaries=5,action_table_isin_mismatches=63,missing='Full dated mapping and effective unit scope; action ISIN cannot substitute for historical security master'),
        volume_units=dict(passed=False,individual_official_row_unit='Shares as traded, per official general CM schema',continuity='Not certified across all action/identity intervals or provider adjustments',provider_hdfc_conflicts=6),
        completion=dict(passed=False,genuine_special_sessions=8,missing='Historical completed-bar availability bound and cutoff mapping; live session notice is not proof of historical final source-version availability'),
        feature_qualification=dict(passed=False,qualified_dates=0,warmup_closes=190,volume_slots=21,shifts=1,imputation_or_interpolation=False),
        outcome_qualification=dict(passed=False,qualified_dates=0,horizon_slots=20),
        per_observation_checker='Executed on all 27728 rows. An illustrative next-calendar-day midnight cutoff, not a fabricated registered decision time, is already too early for the observed 2026 bytes; completion/other scope unknown. No historical cutoff qualification asserted.',
        experiment_specification_sha256=r['frozen_specification_sha256'],methodology_changed=False,model_fits=0)
    save(OUT/'frozen_gate_assessment.json',gates)

    coverage=[];base=ROOT/'research_data/free_sources/v1/normalized'
    for name in ['raw_exchange_derived_EQ40.parquet','adjusted_EQ40_REFERENCE_ONLY.parquet','exploratory_price_returns.parquet','return_quality_flags.parquet']:
        d=pd.read_parquet(base/name)
        for day in work.GAPS:
            if 'date' in d:
                q=d[d.symbol.isin(work.PILOT)&pd.to_datetime(d.date).eq(pd.Timestamp(day))]
                n=len(q);values=int(q.admitted.sum()) if 'admitted' in q else int(q.close.notna().sum())
            else:
                q=d[list(work.PILOT)].reindex([pd.Timestamp(day)])
                n=16 if pd.Timestamp(day) in d.index else 0;values=int(q.count().sum())
            coverage.append(dict(panel=str((base/name).relative_to(ROOT)),session=day,structural_pilot_rows=n,
                present_ohlc_or_admitted_returns=values,source_gap_filled_in_original=False,
                scope='Quality-flag rows represent missing_source, not observed bars' if name=='return_quality_flags.parquet' else 'Preserved original source/derived panel'))
    work.table(OUT/'existing_panel_gap_coverage.csv',coverage)
    save(OUT/'source_provenance_manifest.json',dict(archive_manifest=dict(file=str((OUT/'archive_manifest.json').relative_to(ROOT)),sha256=digest(OUT/'archive_manifest.json')),
        public_evidence=dict(file=str((OUT/'public_source_observations.json').relative_to(ROOT)),sha256=digest(OUT/'public_source_observations.json')),
        observations=[dict(file=str(p.relative_to(ROOT)),sha256=digest(p)) for p in [work.DATA/'official_gap_source_rows_128.csv',work.DATA/'source_recovery_fact_panel_27728.csv']],
        preserved_raw_archives=[dict(file=m['file'],sha256=m['sha256']) for m in manifest['archives']],
        provider_evidence=dict(file='research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv',sha256=digest(ROOT/'research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv')),
        source_version_timestamps_not_backdated=True,no_silent_overwrite=True,no_source_value_rescaling=True))
    rows='\n'.join('| '+m['session']+' | '+Path(m['file']).name+' | `'+m['sha256']+'` |' for m in manifest['archives'])
    report('NEXT_SOURCE_REQUEST.md',f'''Prepared request only — NOT SENT. No purchase or permission flow initiated.

Highest-priority single qualification action: request original-release/version and
revision evidence from NSE for these already recovered report hashes. The official
[NSE historical-data requirements page](https://www.nseindia.com/static/market-data/eod-historical-data-subscription)
lists marketdata@nse.co.in. This is a verified contact route, not a claim that the
requested certification exists or that payment is necessary.

Please confirm whether each hash identifies an original release or a revised
version; provide the corresponding publication/dissemination record or a documented
conservative historical availability upper bound tied to that version and the
applicable correction/revision policy. A modern HTTP Last-Modified header, archive
member date or date in a filename alone is insufficient. The relevant test is
availability before the original historical decision cutoff. Exact personal
historical download receipts are not intrinsically required.

| Market date | Report identifier | Captured SHA256 |
| --- | --- | --- |
{rows}

For the full frozen experiment, the same evidence is needed for the other 1,725
sessions in 2017–2023 for the fixed16 symbols in pilot16_qualification.csv, as well
as a complete dated action/announcement scope (dividends, splits, bonuses,
rights, mergers/demergers and corrections), security/ISIN continuity, raw-price
and number-of-shares volume units, and completed-bar availability at cutoffs.
Provide version/hash references, not unqualified current adjusted series.

No further missing-price downloads are needed for the 128 special-session positions.
Separately, supply the originating URLs and actual UTC download date/time for the
eight locally staged ZIPs if available; today’s local verification is already
recorded, and no unavailable download timestamp has been invented.
''')
    before=read(OUT/'before.json');preservation=check(before)
    save(OUT/'preservation_final.json',preservation)
    report('RECOVERY_QUALIFICATION_REPORT.md',f'''Recovery integration completed; **AX2 remains blocked before fitting**.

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
**{manifest['verified_at']}**. Expected NSE archive paths are listed explicitly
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

Preservation: **{preservation['protected']['matched']}/{preservation['protected']['total']}**
protected files and **130/130** runtime files match, including all eight staged ZIPs.
Frozen Ridge SHA256 `{preservation['model_sha256']}`.
Genuine ledger **47** events, head `{preservation['ledger']['head']}`;
genuine predictions/outcomes **0/0**. Active database hashes, prior seals, protocol,
approval references and recorder **OFF/paused** are unchanged. Candidate9 remains
inactive, unregistered and unapproved. No RAMA-Rank implementation or research
qualification rule was changed, and no trading, backfill or prospective writer ran.
''')
    save(OUT/'scientific_decision.json',dict(**r,test_unique_final_passes=22,retained_AX2_passes=37,
        source_origin_qualification='PROVISIONAL_USER_STATED_OFFICIAL;NO_TRANSPORT_RECEIPTS',
        preservation_receipt=str((OUT/'preservation_final.json').relative_to(ROOT)),
        smallest_next_step=str((OUT/'NEXT_SOURCE_REQUEST.md').relative_to(ROOT)),mission_complete=True,
        further_phase_started=False,scientific_gate_relaxed=False,alpha_claim=False))
    bindings={str(p.relative_to(ROOT)):digest(p) for base in [OUT,work.DATA] for p in base.rglob('*') if p.is_file() and p.name!='completion_receipt.json'}
    save(OUT/'completion_receipt.json',dict(schema_version='AX2_OFFICIAL_RECOVERY_INTEGRATION_ADDITIVE_SEAL_V1',recorded_at=now,sha256=bindings,
        scope='New isolated output/data artifacts plus supplied raw ZIP hashes; all previous artifacts separately verified unchanged'))
    print(json.dumps(dict(decision=r['decision'],protected=preservation['protected'],runtime=preservation['runtime'],tests_unique_final_passes=22,seal_bindings=len(bindings))))

if __name__=='__main__':main()
