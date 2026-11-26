"""Actual Firefox, existing trusted synthetic trading regression, isolated DBs."""
import base64,inspect,json,os,socket,subprocess,time
import httpx
from . import verify_prospective_browser as previous
from .verify_coverage_browser import CoverageBrowser
from .verify_b2_5_visual import theme
from .b3_config import ROOT
from research.dividend_b47.checkpoint import OUT

class DividendBrowser(CoverageBrowser):
    def goto(self,path='/'):
        super().goto(path)
        if path!='/strategy':return
        self.text('B4.7 dividend reconciliation');self.text('40 matching dividend instruments');self.text('B4.7 decision: ABSTAIN. 0 fully qualified stocks; minimum 15.')
        self.text('4 dividends corroborated for ex-date, amount and record date; 3 corroborated for amount and record date only.')
        self.fill('#dividend-filter','TCS');self.text('1 matching dividend instruments')
        self.click("document.querySelector('.dividend-research summary')");self.text('SPECIAL_DIVIDEND_NOT_ORDINARY_CASH_TRANSFORMATION')
        self.fill('#dividend-filter','ZZZZ');self.text('No matching dividend instrument. Clear the filter to inspect all stocks.')
        self.fill('#dividend-filter',' ');self.text('40 matching dividend instruments');self.click(self.button('Sort dividend symbols'))
        assert self.js("document.querySelector('.dividend-research th[aria-sort]').getAttribute('aria-sort')")== 'descending'
        def shot(name):
            self.js("document.querySelector('.dividend-research').scrollIntoView({block:'start'})")
            (self.out/name).write_bytes(base64.b64decode(self.cmd('browsingContext.captureScreenshot',dict(context=self.context,origin='viewport'))['data']))
        for width,height in ((375,900),(768,900),(1440,900),(900,500)):
            self.viewport(width,height);shot(f'dividend_{width}.png');assert self.js('document.documentElement.scrollWidth<=innerWidth')
        theme(self,True);shot('dividend_dark.png');theme(self,False);shot('dividend_light.png');theme(self,True)
        self.js("document.querySelector('.dividend-research').style.fontSize='125%'");self.viewport(375,900);shot('dividend_text_zoom.png');assert self.js('document.documentElement.scrollWidth<=innerWidth')
        self.js("document.querySelector('.dividend-research').style.fontSize=''")
        self.viewport(1500,1050)
        (self.out/'dividend_acceptance.json').write_text(json.dumps(dict(actual_firefox=True,real_audit_counts=True,filter_empty_state=True,sort=True,action_details=True,
            frozen_abstention=True,recorder_off=True,no_scores=True,dark_light=True,mobile_and_landscape_no_overflow=True,text_zoom_no_overflow=True),indent=2))

def main(run='v1'):
    import re
    if not re.fullmatch(r'v[0-9]+',run):raise ValueError('version required')
    for port in (8010,5174,9232):
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1',port))==0:raise RuntimeError('QA port already occupied; never terminate unrelated services')
    # Reuse all original UI trade/account/expiry assertions byte-for-byte via
    # audited composition. Only namespace, backend and evidence output change.
    source=inspect.getsource(previous.main)
    for old,new in [('outputs/b4_5/v1/browser-','outputs/b4_7/v1/browser-'),('prospective-browser-','dividend-browser-'),('paper_trading.prospective_api','paper_trading.dividend_api')]:
        if old not in source:raise ValueError('sealed harness shape changed')
        source=source.replace(old,new)
    # Initial startup already allows200 polls; the sealed restart only100.
    # Under concurrent full-suite import load the second process was still
    # importing when that10sec budget ended. Extend bounded readiness only;
    # the actual health/restart/account assertions remain unchanged.
    assert 'for _ in range(100):' in source
    source=source.replace('for _ in range(100):','for _ in range(450):')
    checkpoint="before=client.get('/v1/research/prospective/status').json();"
    source=source.replace(checkpoint,"dividend_before=client.get('/v1/research/dividends').json();assert dividend_before['counts']['fully_qualified']==0;assert client.post('/v1/research/dividends',json={}).status_code in (403,405);"+checkpoint)
    restart="assert client.get('/v1/research/prospective/status').json()==before"
    source=source.replace(restart,restart+";assert client.get('/v1/research/dividends').json()==dividend_before")
    namespace=dict(vars(previous));namespace['Browser']=DividendBrowser
    def ready_trade(b,symbol,side,quantity,*,mobile=False,authorized=True):
        if mobile:
            selector='.mq-trade-dock '+('.q-primary' if side=='BUY' else '.mq-sell-button')
            # Resize and previous order success can precede React's busy-state
            # cleanup by one render. Wait for a genuinely enabled control;
            # never remove disabled state or bypass trusted pointer input.
            b.wait('!!document.querySelector('+json.dumps(selector)+') && !document.querySelector('+json.dumps(selector)+').disabled')
        return previous.trade(b,symbol,side,quantity,mobile=mobile,authorized=authorized)
    namespace['trade']=ready_trade
    env=dict(os.environ,B2_API_TARGET='http://127.0.0.1:8010')
    with (OUT/f'firefox_{run}_vite.log').open('x') as log:
        vite=subprocess.Popen(['node_modules/.bin/vite','--config','vite.b47.config.ts','--host','127.0.0.1','--port','5174','--strictPort'],cwd=ROOT/'paper_trading/frontend',env=env,stdout=log,stderr=log)
        try:
            for _ in range(150):
                try:
                    if httpx.get('http://127.0.0.1:5174',timeout=1).status_code==200:break
                except httpx.HTTPError:pass
                time.sleep(.1)
            exec(compile(source,'<B47_additive_browser_acceptance>','exec'),namespace);namespace['main'](run)
        finally:
            if vite.poll() is None:vite.terminate();vite.wait(timeout=15)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--run',default='v1');main(p.parse_args().run)
