"""Scientific handoff and byte preservation. --verify is read-only."""
import hashlib,json,re,sqlite3,sys,xml.etree.ElementTree as ET
from datetime import datetime,timezone
from pathlib import Path
from research.btp_strategy_demo.v1.core import ROOT,OUT,digest

SOURCE_FILES=[
 'research/btp_strategy_demo/v1/core.py','research/btp_strategy_demo/v1/build.py','research/btp_strategy_demo/v1/test_demo.py',
 'research/btp_strategy_demo/v1/verify_browser.py','research/btp_strategy_demo/v1/finalize.py','paper_trading/strategy_demo_api.py',
 'paper_trading/frontend/strategies.html','paper_trading/frontend/vite.strategy-demo.config.ts','paper_trading/frontend/src/strategy-demo-main.tsx',
 'paper_trading/frontend/src/ui/ResearchStrategies.tsx','paper_trading/frontend/src/ui/strategy-demo.css','paper_trading/frontend/tests/strategyDemo.test.mjs']
def read(p):return json.loads(Path(p).read_bytes())
def save(name,value):
 with (OUT/name).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def report(name,body):
 with (OUT/name).open('x') as f:f.write(body.strip()+'\n')
def preservation():
 base=read(OUT/'preservation_baseline.json');bad=[f for f,h in base['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
 assert not bad,bad
 e=(ROOT/'.env').stat();assert {k:getattr(e,k) for k in base['env_metadata_only']}==base['env_metadata_only']
 runtime={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()}
 assert runtime=={f for f in base['sha256'] if f.startswith('paper_trading/runtime/')}
 from research.safety_control_capture import binding
 from research.prospective_b45.ledger import sha
 p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,base['candidate_protocol_hash'])
 c=read(binding.OUT/'candidate_recorder_OFF.json');assert c==base['controls'] and c['mode']=='OFF' and c['paused']
 registry=read(ROOT/'outputs/b4_9_1/v1/active_registry.json');assert registry['approval'] is registry['activation'] is False
 ledger=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
 with sqlite3.connect(ledger.as_uri()+'?mode=ro&immutable=1',uri=True) as con:
  con.row_factory=sqlite3.Row;rows=[dict(r) for r in con.execute('SELECT * FROM events ORDER BY seq')]
 head='0'*64;types={};mode=None
 for i,r in enumerate(rows,1):
  payload=json.loads(r['payload']);body={k:r[k] for k in ['seq','event_key','kind','created_at']};body.update(payload=payload,previous_hash=head)
  assert r['seq']==i and r['previous_hash']==head and sha(body)==r['record_hash']
  head=r['record_hash'];types[r['kind']]=types.get(r['kind'],0)+1
  if r['kind']=='MODE':mode=payload
 status=dict(events=len(rows),head=head,types=types,mode=mode,predictions=0,outcomes=0)
 assert status==base['ledger']
 assert not (ROOT/'outputs/rama_rank_external_inactive_registration/v1/registration_record.json').exists()
 return dict(status='PASS',protected_files=len(base['sha256']),matched=len(base['sha256']),mismatches=[],runtime_files=len(runtime),
  ledger=status,model_sha256=digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json'),candidate_protocol_hash=base['candidate_protocol_hash'],
  processing_hash=base['processing_hash'],recorder='OFF_PAUSED',registration='UNCHANGED_INACTIVE',approvals=False,
  credentials_contents_read_or_hashed=False,credential_metadata_unchanged=True,operational_bytes_changed=0,
  preexisting_prior_handoff_drift=base['prior_handoff_drift'],preexisting_drift_not_repaired=True)
def xml_result(name):
 path=OUT/name;s=ET.parse(path).getroot().find('testsuite');assert s is not None
 result={k:int(s.get(k,'0')) for k in ['tests','failures','errors','skipped']};assert result['failures']==result['errors']==result['skipped']==0,result
 return dict(file=name,sha256=digest(path),**result)
def verify():
 state=preservation();seal=read(OUT/'completion_receipt.json')
 bad=[f for f,h in seal['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h];assert not bad,bad
 from paper_trading.strategy_demo_api import EvidenceReader
 data,manifest=EvidenceReader().read()
 print(json.dumps(dict(status='PASS',protected_files=state['protected_files'],runtime_files=state['runtime_files'],ledger=state['ledger'],
  recorder=state['recorder'],payload_sha256=manifest['sha256'],dates=len(data['dates']),completion_seal_sha256=digest(OUT/'completion_receipt.json'))))
def main():
 state=preservation();payload=read(OUT/'strategy_bundle.json');manifest=read(OUT/'strategy_manifest.json')
 new=xml_result('python_tests_complete.xml');regression=xml_result('regressions.xml')
 node=(OUT/'frontend_tests_with_demo.log').read_text();assert re.search(r'pass\s+90',node) and re.search(r'fail\s+0',node)
 browser=read(OUT/'browser/browser_receipt.json');assert browser['passed']==20 and browser['failed']==0 and not browser['javascript_errors']
 replay=read(OUT/'reproducibility_final.log');assert replay['status']=='PASS' and replay['deterministic_payload_sha256']==manifest['sha256']
 assert (OUT/'typescript.log').read_text()=='' and 'built in' in (OUT/'frontend_build.log').read_text()
 tests=dict(new_python=new,existing_regressions=regression,python_passed=new['tests']+regression['tests'],python_failed=0,
  node_passed=90,node_failed=0,browser_assertions_passed=20,browser_failed=0,typescript='PASS',production_build='PASS',deterministic_replay=replay,
  repeat_and_initial_failed_runs_not_pooled=True,market_model_fits=0,market_backtests=0,
  initial_development_receipts=['python_tests.xml','python_tests.log','browser_initial_attempt.log'],
  scope='32 new Python/API tests,79 retained numerical/filtering/rank regressions,90 Node tests including3 new source-contract tests,20 real Firefox assertions;no operational trade regressions')
 save('test_receipt.json',tests);save('preservation_receipt.json',state)
 save('CHANGED_FILES.json',dict(existing_files_modified=[],added_source_files=SOURCE_FILES,outputs_root=str(OUT.relative_to(ROOT)),
  implementation_sha256={f:digest(ROOT/f) for f in SOURCE_FILES},old_architecture_and_dependencies_unchanged=True))
 report('STRATEGY_ARCHITECTURE.md','''# Offline research strategy architecture

Existing artifacts → exact input/public-manifest verification → dated strategy adapters → new deterministic JSON bundle → GET-only FastAPI → QuantLab React research entry.

`core.py` replays serialized Ridge arithmetic,uses existing `daily_mu`,`allocate`,`Constraints`,`target_turnover` and covariance validation,and projects stored HMM and RAMA-X evidence.`build.py` generates33 deterministic dated snapshots without training or performance backtesting.`strategy_manifest.json` binds every source byte,including the OFF controls/registry/genuine-ledger fingerprint supporting the displayed baseline state.If any bound artifact/control changes,the API returns503/NOT_ESTIMABLE rather than stale claims or replacement data.

The shared schema includes strategy ID,evaluation/information dates,comparison family,provenance/status,universe,weights/cash,expected risk,covariance when retained,target distance/concentration,cost arithmetic,selection reasons and unavailable-performance objects.S1-S3 share the Rank risk pool/date and constraints.S2/S3 share Ridge-calibrated means;only covariance changes.S4 uses its own stored40-name residual-target family and latest preceding actual archive date.Full cross-family performance comparison is explicitly unavailable.

The read-only factory in `paper_trading/strategy_demo_api.py` does not import/create an account engine,provider settings,recorder or scheduler.It serves only GET routes and static research assets;mutating methods are refused.No credentials are loaded.New HTML/TSX/Vite configuration reuses existing QuantLab Brand,GlassPanel,StatusBadge,icons,fonts and styles while leaving sealed application entries/API sources and their distribution unchanged.The optional dev Vite configuration is separate;the prepared demo needs only the single read-only server.

All additions are listed in `CHANGED_FILES.json`.Builds and test/browser receipts stay under this output directory.No existing implementation,model,protocol,registration or old report was edited.
''')
 rows=payload['snapshots'][payload['default_date']]['strategies']
 table='| Configuration | Evidence / calculation | Date at default view | Comparability |\n|---|---|---|---|\n'
 for p in rows:
  what={'S1':'Saved Ridge Top10 target;serialized inference replay','S2':'Existing held-out Ridge calibration + existing regularized MVO + plain covariance','S3':'Same Ridge means/constraints + stored two-state mixture covariance','S4':'Saved X4 residual momentum/reversal,HMM reliability/uncertainty and MVO target'}[p['id']]
  table+=f"|{p['id']} {p['name']}|{what}|{p.get('evaluation_date')}|{p.get('comparison_family')}|\n"
 report('STRATEGY_COMPARISON.md',f'''# Strategies and controls

{table}
S1-S3 and Rank equalweight/minimum-variance controls share one preforecast risk-qualified pool.Dates use actual archived sessions;missing/current dates are rejected.Their new one-date MVO previews start independently from an explicit all-cash target,so initial distance.9 is deployment arithmetic,not repeated monthly trading turnover.Existing D/E/F targets in B4.3 use XGBoost means and were not relabeled Ridge targets.

S4's controls are B0equalweight,B1minimum variance,B4no-HMM experts,B5conventional reliability,B6no MVO and B7no turnover penalty.Replay uses previous successful *archived* targets,including disappeared holdings and cash,to verify target distance.No drifted or executed holdings are invented.S4's forecast exports are evaluation-selected and are display-only;they are never fed into a new decision or merged with the Rank panel.Full S4 covariance is NOT_ESTIMABLE from that target archive;its stored scalar ex-ante variance is available.

Ranking IC,forecast errors,confidence intervals and corrected hypothesis tests are copied from their exact evaluated source families.New allocation diagnostics are not new performance tests.All net returns,Sharpe,CAGR,drawdown,realized turnover/costs and genuine prospective alpha remain NOT_ESTIMABLE.There is no cross-family return leaderboard or fabricated equity curve.

Historical Ridge IC≈.04957 has a95% descriptive block interval≈[−.00743,.10761].The prior HMM contribution gates fail.Retired volumeV1 ΔIC≈−.000420 has an interval spanning zero.Strict AX2 remains provenance-blocked;the newer five-session proposal has no market outcomes.These findings are displayed without promotion or reinterpretation.
''')
 report('HMM_MARKOWITZ_EXPLANATION.md','''# HMM and Markowitz:what each contributes

The existing Gaussian HMM in `research/b4/pilot.py::fit_regime` uses standardized cross-sectional mean daily price return,log rolling20 market volatility and cross-sectional dispersion.It fits only prior-year training data,orders states by training log-volatility,and uses the existing forward filter rather than smoothed states.No HMM is fitted in this demo.

Only evaluation-period probabilities through the selected information session are displayed.The nominal year-end parameter cutoff can fall on a nontrading day;the adapter also checks the actual final training observation≤information-through<decision,next-session alignment,nonnegative normalized probabilities and stored transition consistency.Parameter availability remains an assumption of retrospective research,not proof of historical publication/capture time.

Training-only state-weighted realized market return/volatility describe training observations.They are not predicted asset/portfolio returns and do not inform an earlier decision.The state-mixture covariance includes within-state covariance and between-state means.S3 changes that risk matrix while retaining S2's Ridge means and constraints.The common plain-risk column evaluates both portfolios on the same matrix to avoid crediting a model solely for predicting lower risk.Prior HMM corrected tests did not establish improvement.

Markowitz reuses the existing constrained solver:maximize daily calibrated mean utility less risk,regularization and the explicit target-distance penalty.Long-only stock weights sum to.9,cash=.1,and each stock≤.1.Ridge scores enter only through the existing held-out calibration and first-order20-session-to-daily conversion;negative calibration slopes are retained,not forced positive.Covariance uses stored Ledoit-Wolf/conditioned inputs and the existing small numerical eigenvalue floor.Infeasibility/nonconvergence yields no target,not equalweight fallback.

S4's existing X4 HMM overlay instead shrinks residual expert forecasts using calibrated reliability and increases the uncertainty charge with entropy.It is not the same risk adapter as S3 and is labeled separately.No bull/bear switching policy,new daily expected returns or current regime is invented.

Target turnover is halfL1 including cash;cost arithmetic charges only gross stock notional,not a second cash trade.At fixed stock/cash budgets,stockL1 can equal2×target distance;initial deployment from cash differs.That distinction is retained.Real spreads,fees,impact,fills and economic outcomes are unavailable.Lower ex-ante variance or a feasible numerical optimum does not establish superior realized performance.
''')
 report('SCIENTIFIC_LIMITATIONS.md','''# What this demonstration does and cannot establish

- Historical exploratory inputs:fixed-survivor subsets,unverified retrospective publication vintage,incomplete historical master/action/unit scope and screened non-total-return price labels.No today's data substitution or incompatible-panel merge occurs.
- Historical statistical evaluation:stored IC/error/risk tests and their uncertainty are real archived analytical results,but their statistical label does not upgrade input provenance or establish prospective alpha.Ridge's reference IC interval spans zero;HMM and volume contributions did not establish improvement.
- New S2/S3 allocations:deterministic numerical previews using existing means/covariances/optimizer;not a new backtest,trained model,prospective decision or measured portfolio track record.All-cash anchor and daily risk/return units are explicit.
- Separate S4 family:residual targets,40-name panel and stride21 schedule differ from Rank's screened36-name/20-session label/monthly family.Timestamped exports were selected with future evaluation-label availability and are displayed only.No new admission/optimization reads their future targets.Full X4 covariance is not retained;scalar risk is available without inventing a matrix.
- Outcomes/costs:net returns,CAGR,Sharpe,portfolio drawdown,realized turnover,costs and genuine prospective alpha are NOT_ESTIMABLE.No successful trades or equity curve are generated.No costs or unknown returns become zero.
- Synthetic demonstration:only tests use fabricated numeric fixtures.No synthetic result appears as a market forecast.The source-label key explains synthetic/genuine categories;genuine predictions/outcomes remain zero.
- Strict qualification:requesting complete historical PIT qualification returns NOT_ESTIMABLE;source receipt/version,identity,unit,action and universe gaps remain.No weakened gate or imported2026 membership is used.
- New five-session revision:proposed/inactive;the old5–12% power for.005 is not solved by a dashboard.No capture,recording,source permission or new alpha finding follows.
- Starting drift:one mutable mapping pointer and75 transient cache files differed from the last broad handoff;B4.2's older packaging seal already referenced six changed/missing distribution files.Their research source bindings remain separately verifiable.This mission records/preserves the current state without claiming all old packaging/cache seals pass or restoring user changes.

Frozen Ridge,candidate9 acceptance/guard,registration/approval gates,genuine47-event chain,recorder OFF,130 runtime files and credentials remain unchanged during this mission.The new API/website has no write/order/account routes,provider connection or scheduler.
''')
 report('VALIDATION_RESULTS.md',f'''# Validation results

| Validation | Passed | Failed | Scope |
|---|---:|---:|---|
| New Python/API tests |{new['tests']}|0|Serialized ranks,dates/future-prefix invariance,HMM probabilities/fit boundaries,weights/caps/conditioning,infeasibility,matched controls,explicit unavailable metrics,read-only API,hash refusal and runtime preservation |
| Existing regressions |{regression['tests']}|0|Existing optimizer,causal filtering and Rank tests;2 fit-oriented tests deliberately deselected;no market fit |
| Frontend Node tests |90|0|87 existing plus3 new source/label/interface tests |
| Real Firefox assertions |20|0|Five rendered views,date/sort/baseline controls,strict refusal,390/768/1500 widths,dark/light,source classes,GET-only traffic,no account/order/broker requests |

Python total:{new['tests']+regression['tests']} passed,0 failed.TypeScript `tsc --noEmit` and the additive Vite production build pass.The deterministic replay reproduces all33 dated payloads exactly,SHA256 `{manifest['sha256']}`.No new real-market model fit,HMM fit,performance backtest or operational trade regression ran.

Exact result XMLs/logs/hashes are in `test_receipt.json`.Initial development failures and repeated runs are retained,not pooled into the final counts.The browser originally exposed unreliable native-select keyboard automation;explicit Previous/Next date and baseline controls were added and passed trusted pointer checks.Real browser screenshots and network events are retained under `browser/`.A harmless missing favicon404 and bundler warnings about dependency `use client` directives do not affect rendering;no JavaScript runtime error was observed.The existing Starlette/httpx test-client deprecation warning is recorded without changing dependencies.

Executed commands from repository root:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/btp_strategy_demo/v1/test_demo.py --basetemp=outputs/btp_strategy_demo/v1/scratch/pytest_complete --junitxml=outputs/btp_strategy_demo/v1/python_tests_complete.xml
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/nse_mvo_stability/tests/test_optimizer.py research/nse_alpha_repair/tests/test_filtering.py research/rama_rank/tests/test_rank.py -k 'not refit_scaling_and_fit_are_training_only_and_deterministic and not training_only_imputation_and_deterministic_xgb' --basetemp=outputs/btp_strategy_demo/v1/scratch/regressions --junitxml=outputs/btp_strategy_demo/v1/regressions.xml
PYTHONPATH=. .venv/bin/python -B research/btp_strategy_demo/v1/build.py --verify-reproducibility
PYTHONPATH=. .venv/bin/python -B research/btp_strategy_demo/v1/verify_browser.py
```

Browser verification requires the guide's read-only server.The validation server was stopped afterward;no unattended process/job is needed.From `paper_trading/frontend`,run `npm test`, `./node_modules/.bin/tsc --noEmit` and `./node_modules/.bin/vite build --config vite.strategy-demo.config.ts`.For later reruns,use fresh scratch/result filenames;do not overwrite sealed receipts.
''')
 report('PRESERVATION_RECEIPT.md',f'''# Preservation PASS relative to this mission's starting state

All {state['protected_files']:,} protected research/source/output files match exactly.All130 runtime files and the runtime file set are unchanged.Frozen Ridge SHA256 `{state['model_sha256']}`;candidate9 protocol `{state['candidate_protocol_hash']}`,processing `{state['processing_hash']}` and its full pin validator remain exact.

The genuine ledger is still47 events,head `{state['ledger']['head']}`,zero predictions/outcomes,MODE OFF.Candidate9 remains OFF/paused with null design/passive/start/review approvals.Active registry approval/activation remain false;the proposed external registration file remains absent.All prior result/protocol/report/receipt bytes present at entry are preserved.Credentials were neither read nor hashed;their metadata is unchanged.

The starting audit records pre-existing mapping/cache/old-distribution drift,so no blanket claim that all older broad snapshot or packaging checks passed is made.No such drift was repaired or introduced here.Transient dependency caches were excluded from this mission's scientific preservation baseline;the old app/source/distribution and runtime files present at entry were included.

Only the new source files in `CHANGED_FILES.json` and this output namespace were added.No existing file was modified.No recorder/account engine,auth/provider setting,registration,approval,source collection,model fitting,market backtest,scheduler,broker/order route,purchase or external submission occurred.The validation-only read server and headless browser were stopped after checks.
''')
 report('FINAL_STATUS.md',f'''# Working offline faculty research demonstrator

All four research configurations are available in the common interface at the default archived date.S1 replays stored Ridge Top10;S2 calculates a constrained Ridge-mean/plain-risk preview;S3 changes only the covariance to stored HMM risk;S4 replays the existing combined RAMA-X target with its own date/panel and controls.Equalweight,minimum-variance,no-HMM/conventional,no-MVO and no-turnover-penalty controls are exposed where supported.The QuantLab frontend has all five requested research views and read-only evidence endpoints.

The33 dated snapshots reproduce exactly.No new financial model or performance experiment was created.New code is additive;exact paths are in `CHANGED_FILES.json`.Faculty startup is a single local Uvicorn command in `FACULTY_DEMO_GUIDE.md`;no credentials,broker startup or original trading frontend build is required.

Validation:{new['tests']+regression['tests']} Python tests,90 Node tests and20 real-browser assertions pass with0 final failures.TypeScript,production build and deterministic replay pass.Preservation:{state['protected_files']:,} protected files and130 runtime files unchanged;genuine47-event ledger/head and recorder OFF retained.Starting mapping/cache/old-distribution drift is explicitly documented rather than relabeled a new failure or repaired.

Remaining blockers are scientific,not demo startup:qualified historical availability/identity/action/universe evidence,compatible cross-family outcomes,real executable prices/costs and separate prospective approvals.No net returns,Sharpe,CAGR,execution performance or genuine alpha is available.No data rights,registration,recording,activation,scheduling or trading authority is granted.

Recommendation:use the prepared read-only demo for the6November review,show its refusal states and explain the actual negative/uncertain findings.Do not promote its allocations into current orders or its exploratory results into prospective alpha.
''')
 # Bind exactly the additive source/build/data/reports; dependency caches are not evidence.
 paths=[ROOT/f for f in SOURCE_FILES]+[p for p in OUT.rglob('*') if p.is_file() and not any(x in p.parts for x in ['vite-cache','__pycache__']) and p.name!='completion_receipt.json']
 save('completion_receipt.json',dict(sealed_at_utc=datetime.now(timezone.utc).isoformat(),schema='BTP_READ_ONLY_DEMO_COMPLETION_V1',
  sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(paths))},state='OFFLINE_RESEARCH_DEMONSTRATOR_COMPLETE',
  no_operational_authority=True,new_alpha_evidence=False))
 verify()
if __name__=='__main__':
 if sys.argv[1:]==['--verify']:verify()
 elif not sys.argv[1:]:main()
 else:raise SystemExit('Use --verify for read-only verification')
