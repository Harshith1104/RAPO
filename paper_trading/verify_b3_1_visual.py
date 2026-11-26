"""Real Firefox visual review, against an explicitly isolated backend on8010."""
import base64,json,sys,time
from pathlib import Path
from .b2_browser import Browser
from .verify_b2_5_visual import theme

def snapshot(b,name):
    if not b.js("!!document.querySelector('dialog[open]')"):b.js("window.scrollTo({top:0,behavior:'instant'})")
    b.js('document.fonts.ready');time.sleep(.35)
    (b.out/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))

def setup(b):
    b.goto('/settings');b.text('Know your environment.')
    b.wait("!!document.querySelector('.q-funding') || document.querySelector('.mq-top-equity strong')?.textContent.includes('₹')")
    b.js('document.fonts.ready');time.sleep(.35)
    b.js("document.querySelector('#settings-mode').focus()")
    b.press(['\ue011','\ue015','\ue004'])
    b.wait("document.querySelector('#settings-mode').value==='AUTHORIZED_LIVE'")
    theme(b)
    stock(b,'RELIANCE')
    if b.js("!!("+b.button('Initialize virtual account')+")"):
        b.click(b.button('Initialize virtual account'));b.text('Upstox-quote virtual account initialized.')
    b.wait("!document.querySelector('.q-funding')")

def stock(b,symbol):
    b.goto('/stocks/'+symbol);b.text('UPSTOX — NSE MARKET DATA')
    b.wait("!!document.querySelector('.q-price')?.dataset.quoteId")
    b.wait("!!document.querySelector('.trading-chart canvas')")
    time.sleep(.3)

def main():
    run=sys.argv[1];out=Path('outputs/b3_1/v1')/run;out.mkdir(parents=True,exist_ok=False)
    with Browser(out) as b:
        setup(b)
        for symbol in ['RELIANCE','ADANIPORTS','HDFCBANK','ICICIBANK','INFY','TCS','WIPRO']:
            stock(b,symbol);snapshot(b,symbol.lower()+'.png')
        b.goto('/markets');b.text('NSE equity workspace');b.wait("document.querySelectorAll('.mq-market-table tbody tr').length===40")
        b.wait("[...document.querySelectorAll('.mq-table-price')].every(x=>x.textContent.includes('₹'))")
        snapshot(b,'markets.png')
        stock(b,'RELIANCE');b.click(b.button('1M'));b.text('HISTORICAL RESEARCH DATA');snapshot(b,'historical_chart.png')
        b.click(b.button('1D'));b.wait("!!document.querySelector('.trading-chart canvas')");snapshot(b,'session_chart.png')
        b.click("document.querySelector('#order-ack')");b.wait(b.button('Review BUY')+'.disabled===false');b.click(b.button('Review BUY'))
        b.text('Confirm BUY 5 RELIANCE');snapshot(b,'confirmation.png');b.click(b.button('Cancel'));b.wait("!document.querySelector('dialog[open]')")
        theme(b,False);snapshot(b,'light_stock.png');theme(b)
        for path,text,name in [('/portfolio','Your holdings','portfolio.png'),('/quant','3-state Gaussian HMM','hmm.png'),('/strategy','Markowitz research comparison','markowitz.png')]:
            b.goto(path);b.text(text);time.sleep(.4);snapshot(b,name)
        stock(b,'ADANIPORTS');widths=[]
        for w in [360,390,768,1024,1280,1440,1920]:
            b.viewport(w,844 if w<768 else 1000);time.sleep(.3)
            data=json.loads(b.js("JSON.stringify({width:innerWidth,document:document.documentElement.scrollWidth})"));assert data['document']<=data['width'];widths.append(data);snapshot(b,f'width_{w}.png')
        b.viewport(390,844);snapshot(b,'mobile_stock.png')
        b.click("document.querySelector('.mq-trade-dock .q-primary')");b.text('Virtual trading ticket');snapshot(b,'mobile_ticket.png')
        b.press(['\ue00c']);b.wait("!document.querySelector('dialog[open]')")
        assert b.js("document.activeElement===document.querySelector('.mq-trade-dock .q-primary')")
        errors=[e['params'] for e in b.events if e.get('method')=='log.entryAdded' and e['params'].get('level')=='error']
        (out/'visual.json').write_text(json.dumps(dict(widths=widths,console_errors=errors,images=len(list(out.glob('*.png')))),indent=2)+'\n')
        print(json.dumps(dict(images=len(list(out.glob('*.png'))),widths=widths,console_error_count=len(errors))))

if __name__=='__main__':main()
