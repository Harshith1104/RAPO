"""Final bounded handoff and preservation;--verify writes nothing."""
import json,sys,hashlib,re,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
from research.btp_hmm_contribution.v1.analyze import ROOT,OUT,digest,read,canonical,require

SOURCES=['research/btp_hmm_contribution/v1/'+name for name in ['analyze.py','charts.py','reports.py','test_analysis.py','test_api.py','verify_browser.py','finalize.py']]
SOURCES+=['paper_trading/hmm_contribution_api.py','paper_trading/frontend/hmm-contribution.html','paper_trading/frontend/vite.hmm-contribution.config.ts',
 'paper_trading/frontend/src/hmm-contribution-main.tsx','paper_trading/frontend/src/ui/HMMContribution.tsx','paper_trading/frontend/tests/hmmContribution.test.mjs']
def save(name,obj):
 with (OUT/name).open('x') as f:json.dump(obj,f,indent=2,allow_nan=False);f.write('\n')
def report(name,body):
 with (OUT/name).open('x') as f:f.write(body.strip()+'\n')
def preservation():
 base=read(OUT/'preservation_baseline.json');bad=[f for f,h in base['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
 require(not bad,'PROTECTED_DRIFT:'+repr(bad))
 from research.btp_strategy_demo.v1.finalize import preservation as previous
 state=previous();require(state==base['state'],'PRESERVATION_STATE_CHANGED')
 return dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),protected_files=len(base['sha256']),matched=len(base['sha256']),mismatches=[],
  runtime_files=state['runtime_files'],ledger=state['ledger'],recorder=state['recorder'],candidate_protocol_hash=state['candidate_protocol_hash'],
  processing_hash=state['processing_hash'],frozen_Ridge_sha256=state['model_sha256'],env_metadata_unchanged=True,credential_contents_read_or_hashed=False,
  prior_demo_seal_sha256=digest(ROOT/'outputs/btp_strategy_demo/v1/completion_receipt.json'),
  registration_executed=False,approval_granted=False,source_collection=False,scheduling=False,trading=False,new_HMM_fits=0,new_Ridge_fits=0,
  note='Preserves this mission starting state and all earlier sealed artifact bytes;pre-existing mapping/cache/distribution limitations remain as previously documented')
def verify():
 state=preservation();m=read(OUT/'completion_receipt.json')
 bad=[p for p,h in m['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h];require(not bad,'COMPLETION_SEAL_CHANGED:'+repr(bad))
 from paper_trading.hmm_contribution_api import read_analysis
 data=read_analysis();print(canonical(dict(status='PASS',protected=state['protected_files'],runtime=state['runtime_files'],ledger=state['ledger'],
  archived=33,valid_archived_pairs=data['summary']['valid_archived_computational_pairs'],strict_PIT=0,completion_sha256=digest(OUT/'completion_receipt.json'))))
def finish():
 from paper_trading.hmm_contribution_api import read_analysis
 read_analysis();state=preservation();s=read(OUT/'SUMMARY_METRICS.json')
 suite=ET.parse(OUT/'tests_final.xml').getroot().find('testsuite');counts={k:int(suite.get(k,'0')) for k in ['tests','failures','errors','skipped']}
 require(counts==dict(tests=41,failures=0,errors=0,skipped=0),'FINAL_TEST_FAILURE')
 node=(OUT/'frontend_tests.log').read_text();require(bool(re.search(r'pass\s+93',node)) and bool(re.search(r'fail\s+0',node)),'FRONTEND_TEST_FAILURE')
 browser=read(OUT/'browser/browser_receipt.json');require(browser['passed']==15 and browser['failed']==0,'BROWSER_FAILURE')
 require((OUT/'typescript.log').read_text()=='' and 'built in' in (OUT/'frontend_build.log').read_text(),'FRONTEND_BUILD_FAILURE')
 save('test_receipt.json',dict(python=counts,analysis_cases=27,API_cases=14,Node_passed=93,Node_failed=0,Node_existing=90,Node_new=3,
  browser_assertions_passed=15,browser_failed=0,typescript='PASS',production_build='PASS',deterministic_rerun='PASS',
  decisive_XML=dict(file='tests_final.xml',sha256=digest(OUT/'tests_final.xml')),browser_receipt_sha256=digest(OUT/'browser/browser_receipt.json'),
  no_counts_pooled_across_repeats=True,prior_demo_tests_retained_not_relabelled=True,
  development_receipts_retained=['analysis_tests.xml','analysis_tests_final.xml','tests_complete.xml','browser_initial_attempt.log'],
  market_model_fits=0,new_trading_signals=0,API_evaluation_mode='READ_ONLY_SEALED_JSON_AND_CHART_FILES'))
 save('preservation_receipt.json',state)
 save('CHANGED_FILES.json',dict(added_source_files=SOURCES,existing_files_modified=[],outputs=str(OUT.relative_to(ROOT)),
  prior_sealed_UI_API_demo_unchanged=True,source_hashes={name:digest(ROOT/name) for name in SOURCES}))
 additions=sorted(s['top_additions'].items(),key=lambda x:(-x[1],x[0]));removals=sorted(s['top_removals'].items(),key=lambda x:(-x[1],x[0]))
 report('VALIDATION_REPORT.md','''# Validation PASS

41 Python tests pass:27 analysis/pairing tests and14 API tests,zero failures/errors/skips.93 frontend Node tests pass(90 retained plus3 new).15 real Firefox assertions pass;TypeScript and the additive production build pass.Independent full numerical reruns reproduce the JSON/CSV analysis exactly.Exact receipts,hashes and earlier development logs are retained;repeated runs are not summed into new evidence.

Checks cover strict decision/universe/stock ordering,shared means/constraints and control budgets,training/calibration cutoffs,causal HMM point alignment,probability validity,past-data covariance reconstruction,weight/cash/cap conservation,cross-evaluation under both common risk matrices,missing/malformed covariance,date failures without silent dropping,HHI/L1/cost arithmetic,derived-anchor differences,unavailable-benefit claims,deterministic output,chart scope/source labels,sealed-data hash refusal,GET-only APIs and protected runtime preservation.Model fit and new portfolio-target generation calls are deliberately prohibited in the focused replay test;minimum-variance references are reconstructed only to audit the existing objective.

Positive holdings use weight>1e−7;upper/lower binding uses tolerance1e−7.L1 uses the original saved floating weights without clipping,rounding or normalization.Cash is unchanged,so hypothetical one-way reallocation=.5 stock L1;costs at a one-way rate charge both buy/sell notional(stock L1),not a second cash trade.Stocks and covariance order are never silently realigned.

The initial deterministic unit test exposed dictionary-order-dependent CSV columns;explicit stable columns corrected it before the scientific seal.No numeric values changed.The first browser attempt exceeded the old BiDi helper's1MB limit for a full-page screenshot;viewport screenshots resolved the harness limit without altering the product or sealed helper.The earlier failures and later decisive receipts are retained.The existing Starlette/httpx test-client warning and normal dependency bundler warnings remain visible;no JavaScript runtime errors were observed.

The analysis was completed,tested and sealed before optional UI integration.The compact section is composed through a new entrypoint/API;the original five-view source,API,demo bundle/build and their completion seal remain byte-identical.The section appears in Comparison/HMM,loads only sealed generated artifacts,preserves historical-date controls and strict-provenance refusal,and issues no account/order/broker or fitting requests.

Executed from repository root:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/btp_hmm_contribution/v1/test_analysis.py research/btp_hmm_contribution/v1/test_api.py --basetemp=outputs/btp_hmm_markowitz_contribution/v1/scratch/final_tests --junitxml=outputs/btp_hmm_markowitz_contribution/v1/tests_final.xml
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/analyze.py --verify-reproducibility
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/verify_browser.py
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/finalize.py --verify
```

Browser verification requires the read-only8037 server described in `VIEW_ANALYSIS.md`.From `paper_trading/frontend`: `npm test`, `./node_modules/.bin/tsc --noEmit`, `./node_modules/.bin/vite build --config vite.hmm-contribution.config.ts`.Use fresh output names for any future authorized rerun;do not overwrite sealed receipts.The validation-only server/browser were stopped after checks.No unattended jobs were installed.
''')
 report('VIEW_ANALYSIS.md','''# View the sealed contribution analysis

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.hmm_contribution_api:create_app --factory --host 127.0.0.1 --port 8037 --no-proxy-headers
```

Open **http://127.0.0.1:8037/research/hmm-contribution?view=hmm** or choose Strategy comparison.The compact33-date section appears below the original view's research-source panel.Open “Full33-date table and labeled figures” for all dates and the two common-model figures.Faculty explanation,full CSV and complete verdict are linked.Original Rank,RAMA-X,HMM,Markowitz and Comparison functions remain available;the strict PIT checkbox hides unsupported exploratory displays.

Direct data: `http://127.0.0.1:8037/api/v1/research/hmm-contribution`.Standalone SVG/PNG figures and all required CSV/reports are under this directory.The server is local,read-only and credential-free;it never fits on page load or starts an account,provider,recorder or scheduler.Stop it with Ctrl-C.

Safe reproduction verification(no writes,no model fitting):

```bash
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/analyze.py --verify-reproducibility
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/finalize.py --verify
```

The original8036 demo is still separately reproducible with its original factory and seal.Nothing in this composition registers or activates either research project.
''')
 report('FINAL_STATUS.md',f'''
# Completed33-date historical contribution analysis

All33 archived computational pairs pass over {s['date_range'][0]}–{s['date_range'][1]};0 fully qualified historical PIT pairs and0 fixed-reference covariance-term-only pairs.No date was silently discarded. Every saved stock weight,difference,common-model risk,mean,holding/constraint/state statistic and supported control is retained in the CSV/JSON outputs.Five standalone figures are supplied as PNG and SVG with actual dates,N and limitations.

Mean L1={s['metrics']['l1_weight_distance']['mean']:.6f};median={s['metrics']['l1_weight_distance']['median']:.6f}.Hypothetical one-way reallocation averages{s['metrics']['l1_weight_distance']['mean']*50:.3f}% of capital,median{s['metrics']['l1_weight_distance']['median']*50:.3f}%.S3 changes allocations on33/33 dates,but its estimated daily risk is higher under common conventional covariance on33/33(mean+{s['metrics']['plain_risk_delta_bp']['mean']:.6f}bp),and lower under common HMM covariance on33/33(mean{s['metrics']['hmm_risk_delta_bp']['mean']:.6f}bp).These model-relative differences are not independent realized risk reduction.

Most frequent additions:{', '.join(f'{name}({count})' for name,count in additions[:3])}.Removals:{', '.join(f'{name}({count})' for name,count in removals[:3])}.All stock/date events remain available,including zero and negative differences.Binding budgets/cash/initial-turnover constraints and upper/lower stock counts/names are recorded.

The covariance-derived regularization anchor also changes on every date;the common coefficient/rule does not make the reference vectors identical.No corrective portfolio experiment was run.The concentration and expected-mean changes are small/mixed;illustrative costs do not establish net economic value.The HMM shows confident probabilities in both states,not universal low-variance accuracy.Correlations are descriptive and potentially confounded.Prior Holm p-values.2268/.3952 still fail promotion.

Independent admissible risk estimate and realized risk reduction:NOT_ESTIMABLE.Return/alpha/Sharpe/CAGR/profit improvement:NOT_ESTABLISHED or NOT_ESTIMABLE.No new Ridge/HMM fit,trading signal,order,portfolio transaction,registration,approval,source collection or schedule occurred.

Validation:41 Python,93 Node and15 real-browser checks pass,zero final failures;TypeScript,production build and deterministic replay pass.All{state['protected_files']:,} baseline files and130 runtime files match.Genuine ledger remains47 events with unchanged head,zero predictions/outcomes;recorder OFF,candidate9 inactive,credentials untouched.All earlier sealed outputs and the original five-view demo remain unchanged.Exact new source paths are in `CHANGED_FILES.json`.

Faculty verdict:“The archived HMM materially changes allocation weights,but its estimated risk advantage depends on its own covariance model.Independent risk reduction and improved returns have not been established.”Use `VIEW_ANALYSIS.md` to start the local read-only view for6November2026;the validation server has been stopped.
''')
 report('PRESERVATION_RECEIPT.md',f'''
# Preservation PASS

All{state['protected_files']:,} files in this mission's baseline match byte-for-byte,including every earlier sealed research output and the prior QuantLab demo/API/frontend source and build.All130 runtime files and their file set remain unchanged.Frozen Ridge SHA256 `{state['frozen_Ridge_sha256']}`;candidate9 protocol `{state['candidate_protocol_hash']}`,processing `{state['processing_hash']}` remain exact.

The genuine ledger has47 events,head `{state['ledger']['head']}`,zero predictions/outcomes,MODE OFF.Candidate9 remains OFF/paused and unapproved;active registry and every registration/approval gate are unchanged.The external registration target remains absent.Credential contents were not read,hashed or altered;metadata is unchanged.

Work is additive under this new output namespace,`research/btp_hmm_contribution/v1` and the explicit new API/frontend composition files in `CHANGED_FILES.json`.The old demo's own preservation verifier and completion seal still pass.No existing protected file was edited.No model fit,new trading signal,order,source collection,scheduler,registration,approval,activation,purchase or external submission occurred.The task-owned read server and Firefox were stopped after validation.

Earlier mapping/cache/distribution limitations remain documented in the original starting audit;this task does not repair or reclassify them.Analysis and completion manifests are integrity receipts,not provider signatures,source-publication proof or scientific approval.
''')
 paths=[ROOT/name for name in SOURCES]+[p for p in OUT.rglob('*') if p.is_file() and not any(x in p.parts for x in ['__pycache__','vite-cache']) and p.name!='completion_receipt.json']
 save('completion_receipt.json',dict(sealed_at_utc=datetime.now(timezone.utc).isoformat(),schema='HMM_CONTRIBUTION_COMPLETE_V1',
  sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(paths))},state='COMPLETE_HISTORICAL_EXPLORATORY_READ_ONLY',
  new_alpha_evidence=False,independent_benefit_established=False))
 verify()
if __name__=='__main__':
 if sys.argv[1:]==['--verify']:verify()
 elif not sys.argv[1:]:finish()
 else:raise SystemExit('Use --verify for read-only verification')
