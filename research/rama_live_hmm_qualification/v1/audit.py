"""Audit exact HMM basis and reuse admitted S2/older broader evidence offline."""
import json
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from .core import ROOT,OUT,S2,read,save,now,digest,row_hash,frozen_model,regime_features,observation_admission


def main():
    from research.qualification_b48.review_v3 import reconstruct
    s2=read(S2/'CURRENT_S2_CALCULATION.json');receipt=read(S2/'S2_CALCULATION_RECEIPT.json')
    if any(digest(ROOT/p)!=h for p,h in receipt['sha256'].items()):raise ValueError('QUALIFIED_S2_RECEIPT_CHANGED')
    rank=read(ROOT/'outputs/rama_live_cutoff_extension/v1/current_ridge_result.json')
    if list(s2['weights'])!=rank['eligible_symbols']or s2['rank_model_hash']!=rank['model_hash']:raise ValueError('S2_RANK_IDENTITY_ORDER_CHANGED')
    if abs(sum(s2['weights'].values())-.9)>1e-7 or max(s2['weights'].values())>.10000001:raise ValueError('S2_CONSTRAINTS_CHANGED')
    raw=ROOT/'outputs/b4_3/v2/hmm_diagnostics.json';row=next(r for r in read(raw)if r['fold']==2023 and r['states']==2)
    frozen_model(row)
    original=pd.read_parquet(ROOT/'outputs/b4_3/v2/screened_returns.parquet');universe=list(original.columns)
    broad,flags,frames,events,masks,register=reconstruct()
    reviews={r['symbol']:r for r in read(ROOT/'outputs/b4_8/provenance_closure_v3/forty_stock_evidence_matrix.json')}
    final=pd.read_csv(S2/'FINAL_QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    # No invented older/newer support for the broader33-name preview. Its
    # original scope and event/identity masks remain binding.
    basis=pd.DataFrame(np.nan,index=final.index,columns=universe)
    inventory=[]
    for symbol in universe:
        parent=reviews[symbol]
        if symbol in final.columns:
            basis[symbol]=final[symbol]
            scope=['2024-05-02','2026-10-30'];status='QUALIFIED_S2_CURRENT_HISTORY'
        elif parent['data_qualified']:
            overlap=basis.index.intersection(broad.index)
            basis.loc[overlap,symbol]=broad.loc[overlap,symbol]
            scope=['2026-01-16','2026-10-23'];status='QUALIFIED_ONLY_PRIOR_B48_SCOPE'
        else:scope=None;status='PRIOR_IDENTITY_OR_BASIS_UNQUALIFIED'
        inventory.append(dict(symbol=symbol,status=status,scope=scope,
            current_cutoff_valid=bool(pd.notna(basis.loc['2026-10-30',symbol])),
            qualified_returns_in_retained_suffix=int(basis[symbol].count()),
            original_frozen_universe=True,prior_data_qualified=parent['data_qualified'],
            prior_blockers=parent['blockers'],current_S2_investment_member=symbol in final.columns,
            source_claim='S2final receipt'if symbol in final.columns else'B48 V3 exact prior scope only'))
    filtered_path=ROOT/'outputs/b4_3/v2/hmm2_2023_filtered.csv';old_filtered=pd.read_csv(filtered_path)
    terminal=old_filtered.iloc[-1]
    continuity=dict(admitted_full_clock=False,qualified_observation_path=False,
        conditional_history_state_weights_qualified=False,feature_basis_compatible=False,
        archived_same_model_terminal_exists=True,terminal_session=str(terminal['session']),
        terminal_model_hash=row_hash(row),terminal_probabilities_replayed_as_current=False,
        uncovered_clock_prefix=['2024-01-01','2024-05-01'],
        missing_continuation='Original same-model path after29Dec2023 through30Oct2026; neither missing history nor unsupported observations can be silently treated as genuine missing emissions')
    admission=observation_admission(basis,universe,'2026-10-30',continuity)
    feature=regime_features(basis)
    counts=basis.count(axis=1)
    table=pd.DataFrame(dict(session=basis.index.strftime('%Y-%m-%d'),qualified_stock_returns=counts.to_numpy(),
        meets30=counts.ge(30).to_numpy(),complete_HMM_features=feature.notna().all(axis=1).to_numpy()))
    table.to_csv(OUT/'THIRTY_STOCK_DATE_COVERAGE.csv',index=False)
    pd.DataFrame(inventory).to_csv(OUT/'STOCK_SCOPE_INVENTORY.csv',index=False)
    save('stock_scope_inventory.json',inventory)
    save('frozen_HMM_requirements.json',dict(model_file=str(raw.relative_to(ROOT)),model_file_sha256=digest(raw),
        selected_row_sha256=row_hash(row),row=row,feature_names=['market_return','log_vol20','dispersion'],
        original_universe=universe,minimum_cross_section=30,
        population_rule='All available qualified returns in original36-name universe, not a selected best30 subset',
        scaler_fit='Original complete contiguous training runs only; no new fit',
        feature_statistics='Pandas sample standard deviation(ddof1);20consecutive finite market means required for logvol20',
        inference_policy='Forward Gaussian update; marginalize observed dimensions, transition-only for genuine known missing emissions; no reset at dataset gap',
        initial_prior='Stored startprob at first training session, no preceding transition',
        continuation=continuity,
        state_order='Arrays already stored in training-logvolatility order; do not apply permutation twice',
        forecast_horizon='filtered cutoff probability@transition once for next session; pilot two-step outcome moments not S3 covariance horizon',
        conditional_minimum_rows=126,state_mass_and_effective_minimum=50,prior_rows=126,
        frozen_training_minimum500_not_new_training_permission=True,
        anchor='Frozen optimizer recomputes minimum-variance reference from supplied covariance; confound retained',
        forbidden_substitutes=['15-stock feature proxy','stationary-state restart','archived2023probability as current','unqualified gaps forced to NaN','new HMMfit']))
    save('observation_admission.json',admission|dict(suffix_dates=len(basis),
        max_supported_names_in_suffix=int(counts.max()),prior_broad_scope_supported_names=sum(r['data_qualified']for r in reviews.values()),
        newly_requested_Upstox_observations=0,new_provider_requests=0,credentials_read=False,
        frozen_universe_names_needing_current_extension=[r['symbol']for r in inventory if not r['current_cutoff_valid']],
        required_additional_current_names_at_least=30-int(counts.loc['2026-10-30']),
        note='Saved33-name prior evidence is reused, but original feature population is not qualified through current cutoff or over full537risk dates'))
    # Last5session cutoff failures and the risk-date source shortage are enough
    # to stop: fetching only fresh cutoff bars cannot qualify the missing path.
    history=final.dropna()
    ready_on_risk=counts.reindex(history.index).ge(30)
    save('risk_date_state_admission.json',dict(required_S2_covariance_rows=len(history),
        earliest_required_risk_date=str(history.index.min().date()),latest_required_risk_date=str(history.index.max().date()),
        risk_dates_with_at_least30_currently_admitted_returns=int(ready_on_risk.sum()),
        risk_dates_lacking30=int((~ready_on_risk).sum()),causal_state_weights_qualified=0,
        full_feature_sequence_required=True,probabilities=None,covariance=None))
    save('acquisition_decision.json',dict(recorded_at=now(),requests=0,credentials_read=False,
        decision='NO_SPECULATIVE_COHORT_EXPANSION',
        existing_source_permission='Saved private read-only scopes retained; no permission change or new licence inferred',
        reason='At least15more current names plus original-universe historical action/identity/basis coverage, full same-model clock and qualified filtering path are needed. Current-only bounded GETs cannot solve this; do not spend source budget acquiring candles that cannot pass the independent gates.',
        exact_next_evidence='Source-bound original36-name return/feature sequence after29Dec2023 with explicit calendar and action/identity/basis coverage through30Oct2026; >=30 valid names where features observed, genuine gaps explicitly evidenced; matching state weights on537S2risk dates',
        normal_official_bulk_automation_rights_assumed=False,unattended_collection=False))
    payload=dict(schema='CURRENT_HMM_QUALIFICATION_V1',audited_at=now(),mode='SHADOW_ONLY',cutoff=rank['cutoff'],signal_session=rank['signal_session'],
        rank=dict(status='ADMITTED_SAVED_RANK',scores=rank['scores'],inference_at=rank['evaluated_at'],model_hash=rank['model_hash']),
        s2=dict(status='QUALIFIED_SAVED_SHADOW_TARGET',weights=s2['weights'],cash=s2['cash'],mu=s2['mu'],
            risk_daily=s2['risk_daily'],expected_daily_active_return=s2['expected_daily_active_return'],
            computed_at=s2['actual_computation_start'],input_covariance_rows=537,source_receipt_sha256=digest(S2/'S2_CALCULATION_RECEIPT.json')),
        hmm=dict(status='BLOCKED',admission=admission,filtered_probabilities=None,next_session_probabilities=None,
            model_hash=row_hash(row),model_parameter_cutoff='2022-12-31',filter_calls=0,
            required_cross_section=30,current_qualified_names=int(counts.loc['2026-10-30']),original_universe=36,
            cause='Original market observation basis and same-model causal path unqualified'),
        s3=dict(status='BLOCKED',weights=None,cash=None,covariance=None,expected_daily_active_return=None,risk_daily=None,optimizer_calls=0),
        comparison=dict(status='NOT_ESTIMABLE',L1=None,one_way=None,plain_risk_S2=s2['risk_daily'],plain_risk_S3=None,
            HMM_risk_S2=None,HMM_risk_S3=None,concentration_difference=None,expected_return_difference=None,
            anchor_confounded_if_following_frozen_method=True,reason='S3weights and conditioned covariance unavailable; missing differences are not zero'),
        controls=dict(recorder='OFF',candidate9='INACTIVE',ledger_events=47,genuine_predictions=0,genuine_outcomes=0,
            new_Upstox_requests=0,new_Rank_inference=0,HMM_fits=0,new_S2_solves=0,S3_solves=0,virtual_orders=0,brokerage_orders=0,automatic_evaluation=False),
        readiness=dict(supervised_virtual_paper='SEPARATE_EXECUTION_PREREQUISITES_AND_UNCHANGED20_PERCENT_GUARD',
            RAMA_X='SOURCE_PERMISSION_AND_SCIENTIFIC_DESIGN_UNCHANGED; no alpha/promotion',independent_HMM_benefit='NOT_ESTABLISHED'))
    save('qualification_payload.json',payload)
    paths=[S2/'completion_receipt.json',S2/'S2_CALCULATION_RECEIPT.json',S2/'CURRENT_S2_CALCULATION.json',S2/'FINAL_QUALIFIED_RETURNS.csv',
        raw,filtered_path,ROOT/'outputs/b4_3/v2/screened_returns.parquet',ROOT/'outputs/b4_3/v2/risk_preregistration.json',
        ROOT/'research/rama_rank/risk.py',ROOT/'research/b4/pilot.py',ROOT/'research/nse_alpha_repair/filtering.py',
        ROOT/'outputs/b4_8/provenance_closure_v3/completion_receipt.json',ROOT/'outputs/b4_8/provenance_closure_v3/forty_stock_evidence_matrix.json',
        ROOT/'outputs/btp_hmm_markowitz_contribution/v1/HMM_CONTRIBUTION_VERDICT.md']
    save('input_manifest.json',dict(sha256={str(p.relative_to(ROOT)):digest(p)for p in paths}))
    print(json.dumps(dict(HMM=admission['status'],current_names=admission['cutoff_valid_stocks'],dates30=admission['dates_at_least30'],
        complete_feature_dates=admission['complete_feature_dates'],new_source_requests=0,S3_computed=False)))


if __name__=='__main__':main()
