# Read-only history admission results

| Gate | Observed result | Qualification |
|---|---|---|
| Existing scoped history | 7,956 saved normalized real Upstox rows audited; B48 V3 reconstruction and source closure verified | Reusable inside recorded scope; not a current forecast |
| Current instrument identities | Public Upstox master resolves all 40 app names; all 36 frozen keys/ISINs agree | Current mapping established, effective historical interval still needs extension |
| Private source access | Three authenticated GETs returned successful envelopes | Existing private read-only access works; no broader license or execution permission inferred |
| Pilot history | ICICIBANK 195 candles in each of two responses through 30 October | 390 received observations, 195 distinct dates |
| Pilot completion | Two full normalized OHLCV observations agree, separated by more than two seconds and after cutoff close plus 30 minutes | Completion policy passes for this pilot; not an exchange-finality guarantee |
| Price/volume reconciliation | 190 old/new overlapping OHLCV tuples agree | Zero conflicts; both sources retained |
| Current stable cross-section | 1/36 names observed twice at the new cutoff | At least 15 jointly eligible names required |
| Identity/basis/action intervals | Current supported intervals 0/36; prior reviewed intervals end 23 October | All three need scoped extension through 30 October |
| Official refresh | Three bounded ordinary public requests timed out | No current official archive/export received or inferred |
| Final admission | 0 jointly eligible names | BLOCKED; no current real feature/model inference |

Exact per-stock results are in `history_admission_matrix.csv` and `admission_result_final.json`. ICICIBANK has 190 observed closes in the current window and 187 screened returns; its only remaining reasons are the three out-of-date interval reviews. Other names retain missing/masked current-cutoff and stability reasons as well. Valid historical numeric counts never override these reasons.

The adapter verifies server-side allowlisted evidence hashes, actual observation/review timestamps before evaluation, unchanged model and freeze bindings, all frozen processing pins, admitted session adjacency and the after-close/pre-open window. It refuses missing or future evidence, wrong identities, stale current mappings, changed units, unknown action dates, source conflicts, removed known-event masks, fabricated return ratios, insufficient history and nonfinite current features. It independently ties each finite return to the observed adjacent closes. Known ex-dates and following intervals remain masked with the original screen; there is no forward filling, price rescaling or fabricated adjustment.

The scoped identity/basis reviews are the existing authenticated composite reviews, not newly asserted lifetime certificates. A current ticker/ISIN point is not extended into an interval by assumption. No requirement for impossible original download timestamps or full historical execution certification was added. New retrieval timestamps represent new observations available prospectively; original publication timestamps remain unknown.

Model compatibility: the exact final-v1 freeze snapshot used by B48 V3 is selected, with the same coefficient/preprocessing artifact and six code pins. The older root freeze copy contains two superseded processing pins for ledger/service; it is preserved and not treated as the authoritative V3 snapshot or silently relaxed. See `model_compatibility_audit.json`. Genuine candidate registration/approval remains independent and untouched.

Production integration is additive: `paper_trading.qualified_rank_api:create_app` composes the existing actual Live Strategies/QuantLab factory. `GET /api/v2/qualified-rank` performs admission only, never model inference or network collection. The local-guarded explicit `POST /api/v2/qualified-rank/evaluate` accepts only an idempotency identifier and attempts inference only after all gates pass. There are no feature/model/price uploads or execution/activation endpoints. Requests and diagnostic history are bounded; duplicate requests retain their original evaluation result and timestamp. No new frontend assets or older sealed source were changed.
