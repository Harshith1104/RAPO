"""Small Firefox BiDi smoke check using installed Firefox/websockets only.

No account mutation; validates React rendering and navigation against the
running local services. Not an interactive order-entry acceptance test.
"""
import base64,json,socket,subprocess,sys,tempfile,time
from pathlib import Path
from websockets.sync.client import connect
from .research_adapter import ROOT

def main():
    out=Path(sys.argv[1]).resolve()
    with socket.socket() as probe:probe.bind(('127.0.0.1',9222))
    with tempfile.TemporaryDirectory(prefix='btp-b0-firefox-') as profile, (out/'browser.log').open('x') as log:
        process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',profile,'--remote-debugging-port','9222','about:blank'],stdout=log,stderr=log)
        try:
            ws=None
            for _ in range(100):
                try:ws=connect('ws://127.0.0.1:9222/session',open_timeout=1,proxy=None);break
                except OSError:time.sleep(.1)
            if ws is None:raise RuntimeError('Firefox remote agent unavailable')
            sequence=0
            def command(method,params):
                nonlocal sequence
                sequence+=1;ws.send(json.dumps(dict(id=sequence,method=method,params=params)))
                while True:
                    r=json.loads(ws.recv(timeout=20))
                    if r.get('id')==sequence:
                        if r.get('type')=='error':raise RuntimeError(r)
                        return r['result']
            capabilities=command('session.new',{'capabilities':{}})
            context=command('browsingContext.create',{'type':'tab'})['context']
            command('browsingContext.setViewport',{'context':context,'viewport':{'width':1500,'height':1050}})
            command('browsingContext.navigate',{'context':context,'url':'http://127.0.0.1:5173/','wait':'complete'})
            def evaluate(expression):
                r=command('script.evaluate',{'expression':expression,'target':{'context':context},'awaitPromise':True})
                if r.get('type')=='exception':raise RuntimeError(r)
                return r['result'].get('value')
            def wait_text(text):
                for _ in range(150):
                    content=evaluate('document.body.innerText')
                    if text in content:return content
                    time.sleep(.1)
                raise AssertionError('Browser did not display '+text)
            def click(label):
                evaluate("[...document.querySelectorAll('nav button')].find(x=>x.textContent.includes("+json.dumps(label)+")).click()")
            body=wait_text('Give your research virtual capital.')
            body=wait_text('Archived close · 2023-12-29')
            assert 'SYNTHETIC DEMO' in body and 'NO LIVE FEED' in body and '40 research equities' in body
            screenshot=command('browsingContext.captureScreenshot',{'context':context})['data']
            with (out/'dashboard_loaded.png').open('xb') as f:f.write(base64.b64decode(screenshot))
            click('Research Lab');body=wait_text('historical_mean')
            assert 'pooled_shrinkage' in body and 'signal_reversal3' in body
            assert 'HMM challenger · not active' in body
            click('Portfolio Optimizer');body=wait_text('Proposed target weights')
            assert 'SUCCESS' in body and 'NOT ORDERS' in body and 'HIGH:' in body
            click('Order Terminal');body=wait_text('Manual virtual instruction')
            assert 'SYNTHETIC ONLY' in body and 'Confirm virtual buy' in body
            click('Activity');body=wait_text('Balanced transaction journal')
            assert 'No demo instructions yet.' in body
            width=evaluate('document.documentElement.scrollWidth <= window.innerWidth')
            assert width is True
            command('browsingContext.setViewport',{'context':context,'viewport':{'width':390,'height':844}})
            click('Overview');wait_text('Archived close · 2023-12-29')
            assert evaluate('document.documentElement.scrollWidth <= window.innerWidth') is True
            screenshot=command('browsingContext.captureScreenshot',{'context':context})['data']
            with (out/'dashboard_mobile.png').open('xb') as f:f.write(base64.b64decode(screenshot))
            with (out/'browser_receipt.json').open('x') as f:
                json.dump(dict(status='PASS',browser=capabilities.get('capabilities',{}),frontend='http://127.0.0.1:5173/',
                               desktop=[1500,1050],mobile=[390,844],react_research_rendered=True,
                               navigation_checked=['Overview','Research Lab','Portfolio Optimizer','Order Terminal','Activity'],
                               browser_order_submission=False,default_account_mutated=False),f,indent=2)
            command('session.end',{});ws.close()
            print('PASS: Firefox rendered archived research, allocation, navigation and responsive layouts; no account writes')
        finally:
            if process.poll() is None:process.terminate();process.wait(timeout=15)

if __name__=='__main__':main()
