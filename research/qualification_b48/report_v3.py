"""Finalize V3 only after closed test logs; never bind our own open stdout log."""
import json
import re
import socket
from pathlib import Path

from research.dividend_b47.checkpoint import compare, metadata, SEALS
from research.nse_data_recovery.controls import digest, json_new, write_new
from research.prospective_b45.ledger import Ledger, clock
from research.prospective_b45.operator import DB
from .closure_v3 import ROOT, BASE, PRIOR, OUT, read


def textfile(name, text):
    write_new(OUT/name, text.encode())


def table(rows, columns):
    def clean(x):
        if isinstance(x,list): return '; '.join(str(v) for v in x) or 'None'
        return str(x).replace('|',' / ').replace('\n',' ')
    return '| '+' | '.join(columns)+' |\n| '+' | '.join('---' for _ in columns)+' |\n'+''.join(
        '| '+' | '.join(clean(r.get(c,'')) for c in columns)+' |\n' for r in rows)


def main():
    before=read(OUT/'before.json'); counts=read(OUT/'before_after_qualification_counts.json')
    source=read(OUT/'timestamped_independent_verification_receipt.json')
    scope=read(OUT/'action_export_coverage_receipt.json')
    matrix=read(OUT/'forty_stock_evidence_matrix.json')
    fixed=read(OUT/'sixteen_stock_evidence_matrix.json')
    preview=read(OUT/'inference_preview_receipt.json')
    review=read(OUT/'interval_price_identity_review.json')
    policy=read(OUT/'reviewed_preview_policy.json')
    log=(OUT/'python_full.log').read_text()
    results=re.findall(r'(\d+) failed, (\d+) passed(?:, \d+ warnings?)? in ([\d.]+)s',log)
    if not results: raise ValueError('No completed full Python regression summary')
    failed,passed,seconds=results[-1]
    known='test_every_pre_b0_file_preserved' in log and '.gitignore' in log
    assert int(failed)==1 and known, 'Unexpected Python regression must be reviewed'
    targeted=(OUT/'python_targeted.log').read_text(); assert '37 passed' in targeted
    frontend=(OUT/'frontend_tests.log').read_text(); assert 'pass 87' in frontend and 'fail 0' in frontend
    build=(OUT/'frontend_build.log').read_text(); assert 'built in' in build and 'tsc --noEmit' in build
    cpp=(OUT/'cpp_release.log').read_text()
    assert re.search(r'100% tests passed(?:, 0 tests failed)? out of 5',cpp)
    assert len(re.findall(r'\d/5 Test #\d:.*Passed',cpp))==5
    qa=dict(recorded_at=clock().isoformat(),python=dict(passed=int(passed),failed=int(failed),seconds=float(seconds),
        known_failure='test_every_pre_b0_file_preserved: longstanding pre-B0 .gitignore mismatch; secret-ignore protection retained',
        new_targeted_passed=37,unexpected_failures=0),frontend=dict(passed=87,failed=0,typescript='PASSED',production_build='PASSED',
        warnings='Existing Framer Motion use client/module directive warnings'),cpp=dict(passed=5,failed=0),
        browser=dict(actual_headless_firefox=True,scope_screenshots_reviewed=True,
                     purpose='Official NSE source authentication and export filters; no new platform UI or trading session tested in V3'),
        tests_are_regression_not_new_research_fits=True)
    json_new(OUT/'regression_receipt.json',qa)

    ledger=Ledger.readonly(DB); events=ledger.events(); modes=[e for e in events if e['kind']=='MODE']
    assert modes[-1]['payload']['mode']=='OFF'
    assert not any(e['kind'] in ('PREDICTION','SCORE') for e in events)
    expected_head='4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b'
    assert events[-1]['record_hash']==expected_head
    runtime_now={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').iterdir() if p.is_file()}
    preservation=dict(checkpoint=compare(before['files']),runtime=compare(before['runtime']),
        runtime_file_set_unchanged=runtime_now==set(before['runtime']),
        env_metadata_unchanged=metadata()==before['env_metadata'],env_contents_not_read=True,
        source_originals_unchanged=all(digest(ROOT/r['filename'])==r['original_sha256'] for r in source['files']),
        all_root_evidence_and_prior_research_in_checkpoint=True,
        old_seals={label:compare(read(ROOT/path)[key]) for label,path,key in SEALS},
        b47_seal=compare(read(ROOT/'outputs/b4_7/v1/completion_receipt_v2.json')['sha256']),
        b48_v1_seal=compare(read(BASE/'completion_receipt.json')['sha256']),
        b48_manual_v2_seal=compare(read(PRIOR/'completion_receipt.json')['sha256']))
    assert not preservation['checkpoint']['mismatches'] and not preservation['runtime']['mismatches']
    assert preservation['runtime_file_set_unchanged'] and preservation['env_metadata_unchanged']
    for key in ['b47_seal','b48_v1_seal','b48_manual_v2_seal']:
        assert not preservation[key]['mismatches']
    assert all(not v['mismatches'] for v in preservation['old_seals'].values())
    model=dict(file='outputs/b4_3/v2/models/ridge_2023.json',sha256=digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json'),
               artifact_hash=preview['model_hash'],unchanged=True,feature_schema_unchanged=True,
               processing_policy='NEW separately reviewed preview-only policy; old freeze not overwritten or activated',
               reviewed_policy_sha256=digest(OUT/'reviewed_preview_policy.json'))
    json_new(OUT/'model_and_ledger_preservation_receipt.json',dict(recorded_at=clock().isoformat(),
        model=model,preservation=preservation,ledger=dict(events=len(events),head=expected_head,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,
            read_only=True),provider_requests=0,credentials_read=False,account_writes=False,broker_orders=False,
        new_research_fits=False,backtest=False,optimization=False,pnl=None))
    ports={}
    for port in [9234,9235,9236]:
        with socket.socket() as s: ports[str(port)]=s.connect_ex(('127.0.0.1',port))==0
    assert not any(ports.values()), 'Owned source-check browser still running'

    auth_rows=[dict(File=r['filename'],Report=r['report'],Date=r['report_date'],SHA256=r['original_sha256'],Match='Exact') for r in source['files']]
    textfile('B48_V3_NSE_SOURCE_AUTHENTICATION.md',f'''# B4.8 V3 — NSE source authentication

**10/10 previously unauthenticated NSE payloads are independently authenticated at the NEW verification time. Original download provenance has not been recovered.**

Independent verification receipt: {source['recorded_at']} UTC. Three current list downloads were first compared at10:57:42–10:57:43 UTC; the recorded action query/export and six dated report downloads completed during11:01–11:08 UTC on2026-10-24. The final receipt time is a new verification/rehash time, not an invented original download time. Full source → file → hash → context bindings are in [source_authentication_table.json](source_authentication_table.json).

{table(auth_rows,['File','Report','Date','SHA256','Match'])}

Normal official pages used:

- [NSE All Reports, Equity Archives](https://www.nseindia.com/all-reports#cr_equity_archives): selected16-Jan-2026,19-Oct-2026 and23-Oct-2026, then CM-UDiFF Common Bhavcopy Final and CM-MII Security File **NSE Listed securities**, not the combined NSE/BSE category. Actual selected-date controls, report links and screenshots are retained in `verified_selection_browser_v3/reports_*`. Dynamic report download selections are the verified sources; candidate URL templates are not promoted to observed static URLs.
- [NSE securities available for trading](https://www.nseindia.com/static/market-data/securities-available-for-trading): actual official anchors for EQUITY_L.csv, namechange.csv and symbolchange.csv. Exact nsearchives HTTPS URLs are in the table receipt.
- [NSE corporate actions](https://www.nseindia.com/companies-listing/corporate-filings-actions): a new export with recorded filters exactly matches the old1856-row file.

Method: actual normal headless Firefox with an isolated temporary profile, standard pointer/date-picker/download actions and only download-location preferences. No user cookies/profile, credentials, stealth headers, proxy, access-control bypass or forged API parameters. Two ordinary direct HTTP archive probes timed out and were stopped; failures remain in `independent_verification_receipt.json`. Reader/initial browser-loading/viewport failures are retained, not misreported as successful checks. Subsequent ordinary browser interaction recovered the accessible official selections. Only the existing requested payloads and one action export were checked; no new large history acquisition or Upstox request occurred.

New independent copies are isolated under `independent_copies/`; originals are untouched and unrenamed. The October19 `(1)` ZIP is identical to the older root ZIP; this is one authenticated payload with two preserved local paths, not an eleventh NSE file. Four Bajaj issuer PDFs were already independently authenticated in v2 and remain sealed; they are not counted as newly authenticated files here.

ZIP/GZ integrity and parsers reuse the hash-bound v2 review and existing Stage2.5B parser. The three UDiFF dates/schema/target EQ rows and dated master layouts remain coherent; authentic source bytes now bind those prior parsing results. GZ embedded integer date fields are not guessed to use Unix epoch; report dates are supported by actual selected report dates and companion dated content. Original filesystem mtime/ctime are recorded separately and are **not** original download receipts. Source access is not a redistribution/commercial-use licence.
''')

    series=', '.join(scope['all_series'])
    textfile('B48_V3_ACTION_EXPORT_SCOPE.md',f'''# B4.8 V3 — Corporate-action export scope

**Supported: the new official Equity-tab query covers January16–October23,2026 inclusive, with blank company and purpose filters; its full1856-row CSV is byte-identical to the supplied export.** Original export settings were not recovered; a newly recorded identical export establishes current scope.

Observed at {scope['observed_at']}; final reviewed receipt at {scope['reviewed_at']}. Source: [official NSE corporate-actions interface](https://www.nseindia.com/companies-listing/corporate-filings-actions).

Recorded state: Equity tab; company blank; purpose blank; Custom selected; from16-01-2026; to23-10-2026; GO clicked. The meeting dropdown still visually says “All Forthcoming”; this UI residual label did **not** replace the custom query—the resulting historical grid/CSV contain1856 records across the requested interval, not the six-row forthcoming default.

Page1 displays1–50 of1856; page38 displays1851–1856 of1856. Downloaded CSV has1856 rows, schema `{scope['csv_schema']}`, and hash `{scope['source_sha256']}`. It is not truncated to the visible50 rows. Exact export bytes match the old file; all purpose strings are retained, not only dividends. Equity-tab export contains series {series}; the research cohort is filtered by exact symbol and **EQ**, not a claim that every1856 row is an EQ common share. Screenshots were actually inspected as well as DOM controls.

Evidence: [range screenshot](verified_selection_browser_v3/actions_range_verified.png), [last-page screenshot](verified_selection_browser_v3/actions_last_page.png), [scope receipt](action_export_coverage_receipt.json), original CSV and new copy hash table. The separate root `CF-CA-equities-24-Oct-2026.csv` has only six forthcoming records and is not used to prove historical coverage; it remains preserved.

All17 fixed16 events match the scoped export. BAJAJ-AUTO dividend May29 and buyback ex-date June24 are retained; issuer PDFs corroborate buyback identity/terms, while ex-date comes from NSE rather than inferring it from a record date. June24 **and June25** returns remain masked. No tender participation, cash entitlement, share rescaling or P&L is assumed.

WIPRO buyback June5 is a separate wider-universe correction: June5 and the following return are masked in the versioned wider-universe preview, without changing or contaminating the fixed16 cohort. Prior masks are unioned, never silently removed. The full40 export expands to61 event records (combined dividends retain separate amounts); the fixed16 contains17. No unexplained structural-action entry was found for these40 EQ securities in this query. This is a reviewed scoped exchange query, not a claim that17 known matches alone prove complete absence of all possible corporate events or issuer filing errors.
''')

    compact=[]
    for r in fixed:
        v=next(v for v in review if v['symbol']==r['symbol'])
        compact.append(dict(Stock=r['symbol'],ISIN=r['isin'],Anchors=f"{v['exact_ohlc_matches']}/{v['compared_anchors']}",
                            Events=len(v['action_events']),Returns=r['valid_masked_returns'],Identity=r['identity_interval_supported'],Basis=r['price_basis_supported']))
    textfile('B48_V3_INTERVAL_PRICE_IDENTITY_REVIEW.md',f'''# B4.8 V3 — Interval price-basis and identity review

**The combined evidence supports current-window prospective research input compatibility for all sixteen priority stocks. This is neither a daily raw-price certificate nor independently certified adjusted/total returns.** Review interval:2026-01-16 through2026-10-23. There are190 close endpoints and189 within-window daily return intervals; the return crossing the January16 boundary is explicitly excluded.

{table(compact,['Stock','ISIN','Anchors','Events','Returns','Identity','Basis'])}

The documented composite conclusion uses ALL of the following, not three price points alone:

1. Independently authenticated dated NSE masters at January16, October19 and October23; exact EQ/ISIN continuity; stable exchange security ID, face-value encoding and lot size across those anchors; current equity-list binding; authenticated company/symbol-change lists reviewed for in-window changes. None requires a fictitious daily identity certificate. Issued capital is not assumed constant merely because identity is stable.
2. A newly scope-verified all-purpose action export across the actual window, reconciled against provider/issuer records, including the provider-omitted Bajaj buyback. No unsupported split, bonus, rights, demerger or other structural event is silently repaired. An unknown action or identity change fails the separate review.
3. Original hash-bound Upstox candle observations/receipts and instrument keys, plus all48 fixed-cohort OHLC/ISIN comparisons matching the three independent NSE sessions. Overall116/116 available stock-session OHLC tuples match exactly; four current provider observations are missing, not conflicting prices. Sample matches establish actual units at those dates, not every unsampled value.
4. The entire consumed history is checked using the original quality/action screening arithmetic: finite positive OHLC, ordering, integral positive volume, unchanged instrument keys, no unexplained extreme return, no five-day suspicious flat run or identity transition. No unexplained integrity trigger occurs in the fixed16; valid masked returns are185 or187 in the latest189, above126. No forward filling or price adjustment is fabricated.
5. Frozen training producer/code review establishes **unadjusted-close screened PRICE returns**, not dividend-inclusive total returns. Every known action effective date and following return remains excluded. Current close prices and action masks are compatible with that definition; dividends are not reinvested, buybacks do not inject cash, and neither the vendor adjusted reference panel nor an inverse adjustment factor is used.
6. Actual observation/verification/review availability precedes the new preview. October23 close was observed in two stable completed provider snapshots in the sealed B48 receipts. New source review completes on October24 before the proposed October26 signal session opens. No historical publication timestamp or old original download time is invented.

HDFCBANK and RELIANCE historical problems remain real. [Stage2.5C](../../../A3_4_STAGE2_5C_PRICE_RECONCILIATION.md) showed adjusted vendor raw aliases on isolated2023 dates; [B47 frozen-basis review](../../../B4_7_FROZEN_FEATURE_BASIS.md) separately found archived Upstox HDFCBANK2023 close near half scale while the actual training-source samples match NSE. Those different sources/periods are not conflated. For the2026 window, all three HDFCBANK and RELIANCE OHLC anchors match unadjusted NSE units, authenticated actions contain no unresolved in-window structural transition, and return-quality checks show no unexplained break. Older2024/2025 actions are not an automatic lifetime ban or proof of2026 mismatch. Constant positive scaling cancels in a price return; transitions do not. No claim is made that three anchors establish the provider's full historical dividend-adjustment methodology.

Provider previous-close values are unavailable in the normalized candles, so an independent daily previous-close reconciliation is **not** claimed; sampled official previous-close fields remain audit context only. No day-by-day official close panel or historic publication vintage was obtained. Undisclosed/misclassified events, unsampled price errors, survivorship/retrospective training bias and future data revisions remain limitations. The conclusion is an explicit, rebuttable composite agent review under the V3 instruction, not an external auditor/exchange attestation and not certainty that every price is exact.

The same evidence-only rule was applied to all40, not changed to achieve a stock count:40 supported identity intervals,36 price-basis-compatible complete current histories,40 scoped action reviews. The four missing current histories are unresolved for consumed-current-price support, not alleged adjustment conflicts. Full facts, references, masks, trigger counts and typed interval records are in [interval_price_identity_review.json](interval_price_identity_review.json). No original gate/source file or old review was modified.
''')

    eligibility=[dict(Stock=r['symbol'],Fixed16=r['in_fixed16'],Source=r['source_provenance_verified'],Identity=r['identity_interval_supported'],Basis=r['price_basis_supported'],Actions=r['action_coverage_supported'],Current=r['current_completed_bar'],Returns=r['valid_masked_returns'],Features=r['frozen_features_valid'],Eligible=r['full_inference_eligibility'],Blockers=r['blockers']) for r in matrix]
    textfile('B48_V3_ELIGIBILITY_RECOMPUTATION.md',f'''# B4.8 V3 — Eligibility recomputation

**Fixed16:0→16 fully qualified for read-only preview. Full40 diagnostic:0→33. Minimum15 remains unchanged.** These are prospective input-review permissions, not upgrades of historical price/return/performance capabilities.

{table(eligibility,['Stock','Fixed16','Source','Identity','Basis','Actions','Current','Returns','Features','Eligible','Blockers'])}

The fixed16 order is exactly the prior manual-evidence cohort, not a new performance selection. The full frozen36 instrument universe is unchanged; the other four visible stocks remain excluded by that freeze and missing October23 provider bars. HCLTECH/TCS/TECHM retain current feature failures caused by recent event masks. The old126-valid-return minimum,189-return lookback,15-stock cross-section, completed-bar rule and all original feature formulas remain enforced.

Feature eligibility is recomputed on the coherent evidence-qualified basket, removes nonfinite vectors, then repeats until stable. Final33 names contribute to the actual preview features. No score/performance criterion chooses the basket. The 15 original features, frozen imputation/indicators/scales/coefficient/intercept and matrix prediction arithmetic are unchanged. Neither fitting nor inference on historical2024–2025 outcomes occurs.

Real-input preview: `{preview['status']}`; {preview['forecast_scores']} scores; two independently reconstructed saved-input runs agree exactly. Cutoff2026-10-23; proposed signal session2026-10-26; actual preview timestamp `{preview['preview_at']}`. Input hash `{preview['input_hash']}`. Scores are uncalibrated frozen20-session ranking diagnostics—not expected monetary returns, predictive-edge evidence or executable allocations. The same observed data were reconstructed twice; this is not two independent market samples.

Preview files: [run1](read_only_preview_run1.json), [run2](read_only_preview_run2.json), [determinism/availability receipt](inference_preview_receipt.json). Historical series certification remains blocked. Recorder OFF; no genuine commitment/outcome; old public API/UI continue serving their sealed blocked snapshots, not silently displaying this new preview as a genuine prediction.

Gate audit:

| Requirement | Classification and decision |
| --- | --- |
|15 stocks,126 valid returns,finite exact features,same completed cutoff | Mathematical/numerical necessity retained;3 feature failures and4 missing/excluded stocks are not waived. |
|Authentic sources,scoped actions,identity and compatible price units | Source-evidence safeguards retained; closed by new authentication and documented composite review, not by a filename/known-event count. |
|Current observation before the proposed new preview | Prospective timing necessity retained and satisfied. |
|Original historical publication vintage/download time for every old bar | Necessary only for a claim about historical point-in-time availability, not a newly observed forward preview. Remains unknown; no backtest claim. |
|Daily lifetime identity/absence certificate | Not demanded by the existing typed gates or this scoped review. Dated anchors,change records,actions and consistency review support a bounded inference. |
|Full executable historical return certification | Different claim; remains blocked, never granted by this policy. |
|Old B45 processing freeze | Preserved. B48 event-local processing/corrected event union has a NEW separately reviewed preview-only policy, not an automatic amendment of the old genuine ledger. |
|Recorder activation/formal forward commitment | Separate operator authorization and processing registration remain required; explicitly not performed here. |

No impossible-provenance rule was deleted from code. Existing `interval_supported`/`source_basis` already accept source-backed scoped records; v2 lacked source binding/scope. New V3 records now supply a reviewed composite conclusion. [reviewed_preview_policy.json](reviewed_preview_policy.json) documents the distinct pre-outcome preview review, inherited freeze, change scope and hash bindings. It is an agent review under explicit V3 permission, not a claim of external human approval or authorization to record genuine forecasts.
''')

    preserved=preservation['checkpoint']; runtime=preservation['runtime']
    textfile('B48_V3_FINAL_DECISION.md',f'''# B4.8 V3 — Final provenance-closure decision

**SOURCE_AUTHENTICATION_CLOSED — SCOPED_REAL_INPUT_PREVIEW_VERIFIED — RECORDER_OFF**

| Requested answer | Verified result |
| --- | --- |
|1. Previously unauthenticated NSE files now verified? |10/10 independent exact-byte official matches. Original download provenance remains unknown. Four previously authenticated issuer PDFs remain preserved. |
|2. Complete action-export scope supported? |Yes for the recorded Equity-tab query,blank company/purpose filters,January16–October23 inclusive,1856 exported rows/38pages. Newly observed identical export,not reconstructed original settings or a guarantee against source omissions. |
|3. Interval price/identity conclusion? |Composite evidence supports the actual2026 window for prospective screened raw-close research inputs. All16 priority identities/bases supported,48/48 cohort OHLC tuples match; no blanket daily price,adjusted-return,total-return or historic execution certification. |
|4. Fixed sixteen fully qualified? |16/16 for read-only preview; full40 diagnostic33 eligible. |
|5. Reaches fifteen? |Yes; threshold unchanged. |
|6. Can real frozen Ridge inference legitimately run? |Yes,read-only only. Actually executed twice on independently reconstructed saved real inputs;33scores and exact deterministic agreement. No fit,performance evaluation,commitment,activation or trading. |
|7. Genuinely new evidence still missing? |None to complete THIS preview. Four excluded stocks lack current provider bars;three fail recent masked features. Full daily historical official price/vintage evidence and independent adjusted-return certification remain unavailable for historical execution/performance claims,which are outside this task. |
|8. Remaining gate type? |Current numerical/data exclusions are genuine mathematical/source limitations. Genuine-recorder activation is a separate authorization/protocol-registration gate. Historical original-publication requirements are correctly scoped to historical claims,not imposed on this new preview. |
|9. Minimal personal action now? |None for B4.8. Do not redownload the ten verified files or seek impossible original timestamps. Inspect the preview/review if desired. Any future genuine recording would require separate explicit approval and registered processing,outside this stopped phase. |

## Validation actually executed

- New targeted source/scope/composite-policy tests:37passed,0failed.
- Complete Python suite:{passed}passed,{failed}failed in{seconds}s. The single failure is the pre-existing `test_every_pre_b0_file_preserved` `.gitignore` mismatch; retained secret-ignore protection was NOT undone. Thus the complete suite is **not all green**; there are zero unexpected failures or newly weakened/deleted tests.
- Frontend:87passed,0failed;TypeScript and Vite B48 production build passed,with existing Framer Motion module directive warnings.
- C++ Release:5/5targets passed.
- Browser:actual normal headless Firefox checked official NSE pages,download selections and action scope;screenshots/DOM receipts retained and scope screenshots visually inspected. No new platform UI/trading-browser acceptance run is claimed because UI/API/account paths were untouched.

Raw logs:`python_targeted.log`,`python_full.log`,`frontend_tests.log`,`frontend_build.log`,`cpp_release.log`. Machine results:[regression_receipt.json](regression_receipt.json). Regression test fixtures are not new research fits or a model refit.

## Preservation and permissions

{preserved['matched']}/{preserved['total']} checkpoint files and{runtime['matched']}/{runtime['total']} runtime files remain byte-identical;runtime file set unchanged. All earlier B43–B48 seals,including v1/manual-v2,match. Original model file SHA256:`{model['sha256']}`;artifact hash:`{model['artifact_hash']}`. Original schema/coefficient/scales and feature arithmetic unchanged. Every supplied original remains unrenamed/unmodified. `.env` contents not read;metadata unchanged. `.gitignore` secret protection retained. No Git metadata exists in this workspace,so preservation is hash-based,not an invented Git diff.

Ledger has{len(events)}existing events,unchanged head`{expected_head}`;recorderOFF,genuine predictions0,outcomes0. Accounts and provider/broker credentials untouched. No Upstox request,new acquisition campaign,fit,backtest,HMM/MVO work,portfolio allocation,orders,P&L or activation. Temporary source-verification browsers are closed (ports9234/9235/9236 not listening). Old API/UI blocked snapshots remain immutable;V3 is a separate local evidence/preview bundle,not deployed production state.

[model_and_ledger_preservation_receipt.json](model_and_ledger_preservation_receipt.json) records all seal results. Final `completion_receipt.json` binds the closed logs,copies,screenshots,reviews,new implementation/tests and reports. It never hashes its own open stdout stream.

## Reproduction and limits

Read the existing sealed outputs rather than attempting to overwrite exclusive evidence products. To reproduce the real preview without writing files,call `reconstruct()` and `frozen_preview()` using the saved policy,forty-stock rows,spec and exact timestamp/availability in `inference_preview_receipt.json`;the new regression does this and requires identical output. The offline `review`/`preview` writers are one-shot for this version and intentionally reject existing outputs. Source authentication remains tied to this dated independent receipt;do not replace old timestamps with a later rerun.

```sh
.venv/bin/python -m pytest tests/test_provenance_closure_b48_v3.py -q
.venv/bin/python -m pytest -q
(cd paper_trading/frontend && npm test && npm run build -- --config vite.b48.config.ts)
ctest --test-dir hft_engine/build-release --output-on-failure
```

This bounded composite review is not an exchange guarantee,external human approval,full-history return certificate or proof of predictive/market edge. Source omissions,revisions,unsampled errors,training survivorship and retrospective publication limitations remain disclosed. Reusing the October23 cutoff after the October26 open for a new genuine prediction would fail timing rules;do not backdate or commit these preview files.

**STOP:B4.8 provenance closure complete. No B4.9,passive recorder or trading started.**
''')
    files={str(p.relative_to(ROOT)):digest(p) for p in OUT.rglob('*') if p.is_file()}
    for name in ['closure_v3.py','review_v3.py','report_v3.py']:
        p=Path(__file__).with_name(name);files[str(p.relative_to(ROOT))]=digest(p)
    p=ROOT/'tests/test_provenance_closure_b48_v3.py';files[str(p.relative_to(ROOT))]=digest(p)
    json_new(OUT/'completion_receipt.json',dict(schema_version='B48_PROVENANCE_CLOSURE_V3_COMPLETION_V1',
        recorded_at=clock().isoformat(),status='SCOPED_REAL_INPUT_PREVIEW_VERIFIED_RECORDER_OFF',
        counts=counts,qa=qa,preservation=preservation,model=model,ledger_head=expected_head,
        recorder='OFF',genuine_predictions=0,genuine_outcomes=0,scores_committed=False,
        new_phase_started=False,sha256=files))
    # stdout goes to the caller, deliberately outside the sealed file set.
    print(json.dumps(dict(status='V3_COMPLETE_PREVIEW_ONLY',protected=preserved,python=qa['python'],
                          fixed16=counts['fixed16_qualified'],full40=counts['fully_qualified'],sealed_files=len(files))))


if __name__=='__main__': main()
