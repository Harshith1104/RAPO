"""Source admission contracts for the frozen 600/756/126 covariance wrapper."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from research.prospective_b45.data import normalize

OUT = ROOT / 'outputs/rama_live_covariance_extension/v1'
PRIOR = ROOT / 'outputs/rama_live_markowitz_qualification/v1'
RANK = ROOT / 'outputs/rama_live_cutoff_extension/v1'
CUTOFF = '2026-10-30'
SIGNAL = '2026-11-02'


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text())


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(name, value):
    path = OUT / name
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def bars(body, key, start, end):
    if body.get('status') != 'success' or not isinstance(body.get('data', {}).get('candles'), list):
        raise ValueError('INVALID_ENVELOPE')
    result = {}
    for raw in body['data']['candles']:
        row = normalize(raw, key)
        date = row['session_date']
        if not start <= date <= end or date > CUTOFF:
            raise ValueError('OUT_OF_SCOPE_OR_FUTURE_CANDLE')
        if date in result:
            raise ValueError('DUPLICATE_SESSION')
        result[date] = row
    if not result:
        raise ValueError('EMPTY_HISTORY')
    return result


def compare(first, second):
    dates = sorted(set(first) | set(second))
    fields = ['open', 'high', 'low', 'close', 'volume', 'instrument_key']
    return [dict(session=date, fields=['missing_observation'] if date not in first or date not in second
                 else [f for f in fields if first[date][f] != second[date][f]])
            for date in dates if date not in first or date not in second
            or any(first[date][f] != second[date][f] for f in fields)]


def stable_pair(first, second, observed1, observed2):
    gap = (datetime.fromisoformat(observed2) - datetime.fromisoformat(observed1)).total_seconds()
    if gap < 2:
        raise ValueError('INSUFFICIENT_OBSERVATION_SEPARATION')
    differences = compare(first, second)
    if differences:
        raise ValueError('CONFLICTING_SOURCE_OBSERVATIONS')
    return gap


def action_coverage(snapshot, rows, start, end):
    import re
    if snapshot.get('url') != 'https://www.nseindia.com/companies-listing/corporate-filings-actions':
        raise ValueError('UNVERIFIED_ACTION_ORIGIN')
    controls = snapshot['visible_controls']
    def value(marker):
        matches = [r['value'] for r in controls if marker in r['html']]
        if len(matches) != 1:
            raise ValueError('AMBIGUOUS_ACTION_SCOPE')
        return matches[0]
    iso = lambda date: datetime.strptime(date, '%d-%m-%Y').date().isoformat()
    if iso(value('EQfromCA')) != start or iso(value('EQtoCA')) != end:
        raise ValueError('ACTION_RANGE_MISMATCH')
    if value('EQcompanyWrap') or value('CorporateActionsEqtyPLbl'):
        raise ValueError('FILTERED_ACTION_RANGE')
    match = re.search(r'Displaying\s+1-\d+\s+of\s+(\d+)\s+records', snapshot['body'])
    if not match:
        raise ValueError('ACTION_COUNT_UNOBSERVED')
    total = int(match[1])
    dates = [datetime.strptime(row['EX-DATE'], '%d-%b-%Y').date().isoformat() for row in rows]
    if any(not start <= date <= end for date in dates):
        raise ValueError('ACTION_EXPORT_OUT_OF_SCOPE')
    return dict(status='SUPPORTED' if total == len(rows) else 'BLOCKED_ACTION_EXPORT_COUNT_MISMATCH',
                start=start, end=end, visible_count=total, csv_data_rows=len(rows),
                difference=total-len(rows), complete_observed_query=total == len(rows),
                publication_timestamp_inferred=False)


def risk_counts(returns, symbols, cutoff=CUTOFF):
    if list(returns.columns) != list(symbols) or len(set(symbols)) != len(symbols):
        raise ValueError('STOCK_ORDER_MISMATCH')
    if returns.index.has_duplicates or not returns.index.is_monotonic_increasing:
        raise ValueError('SESSION_ALIGNMENT_INVALID')
    if any(str(d.date()) > cutoff for d in returns.index):
        raise ValueError('FUTURE_INPUT')
    values = returns.to_numpy()
    if np.isinf(values).any() or np.any(values <= -1):
        raise ValueError('INVALID_RETURN_UNITS')
    window = returns.tail(756)
    counts = {s: int(window[s].count()) for s in symbols}
    eligible = [s for s in symbols if counts[s] >= 600]
    common = window[eligible].dropna() if len(eligible) >= 15 else None
    all_common = window.dropna()
    qualified = common is not None and len(common) >= 126
    return dict(status='QUALIFIED' if qualified else 'BLOCKED',
                per_stock_valid_returns=counts, risk_eligible_symbols=eligible,
                total_slots=len(window), all_cohort_common_dates=len(all_common),
                estimator_common_dates=None if common is None else len(common),
                required_per_stock=600, maximum_slots=756, required_common_dates=126,
                requires_600_common_dates=False, estimator_called=False)


def interval_admission(evidence, start, end, at, expected_isin):
    reasons = []
    for kind in ['identity', 'actions', 'basis', 'calendar']:
        row = evidence.get(kind, {})
        if not row.get('supported') or row.get('start', '9999') > start or row.get('end', '') < end:
            reasons.append(kind.upper() + '_SCOPE_UNQUALIFIED')
        if not row.get('refs'):
            reasons.append(kind.upper() + '_EVIDENCE_MISSING')
        if row.get('reviewed_at') and datetime.fromisoformat(row['reviewed_at']) > at:
            reasons.append(kind.upper() + '_FUTURE_REVIEW')
        if row.get('expires_at') and datetime.fromisoformat(row['expires_at']) < at:
            reasons.append(kind.upper() + '_EVIDENCE_EXPIRED')
    if evidence.get('identity', {}).get('isin') != expected_isin:
        reasons.append('IDENTITY_OR_SHARE_UNIT_MISMATCH')
    if evidence.get('basis', {}).get('convention') != 'SCREENED_RAW_CLOSE_PRICE_RETURN':
        reasons.append('PRICE_BASIS_MISMATCH')
    if evidence.get('source_conflicts'):
        reasons.append('SOURCE_CONFLICT')
    return sorted(set(reasons))


def check_signal(rank, at):
    observed = datetime.fromisoformat(rank['evaluated_at'])
    deadline = datetime.fromisoformat(SIGNAL + 'T09:15:00+05:30')
    completed = datetime.fromisoformat(CUTOFF + 'T16:00:00+05:30')
    if not completed <= observed <= at < deadline:
        raise ValueError('SAVED_CURRENT_SIGNAL_CLOCK_INVALID')
    if rank['cutoff'] != CUTOFF or rank['signal_session'] != SIGNAL:
        raise ValueError('SAVED_SIGNAL_SCOPE_MISMATCH')


def s2_allowed(calibration, covariance, rank, at):
    check_signal(rank, at)
    return calibration.get('status') == 'QUALIFIED' and covariance.get('status') == 'QUALIFIED'


def conditional_s2(calibration, covariance, rank, at, admitted_returns):
    """Actual numerical path is unreachable unless all source/mean gates pass."""
    if not s2_allowed(calibration, covariance, rank, at):
        return dict(status='BLOCKED', weights=None, covariance=None, optimizer_calls=0, estimator_calls=0)
    if calibration.get('current_rank_model_hash') != rank.get('model_hash'):
        raise ValueError('CALIBRATION_MODEL_MISMATCH')
    if calibration.get('units') != 'daily_decimal_active_price_return' or calibration.get('horizon_input') != 20:
        raise ValueError('CALIBRATION_UNITS_OR_HORIZON_MISMATCH')
    symbols = rank['eligible_symbols']
    verified_counts = risk_counts(admitted_returns, symbols)
    if verified_counts['status'] != 'QUALIFIED':
        raise ValueError('ADMITTED_RETURN_COUNTS_CHANGED')
    from research.nse_direct_a35.numerics import estimate
    from research.rama_rank.core import daily_mu
    from research.rama_live_markowitz_qualification.v1.audit import compute_if_qualified
    history = admitted_returns.tail(756).dropna()
    matrix, diagnostics = estimate(history.to_numpy(), 'ledoit_wolf')
    scores = pd.Series(rank['scores']).reindex(symbols)
    pct = scores.rank(pct=True).to_numpy() - .5
    mean = daily_mu(pct, calibration['candidate'])
    calibrated = calibration | dict(current_mu=mean.tolist(), horizon_output=1)
    cov = dict(status='QUALIFIED', matrix=matrix.tolist(), symbols=symbols,
               units='daily_decimal_return_squared', cutoff=rank['cutoff'])
    result = compute_if_qualified(rank, calibrated, cov, np.zeros(len(symbols)))
    result.update(covariance=matrix.tolist(), covariance_diagnostics=diagnostics,
                  optimizer_calls=1, estimator_calls=1)
    return result
