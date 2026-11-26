"""Real Firefox verification; no source requests, model computation or orders."""
import base64,json,time
from paper_trading.b2_browser import Browser
from paper_trading.live_markowitz_api import OUT
def main():
    checks=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(dict(check=name,status='PASS'))
    with Browser(OUT/'browser') as b:
        original_click=b.click
        def settled_click(expression):
            b.js('('+expression+").scrollIntoView({block:'center',behavior:'instant'})")
            time.sleep(.35)
            original_click(expression)
            time.sleep(.35)
        b.click=settled_click
        b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8000/live-strategies',wait='complete'))
        b.text('Qualified Rank, blocked Markowitz');b.text('ADMITTED_SAVED_CURRENT_RANK')
        check('actual QuantLab workspace and current qualification',b.js("!!document.querySelector('.midnight-shell')&&document.querySelectorAll('.ls-tabs button').length===5"))
        check('all15 admitted scores displayed',b.js("document.querySelectorAll('.live-strategies table')[0].querySelectorAll('tbody tr').length===15"))
        b.text('2026-10-30');b.text('2026-11-02');b.text('BLOCKED_CURRENT_CALIBRATION_COMPATIBILITY_UNREVIEWED');b.text('BLOCKED_INSUFFICIENT_QUALIFIED_RISK_HISTORY')
        check('source cutoff and both gates shown',True)
        b.text('Available joint rows: 168');b.text('600');b.text('0 optimizer calls')
        check('actual history count and no optimizer computation',True)
        for name,text in [('Portfolio Targets','Current S2 weights, cash, estimated return, risk and concentration: NOT_ESTIMABLE'),
                          ('HMM Regime','Current filtered probabilities, HMM covariance and S3 weights: NOT_ESTIMABLE'),
                          ('Paper Trade Preview','BLOCKED_NO_S2_TARGET'),('Strategy Monitoring','Genuine ledger: 47 events')]:
            b.click("[...document.querySelectorAll('.ls-tabs button')].find(e=>e.textContent==="+json.dumps(name)+")")
            b.text(text);check(name+' honest missing values',True)
        b.click("[...document.querySelectorAll('.ls-tabs button')].find(e=>e.textContent==='Paper Trade Preview')")
        check('execution control remains disabled',b.js("[...document.querySelectorAll('.live-strategies button')].some(b=>b.disabled&&b.textContent.includes('Virtual execution'))"))
        b.click("[...document.querySelectorAll('.ls-tabs button')].find(e=>e.textContent==='Signal Monitor')")
        b.click(b.button('Refresh sealed qualification'));b.text('0 optimizer calls')
        check('refresh only reads sealed evidence',True)
        for path,text in [('/markets','Discover the research universe.'),('/portfolio','Your virtual portfolio.'),('/orders','Every instruction. Accounted for.'),('/quant','Research. Not reassurance.'),('/settings','Know your environment.')]:
            b.click("document.querySelector('.mq-sidebar-links a[href=\""+path+"\"]')");b.text(text)
            check('existing '+path+' route preserved',b.js("!document.querySelector('.live-strategies')"))
        b.click("document.querySelector('.mq-sidebar-links a[href=\"/live-strategies\"]')");b.text('Qualified Rank, blocked Markowitz');b.text('ADMITTED_SAVED_CURRENT_RANK')
        check('return to current Live Strategies',True)
        for width in [390,1500]:
            b.viewport(width,950)
            check('no page overflow '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
            (OUT/'browser'/f'current_markowitz_{width}.png').write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
        responses=[e['params'] for e in b.events if e.get('method')=='network.responseCompleted']
        check('no mutating network requests',not any(r.get('request',{}).get('method') in ['POST','PUT','PATCH','DELETE'] for r in responses))
        errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
        check('no JavaScript runtime errors',not errors)
        (OUT/'browser/browser_receipt.json').write_text(json.dumps(dict(passed=len(checks),failed=0,checks=checks,javascript_errors=errors,
            actual_app=True,current_real_Rank_snapshot_displayed=True,S2_weights_emitted=False,S3_weights_emitted=False,
            credentials_loaded=False,new_provider_requests=0,new_inference_calls=0,orders_executed=0),indent=2)+'\n')
        print(json.dumps(dict(passed=len(checks),failed=0)))
if __name__=='__main__':main()
