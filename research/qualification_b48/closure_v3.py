"""B4.8 V3: bounded official-source checks and separate scoped review.

No credentials, accounts, models, old evidence or ledger writes. This is not
an activation interface and does not rewrite the sealed B48 processing rules.
"""
import base64
import csv
import hashlib
import io
import json
import re
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from websockets.sync.client import connect

from paper_trading.b3_config import ROOT
from research.dividend_b47.checkpoint import compare, metadata
from research.nse_data_recovery.controls import digest, json_new, write_new
from research.prospective_b45.ledger import clock
from .manual import candidates, csv_rows

PRIOR = ROOT / 'outputs/b4_8/manual_intake_v2'
BASE = ROOT / 'outputs/b4_8/v1'
OUT = ROOT / 'outputs/b4_8/provenance_closure_v3'
PAGES = [
    ('actions', 'https://www.nseindia.com/companies-listing/corporate-filings-actions'),
    ('reports', 'https://www.nseindia.com/all-reports#cr_equity_archives'),
    ('securities', 'https://www.nseindia.com/static/market-data/securities-available-for-trading'),
]


def read(path):
    return json.loads(Path(path).read_text())


def prepare():
    old = read(PRIOR / 'completion_receipt.json')
    b = read(PRIOR / 'before.json')
    assert not compare(old['sha256'])['mismatches'] and not compare(b['files'])['mismatches']
    OUT.mkdir(parents=True, exist_ok=False)
    files = {**b['files'], **old['sha256'], str((PRIOR / 'completion_receipt.json').relative_to(ROOT)): digest(PRIOR / 'completion_receipt.json')}
    files.update({p.name: digest(p) for p in candidates()})
    runtime = {str(p.relative_to(ROOT)): digest(p) for p in (ROOT / 'paper_trading/runtime').iterdir() if p.is_file()}
    json_new(OUT / 'before.json', dict(recorded_at=clock().isoformat(), files=files, runtime=runtime,
                                      env_metadata=metadata(), secrets_not_read=True,
                                      prior_v2_seal=compare(old['sha256'])))
    targets = read(PRIOR / 'exact_missing_evidence_checklist.json')[0]['exact_existing_files']
    for t in targets:
        assert digest(ROOT / t['filename']) == t['sha256']
        n = t['filename']
        t['absolute_path'] = str(ROOT / n)
        if n.startswith('BhavCopy'):
            date = re.search(r'(\d{8})', n)[1]
            t.update(report='CM-UDiFF Common Bhavcopy Final (zip)', report_date=date[:4]+'-'+date[4:6]+'-'+date[6:],
                     source_page=PAGES[1][1], candidate_url='https://nsearchives.nseindia.com/content/cm/' + n.replace(' (1)', ''),
                     url_status='CANDIDATE_TEMPLATE_NOT_A_VERIFIED_DOWNLOAD_SELECTION')
        elif n.endswith('.gz'):
            date = re.search(r'(\d{8})', n)[1]
            t.update(report='CM - MII - Security File (.gz) (NSE Listed securities)', report_date=date[4:]+'-'+date[2:4]+'-'+date[:2],
                     source_page=PAGES[1][1], candidate_url='https://nsearchives.nseindia.com/content/cm/'+n,
                     url_status='CANDIDATE_TEMPLATE_NOT_A_VERIFIED_DOWNLOAD_SELECTION')
        elif n.startswith('CF-CA'):
            t.update(report='Corporate Actions: Equities, all company/purpose filters, custom range', report_date=['2026-01-16','2026-10-23'],
                     source_page=PAGES[0][1], candidate_url=None, url_status='CURRENT_FILTERED_EXPORT_REQUIRED_NO_STATIC_URL_ASSERTED')
        else:
            t.update(report={'EQUITY_L.csv':'Securities available for Equity segment (.csv)', 'namechange.csv':'Changes in Company Names (.csv)', 'symbolchange.csv':'Changes in Symbols (.csv)'}[n],
                     report_date=None, source_page=PAGES[2][1],
                     candidate_url='https://nsearchives.nseindia.com/content/equities/'+n,
                     url_status='OFFICIAL_PAGE_LINK_PENDING_CURRENT_OBSERVATION')
    json_new(OUT / 'existing_file_source_plan.json', targets)
    json_new(OUT / 'bounded_work_plan.json', dict(
        recorded_at=clock().isoformat(), normal_browser_pages=3, browser_page_wait_seconds=18,
        direct_archive_probe_maximum=2, one_attempt_per_url=True,
        direct_timeout_seconds=10, no_retry_after_two_access_failures=True,
        maximum_new_exports=1, export_scope='Only1856-row-scale official action evidence, not a new daily history panel',
        no_access_control_bypass=True, no_credential_reads=True,
        no_provider_history_or_live_calls=True, no_account_or_ledger_writes=True,
        source_identity_price_action_gates_unchanged=True,
        output_version='B48_PROVENANCE_CLOSURE_V3'))
    print(json.dumps(dict(protected=len(files), runtime=len(runtime), targets=len(targets))))


def browser():
    """Real unmodified Firefox, new profile. No UA/cookie/proxy impersonation."""
    folder = OUT / 'official_browser'; folder.mkdir(exist_ok=False)
    with socket.socket() as s:
        s.bind(('127.0.0.1', 9234))
    receipt = []
    with tempfile.TemporaryDirectory(prefix='b48-nse-source-v3-') as profile, (folder/'firefox.log').open('x') as log:
        process = subprocess.Popen(['firefox', '--headless', '--no-remote', '--profile', profile,
                                    '--remote-debugging-port', '9234', 'about:blank'], stdout=log, stderr=log)
        ws = None; sequence = 0
        def cmd(method, params):
            nonlocal sequence
            sequence += 1
            ws.send(json.dumps(dict(id=sequence, method=method, params=params)))
            while True:
                r = json.loads(ws.recv(timeout=25))
                if r.get('id') == sequence:
                    if r.get('type') == 'error':
                        raise ValueError(r.get('error', 'browser error'))
                    return r['result']
        try:
            for _ in range(100):
                try:
                    ws = connect('ws://127.0.0.1:9234/session', proxy=None, open_timeout=1, legacy=True)
                    break
                except OSError:
                    time.sleep(.1)
            if ws is None:
                raise ValueError('Firefox unavailable')
            caps = cmd('session.new', {'capabilities': {}})
            context = cmd('browsingContext.create', {'type': 'tab'})['context']
            cmd('browsingContext.setViewport', dict(context=context, viewport=dict(width=1440,height=1000)))
            def js(expr):
                r = cmd('script.evaluate', dict(expression=expr, target={'context': context}, awaitPromise=True))
                if r.get('type') == 'exception':
                    raise ValueError('Browser evaluation unavailable during navigation')
                return r['result'].get('value')
            for name,url in PAGES:
                item = dict(page=name, requested_url=url, started_at=clock().isoformat(), normal_firefox=True,
                            credentials_used=False, filter_settings_observed=False, successful_export=False)
                try:
                    cmd('browsingContext.navigate', dict(context=context, url=url, wait='none'))
                    end = time.monotonic()+18
                    text = ''
                    while time.monotonic() < end:
                        try:
                            text = js('document.body?.innerText||""') or ''
                            if js('document.readyState') == 'complete' and len(text)>100:
                                break
                        except ValueError:
                            pass
                        time.sleep(.25)
                    item['observed_at'] = clock().isoformat()
                    item['location'] = js('location.href')
                    item['title'] = js('document.title')
                    item['ready_state'] = js('document.readyState')
                    controls = js("JSON.stringify([...document.querySelectorAll('input,select,button')].map(e=>({tag:e.tagName,id:e.id,name:e.name,type:e.type,value:e.type==='password'?null:e.value,text:e.tagName==='SELECT'?[...e.options].map(o=>({text:o.text,value:o.value})):e.innerText?.slice(0,120)})))")
                    links = js("JSON.stringify([...document.querySelectorAll('a[href]')].filter(e=>{try{return new URL(e.href).hostname==='nsearchives.nseindia.com'}catch{return false}}).map(e=>({text:e.innerText.trim(),url:e.href})))")
                    item.update(content_bytes=len(text.encode()), controls_file=name+'_controls.json', links_file=name+'_links.json',
                                status='OFFICIAL_INTERFACE_VISIBLE_NOT_YET_FILTER_VERIFIED' if len(text)>500 and 'Corporate Actions' in text and name=='actions' else 'PAGE_OBSERVED_NOT_SOURCE_AUTHENTICATION')
                    write_new(folder/(name+'_visible_text.txt'), text.encode())
                    write_new(folder/(name+'_controls.json'), (controls or '[]').encode())
                    write_new(folder/(name+'_links.json'), (links or '[]').encode())
                    screenshot = cmd('browsingContext.captureScreenshot',dict(context=context,origin='viewport'))['data']
                    write_new(folder/(name+'.png'),base64.b64decode(screenshot))
                    if 'Access Denied' in text or 'access denied' in text:
                        item['status']='ACCESS_DENIED_NO_BYPASS'
                    elif item['location']=='about:blank' or len(text)<100:
                        item['status']='NAVIGATION_TIMEOUT_OR_EMPTY_NO_FILTER_EVIDENCE'
                    print(name,item['status'],flush=True)
                except (ValueError, OSError, TimeoutError):
                    item.update(status='BROWSER_NAVIGATION_OR_CAPTURE_FAILED', observed_at=clock().isoformat())
                receipt.append(item)
            json_new(OUT/'official_browser_receipt.json',dict(
                browser=caps.get('capabilities',{}).get('browserName'),
                version=caps.get('capabilities',{}).get('browserVersion'),
                actual_headless_firefox=True, original_user_profile_accessed=False,
                no_headers_cookies_or_credentials_saved=True, pages=receipt,
                no_filter_configuration_claimed_without_observation=True))
            cmd('session.end',{})
        finally:
            if ws:
                ws.close()
            if process.poll() is None:
                process.terminate();process.wait(timeout=15)


def direct():
    """One ordinary attempt each for two existing official archive candidates."""
    targets = read(OUT/'existing_file_source_plan.json')
    receipts=[]
    for t in [targets[0],targets[3]]:
        item=dict(filename=t['filename'], requested_url=t['candidate_url'],
                  url_status=t['url_status'], started_at=clock().isoformat(), attempts=1,
                  original_download_time=None, status='NOT_AUTHENTICATED')
        try:
            with httpx.Client(timeout=10,follow_redirects=False) as client:
                with client.stream('GET',t['candidate_url']) as response:
                    item['http_status']=response.status_code
                    if response.status_code==200:
                        chunks=[];size=0
                        for chunk in response.iter_bytes():
                            size+=len(chunk)
                            if size>8_000_000:raise ValueError('verification byte budget')
                            chunks.append(chunk)
                        raw=b''.join(chunks);h=hashlib.sha256(raw).hexdigest()
                        copy=OUT/'independent_copies'/t['filename'];write_new(copy,raw)
                        item.update(independent_copy=str(copy.relative_to(ROOT)),received_sha256=h,
                                    local_sha256=t['sha256'],exact_byte_match=h==t['sha256'],
                                    status='INDEPENDENTLY_AUTHENTICATED_AT_NEW_VERIFICATION_TIME' if h==t['sha256'] else 'DIFFERENT_RECEIVED_BYTES_NOT_AUTHENTICATED')
                    else:item['status']='HTTP_'+str(response.status_code)+'_NO_BYPASS'
        except (httpx.HTTPError,ValueError):
            item['status']='ORDINARY_GET_TIMED_OUT_OR_TRANSFER_LIMIT_NO_RETRY'
        item['verification_time']=clock().isoformat();receipts.append(item)
        print(t['filename'],item['status'],flush=True);time.sleep(.5)
    json_new(OUT/'independent_verification_receipt.json',receipts)


def focused_browser():
    """Inspect normal filter controls and click verified official CSV links.

    Download-location preferences affect only our new temporary profile. No
    security, browser-identity or anti-bot settings are changed.
    """
    from paper_trading.b2_browser import Browser
    folder=OUT/'focused_browser';folder.mkdir(exist_ok=False)
    downloads=OUT/'independent_copies/browser';downloads.mkdir(parents=True,exist_ok=False)
    class PublicBrowser(Browser):
        def __enter__(self):
            with socket.socket() as s:s.bind(('127.0.0.1',9232))
            self.profile=tempfile.TemporaryDirectory(prefix='b48-nse-filter-v3-')
            prefs={'browser.download.folderList':2,'browser.download.dir':str(downloads),
                   'browser.download.useDownloadDir':True,
                   'browser.helperApps.neverAsk.saveToDisk':'text/csv,application/csv,application/octet-stream,application/gzip,application/zip'}
            write_new(Path(self.profile.name)/'user.js',(''.join('user_pref('+json.dumps(k)+','+json.dumps(v)+');\n' for k,v in prefs.items())).encode())
            self.log=(self.out/'firefox.log').open('x')
            self.process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',self.profile.name,'--remote-debugging-port','9232','about:blank'],stdout=self.log,stderr=self.log)
            for _ in range(100):
                try:self.ws=connect('ws://127.0.0.1:9232/session',proxy=None,open_timeout=1,legacy=True);break
                except OSError:time.sleep(.1)
            self.capabilities=self.cmd('session.new',{'capabilities':{}})
            self.context=self.cmd('browsingContext.create',{'type':'tab'})['context'];self.viewport(1440,1000)
            return self
    receipts=[]
    with PublicBrowser(folder) as b:
        def navigate(url):
            b.cmd('browsingContext.navigate',dict(context=b.context,url=url,wait='complete'))
        def save_state(name):
            values=json.loads(b.js("JSON.stringify({url:location.href,title:document.title,inputs:[...document.querySelectorAll('input,select')].filter(e=>e.getClientRects().length).map(e=>({html:e.outerHTML,parent:e.parentElement.outerHTML.slice(0,1400)})),tableRows:[...document.querySelectorAll('table')].map(t=>({id:t.id,text:t.innerText.slice(0,16000)}))})"))
            json_new(folder/(name+'.json'),dict(observed_at=clock().isoformat(),**values))
            write_new(folder/(name+'.txt'),(b.js('document.body.innerText') or '').encode())
            b.screenshot(name+'.png')
            return values
        navigate(PAGES[0][1]);time.sleep(3)
        start=save_state('actions_initial')
        custom="[...document.querySelectorAll('a,button')].find(e=>e.getClientRects().length&&e.textContent.trim()==='Custom')"
        if b.js('!!('+custom+')'):
            b.click(custom);time.sleep(.3)
        selected=save_state('actions_custom_control')
        print('ACTIONS_VISIBLE_CONTROLS',json.dumps([v['html'] for v in selected['inputs'] if 'Select Date' in v['html'] or 'date' in v['html'].lower()]),flush=True)
        # Inspect only: field identifiers/datepicker read-only state must be
        # known before any asserted date-filter operation or successful export.
        receipts.append(dict(kind='ACTION_CONTROLS_INSPECTED',observed_at=clock().isoformat(),
                             custom_clicked=b.js('!!('+custom+')'),date_range_verified=False,
                             export_obtained=False))
        navigate(PAGES[2][1]);time.sleep(1)
        targets=[t for t in read(OUT/'existing_file_source_plan.json') if t['filename'] in ['EQUITY_L.csv','namechange.csv','symbolchange.csv']]
        for t in targets:
            url=t['candidate_url'];anchor="[...document.querySelectorAll('a[href]')].find(e=>e.href==="+json.dumps(url)+")"
            r=dict(filename=t['filename'],source_page=PAGES[2][1],observed_url=url,
                   requested_at=clock().isoformat(),normal_anchor_click=True,original_download_time=None)
            if not b.js('!!('+anchor+')'):
                r['status']='OFFICIAL_ANCHOR_NOT_FOUND';receipts.append(r);break
            b.click(anchor)
            end=time.monotonic()+15;path=downloads/t['filename']
            while time.monotonic()<end and (not path.is_file() or list(downloads.glob('*.part'))):time.sleep(.25)
            if path.is_file() and not list(downloads.glob('*.part')):
                h=digest(path);r.update(status='INDEPENDENTLY_AUTHENTICATED_AT_NEW_VERIFICATION_TIME' if h==t['sha256'] else 'DIFFERENT_BYTES_REVIEW_REQUIRED',
                                       independent_copy=str(path.relative_to(ROOT)),received_sha256=h,local_sha256=t['sha256'],exact_byte_match=h==t['sha256'])
            else:r['status']='NORMAL_DOWNLOAD_DID_NOT_COMPLETE_WITHIN15_SECONDS_NO_BYPASS'
            r['verification_time']=clock().isoformat();receipts.append(r)
            print(t['filename'],r['status'],flush=True)
            if not r.get('exact_byte_match'):break
        json_new(OUT/'focused_browser_receipt.json',dict(actual_firefox=True,receipts=receipts,
                                                       saved_originals_untouched=True,no_api_parameter_forging=True))


def interactive_browser():
    """Short-lived trusted-control workstation; stdin is our bounded operator.

    Only standard pointer/key actions, DOM observations and official-source
    navigation are available. No page response text is ever executed as code.
    """
    import sys
    from paper_trading.b2_browser import Browser
    folder=OUT/'verified_selection_browser_v3';folder.mkdir(exist_ok=False)
    download=OUT/'independent_copies/selection_v3';download.mkdir(parents=True,exist_ok=False)
    class Workstation(Browser):
        def __enter__(self):
            with socket.socket() as s:s.bind(('127.0.0.1',9236))
            self.profile=tempfile.TemporaryDirectory(prefix='b48-normal-nse-selection-')
            prefs={'browser.download.folderList':2,'browser.download.dir':str(download),
                   'browser.download.useDownloadDir':True,
                   'browser.helperApps.neverAsk.saveToDisk':'text/csv,application/csv,application/octet-stream,application/gzip,application/zip'}
            write_new(Path(self.profile.name)/'user.js',(''.join('user_pref('+json.dumps(k)+','+json.dumps(v)+');\n' for k,v in prefs.items())).encode())
            self.log=(self.out/'firefox.log').open('x')
            self.process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',self.profile.name,'--remote-debugging-port','9236','about:blank'],stdout=self.log,stderr=self.log)
            for _ in range(100):
                try:self.ws=connect('ws://127.0.0.1:9236/session',proxy=None,open_timeout=1,legacy=True);break
                except OSError:time.sleep(.1)
            self.capabilities=self.cmd('session.new',{'capabilities':{}})
            self.context=self.cmd('browsingContext.create',{'type':'tab'})['context'];self.viewport(1440,1800)
            return self
    journal=[]
    with Workstation(folder) as b:
        print('READY_NORMAL_NSE_WORKSTATION',flush=True)
        for line in sys.stdin:
            request=json.loads(line);op=request['op'];record=dict(observed_at=clock().isoformat(),operation=op)
            try:
                if op=='navigate':
                    url=request['url'];u=urlsplit(url)
                    if u.scheme!='https' or u.hostname not in {'www.nseindia.com','nsearchives.nseindia.com'}:raise ValueError('Only official sources')
                    b.cmd('browsingContext.navigate',dict(context=b.context,url=url,wait='complete'))
                    record['url']=url;result=b.js('document.title')
                elif op=='click':b.click(request['expression']);result='NORMAL_POINTER_CLICK'
                elif op=='press':b.press(request['keys']);result='NORMAL_KEYBOARD_INPUT'
                elif op=='read':result=b.js(request['expression'])
                elif op=='snapshot':
                    name=request['name']
                    if not re.fullmatch('[a-z0-9_-]+',name):raise ValueError('safe new snapshot name')
                    b.screenshot(name+'.png')
                    value=dict(observed_at=clock().isoformat(),url=b.js('location.href'),title=b.js('document.title'),body=b.js('document.body.innerText'),
                               visible_controls=json.loads(b.js("JSON.stringify([...document.querySelectorAll('input,select')].filter(e=>e.getClientRects().length).map(e=>({html:e.outerHTML,value:e.value})))")))
                    json_new(folder/(name+'.json'),value);result=dict(snapshot=name,observed_at=value['observed_at'])
                elif op=='files':result=[dict(name=p.name,size=p.stat().st_size,sha256=digest(p)) for p in download.iterdir() if p.is_file() and not p.name.endswith('.part')]
                elif op=='finish':break
                else:raise ValueError('unsupported operator action')
                record['status']='OBSERVED';journal.append(record);print(json.dumps(dict(op=op,result=result)),flush=True)
            except (ValueError,OSError,RuntimeError,TimeoutError) as e:
                record['status']=type(e).__name__;journal.append(record);print(json.dumps(dict(op=op,error=type(e).__name__)),flush=True)
    json_new(OUT/'verified_selection_operator_journal_v3.json',journal)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['prepare','browser','direct','focused','interactive']);args=p.parse_args()
    {'prepare':prepare,'browser':browser,'direct':direct,'focused':focused_browser,'interactive':interactive_browser}[args.command]()
