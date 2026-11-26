"""Finalize B4.8 only from closed, executed QA and original-byte evidence.

Run without redirecting stdout to the directory being sealed. Reports and
receipts are exclusive new files; no archived report or user state is changed.
"""
import json
import re
import socket
from pathlib import Path

from paper_trading.b3_config import ROOT
from paper_trading.qualification_api import evidence
from research.dividend_b47.checkpoint import SEALS, compare, metadata
from research.nse_data_recovery.controls import digest, json_new, write_new
from research.prospective_b45.ledger import Ledger, clock
from research.prospective_b45.operator import DB
from .prepare import OUT


def table(headers, rows):
    def cell(v):
        return str(v).replace('|', '\\|').replace('\n', ' ')
    return ('| ' + ' | '.join(headers) + ' |\n|' + '|'.join(['---'] * len(headers)) + '|\n'
            + ''.join('| ' + ' | '.join(cell(v) for v in row) + ' |\n' for row in rows))


def main():
    read = lambda p: json.loads(p.read_text())
    data = evidence()
    c = data['counts']
    before = read(OUT / 'before.json')
    acquisition = read(OUT / 'acquisition_receipt.json')
    model = read(OUT / 'model_hash_check.json')
    requirements = read(OUT / 'manual_evidence_requirements.json')
    plan = read(OUT / 'evidence_plan.json')
    official = read(OUT / 'official_facts.json')
    events = read(OUT / 'corporate_action_reconciliation.json')
    action_delta = read(OUT / 'action_revisions.json')
    protocol = read(OUT / 'protocol_draft.json')
    previous = read(ROOT / 'outputs/b4_7/v1/funnel.json')
    seals = {name: compare(read(ROOT / path)[key]) for name, path, key in SEALS}
    seals['B47_V2'] = compare(read(ROOT / 'outputs/b4_7/v1/completion_receipt_v2.json')['sha256'])
    preservation = dict(
        checkpoint=compare(before['files']), b47_original_checkpoint=compare(read(ROOT / 'outputs/b4_7/v1/before.json')['files']),
        seals=seals, runtime=compare(before['runtime']),
        pre_b0=compare(read(ROOT / 'outputs/b0/v1/protected_before.json')['files']),
        env_metadata_unchanged=metadata() == before['env_metadata'],
        env_contents_not_printed_or_hashed=True,
        credentials_used_only_via_existing_secure_loader=True)
    assert not preservation['checkpoint']['mismatches']
    assert not preservation['runtime']['mismatches'] and preservation['env_metadata_unchanged']
    assert not preservation['b47_original_checkpoint']['mismatches']
    assert all(not result['mismatches'] for result in seals.values())
    assert preservation['pre_b0']['mismatches'] == ['.gitignore']
    ledger = Ledger.readonly(DB)
    ledger_events = ledger.events()
    modes = [e for e in ledger_events if e['kind'] == 'MODE']
    assert modes[-1]['payload']['mode'] == 'OFF'
    assert not any(e['kind'] in ('PREDICTION', 'SCORE') for e in ledger_events)
    head = ledger_events[-1]['record_hash']
    assert head == '4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b'
    listening = {}
    for port in (8010, 5174, 9232):
        with socket.socket() as s:
            s.settimeout(.2)
            listening[str(port)] = s.connect_ex(('127.0.0.1', port)) == 0
    assert not any(listening.values()), listening

    py = (OUT / 'python_full.log').read_text()
    match = re.findall(r'(\d+) failed, (\d+) passed.*?in ([\d.]+)s', py)
    assert match and match[-1][0:2] == ('1', '842')
    failed_cases = re.findall(r'^FAILED (\S+)', py, re.MULTILINE)
    assert failed_cases == ['paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved']
    assert 'AssertionError: .gitignore' in py
    assert '43 passed' in (OUT / 'python_targeted.log').read_text()
    assert 'pass 87' in (OUT / 'frontend_tests.log').read_text()
    build = (OUT / 'build.log').read_text()
    assert 'tsc --noEmit' in build and 'built in' in build
    cpp = (OUT / 'cpp.log').read_text()
    assert '100% tests passed out of 5' in cpp
    assert len(re.findall(r'^\s*\d+/5 Test.*?Passed', cpp, re.MULTILINE)) == 5
    browser = read(OUT / 'browser-v2/acceptance.json')
    browser_ui = read(OUT / 'browser-v2/qualification_acceptance.json')
    assert browser['headless_firefox'] and all(browser_ui.values())
    assert (OUT / 'firefox_v1.log').read_text().startswith('PASS')
    assert (OUT / 'firefox_v2.log').read_text().startswith('PASS')
    assert acquisition['provider_calls'] == acquisition['provider_attempts'] == acquisition['provider_http200'] == 109
    assert action_delta['provider_revision_count'] == 0 and c['provider_revisions'] == 0
    assert c['fully_qualified'] == 0 and data['preview']['status'] == 'ABSTAIN'
    qa = dict(
        python=dict(passed=842, failed=1, seconds=float(match[-1][2]), new_cases=43,
                    known_failure=failed_cases[0] + ': pre-B0 .gitignore mismatch retained for secret protection'),
        frontend=dict(passed=87, failed=0, new_cases=3, typescript='PASSED',
                      production_build='PASSED_WITH_EXISTING_FRAMER_MOTION_USE_CLIENT_WARNINGS'),
        cpp=dict(passed=5, failed=0, release=True), firefox=browser,
        qualification_ui=browser_ui,
        browser_runs=dict(v1='PASSED', v2='PASSED; added explicit DOM stage-count and official-link assertions'),
        services_listening=listening,
        research_orders=False, existing_account_mutations=False,
        synthetic_qa_only='Fresh isolated qualification-browser-v1/v2 databases; actual UI BUY5/SELL2/mobile SELL1, no strategy orders',
        scope='Existing tests may exercise synthetic numerical fixtures; no new historical fitting/evaluation/optimization run')
    json_new(OUT / 'preservation.json', preservation)
    json_new(OUT / 'regression_receipt.json', qa)

    counts = [
        ['Observed candles', 7920, c['distinct_observed_bars']],
        ['Raw history', previous['raw127'], c['raw_history']],
        ['Calendar-aligned history', previous['aligned127'], c['calendar_history']],
        ['Numerical 126 valid returns in 189 slots', previous['valid126_in189'], c['valid_masked_history']],
        ['Current master identity', 40, c['current_identity']],
        ['Supported full feature-window identity', 0, c['identity_continuity']],
        ['Supported raw/adjustment basis interval', 0, c['price_basis_compatible']],
        ['Complete scoped action evidence', 0, c['action_coverage']],
        ['Fully corroborated dividend ex/record/amount', 4, 20],
        ['Finite numeric frozen vectors at respective observed cutoff', 34, c['numerical_frozen_features']],
        ['Stable required October23 cutoff', 0, c['current_completed']],
        ['Simultaneously fully qualified', 0, c['fully_qualified']],
    ]
    json_new(OUT / 'before_after_counts.json', dict(
        schema_version='B48_COUNTS_V1', before_cutoff='2026-10-22', after_cutoff='2026-10-23',
        stages=[dict(stage=s, before=b, after=a) for s, b, a in counts],
        independent_stages_not_cumulative=True,
        numerical_history_is_not_independent_semantic_qualification=True))
    saved = []

    def save(name, body):
        value = body.strip() + '\n'
        write_new(ROOT / name, value.encode())
        write_new(OUT / 'reports' / name, value.encode())
        saved.append(ROOT / name)

    closest = requirements['current_best_evidence_group_in_preregistered_order']
    save('B4_8_EVIDENCE_RESOLUTION_PLAN.md', f'''# B4.8 — bounded evidence-resolution plan (v1)

**Completed bounded investigation; no forced qualification.** Selection and request limits were recorded before new source resolution in [the plan](outputs/b4_8/v1/evidence_plan.json) and [rank register](outputs/b4_8/v1/cohort_selection.json). The original B4.7 V2 seal passed160/160 before work. The new checkpoint covers1,233 existing files and120 existing runtime files.

The readiness rule uses frozen-universe membership, prior finite features, complex/special action counts, missing ex-dates, uncorroborated events, total events, already partial corroboration, then alphabetical tie-break. It uses no return magnitude, model score, IC, or profitability. All40 remain visible.

Primary24, in prerecorded order: {', '.join(plan['primary_cohort'])}.

Expansion12, same rule and separately recorded decision: {', '.join(plan['expansion_order'])}. The four unchanged frozen exclusions were not reintroduced.

Executed read-only requests: **109 Upstox calls,109 attempts,109 HTTP200**:1 master,72 daily snapshots,36 actions. Requested recent daily range2026-10-13..2026-10-23; two snapshots per candidate, separated by at least2 seconds.32 official search queries and16 document reads exhausted the fixed review budget. Three ordinary public NSE direct GETs timed out; no archive/master acquired from those URLs. Original received provider bytes are SHA-256 bound and private; URLs alone are not acquisition proof. No bypass, broker endpoint, further retry, credential output, or paid acquisition.

Verified progress:36 distinct new stable October23 bars;0 prior daily-bar revisions;0 provider action-term revisions;16 additional dividend term matches;1 missing-provider official buyback date. See [acquisition receipt](outputs/b4_8/v1/acquisition_receipt.json), [source register](outputs/b4_8/v1/source_evidence_register.json), [action deltas](outputs/b4_8/v1/action_revisions.json).

The necessary interval is2026-01-16..2026-10-23, not a lifetime. Fresh retrieval before a new prospective signal is sufficient for availability; original historical publication clocks are not a passive-inference gate. Identity, source adjustment semantics, applicable event masks and the latest completed cutoff still require support. Neither historical execution certification nor daily lifetime absence certificates are demanded. Current point observations and empty dynamic pages are not a scoped continuity review.

No models were fit, retuned or evaluated on historical outcomes. No genuine current-input model inference or prediction commitment occurred. Stop after B4.8.''')

    dividend_facts = [f for f in official['facts'] if f['event_type'] == 'Dividend' and f.get('ex_date')]
    fact_rows = [[f['symbol'], f['ex_date'], f['record_date'], f['amount'], f"[NSE]({f['source_url']})"] for f in dividend_facts]
    unresolved = [r for r in data['rows'] if r['investigation'] == 'PRIMARY24' and r['missing_event_requirements']]
    unresolved_rows = [[r['symbol'], '; '.join(f"{e['type']} {e['ex_date']} INR{e['amount']} ({e['reason']})" for e in r['missing_event_requirements'])] for r in unresolved]
    save('B4_8_OFFICIAL_ACTION_AND_IDENTITY_REVIEW.md', f'''# B4.8 — official actions and identity review (v1)

**16 additional dividend ex-date/record-date/amount matches;1 missing-provider buyback date;1 additional partial dividend fact.** Together with the4 sealed B4.7 full dividend matches,20 dividend records now have corroborated terms. These are evidence-extraction facts, not proof of complete action coverage or total-return eligibility.

{table(['Stock','Ex-date','Record date','INR/share','Inspected official source'], fact_rows)}

The [NSE BAJAJ-AUTO table](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=BAJAJ-AUTO) also lists BuyBack ex/record2026-06-24, absent from both original and fresh provider responses. The diagnostic adds the original ex/following-return exclusion. Buyback consideration/quantity was not verified; no rescaling, cash entitlement or total-return claim is made. This concrete omission defeats any assumption that this provider response is a complete non-dividend action list.

[BAJAJFINSV's April30 board filing](https://nsearchives.nseindia.com/corporate/walimbelk_30042026141823_BFSBMOUTCOMEFINAL30APRIL2026_1.pdf) supports INR1.50, including INR0.20 special centenary component, and June30 record date; ex-date remains independently unresolved. INDUSINDBK exJune25 and recordJune26 must not be conflated. Both dates were already in the archived provider payload, now officially corroborated: **not a provider correction**. TECHM INR15 exOctober23 was also already in B4.7; it becomes mask-relevant at the new cutoff, not newly reported.

There are68 canonical records overall:67 original plus the buyback;60 fall in the new190-close window (59 dividends plus buyback).20 records are fully corroborated dividends,1 supplemented official buyback date,3 partial records,44 provider-only across the full responses. Announcement dates remain provider-reported unless explicitly corroborated; unsupported official fields remain null. Current-key ISIN binding is not falsely attributed to a source table that lacks an ISIN.

## Remaining primary-cohort event notices

Values below are provider reports needing the indicated independent reconciliation, NOT newly verified entitlements.

{table(['Stock','Exact unresolved notice'], unresolved_rows)}

Missing cash amount alone does not block a raw-price exclusion when the effective date and source basis are supported. Here, current full date coverage remains unsupported, not a demand for dividend-inclusive returns. Cached event terms and dynamic pages saying no records do not establish a current scoped event list. Expansion events and every available source/hash are in [the full reconciliation](outputs/b4_8/v1/corporate_action_reconciliation.json) and [manual requirements](outputs/b4_8/v1/manual_evidence_requirements.json).

## Identity evidence

The fresh public Upstox master resolves40 current keys/ISINs exactly; the local October19 archive agrees on all40. Five documentary dated observations across4 stocks were reviewed: BHARTIARTL March31/August4, BAJAJFINSV July31, ADANIPORTS June30, HINDUNILVR April23. Links and exact scopes are retained in [official facts](outputs/b4_8/v1/official_facts.json). A fiscal reporting interval is not an independently effective identity interval. No complete January16..October23 chain is supported yet: **0**.

Acceptable future evidence can be a composite of dated identity anchors plus scoped listing/symbol/structural-action review; no certificate for every day or lifetime is required. BAJFINANCE, DRREDDY, KOTAKBANK and NESTLEIND remain outside the immutable36. Older discrepancies or KOTAK's January14 split are not used as lifetime bans: January14 is outside this current interval, but reintroducing excluded stocks would separately change the frozen universe.

Official web evidence is saved as labelled tool extraction with receipt hash/time; original NSE PDF/page-byte checksum is null. Never present the extraction hash as an original exchange-document hash. Three direct NSE file GETs timed out and one issuer PDF exceeded reader limits; these were not bypassed.''')

    save('B4_8_PRICE_BASIS_COMPATIBILITY.md', f'''# B4.8 — price-basis compatibility (v1)

**0 supported full-window basis intervals; no guessed adjustments.** The original `rama_rank.data.prepare`→`FreeSourceStore` producer uses the screened v2 exchange-derived tejhq close panel, not the separate back-adjusted reference. Arithmetic is close/previous-close−1 with the original quality and ex/following-return masks. It is exploratory unadjusted-close price-return semantics, NOT dividend-inclusive total return.

B4.7's preserved exact reconstruction covers all40×1733 training-session grids and the saved36-column return input. Original model feature order, code, training-only imputation/indicators/scales and coefficient artifact are unchanged; [new hash check](outputs/b4_8/v1/model_hash_check.json) binds them again. No training-era close is assumed available in2026: exact new-window/training-source overlap is0 sessions.

The two original2023 NSE ZIPs retain hashes `0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3` and `872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4`. Existing exact sampled training-source closes match NSE; archived Upstox HDFCBANK/training ratios are0.4999684602 and0.4999841977. This establishes sampled half-scale mismatch, not the date/cause of every adjustment. Constant scale cancels in returns; a scale transition does not. No factor was guessed or applied.

The preserved training-era ICICIBANK/INFY/TCS overlap contains5,010 jointly screened daily returns, all within the existing5bps comparison tolerance. That supports arithmetic similarity in those observations, not independent current-window certification. See [sealed training basis](outputs/b4_7/v1/training_basis.json). RELIANCE's older rights/demerger/bonus problems remain disclosed, but are outside the2026 feature interval and do not justify a lifetime ban. Its June5 current-window dividend still needs official reconciliation.

## New local price/ISIN anchor

The original October19 UDiFF ZIP hash is `f0a2e9bf7cb185bb112704355772d2954d662abee3d7295414aabc26d6ecfbde`. ZIP integrity, actual2026-10-19 date, EQ rows and40 ISINs were checked. **40/40 OHLC comparisons match exactly; ratio1.0 and maximum absolute difference0.0**, including HDFCBANK. No synthetic data entered this comparison.

However, its prior Stage2.5B amendment explicitly leaves independent download provenance unresolved. User-attributed official All Reports origin and filesystem timestamps are not independently observed download evidence. That inherited restriction is retained. Even independently proven origin for this one date would not establish every price interval's adjustment convention. [Comparison receipt](outputs/b4_8/v1/price_anchor_comparison.json) keeps `certification_upgrade=false` per observation.

The bounded fresh overlapping October13..23 provider snapshots reproduce all existing overlapping bars exactly:0 revisions,36 additional October23 bars. All40 numerical histories have182–187 valid returns in189 slots under the original masks; this is not40 independently qualified returns series. No extreme jump or structural OHLC check is treated as proof of correct adjustment.

## Exact remaining evidence, not full execution certification

Obtain original official January16 and October23 bhavcopies with actual source receipts; then review scoped provider adjustment semantics, independent anchors, structural-action transitions and identity over January16..October23. Additional action-adjacent anchors may be needed if a discontinuity is suspected. Two anchors alone confer no automatic whole-window permission. A documented, composite analyst-reviewed interval conclusion is acceptable; a formal lifetime absence certificate and all190 independent daily files are not required. [Per-stock exact requirements](outputs/b4_8/v1/manual_evidence_requirements.json) identify event dates and identifiers. Do not overwrite old data, rescale by inferred factors, or retrain Ridge to hide incompatibility.''')

    stock_rows = [[r['symbol'], r['raw_closes'], r['valid_masked_returns'],
                   r['official_reconciled_events'], 'yes' if r['exact_features_finite'] else 'no',
                   'Oct23 stable' if r['current_completed_bar'] else 'Oct22 only',
                   r['first_blocker']] for r in data['rows']]
    save('B4_8_15_STOCK_QUALIFICATION.md', f'''# B4.8 — coherent fifteen-stock qualification (v1)

**No: maximum fully supported cohort0; minimum15 unchanged.** Independent stage counts below are not a cumulative funnel and distinguish numerical sufficiency from source semantics.

{table(['Independent stage','B4.7','B4.8'], counts)}

Current expected and provider-observed completed session is2026-10-23, not Saturday October24. The [official CM holiday circular](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf) excludes October20, not October23; prior verified exceptional-session corrections are reused.36 candidates have two identical daily snapshots after16:00IST, separated by at least2 seconds. Four frozen-excluded stocks were deliberately not refreshed. No fully semantically qualified latest session exists yet. Earliest valid inference timestamp is therefore null for every stock. A future eligible preview would have to occur after all retrieval/review and before October26 09:15IST, with that still-current cutoff.

The closest16 by the prerecorded evidence order, with finite current numerical vectors and all currently known in-window events corroborated, are: {', '.join(closest)}. They are **not** qualified: full-window identity/basis and current scoped action completeness still need support. Do not confuse corroborating every currently known event with proving the current event list is complete. These16 offer a concrete manual-resolution cohort, not a performance selection.

HCLTECH, TCS and TECHM are nonfinite under unchanged recent masks; TECHM's existing October23 event now masks the latest return. Do not unmask it for a larger cohort. Others'33 finite vectors are diagnostic using the36-stock provisional basket; qualification of any subset would require recomputing the exact same feature formulas on that eligible cross-section. No provisional vector was passed to Ridge.

## All40 observations

{table(['Stock','Raw closes','Valid /189','Known events reconciled','Finite numeric features','Latest','First blocker'], stock_rows)}

Every row also lacks supported interval identity, adjustment basis and current action-list coverage; the first blocker does not hide the others. The [JSON matrix](outputs/b4_8/v1/qualification_matrix.json) includes all blockers, exact window, source links, unit comparisons, event gaps and null earliest valid inference time; [CSV](outputs/b4_8/v1/qualification_matrix.csv) is the compact export. Required identity/raw-basis interval is2026-01-16..October23, not the entire historical archive. [Manual checklist](outputs/b4_8/v1/manual_evidence_requirements.json) specifies exact archives, notices and acquisition procedure.''')

    save('B4_8_FROZEN_RIDGE_REAL_INPUT_PROOF.md', f'''# B4.8 — frozen Ridge real-input decision (v1)

**ABSTAIN: no genuine real-input Ridge inference ran.**0 fully qualified inputs cannot satisfy15. Scores are null in [the abstention receipt](outputs/b4_8/v1/inference_receipt.json). There are no real repeated scores to claim identical. Synthetic-only unit fixtures exercise the unchanged inference arithmetic twice deterministically; they are not real-data predictions or alpha evidence.

Original artifact hash: `{model['artifact_hash']}`. Original model-file SHA-256: `{model['original_model_sha256']}`. All6 old frozen code hashes and both newly prepared processing-code hashes match. Training2017-07-21..2020-11-13, Ridge alpha100, original coefficients, intercept, imputation, indicator positions, scale means/scales and ordered15 features unchanged. [Full hash/feature receipt](outputs/b4_8/v1/model_hash_check.json) binds the actual saved artifact. No fit, retune, model selection or historical outcome evaluation.

The reused feature engine requires126 valid returns in189 slots, latest screened return, full20-session momentum and sufficiently populated60-session volatility; features shift once. Returns are decimal, volatility is decimal return SD, and rank/beta/proportion features retain their dimensionless units. The original quality screen and action-ex/following-return exclusions remain. No total-return conversion, dividend cash, price-level normalization or invented close.

`B48_EVENT_SCREENED_PROSPECTIVE_V1` is a **new prepared, unapproved processing version**, not implied by the B4.5 freeze. The correction changes eligibility and potentially input masks/cross-sectional membership; the missing BAJAJ-AUTO buyback changes two screened returns. It does not change feature formulas, coefficients or forecast arithmetic. Its status remains `PREPARED_NOT_APPROVED_INPUT_GATES_FAILED`; no processing commitment was written to the genuine ledger.

The pure guarded preview rejects wrong model/schema/version, unreviewed protocol, fewer than15, mixed cutoffs, late input retrieval, missing latest bar or nonfinite masked features. Only qualified assets may enter its cross-section. The read-only API is deliberately scoped to this sealed blocked B4.8 projection, not a general activation interface. Future evidence and preview need a new reviewed version; editing counts/manifest JSON does not grant permission.

Original historical publication-vintage and survivor/model-selection limitations remain disclosed, not retroactively repaired. For a genuinely future preview, newly retrieved older bars can be available before prediction without proving their original publication clock. Genuine prediction commitment would still require separate pre-outcome protocol approval and activation; neither is authorized here.''')

    save('B4_8_PASSIVE_READINESS.md', f'''# B4.8 — passive research readiness (v1)

**NOT READY for activation approval; recorder OFF.** The existing append-only ledger head remains `{head}`. Genuine predictions0; genuine outcomes0. No retrospective observation was backfilled, no new MODE/PROTOCOL/PREDICTION/SCORE event was committed, and no account state or broker endpoint was used by research.

[Prepared protocol](outputs/b4_8/v1/protocol_draft.json) keeps the original Ridge,36-stock predeclared candidate universe,15-stock minimum,126-observation rule,20-trading-session target and same-input momentum comparator. Signal cadence is operator review after stable completed close and before the next eligible session opens. It explicitly separates changed eligibility/input masks from unchanged model arithmetic and retains training/model-selection disclosures. It is a draft, not formal reviewed approval.

Missing/revised/identity/action-invalid outcome intervals receive no score, not assumed fills, total returns or replacements. Dates mature only after20 explicitly qualified exchange sessions; prior outcomes must never be inferred from a calendar alone. Before a future activation, confirm the special2026-11-08 Muhurat session hours and full maturity schedule. The current October23 cutoff and next normal October26 signal date are reviewed, not the entire future outcome calendar.

Paired prospective date-level rank IC versus the same-input20-session momentum remains the declared comparison; no executable P&L. Statistical plan is unchanged: HAC40, moving/block bootstrap40,1,000 repeats, seed45, Holm family ridge_vs_momentum at0.05, nonoverlap stride20, at least126 matched scored dates and the existing paired-positive/lower95%/Holm criteria plus quarter/nonoverlap stability review. No automatic promotion or early stopping for attractive results. Predictive edge and tradable alpha remain NOT ESTABLISHED.

[Operator checklist](outputs/b4_8/v1/operator_readiness_checklist.json) marks the still-failed items explicitly: supported source chain for15, coherent finite qualified cross-section, repeated real-input preview, formal processing review, new append-only processing commitment, full future calendar review and separate operator approval. Do not enable recording by changing a config flag or reuse the older freeze as approval.

## Read-only review UI

Only an additive B4.8 evidence panel was mounted in the existing Midnight Glass research view; sealed UI files were not redesigned. It shows actual independent counts, official evidence links, cutoff, model/protocol status, first/all blockers, ABSTAIN, OFF and zero genuine counts. Accessible labels, text status, keyboard filter/details and local table scrolling follow the frontend-design/UI-UX skills. No ranking/performance curve or order conversion was added.

Verified local startup (authorized provider acquisition is NOT started by these commands):

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m uvicorn paper_trading.qualification_api:create_app --factory --host 127.0.0.1 --port 8010
# In another terminal:
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/paper_trading/frontend
npm run dev -- --config vite.b48.config.ts --host 127.0.0.1 --port 5174 --strictPort
```

Use http://127.0.0.1:5174/strategy and GET http://127.0.0.1:8010/api/v1/research/qualification. Actual Firefox checks used these loopback services and isolated QA databases. Test-owned services were stopped afterward. Any existing separate app services were not stopped or mutated.''')

    answers = [
        ['1. Original blockers resolved?', 'Current-cutoff blocker resolved for36 stocks (1 independent blocker class).16 additional known dividend records fully corroborated.0 complete identity/basis/action-coverage gates resolved; no meaningful single aggregate total of unlike gates.'],
        ['2. Newly verified action records?', '16 additional dividend ex/record/amount matches +1 buyback ex/record match (buyback consideration/quantity not verified);1 further partial BAJAJFINSV fact.20 full dividend matches in total.'],
        ['3. Supported identity chains?', '0 full required-window chains;40 current mappings and5 new dated official observations across4 securities.'],
        ['4. Compatible price units/bases?', '40 exact same-date corroborative OHLC/ISIN anchors;0 independently supported full-window adjustment bases. These are gaps, not40 proven unit breaks.'],
        ['5. Valid masked histories?', '40 numerically meet126 in189, with182–187 valid returns;0 fully evidenced semantic histories.'],
        ['6. Every frozen feature requirement?', '33 finite numerical vectors at the new cutoff;0 pass every evidence/time/universe/feature gate together.'],
        ['7. Latest qualified completed session?', 'Latest expected/observed stable daily sessionOctober23 for36; no fully semantically qualified session yet.'],
        ['8. Simultaneously eligible?', '0.'], ['9. At least15 fully qualify?', 'No.'],
        ['10. Genuine real-input Ridge ran?', 'No: ABSTAIN, scores null.'],
        ['11. Repeated outputs identical?', 'Not applicable to real inputs: no real run. Synthetic-fixture deterministic equality passed.'],
        ['12. Original coefficients/hashes?', 'Unchanged, verified against original artifact and frozen source hashes.'],
        ['13. New processing/protocol prepared?', 'Yes, explicit B48_EVENT_SCREENED_PROSPECTIVE_V1 draft; NOT reviewed/approved/activated.'],
        ['14. Recorder OFF?', 'Yes; original MODE and ledger head unchanged.'],
        ['15. Genuine predictions/outcomes?', '0/0, checked from the genuine ledger, not synthetic QA accounts.'],
        ['16. Improper prospective backfill?', 'None. No genuine ledger writes.'],
        ['17. Validation?', '842 Python passed,1 known .gitignore preservation failure;43 targeted passed.87 frontend passed, TypeScript/build passed with existing warnings;5 C++ Release passed;actual Firefox v1/v2 passed. Not an all-green Python suite.'],
        ['18. Preservation?', '1,233/1,233 new checkpoint,1,072/1,072 B4.7 checkpoint,120/120 existing runtime files and all old seals match. Pre-B0 remains1,259/1,260: only known .gitignore exception. .env metadata unchanged; no contents printed/hashed.'],
        ['19. Ready for passive approval?', 'No. A draft is not an eligible input state or reviewed protocol.'],
        ['20. Exact remaining requirement?', 'For at least15 fixed-universe candidates, scoped Jan16..Oct23 identity and raw-adjustment semantics plus current reconciled action-list coverage; then same-cutoff finite features, repeated unchanged preview, full maturity-calendar review, formal new protocol/processing review and separate operator approval. Exact archive/notices/identifiers are in manual_evidence_requirements.json.'],
    ]
    save('B4_8_FINAL_GATE_DECISION.md', f'''# B4.8 — final gate decision (v1)

**BOUNDED EVIDENCE WORK COMPLETE; REAL INFERENCE ABSTAIN; PASSIVE RECORDER OFF.** This is not a15-stock qualification success. Current-bar availability improved materially, event evidence expanded, and a concrete16-stock manual-resolution group exists, but0 securities yet pass all gates. No alpha/promotion claim.

{table(['Status','Decision'], [['DATA QUALIFIED','NO —0 fully supported simultaneous stocks'],['INFERENCE VERIFIED','NO — genuine current-input preview not run'],['PASSIVE RECORDING READY','NO — input and protocol approval gates incomplete'],['PREDICTIVE EDGE ESTABLISHED','NOT ESTABLISHED'],['TRADABLE ALPHA ESTABLISHED','NOT ESTABLISHED'],['AUTOMATED TRADING','NOT AUTHORIZED']])}

## Measured answers

{table(['Question','Evidence-backed answer'], answers)}

## Acceptance and limitations

Complete Python execution:842 passed,1 known failure in{qa['python']['seconds']}s; the failure is exactly `paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved`, because the pre-B0 `.gitignore` differs. Its secret-ignore protection remains, and the test was not changed.43 new targeted Python cases pass. Frontend87/87, TypeScript and production build pass; pre-existing Framer Motion use-client warnings remain. All5 C++ Release targets pass.

Actual **headless Firefox**, not HTTP-only QA, passed v1 and strengthened v2: current rendered36/33/0 counts, source link, filters, detail/empty states, dark/light,375/768/1440 and landscape widths, inherited research pages, synthetic BUY5/SELL2/mobile SELL1, exact integer-paise accounting/fees and balanced journal, account isolation, backend restart persistence, quote expiry/disconnection and CORS rejection of an untrusted origin. Five console error events occur in the intentional disconnect/expiry scenario; they are disclosed, not described as zero console errors. No research-generated trade or broker order. All pre-existing account DB bytes remain unchanged.

Preservation includes B43/B44/B45/B46 seals and the160-file B47 corrected V2 seal; the superseded initial B47 receipt is preserved too. All1,233 checkpointed files and120 pre-existing runtime files match. Original1072 checkpoint matches. Credential metadata unchanged; provider access used only the existing secure loader, never a token printed or hashed. Actual credentials were not copied into artifacts. [Preservation receipt](outputs/b4_8/v1/preservation.json) and [executed regression receipt](outputs/b4_8/v1/regression_receipt.json) contain details. Both owned app services and the Firefox debug port are no longer listening.

Independent source-origin evidence for the October19 user-supplied ZIP remains missing, despite40 exact OHLC/ISIN matches. Known dividends do not establish scoped action completeness: the official-only BAJAJ-AUTO buyback demonstrates a real provider omission. Historical training vintage, survivor/model-selection bias and whole-series provenance remain disclosures, not hidden prospective timing failures. No full historical execution certificate is requested as a prerequisite to a passive rank preview.

## User action and reproduction

Use [the exact per-stock checklist](outputs/b4_8/v1/manual_evidence_requirements.json): original official January16/October23 bhavcopies and download-source receipts, scoped dated identity/structural-action evidence, current NSE/issuer action coverage for at least15 of the named closest16, and documented raw-basis semantics. Those two additional archives alone do not automatically qualify a window. No credentials, subscription, paid order-book data or access-control bypass is requested.

Offline validation commands:

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest tests/test_qualification_b48.py -q
(cd paper_trading/frontend && npm test && npm run build -- --config vite.b48.config.ts)
ctest --test-dir hft_engine/build-release --output-on-failure
.venv/bin/python -m paper_trading.verify_qualification_browser --run another-exclusive-name
```

Do not rerun exclusive writers into v1. New evidence requires a new output version, review and model/source seal verification. No historical model fits, strategy backtests, optimization, profitability comparisons, current real-input scores, genuine recording or automatic orders were produced. **STOP after B4.8.**''')

    # Bind closed output logs only. This process's stdout is NOT an output-tree
    # file and therefore cannot be hashed before its final print has completed.
    paths = [p for p in OUT.rglob('*') if p.is_file()]
    paths += list(Path(__file__).parent.glob('*.py'))
    paths += [ROOT / p for p in [
        'paper_trading/qualification_api.py', 'paper_trading/verify_qualification_browser.py',
        'paper_trading/frontend/vite.b48.config.ts', 'paper_trading/frontend/src/b48-addon.tsx',
        'paper_trading/frontend/src/ui/QualificationResearch.tsx',
        'paper_trading/frontend/src/ui/qualification.css',
        'paper_trading/frontend/tests/qualification.test.mjs', 'tests/test_qualification_b48.py']]
    paths += saved
    paths += [p for p in (ROOT / 'paper_trading/runtime').glob('qualification-browser-*') if p.is_file()]
    bound = {str(p.relative_to(ROOT)): digest(p) for p in sorted(set(paths))}
    final = dict(schema_version='B48_COMPLETION_V1', recorded_at=clock().isoformat(),
                 status='EVIDENCE_RESOLUTION_COMPLETE_REAL_INFERENCE_BLOCKED',
                 counts=c, recorder='OFF', genuine_predictions=0, genuine_outcomes=0,
                 model_unchanged=True, real_model_inference=False, no_fit=True,
                 no_backfill=True, no_research_orders=True, no_broker_orders=True,
                 ledger_head=head, acquisition=acquisition, qa=qa,
                 preservation=preservation, sha256=bound)
    json_new(OUT / 'completion_receipt.json', final)
    verified = compare(bound)
    assert not verified['mismatches']
    print(json.dumps(dict(final_seal='outputs/b4_8/v1/completion_receipt.json',
                          verification=verified, fully_qualified=0, inference='ABSTAIN',
                          python_passed=842, python_known_failed=1, frontend_passed=87,
                          cpp_passed=5, firefox='PASSED', recorder='OFF'), indent=2))


if __name__ == '__main__':
    main()
