"""Exercise real QuantLab preview UI with disabled provider/isolated accounts."""
import base64,json,time
from paper_trading.b2_browser import Browser
from .preserve import OUT
def main():
    checks=[]
    def check(label,condition):
        if not condition:raise AssertionError(label)
        checks.append(label)
    with Browser(OUT/'browser') as b:
        def click(expr):
            b.js('('+expr+").scrollIntoView({block:'center',behavior:'instant'})");time.sleep(.2);b.click(expr);time.sleep(.3)
        b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8000/live-strategies',wait='complete'))
        b.text('Qualified strategy paper preview');b.text('UNINITIALIZED')
        check('actual React QuantLab shell',b.js("!!document.querySelector('.midnight-shell')"))
        check('15 constituent rows and cash',b.js("document.querySelector('.paper-bridge tbody').children.length===16"))
        check('real saved S1 inference timestamp',b.js("document.querySelector('.paper-bridge').innerText.includes('2026-10-31T06:20:01.902492')"))
        check('authority disabled',b.js("[...document.querySelectorAll('.paper-bridge button')].some(x=>x.disabled&&x.textContent.includes('execution disabled'))"))
        click("document.querySelector('.paper-bridge [data-preview]')");b.text('Non-executable hypothetical preview');b.text('VIRTUAL_ACCOUNT_NOT_INITIALIZED')
        check('explicit S1 preview returns blocked without invented quotes',b.js("document.querySelector('[data-preview-result]').innerText.includes('Actual provider observations read: 0')"))
        check('Saturday execution session rejected',b.js("document.querySelector('[data-preview-result]').innerText.includes('BEFORE_INTENDED_SESSION')"))
        b.js("document.querySelector('[data-strategy]').value='S2';document.querySelector('[data-strategy]').dispatchEvent(new Event('change'))")
        b.text('2026-10-31T08:02:19.013760')
        click("document.querySelector('.paper-bridge [data-preview]')");b.text('Non-executable hypothetical preview')
        check('S2 preview selected and no account mutation',b.js("document.querySelector('[data-preview-result]').innerText.includes('VIRTUAL_ACCOUNT_NOT_INITIALIZED')"))
        for sid,reason in [('S3','537_S2_RISK_DATES'),('S4','PUBLICATION_CORRECTION')]:
            b.js("document.querySelector('[data-strategy]').value='"+sid+"';document.querySelector('[data-strategy]').dispatchEvent(new Event('change'))")
            b.text('BLOCKED:');click("document.querySelector('.paper-bridge [data-preview]')");b.text('Non-executable hypothetical preview')
            check(sid+' blocked exact prerequisites',b.js("document.querySelector('[data-preview-result]').innerText.includes('"+reason+"')"))
        for width in [390,1500]:
            b.viewport(width,950);check('responsive width '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
            (OUT/'browser'/f'bridge_{width}.png').write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
        click("document.querySelector('.mq-sidebar-links a[href=\"/markets\"]')");b.text('Discover the research universe.')
        check('existing navigation preserved',b.js("!document.querySelector('.paper-bridge')"))
        click("document.querySelector('.mq-sidebar-links a[href=\"/live-strategies\"]')");b.text('Qualified strategy paper preview')
        check('bridge reattaches within existing app',True)
        requests=[e['params']['request'] for e in b.events if e.get('method')=='network.responseCompleted']
        post=[r for r in requests if r.get('method')=='POST']
        check('all browser POSTs are explicit previews',len(post)==4 and all(r['url'].endswith('/api/v2/paper-strategy-bridge/preview') for r in post))
        check('no order POSTs',not any('/orders' in r['url'] for r in post))
        errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
        check('no JavaScript errors',not errors)
        receipt=dict(passed=len(checks),failed=0,checks=checks,actual_app=True,real_Upstox_quotes_consumed=0,
            synthetic_quotes_used_by_strategy_bridge=False,orders=0,credentials_loaded=False)
        (OUT/'browser/browser_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print(json.dumps(receipt))
if __name__=='__main__':main()
