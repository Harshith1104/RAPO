"""One-shot public research-source capture; no credentials or author-code execution."""
import json
from datetime import datetime, timezone
import httpx
from paper_trading.b3_config import ROOT
from research.nse_data_recovery.controls import write_new, json_new, digest

OUT = ROOT / 'outputs/b4_3/v1/source_review'

def main():
    receipts = []
    with httpx.Client(timeout=25, follow_redirects=True) as client:
        commit = client.get('https://api.github.com/repos/carlospascualmiralles/Market-Regimes-Machine-Learning/commits/main')
        commit.raise_for_status()
        sha = commit.json()['sha']
        files = ['README.md', 'code/baseline.py', 'code/baseline_different_models.py',
                 'code/expanding_hmm_regimes.py', 'code/finalHMM.py',
                 'code/portfolio_optimization.py', 'code/transaction_costs.py']
        requests = [(p.replace('/', '_') + '.txt', f'https://raw.githubusercontent.com/carlospascualmiralles/Market-Regimes-Machine-Learning/{sha}/{p}') for p in files]
        requests += [('primary_ssrn.html', 'https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7355387'),
                     ('mvf.pdf', 'https://jurnal.uinsu.ac.id/index.php/zero/article/download/29447/12976'),
                     ('frontier.html', 'https://academic.oup.com/rfs/article/39/10/3035/8524346')]
        for name, url in requests:
            row = dict(url=url, retrieved_at=datetime.now(timezone.utc).isoformat())
            try:
                response = client.get(url)
                row['http_status'] = response.status_code
                response.raise_for_status()
                if len(response.content) > 8_000_000:
                    raise ValueError('source exceeds review budget')
                path = OUT / name
                write_new(path, response.content)
                row.update(file=name, sha256=digest(path), bytes=len(response.content), status='CAPTURED_FOR_REVIEW_ONLY')
            except Exception as exc:
                row.update(status='UNAVAILABLE', error_type=type(exc).__name__)
            receipts.append(row)
    json_new(OUT / 'receipts.json', dict(commit=sha, author_code_executed=False, records=receipts))
    print(json.dumps(dict(commit=sha, records=receipts), indent=2))

if __name__ == '__main__':
    main()
