"""Independent stdlib-only byte, control and immutable ledger preservation checks."""
import hashlib
import json
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent


def read(path):
    return json.loads((ROOT / path).read_text())


def digest(path):
    h = hashlib.sha256()
    with (ROOT / path).open('rb') as stream:
        for b in iter(lambda: stream.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def canonical(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def save(name, value):
    with (OUT / name).open('x') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def compare(files):
    wrong = [p for p, h in files.items() if not (ROOT / p).is_file() or digest(p) != h]
    return dict(total=len(files), matched=len(files)-len(wrong), mismatches=wrong)


def state():
    ledger = ROOT / 'paper_trading/runtime/prospective-b45.sqlite3'
    assert not any(Path(str(ledger)+s).exists() for s in ['-wal', '-shm', '-journal'])
    with sqlite3.connect(ledger.as_uri()+'?mode=ro&immutable=1', uri=True) as conn:
        conn.execute('PRAGMA query_only=ON')
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute('SELECT * FROM events ORDER BY seq')]
    head = '0'*64
    types = {}
    mode = None
    for i, row in enumerate(rows, 1):
        payload = json.loads(row['payload'])
        body = {k: row[k] for k in ['seq', 'event_key', 'kind', 'created_at']}
        body.update(payload=payload, previous_hash=head)
        assert row['seq'] == i and row['previous_hash'] == head and canonical(body) == row['record_hash']
        head = row['record_hash']
        types[row['kind']] = types.get(row['kind'], 0)+1
        if row['kind'] == 'MODE':
            mode = payload
    assert not any('PREDICTION' in k or 'OUTCOME' in k for k in types)
    ledger_state = dict(events=len(rows), head=head, types=types, mode=mode, predictions=0, outcomes=0)
    assert len(rows) == 47 and mode['mode'] == 'OFF'
    paths = ['outputs/b4_9_1/v1/recorder_OFF_revision4.json', 'outputs/b4_9_3/v1/candidate_recorder_OFF.json',
             'outputs/b4_9_5/v1/candidate_recorder_OFF.json', 'outputs/b4_9_stabilization/v1/candidate_recorder_OFF.json']
    controls = {p: read(p) for p in paths}
    for c in controls.values():
        assert c['mode'] == 'OFF' and c['paused']
        assert all(c.get(k) is None for k in ['first_signal', 'design_approval', 'passive_approval', 'review_ack'])
        assert digest(c['protocol_file']) == c['protocol_sha256']
    registry = read('outputs/b4_9_1/v1/active_registry.json')
    assert registry['approval'] is registry['activation'] is False
    for ref in [registry['protocol'], registry['config'], registry['calendar']]:
        assert digest(ref['file']) == ref['sha256']
    candidate = read('outputs/b4_9_stabilization/v1/candidate_protocol_revision7.json')
    assert not any(candidate['safety_candidate'][k] for k in ['registered', 'approved', 'activation'])
    model = candidate['model']
    assert digest(model['file']) == model['file_sha256']
    meta = (ROOT / '.env').stat()
    return dict(ledger=ledger_state, controls=controls, active_registry=registry,
                candidate7_protocol_hash=canonical(candidate), candidate7_processing_hash=canonical(candidate['processing']),
                frozen_model_sha256=digest(model['file']), frozen_model_artifact_hash=model['artifact_hash'],
                env_metadata=dict(mode=meta.st_mode, size=meta.st_size, mtime_ns=meta.st_mtime_ns, inode=meta.st_ino),
                env_contents_not_read_or_hashed=True)


def baseline():
    old = read('outputs/rama_dual_mission/v1/before.json')
    files = dict(old['files'])
    seals = {}
    for folder in ['b4_9_stabilization', 'rama_dual_mission', 'rama_x_ax2']:
        name = 'outputs/'+folder+'/v1/completion_receipt.json'
        receipt = read(name)
        check = compare(receipt['sha256'])
        assert not check['mismatches'], check
        seals[name] = dict(bound_files=check['total'], sha256=digest(name))
        files.update(receipt['sha256'])
        files[name] = digest(name)
    assert not compare(files)['mismatches'] and not compare(old['runtime'])['mismatches']
    current = state()
    assert current['ledger'] == old['ledger']
    result = dict(recorded_at=datetime.now(timezone.utc).isoformat(), original_protected_count=len(old['files']),
                  files=files, runtime=old['runtime'], prior_seals=seals, state=current,
                  account_database_hashes={p:h for p,h in old['runtime'].items() if p.endswith(('.sqlite3','.sqlite','.db'))})
    save('before.json', result)
    print(json.dumps(dict(protected=len(files), original=len(old['files']), runtime=len(old['runtime']), state=current)))


def verify():
    b = read('outputs/rama_rank_acceptance/v1/before.json')
    protected, runtime = compare(b['files']), compare(b['runtime'])
    current = state()
    assert not protected['mismatches'] and not runtime['mismatches']
    assert current == b['state']
    assert set(b['runtime']) == {str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()}
    return dict(recorded_at=datetime.now(timezone.utc).isoformat(), protected=protected, runtime=runtime,
                original_protected_count=b['original_protected_count'], state=current, controls_and_ledger_unchanged=True,
                runtime_file_set_unchanged=True, account_database_hashes=b['account_database_hashes'], all_prior_seals_unchanged=True)


if __name__ == '__main__':
    if sys.argv[1:] == ['baseline']:
        baseline()
    elif sys.argv[1:] == ['final']:
        value = verify()
        save('preservation_final.json', value)
        print(json.dumps(value))
    else:
        print(json.dumps(verify()))
