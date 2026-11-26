"""Exclusive design registration products. Uses saved evidence, no provider IO."""
import copy
from datetime import date,timedelta
from pathlib import Path

from research.dividend_b47.checkpoint import compare,metadata
from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import clock,sha,Ledger
from research.prospective_b45.operator import DB
from research.qualification_b48.closure_v3 import ROOT,read
from .core import VERSION,MODEL

OLD=ROOT/'outputs/b4_8/provenance_closure_v3'
OUT=ROOT/'outputs/b4_9/v1'
SPEC=ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json'


def active_protocol():
    pointer=OUT/'active_registration.json'
    if pointer.exists():
        r=read(pointer); p=read(OUT/r['file'])
        if sha(p)!=r['protocol_hash']: raise ValueError('ACTIVE_REGISTRATION_HASH_MISMATCH')
        return p
    return read(OUT/'registered_protocol.json')


def amend_preapproval():
    """Preserve initial design/QA; correct safeguards before any approval/data."""
    original=read(OUT/'registered_protocol.json'); p=build_protocol();p['revision']=2
    p['supersedes_protocol_hash']=sha(original)
    p['preapproval_safeguard_correction']='Commit anchor closes;late evidence cannot rescue primary censored labels;time-state outcome idempotency;no genuine data collected'
    json_new(OUT/'registered_protocol_v2.json',p)
    json_new(OUT/'active_registration.json',dict(file='registered_protocol_v2.json',protocol_hash=sha(p),
        processing_hash=sha(p['processing']),file_sha256=digest(OUT/'registered_protocol_v2.json'),
        previous_protocol_hash=sha(original),operator_design_approval=False,activation_approval=False,
        reason=p['preapproval_safeguard_correction'],old_design_and_initial_QA_preserved=True))
    print('Preapproval revision2 registered without altering revision1;hash',sha(p))


def population():
    # Exact prior identities/order; no new symbol or score-dependent inclusion.
    return [dict(symbol=r['symbol'],isin=r['isin'],instrument_key='NSE_EQ|'+r['isin'])
            for r in read(OLD/'forty_stock_evidence_matrix.json')]


def build_protocol():
    spec=read(SPEC)['payload']; policy=read(OLD/'reviewed_preview_policy.json')
    files=[Path(__file__).with_name(n) for n in ['core.py','recorder.py']]
    files += [ROOT/'research/rama_rank/core.py',ROOT/'research/nse_direct_a35/data.py',
              ROOT/'research/qualification_b48/core.py',ROOT/'research/prospective_b45/ledger.py']
    cohort=[r['symbol'] for r in read(OLD/'sixteen_stock_evidence_matrix.json')]
    return dict(schema_version='B49_REGISTERED_DESIGN_V1',experiment_id='RAMA_RANK_MONTHLY_DYNAMIC40_B49_V1',
        revision=1,registered_at=clock().isoformat(),status='DESIGN_REGISTERED_ACTIVATION_NOT_APPROVED',
        question='Prospective monthly cross-sectional frozen Ridge ranking versus fixed20-session price momentum; not tradable alpha',
        population=population(),robustness_cohort=cohort,
        model=dict(version=spec['version'],file=str(ROOT/'outputs/b4_3/v2/models/ridge_2023.json'),
                   file_sha256=spec['original_artifact_sha256'],artifact_hash=MODEL,features=spec['feature_names'],
                   original_freeze_sha256=digest(SPEC),training_start=spec['training_start'],training_cutoff=spec['training_cutoff'],
                   alpha=100,refit=False),
        processing=dict(version=VERSION,code_hashes={str(p):digest(p) for p in files},
            source_projection_version=policy['processing_version'],source_projection_sha256=digest(OLD/'reviewed_preview_policy.json'),
            review_sha256=digest(OLD/'interval_price_identity_review.json'),
            original_model_36_universe=list(spec['universe']),
            amendment='Separate prospective40-population adapter; original36 implementation/freeze immutable. Formerly excluded original members need same NEW interval evidence,not inherited unsupported2023 identities.',
            screening='Original screen_symbol: action effective return AND following return; no total-return/cash transformations',
            basket='All evidence-qualified original40 members,then recompute inputs and exclude nonfinite vectors until stable; no score-based selection',
            lookback_closes=190,first_return_missing=True,feature_shift=1),
        eligibility=dict(rule='ALL_ORIGINAL40_MEMBERS_PASSING_ALL_CURRENT_GATES',minimum_stocks=15,minimum_history=126,
            return_slots=189,identity='Supported instrument and full consumed interval',actions='Source-supported complete scoped query plus conflict/structural review',
            basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',finite_features=True,completed_pair='Two identical post-close+30min observations,separated>=2seconds',
            source='Actual source/validation availability strictly before decision; hashes bound; no source rights inferred from links',
            less_than_minimum='ABSTAIN_NO_CANDIDATE',fixed_count=None,missing_fill=False),
        schedule=dict(rule='FIRST_EXCHANGE_SESSION_OF_CALENDAR_MONTH',timezone='Asia/Kolkata',
            cutoff='Immediately preceding actual NSE CM session close',earliest='Cutoff actual session end+30min,and after last source/review,registration and explicit future approval',
            latest='Strictly before first monthly session normal/special opening',
            exceptional='Include exchange-declared live special sessions; not weekday calendars; hours and complete month must be reviewed',
            missed='Log ABSTAIN; NO next-day/month catch-up,score-driven date selection or backfill',
            cadence_amendment='B43 rank IC daily;monthly first-session Top10. B49 monthly-only prospective rank IC is explicit NEW design,not asserted identical sampling to historical daily IC.',
            prior_preview='October23 cutoff/October26 signal is an engineering preview and NOT a monthly or genuine observation'),
        outcome=dict(sessions=20,start='Cutoff close anchor;first return is decision-session close / cutoff close -1',
            end='20th subsequent exchange-session close AFTER anchor;decision session counts1;decision+19',
            formula='product(1+r) on20 explicit consecutive exchange slots = endpoint_close/anchor_close-1 when all admitted',
            masks='All known action effective sessions and next session plus original quality screens;masked interval censors stock,never bridge/adjust',
            clock='After actual20th session end+30min and actual stable source observations and review; never maturity by date alone',
            missing='PENDING until5 scheduled exchange sessions after endpoint+30min;then CENSORED,never extend20-session horizon',
            permanent_disruption='Suspension,delisting,unresolved identity/action/basis censored without zero-return/replacement assumptions',
            revisions='Input revision invalidates affected candidate;outcome revision appends new lineage assessment,never overwrites;old and revised both retained',
            calendar_revision='Changed committed20-session sequence becomes unscorable;no silent endpoint substitution',
            late='After5-session deadline,late data only a revision sensitivity,never promote primary previously censored labels'),
        ranking=dict(direction='Descending high score is predicted high future return rank',
            metric_ties='Spearman average ranks,finite matched labels/scores;undefined constant vectors unscorable',selection_ties='Alphabetical symbol ascending',
            comparator='Original frozen momentum20 feature,compound20 COMPLETE screened returns through cutoff,no tuning',
            comparator_hash=digest(ROOT/'research/rama_rank/core.py')),
        analysis=dict(primary='Paired monthly DELTA_IC = Spearman(Ridge,label)-Spearman(momentum,label)',
            valid_set='Same committed eligible names with valid matured labels for BOTH scores;>=15;equal weight across decision dates,not pooled stock observations',
            secondary=['Absolute Ridge IC versus0(descriptive)','Fixed16 subgroup IC if>=15 valid same-date names(descriptive)',
                       'Coverage,censoring,monthly/year/quarter stability','Top10 target-weight non-executable20-session price-return diagnostic',
                       'Target-to-target turnover,not realized turnover','Sector concentration only if independently mapped;otherwise unavailable'],
            subgroup='Subset of primary committed scores;do not recompute a favorable alternate-basket model;never promote to primary',
            statistics=dict(minimum_matched_months=126,max_scheduled_months=180,hac_lags_months=2,bootstrap_block_months=3,
                bootstrap_repetitions=1000,seed=49,primary_family=['ridge_vs_momentum'],alpha=.05,two_sided=True,
                gaps='Keep scheduled missing months asNaN;no compression;bootstrap contiguous complete3-month windows',
                limitations='2-month HAC/3-month blocks are newly registered monthly methods,not40 monthly lags. Residual longer dependence,changing survivor basket and censoring remain limitations.',
                interim='Descriptive only;no early significance/promotion;one formal terminal analysis at first126matched months or180scheduled-month cap',
                conclusion='INSUFFICIENT_EVIDENCE below126matched dates;positive mean and lower95%CI>0 and primary p<.05 only permits manual predictive review,never trading promotion'),
            stopping='Pause on tamper,source/basis/calendar conflicts,model changes or explicit operator request;3consecutive monthly abstentions trigger operational review not retuning;retain all missing/negative months',
            amendment='New immutable protocol hash and separate experiment for any material change;old predictions/results retained;no post-outcome comparator/universe retuning'),
        top10=dict(selection='Top10 descending ridge,alphabetical ties;no optimization of10;minimum15',
            weights='Original B43 equal risk-asset weights:9%each +10%cash(90%equity exposure)',cash_yield_assumption=0,
            schedule='Same monthly decisions;target-only,no orders',
            missing='If any committed top10 label invalid/missing,portfolio diagnostic missing;no replacing/reweighting survivors',
            horizon='Same20-session horizon,not next rebalance;overlaps/gaps do not form a tradable wealth path',
            turnover='0.5*L1(target vectors incl cash),previous committed monthly target;after a gap report unavailable,not carry fabricated execution',
            costs='Unavailable:fees/taxes/spread/slippage/impact/turnover execution evidence insufficient;no numeric net costs or net alpha'),
        recorder=dict(state='OFF',activation_approved=False,genuine_destination=str(DB),genuine_write_api=False,
            b49_adapter='DRY_RUN namespace only;no activation entry point;production integration requires separate explicit approved step',
            authorization='Future explicit instruction naming exact experiment/protocol/model/processing hash;generic old ON switch is not B49 approval',
            no_backfill=True,no_trading=True),
        known_limitations=['Historical Ridge selected retrospectively;fixed survivor population;no fresh2024–2025 holdout',
            'Composite scoped evidence is not independent daily/raw/total-return or execution certification',
            '126monthly decisions take at least10.5years;not126days;small early samples cannot establish alpha',
            'Original40 population may be observed prospectively without repairing old four historical ISIN exclusions'],
        ambiguity_resolutions=['Monthly prospective IC is new registered sampling,not historically daily IC',
            'Top10 original90%equity/10%cash preserved,not silently100%equity',
            'Original16 is secondary subset of primary scores,not a competing optimized universe',
            'Monthly statistics separately versioned;old40-session HAC/block settings not silently reused as40months'])


def planning_calendar():
    facts=read(ROOT/'outputs/b4_6/v2/official/CMTR71775.json')['facts']
    holidays={'2026-'+x for x in facts['regular_holidays']}|{'2026-01-15'}
    result=[];d=date(2026,1,1)
    while d<=date(2026,12,31):
        t=d.isoformat()
        special=t in ['2026-02-01','2026-11-08']
        if (d.weekday()<5 and t not in holidays) or special:
            unknown=t=='2026-11-08'
            result.append(dict(date=t,type='SPECIAL' if special else 'REGULAR',
                start=None if unknown else t+'T09:15:00+05:30',end=None if unknown else t+'T15:30:00+05:30',
                status='HOURS_AWAITING_OFFICIAL_CIRCULAR' if unknown else 'SCHEDULED_RECHECK_BEFORE_USE'))
        d+=timedelta(days=1)
    return dict(version='B49_NSE_CM_2026_PLANNING_V1',reviewed_at=clock().isoformat(),
                source_refs=['https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf',
                             'https://nsearchives.nseindia.com/content/circulars/CMTR72260.pdf',
                             'https://nsearchives.nseindia.com/content/circulars/CMTR72349.pdf',
                             'https://www.nseindia.com/resources/exchange-communication-holidays'],
                complete_months=['2026-'+f'{m:02d}' for m in range(1,13)],sessions=result,
                date_scope='2026 planning dates only;future actual sessions/hours never inferred realized',
                unresolved=['November8 Muhurat hours not yet established;fresh official notice check before activation',
                            '2027+ calendar unavailable;each future year must have authenticated/reviewed complete calendar'])


def prepare():
    prior=read(OLD/'completion_receipt.json'); b=read(OLD/'before.json')
    assert not compare(prior['sha256'])['mismatches'] and not compare(b['files'])['mismatches']
    if OUT.exists(): raise FileExistsError('Use a new exclusive B49 version;never overwrite registration')
    OUT.mkdir(parents=True,exist_ok=False)
    files={**b['files'],**prior['sha256'],str((OLD/'completion_receipt.json').relative_to(ROOT)):digest(OLD/'completion_receipt.json')}
    files.update({str(p.relative_to(ROOT)):digest(p) for p in OLD.rglob('*') if p.is_file()})
    runtime={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'paper_trading/runtime').iterdir() if p.is_file()}
    events=Ledger.readonly(DB).events()
    json_new(OUT/'before.json',dict(recorded_at=clock().isoformat(),files=files,runtime=runtime,env_metadata=metadata(),
             env_contents_not_read=True,ledger_head=events[-1]['record_hash'],ledger_events=len(events)))
    p=build_protocol();h=sha(p)
    json_new(OUT/'registered_protocol.json',p)
    json_new(OUT/'protocol_registration_receipt.json',dict(schema_version='B49_LOCAL_DESIGN_REGISTRATION_V1',
        registered_at=p['registered_at'],experiment_id=p['experiment_id'],revision=1,protocol_hash=h,
        file_sha256=digest(OUT/'registered_protocol.json'),processing_hash=sha(p['processing']),
        design_status=p['status'],external_public_preregistration=False,operator_design_approval=False,
        activation_approval=False,genuine_ledger_write=False,recorder='OFF'))
    json_new(OUT/'original40_universe.json',p['population'])
    json_new(OUT/'initial33_reference_snapshot.json',dict(cutoff='2026-10-23',kind='HISTORICAL_ENGINEERING_PREVIEW_NOT_GENUINE_OBSERVATION',
        rows=[r for r in read(OLD/'forty_stock_evidence_matrix.json') if r['full_inference_eligibility']],
        source_sha256=digest(OLD/'forty_stock_evidence_matrix.json'),fresh_checks='Saved evidence rehashed/reconstructed;no newprovider request;not future October30 qualification'))
    json_new(OUT/'secondary16_cohort.json',p['robustness_cohort'])
    for name,key in [('dynamic_eligibility','eligibility'),('model_processing_registry','processing'),('evaluation_plan','analysis'),
                     ('signal_schedule','schedule'),('label_rules','outcome'),('momentum_comparator','ranking')]:
        json_new(OUT/(name+'.json'),p[key])
    json_new(OUT/'planning_calendar.json',planning_calendar())
    json_new(OUT/'official_calendar_review.json',dict(observed_at=clock().isoformat(),
        method='Primary NSE holiday page and CMTR71775 PDF freshly inspected with web reader;prior CMTR72260/72349 sealed structured reviews retained',
        bytes_redownloaded=False,publication_vintage_not_asserted=True,
        verified_facts=['November8,2026 special Muhurat session explicitly announced','Timing still stated to be notified separately',
                        'November10 and24 CM holidays','Regular cash-market session09:15–15:30;special sessions require their own circular'],
        sources=planning_calendar()['source_refs'],normal_access_only=True))
    print('Exclusive B49 design registered locally;hash',h,'protected',len(files),'recorder OFF')


if __name__=='__main__': prepare()
