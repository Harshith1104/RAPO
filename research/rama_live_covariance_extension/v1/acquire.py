"""Bounded authenticated daily-history GETs; save originals outside admitted data."""
import os
import time
import hashlib
import sys
from datetime import datetime, timezone
from paper_trading.b3_config import load_settings, silence_upstream_logs
from research.prospective_b45.provider import HistoricalCandleSource, SourceFailure
from .core import ROOT, OUT, RANK, read, save, now, bars, compare, stable_pair


def private(raw):
    h = hashlib.sha256(raw).hexdigest()
    path = OUT / 'private' / (h + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
    return str(path.relative_to(ROOT)), h


def prepare():
    cohort = read(RANK / 'cohort_plan.json')['cohort']
    save('acquisition_plan.json', dict(recorded_at=now(), cohort=cohort,
         pilot='ICICIBANK', start='2024-05-01', end='2026-01-16',
         ranges=[['2024-05-01', '2025-01-16'], ['2025-01-16', '2026-01-16']],
         max_logical_requests=60, max_physical_attempts=120, per_request_bytes=4000000,
         transport_retry_bound=2, delay_seconds_at_least=.5, repeat_separation_seconds=2,
         private_local_read_only=True, source_scope='Existing authenticated historical-candle V3 only',
         permission_basis='Explicit user mission + existing account access + documented daily-history API; no redistribution or scraping rights inferred',
         official_documentation='https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/',
         rate_limits='https://upstox.com/developer/api-documentation/rate-limiting/',
         range_basis='Local candidate calendar suggests427 closes before/including the Jan16 anchor; combined with195 accepted closes gives621 raw slots before action/quality exclusions. This bounds the missing409/411-return search; no existing2026 history is refetched beyond one boundary anchor.',
         data_not_admitted_on_receipt=True, source_publication_at=None,
         stop_on=['AUTHENTICATION_REJECTED', 'ACCESS_DENIED', 'RATE_LIMITED_STOP',
                  'PROVIDER_UNAVAILABLE', 'RESPONSE_VALIDATION_FAILED', 'SOURCE_CONFLICT'],
         new_actions_requests=0, new_master_requests=0, orders=0))


def run(pilot=False):
    plan = read(OUT / 'acquisition_plan.json')
    run_receipt = OUT / ('provider_run_pilot.json' if pilot else 'provider_run_cohort.json')
    if run_receipt.exists():
        print('Bounded run already recorded; no credentials loaded and no refetch')
        return
    if (OUT / 'provider_stop.json').exists():
        print('Existing fixed stop; no further requests')
        return
    if not pilot:
        proof = read(OUT / 'provider_run_pilot.json')
        if proof['stop_reason'] or proof['completed_symbols'] != [plan['pilot']]:
            raise ValueError('PILOT_NOT_CONTENT_STABLE')
    summary = dict(started_at=now(), logical_requests=0, successful_requests=0,
                   secure_loader_used=True, credentials_logged=False, token_refresh=False,
                   completed_symbols=[], stop_reason=None, orders=0)
    silence_upstream_logs()
    settings = load_settings()
    source = HistoricalCandleSource(settings)
    if settings.error or not settings.enabled or not settings.token:
        summary['stop_reason'] = 'SOURCE_CONFIGURATION_UNAVAILABLE'
        save('provider_stop.json', dict(reason=summary['stop_reason'], at=now(), requests=0))
        save('provider_run_pilot.json' if pilot else 'provider_run_cohort.json', summary)
        return
    mapping = read(ROOT / 'outputs/rama_live_signal_qualification/v1/current_identity.json')
    if (datetime.now(timezone.utc) - datetime.fromisoformat(mapping['observed_at'])).total_seconds() > 86400:
        summary['stop_reason'] = 'CURRENT_MAPPING_EXPIRED'
        save('provider_stop.json', dict(reason=summary['stop_reason'], at=now(), requests=0))
        save('provider_run_pilot.json' if pilot else 'provider_run_cohort.json', summary)
        return
    order = [plan['pilot']] if pilot else [s for s in plan['cohort'] if s != plan['pilot']]
    accepted = read(RANK / 'cohort_snapshots.json')
    for symbol in order:
        key = mapping['instruments'][symbol]['current_identity']['instrument_key']
        accumulated = {}
        for part, (start, end) in enumerate(plan['ranges'], 1):
            snapshots = []
            for number in [1, 2]:
                name = f'requests/{symbol}.part{part}.{number}.json'
                if (OUT / name).exists():
                    raise ValueError('REQUEST_ALREADY_RECORDED_NO_REFETCH')
                summary['logical_requests'] += 1
                rec = dict(symbol=symbol, instrument_key=key, kind='daily', part=part,
                           snapshot=number, start=start, end=end, started_at=now(), source_published_at=None)
                try:
                    raw, meta = source.get('daily', key, start, end)
                    rec.update(meta)
                    rec['file'], rec['sha256'] = private(raw)
                    parsed = bars(__import__('json').loads(raw), key, start, end)
                    rec.update(status='RECEIVED_NOT_ADMITTED', rows=len(parsed),
                               earliest=min(parsed), latest=max(parsed), bytes=len(raw))
                    snapshots.append((parsed, rec))
                    summary['successful_requests'] += 1
                except SourceFailure as error:
                    rec.update(status=str(error), retrieved_at=now())
                    summary['stop_reason'] = str(error)
                except (ValueError, KeyError, TypeError, OSError):
                    rec.update(status='RESPONSE_VALIDATION_FAILED', retrieved_at=now())
                    summary['stop_reason'] = 'RESPONSE_VALIDATION_FAILED'
                save(name, rec)
                print(symbol, part, number, rec['status'], flush=True)
                if summary['stop_reason']:
                    break
                if number == 1:
                    time.sleep(2.1)
            if summary['stop_reason']:
                break
            first, second = snapshots
            conflicts = compare(first[0], second[0])
            existing = {r['session_date']: r for r in accepted[symbol][-1]['bars']}
            overlap = set(existing) & set(second[0])
            overlap_conflicts = compare({d: existing[d] for d in overlap}, {d: second[0][d] for d in overlap})
            boundary = set(accumulated) & set(second[0])
            boundary_conflicts = compare({d: accumulated[d] for d in boundary}, {d: second[0][d] for d in boundary})
            try:
                gap = stable_pair(first[0], second[0], first[1]['retrieved_at'], second[1]['retrieved_at'])
            except ValueError:
                gap = None
            receipt = dict(symbol=symbol, part=part, repeat_conflicts=conflicts,
                           prior_overlap_dates=sorted(overlap), prior_overlap_conflicts=overlap_conflicts,
                           chunk_boundary_dates=sorted(boundary), chunk_boundary_conflicts=boundary_conflicts,
                           repeat_gap_seconds=gap, admitted=False)
            save(f'reconciliation/{symbol}.part{part}.json', receipt)
            if conflicts or overlap_conflicts or boundary_conflicts or gap is None:
                summary['stop_reason'] = 'SOURCE_CONFLICT'
                break
            accumulated.update(second[0])
        if summary['stop_reason']:
            save('provider_stop.json', dict(reason=summary['stop_reason'], at=now(), symbol=symbol,
                                          no_further_provider_requests=True, no_token_refresh=True))
            break
        summary['completed_symbols'].append(symbol)
    summary['finished_at'] = now()
    save('provider_run_pilot.json' if pilot else 'provider_run_cohort.json', summary)
    print(summary, flush=True)


if __name__ == '__main__':
    if '--prepare' in sys.argv:
        prepare()
    else:
        run('--pilot' in sys.argv)
