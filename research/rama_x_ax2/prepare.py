"""Inspect pinned local evidence,freeze AX2before any exploratory market fit."""
import zipfile
import numpy as np
import pandas as pd
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from .core import ROOT,OUT,PILOT,GAPS,SUPPORT,read,digest,canonical,save,frame

RAW=ROOT/'research_data/free_sources/v1/normalized/raw_exchange_derived_EQ40.parquet'
ACTIONS=ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet'

def provider_recovery():
    receipt=ROOT/'outputs/b4_2/v2/acquisition.json';items=read(receipt);rows=[];refs=[]
    for record in items:
        if record.get('kind')!='daily' or record.get('status')!='RECEIVED_NOT_CERTIFIED':continue
        p=ROOT/record['path']
        if digest(p)!=record['sha256']:raise ValueError('ARCHIVED_PROVIDER_HASH_CHANGED')
        data=read(p)
        if data.get('status')!='success' or record.get('http_status')!=200:raise ValueError('UNSUCCESSFUL_OLD_SOURCE')
        symbol=record['symbol'];refs.append(record)
        for candle in data['data']['candles']:
            session=pd.Timestamp(candle[0]).strftime('%Y-%m-%d')
            if session not in GAPS:continue
            price=np.asarray(candle[1:5],float);volume=float(candle[5])
            if not np.isfinite(price).all() or (price<=0).any() or price[2]>min(price[0],price[3]) or price[1]<max(price[0],price[3]) or not np.isfinite(volume) or volume<=0 or volume%1:raise ValueError('BAD_RECOVERY_CONTENT')
            rows.append(dict(symbol=symbol,session=session,open=float(price[0]),high=float(price[1]),low=float(price[2]),close=float(price[3]),volume=int(volume),
                source_file=record['path'],source_sha256=record['sha256'],source_url=record['url'],observed_at=record['retrieved_at'],
                in_pilot=symbol in PILOT,recovery_class='AUTHENTIC_ARCHIVED_RESPONSE_CONTENT_NOT_HISTORICAL_PIT_CERTIFICATION',
                price_units_supported=False,volume_units_supported=False,historical_availability_supported=False))
    return pd.DataFrame(rows),refs,digest(receipt)

def local_archive_inventory():
    rows=[]
    for p in sorted(ROOT.glob('*.zip')):
        if 'bhav' not in p.name.lower():continue
        with zipfile.ZipFile(p) as z:
            corrupt=z.testzip();members=z.namelist()
        if corrupt:raise ValueError('LOCAL_ARCHIVE_CORRUPT:'+p.name)
        rows.append(dict(file=p.name,sha256=digest(p),members=members,integrity='PASS',name_matches_any_gap=any(pd.Timestamp(d).strftime('%d%b%Y').upper().lower() in p.name.lower() or d.replace('-','') in p.name for d in GAPS)))
    return rows

def inspect():
    store=FreeSourceStore();returns=store.load_returns(capability=CAPABILITY,as_of='2023-12-31')
    sessions=returns.index;raw=pd.read_parquet(RAW);raw['date']=pd.to_datetime(raw.date)
    actions=pd.read_parquet(ACTIONS);actions['ex_date']=pd.to_datetime(actions.ex_date)
    recovery,refs,rhash=provider_recovery();archives=local_archive_inventory()
    recpilot=recovery[recovery.in_pilot].copy();annual=[];gaps=[];missing=[];stock=[];transitions=[]
    population={r['symbol']:r for r in read(ROOT/'outputs/b4_9/v1/original40_universe.json')}
    for year in range(2017,2024):
        p=ROOT/f'research_data/free_sources/v1/raw/tejhq/nse/year={year}/nse_{year}.parquet'
        allrows=pd.read_parquet(p,columns=['date','symbol','series','isin']);allrows['date']=pd.to_datetime(allrows.date)
        for date in [d for d in GAPS if int(d[:4])==year]:
            q=allrows[allrows.date.eq(pd.Timestamp(date))]
            annual.append(dict(session=date,annual_file=str(p.relative_to(ROOT)),annual_sha256=digest(p),annual_total_rows=len(allrows),
                any_symbol_any_series_rows=len(q),EQ_rows=int(q.series.eq('EQ').sum()),any_symbols=int(q.symbol.nunique())))
    for date in GAPS:
        annualrow=next(q for q in annual if q['session']==date)
        available=recpilot[recpilot.session.eq(date)]
        gaps.append(dict(session=date,annual_source_rows=annualrow['any_symbol_any_series_rows'],normalized40_rows=int(raw.date.eq(pd.Timestamp(date)).sum()),
            missing_original40=40,missing_original16=16,archived_pilot_recovered_rows=len(available),remaining_pilot_content_gaps=16-len(available),
            classification='WHOLE_UPSTREAM_ANNUAL_SNAPSHOT_COVERAGE_GAP_NOT_LOCAL_EQ_FILTER_OR_ISIN_FAILURE',
            cause_boundary='Upstream missing day established;calendar-filter/root-cause plausible from publisher XBOMcode butnot proven by payload absence',
            calendar_disposition='Retain as live/special session per existing current V2clock;do not relabel holiday',
            official_receipt_scope='2017official33746confirmsMuhurat;2023official59124and2020source review already recorded;others retained prior specialcalendar with no new price certificate'))
        for symbol in PILOT:
            q=raw[raw.symbol.eq(symbol)].sort_values('date');before=q[q.date.lt(date)].tail(1);after=q[q.date.gt(date)].head(1)
            rec=available[available.symbol.eq(symbol)]
            missing.append(dict(symbol=symbol,session=date,current_original_key=population[symbol]['instrument_key'],
                prior_observed_session=str(before.date.iloc[0].date()),prior_reported_isin=before['isin'].iloc[0],
                following_observed_session=str(after.date.iloc[0].date()),following_reported_isin=after['isin'].iloc[0],
                historical_gap_isin_confirmed=False,original_raw_missing=True,archive_content_recovered=not rec.empty,
                recovered_source_sha256=None if rec.empty else rec.source_sha256.iloc[0],
                missing_fields='OHLCV,session-final evidence,source historical availability/revision binding,exact-session identity/unit compatibility' if rec.empty else 'Historicalavailability/revisionbinding,exactsessionidentity/unitcompatibility;OHLCVcontentrecovered',
                required_source='OfficialNSECMlegacybhavcopyanddatedidentity/actionscope;sourcecontextandapplicablepermission',
                expected_archive='cm'+pd.Timestamp(date).strftime('%d%b%Y').upper()+'bhav.csv.zip',
                official_route='https://www.nseindia.com/all-reports#cr_equity_archives',
                required_availability='ActualcontemporaneousobservationORdocumentedconservativepublicationupperboundwithhistoricalsourceversion/revisionpolicy',
                usage_rights='PublicdownloadURLdoesnotgrantredistributionorcommercialrights;verifyactualsourcepermissions',
                blocks='Contiguousrollingvolume/returnwindowandpoint-in-timefeatureadmission'))
    for symbol in PILOT:
        q=raw[raw.symbol.eq(symbol)].sort_values('date');asof=q.set_index('date').reindex(sessions);a=actions[actions.symbol.eq(symbol)]
        changed=q['isin'].ne(q['isin'].shift())&q['isin'].shift().notna()
        for _,row in q.loc[changed].iterrows():transitions.append(dict(symbol=symbol,effective_observed_session=str(row.date.date()),new_reported_isin=row['isin'],scope='SOURCE_ROW_TRANSITION_NOT_INDEPENDENT_CORPORATE_CONTINUITY_CERTIFICATION'))
        vol=pd.to_numeric(asof.volume,errors='coerce');good=np.isfinite(vol)&vol.gt(0)&vol.mod(1).eq(0)
        stock.append(dict(symbol=symbol,expected_sessions=len(sessions),actual_raw_rows=len(q),existing_screened_returns=int(returns[symbol].count()),
            actual_positive_integer_volume=int(good.sum()),raw_ISIN_values=';'.join(q['isin'].dropna().unique()),source_identity_changes=int(changed.sum()),
            action_records=len(a),action_type_counts=';'.join(f'{k}:{v}' for k,v in a.type.value_counts().items()),
            recovered_missing_content_rows=int(recpilot.symbol.eq(symbol).sum()),point_in_time_qualified_rows=0,
            primary_blocker='Nohistoricalsourceavailability/versionboundforpriceandvolume;contemporary2026fetchmustnotbebackdated',
            additional_blockers='Effectiveunit/identitycontinuityandcompleteactionscopeunqualified;nosourcefieldscertifyabsence'))
    evidence=read(ROOT/'outputs/rama_x_ax1/v1/data_audit.json')['evidence']
    summary=dict(schema_version='AX2_LOCAL_DATA_QUALIFICATION_V1',pilot=list(PILOT),sessions=len(sessions),expected_pilot_slots=len(PILOT)*len(sessions),
        original_pilot_raw_rows=int(raw.symbol.isin(PILOT).sum()),original40_missing_rows=320,pilot_missing_original_rows=128,
        archived_response_content_rows_all= len(recovery),archived_response_content_rows_pilot=len(recpilot),pilot_content_still_missing=128-len(recpilot),
        new_downloads=0,original_source_files_modified=0,verified_historical_PIT_rows=0,qualified_pilot_symbols=[],qualified_decision_dates=0,
        no_sector_requirement=True,strict_return_certification_required=False,B49approval_required=False,
        existing_lower_trust_capability=CAPABILITY,gate='BLOCKED_HISTORICAL_AVAILABILITY_AND_SCOPE_EVIDENCE',
        historical_availability='Current2026sourceobservationnotanearlierpublicationbound;scheduledEODclaimnotarevision/vintagecontract',
        action_policy='Retrospectiveactionsusedonlyforconservativequalityexclusion,neverasfutureknownpredictivefeatures;absenceorunitcontinuitystillneedsdefinedscope',
        survivor_policy='Predefined16survivingnames,notfullNSEmembershipordelistingcompleteuniverse',
        source_bindings={str(RAW.relative_to(ROOT)):digest(RAW),str(ACTIONS.relative_to(ROOT)):digest(ACTIONS),
            'outputs/nse_a3_5_direct/v2/ingress_receipt.json':digest(store.run/'ingress_receipt.json'),
            'outputs/b4_2/v2/acquisition.json':rhash,
            'outputs/nse_a3_5_direct/v1/publisher_README.md':digest(ROOT/'outputs/nse_a3_5_direct/v1/publisher_README.md'),
            'outputs/nse_a3_5_data_recovery/v1/source_evidence/tej_code_pipeline_holidays.py.txt':digest(ROOT/'outputs/nse_a3_5_data_recovery/v1/source_evidence/tej_code_pipeline_holidays.py.txt')},
        authentic_receipts=refs,local_archives=archives,source_fields=list(raw),action_fields=list(actions),old_evidence=evidence)
    return summary,dict(gap_diagnosis=pd.DataFrame(gaps),annual_gap_search=pd.DataFrame(annual),pilot_gap_manifest=pd.DataFrame(missing),
        recovered_content_ONLY=recpilot,pilot_qualification=pd.DataFrame(stock),observed_identity_transitions=pd.DataFrame(transitions)),returns

def protocol(summary):
    return dict(schema_version='AX2_B2_V1_VOLUME_ABLATION_V1',created_at=__import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(),
        data_audit_sha256=digest(OUT/'data_qualification.json'),pilot=list(PILOT),sample='Fixed16survivorpilot;pasteligibilityonly;minimum15matchedlabels;notcompleteNSEuniverse',
        research_period=['2017-01-01','2023-12-31'],exposed2024_2025='Notinputandnotpristineholdout',input_gate_passed=False,
        minimum_history=126,warmup_closes=190,horizon=20,volume_window=20,ridge_alpha=100,
        features_B2=list(__import__('research.rama_rank.core',fromlist=['FEATURES']).FEATURES),
        added_feature='log(actualvolume_s)-median(log(actualvolume_s-20:s-1));onefeatureonly;all21slotsunit/identity/actioncompatible;shift1decision',
        chronology='For y:trainthroughy-3,validationy-2andcalibrationy-1reserved;fixedalpha100notselectedthere;freezefory;labelendstrictlybeforevalidationstart',
        evaluation_years=[2021,2022,2023],hyperparameter_search_budget=0,preprocessing='Training-onlymedian+missingindicators+standardization;unpenalizedintercept',
        matched_sample='B2andV1usetheintersectionofqualifiedpastbaseline/volumeinputsBEFOREfuturelabels;identical20slotoutcomes;notlabel-selectedbasket',
        benchmarks='B2newrefitnotfrozenB1;B1comparisononlyifexactfaithfulinputsandsharedsamplequalified;otherwiseBLOCKED',
        primary='Paired datewiseSpearman(V1,label)-Spearman(B2,label),>=15names;average-dateICnotpooledstockrows',
        uncertainty='2000moving-blockresamples,63scheduledsessionblocks,seed49;NaNgapsretained;prescheduled20stridecontrast;approximationdisclosed',
        multiplicity='Onepredeclaredprimarycomparison;priorBTP/AX1selectionexposurestilldisclosed;nosearchafterIC',
        promising='Positivepairedmean,95%blockCIlower>0,p<.05,>=126scoreddates,>=26preschedulednonoverlapdates,positive>=2of3years,reasonableinfluence/coveragechecks;freshvalidationstillneeded',
        costs='Noexecutablenetmetricswithoutdatedprice/unit/fill/costevidence;purecostarithmeticnotanNSEtariff',
        stop='FailureofdataqualificationmeansB2/V1notfit;noarbitrarytimestampassignment,price/volumesplicingorHMMsearch',
        source_observation_rule='Directobservationorindependentlysupportedconservativehistoricalavailabilitybound;notrequiredoriginaldownloadtimestamporB49approval',
        sector='NOTREQUIREDANDNOTPARTOFAX2',frozen_reference_unchanged=True,genuine_recorder='OFF_NO_CALLS')

def main():
    summary,frames,_=inspect();save('data_qualification.json',summary)
    for name,d in frames.items():frame(name+('.parquet' if name=='recovered_content_ONLY' else '.csv'),d)
    spec=protocol(summary);save('experiment_specification.json',spec)
    save('experiment_registry.json',dict(schema_version='AX2_REGISTRY_V1',protocol_hash=canonical(spec),
        models=[dict(model=m,kind='NEW_EXPLORATORY_RIDGE_NOT_B1',execution='BLOCKED',trained=False,model_artifact=None,predictions=0) for m in ['B2','V1']],
        immutable=True,local_spec_not_production_registration=True))
    save('freeze_receipt.json',dict(protocol_hash=canonical(spec),protocol_sha256=digest(OUT/'experiment_specification.json'),
        registry_sha256=digest(OUT/'experiment_registry.json'),frozen_before_market_fit=True,market_fits=0))
    save('execution_receipt.json',dict(status='BLOCKED_BY_EXACT_DATA_REQUIREMENTS',B2_trained=False,V1_trained=False,
        market_configurations_executed=0,new_market_predictions=0,out_of_sample_decisions=0,B2_rank_IC=None,V1_rank_IC=None,paired_delta_IC=None,CI95=None,p_value=None,net_cost_evidence=None,
        recovered_content_rows=summary['archived_response_content_rows_pilot'],recovered_content_not_used_to_fit=True,
        source_scoped_primary_blocker='Noacceptedhistoricalavailability/versionbindingforprice/volumethroughcandidatecutoffs;requiredscopeunit/identity/actionevidencealsoincomplete',
        sectors_not_a_blocker=True,no_requirement_for_B49approval=True,no_strict_return_certification_upgrade=True))
    frame('NEW_MARKET_predictions.parquet',pd.DataFrame({name:pd.Series(dtype=dtype) for name,dtype in [('decision','datetime64[ns]'),('symbol','str'),('model','str'),('score','float64')]}))
    print(summary['gate'],summary['archived_response_content_rows_pilot'],'pilot content rows recovered;',summary['pilot_content_still_missing'],'remaining content gaps')

if __name__=='__main__':main()
