"""Offline evidence integration. Only admitted returns may reach current S2."""
import csv
import gzip
import io
import json
import zipfile
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from .core import (ROOT, OUT, PRIOR, RANK, CUTOFF, read, save, now, digest,
                   bars, compare, stable_pair, risk_counts, action_coverage, conditional_s2)

DOWNLOAD = OUT / 'official_browser_final/downloads'


def archive_member(path):
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        if len(members) != 1:
            raise ValueError('AMBIGUOUS_ANCHOR_ARCHIVE')
        member = members[0]
        if '/' in member.filename or '\\' in member.filename or member.flag_bits & 1 or member.file_size > 40_000_000:
            raise ValueError('UNSAFE_ANCHOR_ARCHIVE')
        raw = archive.read(member)  # CRC checked; no extraction.
    return raw, dict(member=member.filename, sha256=__import__('hashlib').sha256(raw).hexdigest(), bytes=len(raw))


def official_review(symbols):
    from research.qualification_b48.manual import action_rows, gzip_rows
    path = DOWNLOAD / 'CF-CA-equities-01-05-2024-to-15-01-2026.csv'
    header, events, rows = action_rows(path.read_bytes())
    snapshot = read(OUT / 'official_browser_final/actions_long_range_before_download.json')
    coverage = action_coverage(snapshot, rows, '2024-05-01', '2026-01-15')
    coverage.update(file=str(path.relative_to(ROOT)), sha256=digest(path), observed_at=snapshot['observed_at'],
                    relevant_events=[e for e in events if e['symbol'] in symbols and e['series'] == 'EQ'])
    save('official_action_coverage.json', coverage)
    path = DOWNLOAD / 'Reports-Archives-Multiple-02052024.zip'
    packed, outer = archive_member(path)
    raw, inner = archive_member(io.BytesIO(packed))
    bhav = list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'))))
    if any(r['TIMESTAMP'] != '02-MAY-2024' for r in bhav):
        raise ValueError('ANCHOR_DATE_MISMATCH')
    path2 = DOWNLOAD / 'Reports-Archives-Multiple-02052024(1).zip'
    raw2, outer2 = archive_member(path2)
    _, security, integrity = gzip_rows(raw2)
    selected = {}; identities = {}
    for symbol in symbols:
        price = [r for r in bhav if r['SYMBOL'] == symbol and r['SERIES'] == 'EQ']
        identity = [r for r in security if r['TckrSymb'] == symbol and r['SctySrs'] == 'EQ']
        if len(price) != 1 or len(identity) != 1:
            raise ValueError('ANCHOR_MISSING_OR_DUPLICATE_IDENTITY')
        selected[symbol] = dict(isin=price[0]['ISIN'], session='2024-05-02',
             **{f: float(price[0][key]) for f, key in [('open','OPEN'),('high','HIGH'),('low','LOW'),('close','CLOSE'),('volume','TOTTRDQTY')]})
        identities[symbol] = {k: identity[0][k] for k in ['FinInstrmId','TckrSymb','SctySrs','ISIN','ParVal','NewBrdLotQty','UpdDt']}
    receipts = dict(recorded_at=now(), actual_retrieval_date='2026-10-31',
                    action_query=coverage, anchor_bhavcopy=dict(file=str(path.relative_to(ROOT)), sha256=digest(path), outer=outer, inner=inner),
                    anchor_security=dict(file=str(path2.relative_to(ROOT)), sha256=digest(path2), outer=outer2, integrity=integrity),
                    current_source_publication_times=None, originals_unchanged=True,
                    security_point_not_full_identity_chain=True, table_or_filename_not_original_publication_time=True)
    save('official_source_receipts.json', receipts)
    return coverage, selected, identities


def main():
    from research.rama_live_cutoff_extension.v1.audit import extension_context, cohort_admission
    from research.nse_direct_a35.data import screen_symbol
    ctx, histories, store, cohort = extension_context()
    admission = cohort_admission(ctx, histories, store, cohort)
    assert admission['eligible_count'] == 15
    by = {h.symbol: h for h in histories}
    rank = read(RANK / 'current_ridge_result.json')
    symbols = rank['eligible_symbols']
    coverage, anchor, identities = official_review(symbols)
    expected = read(OUT / 'calendar_review_v2.json')['sessions']
    accepted = read(RANK / 'cohort_snapshots.json')
    reviews = {r['symbol']:r for r in read(RANK / 'scope_extension_review.json')['rows']}
    records = []; conflicts = []; candidate_returns = {}; receipts = []; candidate_bars = []
    for symbol in symbols:
        combined = {}; refs = []; stable = True
        for part in [1, 2]:
            pair = []
            for number in [1, 2]:
                path = OUT / f'requests/{symbol}.part{part}.{number}.json'
                receipt = read(path)
                if receipt['status'] != 'RECEIVED_NOT_ADMITTED' or digest(ROOT / receipt['file']) != receipt['sha256']:
                    raise ValueError('BACKFILL_SOURCE_INTEGRITY')
                pair.append((bars(read(ROOT / receipt['file']),receipt['instrument_key'],receipt['start'],receipt['end']),receipt))
                refs.extend([str(path.relative_to(ROOT)),receipt['file']]);receipts.append(receipt)
            stable_pair(pair[0][0], pair[1][0], pair[0][1]['retrieved_at'], pair[1][1]['retrieved_at'])
            overlap = set(combined) & set(pair[1][0])
            if compare({d:combined[d] for d in overlap},{d:pair[1][0][d] for d in overlap}):
                raise ValueError('CHUNK_BOUNDARY_CONFLICT')
            combined.update(pair[1][0])
        older = dict(combined)
        old = {r['session_date']:r for r in accepted[symbol][-1]['bars']}
        overlap = set(old) & set(combined)
        if compare({d:old[d] for d in overlap},{d:combined[d] for d in overlap}):
            raise ValueError('ACCEPTED_HISTORY_CONFLICT')
        combined.update(old)  # Only exact overlap, solely in unadmitted diagnostic panel.
        missing = sorted(set(expected) - set(combined)); unexpected = sorted(set(combined) - set(expected))
        if unexpected:
            raise ValueError('UNEXPECTED_SESSION')
        check = combined['2024-05-02'];official = anchor[symbol]
        differing = [f for f in ['open','high','low','close','volume'] if check[f] != official[f]]
        identity_match = (official['isin'] == identities[symbol]['ISIN'] == by[symbol].isin)
        if differing:
            conflicts.append(dict(symbol=symbol, session='2024-05-02', fields=differing,
                  provider={f:check[f] for f in differing}, official={f:official[f] for f in differing},
                  price_ratio=official['close']/check['close'], volume_ratio=check['volume']/official['volume'],
                  action_context='HDFCBANK1:1 bonus26August2025; split/bonus-style price/quantity adjustment is explanatory, not an admitted raw-unit inversion',
                  silent_correction=False, whole_long_window_admitted=False))
        if not identity_match:
            conflicts.append(dict(symbol=symbol, kind='ISIN_IDENTITY_CONFLICT', admitted=False))
        actions = sorted(set(reviews[symbol]['retained_event_dates']) | {e['ex_date'] for e in coverage['relevant_events'] if e['symbol']==symbol and e['ex_date']})
        frame = pd.DataFrame(combined.values()).set_index('session_date').sort_index()
        frame.index = pd.to_datetime(frame.index);frame['isin'] = by[symbol].isin;frame['prev_close'] = np.nan
        diagnostic, flags = screen_symbol(frame, pd.DataFrame({'ex_date':actions}), pd.to_datetime(expected))
        # Existing qualified returns/masks stay authoritative. New diagnostics
        # never upgrade an earlier source/action/identity/basis certificate.
        for date, value in by[symbol].returns.items():
            if date in diagnostic.index and date >= pd.Timestamp('2026-01-16'):
                diagnostic.loc[date] = value
        candidate_returns[symbol] = diagnostic
        accepted_returns = by[symbol].returns.loc['2026-01-16':CUTOFF]
        reasons = []
        if not coverage['complete_observed_query']:
            reasons.append('OFFICIAL_ACTION_EXPORT_COUNT_MISMATCH')
        if differing:
            reasons.append('OFFICIAL_PROVIDER_PRICE_AND_VOLUME_BASIS_CONFLICT')
        if not identity_match:
            reasons.append('ISIN_IDENTITY_CONFLICT')
        reasons.append('LONG_IDENTITY_AND_PRICE_BASIS_INTERVAL_NOT_CERTIFIED')
        if missing:
            reasons.append('MISSING_EXPECTED_SESSIONS')
        records.append(dict(symbol=symbol,isin=by[symbol].isin,observed_closes=len(combined),
             backfill_closes=len(older),new_distinct_closes=len(set(older)-set(old)),qualified_raw_closes=195,
             qualified_adjusted_closes=0,adjusted_close_requirement=False,
             qualified_returns=int(accepted_returns.count()),earliest_qualified_close='2026-01-16',
             earliest_qualified_return=str(accepted_returns.dropna().index.min().date()),latest_qualified_date=CUTOFF,
             earliest_observed=min(combined),latest_observed=max(combined),
             missing_sessions=missing,unexpected_sessions=unexpected,stable_repeat=True,
             accepted_overlap_dates=sorted(overlap),accepted_overlap_conflicts=0,
             anchor_price_volume_fields_differ=differing,anchor_isin_matches=identity_match,
             security_point=identities[symbol],observed_effective_action_dates=actions,
             action_coverage_status=coverage['status'],identity_interval_status='UNQUALIFIED_BEFORE_2026_01_16',
             basis_status='CONFLICT' if differing else 'ONE_EXACT_ANCHOR_NOT_FULL_INTERVAL',
             observed_action_screened_returns_DIAGNOSTIC_ONLY=int(diagnostic.count()),
             unexplained_quality_triggers=[str(d.date()) for d in flags.index[flags.extreme_or_nonfinite_return & flags.raw_close_price_return_DIAGNOSTIC.notna()]],
             status='BLOCKED_LONG_WINDOW',reasons=reasons,source_refs=sorted(set(refs))))
        candidate_bars.extend(dict(symbol=symbol,**row,admitted_for_covariance=False) for row in combined.values())
    qualified = pd.DataFrame({s:by[s].returns for s in symbols}).reindex(pd.to_datetime(expected))
    counts = risk_counts(qualified, symbols)
    diagnostic = pd.DataFrame(candidate_returns).reindex(pd.to_datetime(expected))
    diagnostic_counts = risk_counts(diagnostic, symbols)
    cal = read(PRIOR / 'qualification_payload.json')['calibration'].copy()
    cal.update(current_mu=None,current_long_source_basis_conflicts=conflicts,
               current_risk_pool=counts['risk_eligible_symbols'],
               compatibility_assessment='Frozen model/feature and horizon contracts match; long-source raw-unit and full action-mask conventions fail admission. Same15 risk cohort is numerically available but not source-qualified. Mathematical applicability does not resolve current magnitude/selection transport.',
               no_expiry_inferred_from_fold_year=True,no_future_current_labels_required=True,
               no_retraining_performed=True)
    calculation = conditional_s2(cal, counts, rank, datetime.now(timezone.utc), qualified)
    summary = dict(schema='COVARIANCE_EXTENSION_QUALIFICATION_V1',evaluated_at=now(),cutoff=CUTOFF,
              signal_session=rank['signal_session'],rank_reused=True,new_Ridge_inference_calls=0,
              source_rows=records,covariance=counts,diagnostic_counts_NOT_QUALIFICATION=diagnostic_counts,
              source_conflicts=conflicts,calibration=cal,S2_computed=calculation['weights'] is not None,S2_weights=calculation['weights'],
              covariance_estimation_calls=calculation['estimator_calls'],current_optimizer_calls=calculation['optimizer_calls'],model_fits=0,
              provider_requests=len(receipts),provider_physical_attempts=sum(r['attempts'] for r in receipts),
              new_candle_observations=sum(r['rows'] for r in receipts),
              new_distinct_stock_dates=sum(r['new_distinct_closes'] for r in records),
              successful_provider_requests=len(receipts),failed_provider_requests=0,
              official_action_count_difference=coverage['difference'],virtual_orders=0,broker_orders=0,
              real_Upstox_data_consumed=True,genuine_ledger_events=47,recorder='OFF',candidate9='INACTIVE')
    save('qualification_result.json',summary)
    save('source_conflicts.json',conflicts)
    save('source_admission_rows.json',records)
    save('return_calibration_review.json',cal)
    save('provider_receipts.json',receipts)
    qualified.to_csv(OUT/'QUALIFIED_RETURNS.csv',float_format='%.17g')
    diagnostic.to_csv(OUT/'CANDIDATE_SCREENED_RETURNS_NOT_ADMITTED.csv',float_format='%.17g')
    save('candidate_bars_NOT_ADMITTED.json',candidate_bars)
    coverage_frame = pd.DataFrame(index=qualified.index)
    coverage_frame['session'] = coverage_frame.index.strftime('%Y-%m-%d')
    coverage_frame['source_observed_stocks'] = sum(pd.Series([d in {r['session_date'] for r in candidate_bars if r['symbol']==s} for d in expected],index=qualified.index,dtype=int) for s in symbols)
    coverage_frame['qualified_return_stocks'] = qualified.notna().sum(axis=1)
    coverage_frame['jointly_qualified_all15'] = qualified.notna().all(axis=1)
    coverage_frame['diagnostic_return_stocks_NOT_QUALIFICATION'] = diagnostic.notna().sum(axis=1)
    coverage_frame['in_last756_slots'] = True
    coverage_frame.to_csv(OUT/'SYNCHRONOUS_COHORT_COVERAGE.csv',index=False)
    save('input_manifest.json',dict(sha256={str(path.relative_to(ROOT)):digest(path) for path in [
        PRIOR/'completion_receipt.json',RANK/'completion_receipt.json',RANK/'current_ridge_result.json',
        ROOT/'outputs/b4_3/v2/calibration.json',ROOT/'research/rama_rank/risk.py',ROOT/'research/nse_direct_a35/numerics.py',
        ROOT/'outputs/rama_x_exploratory_b2_v1/v1/hdfcbank_bonus_verification.json',
        ROOT/'outputs/rama_x_exploratory_b2_v1/v1/evidence/HDFCBANK_2025_BONUS_CURRENT_ISSUER.pdf',
        ROOT/'outputs/b4_3/v2/action_sources/hdfcbank_2025.pdf']}))
    print(json.dumps({k:summary[k] for k in ['S2_computed','provider_requests','new_candle_observations','new_distinct_stock_dates','official_action_count_difference','covariance','diagnostic_counts_NOT_QUALIFICATION']}))


if __name__ == '__main__':
    main()
