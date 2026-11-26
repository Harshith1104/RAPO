# B4.9 prospective research protocol

Experiment: `RAMA_RANK_MONTHLY_DYNAMIC40_B49_V1`, active **revision 2**. Local design hash: `689b7c92e3c2b3d4cd29626cf6fa7bb8bb8d7608f944e22dada67e9eb6ba1045`. Registered before any genuine observation; no claim of independent public preregistration or human/operator approval. [Exact machine protocol](registered_protocol_v2.json) and [active registration](active_registration.json) are authoritative; no future engineer should choose favorable interpretations after outcomes.

Question: Does the existing frozen Ridge rank signal have genuinely forward **monthly** cross-sectional predictive value for the next20 NSE-session screened price returns, relative to its fixed20-session momentum comparator? Primary estimand: equal-decision-date mean **Ridge-minus-momentum Spearman IC** on matched valid names. Absolute Ridge IC and the original16-stock subgroup are secondary. No HMM, model fit, strategy selection, net tradable alpha or execution claim.

## Reconciliation with actual frozen research

`research/rama_rank/run.py` generated **daily** score/rank-IC observations; `risk.py` selected first trading sessions for **monthly** Top10 targets. `protocol.json` records first admitted session each month and pre-open/previous-close inputs. B45's generic service permits any session pre-open and has no monthly scheduler. Therefore B49 monthly-only prospective rank IC is an explicit new sampling design, not a claim that B43 historical rank IC was computed only monthly. Missing qualification on the first exchange session means a missed monthly observation, not a discretionary later admitted day. B43 Top10 targets were90%equities/10%cash, not100%equity. These differences must be reviewed at design approval; no historic result is rewritten.

Original trained model, B48 evidence-qualified processing projection and new B49 monthly/dynamic40 design have separate identifiers/hashes. Frozen model remains alpha100;15 features/learned imputation/indicators/scales/coefficients/intercept unchanged. New scope uses all currently eligible original candidates, no cap at15 or33. Historical four-identity exclusions stay in historical artifacts but are not a lifetime ban on prospectively evidence-qualified original members.

## Frozen decision and evaluation contract

- Monthly first actual NSE CM live session, including reviewed special sessions; previous actual session close is the anchor. Generate only after cutoff normal/special end+30minutes, two stable observations/reviews and eventual explicit approval, strictly before the decision session opens. No daily forecasts, next-day catch-up or backfill.
-190 close slots,189 within-window return slots, at least126 valid screened observations. Apply original action-effective and following-return exclusions and quality checks; require current finite features and a coherent cross-section of at least15.
- Outcome: exactly20 exchange sessions after anchor, decision day counted1, endpoint decision+19. All20 screened intervals must be valid per stock. No dividend cash, inverse split factors, synthetic closes or valid-observation horizon extension.
- Compare matched Ridge/momentum ranks with average ties; descending score means higher future return. Alphabetical symbol ascending resolves only deterministic Top10 selection ties. Missing/censored outcomes are reported, never dropped without counts or replaced by favorable survivors.
- One terminal primary analysis after126matched monthly decisions (or180scheduled-month cap). Before that: descriptive evidence only. New monthly2-lag HAC and3-month block bootstrap; gaps retained; no reinterpretation of old40-session settings as40months. Full details in the evaluation plan.
- Material protocol changes create a new immutable hash/experiment; no coefficient refit or retrospective relabeling. Preserve missing/negative evidence and old versions. Pause on tamper, identity/unit/action/calendar conflict or explicit operator request; three consecutive monthly abstentions trigger operational review, not retuning.

Revision1 and its isolated QA remain preserved. Revision2 adds committed-anchor binding, conservative late/censored outcome handling and time-state idempotency safeguards **before approval and before any genuine prediction**. [Active registration](active_registration.json) records supersession; `model_processing_registry.json` is the preserved initial revision, and [registry v2](model_processing_registry_v2.json) is active. This is not a post-outcome amendment.

Historical B44 findings remain: weak/uncertain retrospective evidence, model-selection and survivor/publication-vintage limitations. B48's three official dates are not a full historical price/return certificate. Prospective timing cannot erase historical model-selection bias. No untouched2024–2025 validation is claimed. Formal minimum126monthly dates implies at least10.5years, not six months of daily predictions.

**Status: design locally registered; approval and operational prerequisites outstanding. Recorder OFF.**
