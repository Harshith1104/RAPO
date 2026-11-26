"""Explicit outside-session addendum. No quotes, orders, scheduling or UI changes."""
import json,sys,hashlib
from datetime import datetime,timezone
from zoneinfo import ZoneInfo
import httpx
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from paper_trading.b3_connectivity import STATUS_URL,http_failure
from paper_trading.paper_strategy_bridge import bindings,strategy_window,calculate
from research.rama_live_paper_operational_readiness.v1.audit import account_snapshot
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha
OUT=ROOT/'outputs/rama_live_paper_operational_readiness/v2'
PRIOR=ROOT/'outputs/rama_live_paper_operational_readiness/v1'
def now():return datetime.now(timezone.utc)
def save(name,data):
    with (OUT/name).open('x') as f:json.dump(data,f,indent=2);f.write('\n')
def protected():
    baseline=read(PRIOR/'preservation_baseline.json');seal=PRIOR/'completion_receipt.json'
    hashes=baseline['sha256']|read(seal)['sha256']
    hashes[str(seal.relative_to(ROOT))]=sha(seal)
    for p,h in hashes.items():
        if sha(ROOT/p)!=h:raise ValueError('PROTECTED_BYTES_CHANGED:'+p)
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in baseline['env_metadata'].items()):raise ValueError('ENV_METADATA_CHANGED')
    return hashes
def session_status(settings,*,client_factory=httpx.Client):
    """One authenticated GET, no redirects/retries, fixed sanitized output."""
    silence_upstream_logs()
    r=dict(checked_at=now().isoformat(),source_url=STATUS_URL,authentication='NOT_ATTEMPTED',
        exchange_status='UNKNOWN',session_independently_confirmed=False,http_requests=0,
        quote_observations=0,eligible_quotes=0,websocket_connections=0,requested_keys=[],retries=0)
    if not settings.enabled or not settings.token or settings.error:return r|dict(error='AUTHORIZED_SETTINGS_UNAVAILABLE')
    try:
        with client_factory(timeout=httpx.Timeout(8.0),follow_redirects=False) as c:
            r['http_requests']=1
            response=c.get(STATUS_URL,headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'})
            r['http_status']=response.status_code
            if response.status_code!=200:return r|dict(error=http_failure(response.status_code))
            body=response.json()
            if body.get('status')!='success' or not isinstance(body.get('data'),dict):return r|dict(error='INVALID_STATUS_RESPONSE')
            status=body['data'].get('status')
            r.update(authentication='SUCCESS',exchange_status=status if status in ['NORMAL_OPEN','NORMAL_CLOSE','PRE_OPEN_START','PRE_OPEN_END','CLOSING_START','CLOSING_END'] else 'UNKNOWN',
                session_independently_confirmed=status=='NORMAL_OPEN',received_at=now().isoformat())
    except Exception:r['error']='STATUS_REQUEST_FAILED'
    return r
def admission(target,receipt,at):
    reasons=strategy_window(target,at)
    if not receipt.get('session_independently_confirmed'):reasons.append('NSE_CONTINUOUS_SESSION_NOT_CONFIRMED')
    if receipt.get('authentication')!='SUCCESS':reasons.append('CURRENT_PROVIDER_AUTHENTICATION_UNVERIFIED')
    return sorted(set(reasons))
def main():
    # Never overwrite an earlier verification or make accidental repeated GETs.
    if (OUT/'provider_session_receipt.json').exists():raise ValueError('ADDITIVE_RUN_ALREADY_EXISTS')
    hashes=protected();save('entry_preservation.json',dict(sha256=hashes))
    b=bindings();silence_upstream_logs();receipt=session_status(load_settings());save('provider_session_receipt.json',receipt)
    at=now();a=account_snapshot(ROOT/'paper_trading/runtime/b0-authorized.sqlite3');save('account_snapshot.json',a)
    results={}
    for sid in ['S1','S2']:
        t=b['strategies'][sid];reasons=admission(t,receipt,at)
        # This run is expressly outside the intended session. Do not subscribe
        # just to collect stale observations or replay yesterday's quotes.
        if not reasons:raise ValueError('ELIGIBLE_SESSION_REQUIRES_SEPARATE_BOUNDED_CONNECTED_QUOTE_REVIEW')
        result=calculate(t,{},a,at,session_reasons=reasons)
        assert result['after'] is None and not result['orders'] and not result['executable']
        result['current_identity_verification']='NOT_REFRESHED_OUTSIDE_ELIGIBLE_SESSION'
        result['last_trade_freshness']='NOT_ASSESSED_NO_NEW_QUOTES'
        results[sid]=result
    save('preview_verdicts.json',dict(evaluated_at=at.isoformat(),local_time=at.astimezone(ZoneInfo('Asia/Kolkata')).isoformat(),
        status='BLOCKED',strategies=results,provider_observations_this_run=0,eligible_quotes_this_run=0,
        previous_15_observations_replayed=False,execution_authority='DISABLED',virtual_orders=0,brokerage_orders=0))
    print(json.dumps(dict(status='BLOCKED',session=receipt['exchange_status'],authentication=receipt['authentication'],
        quote_observations=0,eligible_quotes=0,reasons=results['S1']['reasons'],account_holdings=a['holdings'])))
def finalize():
    import xml.etree.ElementTree as ET
    hashes=protected();assert hashes==read(OUT/'entry_preservation.json')['sha256']
    prior=read(PRIOR/'preservation_receipt.json');r=read(OUT/'provider_session_receipt.json');a=read(OUT/'account_snapshot.json');v=read(OUT/'preview_verdicts.json')
    suite=ET.parse(OUT/'tests.xml').getroot().find('testsuite');assert int(suite.get('failures'))==int(suite.get('errors'))==0
    tests=int(suite.get('tests'));assert tests>=80
    save('preservation_receipt.json',dict(status='PASS',protected_files=len(hashes),runtime_files=prior['runtime_files'],
        ledger=prior['ledger'],recorder=prior['recorder'],candidate9=prior['candidate9'],approvals_unchanged=True,
        account_sha256=sha(ROOT/a['account_file']),account_unchanged=sha(ROOT/a['account_file'])==a['sha256'],
        credentials_read=True,credentials_modified=False,credentials_exported=False,
        http_requests=r['http_requests'],websockets=0,new_quotes=0,model_fits=0,new_inference=0,
        genuine_writes=0,virtual_orders=0,brokerage_orders=0,scheduling=False,unattended_collection=False))
    assert sha(ROOT/a['account_file'])==a['sha256']
    text=f'''# BLOCKED — outside the intended NSE session; no live-quote verification claimed

Actual evaluation: **{v['evaluated_at']}** (**{v['local_time']}** local). One explicitly initiated authenticated NSE-status GET returned HTTP **{r.get('http_status','not received')}**, authentication **{r['authentication']}**, exchange status **{r['exchange_status']}**. Status errors, if any: `{r.get('error','none')}`. This is 1 November, before the frozen targets' intended **2 November 2026** session. This run did not wait, schedule, poll or monitor for an opening.

**New Upstox price observations: 0. Eligible individual quotes: 0 admitted (not measured from new quotes). Quote keys subscribed: 0. WebSocket connections: 0.** Live-session verification was not performed because the session/target prerequisites failed. The previous 15 observations remain historical evidence and were not replayed. Current individual identities, last trades and freshness were not re-certified; a successful status authentication is not quote eligibility.

Saved S1/S2 artifacts, model/source hashes, exact weights, inference/solve times and 30 October cutoff were revalidated through existing bindings. The targets remain bound to their intended 2 November session, not usable today and not promoted to unrelated later sessions. The existing intended-day 09:15–15:30 IST review window and independent provider/source/freshness guards remain unchanged. Both previews return **BLOCKED**, no quantities, no projected cash/fees/exposures and no executable proposal. Exact reasons: `{v['strategies']['S1']['reasons']}`.

The actual isolated AUTHORIZED_LIVE account was read immutably without initialization/reset or writes: initialized **{a['initialized']}**, epoch **{a['epoch']}**, revision **{a['revision']}**, cash/available **₹{a['available_paise']/100:,.2f}**, fees **{a['fee_bps']} bps**, holdings **{a['holdings']}**. One historical order remains unchanged. APOLLOHOSP is outside the frozen target universe. No sale, liquidation, share-unit adjustment, valuation using cost basis, synthetic mark or portfolio reset was inferred. Total NAV/current holdings valuation stays unqualified. A compatible independently reviewed account/holding policy and valid current valuation remain necessary; no account change is authorized here.

**{tests} focused Python tests passed**, zero failures: existing operational/proposal/API safeguards plus new authenticated-status and session-gate cases. Positive quote/confirmation cases are isolated synthetic fixtures only. They test the reviewed dry confirmation/settlement contract and disabled order paths; no user-account order endpoint was invoked. This is not a certification of enabled settlement. No frontend or UI change was made, so no browser/build repetition was necessary.

Preservation: **{len(hashes):,} inherited protected files and {prior['runtime_files']} runtime files unchanged**, including prior reports/seals, frozen models, current target artifacts and account bytes. Genuine ledger **47 events**, head `{prior['ledger']['head']}`, zero genuine predictions/outcomes; recorder OFF, candidate 9 inactive, registration/approvals unchanged. Credentials were read only by the secure backend loader for the single status check and were not modified, displayed or exported. **New virtual orders 0; brokerage orders 0; genuine writes 0; fits/inference 0; unattended collection 0.**

Remaining requirements: an explicitly initiated check during the valid intended NSE continuous session, fresh authenticated identity-matched quotes, compatible account holdings/valuation, all unchanged cash/concentration/20% distance guards, and separate explicit authorization plus reviewed connected quote/confirmation/virtual settlement integration before any execution. No automatic follow-up was installed. S3/S4 remain separately blocked. This additive v2 report preserves every v1 file and does not change the website's dated verification snapshot.
'''
    with (OUT/'FINAL_VERIFICATION_REPORT.md').open('x') as f:f.write(text)
    files={str(p.relative_to(ROOT)):sha(p) for p in OUT.rglob('*') if p.is_file() and p.name not in ['completion_receipt.json','finalization.log']}
    for name in ['verify_session.py','test_session.py']:
        p=ROOT/'research/rama_live_paper_operational_readiness/v2'/name;files[str(p.relative_to(ROOT))]=sha(p)
    save('completion_receipt.json',dict(sealed_at=now().isoformat(),sha256=files,execution_authority='DISABLED'))
    print(json.dumps(dict(status='PASS',protected_files=len(hashes),python_tests_passed=tests,quote_observations=0,orders=0)))
if __name__=='__main__':finalize() if '--finalize' in sys.argv else main()
