"""New exclusive evidence workspace, original PDF preservation and source check."""
import hashlib
import json
import subprocess
from pathlib import Path

import httpx

from research.protocol_b49.registry import ROOT,OUT as B49,OLD as B48,read
from research.dividend_b47.checkpoint import compare,metadata
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import clock,Ledger
from research.prospective_b45.operator import DB

OUT=ROOT/'outputs/b4_9_1/v1'
URL='https://nsearchives.nseindia.com/content/circulars/CMTR76941.pdf'


def locate():
    found=[]
    for p in ROOT.glob('*.pdf'):
        text=subprocess.run(['pdftotext','-layout',str(p),'-'],capture_output=True,check=True,timeout=20).stdout.decode()
        if 'NSE/CMTR/76941' in text: found.append((p,text))
    if len(found)!=1: raise ValueError('Need exactly one root PDF with actual circular76941 content')
    return found[0]


def prepare():
    old=read(B49/'completion_receipt.json');before=read(B49/'before.json')
    assert not compare(old['sha256'])['mismatches'] and not compare(before['files'])['mismatches']
    if OUT.exists(): raise FileExistsError('Choose fresh output version;never overwrite evidence')
    original,text=locate();OUT.mkdir(parents=True,exist_ok=False)
    protected=before['files']|old['sha256']|{str((B49/'completion_receipt.json').relative_to(ROOT)):digest(B49/'completion_receipt.json'),original.name:digest(original)}
    runtime={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'paper_trading/runtime').iterdir() if p.is_file()}
    events=Ledger.readonly(DB).events()
    json_new(OUT/'before.json',dict(recorded_at=clock().isoformat(),files=protected,runtime=runtime,
        env_metadata=metadata(),env_contents_not_read=True,ledger_head=events[-1]['record_hash'],ledger_events=len(events)))
    info=subprocess.run(['pdfinfo',str(original)],capture_output=True,check=True,timeout=15).stdout.decode()
    assert 'Pages:           2' in info and 'Encrypted:       no' in info and 'October 19, 2026' in text and 'November 08, 2026' in text
    write_new(OUT/'local_circular_text.txt',text.encode());write_new(OUT/'local_pdfinfo.txt',info.encode())
    st=original.stat()
    receipt=dict(original_path=str(original),original_filename=original.name,sha256=digest(original),size_bytes=st.st_size,
        pdf_integrity='PDFINFO_AND_TWO_PAGE_TEXT_PARSE_PASSED',organization='National Stock Exchange of India Limited',
        segment='CAPITAL MARKET SEGMENT',identifier='NSE/CMTR/76941',circular_reference='149/2026',
        publication_date='2026-10-19',session_date='2026-11-08',source_url=URL,
        verification_time=clock().isoformat(),original_download_time=None,
        filesystem_mtime_not_download=st.st_mtime_ns,filesystem_ctime_not_download=st.st_ctime_ns,
        embedded_pdf_creation_not_download='2026-10-19T15:14:09+05:30',
        local_content_verified=True,independent_byte_authentication=False,
        official_web_extraction='Primary official PDF web extraction independently agrees with local reference,date,segment and table;not itself an exact-byte proof')
    attempt=dict(url=URL,started_at=clock().isoformat(),attempts=1,original_download_time=None)
    try:
        with httpx.Client(timeout=10,follow_redirects=False) as c:
            r=c.get(URL);attempt['http_status']=r.status_code
            if r.status_code==200 and len(r.content)<2_000_000 and r.content.startswith(b'%PDF'):
                write_new(OUT/'independent/CMTR76941.pdf',r.content)
                attempt['sha256']=hashlib.sha256(r.content).hexdigest()
                receipt['independent_byte_authentication']=attempt['sha256']==receipt['sha256']
                attempt['exact_match']=receipt['independent_byte_authentication']
    except httpx.HTTPError: attempt['status']='DIRECT_TIMEOUT_OR_UNAVAILABLE_NO_RETRY'
    attempt['finished_at']=clock().isoformat()
    receipt['independent_attempt']=attempt
    json_new(OUT/'circular_initial_receipt.json',receipt)
    print(json.dumps(dict(protected=len(protected),pdf=original.name,hash=receipt['sha256'],independent_bytes=receipt['independent_byte_authentication'])))


def browser_authenticate():
    """One ordinary Firefox HTTPS download, no credentials or access workaround."""
    import socket,tempfile,time
    from websockets.sync.client import connect
    from paper_trading.b2_browser import Browser
    folder=OUT/'official_browser';folder.mkdir(exist_ok=False)
    download=OUT/'independent_browser';download.mkdir(exist_ok=False)
    class Official(Browser):
        def __enter__(self):
            with socket.socket() as s:s.bind(('127.0.0.1',9251))
            self.profile=tempfile.TemporaryDirectory(prefix='b491-official-pdf-')
            prefs={'browser.download.folderList':2,'browser.download.dir':str(download),
                'browser.download.useDownloadDir':True,'pdfjs.disabled':True,
                'browser.helperApps.neverAsk.saveToDisk':'application/pdf,application/octet-stream'}
            write_new(Path(self.profile.name)/'user.js',(''.join('user_pref('+json.dumps(k)+','+json.dumps(v)+');\n' for k,v in prefs.items())).encode())
            self.log=(self.out/'firefox.log').open('x')
            self.process=subprocess.Popen(['firefox','--headless','--no-remote','--profile',self.profile.name,'--remote-debugging-port','9251','about:blank'],stdout=self.log,stderr=self.log)
            for _ in range(100):
                try:self.ws=connect('ws://127.0.0.1:9251/session',proxy=None,open_timeout=1,legacy=True);break
                except OSError:time.sleep(.1)
            self.capabilities=self.cmd('session.new',{'capabilities':{}})
            self.cmd('session.subscribe',{'events':['network.responseCompleted','network.fetchError']})
            self.context=self.cmd('browsingContext.create',{'type':'tab'})['context'];return self
    receipt=dict(source_url=URL,started_at=clock().isoformat(),normal_firefox=True,original_download_time=None,
                 original_user_profile_used=False,credentials_used=False,access_controls_bypassed=False)
    with Official(folder) as b:
        b.cmd('browsingContext.navigate',dict(context=b.context,url=URL,wait='none'))
        end=__import__('time').monotonic()+25;path=download/'CMTR76941.pdf'
        while __import__('time').monotonic()<end and (not path.is_file() or list(download.glob('*.part'))):
            __import__('time').sleep(.25)
        if path.is_file() and not list(download.glob('*.part')):
            original,_=locate(); receipt.update(independent_file=str(path.relative_to(ROOT)),sha256=digest(path),
                original_sha256=digest(original),exact_byte_match=digest(path)==digest(original))
        else:receipt.update(exact_byte_match=False,status='NORMAL_DOWNLOAD_NOT_COMPLETED_WITHIN25_SECONDS')
    receipt['verified_at']=clock().isoformat()
    json_new(OUT/'independent_browser_verification.json',receipt)
    print('Independent normal-browser PDF exact match:',receipt['exact_byte_match'])


if __name__=='__main__':
    import sys
    browser_authenticate() if sys.argv[1:] == ['browser'] else prepare()
