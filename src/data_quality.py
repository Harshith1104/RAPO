"""Read-only price-cache audit. This module never repairs data silently."""
from pathlib import Path
import numpy as np
import pandas as pd


def audit_prices(prices, backup_path=None):
    rows = []
    returns = np.log(prices / prices.shift(1))
    rows.extend([
        {'check': 'rows', 'status': 'info', 'detail': str(len(prices))},
        {'check': 'date_range', 'status': 'info',
         'detail': f'{prices.index.min().date()} through {prices.index.max().date()}'},
        {'check': 'duplicate_dates', 'status': 'pass' if prices.index.is_unique else 'fail',
         'detail': str(int(prices.index.duplicated().sum()))},
        {'check': 'missing_values', 'status': 'pass' if not prices.isna().any().any() else 'fail',
         'detail': str(prices.isna().sum().to_dict())},
        {'check': 'nonpositive_prices', 'status': 'pass' if (prices > 0).all().all() else 'fail',
         'detail': str(int((prices <= 0).sum().sum()))},
        {'check': 'absolute_log_return_over_20pct',
         'status': 'pass' if not (returns.abs() > .20).any().any() else 'review',
         'detail': str(int((returns.abs() > .20).sum().sum()))},
    ])
    known = [pd.Timestamp('2019-12-19'), pd.Timestamp('2019-12-20')]
    present = [d.date().isoformat() for d in known if d in prices.index]
    detail = f'present_in_active_cache={present}'
    if backup_path and Path(backup_path).exists():
        backup = pd.read_csv(backup_path, index_col=0, parse_dates=True)
        found = backup.reindex(known).dropna(how='all')
        detail += '; backup_values=' + found.to_json(date_format='iso')
    rows.append({'check': 'known_2019_12_19_20_vendor_anomaly',
                 'status': 'documented_exclusion' if not present else 'review',
                 'detail': detail})
    return pd.DataFrame(rows)
