"""Immutable AX1 specification; scientific defaults fixed before any market fit."""
from datetime import datetime,timezone
from .integrity import ROOT,OUT,read,digest,canonical,write_json,write_frame
from .qualification import inspect_data


def specification(audit):
    return dict(schema_version='AX1_RESEARCH_SPEC_V1',created_at=datetime.now(timezone.utc).isoformat(),
        scope='ISOLATED_EXPLORATORY_PREDICTIVE_RESEARCH_NO_PROSPECTIVE_RECORDS_NO_ORDERS',
        input_audit_sha256=digest(OUT/'data_audit.json'),input_receipt_sha256=audit['source_receipt_sha256'],
        original_40=read(ROOT/'outputs/b4_9/v1/original40_universe.json'),
        universe_policy='Fixed previously selected survivor cohort;never claim historical investible membership. Eligibility at each date from prior evidence only;no outcome-dependent subset.',
        explicit_unresolved_identity_exclusions=['BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'],
        trust_policy='Existing FREE_SOURCE_EXPLORATORY_RETURN preserved for retrospective diagnostics. AX1point-in-time forecasts require affirmative per-observation/interval evidence;unknown timestamps are not assigned synthetic next-day availability.',
        development=['2017-01-01','2023-12-31'],exposed_2024_2025='NOT_FRESH_HOLDOUT_NOT_INPUT_TO_AX1V1',
        target=dict(horizon=20,basis='screened unadjusted close-price return;not dividend-inclusive',
            label='product(1+r) over20consecutive exchange slots,decision counts1;all intervals admitted,minimum15matched stocks',
            rank='Within-date percentile with average ties;labels never determine prediction eligibility'),
        availability='Every bar completed at a supported actual session close and observed before the decision cutoff;effective and publication timestamps for sectors/actions;unknown is ineligible',
        training=dict(years=[2021,2022,2023],schedule='For year y:train through y-3;validation y-2;calibration y-1;frozen evaluation y. Every training label end strictly precedes next segment.',
            minimum_distinct_training_dates=126,minimum_history_returns=126,history_closes=190,
            scaling_imputation='Training-only median/missing indicators and standardization;no global preprocessing',
            tuning='NONE:ridge alpha100fixed;no post-result grid;C3conditional configuration fixed',seed=49),
        models=dict(B0_MOMENTUM='Original complete20-session momentum',B0_REVERSAL='Negative complete3-session return',
            B1='Unchanged frozen2023Ridge JSON/runtime artifact;no fit;historical replay only after input gate;selection-exposed,not independent confirmation',
            B2=dict(kind='ridge',alpha=100,features='Original15frozen definitions,matched refit distinguished fromB1'),
            C1=dict(kind='ridge',alpha=100,features='B2plus sector_relative_momentum20,sector_relative_reversal3,sector_relative_strength20'),
            C_VOLUME_ONLY=dict(kind='ridge',alpha=100,features='B2plus volume_surprise20,price_volume_interaction'),
            C2=dict(kind='ridge',alpha=100,features='Both registered feature blocks'),
            C3=dict(kind='HistGradientBoostingRegressor',max_iter=100,max_depth=2,min_samples_leaf=50,learning_rate=.05,l2_regularization=10,
                enabled_only_if='Primary data gates pass;at least500distinct and50prescheduled nonoverlapping evaluation dates;no tuning')),
        features=dict(sector='Dated,source-bound assignment known before decision;leave-one-out peer compound-return mean;>=3qualified other peers;never infer sectors from names/current labels',
            volume='log(volume_s)-median(log(volume_s-20:s-1));20complete prior actual sessions,positive integer volume,entire21slot window action/identity/unit compatible;features shifted to next decision',
            price_volume_interaction='volume_surprise20*last_session_return;no future normalization',
            missingness='No forward filling,zero volume substitution,action-factor inversion or present-day sector backfill'),
        ablations=['B2baseline','C1sector_only','C_VOLUME_ONLYvolume_only','C2both'],
        secondary=dict(prerequisite='Primary qualifying signal baselines established;otherwise do not run',
            target='Same20-session rank target asAX1primary;NOT the oldRAMA-X one-session residual target',
            R0='Regime-blind momentum/reversal experts',R1='R0plus conventional volatility/trend expert interactions',
            R2='R1plus stock-varying expert*filtered-state-probability interactions',R3='Chronological out-of-fold expert-error reliability with matched calibration;compareR3versusR1',
            calibration='Same fixed ridge100and unpenalized intercept in all arms;>=126distinct completed training-label dates;OOF blocks21sessions;reliability fit only completed OOF errors',
            HMM='Two diagonal Gaussian states only;training-only scaling/fit,causal forward filter;never full-sample smoothing;no state-count search'),
        inference=dict(primary_comparisons=['C1-B2','C_VOLUME_ONLY-B2','C2-C1','R2-R1','R3-R1'],
            baseline_checks=['versus B0_MOMENTUM','versus B0_REVERSAL','versus B1only where exact comparison established'],
            statistic='Date-average paired Spearman rank IC;not pooled stock-day correlations',
            bootstrap='2000paired moving-block resamples;block63actual scheduled sessions;retain NaNcalendar gaps;seed49;heuristic dependence choice disclosed',
            multiplicity='Holm adjustment over the five declared primary comparisons;unexecuted hypotheses stay unexecuted,not p=1results',
            nonoverlap='Every20th scheduled decision selected BEFORE label availability;retain missing selected outcomes',
            minimum_scored_dates=126,minimum_nonoverlap_dates=26,
            promising='Positive paired mean,95%blockCI lower>0,Holm p<.05,positive in>=2of3years,coverage/stock influence checks;fresh confirmation still required'),
        economics=dict(actual_execution_supported=False,net_performance=None,costs='Unavailable until price/unit/fill/cost evidence supports it. Pure scenario arithmetic only;not current NSE tariffs.',
            original_top10='Original9%each plus10%cash convention unchanged;no AX1account orders',
            allocation='Secondary only after predictive gate;MVOcannot certify alpha'),
        stopping='No grid expansion or winner forcing. BLOCKEDdata is INCONCLUSIVEpredictive evidence;do not run fit when required input qualification fails.',
        original_experiment='B49protocol,126-month prospective assessment,registrations/approvals/ledger and all frozen artifacts unchanged')


def prepare():
    audit,frames,_=inspect_data();write_json(OUT/'data_audit.json',audit)
    for name,frame in frames.items():write_frame(OUT/(name+('.parquet' if name=='required_observations' else '.csv')),frame)
    spec=specification(audit);write_json(OUT/'research_protocol.json',spec)
    entries=[]
    for model in spec['models']:
        reasons=['Historical bar/action availability and complete interval support unqualified']
        if model in ['C1','C2']:reasons+=['Historical dated sector assignment unavailable']
        if model in ['C_VOLUME_ONLY','C2']:reasons+=['Historical volume availability/unit chain unqualified']
        if model=='C3':reasons+=['Effective qualified sample0;nonlinear gate not met']
        entries.append(dict(model=model,scientific_class='INCONCLUSIVE',execution_status='BLOCKED_NOT_TRAINED',reasons=reasons,fit_count=0,new_market_predictions=0,metrics=None))
    for model in ['R0','R1','R2','R3']:
        entries.append(dict(model=model,scientific_class='INCONCLUSIVE',execution_status='BLOCKED_NOT_TRAINED',
            reasons=['Primary baselines lack AX1PIT-qualified inputs','Secondary prerequisite not met'],fit_count=0,new_market_predictions=0,metrics=None))
    write_json(OUT/'experiment_registry.json',dict(schema_version='AX1_REGISTRY_V1',protocol_hash=canonical(spec),immutable=True,entries=entries,unregistered_variants=0))
    write_json(OUT/'protocol_freeze_receipt.json',dict(protocol_hash=canonical(spec),protocol_file_sha256=digest(OUT/'research_protocol.json'),
        registry_sha256=digest(OUT/'experiment_registry.json'),frozen_before_any_market_fit=True,market_fit_count=0,
        scientific_registration='AX1LOCAL_RESEARCH_SPEC_ONLY_NOT_B49REGISTRATION_OR_APPROVAL'))


if __name__=='__main__':prepare()
