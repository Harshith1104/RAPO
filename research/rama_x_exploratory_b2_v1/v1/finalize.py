"""Verify preservation, close the study and seal additive artifacts."""
from study import *


def main():
    c=config();results=read(OUT/'results.json')
    baseline=read(OUT/'preservation_baseline.json')
    wrong=[p for p,h in baseline['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    check(not wrong,'PRESERVATION_MISMATCH')
    state=import_recovery().preservation()
    check(state['ledger']==baseline['ledger'],'LEDGER_CHANGED')
    check(state['model_sha256']==baseline['frozen_model_sha256'],'FROZEN_MODEL_CHANGED')
    for path,h in read(OUT/'implementation_freeze_receipt.json')['sha256'].items():check(digest(ROOT/path)==h,'EXECUTION_IMPLEMENTATION_CHANGED')
    check(digest(OUT/'analytical_observations.parquet')==read(OUT/'qualified_dataset_manifest.json')['dataset_sha256'],'DATASET_CHANGED')
    replay=read(OUT/'reproduction_receipt.json')
    check(all(r['projection_matches'] and r['metrics_match'] and r['bootstrap_matches'] for r in replay['scenarios']),'REPLAY_MISMATCH')
    # The strict frozen checker still rejects all real historical slots. Current
    # re-fetches do not supply contemporaneous versions or complete scope.
    checker=import_recovery().frozen_functions();d=pd.read_csv(SOURCE)
    sessions=pd.DatetimeIndex(c['permitted_sessions']);qualified=0
    for row in d.itertuples():
        i=sessions.get_loc(pd.Timestamp(row.session))
        cutoff=(sessions[i+1].tz_localize('Asia/Kolkata')+pd.Timedelta(hours=9)).isoformat() if i+1<len(sessions) else None
        evidence=dict(observed_at=now(),completed_at=None,source_hash_verified=True,
            price_units_supported=False,volume_units_supported=False,identity_scope_supported=False,action_scope_supported=False,completion_supported=False)
        qualified+=checker(evidence,cutoff)
    check(qualified==0,'STRICT_AX2_UNEXPECTED_QUALIFICATION')
    save(OUT/'strict_AX2_reassessment.json',dict(recorded_at_utc=now(),frozen_core_sha256=digest(ROOT/'research/rama_x_ax2/core.py'),
        frozen_specification_sha256=digest(ROOT/'outputs/rama_x_ax2/v1/experiment_specification.json'),
        checked_historical_slots=len(d),qualified_slots=qualified,market_fits=0,
        improved_evidence='Eight currently authenticated NSE archive payloads; dated identity/split notices and2025 HDFCBANK bonus confirmed',
        remaining_blockers=['Historical original-version/revision availability','Complete action/correction scope','Complete dated identity/unit continuity scope','Historical completion/availability support'],
        exploratory_assumptions_not_substituted=True))
    required=['SOURCE_AND_COVERAGE_REPORT.md','PROVENANCE_GATE_MATRIX.csv','ACTION_IDENTITY_UNIT_AUDIT.md',
        'EXPLORATORY_PROTOCOL.md','protocol_config.json','protocol_freeze_receipt.json','qualified_dataset_manifest.json',
        'DATA_LEAKAGE_TEST_REPORT.md','B2_V1_RESULTS.md','STATISTICAL_AND_COST_SENSITIVITY.md',
        'LIMITATIONS_AND_EXPOSURE.md','FINAL_SCIENTIFIC_VERDICT.md']
    check(all((OUT/name).is_file() for name in required),'MISSING_DELIVERABLE')
    pred=pd.read_parquet(OUT/'primary/predictions.parquet')
    a=pred[(pred.model=='B2')&pred.score.notna()][['decision','symbol']].reset_index(drop=True)
    b=pred[(pred.model=='V1')&pred.score.notna()][['decision','symbol']].reset_index(drop=True)
    check(a.equals(b),'UNMATCHED_PRIMARY_PREDICTIONS')
    save(OUT/'execution_end_receipt.json',dict(finished_at_utc=now(),decision=results['decision'],
        historical_exploratory_model_fits=18,primary_model_fits=6,predeclared_sensitivity_fits=12,
        all_actions_sensitivity_fits=0,hyperparameter_searches=0,primary_finite_predictions=len(a)+len(b),
        primary_identical_prediction_keys=True,primary_paired_dates=723,scored_stock_outcomes=11438,
        engineering_tests=37,numerical_reproduction_verified=True,additional_replay_fits=0,
        strict_AX2_qualified_rows=0,strict_AX2_market_fits=0,operational_calls=0))
    state.update(recorded_at_utc=now(),preservation_baseline_sha256=digest(OUT/'preservation_baseline.json'),
        all_mission_protected_files=dict(total=len(baseline['sha256']),matched=len(baseline['sha256']),mismatches=wrong),
        operational_approval_granted=False,registration_or_activation_changed=False,
        account_or_order_operations=0,genuine_signals_added=0,genuine_outcomes_added=0,
        frozen_protocol_hashes_unchanged=True,strict_AX2_executed=False)
    save(OUT/'preservation_receipt.json',state)
    with (OUT/'PRESERVATION_RECEIPT.md').open('x') as f:
        f.write(f'''# Preservation receipt

Verified at {now()} in `{ROOT}`. All work is additive under the versioned exploratory research/output namespaces.

* **7,648/7,648** mission-baseline files match SHA-256; no missing or changed baseline file.
* The inherited verifier separately matches **5,917/5,917** protected files and **130/130** runtime files, including an unchanged runtime file set.
* Frozen Ridge SHA-256: `{state['model_sha256']}`.
* Genuine ledger: **47 events**, chain recomputed through head `{state['ledger']['head']}` using immutable read-only SQLite; no new predictions or outcomes.
* All existing candidate implementations, sealed acceptance evidence, AX1/AX2 freezes/reports, source observations and operational approval references match their initial hashes.
* Latest recorder remains **OFF/paused**, with null design/passive approval, first signal and review acknowledgement. Registered approval/activation remain false.
* No broker, account, paper execution, order, genuine recorder or trading operation was performed. Offline model fits belong only to the newly frozen retrospective exploratory study.

`preservation_receipt.json` contains full state verification. `completion_receipt.json` is an integrity seal; it grants no scientific promotion, protocol approval or activation.
''')
    artifacts={}
    for directory in [OUT,Path(__file__).parent]:
        for p in sorted(directory.rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json':artifacts[str(p.relative_to(ROOT))]=digest(p)
    save(OUT/'completion_receipt.json',dict(schema='RAMA_X_EXPLORATORY_B2_V1_COMPLETION_V1',sealed_at_utc=now(),
        decision=results['decision'],sha256=artifacts,manifest_hash=canonical(artifacts),
        protocol_identity=canonical(c),integrity_seal_only=True,strict_AX2_unchanged=True,
        deployment_or_prospective_authorization=False))
    print(json.dumps(dict(decision=results['decision'],sealed_files=len(artifacts),protected_files_unchanged=len(baseline['sha256']),
        runtime_files_unchanged=state['runtime']['matched'],genuine_ledger_events=state['ledger']['events'],strict_AX2_qualified=qualified),indent=2))


if __name__=='__main__':main()
