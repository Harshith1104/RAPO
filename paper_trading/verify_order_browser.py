"""B0.1 trusted Firefox pointer/key order-flow acceptance.

Requires an ISOLATED B0.1 backend DB on port 8000 and Vite on 5173.
Only actual UI handlers submit quotes/accounts/orders. HTTP is read-only
and independently verifies balances, orders and the journal.
Usage: python -m paper_trading.verify_order_browser NEW_OUTPUT_DIR [fixed]
"""
import base64,json,socket,subprocess,sys,tempfile,time
from pathlib import Path
import httpx
from websockets.sync.client import connect

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
    fixed=len(sys.argv)>2 and sys.argv[2]=='fixed'
    with socket.socket() as probe:
        probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);probe.bind(('127.0.0.1',9222))
    events=[];checks=[];seq=0
    with tempfile.TemporaryDirectory(prefix='btp-b01-browser-') as profile,(out/'firefox.log').open('x') as log:
        process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',profile,'--remote-debugging-port','9222','about:blank'],stdout=log,stderr=log)
        ws=None
        try:
            for _ in range(150):
                try:ws=connect('ws://127.0.0.1:9222/session',open_timeout=1,proxy=None,legacy=True);break
                except OSError:time.sleep(.1)
            if ws is None:raise RuntimeError('Firefox unavailable')
            def cmd(method,params):
                nonlocal seq
                seq+=1;ws.send(json.dumps(dict(id=seq,method=method,params=params)))
                while True:
                    r=json.loads(ws.recv(timeout=30))
                    if 'method' in r:events.append(r)
                    if r.get('id')==seq:
                        if r.get('type')=='error':raise RuntimeError(r)
                        return r['result']
            capabilities=cmd('session.new',{'capabilities':{}})
            cmd('session.subscribe',{'events':['log.entryAdded','network.beforeRequestSent','network.responseCompleted','network.fetchError']})
            context=cmd('browsingContext.create',{'type':'tab'})['context']
            cmd('browsingContext.setViewport',{'context':context,'viewport':{'width':1500,'height':1100}})
            cmd('browsingContext.navigate',{'context':context,'url':'http://127.0.0.1:5173/','wait':'complete'})
            def js(expression):
                r=cmd('script.evaluate',{'expression':expression,'target':{'context':context},'awaitPromise':True})
                if r.get('type')=='exception':raise RuntimeError(r)
                return r['result'].get('value')
            def wait(expression):
                for _ in range(240):
                    result=js(expression)
                    if result:return result
                    time.sleep(.1)
                raise AssertionError('Timed out: '+expression+'\n'+js('document.body.innerText'))
            def text(value):return wait('document.body.innerText.includes('+json.dumps(value)+')')
            def button(label):return "[...document.querySelectorAll('button')].find(x=>x.textContent.trim().startsWith("+json.dumps(label)+"))"
            def click(node):
                point=js("(()=>{const e="+node+"; if(!e||e.disabled)throw Error('Missing/disabled UI control');e.scrollIntoView({block:'center'});const r=e.getBoundingClientRect();return JSON.stringify({x:Math.round(r.x+r.width/2),y:Math.round(r.y+r.height/2)})})()")
                p=json.loads(point)
                cmd('input.performActions',{'context':context,'actions':[{'type':'pointer','id':'mouse','parameters':{'pointerType':'mouse'},'actions':[{'type':'pointerMove','x':p['x'],'y':p['y'],'duration':0},{'type':'pointerDown','button':0},{'type':'pointerUp','button':0}]}]})
            def keys(values):
                cmd('input.performActions',{'context':context,'actions':[{'type':'key','id':'keyboard','actions':[a for v in values for a in ({'type':'keyDown','value':v},{'type':'keyUp','value':v})]}]})
            def quantity(value):
                click("document.querySelector('.terminal-grid input[type=number]')")
                cmd('input.performActions',{'context':context,'actions':[{'type':'key','id':'keyboard','actions':[{'type':'keyDown','value':'\ue009'},{'type':'keyDown','value':'a'},{'type':'keyUp','value':'a'},{'type':'keyUp','value':'\ue009'}]}]})
                keys(list(str(value)));keys(['\ue004'])
            def screenshot(name):
                data=cmd('browsingContext.captureScreenshot',{'context':context})['data']
                with (out/name).open('xb') as f:f.write(base64.b64decode(data))
            def note(name,**data):checks.append(dict(check=name,**data));print(name,flush=True)
            with httpx.Client(base_url='http://127.0.0.1:8000/api/v1',timeout=20) as client:
                text('Archived close · 2023-12-29')
                if not client.get('/account').json()['initialized']:
                    click(button('Initialize virtual account'));text('Synthetic virtual account initialized.')
                before=client.get('/account').json()
                click("[...document.querySelectorAll('nav button')].find(x=>x.textContent.includes('Order Terminal'))")
                text('Manual virtual instruction')
                # Native keyboard selection triggers React's normal change handler.
                js("document.querySelector('.terminal-grid select').focus()");keys(['w','\ue004'])
                wait("document.querySelector('.terminal-grid select').value==='WIPRO'")
                quantity(3)
                confirm=button('Confirm virtual buy')
                assert js(confirm+'.disabled') is True
                assert js("document.querySelector('input[type=checkbox]').checked") is False
                totals=js("document.querySelector('.order-total').innerText")
                if fixed:
                    text('Generate a fresh synthetic quote');assert '₹0.00' not in totals
                else:assert totals.count('₹0.00')==3
                note('before_quote_disabled',totals=totals,missing_acknowledgment=True)
                screenshot('before_quote.png')
                click(button('Generate fresh synthetic quote'));wait("document.querySelector('.quote')!==null")
                qtext=js("document.querySelector('.quote').innerText");totals=js("document.querySelector('.order-total').innerText")
                assert '₹0.00' not in totals and js(confirm+'.disabled') is True
                click("document.querySelector('input[type=checkbox]')");wait(confirm+'.disabled===false')
                screenshot('buy_ready.png')
                existing={x['id'] for x in client.get('/orders').json()}
                click(confirm);text('BUY 3 WIPRO · synthetic fill')
                buy=next(o for o in client.get('/orders').json() if o['id'] not in existing)
                a=client.get('/account').json();assert buy['status']=='FILLED' and buy['side']=='BUY'
                assert a['cash_paise']==before['cash_paise']-3*buy['price_paise']-buy['fee_paise']
                oldqty=next((p['quantity'] for p in before['positions'] if p['symbol']=='WIPRO'),0)
                assert next(p['quantity'] for p in a['positions'] if p['symbol']=='WIPRO')==oldqty+3
                assert js("document.querySelector('.terminal-grid table tbody tr').cells[1].textContent")==str(oldqty+3)
                note('browser_buy_filled',quote=qtext,totals=totals,order=buy,cash_paise=a['cash_paise'])
                screenshot('buy_filled.png')
                click(button('SELL'));quantity(1);click(button('Generate fresh synthetic quote'))
                wait("document.querySelector('input[type=checkbox]').checked===false")
                click("document.querySelector('input[type=checkbox]')")
                sellbutton=button('Confirm virtual sell');wait(sellbutton+'.disabled===false')
                existing={x['id'] for x in client.get('/orders').json()}
                click(sellbutton);text('SELL 1 WIPRO · synthetic fill')
                sell=next(o for o in client.get('/orders').json() if o['id'] not in existing)
                after=client.get('/account').json();assert sell['status']=='FILLED'
                assert after['cash_paise']==a['cash_paise']+sell['price_paise']-sell['fee_paise']
                assert next(p['quantity'] for p in after['positions'] if p['symbol']=='WIPRO')==oldqty+2
                assert js("document.querySelector('.terminal-grid table tbody tr').cells[1].textContent")==str(oldqty+2)
                assert after['total_pnl_paise']==after['realized_net_fees_paise']+after['unrealized_paise']
                journal=client.get('/ledger').json()['journal'];sums={}
                for row in journal:sums[row['transaction_id']]=sums.get(row['transaction_id'],0)+row['amount_paise']
                assert all(v==0 for v in sums.values())
                assert sum(r['amount_paise'] for r in journal if r['epoch']==after['epoch'] and r['bucket']=='CASH')==after['cash_paise']
                note('browser_partial_sell_and_ledger',order=sell,cash_paise=after['cash_paise'],remaining=oldqty+2)
                screenshot('sell_filled.png')
                if fixed:
                    click(button('BUY'));quantity(1);click(button('Generate fresh synthetic quote'))
                    wait("document.querySelector('input[type=checkbox]').checked===false")
                    click("document.querySelector('input[type=checkbox]')");wait(confirm+'.disabled===false')
                    order_count=len(client.get('/orders').json());print('Waiting for real 30-second expiry',flush=True)
                    for _ in range(350):
                        if js(confirm+'.disabled'):break
                        time.sleep(.1)
                    assert js(confirm+'.disabled') is True;text('expired')
                    assert len(client.get('/orders').json())==order_count
                    note('browser_quote_expiry_no_trade');screenshot('quote_expired.png')
                    click(button('Generate fresh synthetic quote'))
                    wait("document.querySelector('input[type=checkbox]').checked===false")
                    quantity(1_000_000);click("document.querySelector('input[type=checkbox]')")
                    assert js(confirm+'.disabled') is True;text('Insufficient available cash')
                    note('browser_insufficient_cash_precheck_no_trade')
                click("[...document.querySelectorAll('nav button')].find(x=>x.textContent.includes('Activity'))")
                text('Balanced transaction journal')
                assert js("document.querySelector('.panel table tbody').innerText.includes('BUY 3 WIPRO')")
                assert js("document.querySelector('.panel table tbody').innerText.includes('SELL 1 WIPRO')")
                assert js("[...document.querySelectorAll('table')][1].innerText.includes('INVENTORY')")
                note('browser_activity_displays_orders_and_ledger');screenshot('activity_ledger.png')
                # Drain events while querying final page state.
                js('document.body.innerText')
                failures=[e for e in events if e.get('method')=='network.fetchError']
                api_failures=[e for e in failures if '/api/' in e['params']['request']['url']]
                errors=[e for e in events if e.get('method')=='log.entryAdded' and e['params'].get('level')=='error']
                responses=[dict(url=e['params']['response']['url'],status=e['params']['response']['status']) for e in events if e.get('method')=='network.responseCompleted' and '/api/' in e['params']['response']['url']]
                # Firefox may cancel its optional favicon load. Record it,
                # but distinguish it from an API/CORS or JavaScript failure.
                assert not api_failures and not errors,(api_failures,errors)
                assert all(x['status']<400 for x in responses),responses
                assert any('/quotes/WIPRO' in x['url'] and x['status']==200 for x in responses)
                assert sum('/orders' in x['url'] and x['status']==200 for x in responses)>=2
                receipt=dict(status='PASS',mode='fixed' if fixed else 'original',browser=capabilities.get('capabilities',{}),checks=checks,api_responses=responses,
                             console_errors=errors,api_network_failures=api_failures,network_failures=failures,orders_initiated_by='Firefox trusted pointer/key actions on React forms',
                             api_test_mutations=False,default_account_mutated=False)
                with (out/'browser_receipt.json').open('x') as f:json.dump(receipt,f,indent=2)
                with (out/'browser_events.json').open('x') as f:json.dump(events,f,indent=2)
            cmd('session.end',{})
        except BaseException as exc:
            with (out/'failure.json').open('x') as f:json.dump(dict(error=str(exc),checks=checks,events=events),f,indent=2)
            raise
        finally:
            if ws is not None:ws.close()
            if process.poll() is None:process.terminate();process.wait(timeout=15)

if __name__=='__main__':main()
