"""Read-only visual QA plus explicit UI-only virtual account/watchlist setup.

Requires the isolated b2_5-visual-v1 backend on 8010 and Vite on 5174.
Never submits an order or touches the default account.
"""
import base64,json,sys,time
from pathlib import Path
from .b2_browser import Browser

def theme(b,dark=True):
    if b.js("document.querySelector('.qlab').classList.contains('dark')")!=dark:
        b.click("document.querySelector('.q-theme')")
    b.wait("document.documentElement.dataset.theme==="+json.dumps('dark' if dark else 'light'))
    time.sleep(.35)

def ready(b):
    b.wait("document.querySelector('.mq-top-equity strong')?.textContent!=='Unavailable'")
    b.wait("!document.querySelector('.q-funding')")
    b.js('document.fonts.ready')
    time.sleep(.35)

def capture(b,name):
    if not b.js("!!document.querySelector('dialog[open]')"):b.js("window.scrollTo({top:0,behavior:'instant'})")
    time.sleep(.4)
    # Full-document Firefox captures relocate fixed chrome at nonzero scroll.
    # Modal captures must show the actual viewport, not a stitched background.
    if b.js("!!document.querySelector('dialog[open]')"):
        (b.out/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
    else:b.screenshot(name)

def main():
    run=sys.argv[1] if len(sys.argv)>1 else 'pass1'
    out=Path('outputs/b2_5/v1')/run
    out.mkdir(parents=True,exist_ok=False)
    with Browser(out) as b:
        b.goto('/settings');b.text('Know your environment.')
        theme(b)
        b.js("document.querySelector('select[aria-label=\"Data mode\"]').focus()")
        b.press(['\ue011','\ue015','\ue004'])
        b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA')
        b.wait("document.querySelector('.q-price').textContent!=='Unavailable'");time.sleep(.5)
        if b.js("!!("+b.button('Initialize virtual account')+")"):
            b.click(b.button('Initialize virtual account'));b.text('Upstox-quote virtual account initialized.')
        ready(b)
        if b.js("!!("+b.button('☆ Add to watchlist')+")"):b.click(b.button('☆ Add to watchlist'))
        b.wait("document.querySelector('.q-price').textContent!=='Unavailable'")
        time.sleep(3.2);b.screenshot('02_reliance_dark.png')
        b.goto('/stocks/TCS');b.text('Tata Consultancy Services')
        ready(b)
        if b.js("!!("+b.button('☆ Add to watchlist')+")"):b.click(b.button('☆ Add to watchlist'))
        capture(b,'03_tcs_dark.png')
        for path,name,text in [('/','01_overview_dark.png','Your market, in perspective.'),('/markets','04_markets.png','Discover the research universe.'),('/watchlist','05_watchlist.png','Your market shortlist.'),('/portfolio','06_portfolio.png','Your virtual portfolio.'),('/orders','07_orders.png','Every instruction. Accounted for.'),('/quant','08_hmm_research.png','Gaussian HMM research'),('/strategy','09_markowitz_strategy.png','Markowitz research comparison')]:
            b.goto(path);b.text(text);ready(b)
            if path in ('/quant','/strategy'):b.text('2-state Gaussian HMM');b.text('3-state Gaussian HMM')
            if path=='/strategy':b.wait("document.querySelectorAll('.q-allocation meter').length>0")
            if path in ('/','/watchlist','/markets'):b.wait("[...document.querySelectorAll('.mq-table-price')].some(x=>x.textContent.includes('₹'))")
            capture(b,name)
        b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA')
        ready(b)
        b.click("document.querySelector('#order-ack')");b.wait(b.button('Review BUY')+'.disabled===false');b.click(b.button('Review BUY'))
        b.text('Confirm BUY 5 RELIANCE');capture(b,'10_buy_confirmation.png');b.click(b.button('Cancel'))
        b.wait("!document.querySelector('dialog[open]')")
        theme(b,False);capture(b,'11_reliance_light.png')
        b.goto('/');b.text('Your market, in perspective.');ready(b);capture(b,'12_overview_light.png')
        b.goto('/stocks/RELIANCE');b.text('UPSTOX — AUTHORIZED MARKET DATA');ready(b);theme(b)
        widths=[]
        for width in [360,390,768,1024,1280,1440,1920]:
            b.viewport(width,900 if width>=768 else 844);time.sleep(.25)
            data=json.loads(b.js("JSON.stringify({viewport:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth})"))
            widths.append(data);capture(b,f'width_{width}_stock.png')
        (out/'layout.json').write_text(json.dumps(widths,indent=2)+'\n')
        b.viewport(390,844);capture(b,'13_mobile_reliance.png')
        b.click("document.querySelector('.mq-trade-dock .q-primary')");b.text('Virtual trading ticket');capture(b,'14_mobile_order_ticket.png')
        b.click("document.querySelector('#order-ack')")
        b.wait(b.button('Review BUY')+'.disabled===false');b.click(b.button('Review BUY'))
        b.text('Confirm BUY 5 RELIANCE');capture(b,'17_mobile_confirmation.png');b.click(b.button('Cancel'))
        b.wait("!document.querySelector('dialog[open]')")
        b.wait("document.activeElement===document.querySelector('.mq-trade-dock .q-primary')")
        b.click("document.querySelector('.mq-trade-dock .mq-sell-button')");b.text('Virtual trading ticket');capture(b,'15_mobile_sell_ticket.png')
        b.click("document.querySelector('button[aria-label=\"Close trading ticket\"]')")
        b.wait("!document.querySelector('dialog[open]')")
        b.click("document.querySelector('button[aria-label=\"More navigation\"]')");b.text('Your workspace');capture(b,'16_mobile_navigation.png')
        (out/'layout.json').write_text(json.dumps(widths,indent=2)+'\n')
        errors=[e['params'].get('text') for e in b.events if e.get('method')=='log.entryAdded' and e['params'].get('level')=='error']
        (out/'console_errors.json').write_text(json.dumps(errors,indent=2)+'\n')
        print(json.dumps({'screenshots':len(list(out.glob('*.png'))),'widths':widths,'console_errors':errors},indent=2))

if __name__=='__main__':main()
