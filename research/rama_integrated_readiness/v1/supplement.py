"""Exact content gaps and positive identity facts; no universe selection."""
import pandas as pd
from common import *
from pilot import canonical_window


def main():
    config=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/protocol_config.json')
    calendar=config['permitted_sessions'];sources=[];present=set()
    for p in sorted((ROOT/'research_data/free_sources/v1/raw/tejhq/nse').glob('year=*/*.parquet')):
        sessions=set(pd.to_datetime(pd.read_parquet(p,columns=['date']).date).dt.strftime('%Y-%m-%d'))
        present.update(sessions)
        sources.append(dict(file=str(p.relative_to(ROOT)),sha256=digest(p),observed_sessions=len(sessions)))
    mapping={r['pilot_date']:r for r in read(B/'archived_master_cutoff_mapping.json')}
    qualification=pd.read_csv(B/'pilot_14_date_qualification.csv',keep_default_na=False)
    gaps=[];expanded=[]
    for row in qualification.to_dict('records'):
        day=row['pilot_date'];early=calendar.index(day)<61
        end,window=('',[]) if early else canonical_window(calendar,day)
        missing=sorted(set(window)-present)
        gaps.append(dict(pilot_date=day,information_through=end,required_lookback_slots=60,
            canonical_slots_in_local_scope=len(window),annual_content_slots_present=len(set(window)&present),
            entire_annual_source_sessions_missing=';'.join(missing),prior2017_calendar_required=early,
            prior252_session_scope_complete=calendar.index(day)>=253,
            eight_special_sessions_retained=True,lookback_qualified=False,
            explanation='An absent entire session cannot be replaced with a preceding ordinary day; pilot16 recovery is not all-symbol recovery'))
        blockers=row['exact_missing_evidence'].split(';')
        if early:blockers.append('BEFORE2017_CANONICAL_CALENDAR_AND60_252_SOURCE_SCOPE_MISSING')
        if missing:blockers.append('ALL_SYMBOL_ANNUAL_CONTENT_MISSING_SESSIONS:'+','.join(missing))
        if calendar.index(day)<253:blockers.append('252_SESSION_LOCAL_CONTENT_HISTORY_UNAVAILABLE')
        expanded.append(dict(pilot_date=day,cutoff=row['cutoff'],status='FAIL',verified_dynamic100_members=0,
            archive_capture=mapping[day]['nearest_prior_capture'],capture_age_days=mapping[day]['capture_age_days'],
            archived_exact_bytes_before_cutoff=row['archived_master_bytes_verified_before_cutoff'],
            complete_capture_to_cutoff_status_bridge=False,
            source_manifest='retrieved_source_manifest.json',
            archive_receipt='archived_master_replay_receipts.json',
            action_evidence='positive_action_observations.csv',exit_evidence='exit_document_manifest.json',
            exact_missing_evidence=';'.join(blockers)))
    table(B/'content_window_gap_assessment.csv',gaps)
    table(B/'exact_qualification_blockers_by_date.csv',expanded)
    save(B/'annual_source_scope_receipt.json',dict(files=sources,calendar_sessions=len(calendar),annual_content_sessions=len(present),
        missing_canonical_sessions=sorted(set(calendar)-present),missing_scope_not_imputed=True))
    prior=ROOT/'outputs/rama_x_ax2_official_recovery/v1/dated_split_identity_evidence.csv'
    actions=pd.read_csv(prior,keep_default_na=False)
    rows=[]
    for r in actions.to_dict('records'):
        rows.append(dict(symbol=r['symbol'],effective_ex_date=r['ex_date'],record_date=r['record_date'],
            old_isin=r['old_isin'],new_isin=r['new_isin'],shares_per_old=r['shares_per_old'],dated_source=r['source'],
            document_date=r['document_date'],source_scope=r['scope'],identity_source=r['identity_source'],
            retained_evidence_file=str(prior.relative_to(ROOT)),retained_evidence_sha256=digest(prior),
            complete_universe_action_scope=False,original_broadcast_time_verified=False,
            treatment='SEPARATE_REPORTED_ISIN_AND_SHARE_UNIT_ERAS; NO_CONCATENATION_OR_FACTOR_APPLICATION'))
    table(B/'retained_split_identity_facts.csv',rows)
    print(json.dumps(dict(annual_scope_missing_sessions=sorted(set(calendar)-present),dates_with_global60_session_gaps=sum(bool(r['entire_annual_source_sessions_missing']) for r in gaps))))


if __name__=='__main__':main()
