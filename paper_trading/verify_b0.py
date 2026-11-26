"""Reproducible final B0 verification; separate test DB, no research writes.

Run from the project root with the existing backend (8000) and Vite (5173).
Each invocation requires a NEW artifact directory supplied as its sole argument.
"""
from datetime import datetime,timezone
import hashlib,json,os,socket,sqlite3,subprocess,sys,time
from pathlib import Path
import httpx
from .research_adapter import ROOT
from .engine import fee

def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False)

def preservation():
    baseline=ROOT/'outputs/b0/v1/protected_before.json'
    files=json.loads(baseline.read_text())['files']
    bad=[p for p,h in files.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    return dict(protected=len(files),unchanged=len(files)-len(bad),changed=bad,baseline_sha256=hashlib.sha256(baseline.read_bytes()).hexdigest())

def acceptance(out):
    # Port 8001 is exclusively owned by this runner; never restart the user's server.
    with socket.socket() as s:s.bind(('127.0.0.1',8001))
    testdir=ROOT/'paper_trading/runtime'/('acceptance-'+out.name)
    testdir.mkdir(parents=True,exist_ok=False)
    db=testdir/'account.sqlite3'
    head={'X-B0-Local':'1'}
    records=[]
    def note(name,**values):records.append(dict(check=name,status='PASS',**values));print(name,'PASS',flush=True)
    process=None
    log=(out/'acceptance_server.log').open('x')
    def start():
        code=f"from paper_trading.api import create_app; import uvicorn; uvicorn.run(create_app({str(db)!r}),host='127.0.0.1',port=8001,proxy_headers=False)"
        p=subprocess.Popen([sys.executable,'-c',code],cwd=ROOT,stdout=log,stderr=log)
        for _ in range(200):
            if p.poll() is not None:raise RuntimeError('acceptance server exited')
            try:
                if httpx.get('http://127.0.0.1:8001/api/v1/health',timeout=1).status_code==200:return p
            except httpx.HTTPError:pass
            time.sleep(.1)
        p.terminate();p.wait(timeout=10);raise TimeoutError('acceptance server not ready')
    def stop(p):p.terminate();p.wait(timeout=15)
    def post(c,path,data):
        r=c.post(path,json=data,headers=head);r.raise_for_status();return r.json()
    try:
        process=start()
        with httpx.Client(base_url='http://127.0.0.1:8001/api/v1',timeout=20) as c:
            health=c.get('/health');assert health.json()['broker'] is False;note('backend_health',port=8001)
            # Verify the already-running frontend and its actual same-origin proxy.
            front=httpx.get('http://127.0.0.1:5173/',timeout=10);front.raise_for_status();assert '/src/main.tsx' in front.text
            proxied=httpx.get('http://127.0.0.1:5173/api/v1/instruments',timeout=20);proxied.raise_for_status();assert len(proxied.json())==40
            module=httpx.get('http://127.0.0.1:5173/src/main.tsx',timeout=10);module.raise_for_status()
            assert 'SYNTHETIC DEMO' in module.text and 'NO LIVE FEED' in module.text
            note('frontend_http_and_api_proxy',frontend_port=5173,instruments=40,browser_interactive_verified=False)
            for origin in ('http://127.0.0.1:5173','http://localhost:5173'):
                r=c.options('/account',headers={'Origin':origin,'Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type,x-b0-local'})
                assert r.status_code==200 and r.headers['access-control-allow-origin']==origin
            r=c.options('/account',headers={'Origin':'https://evil.invalid','Access-Control-Request-Method':'POST'})
            assert r.status_code==400 and 'access-control-allow-origin' not in r.headers
            assert c.post('/account',json={},headers={**head,'Origin':'https://evil.invalid'}).status_code==403
            note('cors_allowlisted_origins_only')
            initial=100_000_000
            a=post(c,'/account',dict(initial_paise=initial,fee_bps=10));assert a['cash_paise']==initial
            q=post(c,'/quotes/RELIANCE',{});assert q['source_type']=='DEMO_SYNTHETIC' and q['eligible_for_demo']
            payload=dict(idempotency_key='b0-acceptance-buy-0001',epoch=1,symbol='RELIANCE',side='BUY',quantity=10,quote_id=q['id'],acknowledge_synthetic=True)
            buy=post(c,'/orders',payload);assert buy['status']=='FILLED'
            a=c.get('/account').json();assert a['cash_paise']==initial-10*q['price_paise']-fee(10*q['price_paise'],10)
            assert a['positions'][0]['quantity']==10
            assert post(c,'/orders',payload)==buy and len(c.get('/orders').json())==1
            note('buy_fees_and_idempotency',quote_paise=q['price_paise'],fee_paise=buy['fee_paise'],cash_after_buy=a['cash_paise'])
            q2=post(c,'/quotes/RELIANCE',{})
            sell=post(c,'/orders',dict(payload,idempotency_key='b0-acceptance-sell-0001',side='SELL',quantity=4,quote_id=q2['id']))
            assert sell['status']=='FILLED'
            a=c.get('/account').json()
            assert a['cash_paise']==initial-10*q['price_paise']-buy['fee_paise']+4*q2['price_paise']-sell['fee_paise']
            assert a['positions'][0]['quantity']==6 and a['positions'][0]['cost_paise']==6*q['price_paise']
            assert sell['gross_realized_paise']==4*(q2['price_paise']-q['price_paise'])
            assert a['realized_net_fees_paise']==sell['gross_realized_paise']-buy['fee_paise']-sell['fee_paise']
            assert a['total_pnl_paise']==a['realized_net_fees_paise']+a['unrealized_paise']
            note('partial_sell_and_demo_pnl',account=a,sell=sell)
            ledger=c.get('/ledger').json();orders_before=len(ledger['orders'])
            preview=c.get('/allocations/preview');preview.raise_for_status()
            p=preview.json();assert p['data']['method']=='minimum_variance' and p['data']['order_conversion_enabled'] is False
            assert len(c.get('/orders').json())==orders_before
            for path in ('/research/forecasts?symbol=RELIANCE','/research/covariance','/history/RELIANCE?limit=16'):
                r=c.get(path);r.raise_for_status();assert r.json()['provenance']
            note('hash_bound_research_and_nonexecuting_preview',version=p['version'])
            stop(process);process=None;process=start()
            fresh=c.get('/account').json()
            for field in ('epoch','cash_paise','reserved_paise','initial_paise','fee_bps'):
                assert fresh[field]==a[field]
            assert [(x['symbol'],x['quantity'],x['cost_paise']) for x in fresh['positions']]==[(x['symbol'],x['quantity'],x['cost_paise']) for x in a['positions']]
            assert c.get('/ledger').json()==ledger
            note('actual_backend_process_restart_persistence')
            q3=post(c,'/quotes/RELIANCE',{})
            reject=post(c,'/orders',dict(payload,idempotency_key='b0-overspend-0001',quantity=1_000_000,quote_id=q3['id']))
            assert reject['reason']=='INSUFFICIENT_CASH_INCLUDING_FEES'
            print('Waiting 31 seconds to test actual quote expiry',flush=True);time.sleep(31)
            stale=post(c,'/orders',dict(payload,idempotency_key='b0-stale-quote-0001',quantity=1,quote_id=q3['id']))
            assert stale['reason']=='INELIGIBLE_OR_STALE_QUOTE'
            assert c.get('/account').json()['cash_paise']==a['cash_paise']
            note('insufficient_funds_and_real_time_stale_rejections')
            with sqlite3.connect(db) as sql:
                assert not sql.execute('SELECT transaction_id FROM journal GROUP BY transaction_id HAVING sum(amount_paise)<>0').fetchall()
                assert sql.execute("SELECT sum(amount_paise) FROM journal WHERE bucket='CASH' AND epoch=1").fetchone()[0]==a['cash_paise']
                assert sql.execute("SELECT sum(amount_paise) FROM journal WHERE bucket='INVENTORY' AND epoch=1").fetchone()[0]==a['positions'][0]['cost_paise']
                assert sql.execute('SELECT reserved_paise FROM account').fetchone()[0]==0
            note('integer_ledger_and_reservation_invariants')
        save(out/'acceptance.json',dict(status='PASS',test_database=str(db.relative_to(ROOT)),checks=records))
    finally:
        if process is not None and process.poll() is None:stop(process)
        log.close()

def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
    before=preservation();save(out/'preservation_before.json',before)
    assert not before['changed']
    acceptance(out)
    commands=[('python_tests',[sys.executable,'-m','pytest','-q'],ROOT),
              ('cpp_build',['cmake','--build','hft_engine/build-release','-j2'],ROOT),
              ('cpp_tests',['ctest','--test-dir','hft_engine/build-release','--output-on-failure'],ROOT),
              ('frontend_build',['npm','run','build'],ROOT/'paper_trading/frontend'),
              ('python_dependencies',[sys.executable,'-m','pip','check'],ROOT),
              ('cpp_boundary',[sys.executable,'-m','paper_trading.engine_boundary'],ROOT)]
    results=[]
    for name,cmd,cwd in commands:
        start=datetime.now(timezone.utc).isoformat()
        r=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True,timeout=300)
        with (out/(name+'.log')).open('x') as f:f.write(r.stdout+r.stderr)
        results.append(dict(name=name,command=cmd,exit_code=r.returncode,started=start,finished=datetime.now(timezone.utc).isoformat()))
        print(name,r.returncode,(r.stdout+r.stderr)[-300:],flush=True)
        save(out/(name+'.json'),results[-1])
        assert r.returncode==0,name
    after=preservation();assert not after['changed']
    save(out/'verification_receipt.json',dict(schema_version='b0-verification-v1',status='PASS_LOCAL_DEMO_ONLY',commands=results,preservation=after,browser_interactive_verified=False))

if __name__=='__main__':main()
