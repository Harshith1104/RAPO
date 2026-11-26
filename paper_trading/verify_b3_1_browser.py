"""B3.1 genuine 40-symbol browser/SQLite trace and virtual-trading acceptance.

Owns8010 and a fresh isolated ledger; Vite5174 proxies8010. All mutations use
trusted Firefox input. Diagnostic HTTP and SQLite operations are read-only.
"""
import json,socket,sqlite3,subprocess,sys,time
from pathlib import Path
import httpx
from .b2_browser import Browser
from .b3_config import ROOT
from .engine import fee
from .verify_b2_5_browser import ReducedBrowser
from .verify_b3_1_visual import setup,stock,snapshot

def trade(b,symbol,side,quantity,*,mobile=False,authorized=True):
    if mobile:
        b.click("document.querySelector('.mq-trade-dock "+('.q-primary' if side=='BUY' else '.mq-sell-button')+"')")
        b.text('Virtual trading ticket')
    else:b.click("[...document.querySelectorAll('.q-sides button')].find(x=>x.textContent==="+json.dumps(side)+")")
    b.fill('#order-quantity',quantity)
    if not b.js("document.querySelector('#order-ack').checked"):b.click("document.querySelector('#order-ack')")
    b.wait(b.button('Review '+side)+'.disabled===false');b.click(b.button('Review '+side))
    b.text(f'Confirm {side} {quantity} {symbol}');snapshot(b,f'confirm_{symbol}_{side}.png')
    for _ in range(24):
        update=b.button('Review updated quote')
        if b.js('!!('+update+')'):
            if b.js(update+'.disabled'):time.sleep(.15);continue
            b.click(update)
        if not b.js("document.querySelector('#review-ack').checked"):b.click("document.querySelector('#review-ack')")
        place=b.button('Place '+('virtual ' if authorized else 'synthetic ')+side)
        if b.js(place+'.disabled'):time.sleep(.15);continue
        b.click(place)
        for _ in range(80):
            if b.js("!document.querySelector('.q-modal')"):
                b.text(f'{side} {quantity} {symbol} · '+('Upstox LTP virtual' if authorized else 'synthetic')+' fill');b.wait("!document.querySelector('dialog[open]')");return
            if b.js("document.querySelector('.q-modal')?.innerText.includes('Price changed or quote expired')"):break
            time.sleep(.05)
    raise AssertionError('Fresh exact-reference confirmation retries exhausted')

def main():
    run=sys.argv[1];workflow_only='--workflow-only' in sys.argv[2:]
    out=ROOT/'outputs/b3_1/v1'/run;out.mkdir(parents=True,exist_ok=False)
    db=ROOT/'paper_trading/runtime'/('b3_1-'+run+'.sqlite3')
    if db.exists():raise RuntimeError('Choose a fresh run; never overwrite a ledger')
    with socket.socket() as s:s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('127.0.0.1',8010))
    log=(out/'backend.log').open('x');process=None;checks=[];outages=[]
    c=httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=20)
    def note(name,**data):
        checks.append(dict(check=name,result='PASS',**data));(out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n');print(name,'PASS',flush=True)
    def start():
        code=f"from paper_trading.api import create_app;from paper_trading.b3_config import load_settings;import uvicorn;uvicorn.run(create_app({str(db)!r},provider_settings=load_settings()),host='127.0.0.1',port=8010,proxy_headers=False)"
        p=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
        for _ in range(300):
            if p.poll() is not None:raise RuntimeError('Isolated backend exited')
            try:
                st=c.get('/v2/instrument-status').json()
                if st['provider']['status']=='CONNECTED' and st['provider']['observations']>=1:return p
            except (httpx.HTTPError,KeyError):pass
            time.sleep(.1)
        p.terminate();p.wait(timeout=15);raise RuntimeError('No actual provider observations in bounded startup; no synthetic fallback')
    def account(auth=True):return c.get('/v2/account'+('?mode=AUTHORIZED_LIVE' if auth else '')).json()
    def activity(auth=True):return c.get('/v2/activity'+('?mode=AUTHORIZED_LIVE' if auth else '')).json()
    def settle(before,symbol,side,qty,auth=True):
        a=account(auth);ledger=activity(auth);order=ledger['orders'][0]
        assert (order['symbol'],order['side'],order['quantity'],order['status'])==(symbol,side,qty,'FILLED')
        assert order['fee_paise']==fee(qty*order['price_paise'],10)
        assert order['source_type']==('LIVE_OR_DELAYED_AUTHORIZED' if auth else 'DEMO_SYNTHETIC')
        assert a['cash_paise']==before['cash_paise']+(-1 if side=='BUY' else 1)*qty*order['price_paise']-order['fee_paise']
        assert a['cash_paise']>=0 and a['reserved_paise']==0
        for tx in {j['transaction_id'] for j in ledger['journal']}:
            assert sum(j['amount_paise'] for j in ledger['journal'] if j['transaction_id']==tx)==0
        note(f'ui_{symbol}_{side}_{qty}',order=order,cash_paise=a['cash_paise']);return a
    try:
        process=start()
        assert c.get('/v1/health').json()['broker'] is False
        with Browser(out) as b:
            b.cmd('session.subscribe',{'events':['network.beforeRequestSent']})
            setup(b);initial=account();assert initial['cash_paise']==100_000_000 and not initial['positions']
            assert not account(False)['initialized']
            coverage=[];symbols=sorted(c.get('/v2/instrument-status').json()['instruments'])
            if workflow_only:
                coverage=json.loads((ROOT/'outputs/b3_1/v1/browser-v4/coverage.json').read_text());symbols=[]
                assert len(coverage)==40 and all(x['sqlite_quote_match'] and x['provider_snapshot'] for x in coverage)
                note('prior_independent_coverage_evidence',path='outputs/b3_1/v1/browser-v4/coverage.json',current_run_repeats_coverage=False)
            for symbol in symbols:
                stock(b,symbol)
                rendered=json.loads(b.js("(()=>{const e=document.querySelector('.q-price');return JSON.stringify({text:e.textContent,...e.dataset,exactDisplay:e.textContent===new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2}).format(Number(e.dataset.pricePaise)/100)})})()"))
                with sqlite3.connect('file:'+str(db.with_name(db.stem+'-authorized.sqlite3'))+'?mode=ro',uri=True) as sql:
                    row=sql.execute('SELECT symbol,isin,source_type,price_paise,market_timestamp FROM quotes WHERE id=?',(rendered['quoteId'],)).fetchone()
                    evidence=json.loads(sql.execute('SELECT evidence_json FROM b3_quote_evidence WHERE quote_id=?',(rendered['quoteId'],)).fetchone()[0])
                status_response=c.get('/v2/instrument-status').json();status=status_response['instruments'][symbol]
                # An upstream reconnect can occur between rendered DOM and GET.
                # Re-observe, never count evidence from a previous generation.
                for _ in range(3):
                    if evidence['generation']==status_response['provider']['connection_generation'] and status['subscription_requested'] and status['provider_snapshot_received']:break
                    time.sleep(.5);stock(b,symbol)
                    rendered=json.loads(b.js("(()=>{const e=document.querySelector('.q-price');return JSON.stringify({text:e.textContent,...e.dataset,exactDisplay:e.textContent===new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2}).format(Number(e.dataset.pricePaise)/100)})})()"))
                    with sqlite3.connect('file:'+str(db.with_name(db.stem+'-authorized.sqlite3'))+'?mode=ro',uri=True) as sql:
                        row=sql.execute('SELECT symbol,isin,source_type,price_paise,market_timestamp FROM quotes WHERE id=?',(rendered['quoteId'],)).fetchone()
                        evidence=json.loads(sql.execute('SELECT evidence_json FROM b3_quote_evidence WHERE quote_id=?',(rendered['quoteId'],)).fetchone()[0])
                    status_response=c.get('/v2/instrument-status').json();status=status_response['instruments'][symbol]
                assert row and row[0]==symbol and row[1]==status['current_identity']['isin']
                assert row[2]=='LIVE_OR_DELAYED_AUTHORIZED' and row[3]==int(rendered['pricePaise']) and row[4]==rendered['marketTimestamp']
                assert rendered['exactDisplay'] and evidence['instrument_key']==status['current_identity']['instrument_key']
                assert evidence['generation']==status_response['provider']['connection_generation'] and evidence['provider_timestamp_ms']>0
                coverage.append(dict(symbol=symbol,generation=evidence['generation'],mapping=status['mapping_status'],instrument_key=evidence['instrument_key'],isin=row[1],identity_relationship=status.get('identity_relationship'),subscription_requested=status['subscription_requested'],provider_snapshot=status['provider_snapshot_received'],initial_feed_tag=status['initial_feed_tag_received'],provider_changes=status['metrics'].get('price_changes',0),browser=rendered,quote_state=status['state'],eligible_for_paper=status['eligible_for_paper'],sqlite_quote_match=True))
                (out/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
                if symbol in ('RELIANCE','ADANIPORTS','HDFCBANK','ICICIBANK','INFY','TCS','WIPRO'):snapshot(b,symbol.lower()+'.png')
            assert len(coverage)==40 and all(x['subscription_requested'] and x['provider_snapshot'] for x in coverage)
            (out/'coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
            if not workflow_only:note('forty_official_keys_to_protobuf_ledger_browser_traces',count=40,exceptions=[])
            changes={}
            for symbol in (() if workflow_only else ('RELIANCE','ADANIPORTS')):
                stock(b,symbol);values=[]
                for _ in range(12):values.append(b.js("document.querySelector('.q-price').textContent"));time.sleep(1)
                changes[symbol]=dict(prices=values,changed=len(set(values))>1)
            if workflow_only:
                prior=json.loads((ROOT/'outputs/b3_1/v1/browser-v4/checks.json').read_text())
                changes=next(x['observations'] for x in prior if x['check']=='real_browser_price_change_observations')
                assert all(x['changed'] for x in changes.values())
                note('prior_real_browser_change_evidence',path='outputs/b3_1/v1/browser-v4/checks.json',current_run_repeats_sampling=False)
            else:
                (out/'price_changes.json').write_text(json.dumps(changes,indent=2)+'\n')
                assert all(x['changed'] for x in changes.values()),'Changing prices were not observed for both stocks in the bounded open-session window; do not claim live-change verification'
                note('real_browser_price_change_observations',observations=changes)
            p=c.get('/v2/status').json()['provider'];assert 1<=p['subscriptions_sent']<=p['reconnects']+1 and p['subscription_keys_requested']==40
            note('stock_routes_preserve_one_upstream_subscription',generation=p['connection_generation'],subscriptions_sent=p['subscriptions_sent'],reconnects=p['reconnects'])
            stock(b,'RELIANCE');trade(b,'RELIANCE','BUY',5);a=settle(initial,'RELIANCE','BUY',5)
            trade(b,'RELIANCE','SELL',2);a=settle(a,'RELIANCE','SELL',2);assert a['positions'][0]['quantity']==3
            b.goto('/portfolio');b.text('Your holdings');b.text('RELIANCE');snapshot(b,'portfolio_populated.png')
            b.goto('/orders');b.text('BUY 5 RELIANCE');b.text('SELL 2 RELIANCE');snapshot(b,'orders_populated.png')
            b.viewport(390,844);stock(b,'WIPRO');trade(b,'WIPRO','BUY',1,mobile=True);a=settle(a,'WIPRO','BUY',1)
            trade(b,'WIPRO','SELL',1,mobile=True);a=settle(a,'WIPRO','SELL',1)
            assert [p['symbol'] for p in a['positions']]==['RELIANCE']
            b.click("document.querySelector('button[aria-label=\"More navigation\"]')");b.text('Your workspace')
            for _ in range(14):b.press(['\ue004']);assert b.js("document.querySelector('dialog[open]').contains(document.activeElement)")
            b.press(['\ue00c']);b.wait("!document.querySelector('dialog[open]')");assert b.js("document.activeElement.getAttribute('aria-label')==='More navigation'")
            note('mobile_native_focus_trap_escape_restore')
            b.viewport(1500,1050);stock(b,'BAJFINANCE');b.click("document.querySelector('#order-ack')");b.wait(b.button('Review BUY')+'.disabled===false')
            assert b.js("document.querySelector('.q-stock-header').innerText.includes(document.querySelector('.q-price').dataset.isin)")
            b.text('Current official ISIN differs');snapshot(b,'current_identity_separation.png')
            note('changed_current_isin_is_usable_without_rewriting_research')
            stock(b,'RELIANCE');saved=account();saved_ledger=activity();begin=int(time.time()*1000)
            process.terminate();process.wait(timeout=15);process=None
            b.text('Disconnected')
            # Drain real BiDi events throughout the expiry interval. An idle
            # network-event queue can otherwise stall the test transport itself.
            expiry=time.monotonic()+31
            while time.monotonic()<expiry:
                b.js('document.readyState');time.sleep(.25)
            assert b.js(b.button('Review BUY')+'.disabled')
            assert b.js("Number(document.querySelector('.mq-price-facts>div:nth-child(2) b').textContent.replace('s',''))>=30")
            snapshot(b,'expired_disconnected.png');note('expired_disconnected_quote_blocks_orders')
            b.goto('/stocks/RELIANCE');b.wait("!!document.querySelector('.chart-empty')");assert not b.js("!!document.querySelector('.trading-chart canvas')")
            b.text('Waiting for');snapshot(b,'empty_session_no_arbitrary_axes.png');note('zero_observations_informative_state_without_axes')
            process=start();outages.append((begin,int(time.time()*1000)))
            assert account()['cash_paise']==saved['cash_paise']
            assert [(p['symbol'],p['quantity'],p['cost_paise']) for p in account()['positions']]==[(p['symbol'],p['quantity'],p['cost_paise']) for p in saved['positions']]
            assert activity()==saved_ledger
            stock(b,'RELIANCE');note('restart_reauthorizes_restores_subscriptions_and_persists_ledger',subscriptions_sent=c.get('/v2/status').json()['provider']['subscriptions_sent'])
            n=len(saved_ledger['orders']);b.goto('/quant');b.text('3-state Gaussian HMM');b.text('ABSTAIN');snapshot(b,'stored_hmm.png')
            b.goto('/strategy');b.text('Markowitz research comparison');b.wait("document.querySelectorAll('.q-allocation meter').length>0");snapshot(b,'stored_markowitz.png')
            assert len(activity()['orders'])==n;note('stored_research_and_no_automatic_order_conversion')
            errors=[e['params'] for e in b.events if e.get('method')=='log.entryAdded' and e['params'].get('level')=='error'];unexpected=[]
            for e in errors:
                t=e.get('text','');stamp=e.get('timestamp',0)
                expected=('127.0.0.1:5174' in t and any(lo-1000<=stamp<=hi+3000 for lo,hi in outages+b.navigation_windows)) or ('NetworkError when attempting to fetch resource' in t and any(lo-1000<=stamp<=hi+3000 for lo,hi in outages))
                if not expected:unexpected.append(e)
            (out/'console_audit.json').write_text(json.dumps(dict(errors=errors,unexpected=unexpected),indent=2)+'\n');assert not unexpected
            network=[e['params'] for e in b.events if e.get('method')=='network.beforeRequestSent']
            assert not any('api.upstox.com' in json.dumps(e) or 'authorized_redirect_uri' in json.dumps(e) for e in network)
            note('no_unexpected_console_errors_or_upstream_browser_authorization',expected_outage_messages=len(errors))
        reduced=out/'reduced';reduced.mkdir()
        with ReducedBrowser(reduced) as b:
            b.goto('/stocks/WIPRO');b.text('SYNTHETIC STREAM — NOT NSE MARKET DATA');b.wait("!!document.querySelector('.q-price')?.dataset.quoteId")
            assert b.js("matchMedia('(prefers-reduced-motion: reduce)').matches")
            b.click(b.button('Initialize virtual account'));b.text('Synthetic virtual account initialized.')
            a=account(False);trade(b,'WIPRO','BUY',1,mobile=True,authorized=False);a=settle(a,'WIPRO','BUY',1,False)
            trade(b,'WIPRO','SELL',1,mobile=True,authorized=False);a=settle(a,'WIPRO','SELL',1,False)
            assert activity()==saved_ledger and not a['positions'];snapshot(b,'reduced_motion_synthetic.png')
            note('reduced_motion_mobile_synthetic_and_account_isolation')
        (out/'acceptance.json').write_text(json.dumps(dict(schema_version='B3_1_BROWSER_ACCEPTANCE_V1',checks=checks,coverage=coverage,browser_price_changes=changes,coverage_and_change_evidence_run='browser-v4' if workflow_only else run,workflow_evidence_run=run,real_broker_orders=False),indent=2)+'\n')
    finally:
        c.close()
        if process and process.poll() is None:process.terminate();process.wait(timeout=15)
        log.close()

if __name__=='__main__':main()
