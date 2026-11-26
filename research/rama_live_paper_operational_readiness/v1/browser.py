import json,time,base64
from paper_trading.b2_browser import Browser
from .probe import OUT
def main():
    checks=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name)
    with Browser(OUT/'browser') as b:
        def click(expr):
            b.js('('+expr+").scrollIntoView({block:'center',behavior:'instant'})");time.sleep(.2);b.click(expr);time.sleep(.3)
        b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8000/live-strategies',wait='complete'))
        b.text('Actual Upstox verification');b.text('15 genuine observations; 0 eligible individual quotes')
        check('existing QuantLab shell',b.js("!!document.querySelector('.midnight-shell')"))
        check('five existing strategy panels',b.js("document.querySelectorAll('[data-op-tab]').length===5"))
        check('15 genuine observed quote rows',b.js("document.querySelector('.op-panel tbody').children.length===15"))
        check('historical snapshot and closed connection explicit',b.js("document.querySelector('.op-panel').innerText.includes('now CLOSED')&&document.querySelector('.op-panel').innerText.includes('not an active connection')"))
        for tab,text in [('HMM Regime','Same-model causal continuation'),('Paired Comparison','saved model estimates'),('Strategy Monitoring','APOLLOHOSP is outside')]:
            click("document.querySelector('[data-op-tab=\""+tab+"\"]')");b.text(text);check(tab+' facts',True)
        check('execution remains disabled',b.js("document.querySelector('.op-panel').innerText.includes('DISABLED')"))
        click("document.querySelector('[data-op-tab=\"Portfolio Targets\"]')");b.text('Qualified strategy paper preview')
        check('existing bridge reused in targets panel',b.js("!!document.querySelector('[data-op-targets] .paper-bridge')"))
        click("document.querySelector('[data-preview]')");b.text('VIRTUAL_ACCOUNT_NOT_INITIALIZED')
        check('explicit preview blocked on isolated account',b.js("document.querySelector('[data-preview-result]').innerText.includes('BEFORE_INTENDED_SESSION')"))
        for width in [390,1500]:
            b.viewport(width,950);check('responsive targets '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
        click("document.querySelector('[data-op-tab=\"Signal Monitor\"]')")
        for width in [390,1500]:
            b.viewport(width,950);check('responsive actual evidence '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
            (OUT/'browser'/f'operational_{width}.png').write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
        click("document.querySelector('.mq-sidebar-links a[href=\"/markets\"]')");b.text('Discover the research universe.')
        check('existing navigation',b.js("!document.querySelector('.operational-readiness')"))
        click("document.querySelector('.mq-sidebar-links a[href=\"/live-strategies\"]')");b.text('Actual Upstox verification')
        check('reattach after React navigation',True)
        requests=[e['params']['request'] for e in b.events if e.get('method')=='network.responseCompleted']
        posts=[r for r in requests if r.get('method')=='POST']
        check('only explicit preview POST',len(posts)==1 and posts[0]['url'].endswith('/api/v2/paper-strategy-bridge/preview'))
        errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
        check('no JS runtime errors',not errors)
        r=dict(passed=len(checks),failed=0,checks=checks,actual_quotes_displayed_from_saved_verification=15,
            current_quotes_eligible=0,orders=0,provider_connections_by_browser=0,validation_credentials_loaded=False)
        (OUT/'browser/browser_receipt.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r))
if __name__=='__main__':main()
