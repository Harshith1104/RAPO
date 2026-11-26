"""Scoped documentary facts and independent local comparisons, no certification inflation."""
import gzip,io,json,zipfile
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from paper_trading.b3_universe import resolve
from paper_trading.research_adapter import ResearchAdapter
from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import clock,sha
from research.qualification_b46.audit import load
from research.coverage_b46 import OUT as OLD,inspect
from .prepare import OUT

def quote(symbol,name):return f'https://www.nseindia.com/get-quote/equity/{symbol}/{name}'
def actions(symbol):return f'https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol={symbol}'

# Only facts actually present in inspected official extractions. Blank ex-dates
# remain blank. Record dates are NOT converted to ex-dates.
FACTS=[
 ('HDFCBANK','2026-06-19','2026-06-19',13.,quote('HDFCBANK','HDFC-Bank-Limited'),'search_01.json'),
 ('ASIANPAINT','2026-06-23','2026-06-23',23.,quote('ASIANPAINT','Asian-Paints-Limited'),'search_01.json'),
 ('BAJAJ-AUTO','2026-05-29','2026-05-29',150.,actions('BAJAJ-AUTO'),'search_02.json'),
 ('BRITANNIA','2026-07-31','2026-07-31',90.5,actions('BRITANNIA'),'search_02.json'),
 ('CIPLA','2026-06-05','2026-06-05',13.,quote('CIPLA','Cipla'),'search_03.json'),
 ('DIVISLAB','2026-07-24','2026-07-24',30.,quote('DIVISLAB','Divi-S-Laboratories'),'search_03.json'),
 ('EICHERMOT','2026-07-31','2026-07-31',82.,actions('EICHERMOT'),'search_03.json'),
 ('GRASIM','2026-08-07','2026-08-07',10.,quote('GRASIM','Grasim-Industries'),'search_03.json'),
 ('HINDALCO','2026-07-10','2026-07-10',5.,actions('HINDALCO'),'search_04.json'),
 ('ICICIBANK','2026-08-03','2026-08-03',12.,quote('ICICIBANK','ICICI-Bank-Limited'),'search_04.json'),
 ('INDUSINDBK','2026-06-25','2026-06-26',1.5,actions('INDUSINDBK'),'search_04.json'),
 ('JSWSTEEL','2026-07-07','2026-07-07',7.1,quote('JSWSTEEL','JSW-Steel-Limited'),'search_05.json'),
 ('LT','2026-05-22','2026-05-22',38.,quote('LT','Larsen-%26-Toubro-Limited'),'search_05.json'),
 ('MARUTI','2026-08-07','2026-08-07',140.,actions('MARUTI'),'search_05.json'),
 ('TATASTEEL','2026-06-12','2026-06-12',4.,quote('TATASTEEL','Tata-Steel-Limited'),'search_06.json'),
 ('TECHM','2026-07-03','2026-07-03',36.,actions('TECHM'),'search_06.json'),
 ('BAJAJFINSV',None,'2026-06-30',1.5,'https://nsearchives.nseindia.com/corporate/walimbelk_30042026141823_BFSBMOUTCOMEFINAL30APRIL2026_1.pdf','search_02.json'),
]

def main():
    plan=json.loads((OUT/'evidence_plan.json').read_text());old=json.loads((ROOT/'outputs/b4_7/v1/public_evidence.json').read_text());by={r['symbol']:r for r in old['rows']}
    rec=json.loads((OUT/'requests/upstox_master.json').read_text());p=ROOT/rec['file'];assert digest(p)==rec['sha256']
    with gzip.open(p,'rt') as z:mapping,report=resolve(json.load(z),ResearchAdapter().instruments)
    json_new(OUT/'current_identity.json',dict(source=rec,mapping=mapping,report=report,scope='CURRENT_OBSERVATION_ONLY_NOT_RETROSPECTIVE_EFFECTIVE_INTERVAL'))
    facts=[]
    for s,ex,record,amount,url,receipt in FACTS:
        path=OUT/'web'/receipt;assert path.exists()
        facts.append(dict(symbol=s,issuer=report[s]['current_identity']['name'],instrument_key=by[s]['instrument_key'],isin=by[s]['instrument_key'].split('|')[1],
            identity_binding='Current provider key for matching; this source need not explicitly state ISIN',event_type='Dividend',ex_date=ex,record_date=record,amount=amount,currency='INR',units='PER_SHARE',
            announcement_date='2026-04-30' if s=='BAJAJFINSV' else None,source_url=url,retrieved_at=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
            evidence_file=str(path.relative_to(ROOT)),evidence_sha256=digest(path),source_document_sha256=None,representation='OFFICIAL_WEB_EXTRACTION_FACT_NOT_ORIGINAL_DOCUMENT_BYTES',
            status='EX_AMOUNT_RECORD_CORROBORATED' if ex else 'AMOUNT_RECORD_ONLY_EX_DATE_UNRESOLVED',
            special_component=.2 if s=='BAJAJFINSV' else None,frozen_treatment='EX_AND_FOLLOWING_RETURN_MASK; NEVER_ADD_CASH'))
    path=OUT/'web/search_02.json'
    facts.append(dict(symbol='BAJAJ-AUTO',issuer=report['BAJAJ-AUTO']['current_identity']['name'],instrument_key=by['BAJAJ-AUTO']['instrument_key'],isin=by['BAJAJ-AUTO']['instrument_key'].split('|')[1],
        event_type='BuyBack',ex_date='2026-06-24',record_date='2026-06-24',amount=None,currency=None,units=None,announcement_date=None,source_url=actions('BAJAJ-AUTO'),retrieved_at=datetime.fromtimestamp(path.stat().st_mtime,timezone.utc).isoformat(),
        evidence_file=str(path.relative_to(ROOT)),evidence_sha256=digest(path),source_document_sha256=None,representation='OFFICIAL_WEB_EXTRACTION_FACT_NOT_ORIGINAL_DOCUMENT_BYTES',status='NEW_OFFICIAL_EVENT_MISSING_FROM_ARCHIVED_PROVIDER_RESPONSE',frozen_treatment='EX_AND_FOLLOWING_RETURN_MASK; NO_PRICE_RESCALING'))
    json_new(OUT/'official_facts.json',dict(schema_version='B48_OFFICIAL_FACTS_V1',reviewed_at=clock().isoformat(),facts=facts,facts_sha256=sha(facts),
        coverage='Known event terms only; cached extracts/dynamic-empty pages do not establish latest full interval coverage. A formal lifetime absence certificate is not requested.',
        identity_observations=[dict(symbol='BHARTIARTL',isin='INE397D01024',observation_date='2026-03-31',reporting_period=['2026-01-01','2026-03-31'],source_url='https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_GOVERNANCE_151635_20042026181425_iXBRL_WEB.html',scope='DATED_PERIOD_FILING_NOT_A_CERTIFICATE_OF_UNCHANGED_ISIN_ON_EVERY_DAY'),
            dict(symbol='BHARTIARTL',isin='INE397D01024',observation_date='2026-08-04',source_url='https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_INDAS_182434_04082026202135_iXBRL_WEB.html',scope='DATED_FILING_POINT'),
            dict(symbol='BAJAJFINSV',isin='INE918I01026',observation_date='2026-07-31',source_url='https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_NBFC_INDAS_181154_31072026163612_iXBRL_WEB.html',scope='DATED_FILING_POINT'),
            dict(symbol='ADANIPORTS',isin='INE742F01042',observation_date='2026-06-30',source_url='https://nsearchives.nseindia.com/corporate/ixbrl/INTEGRATED_FILING_GOVERNANCE_182507_05082026112923_iXBRL_WEB.html',scope='DATED_PERIOD_FILING_POINT'),
            dict(symbol='HINDUNILVR',isin='INE030A01027',observation_date='2026-04-23',source_url='https://nsearchives.nseindia.com/corporate/HINDUNILVR_23042026212749_SEIntimationNewspapersigned.pdf',scope='DATED_ISSUER_FILING_POINT')],
        source_budget_used=dict(search_queries=32,document_reads=16,direct_official_gets=3),
        unsuccessful=['ADANIPORTS/AXISBANK: indexed ex-date only; amounts not independently established by inspected result','BHARTIARTL/BAJAJFINSV: dynamic action tables empty; no absence inferred',
            'RELIANCE/SBIN/HINDUNILVR: required2026 event terms not recovered within budget','TITAN/ULTRACEMCO/APOLLOHOSP expansion tables dynamic-empty','HINDUNILVR board-outcome PDF exceeds reader size limit']))
    # Local archive is a useful same-date/ISIN numerical comparison, NOT newly
    # independent source-origin certification. Preserve Stage2.5B restrictions.
    amendment=json.loads((ROOT/'outputs/nse_a3_4_stage2_5b/provenance_amendment_v2.json').read_text());path=ROOT/amendment['file']['name'];assert digest(path)==amendment['file']['sha256']
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None;names=z.namelist();assert len(names)==1
        a=pd.read_csv(z.open(names[0]));assert a.TradDt.eq('2026-10-19').all()
    comparisons=[]
    for symbol,row in by.items():
        q=a[a.TckrSymb.eq(symbol)&a.SctySrs.eq('EQ')];assert len(q)==1
        body,receipt=load(OLD/'requests'/f'{symbol}.daily.2.json');bars,errors=inspect(body,row['instrument_key']);assert not errors;b=bars['2026-10-19'];n=q.iloc[0]
        delta={k:float(b[k]-n[v]) for k,v in [('open','OpnPric'),('high','HghPric'),('low','LwPric'),('close','ClsPric')]}
        comparisons.append(dict(symbol=symbol,session='2026-10-19',isin=str(n.ISIN),provider_isin=row['instrument_key'].split('|')[1],isin_matches=str(n.ISIN)==row['instrument_key'].split('|')[1],
            provider_close=b['close'],archive_close=float(n.ClsPric),ratio=float(b['close']/n.ClsPric),ohlc_difference=delta,max_abs_ohlc_difference=max(abs(v) for v in delta.values()),
            archive_sha256=amendment['file']['sha256'],provider_sha256=receipt['sha256'],source_origin_independently_verified=False,certification_upgrade=False))
    json_new(OUT/'price_anchor_comparison.json',dict(schema_version='B48_ANCHOR_V1',archive=amendment['file'],inherited_origin=amendment['source'],comparisons=comparisons,
        explanation='User-attributed official archive, original hash intact. Independent origin/download evidence unresolved; one sampled date cannot certify a whole window or its adjustment convention. No guessed rescaling.',
        training_source_reference='outputs/b4_7/v1/training_basis.json',historical_upstox_hdfbank_to_nse_ratios=[.49996846022834796,.4999841977181505],
        reliance='Old rights/demerger/bonus intervals are outside2026 window; not a lifetime rejection. Required current-window raw/action support still unresolved.',
        no_new_forecasts=True))
    print(json.dumps(dict(current_master_resolved=len(mapping),new_complete_event_records=16,new_missing_provider_event='BAJAJ-AUTO buyback2026-06-24',price_anchor_matches=sum(r['max_abs_ohlc_difference']<=.011 for r in comparisons),identity_anchor_matches=sum(r['isin_matches'] for r in comparisons)),indent=2))

if __name__=='__main__':main()
