import numpy as np
import pandas as pd
from scipy.stats import norm

from research.nse_alpha_stage1.statistics import bh_adjust


def primary_loss(y, f, event=False):
    y, f = np.asarray(y, float), np.asarray(f, float)
    return (f - y) ** 2 if event else np.log(f) + y / f


def deviance(y, f):
    y, f = np.asarray(y, float), np.asarray(f, float)
    ok = y > 0
    return np.mean(np.log(f[ok] / y[ok]) + y[ok] / f[ok] - 1) if ok.any() else np.nan


def scores(y, f, event=False, realized_return=None, h=1):
    y, f = np.asarray(y, float), np.asarray(f, float)
    result = {"n": len(y), "primary_loss": float(primary_loss(y, f, event).mean()), "mae": float(np.abs(f - y).mean()), "rmse": float(np.sqrt(np.mean((f - y) ** 2))), "forecast_mean": float(f.mean()), "target_mean": float(y.mean()), "forecast_std": float(f.std()), "forecast_change_rms": float(np.sqrt(np.mean(np.diff(f) ** 2)))}
    if event:
        pred = f >= .5
        count = int(y.sum())
        tp = int((pred & (y == 1)).sum())
        result.update(events=count, prevalence=float(y.mean()), predicted_events=int(pred.sum()), true_positive=tp, false_positive=int((pred & (y == 0)).sum()), false_negative=count-tp, precision=tp / pred.sum() if pred.sum() else np.nan, recall=tp / count if count else np.nan, log_score=float(-np.mean(y * np.log(f.clip(1e-12, 1-1e-12)) + (1-y) * np.log((1-f).clip(1e-12, 1-1e-12)))))
    else:
        result["qlike_deviance_positive_targets"] = deviance(y, f)
        result["annualized_volatility_mae"] = float(np.abs(np.sqrt(252*f) - np.sqrt(252*y)).mean())
        result["annualized_volatility_rmse"] = float(np.sqrt(np.mean((np.sqrt(252*f) - np.sqrt(252*y))**2)))
        if h == 1 and realized_return is not None:
            result["gaussian_zero_mean_negative_log_score"] = float(np.mean(.5 * (np.log(2*np.pi*f) + np.asarray(realized_return)**2/f)))
    return result


def reliability(y, p):
    y, p = np.asarray(y, float), np.asarray(p, float)
    ids = np.minimum((p * 10).astype(int), 9)
    result = []
    for b in range(10):
        ok = ids == b
        n = int(ok.sum())
        if not n:
            continue
        rate = y[ok].mean()
        z = 1.96
        center = (rate + z*z/(2*n)) / (1+z*z/n)
        half = z*np.sqrt(rate*(1-rate)/n + z*z/(4*n*n)) / (1+z*z/n)
        result.append({"bin": b, "n": n, "events": int(y[ok].sum()), "forecast_probability": float(p[ok].mean()), "event_rate": float(rate), "wilson_low_descriptive_iid": float(center-half), "wilson_high_descriptive_iid": float(center+half)})
    return result


def paired_inference(difference, config):
    """Year-stratified circular calendar blocks; NaN eligibility stays explicit."""
    rng = np.random.default_rng(config["seed"])
    B, block = config["bootstrap_repetitions"], config["bootstrap_block_sessions"]
    sums, counts = np.zeros(B), np.zeros(B)
    n = int(difference.notna().sum())
    mean = float(difference.mean())
    covariance = 0.
    for _, group in difference.groupby(difference.index.year):
        values = group.to_numpy(float)
        centered = np.where(np.isfinite(values), values-mean, 0.)
        covariance += centered @ centered
        for k in range(1, min(config["hac_lags"], len(values)-1)+1):
            covariance += 2*(1-k/(config["hac_lags"]+1))*(centered[k:] @ centered[:-k])
        starts = rng.integers(len(values), size=(B, int(np.ceil(len(values)/block))))
        indices = ((starts[..., None] + np.arange(block)) % len(values)).reshape(B, -1)[:, :len(values)]
        sample = values[indices]
        sums += np.nansum(sample, axis=1)
        counts += np.isfinite(sample).sum(axis=1)
    bootstrap = sums/counts
    lo, hi = np.quantile(bootstrap, [.025, .975])
    se = np.sqrt(max(covariance, 0))/n
    return {"mean_difference_HMM_minus_baseline": mean, "block_ci_low": float(lo), "block_ci_high": float(hi), "hac_standard_error": float(se), "hac_two_sided_p": float(2*norm.sf(abs(mean/se))) if se > 0 else 1., "paired_n": n}


def comparison_family(models):
    comparisons = []
    for hmm in ("H1", "H2"):
        for target in ("variance_1", "variance_5", "event_1", "event_5"):
            for baseline in ("historical", "rolling21", "ewma94", "vix_calibrated", "event_logistic"):
                if target.startswith("variance") and baseline == "event_logistic":
                    continue
                comparisons.append((hmm, baseline, target))
    if len(comparisons) != 36 or set(models) != {"H1", "H2", "historical", "rolling21", "ewma94", "vix_calibrated", "event_logistic"}:
        raise ValueError("trial family mismatch")
    return comparisons
