"""Read-only preservation audit. Never opens, hashes or exports .env contents."""
import hashlib,json,stat,sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def verify():
    def check(files):
        if any(Path(p).name.startswith('.env') for p in files):raise ValueError('Private configuration is forbidden in content inventories')
        changed=[p for p,h in files.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
        return dict(total=len(files),unchanged=len(files)-len(changed),changed=sorted(changed))
    before=json.loads((ROOT/'outputs/b2_5/v1/before.json').read_text())
    original=check(json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())['files'])
    b3=check(json.loads((ROOT/'outputs/b3/v1/completion_receipt.json').read_text())['sha256'])
    phase=check(before['files'])
    permitted={'paper_trading/frontend/src/QuantTerminal.tsx','paper_trading/frontend/src/TradingChart.tsx','paper_trading/frontend/index.html','paper_trading/frontend/package.json','paper_trading/frontend/package-lock.json'}
    env=(ROOT/'.env').stat()
    metadata=dict(mode=stat.S_IMODE(env.st_mode),mtime_ns=env.st_mtime_ns,size=env.st_size,inode=env.st_ino)
    old=before['env_metadata_only']
    # The baseline was serialized through JavaScript: >2**53 nanosecond integers
    # lose sub-microsecond precision. Preserve it and report that limitation.
    same_microsecond=(metadata['mtime_ns']//1000==old['mtime_ns']//1000 and all(metadata[k]==old[k] for k in ('mode','size','inode')))
    unexpected=[p for p in phase['changed'] if p not in permitted]
    return dict(schema_version='B2_5_PRESERVATION_V1',original_protected=original,b3_seal=b3,pre_redesign=phase,
                authorized_frontend_changes=sorted(p for p in phase['changed'] if p in permitted),unexpected_changes=unexpected,
                all_pre_redesign_backend_files_unchanged=not any(p.startswith('paper_trading/') and not p.startswith('paper_trading/frontend/') for p in phase['changed']),
                previous_b3_reports_and_outputs_unchanged=not any(p.startswith(('B3_','outputs/b3/')) for p in phase['changed']),
                env_metadata_exact_comparison=metadata==old,env_metadata_consistent_at_microsecond_resolution=same_microsecond,
                env_mtime_baseline_rounding_delta_ns=metadata['mtime_ns']-old['mtime_ns'],env_mode=oct(metadata['mode']),env_contents_never_opened_by_this_audit=True,
                env_ignore_rule_retained='.env' in (ROOT/'.gitignore').read_text().splitlines(),
                existing_python_and_frontend_tests_unchanged=not any('/tests/' in p for p in phase['changed']))

if __name__=='__main__':
    result=verify();print(json.dumps(result,indent=2))
    # The historical strict gate remains failed; this audit classifies, not hides it.
    known=result['original_protected']['changed']==['.gitignore']
    raise SystemExit(0 if known and not result['unexpected_changes'] and result['env_metadata_consistent_at_microsecond_resolution'] and result['env_ignore_rule_retained'] else 1)
