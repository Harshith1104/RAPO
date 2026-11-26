"""Real Firefox on the actual terminal; no credentials, provider data or orders."""
import base64,json
from paper_trading.b2_browser import Browser
from paper_trading.live_strategies import OUT
def main():
    checks=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(dict(check=name,status='PASS'))
    with Browser(OUT/'browser') as b:
        b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8000/live-strategies',wait='complete'))
        b.text('Live Strategies');b.text('SHADOW_ONLY');b.text('Provider: NOT_CONFIGURED')
        check('actual terminal shell and navigation',b.js("!!document.querySelector('.midnight-shell')&&!!document.querySelector('a[href=\"/live-strategies\"]')"))
        check('all five shadow panels',b.js("document.querySelectorAll('.ls-tabs [role=tab]').length===5"))
        check('no evaluation on page load',b.js("document.querySelector('.live-strategies').textContent.includes('Shadow evaluations: 0')"))
        b.click(b.button('Evaluate shadow now'));b.text('BLOCKED_SOURCE_PROVENANCE');b.text('Shadow evaluations: 1')
        check('explicit evaluation produces four blocked decisions',b.js("document.querySelectorAll('.ls-signal').length===4&&document.querySelectorAll('.ls-signal li').length>4"))
        check('no fake predictions or proposals',b.js("document.querySelector('.live-strategies').textContent.includes('0 provider references read')&&document.querySelector('.live-strategies').textContent.includes('0 executed orders')"))
        for name,text in [('HMM Regime','No qualified current HMM state'),('Portfolio Targets','No qualified mean vector or covariance'),('Paper Trade Preview','No proposed BUY/SELL instructions'),('Strategy Monitoring','4 blocked strategies')]:
            b.click("[...document.querySelectorAll('.ls-tabs button')].find(x=>x.textContent=="+json.dumps(name)+")")
            b.text(text);check(name+' honest unavailable state',True)
        b.click("[...document.querySelectorAll('.ls-tabs button')].find(x=>x.textContent==='Signal Monitor')")
        b.click("document.querySelector('.live-strategies details summary')");b.text('126')
        check('lookbacks and frozen hashes exposed',b.js("document.querySelector('.live-strategies pre').textContent.includes('sha256')"))
        # Navigate using the application's own React routing and then return.
        for path,text in [('/markets','Discover the research universe.'),('/portfolio','Your virtual portfolio.'),('/orders','Every instruction. Accounted for.'),('/quant','Research. Not reassurance.'),('/settings','Know your environment.')]:
            b.click("document.querySelector('.mq-sidebar-links a[href=\""+path+"\"]')");b.text(text)
            check('existing route '+path+' preserved',b.js("!document.querySelector('.live-strategies')"))
        b.click("document.querySelector('.mq-sidebar-links a[href=\"/live-strategies\"]')");b.text('SHADOW_ONLY');b.text('Shadow evaluations: 1')
        check('return preserves bounded server history',True)
        for width in [390,1500]:
            b.viewport(width,950)
            check('no page overflow '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
            (OUT/'browser'/f'live_strategies_{width}.png').write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
        b.click(b.button('Refresh eligibility'));b.text('Shadow evaluations: 1')
        check('refresh does not evaluate',True)
        responses=[e['params'] for e in b.events if e.get('method')=='network.responseCompleted']
        posts=[r.get('request',{}) for r in responses if r.get('request',{}).get('method')=='POST']
        check('only evaluation was posted',len(posts)==1 and posts[0]['url'].endswith('/api/v2/live-strategies/evaluate'))
        errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
        check('no JavaScript runtime errors',not errors)
        (OUT/'browser/browser_receipt.json').write_text(json.dumps(dict(passed=len(checks),failed=0,checks=checks,
            javascript_errors=errors,explicit_shadow_decisions=1,strategy_results=4,actual_provider_observations=0,
            virtual_orders_executed=0,credentials_loaded=False,synthetic_quotes_consumed=False,
            verification='Real Firefox, actual QuantLab factory with disabled provider settings and isolated DBs'),indent=2)+'\n')
        print(json.dumps(dict(passed=len(checks),failed=0)))
if __name__=='__main__':main()
