"""Actual headless Firefox. New trading test DB, read-only real research ledger."""
import base64,json,time,subprocess,sys,re
import httpx
from .b2_browser import Browser
from .verify_b3_1_browser import trade
from .verify_b2_5_visual import theme
from .b3_config import ROOT
from .engine import fee

def main(run='v1'):
    if not re.fullmatch(r'v[0-9]+',run):raise ValueError('versioned QA run required')
    out=ROOT/('outputs/b4_5/v1/browser-'+run);out.mkdir(exist_ok=False)
    db=ROOT/('paper_trading/runtime/prospective-browser-'+run+'.sqlite3')
    if db.exists():raise RuntimeError('Never reuse acceptance accounts')
    client=httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=10)
    code="from paper_trading.prospective_api import create_app;from paper_trading.b3_config import Settings;import uvicorn;uvicorn.run(create_app("+repr(str(db))+",provider_settings=Settings()),host='127.0.0.1',port=8010,proxy_headers=False)"
    checks=[]
    with (out/'backend.log').open('x') as log:
        backend=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
        try:
            for _ in range(200):
                try:
                    if client.get('/v1/health').status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(.1)
            before=client.get('/v1/research/prospective/status').json();assert before['mode']=='OFF' and before['genuine_predictions']==0
            assert client.post('/v1/research/prospective/status',json={}).status_code in (403,405)
            denied=client.options('/v1/research/prospective/status',headers={'Origin':'https://untrusted.invalid','Access-Control-Request-Method':'GET'});assert 'access-control-allow-origin' not in denied.headers
            with Browser(out) as b:
                b.goto('/strategy');b.text('RAMA-Rank: ranking, not a promise.');b.text('Prospective Research');b.text('Recorder OFF');b.text('Genuine predictions: 0.')
                b.text('No genuine future predictions exist.');b.text('Not estimable — no matured genuine outcomes.')
                node="document.querySelector('.prospective-research')"
                def shot(name):
                    b.js(node+".scrollIntoView({block:'start'})");(out/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
                theme(b,True);shot('prospective_dark.png');b.click(b.button('Refresh prospective evidence'));b.wait("document.querySelector('.prospective-research').getAttribute('aria-busy')==='false'")
                b.click(b.button('Next research events'));b.wait("!"+b.button('First research events')+'.disabled');b.click(b.button('First research events'))
                b.click("document.querySelector('.prospective-research summary')");b.text('INSUFFICIENT_QUALIFIED_LOOKBACK')
                for width in (375,768,1440):
                    b.viewport(width,900);shot('prospective_'+str(width)+'.png');assert b.js('document.documentElement.scrollWidth<=innerWidth')
                theme(b,False);shot('prospective_light.png');theme(b,True)
                assert client.get('/v2/activity').json()['orders']==[];checks.append('Firefox read-only prospective status, OFF/zero labels, exclusions, refresh, pagination, 375/768/1440px, dark/light, no research orders')
                b.viewport(1500,1050);b.goto('/stocks/WIPRO');b.text('SYNTHETIC STREAM');b.wait("!!document.querySelector('.q-price')?.dataset.quoteId")
                b.click(b.button('Initialize virtual account'));b.text('Synthetic virtual account initialized.');initial=client.get('/v2/account').json()['cash_paise']
                trade(b,'WIPRO','BUY',5,authorized=False);trade(b,'WIPRO','SELL',2,authorized=False)
                account=client.get('/v2/account').json();activity=client.get('/v2/activity').json();expected=initial
                for order in reversed(activity['orders']):
                    amount=order['quantity']*order['price_paise'];assert order['fee_paise']==fee(amount,10);expected+=(-amount if order['side']=='BUY' else amount)-order['fee_paise']
                assert account['cash_paise']==expected and account['positions'][0]['quantity']==3 and account['reserved_paise']==0
                for tx in {j['transaction_id'] for j in activity['journal']}:assert sum(j['amount_paise'] for j in activity['journal'] if j['transaction_id']==tx)==0
                b.viewport(390,844);trade(b,'WIPRO','SELL',1,mobile=True,authorized=False);assert client.get('/v2/account').json()['positions'][0]['quantity']==2
                assert not client.get('/v2/account?mode=AUTHORIZED_LIVE').json()['initialized'];checks.append('Firefox synthetic BUY5/SELL2/mobile SELL1; exact paise/fees, balanced journal, authorized-account isolation')
                backend.terminate();backend.wait(timeout=15);backend=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
                for _ in range(100):
                    try:
                        if client.get('/v1/health').status_code==200:break
                    except httpx.HTTPError:pass
                    time.sleep(.1)
                assert client.get('/v1/research/prospective/status').json()==before
                assert client.get('/v2/account').json()['positions'][0]['quantity']==2
                checks.append('Backend restart preserves trading test account and exact read-only research status')
                backend.terminate();backend.wait(timeout=15);until=time.monotonic()+31
                while time.monotonic()<until:b.js('document.readyState');time.sleep(.25)
                b.click("document.querySelector('.mq-trade-dock .q-primary')");b.text('Virtual trading ticket');assert b.js(b.button('Review BUY')+'.disabled')
                checks.append('Browser quote expiry/disconnection blocks order review')
                errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('level')=='error']
                (out/'acceptance.json').write_text(json.dumps(dict(checks=checks,headless_firefox=True,source='Real research receipts; isolated DEMO_SYNTHETIC trades only',broker_orders=False,initial_cash_paise=initial,cash_after_desktop=account['cash_paise'],intentional_disconnect=True,console_error_events=len(errors),cors_untrusted_blocked=True),indent=2));print('PASS',checks,flush=True)
        finally:
            if backend.poll() is None:backend.terminate();backend.wait(timeout=15)
            client.close()

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--run',default='v1');main(p.parse_args().run)
