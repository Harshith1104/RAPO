# B4.7 — final gate decision

**Audit/correction engineering complete; real inference and passive recording remain BLOCKED.** Dividend-related over-rejection was demonstrated and corrected in a new read-only qualification version, not by changing old seals or forcing15 stocks to pass. No new alpha claim.

## Sixteen requested answers

1. Yes: ordinary-dividend whole-window rejection is over-conservative relative to the actual event-masked training pipeline. Old frozen service/protocol is preserved; corrected qualification is read-only and versioned.

2. Exchange-derived exploratory unadjusted-close price returns, with all action ex/following intervals and quality failures masked; never dividend cash-inclusive.

3. Producer arithmetic/masks and saved36 series verified exactly;10 freshly re-opened official EQ closes agree with training source;8 archived Upstox comparisons separately inspected. Whole-history price/action/publication basis is NOT independently certified.

4. Exact feature formulas are unchanged. Complete Upstox2026 semantic compatibility is NOT established; archived HDFCBANK half-scale and current evidence gaps remain.

5. 4 dividends ex/amount/record reconciled;3 amount/record-only;59 other dividends remain provider-only.67 total action records reviewed,58 dividends inside the190-close diagnostic window.

6. 40 raw/aligned histories;40 pass126 valid in189;36 frozen candidates;34 old-cutoff finite vectors;0 independently supported identity/basis/complete-coverage/current cutoff;0 fully qualified.

7. Versioned ordinary-dividend blanket-rejection fix and correction of consecutive126 versus126 valid in189 qualification interpretation. Original event masks, model and statistical gates retained. Failing old-rule regression recorded.

8. Independent bounded identity, complete actions, price-basis compatibility, required current cutoff, recent rolling-feature gaps, four excluded ISIN chains, special/split reconciliation and prospective policy commitment.

9. 0 fully qualified histories.

10. No;0<15.

11. No. Explicit ABSTAIN with null predictions; no estimator prediction call on current inputs.

12. Yes; artifact, original model file, frozen processing hashes and saved preprocessing verified unchanged.

13. Yes: checkpoint 1072/1072, runtime 108/108; old seals B43 122/122, B44 58/58, B45 118/118, B46 134/134. `.env` metadata unchanged; contents not read. The known pre-B0 `.gitignore` baseline mismatch remains explicitly separate.

14. Python: 799 passed,1 known pre-B0 `.gitignore` preservation failure;45 new cases passed. Frontend:84 tests passed, TypeScript and B4.7 production build passed (existing dependency directive warnings). C++:5/5 Release targets passed. Actual headless Firefox—not HTTP-only—passed read-only B4.7 counts/filter/sort/details, old B4.6/5 views, dark/light,375/768/1440px and landscape/text zoom; synthetic WIPRO BUY5, SELL2, mobileSELL1, exact paise/fees, balanced journals, restart persistence and expiry/disconnection blocking. Fresh isolated QA DBs only; no user account reset. Intentional backend disconnection produces expected network console errors, not an asserted console-clean live service.

15. Yes. Original genuine ledger unchanged; recorder OFF, predictions0/outcomes0; no automatic or broker trading.

16. Establish the coherent current15-stock independent data chain and qualify exact event-screened features; prospectively review/commit the corrected processing version and calendar, then obtain separate explicit operator approval. Do not enable recording from this audit.

## Executed verification and reproducibility

Python: 799 passed,1 known pre-B0 `.gitignore` preservation failure;45 new cases passed. Frontend:84 tests passed, TypeScript and B4.7 production build passed (existing dependency directive warnings). C++:5/5 Release targets passed. Actual headless Firefox—not HTTP-only—passed read-only B4.7 counts/filter/sort/details, old B4.6/5 views, dark/light,375/768/1440px and landscape/text zoom; synthetic WIPRO BUY5, SELL2, mobileSELL1, exact paise/fees, balanced journals, restart persistence and expiry/disconnection blocking. Fresh isolated QA DBs only; no user account reset. Intentional backend disconnection produces expected network console errors, not an asserted console-clean live service.

Full logs and [regression receipt](outputs/b4_7/v1/regression_receipt.json), [preservation](outputs/b4_7/v1/preservation.json), [Firefox receipt](outputs/b4_7/v1/browser-v4/acceptance.json) and [dividend UI receipt](outputs/b4_7/v1/browser-v4/dividend_acceptance.json) are versioned. First Firefox attempt v1 failed its transient mobile SELL1 fill-toast assertion, although read-only SQLite inspection confirms all three orders FILLED. Fresh v2 passed trades/accounting but its10sec restart readiness budget expired under concurrent full-suite load. Fresh v3 clicked the mobile control before React cleared pending state after the desktop sell. All traces remain. Fresh v4 reran the full scenario with bounded45sec restart readiness and a wait for the mobile control to become genuinely enabled; no transaction, quote freshness or accounting assertion was removed, and no UI disabled attribute was bypassed. All owned services8010/5174/9232 stopped at handoff. Test suite is not described as fully green while its known preservation mismatch persists. No old files or tests weakened to conceal it.

Backend: `.venv/bin/python -m uvicorn paper_trading.dividend_api:create_app --factory --host 127.0.0.1 --port 8010`.
Frontend: from `paper_trading/frontend`, `B2_API_TARGET=http://127.0.0.1:8010 npm run dev -- --port 5174 --config vite.b47.config.ts`.
Open `http://127.0.0.1:5174/strategy`; audit GET `http://127.0.0.1:8010/api/v1/research/dividends`. These ports were actually tested in Firefox with disabled-provider isolated QA settings; starting the normal factory later may use existing user provider configuration. No credential is embedded in these commands.

Checks: `.venv/bin/python -m pytest -q`; `ctest --test-dir hft_engine/build-release --output-on-failure`; in frontend `npm test` and `npm run build -- --config vite.b47.config.ts`. Browser harness `.venv/bin/python -m paper_trading.verify_dividend_browser --run v5` requires free QA ports and creates fresh isolated DBs; never reuse v1/v2/v3/v4. Audit outputs are exclusive-write; do not rerun the generator into existing v1 or overwrite evidence. For future analysis use a reviewed new output version and preserve this completion receipt.

The B4.7 UI reuses the existing Midnight Glass/Manrope and semantic palette. Design skills guided accessible disclosure, labeled filtering, sortable evidence and mobile-local table scrolling, not a redesign. Its extra entry script is injected by the separate Vite config; all prior sealed HTML/UI/API modules remain untouched. Use that config to include B4.7; the old default command intentionally retains its archived composition.

Read [policy](B4_7_DIVIDEND_POLICY_AUDIT.md), [basis](B4_7_FROZEN_FEATURE_BASIS.md), [actions](B4_7_CORPORATE_ACTION_RECONCILIATION.md), [40-stock matrix](B4_7_40_STOCK_ELIGIBILITY.md) and [next requirements](B4_7_REAL_INFERENCE_READINESS.md). No model refit, historical experiment, data bulk download, backdated record, trading or recorder activation. **STOP after B4.7.**
