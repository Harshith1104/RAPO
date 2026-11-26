# Strategies and controls

| Configuration | Evidence / calculation | Date at default view | Comparability |
|---|---|---|---|
|S1 RAMA-Rank · Top10|Saved Ridge Top10 target;serialized inference replay|2023-11-01|RANK_36_SCREENED_PRICE_PANEL|
|S2 RAMA-Rank + Markowitz|Existing held-out Ridge calibration + existing regularized MVO + plain covariance|2023-11-01|RANK_36_SCREENED_PRICE_PANEL|
|S3 HMM + Markowitz · same Ridge means|Same Ridge means/constraints + stored two-state mixture covariance|2023-11-01|RANK_36_SCREENED_PRICE_PANEL|
|S4 RAMA-X combined|Saved X4 residual momentum/reversal,HMM reliability/uncertainty and MVO target|2023-10-13|RAMAX_40_RESIDUAL_PANEL_STRIDE21|

S1-S3 and Rank equalweight/minimum-variance controls share one preforecast risk-qualified pool.Dates use actual archived sessions;missing/current dates are rejected.Their new one-date MVO previews start independently from an explicit all-cash target,so initial distance.9 is deployment arithmetic,not repeated monthly trading turnover.Existing D/E/F targets in B4.3 use XGBoost means and were not relabeled Ridge targets.

S4's controls are B0equalweight,B1minimum variance,B4no-HMM experts,B5conventional reliability,B6no MVO and B7no turnover penalty.Replay uses previous successful *archived* targets,including disappeared holdings and cash,to verify target distance.No drifted or executed holdings are invented.S4's forecast exports are evaluation-selected and are display-only;they are never fed into a new decision or merged with the Rank panel.Full S4 covariance is NOT_ESTIMABLE from that target archive;its stored scalar ex-ante variance is available.

Ranking IC,forecast errors,confidence intervals and corrected hypothesis tests are copied from their exact evaluated source families.New allocation diagnostics are not new performance tests.All net returns,Sharpe,CAGR,drawdown,realized turnover/costs and genuine prospective alpha remain NOT_ESTIMABLE.There is no cross-family return leaderboard or fabricated equity curve.

Historical Ridge IC≈.04957 has a95% descriptive block interval≈[−.00743,.10761].The prior HMM contribution gates fail.Retired volumeV1 ΔIC≈−.000420 has an interval spanning zero.Strict AX2 remains provenance-blocked;the newer five-session proposal has no market outcomes.These findings are displayed without promotion or reinterpretation.
