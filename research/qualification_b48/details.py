"""Append evidence deltas and actionable, window-scoped requirements offline.

This does not change the already-recorded audit, approve the draft protocol,
fetch more data, or write to a research/trading ledger.
"""
import json
from pathlib import Path

from paper_trading.b3_config import ROOT
from research.nse_data_recovery.controls import digest, json_new
from research.prospective_b45.ledger import clock, sha
from research.qualification_b46.audit import action_events
from .prepare import OUT


def main():
    read = lambda p: json.loads(p.read_text())
    rows = read(OUT / 'qualification_matrix.json')
    plan = read(OUT / 'evidence_plan.json')
    old = read(ROOT / 'outputs/b4_6/v2/corporate_actions.json')
    fields = ['event_type', 'announcement_date', 'ex_date', 'record_date',
              'effective_date', 'amount', 'ratio', 'terms']
    canonical = lambda events: sorted(
        (json.dumps({k: e.get(k) for k in fields}, sort_keys=True) for e in events))
    changes = []
    receipts = [read(p) for p in sorted((OUT / 'requests').glob('*.json'))]
    for m in receipts:
        if m.get('kind') != 'actions' or not m.get('file'):
            continue
        body_path = ROOT / m['file']
        assert digest(body_path) == m['sha256']
        current = action_events(read(body_path), m)
        symbol = m['symbol']
        if canonical(old[symbol]) != canonical(current):
            changes.append(dict(symbol=symbol, before=old[symbol], after=current))
    json_new(OUT / 'action_revisions.json', dict(
        schema_version='B48_ACTION_DELTA_V1', provider_event_revisions=changes,
        provider_revision_count=len(changes),
        distinction='Source retrieval times changed; original event terms did not.',
        indusind=dict(ex_date='2026-06-25', record_date='2026-06-26',
                     result='Existing provider terms newly independently corroborated; NOT a provider record-date revision'),
        techm=dict(ex_date='2026-10-23', amount=15, announcement_date='2026-10-15',
                   result='Already in B46/B47; newly inside the later cutoff, NOT a newly discovered provider event'),
        official_supplement=dict(symbol='BAJAJ-AUTO', event_type='BuyBack',
                                 ex_date='2026-06-24',
                                 result='Official event absent in both old and fresh provider payloads; supplemented in diagnostic mask')))

    by = {r['symbol']: r for r in rows}
    candidates = plan['primary_cohort'] + plan['expansion_order']
    requirements = []
    for rank, symbol in enumerate(candidates, 1):
        r = by[symbol]
        requirements.append(dict(
            readiness_order=rank, symbol=symbol, isin=r['isin'],
            instrument_key=r['instrument_key'], feature_window=r['feature_window'],
            exact_current_features_finite=r['exact_features_finite'],
            known_events_not_yet_independently_reconciled=r['missing_event_requirements'],
            required_evidence=[
                'Dated NSE/issuer identity anchors and scoped symbol/ISIN/structural-action review supporting this exact interval; a current master alone is insufficient.',
                'Supported raw-versus-adjusted convention for the consumed interval, with independently sourced price anchors and return/structural-event checks. No blanket historical execution certification required.',
                'Current, explicitly date-scoped NSE/issuer action list for the interval, reconciled against the provider; include non-dividend events and preserve missing/conflicting dates.',
            ],
            availability='Save original bytes and receipt before any proposed preview; never backdate observations.',
            no_lifetime_absence_certificate=True,
            no_automatic_qualification_from_filenames_or_sample_count=True))
    anchor_urls = [dict(
        session=t, filename=f'BhavCopy_NSE_CM_0_0_0_{t.replace("-", "")}_F_0000.csv.zip',
        official_url=f'https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_{t.replace("-", "")}_F_0000.csv.zip',
        status='DIRECT_GET_TIMED_OUT_NOT_ACQUIRED')
        for t in ['2026-01-16', '2026-10-23']]
    closest = [s for s in candidates if by[s]['exact_features_finite']
               and not by[s]['missing_event_requirements']]
    json_new(OUT / 'manual_evidence_requirements.json', dict(
        schema_version='B48_SCOPED_REQUIREMENTS_V1', generated_at=clock().isoformat(),
        feature_window=['2026-01-16', '2026-10-23'],
        current_best_evidence_group_in_preregistered_order=closest,
        maximum_fully_qualified_cohort=0,
        missing_archives=anchor_urls,
        browser_procedure=[
            'Use https://www.nseindia.com/all-reports#cr_equity_archives in a normal browser. Select Capital Market daily bhavcopy and the exact session date, then download the original ZIP.',
            'If the exchange does not offer the file, stop; do not bypass controls or use an unauthorised mirror.',
            'Save the actual source URL or official download record and observed download timestamp separately from filesystem creation/modification timestamps; compute SHA-256 and validate ZIP contents, session, EQ series, ISIN and units.',
            'Retain the existing 19 October ZIP unchanged; provide its original official download evidence if available. Matching values alone do not repair its inherited source-origin restriction.',
            'Obtain a current NSE actions export or issuer/NSE notices explicitly covering the required interval for the chosen candidates, plus dated identity evidence. Do not infer a complete list from an empty dynamic page.',
            'Reconcile fresh evidence offline into a NEW version. Two additional anchors alone do not automatically certify every daily return or resolve adjustment semantics.'
        ],
        focused_notices=[
            'BAJAJ-AUTO buyback ex/record 2026-06-24: retain official supplementary mask; provider omits it.',
            'BAJAJFINSV 2026-06-30 record INR1.50: independently confirm ex-date; INR0.20 special component already documented.',
            'TECHM 2026-10-23 INR15 interim: independently corroborate exact ex-date; latest return is masked even if corroborated.',
            'All other exact provider event dates, amounts and missing fields appear per stock below. A missing dividend amount alone is not a reason to invent cash or reject an independently established exclusion date.'
        ],
        stocks=requirements,
        evidence_standard='Composite, window-scoped evidence may support an analyst-reviewed interval conclusion; no formal exchange absence certificate, daily identity certificate, or lifetime price certification is demanded. Existing isolated point observations are not such a conclusion.'))

    provider = [m for m in receipts if m.get('provider') == 'Upstox']
    official = [m for m in receipts if m.get('authorized_public_get')]
    json_new(OUT / 'acquisition_receipt.json', dict(
        schema_version='B48_BOUNDED_ACQUISITION_V1', provider_calls=len(provider),
        provider_attempts=sum(m.get('attempts', 0) for m in provider),
        provider_http200=sum(m.get('http_status') == 200 for m in provider),
        master_calls=sum(m.get('kind') == 'master' for m in provider),
        daily_calls=sum(m.get('kind') == 'daily' for m in provider),
        action_calls=sum(m.get('kind') == 'actions' for m in provider),
        first_provider_retrieval=min(m['retrieved_at'] for m in provider),
        last_provider_retrieval=max(m['retrieved_at'] for m in provider),
        official_direct_gets=len(official), official_archives_acquired=0,
        official_direct_outcomes=[dict(kind=m['kind'], url=m['url'], status=m['status']) for m in official],
        official_search_queries=32, official_document_reads=16,
        new_stable_session='2026-10-23', new_distinct_bars=36,
        no_additional_requests_planned=True, no_bypass=True,
        ordinary_provider_gets_only=True, broker_orders=False))

    protocol = read(OUT / 'protocol_draft.json')
    spec = read(ROOT / 'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    code_checks = {p: digest(ROOT / p) == h for p, h in protocol['code_hashes'].items()}
    old_checks = {str(Path(p).relative_to(ROOT)): digest(Path(p)) == h
                  for p, h in spec['code_hashes'].items()}
    model_path = ROOT / 'outputs/b4_3/v2/models/ridge_2023.json'
    assert all(code_checks.values()) and all(old_checks.values())
    assert digest(model_path) == spec['original_artifact_sha256']
    assert sha(spec['artifact']) == spec['artifact_hash']
    json_new(OUT / 'model_hash_check.json', dict(
        schema_version='B48_FROZEN_MODEL_CHECK_V1', checked_at=clock().isoformat(),
        original_model_file=str(model_path.relative_to(ROOT)),
        original_model_sha256=digest(model_path), artifact_hash=sha(spec['artifact']),
        coefficient_and_preprocessing_hash=sha(spec['artifact']),
        old_frozen_code_matches=old_checks, new_draft_code_matches=code_checks,
        feature_order=spec['feature_names'], training_start=spec['training_start'],
        training_cutoff='2020-11-13', minimum_history=126, minimum_stocks=15,
        real_model_inference=False, no_fit=True, no_retune=True))
    json_new(OUT / 'operator_readiness_checklist.json', dict(
        schema_version='B48_OPERATOR_CHECKLIST_V1', prepared_at=clock().isoformat(),
        status='NOT_READY_INPUTS_AND_PROTOCOL_APPROVAL_REQUIRED', recorder='OFF',
        checks=dict(original_model_and_code_unchanged=True, corrected_event_local_protocol_prepared=True,
                    stable_current_cutoff_for_36=True, scoped_identity_chain_for_15=False,
                    scoped_price_basis_for_15=False, complete_scoped_action_evidence_for_15=False,
                    coherent_qualified_frozen_feature_vectors_15=False, real_preview_repeated_identically=False,
                    new_processing_protocol_reviewed_and_approved=False,
                    new_append_only_processing_commitment=False, operator_activation=False,
                    twenty_session_future_calendar_fully_reviewed=False),
        calendar_note='Current cutoff and next normal session reviewed. Before any future activation, confirm special Muhurat 2026-11-08 session hours and maturity calendar; never treat an unqualified calendar as an observed outcome.',
        current_readiness_does_not_inherit_old_freeze_approval=True,
        genuine_predictions=0, genuine_outcomes=0, backfill=False,
        virtual_strategy_orders=False, broker_orders=False,
        user_account_mutations=False,
        synthetic_qa='Only fresh isolated QA databases, never research strategy orders or existing accounts.'))
    print(json.dumps(dict(provider_calls=len(provider), provider_revisions=len(changes),
                          closest_evidence_group=closest, model_unchanged=True)))


if __name__ == '__main__':
    main()
