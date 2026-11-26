"""B2 actual-browser acceptance on isolated ports 8010/5174 and DB only.

Usage: python -m paper_trading.verify_b2 NEW_OUTPUT_DIR OWNED_BACKEND_PID
Never point this runner at a user's account. It checks the backend PID's
isolated b2-product.sqlite3 command line before any browser mutations.
"""
import json,os,signal,subprocess,sys,time
from pathlib import Path
import httpx
from .b2_browser import Browser
from .research_adapter import ROOT

def main():
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);pid=int(sys.argv[2])
    db=Path(sys.argv[3]) if len(sys.argv)>3 else Path('paper_trading/runtime/b2-product.sqlite3')
    assert db.name=='b2-product.sqlite3' and db.resolve().is_relative_to(ROOT/'paper_trading/runtime')
    assert str(db) in Path(f'/proc/{pid}/cmdline').read_bytes().decode(),'requires isolated backend'
    restarted=None;serverlog=None;checks=[]
    def note(name,**data):checks.append(dict(check=name,**data));print(name,'PASS',flush=True)
    try:
        with Browser(out) as b,httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=20) as c:
            b.goto();b.text('Explore a little. Understand more.');b.text('CONNECTED')
            if not c.get('/v2/account').json()['initialized']:
                b.click(b.button('Initialize virtual account'));b.text('Synthetic virtual account initialized.')
            initial=c.get('/v2/account').json();assert not initial['positions'],'test requires unused isolated account'
            b.fill('input[aria-label="Search NSE stocks"]','RELIANCE');b.click(b.button('Reliance Industries'))
            b.wait("location.pathname==='/stocks/RELIANCE'");b.wait("document.querySelectorAll('.trading-chart canvas').length>0")
            b.wait("document.querySelector('.q-order-ticket .q-muted').textContent.includes('fresh')")
            b.click(b.button('☆ Add to watchlist'));b.text('★ In watchlist')
            before=c.get('/v2/watchlist').json();assert 'RELIANCE' in before
            b.screenshot('02_stock_detail.png');note('stock_search_page_chart_watchlist')
            observed=[]
            for _ in range(3):
                observed.append(b.js("document.querySelector('.q-price').textContent"));time.sleep(3.2)
            assert len(set(observed))>1,observed
            b.screenshot('03_synthetic_stream.png');note('genuine_server_synthetic_updates',observed_prices=observed)
            def trade(side,quantity,delay_review=False):
                b.click("[...document.querySelectorAll('.q-sides button')].find(x=>x.textContent==="+json.dumps(side)+")")
                b.fill('#order-quantity',quantity);b.click("document.querySelector('#order-ack')")
                b.wait(b.button('Review '+side)+'.disabled===false');b.click(b.button('Review '+side));b.text('Confirm '+side+' '+str(quantity)+' RELIANCE')
                if delay_review:
                    b.wait("document.querySelector('.q-modal .q-warning')!==null");note('price_change_requires_explicit_requote')
                b.screenshot('04_buy_confirmation.png' if side=='BUY' and quantity==5 else f'review_{side}_{quantity}.png')
                for attempt in range(8):
                    update=b.button('Review updated quote')
                    if b.js('!!('+update+')'):
                        b.wait(update+'.disabled===false');b.click(update)
                    if not b.js("document.querySelector('#review-ack').checked"):b.click("document.querySelector('#review-ack')")
                    place=b.button('Place synthetic '+side)
                    if b.js(place+'.disabled'):continue
                    b.click(place)
                    for _ in range(100):
                        if b.js("!document.querySelector('[role=dialog]')"):
                            b.text(f'{side} {quantity} RELIANCE · synthetic fill');return
                        if b.js("document.querySelector('.q-modal').innerText.includes('Price changed or quote expired')"):break
                        time.sleep(.05)
                raise AssertionError('Could not confirm after bounded reviewed-price retries')
            trade('BUY',5,True)
            a=c.get('/v2/account').json();orders=c.get('/v2/activity').json()['orders'];buy=orders[0]
            assert a['positions'][0]['quantity']==5
            assert a['cash_paise']==initial['cash_paise']-5*buy['price_paise']-buy['fee_paise']
            note('desktop_buy5_browser',order=buy,cash=a['cash_paise'])
            trade('SELL',2)
            after=c.get('/v2/account').json();sell=c.get('/v2/activity').json()['orders'][0]
            assert after['positions'][0]['quantity']==3
            assert after['cash_paise']==a['cash_paise']+2*sell['price_paise']-sell['fee_paise']
            note('desktop_sell2_browser',order=sell,cash=after['cash_paise'],remaining=3)
            b.screenshot('05_holdings_after_trades.png')
            b.click("document.querySelector('nav a[href="+json.dumps('/portfolio')+"]')")
            b.text('Your holdings');b.screenshot('06_portfolio.png')
            b.click("document.querySelector('nav a[href="+json.dumps('/strategy')+"]')")
            b.text('Gaussian HMM research');b.text('2-state Gaussian HMM');b.text('3-state Gaussian HMM');b.text('ABSTAIN')
            b.screenshot('07_hmm_strategy.png')
            b.js("document.querySelector('select[aria-label=\"Allocation model\"]').focus()")
            b.press(['\ue010','\ue004']);b.text('shrinkage MVO failed');b.screenshot('08_mvo_comparison.png')
            assert len(c.get('/v2/activity').json()['orders'])==2;note('hmm_mvo_historical_preview_never_orders')
            b.click("document.querySelector('a.q-brand')");b.text('Your watchlist');b.screenshot('01_explore_watchlist.png')
            # Actual process restart, preserving only this isolated test account.
            restart_started=int(time.time()*1000);os.kill(pid,signal.SIGTERM)
            for _ in range(100):
                try:c.get('/v1/health');time.sleep(.05)
                except httpx.HTTPError:break
            serverlog=(out/'restarted_server.log').open('w')
            code=f"from paper_trading.api import create_app;import uvicorn;uvicorn.run(create_app({str(db)!r}),host='127.0.0.1',port=8010,proxy_headers=False)"
            restarted=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=serverlog,stderr=serverlog)
            for _ in range(150):
                try:
                    if c.get('/v1/health').status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(.1)
            restart_finished=int(time.time()*1000)
            saved=c.get('/v2/account').json();assert saved['cash_paise']==after['cash_paise'] and saved['positions'][0]['quantity']==3
            assert 'RELIANCE' in c.get('/v2/watchlist').json();b.text('CONNECTED');note('actual_backend_restart_persistence_and_stream_reconnect')
            b.goto('/stocks/RELIANCE');b.wait("document.querySelectorAll('.trading-chart canvas').length>0");b.text('CONNECTED')
            b.viewport(390,844);b.wait("document.documentElement.scrollWidth<=window.innerWidth")
            b.screenshot('09_mobile_stock.png')
            trade('BUY',1);trade('SELL',1)
            final=c.get('/v2/account').json();assert final['positions'][0]['quantity']==3
            note('mobile_browser_buy1_sell1_no_net_quantity_change')
            ledger=c.get('/v2/activity').json();sums={}
            for j in ledger['journal']:sums[j['transaction_id']]=sums.get(j['transaction_id'],0)+j['amount_paise']
            assert not any(sums.values());assert final['cash_paise']>=0 and final['reserved_paise']==0
            assert final['total_pnl_paise']==final['realized_net_fees_paise']+final['unrealized_paise']
            b.goto('/stocks/RELIANCE');b.viewport(1500,1050);b.text('CONNECTED')
            b.click(b.button('Historical 2017–2023'));b.click(b.button('Candles'));b.text('HISTORICAL EXPLORATORY — archived daily bars')
            b.click(b.button('1M'));b.wait("document.querySelectorAll('.trading-chart canvas').length>0");b.screenshot('historical_candles.png')
            for name in ['Quant Signals','Risk','HMM Regimes','Portfolio Allocation','Research Data Quality']:
                b.click("[...document.querySelectorAll('.q-stock-tabs button')].find(x=>x.textContent==="+json.dumps(name)+")")
                b.wait("document.querySelector('.q-stock-tabs button.active').textContent==="+json.dumps(name))
            note('historical_candles_timeframe_and_stock_quant_tabs')
            b.goto('/settings');b.text('Know your environment.');b.js("document.querySelector('select[aria-label=\"Data mode\"]').focus()");b.press(['a','\ue004'])
            b.text('NOT CONFIGURED');b.goto('/stocks/RELIANCE');b.wait("document.querySelector('.q-price').textContent==='Unavailable'")
            b.wait(b.button('Review BUY')+'.disabled===true');note('authorized_mode_unconfigured_no_synthetic_price_or_balance_fallback')
            assert c.get('/v2/account?mode=AUTHORIZED_LIVE').json()['initialized'] is False
            errors=[e for e in b.events if e['method']=='log.entryAdded' and e['params'].get('level')=='error']
            # The deliberate backend restart legitimately interrupts WebSocket;
            # classify transport events, but do not suppress JavaScript errors.
            expected_disconnects=[e for e in errors if restart_started<=e['params'].get('timestamp',0)<=restart_finished+5000 and 'can’t establish a connection to the server at ws://127.0.0.1:5174/api/v2/stream.' in e['params'].get('text','')]
            js_errors=[e for e in errors if e not in expected_disconnects]
            assert not js_errors,js_errors
            (out/'receipt.json').write_text(json.dumps(dict(status='PASS_LOCAL_SYNTHETIC',checks=checks,account=final,ledger=ledger,browser=b.capabilities,console_errors=errors,expected_restart_disconnects=expected_disconnects,javascript_errors=js_errors,real_provider_connected=False),indent=2))
            print('B2 browser acceptance PASS',flush=True)
    finally:
        if restarted is not None and restarted.poll() is None:restarted.terminate();restarted.wait(timeout=15)
        if serverlog:serverlog.close()

if __name__=='__main__':main()
