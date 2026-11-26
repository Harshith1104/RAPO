"""Finite original-universe evidence matrix and X4 metric/deployment resolution."""
import json,csv
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from paper_trading.rama_x_deployment import load_components,current_inference,digest
from research.rama_live_hmm_qualification.v1.core import regime_features,frozen_model
from research.qualification_b48.review_v3 import reconstruct

OUT=ROOT/'outputs/rama_live_completion/v1'
def save(name,value):
    with (OUT/name).open('w') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def run():
    prior=ROOT/'outputs/rama_live_hmm_qualification/v1'
    manifest=json.loads((prior/'input_manifest.json').read_text())['sha256']
    for s,h in manifest.items():
        if digest(ROOT/s)!=h:raise ValueError('HMM_SOURCE_CHANGED:'+s)
    req=json.loads((prior/'frozen_HMM_requirements.json').read_text());frozen_model(req['row'])
    reviews={r['symbol']:r for r in json.loads((ROOT/'outputs/b4_8/provenance_closure_v3/forty_stock_evidence_matrix.json').read_text())}
    broad,flags,frames,events,masks,register=reconstruct()
    finalpath=ROOT/'outputs/rama_live_s2_final_qualification/v1/FINAL_QUALIFIED_RETURNS.csv'
    final=pd.read_csv(finalpath,index_col=0,parse_dates=True);universe=req['original_universe']
    # Prefix dates are calendar-review candidates, never asserted trading sessions.
    prefix=pd.date_range('2024-01-01','2024-05-01',freq='D')
    dates=prefix.union(final.index);basis=pd.DataFrame(np.nan,index=dates,columns=universe)
    provenance={};inventory=[]
    for s in universe:
        if s in final:
            basis.loc[final.index,s]=final[s];provenance[s]=str(finalpath.relative_to(ROOT))
        elif reviews[s]['data_qualified']:
            ix=dates.intersection(broad.index);basis.loc[ix,s]=broad.loc[ix,s]
            provenance[s]='outputs/b4_8/provenance_closure_v3/completion_receipt.json'
        else:provenance[s]=''
        inventory.append(dict(symbol=s,current_eligible=bool(pd.notna(basis.loc['2026-10-30',s])),
            missing_return_dates=int(basis.loc[final.index,s].isna().sum()),prior_blockers=reviews[s]['blockers'],
            basis_scope='RAW_UNADJUSTED_SCREENED_ACTION_AND_FOLLOWING_INTERVALS_MASKED'))
    rows=[]
    for d in dates:
        for s in universe:
            admitted=pd.notna(basis.at[d,s]);calendar=d not in prefix
            if admitted:reason='ADMITTED_SCOPED_RETURN';action='Retain original source and screening masks.'
            elif not calendar:reason='CONTINUATION_CALENDAR_AND_RETURN_BASIS_UNQUALIFIED';action='Supply actual NSE calendar and source-bound original-universe return/identity/action/price-basis evidence after 29Dec2023; calendar candidates include nontrading days.'
            elif s in final:reason='SOURCE_ACTION_OR_ENDPOINT_RETURN_MASK';action='Supply compatible endpoint/action evidence; preserve intentional masks unless independently resolved.'
            else:reason='OUTSIDE_INDEPENDENT_IDENTITY_ACTION_PRICE_BASIS_SCOPE';action='Extend source-qualified raw histories plus exhaustive action/identity/adjustment scope to this date; raw candles alone insufficient.'
            rows.append(dict(date=str(d.date()),symbol=s,date_kind='EXISTING_SUFFIX_SOURCE_DATE' if calendar else 'CALENDAR_REVIEW_CANDIDATE_NOT_ASSERTED_SESSION',
                eligible_return=bool(admitted),value=basis.at[d,s] if admitted else None,
                classification='RESOLVED_BY_ADMISSIBLE_EVIDENCE' if admitted else 'BLOCKED_PENDING_EXTERNAL_SOURCE',
                reason=reason,source=provenance[s] if admitted else '',source_sha256=digest(ROOT/provenance[s]) if admitted else '',
                external_action=action))
    pd.DataFrame(rows).to_csv(OUT/'HMM_30_STOCK_ELIGIBILITY.csv',index=False)
    pd.DataFrame([r for r in rows if not r['eligible_return']]).to_csv(OUT/'HMM_UNRESOLVED_STOCK_DATES.csv',index=False)
    basis.to_csv(OUT/'HMM_SCOPED_RETURN_BASIS.csv')
    counts=basis.count(axis=1);features=regime_features(basis)
    risk=final.dropna().index
    daily=pd.DataFrame(dict(date=dates.strftime('%Y-%m-%d'),admitted=counts,additional_at_least=(30-counts).clip(lower=0),feature_complete=features.notna().all(axis=1)))
    daily.to_csv(OUT/'HMM_DATE_DEFICITS.csv',index=False)
    save('hmm_resolution.json',dict(status='BLOCKED_PENDING_EXTERNAL_SOURCE',original_universe=universe,
        current_qualified=int(counts.loc['2026-10-30']),minimum=30,minimum_additional_current=30-int(counts.loc['2026-10-30']),
        current_extension_candidates=[r['symbol'] for r in inventory if not r['current_eligible']],inventory=inventory,
        risk_rows=len(risk),risk_rows_lacking30=int((counts.loc[risk]<30).sum()),
        calendar_review_dates=len(prefix),matrix_rows=len(rows),unresolved_rows=sum(not r['eligible_return'] for r in rows),
        prefix_is_not_invented_trading_clock=True,model_file=req['model_file'],model_sha256=req['model_file_sha256'],
        selected_row_sha256=req['selected_row_sha256'],current_filter_calls=0,current_S3_solves=0,
        probabilities=None,S3_weights=None,feature_order=req['feature_names'],
        minimum_set_policy='At least 15 additional eligible names at cutoff; per-date deficits in HMM_DATE_DEFICITS.csv. Use all qualified available original36 names, never select a convenient best30.',
        independent_risk_reduction='NOT_ESTABLISHED',source_hashes=manifest))
    bundle=load_components();verdict=current_inference(bundle,None,dict(status='UNQUALIFIED'))
    metrics=pd.read_csv(ROOT/'outputs/b4_2/v2/forecast_date_metrics.csv',float_precision='round_trip');summary=pd.read_csv(ROOT/'outputs/b4_2/v2/forecast_summary.csv',float_precision='round_trip')
    base=metrics[metrics.model.eq('B4')].set_index('decision');checks=[]
    for r in summary.to_dict('records'):
        v=metrics[metrics.model.eq(r['model'])].set_index('decision');paired=v.join(base[['mse']],rsuffix='_B4',how='inner')
        mean=float(v.mse.mean())
        if not np.isclose(mean,r['mse'],rtol=0,atol=1e-18):raise ValueError('MSE_SUMMARY_MISMATCH')
        checks.append(dict(model=r['model'],dates=len(v),mse=mean,mse_bp_squared=mean*1e8,
            paired_B4_dates=len(paired),paired_delta_bp_squared=float((paired.mse-paired.mse_B4).mean()*1e8),
            equal_daily_loss_to_B4=bool(len(v)==len(base) and np.array_equal(v.mse.to_numpy(),base.mse.to_numpy())),
            summary_denominator='Equal-weight mean over date-level MSE; each date averages squared residual-return error over n common eligible stocks (n>=15).'))
    save('rama_x_metric_validation.json',dict(source='outputs/b4_2/v2/forecast_date_metrics.csv',sha256=digest(ROOT/'outputs/b4_2/v2/forecast_date_metrics.csv'),
        units='squared decimal daily residual returns; multiply by 1e8 for bp²',rows=checks,
        lower_is_better=True,no_realized_performance=True))
    save('rama_x_resolution.json',dict(**verdict,components=bundle,
        scientific_tests=json.loads((ROOT/'outputs/b4_2/v2/hypothesis_tests.json').read_text()),
        current_compatible_universe='15 scoped S2 returns are reusable only within their original basis; inadequate for original36 residual market proxy >=30 and current HMM path.',
        median_missing_is_serialization_requirement=True,median_recovery='No new fit needed in principle: recompute the exact stored calibration control median from its original 2022 rows and valid mask, verify historical replay, then independent review. No median guessed here.',
        inactive_five_session_revision_activated=False,orders=0))
    print(json.dumps(dict(matrix_rows=len(rows),unresolved_rows=sum(not r['eligible_return'] for r in rows),HMM=verdict['source_status'],X4=verdict['status'])))

if __name__=='__main__':run()
