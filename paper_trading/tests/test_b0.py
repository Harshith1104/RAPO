"""B0 account and API adversarial tests. Never alter the original archives."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from pathlib import Path
import hashlib,json,sqlite3
import pytest
from fastapi.testclient import TestClient
from paper_trading.api import create_app
from paper_trading.engine import Engine,DomainError,fee
from paper_trading.schemas import CreateAccount,SubmitOrder,ResetAccount
from paper_trading.research_adapter import ResearchAdapter,ROOT
from paper_trading.engine_boundary import synthetic_engine_check

HEAD={'X-B0-Local':'1'}

@pytest.fixture(scope='session')
def adapter():return ResearchAdapter()

@pytest.fixture
def setup(tmp_path,adapter):
    current=[datetime(2026,10,22,10,0,tzinfo=timezone.utc)]
    app=create_app(tmp_path/'account.db',adapter,clock=lambda:current[0])
    with TestClient(app) as client:yield client,app.state.engine,current

def initialize(client,cash=100_000_000,bps=10):
    r=client.post('/api/v1/account',json={'initial_paise':cash,'fee_bps':bps},headers=HEAD)
    assert r.status_code==201,r.text
    return r.json()

def quote(client,symbol='RELIANCE'):
    r=client.post('/api/v1/quotes/'+symbol,json={},headers=HEAD);assert r.status_code==200,r.text
    return r.json()

def instruction(q,key='test-order-0001',**kwargs):
    return dict(idempotency_key=key,epoch=1,symbol=q['symbol'],side='BUY',quantity=10,quote_id=q['id'],acknowledge_synthetic=True,**kwargs)

def send(client,payload):return client.post('/api/v1/orders',json=payload,headers=HEAD)

def assert_balanced(engine):
    with engine.connection() as db:
        assert not list(db.execute('SELECT transaction_id FROM journal GROUP BY transaction_id HAVING sum(amount_paise)<>0'))
        a=engine.account_row(db)
        sums={r[0]:r[1] for r in db.execute('SELECT bucket,sum(amount_paise) FROM journal WHERE epoch=? GROUP BY bucket',(a['epoch'],))}
        assert sums['CASH']==a['cash_paise']
        cost=db.execute('SELECT coalesce(sum(cost_paise),0) FROM positions').fetchone()[0]
        assert sums.get('INVENTORY',0)==cost
        assert a['cash_paise']>=a['reserved_paise']==0

def test_complete_buy_partial_sell_restart(setup,tmp_path,adapter):
    c,e,_=setup;initial=initialize(c);q=quote(c);p=instruction(q)
    buy=send(c,p).json();assert buy['status']=='FILLED'
    a=c.get('/api/v1/account').json();assert a['cash_paise']==initial['initial_paise']-10*q['price_paise']-fee(10*q['price_paise'],10)
    assert a['positions'][0]['quantity']==10
    q2=quote(c);p=instruction(q2,'test-sell-0001');p.update(side='SELL',quantity=4)
    sell=send(c,p).json();assert sell['status']=='FILLED'
    a=c.get('/api/v1/account').json();assert a['positions'][0]['quantity']==6
    expected=initial['initial_paise']-10*q['price_paise']-buy['fee_paise']+4*q2['price_paise']-sell['fee_paise']
    assert a['cash_paise']==expected
    assert a['total_pnl_paise']==a['realized_net_fees_paise']+a['unrealized_paise']
    assert_balanced(e)
    restarted=create_app(tmp_path/'account.db',adapter,clock=e.clock)
    with TestClient(restarted) as fresh:assert fresh.get('/api/v1/account').json()==a
    assert len(e.activity()['orders'])==2

def test_virtual_account_singleton_and_no_public_id(setup):
    c,_,_=setup;assert c.get('/api/v1/account').json()['initialized'] is False
    initialize(c)
    assert c.post('/api/v1/account',json={},headers=HEAD).status_code==409
    assert c.get('/api/v1/accounts/2').status_code==404

@pytest.mark.parametrize('field,value',[('quantity',0),('quantity',-1),('quantity',1.5),('quantity',True),('quantity',1000001),('side','SHORT'),('symbol','../RELIANCE'),('quote_id','../file'),('epoch',0),('price_paise',100),('account_id',2),('acknowledge_synthetic',False)])
def test_closed_order_schemas(setup,field,value):
    c,_,_=setup;initialize(c);p=instruction(quote(c));p[field]=value
    r=send(c,p);assert r.status_code==422,r.text
    assert r.json()['error']['code']=='INVALID_REQUEST'
    assert not c.get('/api/v1/orders').json()

@pytest.mark.parametrize('field,value',[('initial_paise',True),('initial_paise',0),('initial_paise',1.5),('initial_paise',100000000001),('fee_bps',-1),('fee_bps',1001)])
def test_account_schemas(setup,field,value):
    c,_,_=setup;r=c.post('/api/v1/account',json={field:value},headers=HEAD);assert r.status_code==422

def test_fee_exact_price_cash_is_rejected(setup):
    c,e,_=setup;q=quote(c);initialize(c,q['price_paise'],10);p=instruction(q);p['quantity']=1
    before=c.get('/api/v1/account').json();o=send(c,p).json()
    assert o['status']=='REJECTED' and o['reason']=='INSUFFICIENT_CASH_INCLUDING_FEES'
    assert c.get('/api/v1/account').json()==before;assert_balanced(e)

def test_fee_rounding_zero_and_small_notional():
    assert fee(1,1)==1 and fee(10000,1)==1 and fee(10001,1)==2 and fee(10001,0)==0

def test_duplicate_and_conflicting_order(setup):
    c,e,t=setup;initialize(c);q=quote(c);p=instruction(q);first=send(c,p).json();before=c.get('/api/v1/account').json()
    t[0]+=timedelta(seconds=31)  # exact retry remains idempotent after expiry
    assert send(c,p).json()==first
    assert e.account()['cash_paise']==before['cash_paise'];p['quantity']=11
    assert send(c,p).status_code==409;assert len(e.activity()['orders'])==1

@pytest.mark.parametrize('offset',[-1,31])
def test_stale_and_future_quotes(setup,offset):
    c,e,t=setup;initialize(c);q=quote(c);t[0]+=timedelta(seconds=offset)
    assert send(c,instruction(q)).json()['status']=='REJECTED';assert_balanced(e)

def test_wrong_identity_and_source_type(setup):
    c,e,_=setup;initialize(c);q=quote(c)
    p=instruction(q);p['symbol']='TCS'
    assert send(c,p).json()['status']=='REJECTED'
    for i,(column,value) in enumerate([('source_type','HISTORICAL_EXPLORATORY'),('isin','INE000000000'),('series','BE'),('quality','UNVERIFIED')]):
        q=quote(c)
        with e.connection(True) as db:db.execute(f'UPDATE quotes SET {column}=? WHERE id=?',(value,q['id']))
        assert send(c,instruction(q,f'tamper-test-{i:03d}')).json()['status']=='REJECTED'
    assert_balanced(e)

def test_received_timestamp_freshness(setup):
    c,e,t=setup;initialize(c);q=quote(c)
    with e.connection(True) as db:db.execute('UPDATE quotes SET receive_timestamp=? WHERE id=?',((t[0]-timedelta(seconds=60)).isoformat(),q['id']))
    assert send(c,instruction(q)).json()['status']=='REJECTED'

def test_no_naked_shorts_and_oversell(setup):
    c,e,_=setup;initialize(c);q=quote(c);p=instruction(q);p['side']='SELL'
    assert send(c,p).json()['reason']=='INSUFFICIENT_HOLDINGS'
    p=instruction(q,'buy-before-sell');p['quantity']=3;send(c,p)
    p=instruction(q,'oversell-00001');p.update(side='SELL',quantity=4)
    assert send(c,p).json()['reason']=='INSUFFICIENT_HOLDINGS'
    p=instruction(q,'sell-all-00001');p.update(side='SELL',quantity=3)
    assert send(c,p).json()['status']=='FILLED';assert not e.account()['positions'];assert_balanced(e)

def test_concurrent_overspending_and_duplicate(setup):
    c,e,_=setup;q=quote(c);initialize(c,q['price_paise']+fee(q['price_paise'],10))
    requests=[]
    for key in ('concurrent-buy-1','concurrent-buy-2'):
        p=instruction(q,key);p['quantity']=1;requests.append(SubmitOrder(**p))
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(e.submit,requests))
    assert sorted(r['status'] for r in results)==['FILLED','REJECTED'];assert_balanced(e)
    with ThreadPoolExecutor(4) as pool:results=list(pool.map(e.submit,[requests[0]]*4))
    assert len({r['id'] for r in results})==1 and len(e.activity()['orders'])==2

def test_failure_rolls_back_every_state_mutation(setup,monkeypatch):
    c,e,_=setup;initialize(c);q=quote(c);before=e.account()
    def fail(*args,**kwargs):raise RuntimeError('injected persistence failure')
    monkeypatch.setattr(e,'post',fail)
    with pytest.raises(RuntimeError):e.submit(SubmitOrder(**instruction(q)))
    assert e.account()==before;assert not e.activity()['orders'];assert not e.activity()['order_events'];assert_balanced(e)

def test_reset_retains_audit_and_rejects_previous_epoch(setup):
    c,e,_=setup;initialize(c);q=quote(c);send(c,instruction(q))
    r=c.post('/api/v1/account/reset',json={'epoch':1,'confirmation':'RESET_SYNTHETIC_ACCOUNT'},headers=HEAD)
    assert r.json()['epoch']==2 and r.json()['cash_paise']==100_000_000
    assert not r.json()['positions'] and len(e.activity()['orders'])==1 and len(e.activity()['resets'])==1
    assert send(c,instruction(q,'stale-epoch-001')).status_code==409
    assert c.post('/api/v1/account/reset',json={'epoch':1,'confirmation':'RESET_SYNTHETIC_ACCOUNT'},headers=HEAD).status_code==409
    assert_balanced(e)

def test_unavailable_marks_do_not_invent_pnl(setup):
    c,e,t=setup;initialize(c);q=quote(c);send(c,instruction(q));t[0]+=timedelta(seconds=31)
    a=e.account();assert a['valuation_paise'] is None and a['unrealized_paise'] is None and a['total_pnl_paise'] is None
    assert a['cash_paise']>0

def test_quote_determinism_and_restart_sequence(setup,tmp_path,adapter):
    c,e,_=setup;q=quote(c);q2=quote(c);assert q2['price_paise']-q['price_paise']==5
    restarted=Engine(tmp_path/'account.db',adapter.instruments,clock=e.clock)
    assert restarted.issue_quote('RELIANCE')['sequence']==3
    assert q['source_type']=='DEMO_SYNTHETIC' and q['receive_timestamp']==q['market_timestamp']

def test_origin_host_and_write_guard(setup):
    c,_,_=setup
    assert c.post('/api/v1/account',json={}).status_code==403
    assert c.post('/api/v1/account',json={},headers={**HEAD,'Origin':'https://evil.test'}).status_code==403
    assert c.get('/api/v1/account',headers={'Host':'evil.test'}).status_code==400
    r=c.options('/api/v1/account',headers={'Origin':'https://evil.test','Access-Control-Request-Method':'POST'})
    assert 'access-control-allow-origin' not in r.headers

def test_research_route_schemas_and_read_only_modes(setup):
    c,_,_=setup
    assert len(c.get('/api/v1/instruments').json())==40
    h=c.get('/api/v1/history/RELIANCE?limit=16').json()
    assert len(h['data']['records'])==16 and h['data']['source_type']=='HISTORICAL_EXPLORATORY'
    assert h['provenance'] and h['data']['received_at'] is None
    f=c.get('/api/v1/research/forecasts?symbol=RELIANCE').json()
    assert len(f['data'])==3 and all('target' not in row for row in f['data'])
    assert len(c.get('/api/v1/research/covariance').json()['data'])==4
    s=c.get('/api/v1/sources').json()['data'];assert not s['executable_prices'] and not s['certified_performance']
    assert c.get('/api/v1/research/regimes').json()['data']['HMM_promoted'] is False
    assert c.get('/api/v1/history/NOTASTOCK').status_code==404
    assert c.get('/api/v1/research/forecasts?symbol=../secret').status_code==404
    assert c.get('/api/v1/history/RELIANCE?limit=999999').status_code==422
    assert c.post('/api/v1/research/forecasts',json={},headers=HEAD).status_code==405
    assert not c.get('/api/v1/orders').json()

@pytest.mark.parametrize('method',['minimum_variance','equal_weight','regularized_mvo'])
def test_preview_safety_and_no_order_conversion(setup,method):
    c,_,_=setup;r=c.get('/api/v1/allocations/preview?method='+method);assert r.status_code==200,r.text
    a=r.json()['data'];assert abs(sum(w['weight'] for w in a['weights'])-1)<1e-7
    assert a['experimental']==(method=='regularized_mvo')
    assert not a['order_conversion_enabled'] and not a['refitted']
    assert a['diagnostics']['constraint_violation']<=1e-7 and 'HIGH' in a['sensitivity']
    assert c.get('/api/v1/orders').json()==[]

def test_unsupported_capability_and_model_rejected(setup):
    c,_,_=setup
    assert c.get('/api/v1/allocations/preview?method=hmm').status_code==422
    r=c.post('/api/v1/orders',json={'capability':'VERIFIED_ANALYTICAL_RETURN'},headers=HEAD)
    assert r.status_code==422

def test_adapter_changed_missing_and_traversal_fail_closed(tmp_path):
    p=tmp_path/'synthetic.json';p.write_text('{"synthetic":true}')
    r=ResearchAdapter.__new__(ResearchAdapter);r.root=tmp_path;r.hashes={'synthetic.json':hashlib.sha256(p.read_bytes()).hexdigest()}
    assert r.checked('synthetic.json')==p
    with pytest.raises(DomainError):r.checked('../outside')
    p.write_text('{"synthetic":false}')
    with pytest.raises(DomainError):r.checked('synthetic.json')
    p.unlink()
    with pytest.raises(DomainError):r.checked('synthetic.json')

def test_openapi_response_models(setup):
    c,_,_=setup;schema=c.get('/openapi.json').json()
    assert schema['paths']['/api/v1/orders']['post']['responses']['200']['content']['application/json']['schema']['$ref'].endswith('/OrderView')
    assert schema['components']['schemas']['SubmitOrder']['additionalProperties'] is False

def test_randomized_multistep_account_invariants(setup):
    import random
    c,e,_=setup;initialize(c);rng=random.Random(3526)
    for i in range(120):
        q=quote(c,rng.choice(['RELIANCE','TCS','INFY']));p=instruction(q,f'random-order-{i:04d}')
        p.update(side=rng.choice(['BUY','SELL']),quantity=rng.randint(1,12))
        r=send(c,p);assert r.status_code==200
        assert_balanced(e)
        a=e.account();assert a['total_pnl_paise']==a['realized_net_fees_paise']+a['unrealized_paise']
        if i%13==0:assert send(c,p).json()==r.json()

def test_cpp_isolated_boundary():
    result=synthetic_engine_check()
    assert 'Synthetic exchange only' in result['stdout']
    assert len(result['journal_sha256'])==64 and not result['used_for_paper_fills']

def test_every_pre_b0_file_preserved():
    baseline=json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())
    assert len(baseline['files'])>=1260
    for path,expected in baseline['files'].items():
        assert hashlib.sha256((ROOT/path).read_bytes()).hexdigest()==expected,path
