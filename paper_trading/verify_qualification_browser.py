"""Compose the proven B4.7 isolated synthetic regression plus B4.8 read-only QA."""
import base64,inspect,json
from . import verify_dividend_browser as previous
from .verify_dividend_browser import DividendBrowser
from .verify_b2_5_visual import theme
from .b3_config import ROOT
from research.qualification_b48.prepare import OUT

class QualificationBrowser(DividendBrowser):
    def goto(self,path='/'):
        super().goto(path)
        if path!='/strategy':return
        self.text('B4.8 real-data qualification');self.text('Refreshed stocks: 36.');self.text('B4.8 inference: ABSTAIN. 0 fully qualified stocks; minimum 15.')
        self.text('Required completed cutoff: 2026-10-23.');self.text('Genuine forward predictions: 0. Genuine outcomes: 0. Passive recorder OFF.')
        for label,count in [('Finite current numerical feature vectors (not qualified)',33),('Stable current completed cutoff',36),('Fully qualified inputs',0),('Supported full-window identity',0),('Supported full-window raw basis',0)]:
            expression="[...document.querySelectorAll('[aria-label=\"B4.8 qualification stages\"] tbody tr')].find(e=>e.querySelector('th').textContent==="+json.dumps(label)+").querySelector('td').textContent==="+json.dumps(str(count))
            assert self.js(expression),label
        self.fill('#qualification-filter','BAJAJ-AUTO');self.text('1 matching B4.8 instruments')
        self.click("[...document.querySelectorAll('.qualification-research summary')].find(e=>e.textContent.includes('B4.8 evidence for'))")
        self.text('NO_INDEPENDENT_RAW_BASIS_INTERVAL_2026-01-16_TO_2026-10-23')
        assert self.js("[...document.querySelectorAll('.qualification-research a')].some(e=>e.href==='https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=BAJAJ-AUTO')")
        self.fill('#qualification-filter','ZZZZ');self.text('No matching B4.8 instrument. Clear the filter to inspect all stocks.')
        self.fill('#qualification-filter',' ');self.text('40 matching B4.8 instruments')
        def shot(name):
            self.js("document.querySelector('.qualification-research').scrollIntoView({block:'start'})")
            (self.out/name).write_bytes(base64.b64decode(self.cmd('browsingContext.captureScreenshot',dict(context=self.context,origin='viewport'))['data']))
        for w,h in ((375,900),(768,900),(1440,900),(900,500)):
            self.viewport(w,h);shot(f'qualification_{w}.png');assert self.js('document.documentElement.scrollWidth<=innerWidth')
        theme(self,True);shot('qualification_dark.png');theme(self,False);shot('qualification_light.png');theme(self,True)
        self.viewport(1500,1050)
        (self.out/'qualification_acceptance.json').write_text(json.dumps(dict(actual_firefox=True,read_only=True,current_cutoff=True,correct36_stable_and33_numeric=True,abstain=True,recorder_off=True,filter_and_details=True,dark_light=True,mobile_landscape_no_overflow=True),indent=2))

def main(run='v1'):
    source=inspect.getsource(previous.main)
    for old,new in [('outputs/b4_7/v1/browser-','outputs/b4_8/v1/browser-'),('dividend-browser-','qualification-browser-'),('paper_trading.dividend_api','paper_trading.qualification_api'),('vite.b47.config.ts','vite.b48.config.ts')]:
        assert old in source;source=source.replace(old,new)
    namespace=dict(vars(previous));namespace['DividendBrowser']=QualificationBrowser;namespace['OUT']=OUT
    exec(compile(source,'<B48_browser_composition>','exec'),namespace);namespace['main'](run)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--run',default='v1');main(p.parse_args().run)
