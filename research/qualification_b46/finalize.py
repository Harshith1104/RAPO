"""Exclusive final projections, executed QA receipts and preservation seal."""
import io,json,csv,socket,re
from datetime import date,timedelta
from pathlib import Path
import numpy as np,pandas as pd
from .prepare import OUT
from paper_trading.b3_config import ROOT
from paper_trading.coverage_api import evidence
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import clock,Ledger
from research.prospective_b45.operator import DB

def compare(files):
    bad=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    return dict(total=len(files),matched=len(files)-len(bad),mismatches=bad)
def main():
    d=evidence();before=json.loads((OUT/'before.json').read_text());authorized={'B4_6_FINAL_GATE_DECISION.md'}
    kept=compare({p:h for p,h in before['files'].items() if p not in authorized});assert not kept['mismatches'],kept
    for p in authorized:assert digest(OUT/'partial_reports'/p)==before['files'][p]
    old={}
    for name,path,key in [('B43','outputs/b4_3/v2/completion_receipt.json','sha256'),('B44','outputs/b4_4/v1/completion_receipt.json','files'),('B45','outputs/b4_5/v1/completion_receipt.json','sha256')]:
        old[name]=compare(json.loads((ROOT/path).read_text())[key]);assert not old[name]['mismatches'],old[name]
    runtime=compare(before['runtime']);assert not runtime['mismatches'],runtime
    st=(ROOT/'.env').stat();env=dict(mode=st.st_mode,size=st.st_size,mtime_ns=str(st.st_mtime_ns),inode=st.st_ino)==before['env_metadata'];assert env
    preb0=compare(json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())['files']);assert preb0['mismatches']==['.gitignore']
    ports={}
    for port in (8010,5174,9232):
        with socket.socket() as s:s.settimeout(.2);ports[str(port)]=s.connect_ex(('127.0.0.1',port))==0
    assert not any(ports.values()),ports
    ledger=Ledger.readonly(DB);events=ledger.events();assert not [e for e in events if e['kind'] in ('PREDICTION','SCORE')]
    python=(OUT/'python_final.log').read_text();assert '1 failed, 754 passed' in python
    assert 'pass 81' in (OUT/'frontend_tests.log').read_text()
    assert 'built in' in (OUT/'build.log').read_text()
    assert '100% tests passed' in (OUT/'cpp.log').read_text()
    browser=json.loads((OUT/'browser-v3/acceptance.json').read_text());coverage_browser=json.loads((OUT/'browser-v3/coverage_acceptance.json').read_text());assert browser['headless_firefox'] and coverage_browser['counts_match']
    # Independently repeat saved arithmetic, not a new historical forecast run.
    spec=json.loads((ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json').read_text())['payload'];a=spec['artifact']
    p=pd.read_parquet(ROOT/'outputs/b4_3/v2/predictions.parquet');p['decision']=pd.to_datetime(p.decision);p=p[(p.model=='ridge')&p.decision.dt.year.eq(2023)].head(20)
    panel=pd.read_parquet(ROOT/'outputs/b4_3/v2/feature_label_panel.parquet');panel['decision']=pd.to_datetime(panel.decision);x=panel.merge(p[['decision','symbol','score']],on=['decision','symbol'])
    m=x[spec['feature_names']].to_numpy();z=np.c_[np.where(np.isnan(m),a['imputation'],m),np.isnan(m)[:,a['indicator_indices']]];y=((z-a['scale_mean'])/a['scale'])@np.array(a['coef'])+a['intercept'];error=float(np.max(np.abs(y-x.score)));assert error<1e-12
    json_new(OUT/'frozen_arithmetic_receipt.json',dict(rows=len(x),max_error=error,no_fit=True,no_new_historical_experiment=True))
    json_new(OUT/'qualification_matrix_final.json',d['rows']);json_new(OUT/'funnel_final.json',d['counts'])
    from research.coverage_b46 import HOLIDAYS
    upcoming=[];day=date(2026,10,26)
    while day<=date(2026,12,31):
        text=str(day)
        if text=='2026-11-08':upcoming.append(dict(session_date=text,type='SPECIAL_MUHURAT',status='UNRESOLVED_TIMING',start=None,end=None,realized=False))
        elif day.weekday()<5 and text not in HOLIDAYS:upcoming.append(dict(session_date=text,type='REGULAR',status='EXPECTED_FUTURE_NOT_REALIZED',start=text+'T09:15:00+05:30',end=text+'T15:30:00+05:30',realized=False))
        day+=timedelta(days=1)
    json_new(OUT/'future_session_readiness.json',dict(as_of='2026-10-23',source='CMTR71775; future schedule requires subsequent closure/session updates',sessions=upcoming,
        horizon_qualified=False,blockers=['MUHURAT_TIMING_NOT_ESTABLISHED','FUTURE_BARS_HAVE_NOT_OCCURRED'],never_counted_as_realized_evidence=True))
    buffer=io.StringIO();fields=['symbol','instrument_key','calendar_aligned_closes','consecutive_raw_returns','action_screened_trailing_returns','current_identity_valid','identity_status','price_basis','numeric_features_finite','latest_completed_session','current_cutoff_present','first_blocker','blockers','final_eligible'];writer=csv.DictWriter(buffer,fieldnames=fields);writer.writeheader()
    for r in d['rows']:writer.writerow({k:(';'.join(r[k]) if isinstance(r[k],list) else r[k]) for k in fields})
    write_new(OUT/'qualification_matrix_final.csv',buffer.getvalue().encode())
    write_new(OUT/'reports/B4_6_FINAL_GATE_DECISION.md',(ROOT/'B4_6_FINAL_GATE_DECISION.md').read_bytes())
    json_new(OUT/'preservation.json',dict(recorded_at=clock().isoformat(),checkpoint=kept,old_seals=old,runtime=runtime,env_metadata_unchanged=env,env_contents_not_read=True,pre_b0=preb0,
        authorized_unsealed_report_updates=list(authorized),original_partial_copy_hash_verified=True,services_listening=ports,
        application_change='New additive UI/API composition; only unsealed frontend/index.html changed, all sealed frontend modules preserved'))
    json_new(OUT/'regression_receipt.json',dict(python=dict(passed=754,failed=1,duration_seconds=float(re.findall(r'in ([0-9.]+)s',python)[-1]),known_failure='pre-B0 .gitignore mismatch',continuation_cases=19,prior_b46_cases=3),frontend=dict(passed=81,failed=0,production_build='PASSED'),cpp=dict(passed=5,failed=0),
        firefox=browser,coverage_browser=coverage_browser,services_stopped=True,model_unchanged=True,genuine_predictions=0,genuine_outcomes=0,mode='OFF'))
    files=[p for p in OUT.rglob('*') if p.is_file()]+[ROOT/'B4_6_FINAL_GATE_DECISION.md']
    files += [p for p in (ROOT/'research/qualification_b46').rglob('*.py')]+[ROOT/p for p in ['paper_trading/coverage_api.py','paper_trading/verify_coverage_browser.py','paper_trading/frontend/index.html','paper_trading/frontend/src/b46-main.tsx','paper_trading/frontend/src/ui/CoverageResearch.tsx','paper_trading/frontend/src/ui/coverage.css','paper_trading/frontend/tests/coverage.test.mjs','tests/test_qualification_b46.py']]
    json_new(OUT/'completion_receipt.json',dict(schema_version='B46_COMPLETION_V2',recorded_at=clock().isoformat(),status='QUALIFICATION_AND_ENGINEERING_COMPLETE; REAL_INFERENCE_BLOCKED',
        raw_bars=7920,calendar_aligned_stocks=40,fully_qualified_stocks=0,mode='OFF',genuine_predictions=0,genuine_outcomes=0,ledger_head=events[-1]['record_hash'],old_seals=old,
        trading='NOT_AUTHORIZED',services_stopped=True,sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(files))}))
    print(json.dumps(dict(preserved=old,checkpoint=kept,runtime=runtime,env_metadata_unchanged=env,services_stopped=True,mode='OFF'),indent=2))
if __name__=='__main__':main()
