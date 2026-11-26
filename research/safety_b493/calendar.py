"""Require the actual reviewed five-session deadline, never infer 2027 dates."""
from research.protocol_b49.core import decision_window,calendar_rows
from research.monthly_b491.calendar import validate_calendar,ready_after


def window(calendar,signal,*,now):
    validate_calendar(calendar,now=now)
    cut,decision,horizon=decision_window(calendar,signal)
    rows,dates=calendar_rows(calendar);end=dates.index(horizon[-1]['date'])
    if end+5>=len(rows):raise ValueError('CENSORING_DEADLINE_CALENDAR_COVERAGE_MISSING')
    tail=rows[end+1:end+6]
    if any(r['date'][:7] not in calendar['complete_months'] for r in tail):
        raise ValueError('CENSORING_DEADLINE_MONTH_UNREVIEWED')
    for r in tail:ready_after(calendar,r['date'])
    return cut,decision,horizon,tail[-1]


def for_candidate(calendar,candidate,*,now):
    cut,decision,horizon,deadline=window(calendar,candidate['signal_session'],now=now)
    if [r['date'] for r in horizon]!=candidate['outcome_sessions'] or cut['date']!=candidate['cutoff']:
        raise ValueError('COMMITTED_HORIZON_CHANGED')
    if candidate.get('censoring_deadline')!=deadline['date']:raise ValueError('COMMITTED_DEADLINE_CHANGED')
    return deadline
