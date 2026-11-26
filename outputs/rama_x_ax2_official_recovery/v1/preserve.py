"""Read-only preservation checks; additive, exclusive evidence writes only."""
import hashlib
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
DATA = ROOT/'research_data/rama_x_ax2_official_recovery/v1'

def digest(p):
    h = hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()

def save(p, value):
    with p.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')

def verifier():
    p = ROOT/'outputs/rama_rank_candidate8_acceptance/v1/finish_acceptance.py'
    spec = importlib.util.spec_from_file_location('sealed_readonly_preservation', p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.preservation

def check(b):
    result = verifier()(b)
    p = ROOT/'outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json'
    c = json.loads(p.read_text())
    assert c['mode']=='OFF' and c['paused'] is True
    assert all(c.get(k) is None for k in ['design_approval','passive_approval','first_signal','review_ack'])
    binding = json.loads((ROOT/'outputs/rama_rank_control_capture_repair/v1/candidate_binding_receipt.json').read_text())
    result['candidate9_controls'] = c
    result['candidate9_binding_receipt'] = binding
    return result

if __name__=='__main__':
    import sys
    if sys.argv[1]=='before':
        b=json.loads((ROOT/'outputs/rama_rank_control_capture_repair/v1/before.json').read_text())
        last=ROOT/'outputs/rama_rank_control_capture_repair/v1/completion_receipt.json'
        for name,h in json.loads(last.read_text())['sha256'].items():
            assert digest(ROOT/name)==h
            assert name not in b['files'] or b['files'][name]==h
            b['files'][name]=h
        b['files'][str(last.relative_to(ROOT))]=digest(last)
        for p in (DATA/'raw').rglob('*'):
            if p.is_file(): b['files'][str(p.relative_to(ROOT))]=digest(p)
        result=check(b)
        save(OUT/'before.json',b)
        save(OUT/'preservation_before.json',result)
    elif sys.argv[1]=='after':
        b=json.loads((OUT/'before.json').read_text())
        save(OUT/'preservation_final.json',check(b))
    else: raise ValueError(sys.argv[1])
    print(json.dumps(dict(protected=result['protected'] if sys.argv[1]=='before' else len(b['files']),runtime=len(b['runtime']))))
