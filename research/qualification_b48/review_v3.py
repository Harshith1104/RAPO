"""Offline, scoped V3 evidence review. No network, fit, activation or ledger writes.

This creates a NEW preview-only review, not an amendment of a sealed capability,
model, API projection or historical execution/analytical-return certificate.
"""
import copy
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pandas as pd

from research.dividend_b47.checkpoint import compare, metadata
from research.nse_data_recovery.controls import digest, json_new
from research.nse_direct_a35.data import screen_symbol
from research.prospective_b45.ledger import clock, sha
from research.qualification_b46.audit import schedule
from research.rama_rank.core import FEATURES, inputs
from .closure_v3 import ROOT, BASE, PRIOR, OUT, read
from .core import PROCESSING, interval_supported, source_basis, frozen_preview
from .manual import identity_content, iso, action_rows

START, END, SIGNAL = '2026-01-16', '2026-10-23', '2026-10-26'
AUTH = 'INDEPENDENTLY_AUTHENTICATED_AT_NEW_VERIFICATION_TIME'


def official_url(url):
    u = urlsplit(url)
    return u.scheme == 'https' and u.hostname in {'www.nseindia.com', 'nsearchives.nseindia.com'}


def byte_authentication(local, received, source_page, *, observed_at, context_valid):
    """An original timestamp is unnecessary; official source context is not."""
    ok = bool(context_valid and official_url(source_page) and local == received
              and re.fullmatch('[0-9a-f]{64}', local))
    datetime.fromisoformat(observed_at)  # reject an undated attestation
    return dict(status=AUTH if ok else 'NOT_AUTHENTICATED', exact_byte_match=ok,
                verification_time=observed_at, original_download_time=None,
                original_download_provenance_recovered=False)


def value(snapshot, marker):
    found = [c['value'] for c in snapshot['visible_controls'] if marker in c['html']]
    if len(found) != 1:
        raise ValueError('Missing or ambiguous observed control: ' + marker)
    return found[0]


def scoped_export(first, last, csv_count, ex_dates):
    """Scope comes from recorded normal controls AND complete exported rows."""
    body = ' '.join(first['body'].split())
    final = ' '.join(last['body'].split())
    m = re.search(r'Displaying 1-50 of (\d+) records', body)
    if not (official_url(first['url']) and official_url(last['url'])
            and '/companies-listing/corporate-filings-actions' in first['url']
            and value(first, 'EQcompanyWrap') == ''
            and value(first, 'CorporateActionsEqtyPLbl') == ''
            and value(first, 'EQfromCA') == '16-01-2026'
            and value(first, 'EQtoCA') == '23-10-2026'
            and m and int(m[1]) == csv_count
            and f'Displaying 1851-1856 of {csv_count} records' in final
            and value(last, 'id="goToPageNumCFcorpactionsEquity"') == '38'
            and ex_dates and min(ex_dates) == START and max(ex_dates) == END
            and all(START <= t <= END for t in ex_dates)):
        raise ValueError('Official full-range export scope not established')
    return dict(scope_supported=True, interval=[START, END], original_export_settings_recovered=False,
                verification='NEW_RECORDED_EXPORT_EXACT_BYTE_MATCHES_OLD_EXPORT',
                tab='Equity', company_filter='', purpose_filter='', date_selection='Custom then GO',
                residual_select_value=value(first, 'aria-labelledby="EQmeeting"'),
                residual_select_note='UI retains All Forthcoming label; actual custom result has1856 historical rows, not the six-row default.',
                original_csv_rows=csv_count, first_page_rows=50, pages=38, last_page_rows=6,
                no_export_truncation_observed=True, all_purpose_values_retained=True,
                limitation='Complete observed query/export, not an omniscient guarantee that no issuer or exchange filing is absent/misclassified.')


def composite_conclusion(facts):
    """Predeclared evidence-only rule, applied equally to every stock, not scores.

    Matching point prices alone deliberately fails. An unsupported structural
    event/identity change is escalated rather than transformed or guessed.
    This accepts prospective research INPUT compatibility, not every raw bar.
    """
    identity = all(facts.get(k) is True for k in (
        'sources_authenticated', 'master_identity_coherent', 'current_list_identity_coherent',
        'stable_security_id_and_face_value', 'no_unresolved_identity_change',
        'action_scope_supported', 'no_unresolved_structural_event'))
    basis = identity and all(facts.get(k) is True for k in (
        'independent_ohlc_anchors_agree', 'frozen_basis_is_unadjusted_screened',
        'all_consumed_bars_same_instrument', 'provider_observations_hash_bound',
        'no_unexplained_integrity_trigger', 'all_known_events_retained'))
    return dict(identity_supported=identity, price_basis_supported=basis,
                scope='CURRENT_WINDOW_PROSPECTIVE_RESEARCH_INPUT_ONLY',
                historical_execution_certificate=False, verified_analytical_return_certificate=False)


def authenticate():
    assert not compare(read(OUT/'before.json')['files'])['mismatches']
    focused = read(OUT/'focused_browser_receipt.json')
    browser = OUT/'verified_selection_browser_v3'
    journal = read(OUT/'verified_selection_operator_journal_v3.json')
    assert journal[-1]['operation'] == 'files' and journal[-1]['status'] == 'OBSERVED'
    now = clock().isoformat()
    result = []
    for t in read(OUT/'existing_file_source_plan.json'):
        name = t['filename']; context = None; source_url = None
        if name in {'EQUITY_L.csv', 'namechange.csv', 'symbolchange.csv'}:
            rec = next(r for r in focused['receipts'] if r.get('filename') == name)
            received = ROOT/rec['independent_copy']
            valid = focused['actual_firefox'] and rec['normal_anchor_click'] and rec['status'] == AUTH
            context = 'outputs/b4_8/provenance_closure_v3/focused_browser_receipt.json'
            source_url = rec['observed_url']
        else:
            received = OUT/'independent_copies/selection_v3'/name.replace(' (1)', '')
            if name.startswith('CF-CA'):
                context = browser/'actions_range_verified.json'
                snap = read(context)
                valid = value(snap, 'EQfromCA') == '16-01-2026' and value(snap, 'EQtoCA') == '23-10-2026'
            else:
                tag = {'2026-01-16':'jan16', '2026-10-19':'oct19', '2026-10-23':'oct23'}[t['report_date']]
                context = browser/('reports_'+tag+'_download_context.json')
                snap = read(context)
                expected = {'jan16':'16-Jan-2026','oct19':'19-Oct-2026','oct23':'23-Oct-2026'}[tag]
                valid = value(snap, 'id="cr_equity_archives_date"') == expected and 'all-reports' in snap['url']
            context = str(context.relative_to(ROOT))
        local = ROOT/name
        assert digest(local) == t['sha256']
        evidence = byte_authentication(digest(local), digest(received), t['source_page'],
                                       observed_at=now, context_valid=valid)
        assert evidence['exact_byte_match'], name
        st = local.stat()
        result.append(dict(filename=name, local_path=str(local), report=t['report'], report_date=t['report_date'],
                           source_page=t['source_page'], verified_static_download_url=source_url,
                           dynamic_selection=None if source_url else t['report'],
                           original_sha256=digest(local), independent_sha256=digest(received),
                           independent_copy=str(received.relative_to(ROOT)), size_bytes=st.st_size,
                           recorded_context=context, context_sha256=digest(ROOT/context),
                           filesystem_mtime_not_download=datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
                           filesystem_ctime_not_birth_or_download=datetime.fromtimestamp(st.st_ctime, timezone.utc).isoformat(),
                           **evidence))
    json_new(OUT/'source_authentication_table.json', result)
    json_new(OUT/'timestamped_independent_verification_receipt.json', dict(
        schema_version='B48_V3_SOURCE_AUTHENTICATION_V1', recorded_at=now,
        targets=10, authenticated=len(result), rejected=0, pending=0,
        verification_semantics=AUTH, original_download_provenance_recovered=False,
        method='Actual normal headless Firefox official links/report selections; byte-for-byte SHA256 matches',
        credentials_used=False, original_browser_profile_accessed=False, access_controls_bypassed=False,
        direct_probe_attempts=2, direct_timeouts=2, direct_failures_preserved=True,
        browser_recovery='Normal download interaction, not indefinite retry of timed-out direct endpoints',
        original_files_unchanged=True, journal_sha256=digest(OUT/'verified_selection_operator_journal_v3.json'),
        files=result))
    first = read(browser/'actions_range_verified.json'); last = read(browser/'actions_last_page.json')
    name = 'CF-CA-equities-16-01-2026-to-23-10-2026.csv'
    h, events, raw = action_rows((ROOT/name).read_bytes())
    scope = scoped_export(first, last, len(raw), [iso(r['EX-DATE']) for r in raw])
    scope.update(schema_version='B48_V3_ACTION_SCOPE_V1', observed_at=first['observed_at'], reviewed_at=now,
                 source_sha256=digest(ROOT/name), csv_schema=h,
                 original_file=name, authenticated_export=True,
                 recorded_context=[str((browser/(n+'.json')).relative_to(ROOT)) for n in ['actions_range_verified','actions_last_page']],
                 screenshots=[str((browser/(n+'.png')).relative_to(ROOT)) for n in ['actions_range_verified','actions_last_page']],
                 all_series=sorted({r['SERIES'].strip() for r in raw}), cohort_series='EQ')
    json_new(OUT/'action_export_coverage_receipt.json', scope)
    return result, scope


def reconstruct():
    """Reuse sealed normalized observations and original screening arithmetic."""
    old = read(BASE/'qualification_matrix.json'); universe = {r['symbol']:r for r in old}
    source = read(BASE/'source_evidence_register.json')
    assert not compare(source['source_hashes'])['mismatches']
    # Normalized bars must still be bound by the sealed B48 completion manifest.
    seal = read(BASE/'completion_receipt.json')['sha256']
    assert seal[str((BASE/'normalized_bars.json').relative_to(ROOT))] == digest(BASE/'normalized_bars.json')
    bars = {(r['symbol'],r['session_date']):r for r in read(BASE/'normalized_bars.json')}
    _, ca, _ = action_rows((ROOT/'CF-CA-equities-16-01-2026-to-23-10-2026.csv').read_bytes())
    ca = [e for e in ca if e['symbol'] in universe and e['series']=='EQ']
    previous = read(BASE/'corporate_action_reconciliation.json')
    ix = pd.to_datetime(schedule()); panel = {}; flags = {}; frames = {}; masks = {}
    for s, row in universe.items():
        f = pd.DataFrame([bars.get((s,t),{}) for t in schedule()], index=ix)
        for k in ['open','high','low','close','volume']: f[k] = pd.to_numeric(f[k], errors='coerce')
        f['isin'] = row['isin']; f['prev_close'] = np.nan
        dates = sorted({e['ex_date'] for e in ca+previous if e['symbol']==s and e.get('ex_date')})
        r, fl = screen_symbol(f, pd.DataFrame({'ex_date':dates}), ix)
        # Consume ONLY the reviewed190 close window and its189 endpoint returns.
        # This explicitly excludes returns crossing the January16 boundary.
        r = r.loc[START:END].copy(); r.iloc[0] = np.nan
        panel[s], flags[s], frames[s] = r, fl.loc[START:END], f.loc[START:END]
        masks[s] = dict(effective_dates=[t for t in dates if START<=t<=END],
                        masked_sessions=[str(t.date()) for t in r.index if fl.loc[t,'action_effective_date'] or (t in fl.index and fl.loc[t,'following_rejected_interval'])])
    return pd.DataFrame(panel), flags, frames, ca, masks, source


def review():
    auth, scope = authenticate()
    returns, flags, frames, events, masks, register = reconstruct()
    universe = {r['symbol']:r for r in read(BASE/'qualification_matrix.json')}
    cohort = read(BASE/'manual_evidence_requirements.json')['current_best_evidence_group_in_preregistered_order']
    docs = read(PRIOR/'document_review.json')
    ids = {r['symbol']:r for r in read(PRIOR/'identity_reconciliation.json')}
    bhav = read(PRIOR/'bhavcopy_validation_receipt.json')['archives']
    master_names = [f'NSE_CM_security_{t}.csv.gz' for t in ['16012026','19102026','23102026']]
    shared_refs = [dict(file=r['filename'], sha256=r['original_sha256']) for r in auth]
    protocol = copy.deepcopy(read(BASE/'protocol_draft.json'))
    protocol.update(schema_version='B48_V3_PRE_OUTCOME_PREVIEW_REVIEW_V1', status='REVIEWED_PREVIEW_ONLY',
                    reviewed_at=clock().isoformat(), review_authority='Documented agent evidence review under explicit V3 user authorization; not external human approval',
                    permitted_operation='Read-only preview only; no activation/ledger commitment',
                    new_review_version='B48_V3_COMPOSITE_INTERVAL_REVIEW_V1',
                    parent_draft_sha256=digest(BASE/'protocol_draft.json'),
                    cohort_selection='Full frozen36 universe; same evidence-only criteria. Fixed16 reported separately; no score-based selection.',
                    event_coverage='Union of prior masks and newly source-authenticated scoped NSE export; never remove a prior mask',
                    wider_universe_change='WIPRO BuyBack2026-06-05 and next return masked only in wider universe; not a fixed16 event',
                    input_window=[START,END], source_authentication_sha256=digest(OUT/'source_authentication_table.json'))
    rows=[]; reviews=[]
    old_keys={(e['symbol'],e['event_type'],e.get('ex_date'),e.get('amount')) for e in read(BASE/'corporate_action_reconciliation.json')}
    for s, old in universe.items():
        points=ids[s]['dated_master_observations']; observed=[points[t][0] for t in sorted(points)]
        current=[r for r in docs['EQUITY_L.csv']['rows'] if r['SYMBOL']==s and r[' SERIES'].strip()=='EQ']
        identity_changes=[r for name in ['namechange.csv','symbolchange.csv'] for r in docs[name]['rows']
                          if any(v.strip()==s for v in r.values()) and START<=(iso(r['EFFECTIVE DATE']) or '')<=END]
        ev=[e for e in events if e['symbol']==s]
        structural=[e for e in ev if e['event_type'] not in {'Dividend','BuyBack'} or not e['ex_date']]
        anchors=[r for b in bhav if '(1)' not in b['filename'] for r in b['comparisons'] if r['symbol']==s]
        matched=[a for a in anchors if a['provider_present']]
        f=frames[s]; fl=flags[s].iloc[1:]
        consumed_isin=all(v==old['instrument_key'] for v in f.loc[f.close.notna(),'instrument_key'])
        bad={c:int(fl[c].sum()) for c in ['invalid_bar','invalid_volume','invalid_identity','identity_transition','extreme_or_nonfinite_return','suspicious_flat_run']}
        # Missing current rows remain explicit blockers, not fabricated/repaired.
        no_unexplained=not any(bad.values())
        facts=dict(sources_authenticated=len(auth)==10 and all(r['status']==AUTH for r in auth),
            master_identity_coherent=identity_content(points,old['isin']),
            current_list_identity_coherent=len(current)==1 and current[0][' ISIN NUMBER'].strip()==old['isin'],
            stable_security_id_and_face_value=all(len({r[k] for r in observed})==1 for k in ['FinInstrmId','ParVal','NewBrdLotQty']),
            no_unresolved_identity_change=not identity_changes,
            action_scope_supported=scope['scope_supported'],no_unresolved_structural_event=not structural,
            independent_ohlc_anchors_agree=len(matched)>=2 and all(a['exact_match'] and a['isin_matches'] for a in matched),
            frozen_basis_is_unadjusted_screened=True,all_consumed_bars_same_instrument=consumed_isin,
            provider_observations_hash_bound=True,no_unexplained_integrity_trigger=no_unexplained,
            all_known_events_retained=True)
        conclusion=composite_conclusion(facts)
        refs=shared_refs+[dict(file='outputs/b4_8/v1/source_evidence_register.json',sha256=digest(BASE/'source_evidence_register.json'))]
        identity=dict(kind='SUPPORTED_EFFECTIVE_INTERVAL' if conclusion['identity_supported'] else 'INTERVAL_UNRESOLVED',
                      isin=old['isin'],start=START,end=END,source_refs=refs)
        basis=dict(kind='SUPPORTED_BASIS_INTERVAL' if conclusion['price_basis_supported'] else 'BASIS_UNRESOLVED',
                   independent_origin=conclusion['price_basis_supported'], start=START,end=END,source_refs=refs)
        identity_ok=interval_supported(identity,old['isin'],START,END)
        basis_ok=source_basis([basis],documented_basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',window_start=START,window_end=END)
        blockers=[]
        if s not in protocol['universe']: blockers.append('OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE')
        if not identity_ok: blockers.append('SCOPED_IDENTITY_REVIEW_UNRESOLVED')
        if not basis_ok: blockers.append('SCOPED_PRICE_BASIS_OR_RETURN_INTEGRITY_UNRESOLVED')
        if structural: blockers.append('UNRESOLVED_STRUCTURAL_ACTION_OR_EFFECTIVE_DATE')
        if not old['current_completed_bar']: blockers.append('CURRENT_OCT23_PROVIDER_BAR_NOT_OBSERVED_TWICE')
        valid=int(returns[s].iloc[-189:].count())
        if valid<126: blockers.append('FEWER_THAN126_VALID_IN189')
        rows.append(dict(symbol=s,isin=old['isin'],in_fixed16=s in cohort,cutoff=END,
                         source_provenance_verified=facts['sources_authenticated'],identity_interval_supported=identity_ok,
                         price_basis_supported=basis_ok,action_coverage_supported=not structural,
                         original_event_masks_compatible=True,current_completed_bar=old['current_completed_bar'],
                         valid_masked_returns=valid,minimum_history=126,data_qualified=not blockers,
                         frozen_features_valid=False,full_inference_eligibility=False,
                         source_availability=old['source_availability'],blockers=blockers))
        reviews.append(dict(symbol=s,isin=old['isin'],interval=[START,END],facts=facts,conclusion=conclusion,
                            typed_identity_review=identity,typed_basis_review=basis,
                            identity_points=[{k:r[k] for k in ['TckrSymb','SctySrs','ISIN','FinInstrmId','ParVal','NewBrdLotQty']} for r in observed],
                            in_window_identity_changes=identity_changes,unsupported_structural_events=structural,
                            action_events=ev,event_mask=masks[s],sampled_anchor_count=len(anchors),
                            compared_anchors=len(matched),exact_ohlc_matches=sum(a['exact_match'] for a in matched),
                            unmasked_max_abs_return=float(returns[s].abs().max()),quality_trigger_counts=bad,
                            missing_current_bar_not_repaired=not old['current_completed_bar'],
                            retained_prior_events=True,new_export_events=[e for e in ev if (s,e['event_type'],e['ex_date'],e.get('amount')) not in old_keys],
                            uncertainty='Composite expert inference for prospective inputs. Unsampled individual prices and historical publication vintage are not independently certified. Undisclosed/misclassified corporate actions remain residual source risk.'))
    # Fail feature eligibility transparently, then recompute the coherent basket.
    # No inferior/superior model result participates in this evidence selection.
    assets=[r['symbol'] for r in rows if r['data_qualified']]
    while assets:
        x,e=inputs(returns[assets].reindex(returns.index.append(pd.DatetimeIndex([SIGNAL]))))
        finite=[s for s in assets if bool(e.loc[SIGNAL,s]) and all(np.isfinite(x[n].loc[SIGNAL,s]) for n in FEATURES)]
        if finite==assets: break
        assets=finite
    for r in rows:
        r['frozen_features_valid']=r['symbol'] in assets
        if r['data_qualified'] and not r['frozen_features_valid']:
            r['blockers'].append('FROZEN_CURRENT_FEATURES_NONFINITE_AFTER_UNCHANGED_EVENT_MASKS')
        r['full_inference_eligibility']=r['data_qualified'] and r['frozen_features_valid']
        r['first_blocker']=r['blockers'][0] if r['blockers'] else None
        r['permission']='READ_ONLY_PROSPECTIVE_INPUT_PREVIEW' if r['full_inference_eligibility'] else 'ABSTAIN'
        r['historical_execution_certification']=False
    protocol['eligible_universe']=assets
    protocol['review_sha256']=sha(reviews)
    protocol['review_code_sha256']=digest(Path(__file__))
    json_new(OUT/'reviewed_preview_policy.json',protocol)
    json_new(OUT/'interval_price_identity_review.json',reviews)
    json_new(OUT/'forty_stock_evidence_matrix.json',rows)
    json_new(OUT/'sixteen_stock_evidence_matrix.json',[next(r for r in rows if r['symbol']==s) for s in cohort])
    json_new(OUT/'unresolved_blockers.json',[dict(symbol=r['symbol'],blockers=r['blockers']) for r in rows if r['blockers']])
    counts=dict(previous_fixed16_qualified=0,previous_fully_qualified=0,
                sources_independently_authenticated=10,official_action_csv_rows=scope['original_csv_rows'],
                identity_intervals_supported=sum(r['identity_interval_supported'] for r in rows),
                price_basis_intervals_supported=sum(r['price_basis_supported'] for r in rows),
                action_scope_supported=sum(r['action_coverage_supported'] for r in rows),
                current_completed_bars=sum(r['current_completed_bar'] for r in rows),
                data_qualified=sum(r['data_qualified'] for r in rows),fully_qualified=len(assets),
                fixed16_qualified=sum(r['in_fixed16'] and r['full_inference_eligibility'] for r in rows),
                minimum_stocks=15,independently_certified_adjusted_returns=0,historical_execution_ready=False)
    json_new(OUT/'before_after_qualification_counts.json',counts)
    print(json.dumps(counts,indent=2))


def preview():
    """Reconstruct twice independently; no call to fitting or ledger.append."""
    rows=read(OUT/'forty_stock_evidence_matrix.json')
    spec=read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    assert all(digest(Path(p))==h for p,h in spec['code_hashes'].items())
    assert digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')==spec['original_artifact_sha256']
    protocol=read(OUT/'reviewed_preview_policy.json')
    assert protocol['review_code_sha256']==digest(Path(__file__))
    assert protocol['review_sha256']==sha(read(OUT/'interval_price_identity_review.json'))
    if sum(r['full_inference_eligibility'] for r in rows)<15:
        json_new(OUT/'inference_preview_receipt.json',dict(status='ABSTAIN',scores=None,recorder='OFF',genuine_predictions=0,genuine_outcomes=0))
        return
    timestamp=clock().isoformat()
    availability=[r['source_availability'] for r in rows if r['full_inference_eligibility']]
    availability += [read(OUT/'timestamped_independent_verification_receipt.json')['recorded_at'],protocol['reviewed_at']]
    outputs=[]
    for i in [1,2]:
        returns,_,_,_,_,_=reconstruct()
        result=frozen_preview(returns,rows,spec,protocol,cutoff=END,signal_session=SIGNAL,
                              preview_at=timestamp,source_availability=availability)
        outputs.append(result)
        json_new(OUT/f'read_only_preview_run{i}.json',result)
    assert outputs[0]==outputs[1]
    json_new(OUT/'inference_preview_receipt.json',dict(
        schema_version='B48_V3_DETERMINISTIC_READ_ONLY_PREVIEW_V1',recorded_at=clock().isoformat(),
        status=outputs[0]['status'],independent_reconstructions=2,exact_equal=True,
        preview_output_sha256=sha(outputs[0]),input_hash=outputs[0]['input_hash'],
        model_hash=spec['artifact_hash'],original_model_sha256=spec['original_artifact_sha256'],
        policy_sha256=digest(OUT/'reviewed_preview_policy.json'),
        review_sha256=digest(OUT/'interval_price_identity_review.json'),
        forecast_scores=len(outputs[0]['scores']),cutoff=END,signal_session=SIGNAL,
        source_availability=availability,preview_at=timestamp,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,
        broker_orders=False,committed=False,activation_approved=False,
        semantics='Frozen20-session ranking scores, not expected monetary returns, alpha, fills or P&L. Never backdated or registered as genuine predictions.'))
    print('Two identical read-only real-input frozen Ridge previews;',len(outputs[0]['scores']),'scores; recorder OFF')


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['review','preview']);a=p.parse_args()
    {'review':review,'preview':preview}[a.command]()
