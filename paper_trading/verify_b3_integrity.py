"""Read-only checks; .env is excluded from inventories and never hashed/exported."""
import hashlib,json,stat
from pathlib import Path
from .b3_config import ROOT,load_settings
from .verify_b0 import preservation

def verify():
    original=preservation()
    prior=json.loads((ROOT/'outputs/b2/v1/completion_receipt.json').read_text())['sha256']
    expected_changes=[];other_changes=[]
    application={
        'paper_trading/api.py','paper_trading/b2_api.py','paper_trading/b2_provider.py','paper_trading/b2_browser.py',
        'paper_trading/requirements.txt','paper_trading/frontend/src/QuantTerminal.tsx','paper_trading/frontend/src/TradingChart.tsx',
        'paper_trading/frontend/src/api.ts','paper_trading/frontend/src/marketState.ts','paper_trading/frontend/src/orderFlow.ts',
        'paper_trading/frontend/src/useMarketStream.ts',
    }
    for name,digest in prior.items():
        p=ROOT/name
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            (expected_changes if name in application else other_changes).append(name)
    secret=load_settings().token.encode()
    candidates=[]
    for directory in (ROOT/'outputs/b3',ROOT/'paper_trading/frontend/dist',ROOT/'paper_trading'):
        for path in directory.rglob('*'):
            rel=path.relative_to(directory)
            if not path.is_file() or any(x in ('node_modules','__pycache__','runtime') for x in rel.parts):continue
            if path.name.startswith('.env'):continue
            candidates.append(path)
    candidates=set(candidates)
    candidates.update(ROOT.glob('B3_*.md'))
    leaks=sum(bool(secret) and secret in path.read_bytes() for path in candidates)
    return dict(schema_version='B3_INTEGRITY_V1',protected=original,
                b2_sealed_application_changes=sorted(expected_changes),unexpected_b2_sealed_changes=sorted(other_changes),
                env_mode=oct(stat.S_IMODE((ROOT/'.env').stat().st_mode)),env_in_ignore='.env' in (ROOT/'.gitignore').read_text().splitlines(),
                secret_scanned_files=len(candidates),token_leaks=leaks,env_excluded_from_inventory=True,
                engine_unchanged=hashlib.sha256((ROOT/'paper_trading/engine.py').read_bytes()).hexdigest()==prior['paper_trading/engine.py'],
                original_regression_files_unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in prior.items() if '/tests/' in name))

if __name__=='__main__':
    result=verify();print(json.dumps(result,indent=2))
    # Preserve and report the original strict failure, never silently exclude it.
    raise SystemExit(1 if result['protected']['changed'] or result['unexpected_b2_sealed_changes'] or result['token_leaks'] else 0)
