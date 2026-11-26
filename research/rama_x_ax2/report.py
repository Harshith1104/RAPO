"""Bounded AX2report publisher;no market fit or active-state modification."""
from pathlib import Path
from datetime import datetime,timezone
import importlib.metadata
import re
import sys
import xml.etree.ElementTree as ET
import pandas as pd
from .core import ROOT,OUT,PILOT,GAPS,read,digest,canonical,save

def test_counts():
    counts=dict(passed=0,failed=0,skipped=0,xfail=0);cases=[]
    for case in ET.parse(OUT/'targeted_peer_verified.xml').iter('testcase'):
        fail,error,skip=case.find('failure'),case.find('error'),case.find('skipped')
        state='failed' if fail is not None or error is not None else 'xfail' if skip is not None and skip.get('type')=='pytest.xfail' else 'skipped' if skip is not None else 'passed'
        counts[state]+=1;cases.append(dict(id=case.get('classname')+'::'+case.get('name'),status=state))
    return dict(counts=counts,cases=cases)

def baseline_comparison():
    b=read(ROOT/'outputs/rama_dual_mission/v1/before.json')
    def check(files):
        wrong=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
        return dict(total=len(files),matched=len(files)-len(wrong),mismatches=wrong)
    result=dict(protected=check(b['files']),runtime=check(b['runtime']),coordinator_baseline_sha256=digest(ROOT/'outputs/rama_dual_mission/v1/before.json'),
        no_old_source_changes=True,no_recorder_calls=True,no_account_calls=True)
    assert not result['protected']['mismatches'] and not result['runtime']['mismatches']
    return result

def validate():
    freeze=read(OUT/'freeze_receipt.json');spec=read(OUT/'experiment_specification.json');a=read(OUT/'data_qualification.json')
    assert canonical(spec)==freeze['protocol_hash'] and digest(OUT/'experiment_specification.json')==freeze['protocol_sha256']
    assert digest(OUT/'experiment_registry.json')==freeze['registry_sha256']
    assert digest(OUT/'data_qualification.json')==spec['data_audit_sha256']
    for name,h in a['source_bindings'].items():assert digest(ROOT/name)==h
    for item in a['authentic_receipts']:assert digest(ROOT/item['path'])==item['sha256']
    return spec,a

def report(name,title,text):
    rows=[];fenced=False
    for row in text.strip().splitlines():
        if row.startswith('```'):fenced=not fenced
        if not fenced and not row.startswith('```'):
            parts=row.split('`')
            for i in range(0,len(parts),2):
                parts[i]=re.sub(r'(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])',' ',parts[i])
                parts[i]=re.sub(r'([,;])(?=\S)',r'\1 ',parts[i])
            row='`'.join(parts)
        rows.append(row)
    p=OUT/name
    with p.open('x') as f:f.write('# '+title+'\n\n'+'\n'.join(rows)+'\n')

def publish():
    spec,a=validate();counts=test_counts();assert counts['counts']==dict(passed=37,failed=0,skipped=0,xfail=0)
    protected=baseline_comparison();pilot=pd.read_csv(OUT/'pilot_qualification.csv');diag=pd.read_csv(OUT/'gap_diagnosis.csv')
    recovery=pd.read_parquet(OUT/'recovered_content_ONLY.parquet');assert len(recovery)==12 and not recovery.historical_availability_supported.any()
    assert pd.read_parquet(OUT/'NEW_MARKET_predictions.parquet').empty
    save('validation_receipt.json',dict(focused=counts,synthetic_fit_scope='TwofoldB2/V1pipelinefixturesonly;notmarketdata',
        no_market_fits=True,initial_suite='30passed',intermediate_suite='31passed',final_suite='37passed',broader_suite='Coordinatorwillpublishseparateregressionresults',
        peer_review_repairs='ExactpredefinedPILOTidentity/orderguardandstrictISOeffective-datevalidation;6negativecasesaddedbeforeseal',
        full_account_order_suite='NotinvokedbyTrackB',data_recovery_rows=12,original_gap_cases=128))
    save('preservation_receipt.json',protected)
    sourcefiles=list((ROOT/'research/rama_x_ax2').glob('*.py'))+[ROOT/'tests/test_rama_x_ax2.py']
    save('implementation_manifest.json',dict(source_hashes={str(p.relative_to(ROOT)):digest(p) for p in sourcefiles},
        environment={n:importlib.metadata.version(n) for n in ['numpy','pandas','scipy','scikit-learn','exchange_calendars']},
        no_changed_previous_source_files=True,protocol_hash=canonical(spec),market_models=[]))
    requests=[]
    for symbol in PILOT:
        q=pilot[pilot.symbol.eq(symbol)].iloc[0]
        requests.append(dict(symbol=symbol,exact_session_grid='2017–2023canonicalV2sessions;pilot_gap_manifest.csvlistsexact8missingdates',
            raw_identity_values=q.raw_ISIN_values,required_fields=['session','EQseries','ISIN','unadjustedOHLC','actualvolume','sourcehash','unitbasis'],
            remaining_primary_blocker='Noacceptedhistoricalavailabilityupperbound/contemporaneousversionorrevisionbindingforpriceandvolume',
            acceptable_availability='ActualpriorobservationORdocumentedconservativepublicationboundwithhistoricalsourceversionandrevisionpolicy;originaldownloadtimestampnotintrinsicallyrequired',
            unit_action_scope='Datedidentity/price/volumeunitcontinuityplusdefinedcompleteactionscope;retrospectiveeventexclusionallowedbutnotproofabsence',
            exact_gap_request_rows=int((pd.read_csv(OUT/'pilot_gap_manifest.csv').symbol==symbol).sum()),
            acquisition_route='https://www.nseindia.com/all-reports#cr_equity_archives',
            source_authentication='ZIPintegrity,internaldate/series/ISIN,hash,documentedofficialexportcontext;archiveURLaloneinsufficient',
            no_sector_requirement=True))
    save('minimal_acquisition_manifest.json',dict(scope='16ASSETMETADATAREQUESTSPLUS128EXACTGAPROWS;NOAUTOMATICDOWNLOAD',requests=requests,
        gap_detail='pilot_gap_manifest.csv',provider_recovered_rows=12,remaining_gap_payload_rows=116,
        source_docs='official_documentation_review.json',bulk_downloads_performed=0,new_credentials_requested=False,
        smallest_unblock='Source-specificavailability/revisionboundandunit/actioncontinuityforoneadequatetraining/evaluationinterval,notnecessarilyentire2017–2023history'))
    final=dict(schema_version='AX2_FINAL_SCIENTIFIC_VERDICT_V1',decision='BLOCKED_BY_EXACT_DATA_REQUIREMENTS',
        qualified_pilot_symbols=[],qualified_symbol_dates=0,pilot=list(PILOT),original_gap_rows_40=320,original_gap_rows_pilot=128,
        actual_local_content_recovered_pilot=12,remaining_pilot_content_gaps=116,full_annual_gap_sessions=8,
        B2_trained=False,V1_trained=False,new_market_configurations=0,out_of_sample_decisions=0,B2_rank_IC=None,V1_rank_IC=None,
        paired_incremental_IC=None,uncertainty=None,net_cost_evidence=None,market_models=[],prospective_records=0,
        tests=counts['counts'],source_preservation=protected,
        main_blocker='Historicalavailability/revisionboundforpriceandvolumeanddefinedunit/identity/actionscope;notsectormappingorB49approval',
        next_action='Obtainoneversion-boundhistoricalpilotintervalwithdocumentedavailabilityandunit/actioncontinuity;thenexecutealready-frozenB2vsV1withoutfurthermodelsearch',
        no_alpha_claim=True,no_production_promotion=True)
    save('final_scientific_verdict.json',final)
    table='\n'.join(f"| {q.session} | {q.annual_source_rows} | {q.archived_pilot_recovered_rows} | {q.remaining_pilot_content_gaps} |" for q in diag.itertuples())
    report('AX2_DATA_QUALIFICATION_AND_GAP_DIAGNOSIS.md','AX2 — Real historical recovery and exact pilot qualification',f'''
The predefined16pilot is unchanged: **{', '.join(PILOT)}**. It contains27600raw historical OHLCVrows and27013previously screened exploratory returns over1733canonical2017–2023sessions. No full-NSE/historical-investible membership claim is made. Current point-in-time qualified pilot symbols:0;qualified symbol/session rows:0. `pilot_qualification.csv`records all16names,sourceISINchains,150corporate-action records and5observed identity transitions. Data contents and availability are separate dimensions.

| Exact missing session | Full unfiltered annual source rows | Archived pilot content recovered | Remaining pilot payload gaps |
| --- | ---: | ---: | ---: |
{table}

All8dates are absent from the original annual Parquets across **every symbol and trading series**,not merely the normalized40-stock/EQfilter. The gap therefore predates localAX1ingestion and cannot be explained by these16names'ISINmapping. Annual source hashes/counts are in `annual_gap_search.csv`;the exact128pilot symbol/date rows,neighboring actual observedISINs and required fields are in `pilot_gap_manifest.csv`. A reported sourceISINon adjacent days is not invented as confirmed identity on the missing day.

The archived publisher calendar helper maps NSEtoXBOM. Reproducing that helper with the installed exchange_calendars4.13.2returns non-session for all8dates. This supports an upstream calendar-filter explanation,while original ETLjob logs/runtime version are unavailable:the precise upstream deletion stage remains unproven. `publisher_calendar_reproduction.json`states this limitation. The existing reviewedV2clock retains these live/special sessions;they were not relabeled as holidays. OfficialNSE33746explicitly states Muhurat trading on2017-10-19even though it also lists the normal-session holiday. The2018officialPDFroute was inaccessible once and not retried. No price data or download success follows from a circular/URL.

Most importantly,the root/annual ZIPsearch did not end the investigation. Existing hash-bound Upstoxdaily responses contain18actual missing-day records acrossICICIBANK,INFY,TCS. **12belong to this pilot**:ICICIBANKandINFYon the six missing dates from2019onward. Their exactOHLCVvalues are exported in `recovered_content_ONLY.parquet`,with original response hash,URLand actual2026observation time. TCSis outside the16pilot and is not added. The128pilot payload gaps therefore have12local content recoveries and116remaining;all320original40source gaps remain unchanged in the preserved original dataset. Recovered content was not blindly spliced into a qualified return or volume series.
''')
    report('AX2_AVAILABILITY_UNITS_AND_ACQUISITION.md','AX2 — Smallest remaining evidence requirements','''
The source publisher documents actual share volume and exchange-derived unadjusted OHLC. Current raw row identity is preserved. The source card also says the current-year rollup is rewritten and explicitly notes messy action feeds/stale actionISINs. Neither the annual tables nor corporate-action table supplies historical observed/publication timestamps or source-version/revision evidence. The retained2026Upstoxobservation proves those exact response bytes were available then,not before a2017–2023prediction cutoff.

AX2does **not** demand a ceremonial original-download timestamp for every bar. The qualification function accepts either an actual historical observation OR an independently supported conservative availability upper bound attached to a documented historical source version/revision policy. It refuses to backdate a2026fetch or treat a present-day schedule claim as proof of historical bytes. No requirement for independently certified analytical returns or B49approval was added. Retrospective actions may conservatively exclude intervals as disclosed quality screening;they are not future-known predictor features. Unknown/partial action coverage cannot establish absence or safe volume-unit continuity.

Exact acquisition requests: `minimal_acquisition_manifest.json`has16security/identity/field/scope requests;`pilot_gap_manifest.csv`has128exactdate/name rows,including which12OHLCVcontents are already locally available. A source-specific availability/revision bound plus effective identity/unit/action support over **one adequately long pilot interval** is the smallest remaining gate. Full2017–2023reacquisition is not automatically required. The8missing-day originals are narrow initial payload requests,not sufficient training history by themselves. No dated sectors are required for this volume-only experiment.

Official browser route:[NSE All Reports](https://www.nseindia.com/all-reports#cr_equity_archives),historical Capital Market Equity archive for each exact date. Legacy expected names are in theCSV;inspect actual internal filename,date,EQseries,ISIN,OHLCV,ZIPintegrity andSHA-256. Preserve source/export context and permitted use. A public download link does not establish redistribution/commercial rights;no subscription,credential,email,purchase or bulk fetch was performed. Existing limited publisher/provider private-use evidence remains limited. Official calendar references are documented separately with actual access status.
''')
    report('AX2_B2_V1_FROZEN_EXPERIMENT.md','AX2 — Frozen single volume-feature experiment',f'''
Protocol canonical hash: `{canonical(spec)}`;file/registry byte hashes are in `freeze_receipt.json`. It was frozen before any market fit. Local AX2research registration does not register or approve a prospective production protocol.

B2is a **new re-estimated Ridge**,alpha100fixed,training-only median/missing indicators/standardization and unpenalized intercept. It is not frozenB1. V1uses the **identical** algorithm,dates,names,past-qualified sample and20-session outcomes,with exactly **one** added feature:log(volume_s) minus the median log(volume_s−20…s−1),shifted to the next decision. No price-volume interaction,no sector feature,no state-count search and no parameter tournament. The complete21-slotvolume span must have actual positive integer values and explicit identity/unit/action compatibility. Missing/bad/unit-break data blocks the window;no filling or inverse adjustment.

Fixed16survivor selection is disclosed. Minimum15matched labels/date;190close warmup and126distinct valid training dates;all20outcome intervals explicit/consecutive. For evaluationy,train throughy−3;validationy−2/calibrationy−1are reserved,with no hyperparameter selection there;freeze model fory. Training label endpoints must precede validation start. The same past-qualified volume/base intersection determines both arms before future outcomes are known. Daily overlapping rows are not independent experiments. Exposed2024–2025are excluded and never relabeled pristine.

One primary paired date-average SpearmanICdifference,V1minusB2. Registered uncertainty:2000moving-block resamples,63scheduled-session blocks,seed49,calendarNaNgaps retained;prescheduled20-stride contrast;minimum126scored dates/26nonoverlap dates and fold stability are explicit heuristics. The single planned comparison does not erase earlier project selection exposure. A promising result would still need fresh validation. B1comparison is blocked unless authentic frozen inputs and identical observations are reconstructable. Frozen model weights remain unchanged.
''')
    report('AX2_RESULTS_UNCERTAINTY_AND_COSTS.md','AX2 — Actual experiment status and financial limits','''
**B2trained:NO. V1trained:NO. Historical model fits:0. Market configurations executed:0. Chronological OOSdecisions:0.** B2IC,V1IC,pairedincrementalIC,confidence interval,significance andnet-cost evidence are **null**,not zeros. There is no selected best candidate. `NEW_MARKET_predictions.parquet`is a deliberately empty schema-bearing table. No market-trained model artifact is supplied. Recovered12raw content records do not meet the historical availability/unit scope needed to trigger this experiment.

The exact B2/V1feature and model-fitting path did execute on deterministic **synthetic unit fixtures** across two chronological folds. These tests prove code behavior,matching,purge and repeatability only;they are not historical financial evidence or independent statistical validation. No archived Ridge/XGBoost ICwas relabeled as an AX2result. No HMMfit,newMarkowitzoptimization,profitability comparison,trading simulation or account order was run.

The comparison/evaluation components remain ready for a new evidence-qualified input version. Predicted ranks are not monetary expected returns. Gross/net realized performance,CAGR,Sharpe,drawdown,slippage andcapacity are unavailable. Pure cost-scenario arithmetic is separately tested/reused,not an actual NSEtariff or fill assumption. Original9%-per-stock/10%cash belongs to its frozen methodology and was not changed or applied to a fictional account.
''')
    report('AX2_TEST_AND_ISOLATION_REPORT.md','AX2 — Executed tests and isolated changes',f'''
Focused final tests: **37passed,0failed,0skipped,0xfail** (`targeted_peer_verified.xml/log`). Initial30-case and31-case suites are retained,not pooled. Bounded peer review identified two AX2guard omissions:exact16identity/orderenforcementandstrictISOeffective-datevalidation. Both were repaired in the new AX2code before sealing,with six materially different negative cases. Existing frozen files were untouched. Cases also cover actual12rowrecovery/sourcehashes,8date/allannual absence,exact128pilot requests,source calendar explanation limits,valid conservative publication bounds,cutoff/timezone rejection,unit/identity/action gates,knowncorrectionmonotonicity,one-featurevolume arithmetic,missing21slotwindows,190/126rules,past-only matched eligibility,training-labelpurge,deterministictwofoldRidge andfutureperturbation invariance. No model fit on historical data occurs;ineligible data rejects before estimator construction. Sector andB49approval are not gating dependencies.

Only new`research/rama_x_ax2/`,new`tests/test_rama_x_ax2.py`and this output namespace were written. All original source/data/model/protocol files are read-only inputs. Separate temporary test stores/arrays are used;noaccount/recorder imports or calls in AX2. Source/code/environment hashes are in `implementation_manifest.json`;researchspecificationandregistryareimmutableandrefuseoverwrite. Broader safe/full-suite and independent shared runtime/ledger preservation are coordinator results,not invented here.

Recomputed against the independently captured coordinator before-manifest: **{protected['protected']['matched']}/{protected['protected']['total']}protected previous files** and **{protected['runtime']['matched']}/{protected['runtime']['total']}runtime files** match. Final coordinatorreceipt additionally verifies ledger chain/head,OFFcontrols,model and prior seals after both tracks. TrackBnever repaired candidate6or changed frozenRidge. This passing scope does not make the repository's deliberately vulnerable legacy suites green.
''')
    report('AX2_FINAL_SCIENTIFIC_VERDICT.md','AX2 — BLOCKED BY EXACT DATA REQUIREMENTS',f'''
The predefined16-stock pilot contains27,600raw records,27,013screened retrospective returns,150corporate-action records and five observedISINtransitions. All eight missing dates are absent from the full annual source files across every symbol and trading series. The archived publisher'sXBOMcalendar rule reproduces all eight exclusions with the installed library. This supports an upstream calendar-filter explanation;originalETLjob logs are unavailable,so the exact deletion stage remains unproven.

Twelve real pilotOHLCVrecords were recovered from existing hash-boundUpstoxresponses:ICICIBANKandINFYon six missing dates each. They retain their actual2026observation times. The128pilot gaps therefore include12locally recovered contents and**116remaining payload gaps**. Nothing was spliced into the old return panel or promoted into point-in-time evidence. Exact requests are in `pilot_gap_manifest.csv`and `minimal_acquisition_manifest.json`.

Qualified pilot symbols:**0of16**. Qualified historical symbol/date observations:**0**. B2/V1models trained on market data:**0/0**. ChronologicalOOSdecisions:**0**. B2IC,V1IC,paired incrementalIC,confidence interval and net-cost evidence:**unavailable**. Scientific verdict:**BLOCKED BY EXACT DATA REQUIREMENTS**.

The smallest remaining gate is a source-specific historical availability/revision bound plus supported unit,identity and action scope over one adequately long pilot interval. An actual historical observation**or a documented conservative availability bound**can suffice;an original download timestamp is not intrinsically required. Dated sector mappings,independent-return certification andB49approval are not prerequisites for this volume-only study. Existing lower-trust retrospective research permissions remain unchanged.

**Single next action:**obtain that bounded evidence and the exact missing-day contents,then run the already frozen one-featureB2-versus-V1comparison without expanding the model search. NoHMM,sector or neural extension is launched. No positive or negative volume-alpha conclusion can be drawn from this blocked experiment.

Engineering tests passed**37/37**. All**{protected['protected']['matched']}protected prior files**and**{protected['runtime']['matched']}runtime files**match the coordinator's independent baseline atTrackBpublication. Genuine ledger and accounts are untouched. Synthetic model fits are test fixtures,not historical evidence. No market fit,model promotion,prospective recording or production approval occurred. SeparateRAMA-Rankcandidate7work does not upgradeAX2data or its scientific verdict.
''')
    report('REPRODUCE.md','AX2 — Read-only verification and isolated test reproduction','''
```sh
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pytest -q tests/test_rama_x_ax2.py
```

Use new log destinations rather than overwrite this version's XML/logs. This command reads existing sealed sources and trains only new deterministic synthetic numerical fixtures. No account/order/recorder path is imported or executed by the AX2package. The prepare/report writers are one-shot and refuse occupied outputs;do not rerun them over this version. New evidence requires a separately identified data-bound version,not editing an input receipt or unblocking a flag manually. Shared preservation and final seals are produced only after coordinator verification.
''')

if __name__=='__main__':publish()
