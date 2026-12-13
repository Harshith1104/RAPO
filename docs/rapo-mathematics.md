# RAPO mathematics for the project defense

RAPO asks three questions in order. Which stocks look stronger than their peers? How should a portfolio spread its budget? Is there enough evidence to act? S1 answers the first question with a ranking and a simple allocation. S2 adds estimated returns and shared market risk. S3 changes the risk estimate as the probabilities of different market regimes change.

## Is our covariance matrix singular?

**The stored covariance matrices used in the checked S1, S2, and S3 examples are nonsingular.** A matrix is singular when at least one direction has zero variance, so the risk estimate cannot distinguish that combination of assets. For these symmetric matrices, all eigenvalues were positive and numerical rank equaled the number of assets.

| Stored example | Size | Numerical rank | Smallest eigenvalue | Largest eigenvalue | Condition number |
| --- | ---: | ---: | ---: | ---: | ---: |
| Defense S1/S2 shared Ledoit–Wolf matrix, 537 admitted daily observations | 15 × 15 | 15 | 0.0000824347 | 0.00127246 | 15.44 |
| Website S1/S2 archive, 1 November 2023 | 33 × 33 | 33 | 0.0000774496 | 0.00341834 | 44.14 |
| Website S3 regime-conditioned archive, 1 November 2023 | 33 × 33 | 33 | 0.0000572274 | 0.00222635 | 38.90 |

The condition number is the largest eigenvalue divided by the smallest. A large value would indicate sensitivity to changes in the inputs. The 15-stock run used about 5.52% Ledoit–Wolf shrinkage and zero additional diagonal ridge. Its shared matrix estimated daily volatility at 0.803210% for S1 and 0.708320% for S2, about 11.81% lower for S2 in that calculation. That is estimated risk under the same historical input, with no implied realized gain.

A raw covariance matrix can still be singular. With $T$ complete observations for $N$ stocks, centering limits the rank to $\min(N,T-1)$. Duplicated or linearly dependent columns can reduce it further. A current S3 matrix needs its own qualified data and numerical check.

The table uses the matrices stored in the [15-stock calculation](../outputs/rama_live_s2_final_qualification/v1/CURRENT_S2_CALCULATION.json) and the [website strategy archive](../outputs/btp_strategy_demo/v1/strategy_bundle.json). Compute it with NumPy's `matrix_rank` and `eigvalsh` on `covariance` in the former and `snapshots["2023-11-01"]["strategies"][i]["covariance"]["matrix"]` in the latter. Eigenvalues are in daily squared decimal-return units.

## 1. Turn prices into model inputs

- **Daily return** $r_{i,t}=P_{i,t}/P_{i,t-1}-1$ measures the change in a stock's price on a compatible unit basis. A split can halve the quoted price without destroying half the investor's wealth. The research screens incompatible action and identity intervals. The price-return series discussed here excludes dividend income.
- **Compounded return** over $h$ sessions is $\prod_{j=1}^{h}(1+r_j)-1=\exp(\sum_j\log(1+r_j))-1$. Five-session return and 20-session momentum use this same arithmetic over different windows. The 60-session log feature uses the sum before exponentiating.
- **Volatility and downside** summarize the size of moves. The rolling volatility is sample standard deviation. Downside is $\sqrt{\mathrm{mean}(\min(r,0)^2)}$ over the window, so a positive day contributes zero to this feature.
- **Market context** comes from the equal-weight mean of eligible stock returns, requiring coverage. Beta is $\operatorname{Cov}(r_i,r_m)/\operatorname{Var}(r_m)$. Relative momentum subtracts the market basket's 20-session compounded return. Breadth is the fraction of observed stocks with positive returns. Dispersion is the standard deviation across stocks. Cross-sectional features also rank momentum and volatility among peers.
- **Training target** is the compounded return over sessions $t$ through $t+19$, converted to a percentile rank with averaged ties. The code divides rank by the peer count. The slide's 0-to-1 example uses endpoint-normalized illustrative ranks. Features stop at $t-1$, labels require all 20 returns, and training drops labels whose last session overlaps validation. [Feature and label code](../research/rama_rank/core.py)

## 2. Rank stocks and test the ranking

Ridge fits $\hat y=b+x^\top\beta$ by minimizing $\sum(y-\hat y)^2+\alpha\sum_j\beta_j^2$. It median-imputes eligible feature gaps, flags imputed features, and standardizes inputs. The penalty discourages large coefficients when features overlap. XGBoost is the challenger. It adds trees sequentially, $f_m(x)=f_{m-1}(x)+\eta h_m(x)$, to reduce the objective with regularized trees. Momentum and reversal use positive and negative recent momentum as simple benchmarks.

Spearman rank IC is the Pearson correlation between predicted and observed ranks within a date. The mean IC averages those date-level scores. For overlapping 20-session labels, HAC adjusts the standard error for serial dependence, a block bootstrap resamples adjacent dates together, and Holm adjusts multiple p-values using ordered p-values and the remaining test count. The deck's Ridge interval crosses zero. Numerical replay verifies computations from saved inputs and has a different purpose from testing prediction accuracy.

## 3. Convert a ranking into three portfolios

**S1.** Pick the top ten eligible names and assign $0.90/10=0.09$ of portfolio value to each, keeping 10% in cash. In the illustrative ₹10,000 example that is ₹900 per stock and ₹1,000 cash.

**S2.** Calibrate scores into conservative daily active expected returns before allocating. In the historical Rank code, the held-out slope is $b=s^\top y/(s^\top s+100)$, shrunk to $0.1b$. The daily input is $\operatorname{clip}(s(0.1b)/20,-0.002,0.002)$. Dividing by 20 is a first-order daily conversion. A distinct 15-stock qualification calculation has its own calibration receipt.

For the risk input, a sample covariance is $S=R_c^\top R_c/(T-1)$, where $R_c$ holds centered returns. Ledoit–Wolf blends an empirical covariance $S_0$ with a scaled identity $F=\operatorname{tr}(S_0)I/N$ using $\Sigma=(1-\delta)S_0+\delta F$. This stabilizes the estimate. Portfolio expected return is $w^\top\mu$, variance is $w^\top\Sigma w$, and volatility is its square root. On a budget of ₹10,000, a daily volatility of 0.803210% corresponds to roughly ₹80.32 of one-standard-deviation variation.

The allocation trades off $\gamma w^\top\Sigma w-w^\top\mu$ subject to $\sum w_i=0.90$ and $0\le w_i\le0.10$. The dated 15-stock optimizer adds $0.02\lVert w-w_{anchor}\rVert_2^2$ and a turnover penalty of 0.0001, with $\gamma=10$. One-way target distance is half the sum of absolute weight changes including cash. From all cash to 90% equity it is always 0.90, so that dated turnover term cannot select between candidate stock allocations. Stock concentration is $\sum(w_i/0.90)^2$, with effective holdings equal to its reciprocal. [Optimization code](../research/nse_direct_a35/numerics.py)

**S3.** A Gaussian HMM assumes hidden state $z_t$, transition probabilities $A_{ij}=P(z_t=j\mid z_{t-1}=i)$, and Gaussian emissions $p(x_t\mid z_t=j)$. Filtering updates $a_t(j)\propto p(x_t\mid z_t=j)\sum_i a_{t-1}(i)A_{ij}$, using observations available through $t$. Normalize the result to sum to one, then advance it through $A$ for next-session probabilities $q$. Unlike smoothers, that calculation needs no future observations. State labels identify fitted patterns. Calling them bull or bear requires a separate interpretation.

The regime mixture uses $\bar\mu=\sum_kq_k\mu_k$ and $\Sigma_{mix}=\sum_kq_k[\Sigma_k+(\mu_k-\bar\mu)(\mu_k-\bar\mu)^\top]$. The second term captures risk from uncertainty about which state mean applies. In the website's archived S3 comparison the allocation uses the same Ridge expected-return vector as S2 and substitutes the regime-conditioned risk matrix. Entropy $-\sum_kq_k\log q_k$ summarizes state uncertainty. Gaussian covariance forecast loss compares the log determinant and the realized quadratic form. Lower loss is evidence of a better fitted risk forecast on that sample. [Mixture](../research/rama_rank/core.py) and [risk tests](../research/rama_rank/risk.py)

RAMA-X explores whether volume and HMM reliability improve residual forecasts. Its loss comparisons use mean squared error $\mathrm{mean}((y-\hat y)^2)$, time-dependent uncertainty estimates, and multiple-test correction. The reported results do not support promoting these experiments to an active execution strategy.

### Related research calculations

The conditional risk test computes each state's moments using filtered probabilities as observation weights. With state mass $n_k=\sum_t a_t(k)$, the weighted mean is $\mu_k=\sum_t a_t(k)r_t/n_k$. The state covariance centers on that mean and divides the weighted outer products by $n_k$. The checked implementation pools that estimate with the global covariance using 126 prior rows. The Gaussian covariance loss is $(\log\det\Sigma+y^\top\Sigma^{-1}y)/N$, for realized return vector $y$ and $N$ assets. The code solves a linear system rather than explicitly forming an inverse.

RAMA-X forms a residual $e_{i,t}=r_{i,t}-\beta_{i,t-1}r_{m(-i),t}$ using a leave-one-stock-out market basket. Its momentum and reversal experts divide lagged residual momentum and negative recent residual sums by rolling residual volatility. A ridge model combines their ranks. The regime change probability is $1-\sum_k a_t(k)A_{kk}$, and RAMA-X normalizes entropy by $\log K$ for $K$ states. The reliability multiplier $1/[1+\max(0,z)]$ shrinks forecasts as the calibrated log-loss signal $z$ rises. The separate volume experiment measured log volume minus the median log volume of the preceding 20 sessions and interacted that surprise with a completed-session return. [RAMA-X model](../research/rama_x/model.py)

The earlier two-ETF prototype also advances filtered probabilities through a transition matrix and uses the mixture moments for next-day allocation. It scales daily mean and covariance by the number of trading days for the optimizer, and uses the largest predicted state probability to adjust exposure confidence. These are predecessor experiments, separate from the deployed equity study. [Two-ETF allocation](../src/allocation.py)

## 4. Paper accounting and measured performance

The ledger uses integer paise. For quote price $p$ and slippage rate $b_s$ in basis points, the slippage adjustment is $\lceil p b_s/10{,}000\rceil$. Add it on a buy and subtract it on a sell. For quantity $q$, gross value is $q p_{modeled}$ and fee is $\lceil gross\times b_f/10{,}000\rceil$. Cash changes by $-gross-fee$ on a buy or $gross-fee$ on a sell. Cash reserves and available shares constrain settlement. Estimated NAV is cash plus the sum of shares times eligible marks. If eligible marks are missing, NAV is withheld. An unfunded portfolio has no NAV to calculate from the proposed capital. [Paper-fill code](../paper_trading/rapo_fill.py)

With funded and actually marked history, drawdown is $NAV_t/\max_{u\le t}NAV_u-1$. Annualized compounded growth and the Sharpe ratio require appropriate observed return intervals. A hypothetical allocation table alone cannot supply either measure.
