"""Read-only end-of-day marks for the existing saved paper account."""
from datetime import datetime

from .rapo_schedule import ZONE


def saved_account_at_close(db, close, instruments):
    account = db.execute('SELECT * FROM account WHERE id=1').fetchone()
    if account is None:
        return {'account': None, 'fees_paise': None, 'orders': [], 'valuation_session': None}
    epoch = account['epoch']
    session = close['session']
    latest = db.execute('SELECT timestamp FROM journal WHERE epoch=? ORDER BY id DESC LIMIT 1',
                        (epoch,)).fetchone()
    # A newer account balance must never be presented as an older end-of-day balance.
    temporal_match = bool(session and latest and
                          datetime.fromisoformat(latest['timestamp']).astimezone(ZONE).date().isoformat() <= session)
    held = db.execute('SELECT * FROM positions ORDER BY symbol').fetchall()
    positions = []
    for position in held:
        symbol = position['symbol']
        trade_identities = {row['isin'] for row in db.execute(
            """SELECT DISTINCT q.isin FROM orders o LEFT JOIN quotes q ON q.id=o.quote_id
               WHERE o.epoch=? AND o.status='FILLED' AND o.symbol=?""", (epoch, symbol)
        )}
        expected = instruments.get(symbol, {}).get('isin')
        mark = close['prices'].get(symbol) if temporal_match and expected and trade_identities == {expected} else None
        value = position['quantity'] * mark if mark is not None else None
        positions.append(dict(position, mark_paise=mark, market_value_paise=value,
                              unrealized_paise=value - position['cost_paise'] if value is not None else None,
                              mark_status='NSE closing price' if mark is not None else 'Close unavailable'))
    complete = all(row['mark_paise'] is not None for row in positions)
    equity = account['cash_paise'] + sum(row['market_value_paise'] for row in positions) if complete else None
    fees, realized = db.execute(
        """SELECT COALESCE(SUM(fee_paise),0), COALESCE(SUM(gross_realized_paise-fee_paise),0)
           FROM orders WHERE epoch=? AND status='FILLED'""", (epoch,)
    ).fetchone()
    orders = [dict(row) for row in db.execute(
        """SELECT id, epoch, symbol, side, quantity, status, reason, price_paise,
                  fee_paise, quote_id, source_type, fill_assumption, created_at
           FROM orders WHERE epoch=? ORDER BY created_at DESC, id DESC LIMIT 4""", (epoch,)
    )]
    return {
        'account': dict(initialized=True, epoch=epoch, cash_paise=account['cash_paise'],
                        available_paise=account['cash_paise'] - account['reserved_paise'],
                        initial_paise=account['initial_paise'], reserved_paise=account['reserved_paise'],
                        fee_bps=account['fee_bps'], total_pnl_paise=equity - account['initial_paise'] if equity is not None else None,
                        positions=positions, valuation_paise=equity,
                        unrealized_paise=sum(row['unrealized_paise'] for row in positions) if complete else None,
                        realized_net_fees_paise=realized),
        'fees_paise': fees,
        'orders': orders,
        'valuation_session': session if any(row['mark_paise'] is not None for row in positions) else None,
    }
