"""Read-only B3.1 audit; private configuration contents are never accessed."""
import hashlib,json,stat
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
AUTHORIZED={
    'paper_trading/b2_api.py','paper_trading/b2_provider.py','paper_trading/b3_provider.py',
    'paper_trading/frontend/src/QuantTerminal.tsx','paper_trading/frontend/src/TradingChart.tsx',
    'paper_trading/frontend/src/marketState.ts','paper_trading/frontend/src/midnight.css',
    'paper_trading/frontend/src/api.ts',
    'paper_trading/frontend/src/ui/MarketViews.tsx','paper_trading/frontend/src/ui/OrderViews.tsx',
    'paper_trading/frontend/src/ui/primitives.tsx','paper_trading/frontend/src/useMarketStream.ts',
}

def check(files):
    if any(Path(p).name.startswith('.env') for p in files):raise ValueError('Private configuration excluded from content inventories')
    changed=[p for p,h in files.items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    return dict(total=len(files),unchanged=len(files)-len(changed),changed=sorted(changed))

def verify():
    before=json.loads((ROOT/'outputs/b3_1/v1/before.json').read_text())
    original=check(json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())['files'])
    phase=check(before['files'])
    build=[p for p in phase['changed'] if p.startswith('paper_trading/frontend/dist/')]
    unexpected=[p for p in phase['changed'] if p not in AUTHORIZED and p not in build]
    env=(ROOT/'.env').stat()
    metadata=dict(mode=stat.S_IMODE(env.st_mode),size=env.st_size,inode=env.st_ino,mtime_ns=str(env.st_mtime_ns))
    old_ui=json.loads((ROOT/'outputs/b2_5/v1/completion_receipt.json').read_text())
    # The old seal also contains authorized source/build targets; do not rewrite it.
    key='sha256' if 'sha256' in old_ui else 'files'
    archives=check({p:h for p,h in old_ui[key].items() if p.startswith(('B2_5_','outputs/b2_5/'))})
    return dict(schema_version='B3_1_PRESERVATION_V1',original_protected=original,
        pre_hotfix=phase,authorized_source_changes=sorted(set(phase['changed'])&AUTHORIZED),
        rebuilt_frontend_outputs=build,unexpected_changes=unexpected,previous_ui_archives=archives,
        existing_tests_unchanged=not any('/tests/' in p for p in phase['changed']),
        env_metadata_identical=metadata==before['env_metadata_only'],env_mode=oct(metadata['mode']),
        env_contents_not_opened_by_audit=True,env_ignore_rule_retained='.env' in (ROOT/'.gitignore').read_text().splitlines(),
        strict_original_preservation_gate='FAIL_KNOWN_PREEXISTING_GITIGNORE_MISMATCH')

if __name__=='__main__':
    result=verify();print(json.dumps(result,indent=2))
    raise SystemExit(0 if result['original_protected']['changed']==['.gitignore'] and not result['unexpected_changes']
                     and not result['previous_ui_archives']['changed'] and result['env_metadata_identical']
                     and result['existing_tests_unchanged'] and result['env_ignore_rule_retained'] else 1)
