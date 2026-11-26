# Stage 1 test and preservation report

Executed full Python suite: **160 passed, zero failures/errors, zero skips, zero
expected failures**, in 12.06 seconds. This includes all 133 earlier preservation
tests and 27 new Stage 1 cases. C++ Release preservation: **5/5 CTest targets
passed**. Thirty existing third-party hmmlearn/NumPy deprecation warnings remain
visible; no new historical HMM was fitted.

## Stage gates and coverage

H1's first twelve tests passed before secondary signal implementation and before
historical signal evaluation. The expanded test set checks lagged beta,
closed-form residual arithmetic, future-prefix invariance, missing ranks,
insufficient windows, exact forward compounding, label-year purging, dividends,
split continuity, missing sessions, chronological boundaries, small candidate
budgets, known IC ordering, non-executable labels, HAC missingness, deterministic
blocks, BH adjustment, training-only partitions, the inert regime interface,
source action exclusions, completed unique registries, and archive preservation.

The exact original compounded-return reference was added as a separately
registered mandatory comparison. Its formula and registry checks passed in the
final suite. It did not overwrite the initial frozen signals/results.

## Actual release command

```bash
.venv/bin/python -m research.nse_alpha_stage1.validation
```

This invokes the full Python suite with JUnit output and the C++ Release suite,
then checks preserved files and normalized research inputs. Results, command
logs, package versions, source/version hashes and JUnit XML are under
`outputs/nse_a3_4_stage1/validation/v1/`.

All **392 protected pre-existing files** retain their hashes. All 41 normalized
input files used here (40 equities plus NIFTY 50) match the hashes captured in
the provenance export. The A3.3 and A3.4.1 outputs, configurations, diagnostic
reports, Phase 5/6 source/results, and protected C++ components remain unchanged.

The source repository version is
`71cce270fbdcca7f94f360f41f3e423725c9734a`. This project directory is not a Git
worktree; the receipt records that explicitly. The protocol hash, input hashes,
code hashes and fixed seed provide the available reproduction trail.

Two official bhavcopy requests timed out; no quote-validation success is claimed.
The price-execution restriction remains enforced. Predictive IC tests are not
financial backtests, and the test pass does not certify tradability or alpha.
