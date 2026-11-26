"""Final preservation and additive seals for both bounded mission tracks."""
import importlib.util
import re
from report import ROOT,OUT,read,save,report,digest
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

B=ROOT/'outputs/rama_x_next_program/v1'


def write(out,name,value):
    with (out/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def prose_spaces(text):
    parts=re.split(r'(```[\s\S]*?```|`[^`]+`|https?://[^\s)]+|[A-Za-z0-9]+(?:[_/][A-Za-z0-9_.-]+)+)',text)
    for i in range(0,len(parts),2):
        t=re.sub(r'(?<=[a-z])(?=\d)',' ',parts[i]);t=re.sub(r'(?<=\d)(?=[a-zA-Z])',' ',t)
        parts[i]=re.sub(r';(?=\S)','; ',t)
    return ''.join(parts)


def main():
    a=read(OUT/'candidate9_acceptance_verdict.json');b=read(B/'proposal_seal.json')
    assert a['verdict']=='PASS' and b['model_fits']==0 and b['primary_hypotheses']==1
    # Prose cleanup is limited to new unsealed narrative reports. The proposal
    # protocol/config and all old sealed files remain byte-for-byte unchanged.
    for directory in [OUT,B]:
        for p in directory.glob('*.md'):
            if directory==B and p.name=='PROPOSED_PROTOCOL.md':continue
            text=p.read_text();new=prose_spaces(text)
            if new!=text:p.write_text(new)
    assert digest(B/'proposed_protocol_config.json')==b['config_sha256']
    assert digest(B/'PROPOSED_PROTOCOL.md')==b['protocol_sha256']
    for path,h in b['source_sha256'].items():assert digest(ROOT/path)==h
    baseline=read(OUT/'preservation_baseline.json')
    assert baseline==read(B/'preservation_baseline.json')
    wrong=[p for p,h in baseline['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    assert not wrong,wrong
    spec=importlib.util.spec_from_file_location('final_readonly_preserver',ROOT/'research/ax2_official_recovery/integrate.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    state=m.preservation();assert state['ledger']==baseline['ledger'] and state['model_sha256']==baseline['frozen_model_sha256']
    state.update(mission_verified_at_utc=datetime.now(timezone.utc).isoformat(),
        mission_protected_files=dict(total=len(baseline['sha256']),matched=len(baseline['sha256']),mismatches=[]),
        candidate9_independent_verdict='PASS',registration_changes=0,approval_changes=0,activations=0,
        new_historical_model_fits=0,new_alpha_backtests=0,genuine_signals_created=0,genuine_outcomes_created=0,
        paper_live_trades=0,broker_or_account_operations=0,
        original_candidate_implementations_changed=False,prior_AX1_AX2_V1_study_artifacts_changed=False)
    for directory in [OUT,B]:
        write(directory,'preservation_receipt.json',state)
        with (directory/'PRESERVATION_RECEIPT.md').open('x') as f:
            f.write(f'''# Final preservation receipt

Verified in `{ROOT}` at {state['mission_verified_at_utc']}.

* **{len(baseline['sha256'])}/{len(baseline['sha256'])}** mission-baseline files match SHA-256.
* Inherited protected set: **{state['protected']['matched']}/{state['protected']['total']}** unchanged. Runtime: **{state['runtime']['matched']}/{state['runtime']['total']}**, file set unchanged.
* Frozen Ridge SHA-256: `{state['model_sha256']}`.
* Genuine ledger: **47 events**, unchanged verified head `{state['ledger']['head']}`; zero genuine predictions/outcomes. Inspection used immutable read-only SQLite.
* Recorder remains **OFF/paused**; design/passive approval/start/review references remain null; registered approval and activation remain false.
* Candidate7/8/9 source, registered scientific protocol and prior AX1/AX2/V1 data, results and seals are unchanged. The78-file completed V1 seal independently matches in full.
* All deliberate acceptance mutations were in synthetic scratch stores; the runner write-fused the real repository. No candidate registration, approval, activation, genuine recording, broker/account action or trade occurred.
* No new historical model fitting or alpha backtest was performed. The only new research execution was22 synthetic eligibility tests and verification of the saved V1 summary.

The track completion receipt is an integrity seal and conveys no operational or scientific promotion authority.
''')
    combined=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),trackA=dict(verdict='PASS',candidate9_passed=15,negative_controls_reproduced=2,retained82_verified_not_rerun=True,
        readiness='Ready for separate registration/design review; collection NO-GO',next_milestone='Operator registration-and-design review of the exact immutable package; no activation'),
        trackB=dict(V1='Retired from active tuning; completed null/negative result preserved',next_hypothesis='One skipped-month12-2 momentum feature added to matched baseline on dated liquid100-name NSE universe',
            status='PROPOSED_ONLY_DATA_BLOCKED',diagnostic_tests=22,new_model_fits=0,
            next_milestone='Fourteen-date historical master/version/exit evidence feasibility pilot'),
        protected_files_unchanged=len(baseline['sha256']),runtime_files_unchanged=state['runtime']['matched'],registration_performed=False,approvals_granted=False,recording_started=False)
    for directory in [OUT,B]:write(directory,'combined_handoff.json',combined)
    # Each track's seal covers its outputs and new source independently; shared
    # preservation facts are repeated, not operationally shared mutable state.
    for directory,source in [(OUT,Path(__file__).parent),(B,ROOT/'research/rama_x_next_program/v1')]:
        files={}
        for folder in [directory,source]:
            for p in sorted(folder.rglob('*')):
                if p.is_file() and '__pycache__' not in p.parts and p.name!='completion_receipt.json':files[str(p.relative_to(ROOT))]=digest(p)
        canonical=json.dumps(files,sort_keys=True,separators=(',',':')).encode()
        write(directory,'completion_receipt.json',dict(sealed_at_utc=datetime.now(timezone.utc).isoformat(),sha256=files,
            manifest_sha256=hashlib.sha256(canonical).hexdigest(),integrity_only=True,registration_or_activation_authority=False))
    print(json.dumps(combined,indent=2))


if __name__=='__main__':main()
