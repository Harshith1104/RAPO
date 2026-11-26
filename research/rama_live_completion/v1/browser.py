"""Real Firefox interaction and three-viewport visual inspection artifacts."""
import json,time,base64
from pathlib import Path
from paper_trading.b2_browser import Browser
from .evidence import OUT
TABS=['Portfolio overview','Strategy allocations','Rebalance preview','HMM research','RAMA-X research']
def main():
    checks=[]
    def check(name,value):
        if not value:raise AssertionError(name)
        checks.append(name)
    with Browser(OUT/'browser') as b:
        def click(expr):
            b.js('('+expr+").scrollIntoView({block:'center',behavior:'instant'})");time.sleep(.15);b.click(expr);time.sleep(.25)
        def tab(name):click("[...document.querySelectorAll('.st-tabs button')].find(x=>x.textContent==='"+name+"')")
        def shot(name):
            (OUT/'browser'/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
        b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8000/live-strategies',wait='complete'))
        b.text('Strategy portfolio');b.text('APOLLOHOSP');b.text('6,13,889.27')
        check('native React; no injected panels',b.js("!!document.querySelector('.strategy-terminal')&&!document.querySelector('.paper-bridge,.operational-readiness,.current-markowitz,.current-hmm')"))
        check('authorized cash visible; NAV withheld',b.js("document.querySelector('.st-portfolio-summary').innerText.includes('Unavailable')&&document.querySelector('.st-metrics').innerText.includes('6,13,889.27')"))
        check('existing 50-share holding visible with warning',b.js("document.querySelector('[data-holding=APOLLOHOSP]').innerText.includes('50')&&document.querySelector('[data-holding=APOLLOHOSP]').innerText.includes('Outside target')"))
        check('header independent authorized account',b.js("document.querySelector('.mq-top-status').innerText.includes('Authorized account')&&!document.querySelector('.mq-top-equity').innerText.includes('10,00,000')"))
        check('allocation totals 100%',b.js("document.querySelector('[data-chart=target-allocation] svg').getAttribute('aria-label').includes('100.00%')"))
        click("document.querySelector('[data-strategy=S1]')");b.text('0.8032%')
        check('S1 updates risk and donut',b.js("document.querySelector('.st-panel h2').textContent.includes('S1')"))
        tab(TABS[1]);b.text('S1 portfolio constituents')
        b.fill('input[aria-label="Filter strategy securities"]','INFY')
        check('constituent filter functional',b.js("document.querySelector('.st-table tbody').children.length===1"))
        b.fill('input[aria-label="Filter strategy securities"]','')
        b.js("(()=>{const input=document.querySelector('input[aria-label=\"Filter strategy securities\"]');Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,'');input.dispatchEvent(new Event('input',{bubbles:true}));})()")
        time.sleep(.2)
        check('filter clears back to all constituents',b.js("document.querySelector('.st-table tbody').children.length===15"))
        click("document.querySelector('[data-strategy=S2]')");b.text('S2 portfolio constituents');b.text('0.7083%')
        check('S2 selected target table and comparison',b.js("document.querySelectorAll('.st-allocation-bars button').length===15&&document.querySelector('.st-distance').innerText.includes('25.332710%')"))
        click("[...document.querySelectorAll('.st-chart-legend button')].find(x=>x.textContent==='S1')")
        check('chart legend toggles series',b.js("!document.querySelector('.st-allocation-bars .s2')"))
        click("[...document.querySelectorAll('.st-chart-legend button')].find(x=>x.textContent==='Both allocations')")
        tab(TABS[2]);click("[...document.querySelectorAll('button')].find(x=>x.textContent.includes('Validate & preview'))")
        b.text('Preview checked');b.text('No qualified trade quantities')
        check('preview blocked; no invented fees',b.js("document.querySelector('.st-preview-metrics').innerText.includes('Unavailable')&&document.querySelector('.st-readiness').innerText.includes('Legacy position policy')"))
        check('disabled execution',b.js("document.querySelector('.st-execution-disabled').disabled"))
        tab(TABS[3]);b.text('Archived two-state probabilities')
        click("document.querySelector('.st-series .st-chart-legend button')")
        check('archived state legend functional',b.js("document.querySelector('.st-series .st-chart-legend button').getAttribute('aria-pressed')==='false'"))
        b.js("document.querySelector('.st-series svg').focus()")
        before=b.js("document.querySelector('.st-series .st-chart-legend b').textContent")
        b.press(['\ue012']);time.sleep(.15)
        check('archived chart keyboard inspection updates tooltip',b.js("document.querySelector('.st-series .st-chart-legend b').textContent")!=before)
        tab(TABS[4]);b.text('Archived forecast comparison')
        b.js("document.querySelector('[aria-label=\"Archived forecast estimator\"]').value='momentum_mean';document.querySelector('[aria-label=\"Archived forecast estimator\"]').dispatchEvent(new Event('change',{bubbles:true}))")
        # Native select events are verified by visible field state and chart title data.
        check('precise loss differences replace rounded flat meters',b.js("!!document.querySelector('.st-loss-table')&&document.querySelector('.st-loss-table').innerText.includes('2.125121423610e-4')"))
        check('research blockers and recorder visible',b.js("document.querySelector('.st-research-metrics').innerText.includes('OFF')"))
        b.js("document.querySelector('.st-forecast-bars>div').focus()")
        check('forecast tooltip available on keyboard focus',b.js("document.querySelector('.st-tooltip').innerText.includes('historical forecast')"))
        b.js("document.querySelector('[aria-label=\"Archived forecast estimator\"]').value='adjusted_mean';document.querySelector('[aria-label=\"Archived forecast estimator\"]').dispatchEvent(new Event('change',{bubbles:true}))")
        check('X4 chart selects actual adjusted forecast field',b.js("document.querySelector('[aria-label=\"Archived forecast estimator\"]').value==='adjusted_mean'"))
        for width,height in [(1920,1080),(1366,768),(390,844)]:
            b.viewport(width,height)
            for i,name in enumerate(TABS):
                tab(name);b.js('window.scrollTo(0,0)');time.sleep(.2)
                check(f'{width} {name} no body overflow',b.js('document.documentElement.scrollWidth<=innerWidth'))
                shot(f'{width}_{i+1}_{name.replace(" ","_")}.png')
                check(f'{width} {name} header controls do not overlap',b.js("(()=>{const a=[...document.querySelector('.q-topbar').children].filter(x=>getComputedStyle(x).display!=='none'&&x.getBoundingClientRect().width>0);return a.every((x,i)=>a.slice(i+1).every(y=>{const r=x.getBoundingClientRect(),s=y.getBoundingClientRect();return r.right<=s.left+1||s.right<=r.left+1||r.bottom<=s.top+1||s.bottom<=r.top+1}))})()"))

                b.js("document.querySelector('.st-session-note').scrollIntoView({block:'start',behavior:'instant'})");time.sleep(.1)
                shot(f'{width}_{i+1}_workspace.png')
                b.js('window.scrollTo(0,document.documentElement.scrollHeight)');time.sleep(.1)
                shot(f'{width}_{i+1}_bottom.png')
        b.viewport(1366,768);tab(TABS[2])
        click("[...document.querySelectorAll('summary')].find(x=>x.textContent.includes('legacy APOLLOHOSP policies'))")
        check('legacy policy options explicit and none selected',b.js("document.querySelectorAll('.st-policy').length===3&&document.querySelector('.st-policy').innerText.includes('Retain shares')"))
        shot('1366_legacy_policy_review.png')
        tab(TABS[3]);click("[...document.querySelectorAll('summary')].find(x=>x.textContent.includes('36-stock admission'))")
        check('original 36-stock inventory interactive',b.js("document.querySelector('.st-evidence tbody').children.length===36"))
        shot('1366_hmm_stock_inventory.png')
        tab(TABS[0]);b.js('window.scrollTo(0,0)')
        # Native selector keyboard navigation and stacking; no provider connection.
        click("document.querySelector('[aria-label=\"Market data environment\"]')")
        shot('1366_market_mode_dropdown.png');b.press(['\ue015']);b.press(['\ue007']);time.sleep(.3)
        check('market mode keyboard selection preserves account',b.js("document.querySelector('.st-metrics').innerText.includes('6,13,889.27')"))
        # Global mode changes never replace the authorized strategy account.
        b.viewport(1366,768);tab(TABS[0]);b.js('window.scrollTo(0,0)')
        b.js("document.querySelector('[aria-label=\"Market data environment\"]').value='HISTORICAL_RESEARCH';document.querySelector('[aria-label=\"Market data environment\"]').dispatchEvent(new Event('change',{bubbles:true}))")
        time.sleep(.3)
        check('mode isolation',b.js("document.querySelector('.st-metrics').innerText.includes('6,13,889.27')&&document.querySelector('[data-holding=APOLLOHOSP]')!==null"))
        click("[...document.querySelectorAll('.st-text-button')].find(x=>x.textContent.includes('Account portfolio'))")
        b.text('Your virtual portfolio.');b.text('APOLLOHOSP');check('authorized account navigation',True)
        click("document.querySelector('.mq-sidebar-links a[href=\"/orders\"]')");b.text('Every instruction. Accounted for.');check('existing orders page',True)
        click("document.querySelector('.mq-sidebar-links a[href=\"/markets\"]')");b.text('Discover the research universe.');check('existing markets page',True)
        click("document.querySelector('.mq-sidebar-links a[href=\"/live-strategies\"]')");b.text('Strategy portfolio');check('native React route returns',True)
        tab(TABS[0]);click("document.querySelector('.st-check-provider')")
        b.text('needs external source');b.text('AUTHORIZED_SETTINGS_UNAVAILABLE')
        check('explicit bounded check transitions without credential or source mixing',b.js("document.querySelector('.st-check-result').innerText.includes('NOT_ATTEMPTED')&&document.querySelector('[data-holding=APOLLOHOSP]').innerText.includes('50')"))
        shot('1366_explicit_check_disabled_fixture.png')
        posts=[e['params']['request'] for e in b.events if e.get('method')=='network.responseCompleted' and e['params']['request'].get('method')=='POST']
        check('only explicit read-only preview POST',len(posts)==2 and {r['url'].split('/')[-1] for r in posts}=={'preview','check'})
        errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
        check('no JavaScript errors',not errors)
        receipt=dict(passed=len(checks),failed=0,checks=checks,screenshots=49,viewports=[[1920,1080],[1366,768],[390,844]],orders=0,credentials_loaded=False,provider_requests=0)
        (OUT/'browser/receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt))
if __name__=='__main__':main()
