"""B4.3 real Firefox acceptance; isolated synthetic account, no provider secrets."""
import base64,json,time,subprocess,sys
import httpx
from .b2_browser import Browser
from .verify_b3_1_browser import trade
from .verify_b2_5_visual import theme
from .b3_config import ROOT
from .engine import fee

def main():
    out=ROOT/'outputs/b4_3/v2/browser-v4';out.mkdir(exist_ok=False)
    db=ROOT/'paper_trading/runtime/rank-acceptance-v4.sqlite3'
    if db.exists():raise RuntimeError('Never reuse existing ledgers')
    client=httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=10)
    code="from paper_trading.rama_rank_api import create_app;from paper_trading.b3_config import Settings;import uvicorn;uvicorn.run(create_app("+repr(str(db))+",provider_settings=Settings()),host='127.0.0.1',port=8010,proxy_headers=False)"
    checks=[]
    with (out/'backend.log').open('x') as log:
        backend=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
        try:
            for _ in range(200):
                try:
                    if client.get('/v1/health').status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(.1)
            assert client.get('/v1/research/rama-rank').status_code==200
            assert client.post('/v1/research/rama-rank',json={}).status_code in (403,405)
            allowed=client.options('/v1/research/rama-rank',headers={'Origin':'http://localhost:5174','Access-Control-Request-Method':'GET'})
            denied=client.options('/v1/research/rama-rank',headers={'Origin':'https://untrusted.invalid','Access-Control-Request-Method':'GET'})
            # CORS origins are the existing app's policy; Vite uses same-origin proxy.
            assert 'access-control-allow-origin' not in denied.headers
            with Browser(out) as b:
                b.goto('/strategy');b.text('RAMA-Rank: ranking, not a promise.');b.text('544 / 26')
                b.text('RAMA-Rank forward state: INACTIVE');b.text('Net returns, costs, Sharpe and CAGR: not estimable.')
                theme(b,True)
                node="document.querySelector('.rank-research')"
                def shot(name):
                    b.js(node+".scrollIntoView({block:'start'})")
                    (out/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
                shot('research_dark.png')
                b.click(b.button('Ridge rankings'))
                b.wait("document.querySelector('.rank-research th:nth-child(4)').getAttribute('aria-sort')==='descending'")
                prior=b.js("document.querySelector('.rank-controls select').value")
                b.click(b.button('Previous research date'))
                b.wait("document.querySelector('.rank-controls select').value!=="+json.dumps(prior))
                checks.append('Real Firefox GET evidence, historical date selection and ranking control via trusted pointer/keyboard')
                for width in (390,768,1440):
                    b.viewport(width,900);shot('research_'+str(width)+'.png')
                    assert b.js('document.documentElement.scrollWidth<=innerWidth')
                theme(b,False);shot('research_light.png');theme(b,True)
                assert client.get('/v2/activity').json()['orders']==[]
                checks.append('Responsive dark/light research and no allocation-to-order mutation')
                b.viewport(1500,1050);b.goto('/stocks/WIPRO');b.text('SYNTHETIC STREAM');b.wait("!!document.querySelector('.q-price')?.dataset.quoteId")
                b.click(b.button('Initialize virtual account'));b.text('Synthetic virtual account initialized.')
                initial=client.get('/v2/account').json()['cash_paise']
                trade(b,'WIPRO','BUY',5,authorized=False);trade(b,'WIPRO','SELL',2,authorized=False)
                account=client.get('/v2/account').json();activity=client.get('/v2/activity').json()
                expected=initial
                for order in reversed(activity['orders']):
                    amount=order['quantity']*order['price_paise'];assert order['fee_paise']==fee(amount,10)
                    expected+=(-amount if order['side']=='BUY' else amount)-order['fee_paise']
                assert account['cash_paise']==expected and account['positions'][0]['quantity']==3 and account['reserved_paise']==0
                for tx in {j['transaction_id'] for j in activity['journal']}:assert sum(j['amount_paise'] for j in activity['journal'] if j['transaction_id']==tx)==0
                b.viewport(390,844);trade(b,'WIPRO','SELL',1,mobile=True,authorized=False)
                assert client.get('/v2/account').json()['positions'][0]['quantity']==2
                assert not client.get('/v2/account?mode=AUTHORIZED_LIVE').json()['initialized']
                checks.append('Browser BUY5/SELL2/mobile SELL1; exact paise/fees, balanced journal, holdings and authorized-account isolation')
                backend.terminate();backend.wait(timeout=15)
                until=time.monotonic()+31
                while time.monotonic()<until:b.js('document.readyState');time.sleep(.25)
                b.click("document.querySelector('.mq-trade-dock .q-primary')");b.text('Virtual trading ticket')
                assert b.js(b.button('Review BUY')+'.disabled')
                checks.append('Expired/disconnected quotes still block browser order review')
                errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('level')=='error']
                (out/'acceptance.json').write_text(json.dumps(dict(checks=checks,source='DEMO_SYNTHETIC for trade regression only',broker_orders=False,
                    initial_cash_paise=initial,cash_after_desktop=account['cash_paise'],intentional_disconnect=True,console_error_events=len(errors),
                    cors_untrusted_blocked=True,cors_local_5174_allowed='access-control-allow-origin' in allowed.headers),indent=2))
                print('PASS',checks,flush=True)
        finally:
            if backend.poll() is None:backend.terminate();backend.wait(timeout=15)
            client.close()

if __name__=='__main__':main()
