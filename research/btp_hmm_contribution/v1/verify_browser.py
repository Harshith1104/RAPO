"""Render the additive contribution without modifying the sealed five-view app."""
import json,base64
from pathlib import Path
from paper_trading.b2_browser import Browser
from research.btp_hmm_contribution.v1.analyze import OUT
def main():
 checks=[]
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,status='PASS'))
 with Browser(OUT/'browser') as b:
  def shot(name):
   b.js("document.querySelector('.hmm-contribution')?.scrollIntoView({block:'start'})")
   (OUT/'browser'/name).write_bytes(base64.b64decode(b.cmd('browsingContext.captureScreenshot',dict(context=b.context,origin='viewport'))['data']))
  b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8037/research/hmm-contribution',wait='complete'))
  b.text('Four strategies, explicit evidence.');b.text('33-date HMM Contribution')
  check('existing comparison and new contribution render',b.js("!!document.querySelector('.hmm-contribution')&&document.querySelectorAll('.sd-id').length===4"))
  b.text('Weights changed;independent benefit not established.')
  check('source scope and qualification caveat visible',b.js("document.querySelector('.hmm-contribution').textContent.includes('0 fully qualified historical PIT pairs')&&document.querySelector('.hmm-contribution').textContent.includes('HISTORICAL EXPLORATORY')"))
  b.click("document.querySelector('.hmm-contribution summary')")
  check('full contribution table has all33 rows',b.js("document.querySelectorAll('.hmm-contribution tbody tr').length===33"))
  b.js("document.querySelector('.hmm-contribution img').scrollIntoView()")
  b.wait("[...document.querySelectorAll('.hmm-contribution img')].every(x=>x.complete&&x.naturalWidth>0)")
  check('sealed standalone charts render',b.js("document.querySelectorAll('.hmm-contribution img').length===2"));shot('comparison_contribution.png')
  def nav(name):b.click(b.button(name))
  nav('HMM regimes');b.text('Risk regimes, with a visible information boundary.');b.text('33-date HMM Contribution')
  check('HMM view preserves probabilities plus contribution',b.js("document.querySelectorAll('.sd-probability').length===2&&!!document.querySelector('.hmm-contribution')"))
  for name,title in [('RAMA-Rank','Rank stocks before constructing a portfolio.'),('RAMA-X','RAMA-X: inspect the result, including the null.'),('Markowitz','Allocate risk with transparent constraints.')]:
   nav(name);b.text(title);b.wait("!document.querySelector('.hmm-contribution')")
   check('sealed '+name+' view remains functional',True)
  nav('HMM regimes');b.text('33-date HMM Contribution');b.click(b.button('Previous date'));b.text('33-date HMM Contribution')
  check('date selection preserves global33-date section',b.js("document.querySelector('select[aria-label=\"Rank research date\"]').value==='2023-10-03'"))
  b.click("document.querySelector('.sd-strict input')");b.text('NOT_ESTIMABLE');b.wait("!document.querySelector('.hmm-contribution')")
  check('strict qualification hides exploratory contribution',b.js("document.body.innerText.includes('Historical PIT availability')"))
  b.click("document.querySelector('.sd-strict input')");b.text('33-date HMM Contribution')
  for width in [390,1500]:
   b.viewport(width,950);shot('hmm_contribution_'+str(width)+'.png');check('no horizontal overflow '+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
  responses=[e['params'] for e in b.events if e.get('method')=='network.responseCompleted']
  check('only read requests',all(r.get('request',{}).get('method') in ['GET','HEAD',None] for r in responses))
  check('no account broker or order requests',not any(any(x in r.get('request',{}).get('url','') for x in ['/orders','/account','upstox','/quotes']) for r in responses))
  errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
  check('no JavaScript runtime errors',not errors)
  (OUT/'browser/browser_receipt.json').write_text(json.dumps(dict(passed=len(checks),failed=0,checks=checks,javascript_errors=errors,
    source='Real headless Firefox;existing BiDi helper;GET-only read server',original_five_views_preserved=True),indent=2)+'\n')
  print(json.dumps(dict(passed=len(checks),failed=0)))
if __name__=='__main__':main()
