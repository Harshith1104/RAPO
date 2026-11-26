# B4.8 — passive research readiness (v1)

**NOT READY for activation approval; recorder OFF.** The existing append-only ledger head remains `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`. Genuine predictions0; genuine outcomes0. No retrospective observation was backfilled, no new MODE/PROTOCOL/PREDICTION/SCORE event was committed, and no account state or broker endpoint was used by research.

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

Use http://127.0.0.1:5174/strategy and GET http://127.0.0.1:8010/api/v1/research/qualification. Actual Firefox checks used these loopback services and isolated QA databases. Test-owned services were stopped afterward. Any existing separate app services were not stopped or mutated.
