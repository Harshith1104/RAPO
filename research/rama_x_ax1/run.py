"""Bounded AX1 execution: real-data audit/reproduction; no fit through failed gate."""
import pandas as pd
from .integrity import ROOT,OUT,read,digest,canonical,write_json,write_frame
from .qualification import require_inputs,archived_metrics


def validate_spec():
    receipt=read(OUT/'protocol_freeze_receipt.json');spec=read(OUT/'research_protocol.json')
    if digest(OUT/'research_protocol.json')!=receipt['protocol_file_sha256'] or canonical(spec)!=receipt['protocol_hash']:raise ValueError('FROZEN_AX1_SPEC_CHANGED')
    if digest(OUT/'experiment_registry.json')!=receipt['registry_sha256']:raise ValueError('FROZEN_REGISTRY_CHANGED')
    if digest(OUT/'data_audit.json')!=spec['input_audit_sha256']:raise ValueError('AX1_INPUT_AUDIT_CHANGED')
    return spec


def execution_gate(audit):
    result={}
    for name,needs_sector,needs_volume in [('B0',False,False),('B1',False,False),('B2',False,False),('C1',True,False),('C_VOLUME_ONLY',False,True),('C2',True,True)]:
        try:require_inputs(audit['evidence'],sector=needs_sector,volume=needs_volume)
        except PermissionError as error:result[name]=dict(status='BLOCKED',reason=str(error),fit_allowed=False)
        else:result[name]=dict(status='INPUT_GATE_PASSED',fit_allowed=True)
    return result


def execute():
    spec=validate_spec();audit=read(OUT/'data_audit.json');gates=execution_gate(audit)
    if any(v['fit_allowed'] for v in gates.values()):
        # V1was frozen with zero qualified observations. New evidence requires a
        # new immutable version,not silent reuse of this blocked input binding.
        raise ValueError('NEW_QUALIFIED_INPUTS_REQUIRE_NEW_VERSIONED_AX1_RUN')
    archive,metrics=archived_metrics()
    expected={'ridge':.0495663359691228,'xgb':.0157487456627259}
    for model,value in expected.items():
        if abs(archive['mean_rank_IC'][model]-value)>1e-12:raise ValueError('ARCHIVED_METRIC_REPRODUCTION_MISMATCH')
    write_json(OUT/'archived_result_reproduction.json',archive);write_frame(OUT/'archived_date_IC.csv',metrics)
    # Schema-bearing empties distinguish no executed experiment from zeros.
    predictions=pd.DataFrame(dict(decision=pd.Series(dtype='datetime64[ns]'),symbol=pd.Series(dtype='str'),
        model=pd.Series(dtype='str'),forecast=pd.Series(dtype='float64'),trained_through=pd.Series(dtype='datetime64[ns]'),
        scope=pd.Series(dtype='str')))
    write_frame(OUT/'AX1_NEW_predictions.parquet',predictions)
    write_json(OUT/'execution_receipt.json',dict(schema_version='AX1_EXECUTION_V1',protocol_hash=canonical(spec),
        data_gate=gates,market_model_fits=0,market_configurations_executed=0,new_market_forecasts=0,
        qualified_OOS_dates=0,primary_IC=None,paired_incremental_IC=None,statistical_uncertainty=None,
        model_artifacts=[],secondary_HMM_fits=0,reliability_market_fits=0,net_cost_performance=None,
        risk_allocation_run=False,archive_reproduction_only=True,archived_score_rows_reused_for_check=104250,
        decision='INCONCLUSIVE',execution_status='BLOCKED_REQUIRED_DATA',
        independent_return_certification_upgrades=0,prospective_recorder_calls=0,account_or_order_calls=0))
    original=read(ROOT/'outputs/b4_9_6/v1/new_findings.json');backlog=[]
    suggestions={
        'B496-N01':('Bind composite finality to every consumed receipt/version and explicitly distinguish static support from current endorsement',
            'Late history,prediction/outcome,timezone/equal-time and commit races reject without scientific event;valid earlier histories still work',[]),
        'B496-N02':('Preserve source-bound valid positive events individually despite other unsupported entries and gaps',
            'Mixed Dividend/unknown-action/same-symbol gap permanently invalidates;later incomplete/clean review cannot silently restore matched metrics',['B496-N01']),
        'B496-N03':('Make batch cached responses explicitly historical or check each current dependency/invalidation before returning accepted results',
            'Cached batch after known correction has no unmarked current metrics;no duplicate observations',['B496-N02']),
        'B496-N04':('Use a truthful unknown/present state after ambiguous intent commit;read recovery when permitted',
            'ACKloss never asserts intent absent when persisted;retry recovers exact operation once',[]),
        'B496-N05':('Atomic/robust namespace initialization and typed fail-closed handling around every initial intent read/write',
            'Deterministic DDL/namespace race yields durable attribution or explicit unresolved state,no bare exception,no duplicate cross-section',['B496-N04'])}
    for issue in original:
        repair,test,depends=suggestions[issue['id']]
        backlog.append(dict(id=issue['id'],severity=issue['severity'],defect=issue['title'],affected_path=issue['code'],
            reproduction_cases=issue['cases'],existing_evidence_sha256=digest(ROOT/'outputs/b4_9_6/v1/new_findings.json'),
            scientific_or_operational_consequence=issue['consequence'],potential_minimal_repair=repair,
            acceptance_criteria=test,dependencies=depends,disposition='OPEN_UNREPAIRED_NOT_PART_OF_AX1_IMPLEMENTATION',activation_impact='BLOCKS_B49ACTIVATION'))
    write_json(OUT/'rama_rank_stabilization_backlog.json',dict(scope='BOUNDED_BACKLOG_ONLY_NO_B497START',items=backlog))
    write_json(OUT/'comparison_bridge.json',dict(
        B1_vs_prior_Ridge='NOT_IDENTICAL:single frozen2023artifact versus year-specific2021/2022/2023fits;archive ICnot a new B1score',
        B1_vs_AX1='BLOCKED:exact original feature/weight interface implemented,but no AX1PIT-qualified input dates',
        B2_vs_C1_C2='BLOCKED:must share dates,universe,label,training algorithm,and sample;feature blocks only differences',
        prior_RAMA_X_vs_RAMA_Rank='NOT_COMPARABLE:one-session beta-residual versus20-session price-return labels;40versus36stock scope;different splits',
        AX1_R_models='New matched20-session ranking experiments,not retroactive reinterpretations of old one-session results;not executed',
        existing_2026_preview='Stored,current-window research preview;not2017–2023PIT certification or fresh AX1validation',
        publication='Retrospective source receipt2026cannot be reassigned to2017–2023decision timestamps',
        old_results_and_protocols_unchanged=True))


if __name__=='__main__':execute()
