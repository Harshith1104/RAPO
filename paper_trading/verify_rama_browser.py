"""Real Firefox research rendering and synthetic trading regression, isolated DB."""
import json,time,subprocess,sys
from pathlib import Path
import httpx
from .b2_browser import Browser
from .verify_b3_1_visual import snapshot
from .verify_b3_1_browser import trade
from .verify_b2_5_visual import theme
from .b3_config import ROOT
from .engine import fee

def main():
    out=ROOT/'outputs/b4_2/v2/browser-v2';out.mkdir(exist_ok=False)
    db=ROOT/'paper_trading/runtime/rama-acceptance-v2.sqlite3'
    if db.exists():raise RuntimeError('Never reuse a user/test ledger')
    c=httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=10);checks=[]
    code="from paper_trading.rama_x_api import create_app;from paper_trading.b3_config import Settings;import uvicorn;uvicorn.run(create_app("+repr(str(db))+",provider_settings=Settings()),host='127.0.0.1',port=8010,proxy_headers=False)"
    log=(out/'backend.log').open('x')
    p=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
    try:
        for _ in range(200):
            try:
                if c.get('/v1/health').status_code==200:break
            except httpx.HTTPError:pass
            time.sleep(.1)
        with Browser(out) as b:
            b.goto('/strategy');b.text('RAMA-X: a hypothesis under test.');b.text('720 development decisions')
            b.text('Forward research: INACTIVE');b.text('Not supported')
            theme(b)
            node="document.querySelector('.rama-research')"
            b.js(node+".scrollIntoView({block:'start'})")
            # Viewport screenshot while scrolled: do not move fixed chrome.
            import base64
            def shot(name):(out/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
            shot('research_dark.png');b.click(b.button('Sort by forecast MSE'));b.text('Sort by model')
            for width in (390,768,1440):
                b.viewport(width,900);b.js(node+".scrollIntoView({block:'start'})")
                assert b.js('document.documentElement.scrollWidth<=innerWidth')
                shot('research_'+str(width)+'.png')
            theme(b,False);b.js(node+".scrollIntoView({block:'start'})");shot('research_light.png');theme(b)
            assert c.get('/v2/activity').json()['orders']==[]
            checks.append('RAMA-X real data, sorting, responsive dark/light, no order conversion')
            b.viewport(1500,1050);b.goto('/stocks/WIPRO');b.text('SYNTHETIC STREAM')
            b.wait("!!document.querySelector('.q-price')?.dataset.quoteId")
            b.click(b.button('Initialize virtual account'));b.text('Synthetic virtual account initialized.')
            initial=c.get('/v2/account').json()['cash_paise']
            trade(b,'WIPRO','BUY',5,authorized=False);trade(b,'WIPRO','SELL',2,authorized=False)
            a=c.get('/v2/account').json();ledger=c.get('/v2/activity').json()
            assert a['positions'][0]['quantity']==3 and a['reserved_paise']==0
            expected=initial
            for order in reversed(ledger['orders']):
                amount=order['quantity']*order['price_paise'];assert order['fee_paise']==fee(amount,10)
                expected+=(-amount if order['side']=='BUY' else amount)-order['fee_paise']
            assert a['cash_paise']==expected
            for tx in {j['transaction_id'] for j in ledger['journal']}:assert sum(j['amount_paise'] for j in ledger['journal'] if j['transaction_id']==tx)==0
            b.viewport(390,844);trade(b,'WIPRO','SELL',1,mobile=True,authorized=False)
            assert c.get('/v2/account').json()['positions'][0]['quantity']==2
            assert not c.get('/v2/account?mode=AUTHORIZED_LIVE').json()['initialized']
            checks.append('Desktop BUY5 SELL2, mobile SELL1, exact cash/fees/balanced journal and account isolation')
            snapshot(b,'mobile_synthetic_after_sell.png')
            # A closed backend must not leave a locally usable review.
            p.terminate();p.wait(timeout=15)
            until=time.monotonic()+31
            while time.monotonic()<until:b.js('document.readyState');time.sleep(.25)
            b.click("document.querySelector('.mq-trade-dock .q-primary')")
            b.text('Virtual trading ticket')
            assert b.js(b.button('Review BUY')+'.disabled')
            checks.append('Disconnected reference beyond thirty seconds blocks review')
            (out/'acceptance.json').write_text(json.dumps(dict(checks=checks,broker_orders=False,source='DEMO_SYNTHETIC for order regression only; not research history',synthetic_cash_after_desktop=a['cash_paise']),indent=2))
            print('PASS',checks,flush=True)
    finally:
        if p.poll() is None:p.terminate();p.wait(timeout=15)
        c.close();log.close()

if __name__=='__main__':main()
