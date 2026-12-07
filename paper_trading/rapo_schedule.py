"""Read-only, calendar-driven standby checks. No market collection or trading callback."""
import asyncio
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import tempfile
from zoneinfo import ZoneInfo

from .rapo import ROOT, snapshot
from .rapo_db import Postgres

ZONE = ZoneInfo('Asia/Kolkata')
CALENDAR = ROOT / 'outputs/b4_9_1/v1/exchange_calendar_revision4.json'
CALENDAR_HASH = '835910dee13eeb7d2bc18736e8ad315e5398fccf3c3d061862d6010f13725808'


def exchange_calendar():
    raw = CALENDAR.read_bytes()
    if hashlib.sha256(raw).hexdigest() != CALENDAR_HASH:
        raise ValueError('Calendar binding mismatch')
    return json.loads(raw)


def completed_session(at):
    if at.tzinfo is None:
        raise ValueError('Timezone-aware clock required')
    calendar = exchange_calendar()
    if at.astimezone(ZONE).strftime('%Y-%m') not in calendar['complete_months']:
        return None
    return max((row['date'] for row in calendar['sessions'] if row.get('completion_barrier')
                and datetime.fromisoformat(row['completion_barrier']) <= at), default=None)


def session_phase(at):
    if at.tzinfo is None:
        raise ValueError('Timezone-aware clock required')
    calendar = exchange_calendar()
    local = at.astimezone(ZONE)
    day = local.date().isoformat()
    if day[:7] not in calendar['complete_months']:
        return 'CALENDAR_UNAVAILABLE'
    rows = [s for s in calendar['sessions'] if s['date'] == day]
    if not rows:
        return 'NON_SESSION'
    if len(rows) != 1:
        return 'SESSION_AMBIGUOUS'
    row = rows[0]
    for field, phase in [('start','PRE_OPEN'), ('normal_close','SCHEDULED_SESSION'), ('completion_barrier','AWAITING_RECONCILIATION')]:
        if not row.get(field):
            return 'SESSION_AMBIGUOUS'
        if at < datetime.fromisoformat(row[field]):
            return phase
    return 'POST_CLOSE'


def publish(path, data, once=False):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode='w') as tmp:
        name = Path(tmp.name)
        try:
            json.dump(data, tmp, indent=2)
            tmp.flush()
            os.fsync(tmp.fileno())
            if once:
                try:
                    os.link(name, path)
                except FileExistsError:
                    pass
            else:
                os.replace(name, path)
        finally:
            name.unlink(missing_ok=True)


def tick(base, at):
    phase = session_phase(at)
    data = dict(at=at.isoformat(), session_phase=phase, collector='OFF', study=snapshot(base))
    if phase == 'POST_CLOSE':
        day = at.astimezone(ZONE).date().isoformat()
        if isinstance(base, Postgres):
            base.record_observation(day, data)
        else:
            publish(base/'daily_reports'/f'{day}-standby.json', data, once=True)
    if not isinstance(base, Postgres):
        publish(base/'health'/'standby.json', data)
    return data


async def monitor(base):
    while True:
        try:
            await asyncio.to_thread(tick, base, datetime.now(ZONE))
        except (ValueError, OSError, KeyError, RuntimeError) as error:
            publish(base/'health'/'standby.json', dict(status='REVIEW_REQUIRED', reason=type(error).__name__))
        await asyncio.sleep(60)


def local_observations(base):
    for path in sorted((base / 'daily_reports').glob('????-??-??-standby.json'))[-186:]:
        try:
            yield path.name[:10], json.loads(path.read_bytes())
        except (OSError, ValueError):
            continue


def standby_history(base):
    """Expose existing daily study observations in chronological order."""
    rows = []
    reports = base.observations() if isinstance(base, Postgres) else local_observations(base)
    for session, report in reports:
        try:
            observed = datetime.fromisoformat(report['at']).astimezone(ZONE)
            if report['session_phase'] != 'POST_CLOSE' or session != observed.date().isoformat():
                continue
            rows.append(dict(session=session, observed_at=report['at'],
                             collector=report['collector'], portfolios=[
                                 {field: row.get(field) for field in ('id', 'status', 'nav', 'cash', 'trade_count')}
                                 for row in report['study']['portfolios']
                             ]))
        except (ValueError, KeyError, TypeError):
            continue
    return {'sessions': rows}
