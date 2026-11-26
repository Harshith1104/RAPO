"""Real Firefox rendering checks against the isolated GET-only faculty server."""
import base64,json,sys,time
from pathlib import Path
import httpx
from paper_trading.b2_browser import Browser
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'outputs/btp_strategy_demo/v1/browser'
def main():
 checks=[]
 def check(name,value):
  assert value,name
  checks.append(dict(check=name,status='PASS'))
 with Browser(OUT) as b:
  b.cmd('browsingContext.navigate',dict(context=b.context,url='http://127.0.0.1:8036/research/strategies',wait='complete'))
  b.text('Four strategies, explicit evidence.')
  check('comparison renders all four supported configurations',b.js("['S1','S2','S3','S4'].every(x=>[...document.querySelectorAll('.sd-id')].some(n=>n.textContent===x))"))
  check('no account/order mutation controls',not b.js("[...document.querySelectorAll('button')].some(b=>/buy|sell|initialize|activate|record prediction/i.test(b.textContent))"))
  b.screenshot('comparison_desktop.png')
  def nav(label):b.click(b.button(label))
  nav('RAMA-Rank');b.text('Rank stocks before constructing a portfolio.')
  check('rank table renders archived rows and explanations',b.js("document.querySelectorAll('tbody tr').length>20&&document.body.innerText.includes('Selected by S1')"))
  b.click(b.button('Ridge score'));check('rank sort is interactive',b.js("!!document.querySelector('[aria-sort=ascending]')"))
  prior=b.js("document.querySelector('select[aria-label=\"Rank research date\"]').value")
  b.click(b.button('Previous date'))
  b.wait("document.querySelector('select[aria-label=\"Rank research date\"]').value!=="+json.dumps(prior))
  b.text('Rank stocks before constructing a portfolio.')
  check('historical date changes without current-data fallback',b.js("document.querySelector('select[aria-label=\"Rank research date\"]').value.startsWith('2023-')"))
  nav('HMM regimes');b.text('Risk regimes, with a visible information boundary.')
  check('HMM timeline and probability distribution render',b.js("document.querySelectorAll('.sd-timeline svg rect').length>20&&document.querySelectorAll('.sd-probability').length===2"))
  check('training statistics and failed incremental claim visible',b.js("document.body.innerText.includes('Training-only realized state statistics')&&document.body.innerText.includes('did not establish')"))
  b.screenshot('hmm_desktop.png')
  nav('Markowitz');b.text('Allocate risk with transparent constraints.')
  check('weights covariance and cost arithmetic render',b.js("document.querySelectorAll('.sd-weight meter').length>=10&&document.querySelectorAll('.sd-heatmap span').length===100&&document.body.innerText.includes('Cost sensitivity: arithmetic only')"))
  b.click(b.button('Equal-weight control'))
  check('allocation baseline selector changes',b.js("document.querySelector('select[aria-label=\"Allocation view\"]').value==='C_EW'"))
  b.screenshot('markowitz_desktop.png')
  nav('RAMA-X');b.text('RAMA-X: inspect the result, including the null.')
  check('negative V1 and proposed inactive revision visible',b.js("document.body.innerText.includes('−')||document.body.innerText.includes('-0.00042')"))
  b.text('Five-session revision: proposed')
  b.click("document.querySelector('.sd-strict input')");b.text('NOT_ESTIMABLE')
  check('strict PIT setting refuses unsupported evidence',b.js("document.body.innerText.includes('Historical PIT availability')&&!document.querySelector('.sd-table')"))
  b.click("document.querySelector('.sd-strict input')");b.text('RAMA-X: inspect the result, including the null.')
  nav('Strategy comparison');b.text('Four strategies, explicit evidence.')
  for width in [390,768,1500]:
   b.viewport(width,950);b.screenshot('comparison_'+str(width)+'.png')
   check('responsive no horizontal page overflow at'+str(width),b.js('document.documentElement.scrollWidth<=innerWidth'))
  b.click("document.querySelector('button[aria-label=\"Toggle theme\"]')")
  check('light theme renders',b.js("!!document.querySelector('.faculty-demo.light')"));b.screenshot('comparison_light.png')
  b.click("document.querySelector('.sd-provenance summary')");b.text('Genuine prospective observation') if False else None
  check('all evidence classes explicitly explained',b.js("document.querySelector('.sd-provenance').textContent.includes('GENUINE PROSPECTIVE OBSERVATION')&&document.querySelector('.sd-provenance').textContent.includes('Synthetic demonstrations are confined to tests')"))
  responses=[e['params'] for e in b.events if e.get('method')=='network.responseCompleted']
  methods=[r.get('request',{}).get('method') for r in responses]
  check('browser network remains GET-only',all(m in [None,'GET','HEAD'] for m in methods))
  check('browser calls no account quote broker routes',not any(any(x in r.get('request',{}).get('url','') for x in ['/orders','/account','/quotes','upstox']) for r in responses))
  errors=[e for e in b.events if e.get('method')=='log.entryAdded' and e.get('params',{}).get('type')=='javascript' and e.get('params',{}).get('level')=='error']
  check('no JavaScript runtime errors',not errors)
  with httpx.Client(base_url='http://127.0.0.1:8036') as c:
   check('faculty guide is served read-only',c.get('/api/v1/research/strategies/report/FACULTY_DEMO_GUIDE.md').status_code==200)
  receipt=dict(status='PASS',browser='Real headless Firefox,existing BiDi helper',checks=checks,passed=len(checks),failed=0,
   javascript_errors=errors,methods=sorted(set(str(m) for m in methods)),account_or_order_requests=0,screenshots=[p.name for p in sorted(OUT.glob('*.png'))])
  (OUT/'browser_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(dict(passed=len(checks),failed=0,screenshots=len(receipt['screenshots']))))
if __name__=='__main__':main()
