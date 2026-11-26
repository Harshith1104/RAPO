"""Isolated synthetic engineering fixtures; never genuine prospective evidence."""
import copy,json,math,shutil,sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
from pathlib import Path
import httpx,numpy as np,pandas as pd,pytest
from research.prospective_b45.ledger import Ledger,instant,canonical,sha
from research.prospective_b45.data import DataChain,calendar,normalize,CompletionPolicy
from research.prospective_b45.service import ResearchService
from research.prospective_b45.provider import HistoricalCandleSource,SourceFailure
from research.nse_data_recovery.controls import digest
from paper_trading.b3_config import Settings,ROOT

class Clock:
    def __init__(self,value='2031-01-01T12:00:00+00:00'):self.value=instant(value)
    def __call__(self):return self.value
    def tick(self,seconds=1):self.value+=timedelta(seconds=seconds)

def schedule(n=220):
    # Explicit SYNTHETIC calendar, not an assertion about actual exchange holidays.
    return dict(source='SYNTHETIC_TEST_ONLY',version='FIXTURE_V1',sessions=[dict(session_date=str(d.date()),start=str(d.date())+'T09:15:00+05:30',end=str(d.date())+'T15:30:00+05:30',type='REGULAR') for d in pd.bdate_range('2030-01-01',periods=n)])

@pytest.fixture(scope='module')
def seeded(tmp_path_factory):
    path=tmp_path_factory.mktemp('b45')/'fixture.sqlite3';t=Clock('2029-12-01T12:00:00+00:00');l=Ledger(path,test=True,now=t);d=DataChain(l);cal=schedule();d.register('CALENDAR',cal)
    spec=json.loads((ROOT/'outputs/b4_5/v1/frozen_experiment_manifest.json').read_text())
    if 'payload' in spec:spec=spec['payload']
    spec=copy.deepcopy(spec);spec['universe']=dict(list(spec['universe'].items())[:15]);spec['version']='SYNTHETIC_ENGINEERING_ONLY'
    spec['code_hashes']={p:digest(Path(p)) for p in spec['code_hashes']}
    for symbol,key in spec['universe'].items():
        d.register('IDENTITY',dict(source='SYNTHETIC_TEST_ONLY',version='fixture',instrument_key=key,isin=key.split('|')[1],exchange='NSE',symbol=symbol,active=True,compatible_history=True,reorganization=False,effective_from='2029-01-01',effective_to='2032-01-01'))
        d.register('ACTIONS',dict(source='SYNTHETIC_TEST_ONLY',version='fixture',instrument_key=key,coverage_complete=True,coverage_evidence='synthetic known-generating process',coverage_start='2029-01-01',coverage_end='2032-01-01',price_basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',events=[]))
    dates=list(calendar(cal));series={s:[100*(1+.0004*(j+1))**i*math.exp(.018*math.sin(i*.22+j*.3)) for i in range(220)] for j,s in enumerate(spec['universe'])}
    # Bulk seed only fixture history. Real ingestion is exercised separately below.
    with l.connect() as c:
        rows=l._read(c);seq=rows[-1]['seq'];prev=rows[-1]['record_hash']
        for i,date in enumerate(dates[:160]):
            stamp=instant(date+'T16:01:00+05:30').isoformat()
            for symbol,key in spec['universe'].items():
                seq+=1;p=dict(instrument_key=key,session_date=date,close=series[symbol][i],completion_status='STABLE_COMPLETED',retrieved_at=stamp,content_hash=sha([symbol,date,series[symbol][i]]),data_revision=1,synthetic=True)
                body=dict(seq=seq,event_key=f'FIXTURE:{symbol}:{date}',kind='BAR',created_at=stamp,payload=p,previous_hash=prev);h=sha(body)
                c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(seq,body['event_key'],'BAR',stamp,canonical(p),prev,h));prev=h
    t.value=instant(dates[159]+'T17:00:00+05:30');s=ResearchService(l);s.freeze(spec);t.tick();s.mode('DRY_RUN');t.tick()
    return path,t.value,spec,dates,series

@pytest.fixture
def system(seeded,tmp_path):
    source,now,spec,dates,series=seeded;path=tmp_path/'test.sqlite3';shutil.copy2(source,path);t=Clock(now);l=Ledger(path,test=True,now=t)
    return ResearchService(l),t,copy.deepcopy(spec),dates,series

def outcomes(s,t,spec,dates,series,missing=False):
    for i in range(160,180):
        t.value=instant(dates[i]+'T16:01:00+05:30')
        for symbol,key in spec['universe'].items():
            if missing and i==179:continue
            s.ledger.append('BAR',f'OUTCOME:{symbol}:{dates[i]}',dict(instrument_key=key,session_date=dates[i],close=series[symbol][i],completion_status='STABLE_COMPLETED',synthetic=True))
    t.value=instant(dates[179]+'T18:00:00+05:30')

def test_full_chain_restart_duplicate_and_maturity(system):
    s,t,f,dates,series=system;p=s.predict(dates[160]);assert len(p['payload']['scores'])==15
    assert instant(p['payload']['feature_availability_at'])<instant(p['payload']['generation_at'])<instant(dates[160]+'T09:15:00+05:30')
    t.tick();assert s.predict(dates[160])==p
    restarted=ResearchService(Ledger(s.ledger.path,test=True,now=t));assert restarted.predict(dates[160])==p
    with pytest.raises(ValueError,match='NOT_MATURE'):s.score(p['record_hash'])
    outcomes(s,t,f,dates,series);result=s.score(p['record_hash']);assert all(np.isfinite(list(result['payload']['metrics'].values())))
    assert s.score(p['record_hash'])==result and s.status()['genuine_predictions']==0 and s.status()['dry_run_predictions']==1
    assert p==next(e for e in s.ledger.events() if e['kind']=='PREDICTION')
    from research.prospective_b45.evaluation import evaluation
    assert evaluation(s.ledger)['scored_dates']==1 and evaluation(s.ledger)['formal_inference'] is None

def test_prediction_concurrent_idempotence(system):
    s,t,f,dates,_=system
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(lambda _:s.predict(dates[160]),range(2)))
    assert results[0]['record_hash']==results[1]['record_hash'];assert sum(e['kind']=='PREDICTION' for e in s.ledger.events())==1

@pytest.mark.parametrize('case',['missing_final','action_unknown','calendar_changed','input_revised','outcome_revised'])
def test_outcome_adversaries(system,case):
    s,t,f,dates,series=system;p=s.predict(dates[160]);outcomes(s,t,f,dates,series,missing=case=='missing_final')
    if case=='action_unknown':
        a=copy.deepcopy(s.data.latest('ACTIONS')['payload']);a.update(version='unknown',coverage_complete=False);s.data.register('ACTIONS',a)
    if case=='calendar_changed':
        c=copy.deepcopy(s.data.latest('CALENDAR')['payload']);c['sessions']=[r for r in c['sessions'] if r['session_date']!=dates[165]];s.data.register('CALENDAR',c)
    if case=='input_revised':s.ledger.append('INVALIDATION','invalid',dict(prediction_hash=p['record_hash'],reason='INPUT_REVISED'))
    if case=='outcome_revised':
        original=s.score(p['record_hash']);symbol=list(f['universe'])[0];t.tick();s.ledger.append('BAR','revised-outcome',dict(instrument_key=f['universe'][symbol],session_date=dates[179],close=series[symbol][179]*1.001,completion_status='STABLE_COMPLETED'))
        t.tick();revised=s.score(p['record_hash']);assert revised['record_hash']!=original['record_hash'];return
    with pytest.raises(ValueError):s.score(p['record_hash'])

@pytest.mark.parametrize('case',['history','cross_section','identity','delisted','reorg','actions','split','unit','model','code','horizon','future','off','missing_feature','unfrozen'])
def test_inference_fail_closed(system,case):
    s,t,f,dates,series=system
    if case in ('identity','delisted','reorg','actions','split'):
        for key in f['universe'].values():
            kind='IDENTITY' if case in ('identity','delisted','reorg') else 'ACTIONS';p=copy.deepcopy(s.data.latest(kind,key)['payload']);p['version']=case
            if case=='identity':p['effective_from']=dates[120]
            if case=='delisted':p['active']=False
            if case=='reorg':p['reorganization']=True
            if case=='actions':p['coverage_complete']=False
            if case=='split':p['events']=[dict(ex_date=dates[150],event_type='SPLIT')]
            s.data.register(kind,p)
    elif case in ('history','cross_section','model','code','horizon','unfrozen'):
        if case=='history':
            c=copy.deepcopy(s.data.latest('CALENDAR')['payload']);c['sessions']=c['sessions'][100:];s.data.register('CALENDAR',c)
        elif case=='unfrozen':
            blank=Ledger(s.ledger.path.parent/'empty.sqlite3',test=True,now=t);s=ResearchService(blank)
        else:
            if case=='cross_section':f['universe']=dict(list(f['universe'].items())[:14])
            if case=='model':f['artifact_hash']='0'*64
            if case=='code':f['code_hashes']={next(iter(f['code_hashes'])):'0'*64}
            if case=='horizon':f['horizon']=1
            if case=='horizon':
                with pytest.raises(ValueError):s.freeze(f)
                return
            s.freeze(f);t.tick();s.mode('DRY_RUN');t.tick()
    elif case=='future':t.value=instant(dates[160]+'T10:00:00+05:30')
    elif case=='off':s.mode('OFF')
    elif case in ('unit','missing_feature'):
        for symbol,key in f['universe'].items():
            p=dict(instrument_key=key,session_date=dates[159],close=series[symbol][159]*100,completion_status='STABLE_COMPLETED' if case=='unit' else 'PENDING_STABILITY_OR_CLOSE');s.ledger.append('BAR','bad:'+symbol,p)
    t.tick()
    with pytest.raises(ValueError):s.predict(dates[160])

def test_ledger_integrity_transaction_rollback_and_namespace(tmp_path):
    t=Clock();l=Ledger(tmp_path/'x.db',test=True,now=t);e=l.append('TEST','key',{'x':1});assert l.append('TEST','key',{'x':1})==e
    with pytest.raises(ValueError):l.append('TEST','key',{'x':2})
    with pytest.raises(ValueError):l.append('TEST','other',{'x':2},expected_head='bad')
    assert len(l.events())==1
    with l.connect() as c:
        with pytest.raises(sqlite3.DatabaseError):c.execute('UPDATE events SET kind=?',('bad',))
        with pytest.raises(sqlite3.DatabaseError):c.execute('DELETE FROM events')
    with pytest.raises(ValueError):Ledger(l.path,test=False)
    t.value-=timedelta(days=1)
    with pytest.raises(ValueError,match='backdated'):l.append('TEST','back',{})
    with l.connect() as c:c.execute('DROP TRIGGER no_event_update');c.execute("UPDATE events SET payload='{}'")
    with pytest.raises(ValueError,match='integrity'):l.events()

def test_no_credentials_or_unsafe_mode(tmp_path):
    l=Ledger(tmp_path/'x.db');s=ResearchService(l)
    with pytest.raises(ValueError):l.append('TEST','secret',{'authorization':'forbidden fixture'})
    with pytest.raises(ValueError):s.mode('PASSIVE',operator=True)
    with pytest.raises(ValueError):s.mode('DRY_RUN')
    assert s.state()=='OFF'

def test_rename_requires_same_isin_and_evidence(system):
    s,t,f,dates,_=system;key=list(f['universe'].values())[0];p=copy.deepcopy(s.data.latest('IDENTITY',key)['payload']);p.update(version='rename',symbol='RENAMED')
    s.data.register('IDENTITY',p);t.tick();assert s.features(f,dates[160])['assets']
    p['isin']='INE000000000'
    with pytest.raises(ValueError,match='mismatch'):s.data.register('IDENTITY',p)

@pytest.fixture
def small(tmp_path):
    t=Clock('2029-12-31T11:00:00+00:00');l=Ledger(tmp_path/'bars.db',test=True,now=t);d=DataChain(l);d.register('CALENDAR',schedule(3));t.value=instant('2030-01-01T11:00:00+00:00');return d,t

KEY='NSE_EQ|INE009A01021'
def payload(day='2030-01-01',close=101):return dict(status='success',data=dict(candles=[[day+'T00:00:00+05:30',100,max(close,102),99,close,1000,0]]))
def ingest(d,t,p=None):return d.ingest(p or payload(),KEY,raw_hash=sha(p or payload()),retrieved_at=t().isoformat())

def test_real_ingestion_policy_revision_and_retry(small):
    d,t=small;a=ingest(d,t);assert a[0]['completion_status'].startswith('PENDING');assert ingest(d,t)==a
    t.tick(3);b=ingest(d,t);assert b[0]['completion_status']=='STABLE_COMPLETED' and b[0]['source_published_at'] is None
    # Prediction consumed an earlier identical revision, not just latest retrieval.
    d.ledger.append('PREDICTION','fixture-prediction',dict(input_event_hashes=[a[0]['event_hash']]))
    t.tick(3);ingest(d,t,payload(close=102));assert len([e for e in d.ledger.events() if e['kind']=='REVISION'])==1
    assert len([e for e in d.ledger.events() if e['kind']=='INVALIDATION'])==1
    with pytest.raises(ValueError,match='out-of-order'):d.ingest(payload(),KEY,raw_hash='other',retrieved_at=(t()-timedelta(seconds=1)).isoformat())

@pytest.mark.parametrize('case',['missing','duplicate','timezone','negative_volume','ohlc','nan','stale','future'])
def test_bad_provider_bars(small,case):
    d,t=small;p=payload()
    if case=='missing':p['data']['candles']=[]
    if case=='duplicate':p['data']['candles']+=payload(close=102)['data']['candles']
    if case=='timezone':p['data']['candles'][0][0]='2030-01-01T00:00:00+00:00'
    if case=='negative_volume':p['data']['candles'][0][5]=-1
    if case=='ohlc':p['data']['candles'][0][2]=1
    if case=='nan':p['data']['candles'][0][4]=float('nan')
    retrieved=t()+timedelta(seconds=-301 if case=='stale' else 1 if case=='future' else 0)
    with pytest.raises(ValueError):d.ingest(p,KEY,raw_hash='test',retrieved_at=retrieved.isoformat())

def test_partial_nontrading_special_session_and_safe_config(small):
    d,t=small;t.value=instant('2030-01-01T15:00:00+05:30');ingest(d,t);t.tick(3);assert ingest(d,t)[0]['completion_status'].startswith('PENDING')
    assert ingest(d,t,payload('2030-01-05'))[0]['status']=='CALENDAR_UNSUPPORTED'
    c=schedule(3);c['version']='special';c['sessions'][0]['type']='SPECIAL';c['sessions'][0]['end']='2030-01-01T18:00:00+05:30';d.register('CALENDAR',c)
    assert calendar(c)['2030-01-01']['type']=='SPECIAL'
    with pytest.raises(ValueError):CompletionPolicy(post_close_minutes=0)
    with pytest.raises(ValueError):d.register('ACTIONS',dict(version='bad',source='fixture',coverage_complete=True))

@pytest.mark.parametrize('status,attempts',[(401,1),(403,1),(429,1),(500,2),(200,1)])
def test_allowlisted_provider_gets_and_bounded_failures(status,attempts,monkeypatch):
    calls=[];monkeypatch.setattr('research.prospective_b45.provider.time.sleep',lambda _:None)
    def handler(request):calls.append(request);assert request.method=='GET';return httpx.Response(status,json=payload())
    c=httpx.Client(transport=httpx.MockTransport(handler));source=HistoricalCandleSource(Settings(token='isolated-test-token',enabled=True),c)
    if status==200:assert source.get('daily',KEY,'2030-01-01','2030-01-02')[1]['http_status']==200
    else:
        with pytest.raises(SourceFailure) as e:source.get('daily',KEY,'2030-01-01','2030-01-02')
        assert 'isolated-test-token' not in str(e.value)
    assert len(calls)==attempts
    with pytest.raises(ValueError):source.get('orders',KEY)

def test_snapshot_race_cannot_commit(system,monkeypatch):
    s,t,f,dates,_=system;original=s.features
    def changed(*a):
        result=original(*a);s.ledger.append('TEST','concurrent-source-revision',{});return result
    monkeypatch.setattr(s,'features',changed)
    with pytest.raises(ValueError,match='SNAPSHOT_CHANGED'):s.predict(dates[160])
    assert not any(e['kind']=='PREDICTION' for e in s.ledger.events())

def test_readonly_api_pagination_and_no_trades(system,tmp_path):
    from fastapi.testclient import TestClient
    from paper_trading.prospective_api import create_app
    s,t,f,dates,_=system;p=s.predict(dates[160]);before=s.ledger.path.read_bytes()
    with TestClient(create_app(tmp_path/'trades.db',provider_settings=Settings(),research_db=s.ledger.path)) as c:
        r=c.get('/api/v1/research/prospective/status');assert r.status_code==200 and r.json()['genuine_predictions']==0
        page=c.get('/api/v1/research/prospective/events?limit=2').json();assert len(page['events'])==2 and page['next_after']==2
        assert c.get('/api/v1/research/prospective/events?limit=101').status_code==422
        assert c.post('/api/v1/research/prospective/status',json={}).status_code in (403,405)
        assert c.get('/api/v2/activity').json()['orders']==[]
    assert s.ledger.path.read_bytes()==before

def test_future_bar_does_not_enter_current_features(system):
    s,t,f,dates,_=system;a=s.features(f,dates[160]);key=list(f['universe'].values())[0]
    s.ledger.append('BAR','future-label',dict(instrument_key=key,session_date=dates[170],close=99999999,completion_status='STABLE_COMPLETED'))
    t.tick();b=s.features(f,dates[160]);assert np.array_equal(a['matrix'],b['matrix']) and a['input_event_hashes']==b['input_event_hashes']

def test_provider_outage_and_disabled_credentials(monkeypatch):
    monkeypatch.setattr('research.prospective_b45.provider.time.sleep',lambda _:None);calls=[]
    def down(request):calls.append(request);raise httpx.ConnectError('isolated-test-token SHOULD_NOT_ESCAPE',request=request)
    client=httpx.Client(transport=httpx.MockTransport(down));source=HistoricalCandleSource(Settings(enabled=True,token='isolated-test-token'),client)
    with pytest.raises(SourceFailure,match='^PROVIDER_UNAVAILABLE$'):source.get('daily',KEY,'2030-01-01','2030-01-02')
    assert len(calls)==2
    with pytest.raises(SourceFailure,match='CONFIGURATION'):HistoricalCandleSource(Settings(),client).get('daily',KEY,'2030-01-01','2030-01-02')
    assert len(calls)==2

def test_readonly_failure_never_creates_research_database(tmp_path):
    from fastapi.testclient import TestClient
    from paper_trading.prospective_api import create_app
    target=tmp_path/'does-not-exist.sqlite3'
    with TestClient(create_app(tmp_path/'account.sqlite3',provider_settings=Settings(),research_db=target)) as c:assert c.get('/api/v1/research/prospective/status').status_code==503
    assert not target.exists()

def test_evaluation_preserves_overlap_and_minimum():
    from research.prospective_b45.evaluation import evaluation
    cal=schedule(260);dates=list(calendar(cal));rows=[dict(kind='CALENDAR',record_hash='cal',payload=cal),dict(kind='FREEZE',record_hash='freeze',payload={})]
    for i in range(126):
        rows.append(dict(kind='PREDICTION',record_hash='p'+str(i),payload=dict(experiment_id='freeze',signal_session=dates[i],outcome_sessions=dates[i:i+20])))
        rows.append(dict(kind='SCORE',record_hash='s'+str(i),payload=dict(prediction_hash='p'+str(i),outcome_event_hashes=['cal'],metrics=dict(ridge=.01+.1*math.sin(i),momentum=.005*math.cos(i)))))
    # Pure aggregator fixtures, never persisted as source data or genuine commitments.
    class Fixture:
        test=True
        def events(self):return rows
    result=evaluation(Fixture());assert result['scored_dates']==126 and result['nonoverlap_dates']==7
    assert result['formal_inference']['family_size']==1 and result['namespace']=='DRY_RUN'
    assert result['decision']=='MANUAL_REVIEW_ONLY_NO_AUTOMATIC_PROMOTION'

def test_mistaken_account_path_is_rejected_without_modification(tmp_path):
    path=tmp_path/'user-account.db'
    with sqlite3.connect(path) as c:c.execute('CREATE TABLE accounts(cash INTEGER)');c.execute('INSERT INTO accounts VALUES(100000000)')
    original=path.read_bytes()
    with pytest.raises(ValueError,match='separate research'):Ledger(path)
    assert path.read_bytes()==original
