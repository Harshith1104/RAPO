"""Atomic modeled settlement for isolated RAPO study ledgers.

Funding and approval are upstream operations. No API or service path creates
a funding record. This module has no network client or legacy-account handle.
"""
from dataclasses import dataclass
from datetime import date
import calendar
import json
from contextlib import closing
import sqlite3

from .rapo import ledger
from .rapo_fill import modeled_fill


def anniversary(start: date, months: int) -> date:
    year, month = divmod(start.year * 12 + start.month - 1 + months, 12)
    day = min(start.day, calendar.monthrange(year, month + 1)[1])
    return date(year, month + 1, day)


def balances(db):
    cash = None
    positions = {}
    for kind, raw in db.execute('SELECT kind,body FROM events ORDER BY seq'):
        event = json.loads(raw)
        if kind == 'FUND' and cash is None:
            cash = event['capital_paise']
            if type(cash) is not int or cash <= 0:
                raise ValueError('Invalid funding record')
        elif kind == 'FILL' and cash is not None:
            symbol = event['isin']
            units = event['quantity'] if event['side'] == 'BUY' else -event['quantity']
            positions[symbol] = positions.get(symbol, 0) + units
            cash += event['cash_delta_paise']
            if positions[symbol] < 0 or cash < 0:
                raise ValueError('Invalid ledger balance')
        else:
            raise ValueError('Unrecognized or out-of-order ledger event')
    return cash, positions


def apply_fill(cash, positions, fill, isin, reserve_paise):
    buy = fill['side'] == 'BUY'
    shares = positions.get(isin, 0) + (fill['quantity'] if buy else -fill['quantity'])
    if shares < 0:
        raise ValueError('Short sale prohibited')
    cash += fill['cash_delta_paise']
    if cash < (reserve_paise if buy else 0):
        raise ValueError('Insufficient cash')
    positions[isin] = shares
    return cash


def prior_decision(db, decision_id):
    return [json.loads(row[0]) for row in db.execute(
        """SELECT body FROM events WHERE kind='FILL' AND json_extract(body,'$.decision_id')=?
           ORDER BY seq""", (decision_id,),
    )]


def settle(base, strategy, decision_id, quote, identity, provider, at, side, quantity, costs, reserve_paise):
    """One immutable instruction per decision and ISIN. Caller qualifies the basket."""
    if not decision_id or type(reserve_paise) is not int or reserve_paise < 0:
        raise ValueError('Invalid instruction')
    isin = identity['isin']
    event_id = json.dumps([decision_id, isin], separators=(',', ':'))
    # mode=rw prevents sqlite from silently creating a missing ledger.
    with closing(sqlite3.connect(ledger(base, strategy).as_uri() + '?mode=rw', uri=True)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT id FROM identity').fetchall() != [(strategy,)]:
            raise ValueError('Portfolio identity mismatch')
        if any(receipt.get('basket') for receipt in prior_decision(db, decision_id)):
            raise ValueError('Decision requires basket replay')
        prior = db.execute('SELECT kind,body FROM events WHERE event_id=?', (event_id,)).fetchone()
        if prior:
            receipt = json.loads(prior[1])
            if prior[0] != 'FILL' or (receipt['side'], receipt['quantity']) != (side, quantity):
                raise ValueError('Conflicting replay')
            return receipt
        cash, positions = balances(db)
        if cash is None:
            raise ValueError('Unfunded portfolio')
        fill = modeled_fill(quote, identity, provider, at, side, quantity, costs)
        apply_fill(cash, positions, fill, isin, reserve_paise)
        receipt = dict(fill, decision_id=decision_id, isin=isin, instrument_key=identity['instrument_key'])
        db.execute('INSERT INTO events(event_id,utc,kind,body) VALUES (?,?,?,?)',
                   (event_id, at.isoformat(), 'FILL', json.dumps(receipt, sort_keys=True)))
        return receipt


@dataclass(frozen=True)
class PaperInstruction:
    quote: object
    identity: dict
    side: str
    quantity: int


def settle_basket(base, strategy, decision_id, instructions, provider, at, costs, reserve_paise):
    """Commit a previously qualified rebalance together, or leave the ledger untouched."""
    if not isinstance(decision_id, str) or not decision_id.strip() or type(reserve_paise) is not int or reserve_paise < 0:
        raise ValueError('Invalid basket controls')
    orders = sorted(instructions, key=lambda item: (item.side != 'SELL', item.identity['isin']))
    if not orders or len({item.identity['isin'] for item in orders}) != len(orders):
        raise ValueError('Basket requires unique security identities')
    planned = [(item.identity['isin'], item.identity['instrument_key'], item.side, item.quantity)
               for item in orders]
    with closing(sqlite3.connect(ledger(base, strategy).as_uri() + '?mode=rw', uri=True)) as db, db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT id FROM identity').fetchall() != [(strategy,)]:
            raise ValueError('Portfolio identity mismatch')
        prior = prior_decision(db, decision_id)
        if prior:
            committed = [(fill['isin'], fill['instrument_key'], fill['side'], fill['quantity']) for fill in prior]
            if planned != committed or not all(fill.get('basket') is True for fill in prior):
                raise ValueError('Conflicting replay')
            return prior
        cash, positions = balances(db)
        if cash is None:
            raise ValueError('Unfunded portfolio')
        receipts = []
        for item in orders:
            fill = modeled_fill(item.quote, item.identity, provider, at, item.side, item.quantity, costs)
            isin = item.identity['isin']
            cash = apply_fill(cash, positions, fill, isin, reserve_paise)
            receipts.append(dict(fill, isin=isin, instrument_key=item.identity['instrument_key'],
                                 decision_id=decision_id, basket=True))
        if cash < reserve_paise:
            raise ValueError('Insufficient cash reserve')
        db.executemany(
            "INSERT INTO events(event_id,utc,kind,body) VALUES (?,?,'FILL',?)",
            [(json.dumps([decision_id, fill['isin']], separators=(',', ':')),
              at.isoformat(), json.dumps(fill, sort_keys=True)) for fill in receipts],
        )
        return receipts
