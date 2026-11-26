"""Actual Firefox acceptance. No API mutations; test ledger is strictly isolated.

Start Vite on 5174 proxying 8010; run python -m paper_trading.verify_b3_browser.
The runner owns/restarts its backend, never the user's existing services.
"""
import json
import socket
import subprocess
import sys
import time
from pathlib import Path
import httpx
from .b2_browser import Browser
from .b3_config import ROOT
from .engine import fee

def main():
    run=sys.argv[1] if len(sys.argv)>1 else 'browser-v2'
    if not run.replace('-','').isalnum():raise ValueError('simple unique run name required')
    out=ROOT/'outputs/b3/v1'/run
    out.mkdir(parents=True,exist_ok=False)
    db=ROOT/'paper_trading/runtime'/('b3-'+run+'.sqlite3')
    if db.exists():raise RuntimeError('Use a new version; never overwrite an existing account')
    with socket.socket() as s:s.bind(('127.0.0.1',8010))
    log=(out/'backend.log').open('x');process=None;checks=[];restart_windows=[]
    c=httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=20)
    def note(name,**values):checks.append(dict(check=name,status='PASS',**values));print(name,'PASS',flush=True)
    def start():
        code=f"from paper_trading.api import create_app;from paper_trading.b3_config import load_settings;import uvicorn;uvicorn.run(create_app({str(db)!r},provider_settings=load_settings()),host='127.0.0.1',port=8010,proxy_headers=False)"
        p=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
        for _ in range(200):
            if p.poll() is not None:raise RuntimeError('Isolated backend exited')
            try:
                if c.get('/v2/status').json()['provider']['observations']>=5:return p
            except (httpx.HTTPError,KeyError):pass
            time.sleep(.1)
        p.terminate();p.wait(timeout=15);raise RuntimeError('No real five-equity pilot observations within bounded startup')
    try:
        process=start()
        with Browser(out) as b:
            b.goto('/settings');b.text('Know your environment.')
            b.js("document.querySelector('select[aria-label=\"Data mode\"]').focus()")
            b.press(['\ue011','\ue015','\ue004'])
            b.text('Authorized source selected')
            b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA')
            b.wait("document.querySelector('.q-price').textContent!=='Unavailable'")
            b.click(b.button('Initialize virtual account'));b.text('Upstox-quote virtual account initialized.')
            initial=c.get('/v2/account?mode=AUTHORIZED_LIVE').json()
            assert initial['cash_paise']==100_000_000 and not initial['positions']
            assert not c.get('/v2/account').json()['initialized']
            b.screenshot('01_authorized_stock.png')
            observed=[]
            for _ in range(6):
                observed.append(dict(price=b.js("document.querySelector('.q-price').textContent"),time=b.js("document.querySelector('.q-quote-meta small').textContent")))
                time.sleep(2)
            assert len({r['price'] for r in observed})>1,'No genuine browser price change during bounded observation'
            note('real_provider_browser_intraday_updates',observations=observed,provider=c.get('/v2/status').json()['provider'])
            def trade(side,quantity):
                b.click("[...document.querySelectorAll('.q-sides button')].find(x=>x.textContent==="+json.dumps(side)+")")
                b.fill('#order-quantity',quantity)
                if not b.js("document.querySelector('#order-ack').checked"):b.click("document.querySelector('#order-ack')")
                b.wait(b.button('Review '+side)+'.disabled===false');b.click(b.button('Review '+side))
                b.text(f'Confirm {side} {quantity} RELIANCE')
                b.screenshot(f'confirmation_{side}.png')
                for _ in range(16):
                    update=b.button('Review updated quote')
                    if b.js('!!('+update+')'):
                        if b.js(update+'.disabled'):time.sleep(.2);continue
                        b.click(update)
                    if not b.js("document.querySelector('#review-ack').checked"):b.click("document.querySelector('#review-ack')")
                    place=b.button('Place virtual '+side)
                    if b.js(place+'.disabled'):time.sleep(.2);continue
                    b.click(place)
                    for _ in range(80):
                        if b.js("!document.querySelector('[role=dialog]')"):
                            b.text(f'{side} {quantity} RELIANCE · Upstox LTP virtual fill');return
                        if b.js("document.querySelector('.q-modal')?.innerText.includes('Price changed or quote expired')"):break
                        time.sleep(.05)
                raise AssertionError('Bounded fresh-price review retries exhausted')
            trade('BUY',5)
            a=c.get('/v2/account?mode=AUTHORIZED_LIVE').json();buy=c.get('/v2/activity?mode=AUTHORIZED_LIVE').json()['orders'][0]
            assert a['positions'][0]['quantity']==5 and buy['source_type']=='LIVE_OR_DELAYED_AUTHORIZED'
            assert a['cash_paise']==initial['cash_paise']-5*buy['price_paise']-buy['fee_paise']
            assert buy['fee_paise']==fee(5*buy['price_paise'],10)
            note('actual_browser_buy5_authorized_reference',order=buy,cash=a['cash_paise'])
            trade('SELL',2)
            after=c.get('/v2/account?mode=AUTHORIZED_LIVE').json();ledger=c.get('/v2/activity?mode=AUTHORIZED_LIVE').json();sell=ledger['orders'][0]
            assert after['positions'][0]['quantity']==3 and after['reserved_paise']==0
            assert after['cash_paise']==a['cash_paise']+2*sell['price_paise']-sell['fee_paise']
            assert all(sum(j['amount_paise'] for j in ledger['journal'] if j['transaction_id']==tx)==0 for tx in {j['transaction_id'] for j in ledger['journal']})
            note('actual_browser_sell2_and_balanced_ledger',order=sell,cash=after['cash_paise'],remaining=3)
            b.screenshot('02_authorized_after_sell.png')
            b.goto('/portfolio');b.text('Your holdings');b.screenshot('03_authorized_portfolio.png')
            b.goto('/orders');b.text('BUY 5 RELIANCE');b.text('SELL 2 RELIANCE');b.screenshot('04_authorized_orders.png')
            b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA')
            restart_begin=int(time.time()*1000)
            process.terminate();process.wait(timeout=15);process=None
            b.text('DISCONNECTED')
            time.sleep(31)
            b.text('STALE — WAITING FOR UPDATES')
            b.wait(b.button('Review BUY')+'.disabled===true')
            b.screenshot('expired_disconnected_reference.png')
            note('actual_browser_expiry_and_disconnect_block_orders')
            process=start();restart_end=int(time.time()*1000);restart_windows.append((restart_begin,restart_end))
            saved=c.get('/v2/account?mode=AUTHORIZED_LIVE').json()
            assert saved['cash_paise']==after['cash_paise'] and saved['positions'][0]['quantity']==3
            assert c.get('/v2/activity?mode=AUTHORIZED_LIVE').json()==ledger
            b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA')
            note('actual_backend_restart_and_real_reauthorization',cash=saved['cash_paise'])
            b.viewport(390,844);b.wait('document.documentElement.scrollWidth<=window.innerWidth')
            b.screenshot('05_mobile_authorized_quote.png');note('mobile_actual_provider_quote_layout')
            b.goto('/strategy');b.text('2-state Gaussian HMM');b.text('3-state Gaussian HMM');b.text('ABSTAIN')
            b.screenshot('06_historical_hmm_not_active.png');note('historical_hmm_mvo_and_forward_abstention')
            b.goto('/settings');b.text('Know your environment.')
            b.js("document.querySelector('select[aria-label=\"Data mode\"]').focus()")
            b.press(['\ue011','\ue004']);b.text('SYNTHETIC STREAM — NOT NSE MARKET DATA')
            b.goto('/stocks/RELIANCE');b.text('SYNTHETIC STREAM — NOT NSE MARKET DATA')
            assert not c.get('/v2/account').json()['initialized']
            assert c.get('/v2/activity').json()['orders']==[]
            assert c.get('/v2/activity?mode=AUTHORIZED_LIVE').json()==ledger
            b.screenshot('07_synthetic_isolation.png');note('synthetic_account_and_fill_provenance_isolation')
            # Source audit: browser may connect only to local services and chart credit.
            events=b.events
            network=[e['params'] for e in events if e.get('method')=='network.responseCompleted']
            assert not any('api.upstox.com' in json.dumps(e) or 'authorized_redirect_uri' in json.dumps(e) for e in network)
            errors=[e['params'] for e in events if e.get('method')=='log.entryAdded' and e['params'].get('level')=='error']
            expected=[];unexpected=[]
            for e in errors:
                text=e.get('text','');stamp=e.get('timestamp',0)
                if 'ws://127.0.0.1:5174/api/v2/stream' in text and any(lo-1000<=stamp<=hi+3000 for lo,hi in restart_windows+b.navigation_windows):expected.append(e)
                else:unexpected.append(e)
            assert not unexpected,'Unexpected browser Console error; inspect local event record'
            note('browser_network_and_console_boundary',expected_restart_errors=len(expected),unexpected_errors=0)
        (out/'acceptance.json').write_text(json.dumps(dict(schema_version='B3_BROWSER_ACCEPTANCE_V1',checks=checks,real_orders=False),indent=2)+'\n')
    finally:
        c.close()
        if process and process.poll() is None:process.terminate();process.wait(timeout=15)
        log.close()

if __name__=='__main__':main()
