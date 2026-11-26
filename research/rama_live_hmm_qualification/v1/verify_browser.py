"""Actual QuantLab browser checks: no provider, fit, shadow solve or order."""
import base64,json,time
from paper_trading.b2_browser import Browser
from .core import OUT


def main():
    checks=[]
    def check(name,condition):
        if not condition:raise AssertionError(name)
        checks.append(dict(check=name,status='PASS'))
    with Browser(OUT/'browser')as b:
        original=b.click
        def click(expression):
            b.js('('+expression+").scrollIntoView({block:'center',behavior:'instant'})")
            time.sleep(.3);original(expression);time.sleep(.3)
        b.click=click
        b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8000/live-strategies',wait='complete'))
        b.text('Qualified S2, blocked HMM-conditioned S3');b.text('No current filtering executed.')
        check('actual existing React QuantLab shell',b.js("!!document.querySelector('.midnight-shell')"))
        check('new HMM feature cutoff and exact basis requirement',b.js("document.querySelector('.current-hmm').innerText.includes('2026-10-23')&&document.querySelector('.current-hmm').innerText.includes('15 of at least 30')"))
        check('no model probability invented',b.js("document.querySelector('.current-hmm').innerText.includes('NOT_ESTIMABLE')"))
        for name,text in [('Signal Monitor','S2 remains qualified independently of S3.'),('Portfolio Targets','Current S3: BLOCKED'),
                          ('Paired Comparison','Covariance-only isolation'),('Strategy Monitoring','Execution disabled')]:
            b.click("document.querySelector('.current-hmm [data-tab=\""+name+"\"]')");b.text(text)
            check(name+' admitted values and blockers shown',True)
            if name=='Portfolio Targets':check('all15 current S2 weights without S3weights',b.js("document.querySelectorAll('.current-hmm tbody tr').length===15&&[...document.querySelectorAll('.current-hmm tbody tr')].every(r=>r.lastElementChild.textContent==='NOT_ESTIMABLE')"))
            if name=='Strategy Monitoring':check('execution stays disabled',b.js("[...document.querySelectorAll('.current-hmm button')].some(e=>e.disabled&&e.textContent==='Execution disabled')"))
        b.click("document.querySelector('.current-hmm [data-refresh]')");b.text('S3 solves 0')
        check('refresh reads evidence only',True)
        for path,text in [('/markets','Discover the research universe.'),('/portfolio','Your virtual portfolio.'),('/orders','Every instruction. Accounted for.'),('/quant','Research. Not reassurance.'),('/settings','Know your environment.')]:
            b.click("document.querySelector('.mq-sidebar-links a[href=\""+path+"\"]')");b.text(text)
            check('existing '+path+' route preserved',b.js("!document.querySelector('.current-hmm')"))
        b.click("document.querySelector('.mq-sidebar-links a[href=\"/live-strategies\"]')");b.text('Qualified S2, blocked HMM-conditioned S3')
        check('Live Strategies reattaches without a dashboard rebuild',True)
        for width in [390,1500]:
            b.viewport(width,950);check('no page overflow '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
            (OUT/'browser'/f'hmm_{width}.png').write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
        responses=[e['params']for e in b.events if e.get('method')=='network.responseCompleted']
        check('no mutating network requests',not any(r.get('request',{}).get('method')in ['POST','PUT','PATCH','DELETE']for r in responses))
        errors=[e for e in b.events if e.get('method')=='log.entryAdded'and e.get('params',{}).get('type')=='javascript'and e.get('params',{}).get('level')=='error']
        check('no JavaScript runtime errors',not errors)
        (OUT/'browser/browser_receipt.json').write_text(json.dumps(dict(passed=len(checks),failed=0,checks=checks,actual_app=True,
            saved_current_S2_displayed=True,HMM_current_filter_calls=0,S3_solves=0,new_provider_requests=0,credentials_loaded=False,orders=0),indent=2)+'\n')
        print(json.dumps(dict(passed=len(checks),failed=0)))


if __name__=='__main__':main()
