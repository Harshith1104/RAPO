# B4.3 — dependence-aware inference and engineering validation

Twenty-session labels overlap. Inference is on **date-level** matched IC/loss differences, not104,250 independent predictions. Bartlett/Newey–West HAC uses40 scored-date lags. Circular block bootstrap uses1,000 seeded resamples of40 scored dates. Missing dates compress this clock;40 scored dates can span more than40 admitted sessions. Intervals are descriptive, not simultaneous familywise intervals or proof of unbiased sampling. Approximately3 development years, previously used universe and repeated project-level research remain substantial limitations.

| Prespecified comparison | Mean difference | 95% block interval | HAC p | Holm p |
|---|---:|---|---:|---:|
| XGB−momentum IC | +.080457 | [−.018825,.173018] | .097438 | .226810 |
| XGB−Ridge IC | −.033818 | [−.070682,.001463] | .059584 | .226810 |
| HMM2−plain loss | −.030956 | [−.064694,−.001035] | .056703 | .226810 |
| HMM2−volatility loss | −.026871 | [−.099453,.026933] | .395176 | .395176 |

The bootstrap/HAC discrepancy for HMM2 versus plain is retained, not cherry-picked. The frozen corrected-HAC gate fails. XGB must improve both ranking controls by at least.01 IC in every fold, and HMM must beat both risk controls with consistent fold signs. **None passes.** Four-test Holm correction is a bounded local family, not correction for every historical BTP trial. Fourteen constructors,15 supervised fits,6 HMM fits and the incomplete v1 attempt are disclosed in the registry.

Conservative sensitivity: every20th admitted decision index creates nonoverlapping20-session label windows. Only26 usable dates remain: XGB IC.010377, Ridge.027359, momentum−.033231; XGB−Ridge−.016983. No confidence interval or significance claim is made from this short sensitivity sample. There is no net benchmark-relative inference because executable strategy and benchmark returns are unavailable.

## Executed tests

Initial full regression: **679 Python passes,1 known pre-existing failure** in `test_every_pre_b0_file_preserved` for `.gitignore`. Twenty-six new adversarial Python cases passed: exact20-session products/ranks/ties, gap/action exclusions, future-prefix invariance, prior-session timing, endpoint purging, training-only preprocessing, deterministic CPU regression, capability rejection, regime-mixture dispersion, PSD/support, optimizer units/cash/caps/infeasibility/turnover, hash tampering/path injection and immutable B4 archives. Existing regressions were not weakened or removed. The secure `.env` ignore rule is preserved rather than rebasing its historical hash.

**75 frontend tests, production build and5 C++ Release targets passed.** Existing dependency deprecations, React SVG-title test warnings and Framer Motion bundling directives remain warnings, not claimed repairs. [Initial regression](outputs/b4_3/v2/regression_receipt.json) and [final post-integration commands/logs](outputs/b4_3/v2/final_regression_receipt.json) both executed with679 Python passes/one known failure,75 frontend passes and5 C++ passes.

Actual headless Firefox—not only HTTP—passed historical-date and ranking interactions,390/768/1440 layouts, dark/light view, no research-triggered orders, WIPRO synthetic BUY5/SELL2/mobile SELL1, exact paise fees/cash and balanced journals, holdings/account separation and quote-expiry/disconnection rejection. [Acceptance](outputs/b4_3/v2/browser-v4/acceptance.json). Five console errors were expected WebSocket connection failures after deliberately stopping the backend; no React exception was identified. Earlier browser harness attempts are retained: a POST was correctly blocked403 rather than405, and native-select automation did not reliably change selection; explicit ranking/date controls were added and successfully exercised.

Initial cash₹1,000,000; after desktop synthetic transactions₹987,465.55; holdings3, then2 after mobile sale. No live broker order, historical P&L or user-account write. API rejects untrusted origins and research mutations; Vite proxy and intended local development origin worked. Backend8010/frontend5174 were the tested ports.

Preservation: original1,259/1,260 match, sole old `.gitignore` mismatch; B4 seal63/63; RAMA-X111/116 match, remaining five are the authorized frontend entry and regenerated build assets. All archived RAMA-X models/results/reports and old B3 backend remain unchanged. `.env` was not read/hashed/changed by the research/audit code; metadata matches. Initial audit falsely compared octal mode text against decimal384; [corrected metadata-only audit](outputs/b4_3/v2/archive_integrity_final.json) retains the original record and fixes only the comparison. No preservation baseline was rewritten.

UI skills influenced only semantic theme-token reuse, readable tables, explicit uncertainty/empty states and accessible controls. No application redesign or trading behavior change.
