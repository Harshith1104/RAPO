import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import nnls
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

from research_pipeline.loader import ResearchDataStore
from research_pipeline.quality import _nse_sessions, NSE_SPECIAL_SESSIONS
from research.nse_alpha_stage1.data import validate_adjusted_bars


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(root):
    paths = []
    for directory in ("src", "tests", "research", "research_pipeline", "outputs", "hft_engine"):
        for p in (root / directory).rglob("*"):
            rel = p.relative_to(root)
            if not p.is_file() or "__pycache__" in rel.parts or any(x.startswith("build") for x in rel.parts):
                continue
            if "nse_risk_stage2" in rel.parts or "nse_a3_4_stage2" in rel.parts:
                continue
            paths.append(p)
    paths += [p for p in root.iterdir() if p.is_file() and p.suffix in (".md", ".json", ".csv", ".py") and not p.name.startswith(("A3_4_STAGE2_", "run_nse_stage2"))]
    return {str(p.relative_to(root)): digest(p) for p in sorted(set(paths))}


def verify_inventory(root, before):
    changed = [p for p, sha in before.items() if not (root / p).is_file() or digest(root / p) != sha]
    if changed:
        raise RuntimeError(f"protected artifacts changed: {changed}")
    return len(before)


def load_data(root, config):
    clock = _nse_sessions(config["research_start"], config["research_end"])
    clock = clock.union(pd.DatetimeIndex([s for s in NSE_SPECIAL_SESSIONS if pd.Timestamp(config["research_start"]) <= s <= pd.Timestamp(config["research_end"])]))
    clock = clock.sort_values().rename("session")
    store = ResearchDataStore(root / "FREE_NSE_DATA_MANIFEST.json")
    series, audits, provenance, flags = {}, [], [], []
    for symbol in ("NIFTY_50", "INDIA_VIX"):
        d = store.load_bars(symbol, start=config["research_start"], end=config["research_end"], as_of=config["research_end"]).set_index("date").sort_index()
        if d.empty or d.index.has_duplicates or not d.index.isin(clock).all():
            raise ValueError("invalid input session sequence")
        r, quality = validate_adjusted_bars(d, clock)
        joined = d.reindex(clock)
        if quality.adjustment_mismatch.any():
            raise ValueError("adjustment arithmetic failed")
        series[symbol] = joined.adjusted_close.where(joined.adjusted_close.gt(0))
        if symbol == "NIFTY_50":
            series["return"] = r
        audits.append({"symbol": symbol, "sessions": len(clock), "observations": len(d), "missing_sessions": int(joined.adjusted_close.isna().sum()), "valid_daily_returns": int(r.notna().sum()), "adjustment_mismatches": int(quality.adjustment_mismatch.sum()), "max_factor_error": float(quality.adjustment_relative_error.max()), "intraday_timestamp_present": int(d.timestamp.notna().sum()), "adjustment_conventions": sorted(d.adjustment_convention.dropna().unique().tolist())})
        meta = store.metadata(symbol)
        provenance.append({"symbol": symbol, "path": meta["normalized_path"], "sha256": digest(meta["normalized_path"]), "metadata": meta})
        flags.append(quality.assign(symbol=symbol))
    data = pd.DataFrame(series, index=clock)
    return data, audits, provenance, pd.concat(flags)


def targets(returns, config):
    out = pd.DataFrame(index=returns.index)
    for h in (1, 5):
        future = pd.concat([returns.shift(-k) for k in range(1, h + 1)], axis=1)
        valid = future.notna().all(axis=1)
        out[f"variance_{h}"] = future.pow(2).mean(axis=1).where(valid)
        cum = future.iloc[:, 0] if h == 1 else (1 + future).prod(axis=1) - 1
        out[f"event_{h}"] = cum.lt(config[f"downside_{h}"]).astype(float).where(valid)
        out[f"return_{h}"] = cum.where(valid)
        out[f"end_{h}"] = pd.Series(returns.index, index=returns.index).shift(-h)
    out["volatility_5"] = np.sqrt(252 * out.variance_5)
    out["information_through"] = returns.index
    out["forecast_session"] = pd.Series(returns.index, index=returns.index).shift(-1)
    return out


def features(data):
    r = data["return"]
    rolling = r.pow(2).rolling(21, min_periods=15).mean()
    vix = data.INDIA_VIX.shift(1)
    out = pd.DataFrame({"return": r, "log_rolling21_variance": np.log(rolling.clip(lower=1e-10)), "log_vix_lag1": np.log(vix)}, index=data.index)
    classifier = pd.DataFrame({"log_variance": out.log_rolling21_variance, "log_vix_lag1": out.log_vix_lag1, "return5": r.rolling(5, min_periods=5).sum(), "drawdown63": data.NIFTY_50 / data.NIFTY_50.rolling(63, min_periods=40).max() - 1}, index=data.index)
    return out, classifier


def training_mask(index, labels, end, h):
    return (index <= pd.Timestamp(end)) & (labels[f"end_{h}"] <= pd.Timestamp(end))


def evaluation_mask(index, labels, year, h):
    return (index.year == year) & (labels[f"end_{h}"] <= pd.Timestamp(f"{year}-12-31"))


def validate_forecast(values, event=False):
    x = np.asarray(values, float)
    if not np.isfinite(x).all() or np.any(x < 0) or (event and np.any(x > 1)):
        raise ValueError("invalid probability/negative or nonfinite variance")
    if not event and np.any(x == 0):
        raise ValueError("variance must be positive")
    return x


class EventCalibrator:
    """Training-only median imputation, standardization and unbalanced logistic."""
    def fit(self, x, y):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        ok = np.isfinite(y)
        x, y = x[ok], y[ok]
        self.medians = np.nanmedian(x, axis=0)
        if not np.isfinite(self.medians).all() or len(y) < 30:
            raise ValueError("insufficient classifier training")
        self.scaler = StandardScaler().fit(np.where(np.isfinite(x), x, self.medians))
        self.rate = (y.sum() + 1) / (len(y) + 2)
        self.model = None
        if len(np.unique(y)) > 1:
            self.model = LogisticRegression(C=1., solver="lbfgs", max_iter=1000).fit(self.scaler.transform(np.where(np.isfinite(x), x, self.medians)), y)
        return self

    def predict(self, x):
        x = np.asarray(x, float)
        if self.model is None:
            return np.full(len(x), self.rate)
        return self.model.predict_proba(self.scaler.transform(np.where(np.isfinite(x), x, self.medians)))[:, 1]


def baseline_forecasts(data, label, classifier, year, config):
    """No HMM imports or calls: must pass its own gate first."""
    r2 = data["return"].pow(2)
    past = data.index <= pd.Timestamp(f"{year - 1}-12-31")
    fallback = float(r2[past].mean())
    historical = r2.expanding(min_periods=252).mean().fillna(fallback)
    rolling = r2.rolling(21, min_periods=15).mean().fillna(historical)
    ewma = r2.ewm(alpha=.06, adjust=False, ignore_na=True, min_periods=21).mean().fillna(historical)
    # VIX is quoted in annualized percent. Calibrate independently by horizon.
    vx = (data.INDIA_VIX.shift(1) / 100).pow(2) / 252
    out, details = {}, {}
    for h in (1, 5):
        train = training_mask(data.index, label, f"{year - 1}-12-31", h)
        usable = train & vx.notna() & label[f"variance_{h}"].notna()
        scale = float(label.loc[usable, f"variance_{h}"].mean())
        design = np.c_[np.ones(usable.sum()), vx[usable].to_numpy() / scale]
        beta, _ = nnls(design, label.loc[usable, f"variance_{h}"].to_numpy() / scale)
        vix_prediction = pd.Series((beta[0] + beta[1] * vx / scale) * scale, index=data.index).fillna(historical).clip(lower=config["variance_floor"])
        variances = {"historical": historical, "rolling21": rolling, "ewma94": ewma, "vix_calibrated": vix_prediction}
        for name, prediction in variances.items():
            f = out.setdefault(name, pd.DataFrame(index=data.index))
            f[f"variance_{h}"] = prediction.clip(lower=config["variance_floor"])
            validate_forecast(f[f"variance_{h}"])
            if name == "historical":
                y = label.loc[train, f"event_{h}"].dropna()
                f[f"event_{h}"] = (y.sum() + 1) / (len(y) + 2)
            else:
                x = np.log(prediction.to_numpy()).reshape(-1, 1)
                cal = EventCalibrator().fit(x[train], label.loc[train, f"event_{h}"])
                f[f"event_{h}"] = cal.predict(x)
            validate_forecast(f[f"event_{h}"], event=True)
        cal = EventCalibrator().fit(classifier.loc[train], label.loc[train, f"event_{h}"])
        out.setdefault("event_logistic", pd.DataFrame(index=data.index))[f"event_{h}"] = cal.predict(classifier)
        details[f"h{h}"] = {"vix_beta_scaled": beta.tolist(), "variance_scale": scale, "calibration_last_label_end": str(label.loc[train & label[f"variance_{h}"].notna(), f"end_{h}"].max()), "training_eligible_origins": int(train.sum()), "event_classifier_imputation_medians": cal.medians.tolist(), "event_classifier_coefficients": cal.model.coef_.tolist() if cal.model is not None else []}
    return out, details
