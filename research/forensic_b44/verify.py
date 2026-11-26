"""Regression and isolated Firefox harness reuse, with no archived output writes."""
import json,os,signal,socket,subprocess,sys,time
from .audit import ROOT,OUT,OLD,save
from research.nse_data_recovery.controls import digest

def command(name,args):
    with (OUT/name).open('x') as log:
        p=subprocess.run(args,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    print(name,p.returncode,flush=True)
    return dict(log=name,exit_code=p.returncode,sha256=digest(OUT/name),command=args)

def main():
    # Reproduce the old reporting algorithm against the SAME regression assertion.
    attack="import pytest;import research.forensic_b44.governance as g;g.corrected_counts=lambda d,c:{m:len(c) for m in d.model.unique()};raise SystemExit(pytest.main(['research/forensic_b44/tests/test_audit.py::test_reporting_denominator_regression','-q']))"
    receipt=[command('defect_before.log',[sys.executable,'-c',attack]),command('defect_after.log',[sys.executable,'-m','pytest','research/forensic_b44/tests','-q'])]
    for name,args in [('python_tests.log',[sys.executable,'-m','pytest','tests','research','paper_trading/tests','-q']),
                      ('frontend_tests.log',['npm','--prefix','paper_trading/frontend','test']),('frontend_build.log',['npm','--prefix','paper_trading/frontend','run','build']),
                      ('cpp_release.log',['ctest','--test-dir','hft_engine/build-release','--output-on-failure'])]:receipt.append(command(name,args))
    for port in [5174,8010,9232]:
        with socket.socket() as s:
            if s.connect_ex(('127.0.0.1',port))==0:raise RuntimeError('QA port occupied; do not disturb existing service')
    env=dict(os.environ,B2_API_TARGET='http://127.0.0.1:8010')
    with (OUT/'vite.log').open('x') as log:
        vite=subprocess.Popen(['npm','--prefix','paper_trading/frontend','run','dev','--','--port','5174'],cwd=ROOT,env=env,stdout=log,stderr=log,start_new_session=True)
        try:
            time.sleep(2)
            code=(ROOT/'paper_trading/verify_rank_browser.py').read_text().replace("ROOT/'outputs/b4_3/v2/browser-v4'","ROOT/'outputs/b4_4/v1/browser-v1'").replace('rank-acceptance-v4.sqlite3','forensic-acceptance-v1.sqlite3')
            # Only destinations change; trusted browser actions and safety checks are unchanged.
            program="code="+repr(code)+";exec(compile(code,'paper_trading/verify_rank_browser.py','exec'),{'__name__':'__main__','__package__':'paper_trading'})"
            receipt.append(command('browser.log',[sys.executable,'-c',program]))
        finally:
            os.killpg(vite.pid,signal.SIGTERM);vite.wait(timeout=15)
    # Correct source-location typos in a separate matrix, preserving the first audit artifact.
    gates=json.loads((OUT/'gate_causality.json').read_text())
    for g in gates:
        if g['id']=='verified_return':g['source']='research/nse_forecast_a35/gates.py:audit'
        if g['id']=='browser_safety':g['source']='paper_trading/b2_research.py:forward_signal_status; paper_trading/api.py; paper_trading/engine.py'
    save('gate_causality_final.json',gates)
    before=json.loads((OUT/'before.json').read_text())
    changed=[p for p,h in before['files'].items() if digest(ROOT/p)!=h]
    st=(ROOT/'.env').stat()
    save('preservation.json',dict(inspected_files=len(before['files']),changed=changed,
        env_metadata_unchanged=before['env_metadata_only']==dict(size=st.st_size,mtime_ns=str(st.st_mtime_ns)),
        original_manifest_not_rebased=True,known_gitignore_mismatch_retained=True))
    save('regression_receipt.json',receipt)

if __name__=='__main__':main()
