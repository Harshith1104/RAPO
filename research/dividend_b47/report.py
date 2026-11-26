"""Exclusive final reports from executed audit/QA receipts, never placeholder PASS."""
import json,re,socket
from collections import Counter
from pathlib import Path
from paper_trading.b3_config import ROOT
from paper_trading.dividend_api import evidence
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.prospective_b45.ledger import clock,Ledger
from research.prospective_b45.operator import DB
from .checkpoint import OUT,SEALS,compare,metadata

def table(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+ '|'.join(['---']*len(headers))+'|\n'+''.join('| '+' | '.join(str(c) for c in row)+' |\n' for row in rows)

def main():
    d=evidence();c=d['counts'];t=json.loads((OUT/'training_basis.json').read_text());actions=json.loads((OUT/'corporate_actions.json').read_text());before=json.loads((OUT/'before.json').read_text())
    sealed={name:compare(json.loads((ROOT/path).read_text())[key]) for name,path,key in SEALS}
    preservation=dict(checkpoint=compare(before['files']),seals=sealed,runtime=compare(before['runtime']),env_metadata_unchanged=metadata()==before['env_metadata'],env_contents_not_read=True,
        pre_b0=compare(json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())['files']))
    assert not preservation['checkpoint']['mismatches'] and not preservation['runtime']['mismatches'] and preservation['env_metadata_unchanged']
    assert all(not v['mismatches'] for v in sealed.values());assert preservation['pre_b0']['mismatches']==['.gitignore']
    ledger=Ledger.readonly(DB);ev=ledger.events();assert not any(e['kind'] in ('PREDICTION','SCORE') for e in ev)
    modes=[e for e in ev if e['kind']=='MODE'];assert modes[-1]['payload']['mode']=='OFF'
    ports={}
    for port in (8010,5174,9232):
        with socket.socket() as s:s.settimeout(.2);ports[str(port)]=s.connect_ex(('127.0.0.1',port))==0
    assert not any(ports.values()),ports
    py=(OUT/'python_full.log').read_text();matches=re.findall(r'(\d+) failed, (\d+) passed.*?in ([\d.]+)s',py)
    assert matches and int(matches[-1][0])==1 and 'test_every_pre_b0_file_preserved' in py,py[-3000:]
    failed,passed,seconds=matches[-1];assert int(passed)>=799
    assert '45 passed' in (OUT/'python_targeted.log').read_text();assert 'pass 84' in (OUT/'frontend_tests.log').read_text()
    assert 'built in' in (OUT/'build_final.log').read_text();assert '100% tests passed' in (OUT/'cpp.log').read_text()
    nse=json.loads((OUT/'nse_sample_recheck.json').read_text());assert len(nse['records'])==10 and all(r['absolute_difference']==0 for r in nse['records'])
    for a in nse['archives']:assert digest(ROOT/a['file'])==a['sha256']
    b=json.loads((OUT/'browser-v4/acceptance.json').read_text());ui=json.loads((OUT/'browser-v4/dividend_acceptance.json').read_text());assert b['headless_firefox'] and ui['actual_firefox']
    json_new(OUT/'preservation.json',preservation)
    qa=dict(python=dict(passed=int(passed),failed=int(failed),seconds=float(seconds),known_failure='test_every_pre_b0_file_preserved: pre-B0 .gitignore mismatch; secret-ignore protection retained',new_cases=45),frontend=dict(passed=84,failed=0,typescript='PASSED',production_build='PASSED_WITH_EXISTING_FRAMER_MOTION_USE_CLIENT_WARNINGS'),cpp=dict(passed=5,failed=0),firefox=b,dividend_ui=ui,services_listening=ports,nse_recheck=dict(original_archives=2,integrity='PASSED',matching_training_closes=10,return_series_certification=False),
        browser_attempts=dict(v1='FAILED transient mobile SELL1 fill-toast assertion; read-only SQLite inspection confirms BUY5/SELL2/SELL1 FILLED; trace retained',v2='FAILED10sec backend restart readiness budget; all UI trades/accounting passed before restart',v3='FAILED mobile control still disabled during React pending-state cleanup; desktop BUY/SELL executed',v4='PASSED complete acceptance on fresh DB; bounded45sec restart readiness and enabled-mobile-control wait; no transaction/freshness assertions relaxed'))
    json_new(OUT/'regression_receipt.json',qa)
    def save(name,body):
        value=body.strip()+'\n';write_new(ROOT/name,value.encode());write_new(OUT/'reports'/name,value.encode())
    save('B4_7_DIVIDEND_POLICY_AUDIT.md',f'''# B4.7 — dividend policy audit

**Confirmed over-rejection, not permission to infer.** The original `DataChain.scoped()` rejects every action in a required window via `ACTION_INTERVAL_EXCLUDED`. All40 candidates have actual dividends. Missing amounts or missing parsed ex-dates are **not** the cause here: both counts are0 in the relevant records. Separate identity, coverage, source-basis, frozen-universe and current-cutoff failures remain.

The producer `research/nse_direct_a35/data.py::screen_symbol` computes close/previous-close−1 and masks the ex-date plus the following return, including dividends. `research/rama_rank/core.py::inputs` requires126 nonmissing returns in189 slots plus valid latest return, full20 momentum and sufficiently populated60-session volatility, then shifts once. It does not require126 action-clean consecutive returns or190 action-free closes. The earlier whole-window/consecutive interpretation was a qualification/reporting defect, not a discovered forecasting error. The sealed B4.5 wrapper also explicitly froze that more conservative action policy: it remains untouched; this correction is a new **read-only qualification version**, not silent recorder-protocol migration.

The independent raw-price example100→95 with ordinary cash dividend5 yields −5% price return and0% simplified gross entitlement-inclusive return. Missing dividend amount does not prevent the former when prices, identity, ex-date and interval coverage are supported; it blocks the latter. Special dividends, splits, rights, bonuses, mergers and demergers are never repaired with this shortcut. No dividend cash was added to real inputs.

`B47_EVENT_LOCAL_V1` removes the blanket ordinary-dividend window rejection only for explicitly supported raw-basis/action/identity evidence, while retaining event-local training masks. Complex/unknown actions and incomplete coverage still block. It is not connected to a write-capable recorder. [Minimal old-rule failure](outputs/b4_7/v1/policy_before.log) executed:1 failure. The corrected rule and44 other cases subsequently passed. No old test was weakened.

**Executed result:**40 histories pass126 valid observations in189;34 finite vectors at old cutoff;0 fully qualified. Under unchanged independent gates no genuine prediction or outcome was created. Old reports/decisions remain hash-identical. Statistical promotion thresholds, fitted models, coefficients and all old source receipts are unchanged.

Evidence: [policy](research/dividend_b47/policy.py), [audit](research/dividend_b47/audit.py), [tests](tests/test_dividend_b47.py), [funnel](outputs/b4_7/v1/funnel.json).''')
    sample_rows=[[a['symbol'],a['date'],a['training_source_close'],a['nse_close'],a['provider_close'],f"{a['provider_to_training_ratio']:.10f}"] for a in t['official_samples']]
    overlap_rows=[[a['symbol'],a['joint_screened_returns'],f"{a['max_abs_return_difference']:.12g}",f"{a['mean_abs_return_difference']:.12g}"] for a in t['actual_training_era_provider_overlap']]
    save('B4_7_FROZEN_FEATURE_BASIS.md',f'''# B4.7 — independently inspected frozen feature basis

**Arithmetic established; whole-history economic provenance not independently certified.** Actual training uses `rama_rank.data.prepare`→`FreeSourceStore`→the v2 screened exchange-derived tejhq close-price-return panel. The separately downloaded back-adjusted reference panel is not used. These are exploratory unadjusted-close price returns with quality/action masks, not dividend-adjusted or dividend-inclusive total returns. Merely naming a column Close is not the evidence: original values, saved screened returns, producer arithmetic and official sample closes were checked.

All40×1733 session grids were reconstructed from original normalized OHLC/ISIN/previous-close data and archived actions using the unchanged screen. All masks match; maximum admitted-return error is0.0 for every stock. Saved36-column Ridge input returns match exactly. This is source/processing reproduction, not a new historical forecasting experiment. Source snapshot/action completeness, historical publication vintage and entire unit continuity remain unverified independently; no global VERIFIED_RAW_PRICE_RETURN capability was issued.

## Actual training-source / official NSE / archived Upstox values

{table(['Stock','Session','Training close','NSE close','Upstox close','Upstox/training'],sample_rows)}

Eight archived provider comparisons across four securities and two isolated2023 dates do not certify complete return intervals. Training-source values match NSE in these samples, including HDFCBANK; archived Upstox HDFCBANK is near half-scale. Separately, this phase re-opened both original NSE ZIPs, reverified their SHA-256 and ZIP integrity, and freshly compared all five requested EQ securities: **10/10 training-source closes match NSE exactly**, including RELIANCE2444.10 on January16 and2552.55 on June15. See [fresh original-ZIP recheck](outputs/b4_7/v1/nse_sample_recheck.json). Constant positive scaling cancels in a price return; scale transitions do not. Do not infer a complete dividend-adjustment convention from agreement or constant scaling.

The two original ZIP hashes remain `0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3` and `872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4`.

## Actual archived provider overlap with training-era returns

{table(['Stock','Joint screened returns','Maximum absolute difference','Mean absolute difference'],overlap_rows)}

All{sum(a['joint_screened_returns'] for a in t['actual_training_era_provider_overlap'])} matched returns are within the existing5bps exploratory comparison tolerance, not an independence certificate. These are genuine archived2017–2023 provider observations, distinct from the new2026 panel. The exact training/new2026 overlap is0 sessions. Auxiliary2026 comparisons remain in the unchanged [B4.6 reconciliation](outputs/b4_6/v2/overlap_reconciliation.json).

## Frozen features and transformations

{table(['Ordered feature','Definition'],[
['ret1','last screened decimal return'],['ret5','compound5; all5 required'],['momentum20','compound20; all20 required'],['logsum60','log1p sum60 slots, minimum50'],['vol20','sample return SD20, minimum15'],['vol60','sample return SD60, minimum50'],['downside20','RMS negative returns20, minimum15'],['beta60','cov(stock,basket)60 minimum50 / basket variance60'],['relative20','stock20 return minus basket20 return'],['momentum_rank','cross-sectional percentile of momentum20'],['volatility_rank','cross-sectional percentile of vol20'],['market20','compound20 equal-weight basket; >=15 stock returns per session'],['market_vol20','basket SD20, full20'],['breadth','positive stock returns / observed stock returns'],['dispersion','cross-sectional sample return SD']])}

All features shift once. Decimal daily-derived returns and dimensionless rank/beta/proportion units are preserved; vol means return volatility, not trading volume. The original cross-section remains36, never40 by convenience. Frozen training{t['training_start']}..{t['training_cutoff']}; Ridge alpha100. Training-only medians, missing-indicator positions, standardization means/scales, coefficients and intercept are stored unchanged in [the machine audit](outputs/b4_7/v1/training_basis.json). No new preprocessing fit.

Current2026 diagnostics reuse all original screening tests; current ISIN is only an observation key and provider previous-close is unavailable, so those diagnostics cannot establish independent identity/previous-close semantics. TCS/HCLTECH fail recent rolling masks; other numerical vectors are not semantically certified. Model artifact hash `{d['model_hash']}`; original model file SHA-256 `{d['original_model_sha256']}`. No current Ridge inference ran.''')
    eventrows=[[e['symbol'],e['ex_date'],e['dividend_kind'] or e['event_type'],e['amount'] if e['event_type']=='Dividend' else e['ratio'],e['verification']] for e in actions if e['affects_frozen_window']]
    save('B4_7_CORPORATE_ACTION_RECONCILIATION.md',f'''# B4.7 — corporate-action reconciliation

**67 provider records reviewed:66 dividends and1 split.** The historical190-close diagnostic window2026-01-14..2026-10-22 contains58 dividend records and the KOTAKBANK split.64 of the66 full-response dividends are ordinary Interim/Final;2 are explicitly Special (NESTLEIND and TCS). Current190-slot window is2026-01-16..2026-10-23. The original minimal127-close view contained46 action records; these counts concern different scopes, not missing events.

Every event's observed ISIN/key, ex-date, provider announcement date, record date, amount, currency/units as parsed from its literal terms, source URL, response SHA-256, retrieval timestamp, independent verification status and feature treatment are in [the full event audit](outputs/b4_7/v1/corporate_actions.json). No missing amount/ex-date explains the blanket rejection. Provider announcement dates remain **unverified publication evidence**, even where a nearby issuer board date exists. Returned events are not proof of complete event absence elsewhere.

## Focused independent primary-source review

TCS ex-dates2026-05-25,07-15,10-14 and amounts INR31,12,12 per share agree between the [official NSE action table]({__import__('research.dividend_b47.audit',fromlist=['NSE_TCS']).NSE_TCS}) and [issuer dividend table]({__import__('research.dividend_b47.audit',fromlist=['TCS']).TCS}). The issuer also identifies separate INR11 interim and INR46 special entitlements with record date2026-01-17. That page establishes amount/record, **not** the January16 ex-date; it does not independently validate provider announcement dates. Payment dates are not ex-dates and a scheduled October30 payment was not treated as already received.

INFY INR25 and2026-06-10 ex/record dates agree between [NSE's CM action table]({__import__('research.dividend_b47.audit',fromlist=['NSE_INFY']).NSE_INFY}) and the [issuer's tax/dividend communication](https://www.infosys.com/investors/shareholder-services/dividend-tax.html). The issuer distinguishes April23 board recommendation from June10 record date and shareholder approval; no historical publication clock was invented.

HDFCBANK's [April18 issuer filing hosted by NSE]({__import__('research.dividend_b47.audit',fromlist=['HDFC']).HDFC}) corroborates INR13 per share and June19 record date. It also describes an earlier bonus-adjusted special cash payment, illustrating why share units matter. The filing alone is not an ex-date source; provider June19 ex-date remains uncorroborated in this bounded audit.

Thus **4 dividend records independently corroborated for ex-date/amount/record;3 partially corroborated for amount/record;59 remaining provider-only dividends**. This is not66 reconciled dividends, complete coverage, or verified total-return inputs. No new bulk provider requests.

The [Upstox action documentation](https://upstox.com/developer/api-documentation/get-corporate-actions/) describes amounts, ex-dates and other event fields, but no complete-absence guarantee was found. The [daily candle documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) specifies OHLCV/timestamps; a universal dividend-adjustment promise was not found. This is a scoped documentation finding, not proof of raw basis.

Official pages were inspected through web extraction. [Reviewed facts](outputs/b4_7/v1/official_review.json) have their own fact hash and review timestamp; original-source-byte SHA-256 is null. Do not relabel that fact hash as an NSE PDF checksum or historical publication time.

## Window events and decisions

{table(['Stock','Provider ex-date','Type','INR/share or split ratio','Independent status'],eventrows)}

No cash was added to any actual feature. Every observed event retains the original ex-date/following-return mask. Special cash entitlements, the KOTAK1:5 split, four unresolved ISIN chains, rights/demerger uncertainties and unknown provider basis are not resolved by deleting dividend records. Classification is reconciliation-required for complex/special windows and price-basis-unknown otherwise. Verified raw/adjusted/total-return classifications exist in the mathematical interface, but are not granted to these real histories.''')
    stages=[['Aligned127 closes',40,c['aligned127']],['197 consecutive raw returns',40,c['raw126']],['No action in entire window',c['old_no_action_windows'],'Not required for known ordinary dividend; event masks retained'],['Trailing consecutive screened126',c['old_trailing_consecutive126'],'Diagnostic only, not actual126-in189 training rule'],['126 valid screened returns in189','Previously obscured',c['valid126_in189']],['Frozen universe',36,c['frozen_universe']],['Finite screened features at old cutoff',34,c['numeric_screened_features']],['Independent identity support',0,0],['Independent complete action coverage',0,0],['Independent compatible price basis',0,0],['Current completed cutoff present',0,0],['Fully qualified',0,0]]
    matrix=[[r['symbol'],r['aligned_closes'],r['valid_returns_in189'],r['dividend_events'],r['independently_reconciled_dividends'],'yes' if r['numeric_features_at_last_observed_cutoff'] else 'no',r['primary_blocker']] for r in d['rows']]
    save('B4_7_40_STOCK_ELIGIBILITY.md',f'''# B4.7 — recomputed forty-stock eligibility

**0 fully qualified; no15-stock cross-section.** Existing7,920 observed candles reused, no synthetic market substitution or new bulk acquisition. All40 have198 aligned/stable closes and197 raw returns through2026-10-22. After original event and quality masks, all40 have181–187 valid returns within189 slots. This is a numerical diagnostic, not independently certified analytical returns.

## Before / after independent checks

{table(['Stage','Before B4.7','B4.7'],stages)}

Stages are evaluated independently, not a misleading cumulative funnel. Finite34 uses the frozen36-stock population; HCLTECH and TCS lack full20-session momentum after recent dividend masks. BAJFINANCE, DRREDDY, KOTAKBANK and NESTLEIND remain outside the frozen population; known historical/current ISIN discrepancies are not spliced. KOTAK's split also needs reconciliation. NESTLEIND and TCS special dividends are not ordinary-cash transformations.

All40 lack independently accepted bounded2026 identity and complete action/price-basis evidence. These are evidence gaps, **not40 demonstrated unit breaks**:0>30% new daily jumps were found. The current completed October23 close is missing for all40; numerical current-cutoff features are therefore0. Original response timestamps cannot certify earlier publication availability. Model semantics must be verified separately from feature-formula availability.

## Per-stock stages

{table(['Stock','Aligned','Valid /189','Window dividends','Ex/amount/record corroborated','Finite old-cutoff features','Primary remaining blocker'],matrix)}

[JSON](outputs/b4_7/v1/eligibility_matrix.json) retains all blockers per stock, identity status, unit findings, original clean-tail counts, cutoff, classifications, ordinary/special counts and per-stock evidence status; [CSV](outputs/b4_7/v1/eligibility_matrix.csv) is the compact export. The old whole-window action rejection was removed in the new audit version, not substituted for independent price certification. Prior B4.6 matrix and decisions remain preserved.''')
    save('B4_7_REAL_INFERENCE_READINESS.md',f'''# B4.7 — real frozen inference readiness

**ABSTAIN.0 eligible stocks<15. No real-input Ridge inference, no prediction commitment and no passive activation occurred.** See [null preview](outputs/b4_7/v1/public_evidence.json) and [unqualified numerical features](outputs/b4_7/v1/numerical_features_NOT_QUALIFIED.json). No scores are fabricated from finite but unqualified vectors.

The unchanged Ridge artifact hash is `{d['model_hash']}`. Original model-file SHA-256 `{d['original_model_sha256']}`. All frozen processing hashes, coefficients, imputation, standardization, indicator positions, alpha100, training cutoff and feature order match their old seals. Statistical promotion rules remain untouched. Reconstructing old source-return arithmetic was not a new fit, forecast evaluation, backtest, HMM/MVO experiment or profitability calculation.

Exact outstanding requirements:

1. For at least15 unchanged frozen-universe candidates over one coherent local feature window, establish dated same-security continuity, stable share units and supported provider/raw-close semantics against credible independent evidence. Small sampled closes or auxiliary vendor agreement cannot establish whole-window semantics.
2. Establish sufficiently complete effective action coverage, ex-dates and entitlement/adjustment conventions. Keep original event-local masks; do not silently add cash, reverse splits or splice rights/demergers. A missing ordinary amount need not block raw-return mathematics; missing price/action/identity support still does.
3. Obtain and validate an actually completed current cutoff with two identical post-close observations separated by≥2sec under the existing30min delay; at the audited cutoff this means2026-10-23. Never backfill a prediction after its first outcome session opens. Later attempts require a new genuinely current cutoff, not this stale one.
4. Confirm at least126 valid returns in189 slots and all15 finite causal features for≥15 simultaneous candidates using the unchanged36-stock cross-section. The recent HCLTECH/TCS masks currently prevent their full20-session features at the old cutoff.
5. A new, explicitly versioned prospective processing commitment/review is needed before using this event-local audit policy in the recorder: the sealed B4.5 wrapper's whole-window action ban and its processing hashes are unchanged. Do not automatically register this audit as recorder authorization. Qualify the next signal and20 actual outcome-session calendar, including any special-session timing, with all input availability preceding generation and generation preceding session opening.
6. Only after these data/processing gates pass may an explicitly authorized, deterministic frozen preview be attempted. Separate operator approval is still necessary to enable passive recording. No activation is granted here; no trading permission follows from research readiness.

Genuine predictions0, outcomes0; recorder OFF; automatic virtual and real brokerage trading disabled. Existing historical alpha conclusions unchanged. B4.7 stops with the auditable negative readiness result.''')
    qa_text=f"Python: {passed} passed,1 known pre-B0 `.gitignore` preservation failure;45 new cases passed. Frontend:84 tests passed, TypeScript and B4.7 production build passed (existing dependency directive warnings). C++:5/5 Release targets passed. Actual headless Firefox—not HTTP-only—passed read-only B4.7 counts/filter/sort/details, old B4.6/5 views, dark/light,375/768/1440px and landscape/text zoom; synthetic WIPRO BUY5, SELL2, mobileSELL1, exact paise/fees, balanced journals, restart persistence and expiry/disconnection blocking. Fresh isolated QA DBs only; no user account reset. Intentional backend disconnection produces expected network console errors, not an asserted console-clean live service."
    answers=[
        'Yes: ordinary-dividend whole-window rejection is over-conservative relative to the actual event-masked training pipeline. Old frozen service/protocol is preserved; corrected qualification is read-only and versioned.',
        'Exchange-derived exploratory unadjusted-close price returns, with all action ex/following intervals and quality failures masked; never dividend cash-inclusive.',
        'Producer arithmetic/masks and saved36 series verified exactly;10 freshly re-opened official EQ closes agree with training source;8 archived Upstox comparisons separately inspected. Whole-history price/action/publication basis is NOT independently certified.',
        'Exact feature formulas are unchanged. Complete Upstox2026 semantic compatibility is NOT established; archived HDFCBANK half-scale and current evidence gaps remain.',
        '4 dividends ex/amount/record reconciled;3 amount/record-only;59 other dividends remain provider-only.67 total action records reviewed,58 dividends inside the190-close diagnostic window.',
        '40 raw/aligned histories;40 pass126 valid in189;36 frozen candidates;34 old-cutoff finite vectors;0 independently supported identity/basis/complete-coverage/current cutoff;0 fully qualified.',
        'Versioned ordinary-dividend blanket-rejection fix and correction of consecutive126 versus126 valid in189 qualification interpretation. Original event masks, model and statistical gates retained. Failing old-rule regression recorded.',
        'Independent bounded identity, complete actions, price-basis compatibility, required current cutoff, recent rolling-feature gaps, four excluded ISIN chains, special/split reconciliation and prospective policy commitment.',
        '0 fully qualified histories.',
        'No;0<15.',
        'No. Explicit ABSTAIN with null predictions; no estimator prediction call on current inputs.',
        'Yes; artifact, original model file, frozen processing hashes and saved preprocessing verified unchanged.',
        f"Yes: checkpoint {preservation['checkpoint']['matched']}/{preservation['checkpoint']['total']}, runtime {preservation['runtime']['matched']}/{preservation['runtime']['total']}; old seals B43 122/122, B44 58/58, B45 118/118, B46 134/134. `.env` metadata unchanged; contents not read. The known pre-B0 `.gitignore` baseline mismatch remains explicitly separate.",
        qa_text,
        'Yes. Original genuine ledger unchanged; recorder OFF, predictions0/outcomes0; no automatic or broker trading.',
        'Establish the coherent current15-stock independent data chain and qualify exact event-screened features; prospectively review/commit the corrected processing version and calendar, then obtain separate explicit operator approval. Do not enable recording from this audit.'
    ]
    save('B4_7_FINAL_GATE_DECISION.md',f'''# B4.7 — final gate decision

**Audit/correction engineering complete; real inference and passive recording remain BLOCKED.** Dividend-related over-rejection was demonstrated and corrected in a new read-only qualification version, not by changing old seals or forcing15 stocks to pass. No new alpha claim.

## Sixteen requested answers

'''+ '\n\n'.join(f'{i}. {a}' for i,a in enumerate(answers,1))+f'''

## Executed verification and reproducibility

{qa_text}

Full logs and [regression receipt](outputs/b4_7/v1/regression_receipt.json), [preservation](outputs/b4_7/v1/preservation.json), [Firefox receipt](outputs/b4_7/v1/browser-v4/acceptance.json) and [dividend UI receipt](outputs/b4_7/v1/browser-v4/dividend_acceptance.json) are versioned. First Firefox attempt v1 failed its transient mobile SELL1 fill-toast assertion, although read-only SQLite inspection confirms all three orders FILLED. Fresh v2 passed trades/accounting but its10sec restart readiness budget expired under concurrent full-suite load. Fresh v3 clicked the mobile control before React cleared pending state after the desktop sell. All traces remain. Fresh v4 reran the full scenario with bounded45sec restart readiness and a wait for the mobile control to become genuinely enabled; no transaction, quote freshness or accounting assertion was removed, and no UI disabled attribute was bypassed. All owned services8010/5174/9232 stopped at handoff. Test suite is not described as fully green while its known preservation mismatch persists. No old files or tests weakened to conceal it.

Backend: `.venv/bin/python -m uvicorn paper_trading.dividend_api:create_app --factory --host 127.0.0.1 --port 8010`.
Frontend: from `paper_trading/frontend`, `B2_API_TARGET=http://127.0.0.1:8010 npm run dev -- --port 5174 --config vite.b47.config.ts`.
Open `http://127.0.0.1:5174/strategy`; audit GET `http://127.0.0.1:8010/api/v1/research/dividends`. These ports were actually tested in Firefox with disabled-provider isolated QA settings; starting the normal factory later may use existing user provider configuration. No credential is embedded in these commands.

Checks: `.venv/bin/python -m pytest -q`; `ctest --test-dir hft_engine/build-release --output-on-failure`; in frontend `npm test` and `npm run build -- --config vite.b47.config.ts`. Browser harness `.venv/bin/python -m paper_trading.verify_dividend_browser --run v5` requires free QA ports and creates fresh isolated DBs; never reuse v1/v2/v3/v4. Audit outputs are exclusive-write; do not rerun the generator into existing v1 or overwrite evidence. For future analysis use a reviewed new output version and preserve this completion receipt.

The B4.7 UI reuses the existing Midnight Glass/Manrope and semantic palette. Design skills guided accessible disclosure, labeled filtering, sortable evidence and mobile-local table scrolling, not a redesign. Its extra entry script is injected by the separate Vite config; all prior sealed HTML/UI/API modules remain untouched. Use that config to include B4.7; the old default command intentionally retains its archived composition.

Read [policy](B4_7_DIVIDEND_POLICY_AUDIT.md), [basis](B4_7_FROZEN_FEATURE_BASIS.md), [actions](B4_7_CORPORATE_ACTION_RECONCILIATION.md), [40-stock matrix](B4_7_40_STOCK_ELIGIBILITY.md) and [next requirements](B4_7_REAL_INFERENCE_READINESS.md). No model refit, historical experiment, data bulk download, backdated record, trading or recorder activation. **STOP after B4.7.**''')
    files=[p for p in OUT.rglob('*') if p.is_file()]+list(ROOT.glob('B4_7_*.md'))+list((ROOT/'research/dividend_b47').glob('*.py'))+[ROOT/a['file'] for a in nse['archives']]+[ROOT/p for p in ['tests/test_dividend_b47.py','paper_trading/dividend_api.py','paper_trading/verify_dividend_browser.py','paper_trading/frontend/vite.b47.config.ts','paper_trading/frontend/src/b47-addon.tsx','paper_trading/frontend/src/ui/DividendResearch.tsx','paper_trading/frontend/src/ui/dividend.css','paper_trading/frontend/tests/dividend.test.mjs']]
    json_new(OUT/'completion_receipt.json',dict(schema_version='B47_COMPLETION_V1',recorded_at=clock().isoformat(),status='ENGINEERING_COMPLETE_REAL_INFERENCE_BLOCKED',fully_qualified_stocks=0,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,
        model_unchanged=True,ledger_head=ev[-1]['record_hash'],no_provider_requests=True,no_fit=True,no_current_inference=True,no_trading=True,preservation=preservation,qa=qa,
        sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(files))}))
    print(json.dumps(dict(counts=c,python=qa['python'],preservation=preservation,services_listening=ports),indent=2))

if __name__=='__main__':main()
