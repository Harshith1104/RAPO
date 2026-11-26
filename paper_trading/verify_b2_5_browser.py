"""B2.5 real Firefox UI acceptance; owns isolated backend, never default accounts.

Vite must run on 5174 proxying 8010. Only GET/OPTIONS diagnostic API requests;
all account, watchlist and order mutations use actual trusted browser input.
No broker orders, model fits or historical experiment writes.
"""
import base64,json,socket,subprocess,sys,tempfile,time
from pathlib import Path
import httpx
from websockets.sync.client import connect
from .b2_browser import Browser
from .b3_config import ROOT
from .engine import fee
from .verify_b2_5_visual import theme,ready

class ReducedBrowser(Browser):
    """An isolated Firefox profile emulates the OS reduced-motion preference."""
    def __enter__(self):
        self.profile=tempfile.TemporaryDirectory(prefix='b2-5-reduced-firefox-')
        # Generated browser fixture, not the user's Firefox profile/settings.
        (Path(self.profile.name)/'user.js').write_text('user_pref("ui.prefersReducedMotion", 1);\n')
        self.log=(self.out/'firefox.log').open('x')
        self.process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',self.profile.name,'--remote-debugging-port','9232','about:blank'],stdout=self.log,stderr=self.log)
        for _ in range(150):
            try:self.ws=connect('ws://127.0.0.1:9232/session',proxy=None,open_timeout=1,legacy=True);break
            except OSError:time.sleep(.1)
        self.capabilities=self.cmd('session.new',{'capabilities':{}})
        self.cmd('session.subscribe',{'events':['log.entryAdded','network.responseCompleted','network.fetchError','network.beforeRequestSent']})
        self.context=self.cmd('browsingContext.create',{'type':'tab'})['context'];self.viewport(390,844)
        return self

def screenshot(b,name):
    time.sleep(.3)
    (b.out/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))

def mode(b,authorized=True):
    b.goto('/settings');b.text('Know your environment.')
    b.wait("document.querySelector('.q-funding')!==null")
    b.js('document.fonts.ready');time.sleep(.35)
    b.js("document.querySelector('select[aria-label=\"Data mode\"]').focus()")
    b.press(['\ue011','\ue015','\ue004'] if authorized else ['\ue011','\ue004'])
    state=b.js("JSON.stringify({active:document.activeElement?.outerHTML,value:document.querySelector('#settings-mode').value})")
    print('mode control diagnostic',state,flush=True)
    screenshot(b,'mode_control.png')
    b.wait("document.querySelector('select[aria-label=\"Market data environment\"]').value==="+json.dumps('AUTHORIZED_LIVE' if authorized else 'SYNTHETIC_STREAM'))
    b.text('Authorized source selected' if authorized else 'SYNTHETIC STREAM — NOT NSE MARKET DATA')

def trade(b,side,quantity,mobile=False,authorized=True):
    if mobile:
        b.click("document.querySelector('.mq-trade-dock "+('.q-primary' if side=='BUY' else '.mq-sell-button')+"')")
        b.text('Virtual trading ticket')
    else:b.click("[...document.querySelectorAll('.q-sides button')].find(x=>x.textContent==="+json.dumps(side)+")")
    b.fill('#order-quantity',quantity)
    if not b.js("document.querySelector('#order-ack').checked"):b.click("document.querySelector('#order-ack')")
    b.wait(b.button('Review '+side)+'.disabled===false');b.click(b.button('Review '+side))
    b.text(f'Confirm {side} {quantity} RELIANCE')
    b.wait("document.querySelector('.q-modal')?.contains(document.activeElement)")
    screenshot(b,f'confirmation_{side}_{quantity}.png')
    for _ in range(20):
        update=b.button('Review updated quote')
        if b.js('!!('+update+')'):
            if b.js(update+'.disabled'):time.sleep(.2);continue
            b.click(update)
        if not b.js("document.querySelector('#review-ack').checked"):b.click("document.querySelector('#review-ack')")
        place=b.button('Place '+('virtual ' if authorized else 'synthetic ')+side)
        if b.js(place+'.disabled'):time.sleep(.2);continue
        b.click(place)
        for _ in range(80):
            if b.js("!document.querySelector('.q-modal')"):
                b.text(f'{side} {quantity} RELIANCE · '+('Upstox LTP virtual' if authorized else 'synthetic')+' fill')
                b.wait("!document.querySelector('dialog[open]')");return
            if b.js("document.querySelector('.q-modal')?.innerText.includes('Price changed or quote expired')"):break
            time.sleep(.05)
    raise AssertionError('Bounded explicit fresh-price review retries exhausted')

def main():
    run=sys.argv[1] if len(sys.argv)>1 else 'browser-v1'
    if not run.replace('-','').isalnum():raise ValueError('Use a simple new run name')
    out=ROOT/'outputs/b2_5/v1'/run;out.mkdir(parents=True,exist_ok=False)
    db=ROOT/'paper_trading/runtime'/('b2_5-'+run+'.sqlite3')
    if db.exists():raise RuntimeError('Never overwrite an existing test account')
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);s.bind(('127.0.0.1',8010))
    log=(out/'backend.log').open('x');process=None;checks=[];restart_windows=[]
    c=httpx.Client(base_url='http://127.0.0.1:8010/api',timeout=20)
    def note(name,**values):
        checks.append(dict(check=name,status='PASS',**values));print(name,'PASS',flush=True)
        (out/'checks.json').write_text(json.dumps(checks,indent=2)+'\n')
    def start():
        code=f"from paper_trading.api import create_app;from paper_trading.b3_config import load_settings;import uvicorn;uvicorn.run(create_app({str(db)!r},provider_settings=load_settings()),host='127.0.0.1',port=8010,proxy_headers=False)"
        p=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
        for _ in range(250):
            if p.poll() is not None:raise RuntimeError('Isolated backend exited')
            try:
                status=c.get('/v2/status').json()['provider']
                if status['status']=='CONNECTED' and status.get('observations',0)>=5:return p
            except (httpx.HTTPError,KeyError):pass
            time.sleep(.1)
        p.terminate();p.wait(timeout=15);raise RuntimeError('No genuine five-equity data within bounded startup; no fallback')
    def account(authorized=True):return c.get('/v2/account'+('?mode=AUTHORIZED_LIVE' if authorized else '')).json()
    def ledger(authorized=True):return c.get('/v2/activity'+('?mode=AUTHORIZED_LIVE' if authorized else '')).json()
    def settled(previous,side,quantity,authorized=True):
        a=account(authorized);activity=ledger(authorized);order=activity['orders'][0]
        assert order['status']=='FILLED' and order['side']==side and order['quantity']==quantity
        assert order['fee_paise']==fee(quantity*order['price_paise'],10)
        assert order['source_type']==('LIVE_OR_DELAYED_AUTHORIZED' if authorized else 'DEMO_SYNTHETIC')
        expected=previous['cash_paise']+(-1 if side=='BUY' else 1)*quantity*order['price_paise']-order['fee_paise']
        assert a['cash_paise']==expected and a['cash_paise']>=0 and a['reserved_paise']==0
        assert all(sum(j['amount_paise'] for j in activity['journal'] if j['transaction_id']==tx)==0 for tx in {j['transaction_id'] for j in activity['journal']})
        return a,order
    try:
        process=start()
        assert c.get('/v1/health').json()['broker'] is False
        for origin,allowed in [('http://127.0.0.1:5173',True),('https://evil.invalid',False)]:
            r=c.options('/v2/orders',headers={'Origin':origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type,x-b0-local'})
            assert (r.headers.get('access-control-allow-origin')==origin)==allowed
        note('health_local_proxy_and_restricted_cors',broker=False)
        with Browser(out) as b:
            b.cmd('session.subscribe',{'events':['network.beforeRequestSent']})
            mode(b);theme(b)
            b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA')
            b.wait("document.querySelector('.q-price').textContent!=='Unavailable'")
            b.click(b.button('Initialize virtual account'));b.text('Upstox-quote virtual account initialized.');ready(b)
            initial=account();assert initial['cash_paise']==100_000_000 and not initial['positions']
            assert not account(False)['initialized']
            observed=[]
            for _ in range(8):
                observed.append(dict(price=b.js("document.querySelector('.q-price').textContent"),time=b.js("document.querySelector('.q-quote-meta small').textContent")));time.sleep(1)
            assert len({r['price'] for r in observed})>1,'No changing actual price during bounded observation; do not fabricate'
            note('actual_provider_ticks_visible',observations=observed,provider=c.get('/v2/status').json()['provider'])
            b.js("window.__qaCanvas=document.querySelector('.trading-chart canvas')")
            frames=json.loads(b.js("new Promise(resolve=>{const d=[];let last,start;function frame(t){if(start===undefined)start=t;if(last!==undefined)d.push(t-last);last=t;if(t-start<3000)requestAnimationFrame(frame);else resolve(JSON.stringify(d))}requestAnimationFrame(frame)})"))
            assert b.js("window.__qaCanvas===document.querySelector('.trading-chart canvas')")
            note('chart_survives_quote_ticks',raf_samples=len(frames),median_ms=sorted(frames)[len(frames)//2],p95_ms=sorted(frames)[int(len(frames)*.95)],max_ms=max(frames),longtask_api_supported=b.js("PerformanceObserver.supportedEntryTypes.includes('longtask')"))
            assert b.js(b.button('Review BUY')+'.disabled')
            trade(b,'BUY',5);a,buy=settled(initial,'BUY',5);assert a['positions'][0]['quantity']==5
            note('desktop_browser_buy5',order=buy,cash_paise=a['cash_paise'])
            trade(b,'SELL',2);a,sell=settled(a,'SELL',2);assert a['positions'][0]['quantity']==3
            note('desktop_browser_sell2',order=sell,cash_paise=a['cash_paise'],remaining=3)
            b.goto('/portfolio');b.text('Your holdings');ready(b);b.text('RELIANCE');screenshot(b,'portfolio_after_sell.png')
            b.goto('/orders');b.text('BUY 5 RELIANCE');b.text('SELL 2 RELIANCE');screenshot(b,'orders_after_sell.png')
            # Trusted stock search, watchlist change and historical chart controls.
            b.fill('#global-stock-search','RELIANCE');b.wait("location.pathname==='/markets'")
            b.wait("document.querySelectorAll('.mq-market-table tbody tr').length===1")
            b.click("document.querySelector('.q-stock-link[href=\"/stocks/RELIANCE\"]')");b.text('Reliance Industries');ready(b)
            before_watch=c.get('/v2/watchlist').json();b.click("document.querySelector('.q-watch-action')")
            b.wait("document.querySelector('.q-watch-action').disabled===false")
            assert c.get('/v2/watchlist').json()!=before_watch
            b.click("document.querySelector('.q-watch-action')");b.wait("document.querySelector('.q-watch-action').disabled===false")
            assert c.get('/v2/watchlist').json()==before_watch
            b.click(b.button('1M'));b.text('Historical exploratory daily prices')
            b.click(b.button('Candles'));b.wait("document.querySelector('.trading-chart canvas')!==null")
            b.click(b.button('Reset zoom'));screenshot(b,'historical_chart_controls.png')
            note('search_watchlist_timeframes_and_chart_controls')
            b.goto('/quant');b.text('2-state Gaussian HMM');b.text('3-state Gaussian HMM');b.text('ABSTAIN')
            h=c.get('/v2/research/hmm').json()
            assert h['data']['current_signal']=='ABSTAIN' and len(h['data']['models'])==2
            for model in h['data']['models']:
                latest=model['records'][-1]
                b.text(f"{latest['filtered_0']*100:.2f}%")
            screenshot(b,'stored_hmm_research.png')
            count=len(ledger()['orders']);b.goto('/strategy');b.text('Markowitz research comparison');b.text('2-state Gaussian HMM')
            for steps,method in enumerate(['minimum_variance','equal_weight','regularized_mvo','shrinkage_mvo']):
                b.js("document.querySelector('select[aria-label=\"Allocation model\"]').focus()")
                b.press(['\ue011']+['\ue015']*steps+['\ue004'])
                b.wait("document.querySelectorAll('.q-allocation meter').length>0")
                assert c.get('/v2/strategy/preview?method='+method).json()['data']['order_conversion_enabled'] is False
            assert len(ledger()['orders'])==count
            note('stored_research_negative_gates_and_no_order_conversion')
            b.viewport(390,844);b.goto('/stocks/RELIANCE');ready(b)
            b.wait('document.documentElement.scrollWidth<=innerWidth')
            trade(b,'BUY',1,mobile=True);a,buy_mobile=settled(a,'BUY',1)
            trade(b,'SELL',1,mobile=True);a,sell_mobile=settled(a,'SELL',1)
            assert a['positions'][0]['quantity']==3
            note('mobile_browser_buy_sell',buy=buy_mobile,sell=sell_mobile,cash_paise=a['cash_paise'])
            b.click("document.querySelector('button[aria-label=\"More navigation\"]')");b.text('Your workspace')
            b.press(['\ue004']);assert b.js("document.querySelector('dialog[open]').contains(document.activeElement)")
            b.press(['\ue00c']);b.wait("!document.querySelector('dialog[open]')")
            assert b.js("document.activeElement.getAttribute('aria-label')==='More navigation'")
            note('native_dialog_focus_trap_escape_and_restoration')
            saved=account();saved_ledger=ledger()
            b.viewport(1500,1050);b.goto('/stocks/RELIANCE');ready(b)
            start_ms=int(time.time()*1000);process.terminate();process.wait(timeout=15);process=None
            b.text('DISCONNECTED');time.sleep(31);b.text('STALE — WAITING FOR UPDATES')
            assert b.js(b.button('Review BUY')+'.disabled')
            screenshot(b,'expired_disconnected_reference.png');note('disconnect_and_quote_expiry_block_review')
            process=start();restart_windows.append((start_ms,int(time.time()*1000)))
            assert account()['cash_paise']==saved['cash_paise'] and account()['positions'][0]['quantity']==3
            assert ledger()==saved_ledger
            b.goto('/stocks/RELIANCE');ready(b);note('restart_persists_cash_positions_and_full_ledger')
            errors=[e['params'] for e in b.events if e.get('method')=='log.entryAdded' and e['params'].get('level')=='error']
            expected=[];unexpected=[]
            for e in errors:
                text=e.get('text','');stamp=e.get('timestamp',0)
                if ('ws://127.0.0.1:5174/api/v2/stream' in text or 'status=2152398850' in text) and any(lo-1000<=stamp<=hi+3000 for lo,hi in restart_windows+b.navigation_windows):expected.append(e)
                else:unexpected.append(e)
            (out/'console_audit.json').write_text(json.dumps(dict(expected=expected,unexpected=unexpected),indent=2)+'\n')
            assert not unexpected,'Unexpected browser Console error; inspect console_audit.json'
            browser_network=[e['params'] for e in b.events if e.get('method')=='network.beforeRequestSent']
            assert not any('api.upstox.com' in json.dumps(e) or 'authorized_redirect_uri' in json.dumps(e) for e in browser_network)
            note('console_network_no_credentials_or_upstream_browser_requests',unexpected_errors=0,expected_restart_navigation_messages=len(expected))
        reduced=out/'reduced-motion';reduced.mkdir()
        with ReducedBrowser(reduced) as b:
            mode(b,False);theme(b);b.goto('/stocks/RELIANCE');b.text('SYNTHETIC STREAM — NOT NSE MARKET DATA')
            assert b.js("matchMedia('(prefers-reduced-motion: reduce)').matches")
            b.wait("document.querySelector('.q-price').textContent!=='Unavailable'")
            b.click(b.button('Initialize virtual account'));b.text('Synthetic virtual account initialized.');ready(b)
            synthetic=account(False)
            trade(b,'BUY',1,mobile=True,authorized=False);synthetic,syn_buy=settled(synthetic,'BUY',1,False)
            trade(b,'SELL',1,mobile=True,authorized=False);synthetic,syn_sell=settled(synthetic,'SELL',1,False)
            assert synthetic['positions']==[] and ledger()==saved_ledger
            screenshot(b,'reduced_motion_synthetic_mobile.png')
            note('os_reduced_motion_actual_mobile_buy_sell_and_account_isolation',matches=True,buy=syn_buy,sell=syn_sell)
        (out/'acceptance.json').write_text(json.dumps(dict(schema_version='B2_5_BROWSER_ACCEPTANCE_V1',checks=checks,real_broker_orders=False,database=str(db.relative_to(ROOT))),indent=2)+'\n')
    finally:
        c.close()
        if process and process.poll() is None:process.terminate();process.wait(timeout=15)
        log.close()

if __name__=='__main__':main()
