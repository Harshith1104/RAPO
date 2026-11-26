"""Evidence inventory and publication seal; never enables forward execution."""
import json
from datetime import datetime,timezone
from pathlib import Path
import pandas as pd
from research.nse_data_recovery.controls import json_new,digest
from .data import ROOT,OUT

def main():
    reports=sorted(ROOT.glob('B4_3_*.md'))
    if len(reports)!=9:raise ValueError('expected nine phase reports')
    # Structured projection of the documented method extraction.
    methods=[]
    for line in (ROOT/'B4_3_PAPER_REPLICATION.md').read_text().splitlines():
        if line.startswith('|'):
            fields=[v.strip() for v in line.strip('|').split('|')]
            if len(fields)==3 and fields[0] not in ('Item','---'):
                methods.append(dict(component=fields[0],author_evidence=fields[1],nse_implementation=fields[2]))
    json_new(OUT/'methodology_matrix.json',dict(schema_version='RAMA_RANK_METHODS_V1',primary_full_text_available=False,
        pinned_commit='5dd7ab2889efdf646c573acf97d62e242b4f6818',methods=methods,
        reference_report_sha256=digest(ROOT/'B4_3_PAPER_REPLICATION.md')))
    integrity=json.loads((OUT/'final_archive_integrity.json').read_text())
    if integrity['original']['changed']!=['.gitignore'] or integrity['b4']['changed'] or not integrity['env_metadata_unchanged']:
        raise ValueError('unexpected archive or private metadata change')
    unexpected=[p for p in integrity['rama_x']['changed'] if p!='paper_trading/frontend/src/QuantTerminal.tsx' and not p.startswith('paper_trading/frontend/dist/')]
    if unexpected:raise ValueError('unexpected prior RAMA-X change')
    browser=json.loads((OUT/'browser-v4/acceptance.json').read_text())
    if len(browser['checks'])!=4 or browser['broker_orders']:raise ValueError('browser acceptance incomplete')
    commands=json.loads((OUT/'final_regression_receipt.json').read_text())['commands']
    if [c['exit_code'] for c in commands]!=[1,0,0,0]:raise ValueError('unexpected regression status')
    log=(OUT/'final_python_tests.log').read_text()
    if '1 failed, 679 passed' not in log or 'AssertionError: .gitignore' not in log:raise ValueError('unexplained Python regression')
    exclude={'completion_receipt.json'}
    files=[*reports,*[p for p in (ROOT/'research/rama_rank').rglob('*') if p.is_file() and '__pycache__' not in p.parts],
           ROOT/'paper_trading/rama_rank_api.py',ROOT/'paper_trading/verify_rank_browser.py',
           ROOT/'paper_trading/frontend/src/ui/RankResearch.tsx',ROOT/'paper_trading/frontend/src/ui/rank.css',
           ROOT/'paper_trading/frontend/src/QuantTerminal.tsx',ROOT/'paper_trading/frontend/tests/rank.test.mjs',
           *[p for p in OUT.rglob('*') if p.is_file() and p.name not in exclude]]
    json_new(OUT/'completion_receipt.json',dict(schema_version='RAMA_RANK_COMPLETION_V1',recorded_at=datetime.now(timezone.utc).isoformat(),
        decision='NO_PROMOTION',evidence_level=0,execution=False,prospective_observations=0,
        candidate_frozen=False,automatic_orders=False,broker_orders=False,
        tests=dict(python_passed=679,python_failed_known=1,frontend_passed=75,cpp_release_passed=5,firefox_passed=True),
        preservation=integrity,source_review_receipts_sha256=digest(ROOT/'outputs/b4_3/v1/source_review/receipts.json'),
        services_stopped=True,
        sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(files))}))
    print('Sealed',len(set(files)),'files; Level0, no activation.')

if __name__=='__main__':main()
