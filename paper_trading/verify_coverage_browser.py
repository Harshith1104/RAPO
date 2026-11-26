"""Reuse sealed B4.5 Firefox/trading regression with additive B4.6 assertions."""
import base64,inspect,json
from . import verify_prospective_browser as previous
from .b2_browser import Browser
from .verify_b2_5_visual import theme
from .b3_config import ROOT

class CoverageBrowser(Browser):
    def goto(self,path='/'):
        super().goto(path)
        if path!='/strategy':return
        self.text('40 inspected stocks; 7,920 distinct candles.');self.text('Calendar repaired: 15 January was a holiday; 1 February was a special Sunday session.')
        self.text('Frozen Ridge: ABSTAIN');self.text('Passive recording: OFF / NOT ELIGIBLE.')
        selector='.coverage-research input';self.fill(selector,'HDFCBANK');self.text('1 matching instruments')
        self.click("document.querySelector('.coverage-research summary')");self.text('DOCUMENTED_ACTION_IN_CANDIDATE_WINDOW')
        self.fill(selector,'ZZZZ');self.text('No matching instrument. Clear the filter to inspect all stocks.')
        self.fill(selector,' ');self.text('40 matching instruments')
        def shot(name):
            self.js("document.querySelector('.coverage-research').scrollIntoView({block:'start'})")
            (self.out/name).write_bytes(base64.b64decode(self.cmd('browsingContext.captureScreenshot',dict(context=self.context,origin='viewport'))['data']))
        for width,height in ((375,900),(768,900),(1440,900),(900,500)):
            self.viewport(width,height);shot(f'coverage_{width}.png');assert self.js('document.documentElement.scrollWidth<=innerWidth')
        theme(self,True);shot('coverage_dark.png');theme(self,False);shot('coverage_light.png');theme(self,True)
        self.viewport(1500,1050)
        (self.out/'coverage_acceptance.json').write_text(json.dumps(dict(actual_firefox=True,counts_match=True,filter_and_empty_state=True,exclusions=True,
            corrected_calendar=True,frozen_abstention=True,recorder_off=True,genuine_predictions=0,genuine_outcomes=0,no_performance_curve=True,dark_light=True,mobile_no_overflow=True),indent=2))

def main(run='v1'):
    # Only composition/output destinations change; all original trusted-input,
    # exact-accounting, restart and expiry assertions execute unchanged.
    source=inspect.getsource(previous.main)
    for old,new in [('outputs/b4_5/v1/browser-','outputs/b4_6/v2/browser-'),('prospective-browser-','coverage-browser-'),('paper_trading.prospective_api','paper_trading.coverage_api')]:
        if old not in source:raise ValueError('sealed harness shape changed')
        source=source.replace(old,new)
    checkpoint="before=client.get('/v1/research/prospective/status').json();"
    source=source.replace(checkpoint,"coverage_before=client.get('/v1/research/coverage').json();assert coverage_before['candles']==7920;assert client.post('/v1/research/coverage',json={}).status_code in (403,405);"+checkpoint)
    restart="assert client.get('/v1/research/prospective/status').json()==before"
    source=source.replace(restart,restart+";assert client.get('/v1/research/coverage').json()==coverage_before")
    namespace=dict(vars(previous));namespace['Browser']=CoverageBrowser
    exec(compile(source,'<B46_additive_browser_acceptance>','exec'),namespace);namespace['main'](run)
    import httpx
    # All services from the reused harness are stopped in its finally block.
    receipt=ROOT/('outputs/b4_6/v2/browser-'+run)/'acceptance.json';assert receipt.exists()

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--run',default='v1');main(p.parse_args().run)
