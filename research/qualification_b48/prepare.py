"""Seal the pre-existing state and prerecord the evidence-only cohort/budget."""
import json
from paper_trading.b3_config import ROOT
from research.dividend_b47.checkpoint import compare,metadata
from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import clock

OUT=ROOT/'outputs/b4_8/v1'

def rank(rows,events):
    partial={r['symbol']:sum(e['symbol']==r['symbol'] and e['verification']=='AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED' for e in events) for r in rows}
    return sorted(rows,key=lambda r:(not r['in_frozen_universe'],not r['numeric_features_at_last_observed_cutoff'],
        len(r['other_actions'])+r['special_dividends'],r['unknown_ex_dates'],
        r['dividend_events']-r['independently_reconciled_dividends'],r['dividend_events'],-partial[r['symbol']],r['symbol']))

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    seal_path=ROOT/'outputs/b4_7/v1/completion_receipt_v2.json';seal=json.loads(seal_path.read_text())['sha256'];assert not compare(seal)['mismatches']
    old=json.loads((ROOT/'outputs/b4_7/v1/before.json').read_text());assert not compare(old['files'])['mismatches']
    files={**old['files'],**seal,str(seal_path.relative_to(ROOT)):digest(seal_path)}
    files.update({str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'outputs/b4_7/v1').rglob('*') if p.is_file()})
    runtime={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'paper_trading/runtime').glob('*') if p.is_file()}
    json_new(OUT/'before.json',dict(recorded_at=clock().isoformat(),files=files,runtime=runtime,env_metadata=metadata(),env_contents_not_hashed=True,b47_seal=compare(seal)))
    rows=rank(json.loads((ROOT/'outputs/b4_7/v1/eligibility_matrix.json').read_text()),json.loads((ROOT/'outputs/b4_7/v1/corporate_actions.json').read_text()));primary=[r['symbol'] for r in rows[:24]]
    plan=dict(schema_version='B48_EVIDENCE_PLAN_V1',recorded_at=clock().isoformat(),prior_manifest_sha256=digest(seal_path),
        selection_rule=['unchanged frozen population','old-cutoff finite features','fewer complex/special events','fewer unknown ex-dates','fewer uncorroborated events','fewer total window events','more already partially corroborated events','symbol alphabetical'],
        no_performance_inputs=True,primary_cohort=primary,expansion_order=[r['symbol'] for r in rows[24:] if r['in_frozen_universe']],
        all40_order=[r['symbol'] for r in rows],fixed_budget=dict(primary_candidates=24,maximum_frozen_candidates=36,official_search_queries=32,official_document_opens=16,official_direct_gets=5,
            upstox_master_calls=1,primary_daily_calls=48,primary_action_calls=24,maximum_additional_expansion_daily_calls=24,maximum_additional_expansion_action_calls=12,
            client_max_attempts_per_call=2,minimum_spacing_seconds=.5,timeout_seconds=12,stop_provider_on=['AUTHENTICATION_REJECTED','ACCESS_DENIED','RATE_LIMITED_STOP','SOURCE_CONFIGURATION_UNAVAILABLE'],
            no_bypass=True,no_credentials_output=True),
        base_cutoff='2026-10-22',latest_expected_completed_session='2026-10-23',next_signal_session='2026-10-26',calendar_policy='Recheck official CM schedule at execution; never use Saturday as a normal session',
        processing_status='B48_EVENT_SCREENED_PROSPECTIVE_V1_DRAFT_NOT_ACTIVATED',minimum_stocks=15,minimum_history=126,recorder='OFF',ledger_writes=False,account_writes=False,
        evidence_standard=dict(scope='exact190-close feature interval, no lifetime absence certificate',identity='dated official ISIN observations plus bounded continuity/structural-action review',
            actions='scoped nonempty provider/official agreement and explicit unresolved/conflict treatment; no formal absence-certificate demand',
            basis='independent raw unit anchor and interval adjustment/return checks, no guessed rescaling',availability='all inputs/reviews observed before preview; original publication vintage not required for new future inference',
            model_training_limitations='Original retrospective vintage/provenance uncertainty remains a disclosure, not newly certified historical performance'))
    json_new(OUT/'evidence_plan.json',plan)
    json_new(OUT/'cohort_selection.json',[dict(rank=i+1,symbol=r['symbol'],selected_primary=r['symbol'] in primary,evidence_fields={k:r[k] for k in ['in_frozen_universe','numeric_features_at_last_observed_cutoff','dividend_events','independently_reconciled_dividends','unknown_ex_dates','other_actions','special_dividends']}) for i,r in enumerate(rows)])
    print(json.dumps(dict(protected=len(files),runtime=len(runtime),primary=primary,expansion=plan['expansion_order']),indent=2))

if __name__=='__main__':main()
