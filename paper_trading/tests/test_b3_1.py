"""B3.1 adversarial fixtures are synthetic, never genuine feed evidence."""
import asyncio,gzip,json
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
import pytest
from paper_trading.b3_provider import PilotProvider
from paper_trading.b3_config import Settings
from paper_trading.b2_provider import FeedResponse
from paper_trading.b3_universe import resolve,save,load

def provider(count=7):
    mapping={f'NSE_EQ|INE{i:06d}018':dict(symbol=f'EQ{i}',isin=f'INE{i:06d}018') for i in range(count)}
    instruments={v['symbol']:v|dict(series='EQ') for v in mapping.values()}
    p=PilotProvider(instruments,Settings(token='DUMMY',enabled=True),mapping,clock=lambda:datetime(2026,10,23,7,tzinfo=timezone.utc))
    return p

def test_full_universe_subscription_is_binary_deduplicated_and_restored():
    async def go():
        p=provider(40);stop=asyncio.Event();sent=[];urls=[]
        class Client:
            async def __aenter__(self):return self
            async def __aexit__(self,*_):pass
            async def get(self,url,**kwargs):
                data={'authorized_redirect_uri':f'wss://feed.upstox.com/one-use-{len(urls)}'} if 'authorize' in url else {'status':'NORMAL_OPEN'}
                return SimpleNamespace(status_code=200,json=lambda:dict(data=data),raise_for_status=lambda:None)
        class Socket:
            async def __aenter__(self):return self
            async def __aexit__(self,*_):
                if len(urls)>=2:stop.set()
            async def send(self,payload):sent.append(payload)
            async def recv(self):raise ConnectionError('Synthetic disconnect')
        def connector(url,**_):urls.append(url);return Socket()
        await p.run(stop=stop,client_factory=lambda **_:Client(),connector=connector)
        subscriptions=[json.loads(s) for s in sent if json.loads(s)['method']=='sub']
        assert len(subscriptions)==2 and len(set(urls))==2
        assert all(isinstance(s,bytes) for s in sent)
        assert all(s['data']['mode']=='ltpc' and s['data']['instrumentKeys']==sorted(p.mapping) for s in subscriptions)
    asyncio.run(go())

def test_connected_provider_does_not_imply_each_instrument_has_a_quote():
    p=provider();p.state='CONNECTED'
    states=p.symbol_statuses(['EQ0','EQ1'])
    assert states['EQ0']['state']!='FRESH_QUOTE'
    assert not states['EQ0']['eligible_for_paper']

def master(p):
    return [v|dict(trading_symbol=v['symbol'],instrument_key=k,segment='NSE_EQ',exchange='NSE',instrument_type='EQ',tick_size=5,lot_size=1,security_type='NORMAL') for k,v in p.mapping.items()]

def test_all_40_official_identities_resolve_without_inventing_keys():
    p=provider(40);m,r=resolve(master(p),p.instruments)
    assert set(m)==set(p.mapping) and len(r)==40
    assert all(e['mapping_status']=='MAPPING_VERIFIED' and e['identity_relationship']=='SAME_ISIN' for e in r.values())

@pytest.mark.parametrize('patch',[{'segment':'BSE_EQ'},{'exchange':'BSE'},{'instrument_type':'FUT'},{'instrument_key':'NSE_EQ|GUESSED'},{'isin':'INVALID'},{'tick_size':0},{'security_type':'SME'},{'lot_size':2}])
def test_wrong_market_derivative_guessed_or_ineligible_identity_rejected(patch):
    p=provider(1);r=master(p);r[0].update(patch)
    mapping,report=resolve(r,p.instruments);assert not mapping
    assert report['EQ0']['current_identity'] is None

def test_duplicate_symbol_is_ambiguous_and_missing_is_not_replaced():
    p=provider(2);rows=master(p)
    mapping,report=resolve([rows[0],rows[0]],p.instruments)
    assert not mapping and report['EQ0']['mapping_status']=='AMBIGUOUS_IDENTITY'
    assert report['EQ1']['mapping_status']=='OFFICIAL_INSTRUMENT_UNAVAILABLE'

def test_isin_based_rename_and_current_isin_change_are_distinct():
    p=provider(2);rows=master(p);rows[0]['trading_symbol']='RENAMED'
    rows[1].update(isin='INE002A01018',instrument_key='NSE_EQ|INE002A01018')
    mapping,report=resolve(rows,p.instruments)
    assert len(mapping)==2
    assert report['EQ0']['identity_relationship']=='SAME_ISIN_RENAMED_SYMBOL'
    assert report['EQ1']['identity_relationship']=='CURRENT_TICKER_IDENTITY_CHANGED_HISTORICAL_CONTINUITY_UNVERIFIED'
    assert p.instruments['EQ1']['isin']!=report['EQ1']['current_identity']['isin']

def test_alias_collision_does_not_route_one_key_to_two_stocks():
    p=provider(2);rows=master(p)[:1];p.instruments['EQ1']['isin']=p.instruments['EQ0']['isin']
    m,r=resolve(rows,p.instruments);assert m=={}
    assert all(e['mapping_status']=='AMBIGUOUS_PROVIDER_KEY' for e in r.values())

def test_versioned_source_hash_expiry_and_tamper_checks(tmp_path):
    p=provider(2);now=p.clock();raw=gzip.compress(json.dumps(master(p)).encode())
    d=save(raw,p.instruments,tmp_path,now);m,r=load(p.instruments,tmp_path,now)
    assert len(m)==2 and len(r)==2
    assert not load(p.instruments,tmp_path,now+timedelta(hours=25))[0]
    assert not load(p.instruments,tmp_path,now-timedelta(seconds=1))[0]
    (tmp_path/d['source_file']).write_bytes(b'not the official fixture')
    assert not load(p.instruments,tmp_path,now)[0]

def frame(p,*,kind=0,delta=0,prices=None):
    ms=int(p.clock().timestamp()*1000)+delta;m=FeedResponse(currentTs=ms,type=kind);m.marketInfo.segmentStatus['NSE_EQ']=2
    for index,key in enumerate(p.mapping):
        t=m.feeds[key].ltpc;t.ltp=(prices or {}).get(index,100+index);t.cp=99;t.ltt=ms
    return m.SerializeToString()

def test_multistock_snapshot_dedup_bad_price_and_out_of_order_routing():
    p=provider();p.state='CONNECTED';p.requested_keys=set(p.mapping)
    assert len(p.decode(frame(p,prices={1:float('nan')})))==6
    states=p.symbol_statuses(p.instruments)
    assert states['EQ0']['provider_snapshot_received'] and states['EQ0']['initial_feed_tag_received']
    assert states['EQ1']['state']=='WAITING_FIRST_SNAPSHOT'
    assert p.latest['EQ0']['price_paise']==10000 and p.latest['EQ2']['price_paise']==10200
    assert not p.decode(frame(p,delta=-1))
    assert not p.decode(frame(p,prices={1:float('nan')}))
    p.decode(frame(p,kind=1,delta=1000,prices={0:101}))
    assert p.symbol_statuses(['EQ0'])['EQ0']['metrics']['price_changes']==1

def test_per_symbol_staleness_and_closed_market_do_not_rewrite_trade_time():
    p=provider(2);p.state='CONNECTED';p.decode(frame(p));before=p.latest['EQ0']['market_timestamp']
    original=p.clock();p.clock=lambda:original+timedelta(seconds=31)
    assert p.symbol_statuses(['EQ0'])['EQ0']['state']=='STALE_QUOTE'
    assert p.latest['EQ0']['market_timestamp']==before
    p.market_state='MARKET_CLOSED';assert p.symbol_statuses(['EQ0'])['EQ0']['state']=='MARKET_CLOSED'
    assert not p.symbol_statuses(['EQ0'])['EQ0']['eligible_for_paper']

def test_quiet_data_does_not_invent_a_socket_disconnect():
    p=provider(1);p.state='CONNECTED';p.socket_verified=True;p.decode(frame(p))
    first=p.clock();p.clock=lambda:first+timedelta(seconds=31)
    assert p.public_status()['status']=='CONNECTED' and p.public_status()['feed_message_stale']
    assert p.symbol_statuses(['EQ0'])['EQ0']['state']=='STALE_QUOTE'
    assert not p.symbol_statuses(['EQ0'])['EQ0']['eligible_for_paper']

def test_mapping_expiry_blocks_fresh_quotes_during_a_running_session():
    p=provider(1);p.state='CONNECTED';p.mapping_report={'EQ0':dict(mapping_expires_at=(p.clock()-timedelta(seconds=1)).isoformat())}
    q=p.decode(frame(p))[0];assert not p.eligible(q)
    s=p.symbol_statuses(['EQ0'])['EQ0'];assert s['mapping_status']=='MAPPING_EXPIRED' and not s['eligible_for_paper']
