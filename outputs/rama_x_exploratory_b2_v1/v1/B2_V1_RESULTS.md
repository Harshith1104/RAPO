# B2 versus V1: EXPLORATORY_NULL_OR_NEGATIVE

The frozen primary two-session-lag study executed six historical model fits, with twelve further fits for predeclared lag1/lag5 diagnostics: **18 total; zero parameter searches**. All-actions sensitivity failed coverage and had zero fits. Strict AX2 was not trained.

| Primary metric | Value |
|---|---:|
| B2 mean rank IC | 0.000043004754 |
| V1 mean rank IC | -0.000376582168 |
| Paired V1 − B2 | -0.000419586922 |
|95% moving-block interval|[-0.002904965186, 0.002728242315]|
|Centered-bootstrap two-sided p|0.768615692|
|Scored / scheduled dates|723 / 742|
|Fixed-stride nonoverlap dates|37|
|Nonoverlap mean delta IC|-0.002901430843|
|Approximate 63-session block-equivalent count|11.48|

| Year | Paired dates | B2 IC | V1 IC | Delta IC |
|---|---:|---:|---:|---:|
| 2021 | 248 | 0.01081848 | 0.00958932 | -0.00122916 |
| 2022 | 248 | -0.01872628 | -0.01894568 | -0.00021940 |
| 2023 | 227 | 0.00877633 | 0.00902251 | +0.00024618 |

**No supported incremental volume signal.** Both absolute mean ICs are near zero; the primary increment is slightly negative and the interval includes zero. Only one of three annual increments is positive. This is not evidence that all volume information is useless: it is a negative/null result for this one feature, estimator, survivor-selected panel and disclosed vintage assumptions.

`primary/datewise_paired_IC.csv`, predictions, model/preprocessing artifacts, monthly diagnostics and optional replay code permit exact review. NaN forecast slots are retained rather than asserted as real predictions. Portfolio/cost and lag results are secondary and cannot change the primary classification. The diagnostic regime split has positive-past-market 60 delta−0.00184139 over 532 dates and nonpositive delta+0.00354063 over 191 dates; no regime-specific model was selected or trained.
