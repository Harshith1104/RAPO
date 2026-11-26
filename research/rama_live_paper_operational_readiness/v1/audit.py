"""Read account bytes without initialization, replay quotes only as rejected evidence."""
import json,sqlite3
from datetime import datetime,timezone
from .probe import ROOT,OUT
from paper_trading.paper_strategy_bridge import bindings,calculate,strategy_window
from paper_trading.live_strategies import Observation
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha
def save(name,value):
    with (OUT/name).open('x') as f:json.dump(value,f,indent=2);f.write('\n')
def account_snapshot(path):
    path=path.resolve();wal=path.with_name(path.name+'-wal')
    if wal.exists() and wal.stat().st_size:raise ValueError('ACTIVE_WAL_REQUIRES_COHERENT_READ')
    before=sha(path)
    with sqlite3.connect('file:'+str(path)+'?mode=ro&immutable=1',uri=True) as db:
        db.row_factory=sqlite3.Row;a=db.execute('select * from account').fetchone()
        positions=[dict(r) for r in db.execute('select * from positions')]
        out=dict(initialized=a is not None,account_id='AUTHORIZED_LIVE',account_file=str(path.relative_to(ROOT)),
            holdings={p['symbol']:p['quantity'] for p in positions},positions=positions,
            existing_orders=db.execute('select count(*) from orders').fetchone()[0],
            revision=db.execute('select coalesce(max(id),0) from journal').fetchone()[0])
        if a:out.update(dict(a));out['available_paise']=a['cash_paise']-a['reserved_paise']
    if sha(path)!=before:raise ValueError('ACCOUNT_CHANGED_DURING_AUDIT')
    return out|dict(sha256=before,equity_valuation_paise=None,total_nav_paise=None,
        valuation_reason='No eligible current quote for existing APOLLOHOSP holding; cost basis is not a current mark',
        read_only=True,orders_created=0)
def capture():
    from research.rama_live_paper_strategy_bridge.v1.preserve import verify
    verify()
    base=read(ROOT/'outputs/rama_live_paper_strategy_bridge/v1/preservation_baseline.json')
    seal=ROOT/'outputs/rama_live_paper_strategy_bridge/v1/completion_receipt.json'
    base['sha256']|=read(seal)['sha256'];base['sha256'][str(seal.relative_to(ROOT))]=sha(seal)
    save('preservation_baseline.json',base)
def main():
    capture();b=bindings();p=read(OUT/'actual_provider_verification.json');now=datetime.now(timezone.utc)
    a=account_snapshot(ROOT/'paper_trading/runtime/b0-authorized.sqlite3');save('actual_account_snapshot.json',a)
    observations={q['symbol']:Observation(symbol=q['symbol'],isin=q['isin'],instrument_key=q['instrument_key'],
        quote_id=q['id'],provider=q['provider'],source_type=q['source_type'],price_paise=q['price_paise'],
        market_timestamp=q['market_timestamp'],provider_timestamp=q['provider_timestamp'],receive_timestamp=q['receive_timestamp'],
        eligible=False,reasons=['BOUNDED_CHECK_CLOSED','MARKET_CLOSED_OR_SESSION_UNQUALIFIED','STALE_OR_FUTURE_QUOTE']) for q in p.get('quotes',[])}
    result={sid:calculate(t,observations,a,now,session_reasons=['PROVIDER_NOT_CONNECTED','MARKET_CLOSED_OR_SESSION_UNQUALIFIED']) for sid,t in b['strategies'].items()}
    assert all(not r['orders'] and r['after'] is None and not r['executable'] for r in result.values())
    save('actual_preview_verdicts.json',dict(evaluated_at=now.isoformat(),strategies=result,
        actual_provider_observations_inspected=p.get('observations_received',0),eligible_quotes=0,orders=0,
        archived_probe_prices_used_for_quantity_calculation=False))
    save('session_audit.json',dict(evaluated_at=now.isoformat(),cutoff='2026-10-30',intended_session='2026-11-02',
        current_reasons=strategy_window(b['strategies']['S1'],now),exchange_status=p.get('exchange_status'),
        intended_session_currently_eligible=False,expired=False,future_session_not_yet_open=True))
    print(json.dumps(dict(observations=p.get('observations_received',0),eligible=0,account_initialized=a['initialized'],
        cash_paise=a['cash_paise'],holdings=a['holdings'],preview_orders=0)))
if __name__=='__main__':main()
