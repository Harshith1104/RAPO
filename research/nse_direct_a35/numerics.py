"""Small isolated daily-unit risk/weight diagnostics, not a trading simulator."""
import numpy as np
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf


def validate_covariance(covariance):
    c=np.asarray(covariance,dtype=float)
    if c.ndim!=2 or c.shape[0]!=c.shape[1] or not len(c) or not np.isfinite(c).all():
        raise ValueError("invalid covariance dimensions/values")
    if not np.allclose(c,c.T,rtol=0,atol=1e-12):raise ValueError("asymmetric covariance")
    if np.linalg.eigvalsh(c).min() < -1e-12:raise ValueError("non-PSD covariance")
    return c


def estimate(history,method,decay=.94,*,units="decimal_simple_return_per_session"):
    if units!="decimal_simple_return_per_session":raise ValueError("covariance input daily-return units required")
    x=np.asarray(history,dtype=float)
    if x.ndim!=2 or x.shape[0]<126 or x.shape[1]<2 or not np.isfinite(x).all():
        raise ValueError("need126 finite synchronous training rows")
    if method not in {"diagonal","sample","ledoit_wolf","ewma"} or not 0<decay<1:
        raise ValueError("invalid prespecified estimator")
    shrinkage=None
    if method in {"diagonal","sample"}:
        c=np.cov(x,rowvar=False,ddof=1)
        if method=="diagonal": c=np.diag(np.diag(c))
    elif method=="ledoit_wolf":
        fit=LedoitWolf().fit(x);c=fit.covariance_;shrinkage=float(fit.shrinkage_)
    else:
        w=decay**np.arange(len(x)-1,-1,-1,dtype=float);w/=w.sum()
        z=x-w@x;c=(z*w[:,None]).T@z/(1-w@w)
    c=(c+c.T)/2
    before=float(np.linalg.eigvalsh(c).min())
    floor=max(float(np.trace(c)/len(c))*1e-8,1e-12)
    ridge=max(0.,floor-before)
    c=c+np.eye(len(c))*ridge
    validate_covariance(c)
    return c,dict(method=method,training_rows=len(x),assets=x.shape[1],units="daily_decimal_return_squared",
        min_eigenvalue_before=before,diagonal_ridge=ridge,min_eigenvalue=float(np.linalg.eigvalsh(c).min()),
        condition_number=float(np.linalg.cond(c)),shrinkage=shrinkage,
        warning="ILL_CONDITIONED_OR_SINGULAR_REGULARIZED" if ridge>0 else "NONE")


def target_weights(mu,covariance,method,*,budget=.9,max_weight=.1,gamma=10.,
                   expected_units="decimal_simple_return_per_session",covariance_units="daily_decimal_return_squared"):
    """Fixed90% equity +10% cash; no implied cash yield or executed trade.

    Maximize mu'w - gamma*w'Cw. mu is daily decimal return, covariance daily
    squared return; gamma has inverse-decimal-return units. Identical equity
    budget across methods prevents the trivial all-cash minimum-variance result.
    """
    if expected_units!="decimal_simple_return_per_session" or covariance_units!="daily_decimal_return_squared":
        raise ValueError("incompatible forecast/covariance units")
    c=validate_covariance(covariance);mu=np.asarray(mu,float);n=len(mu)
    if mu.shape!=(len(c),) or not np.isfinite(mu).all() or (np.abs(mu)>.02+1e-12).any():
        raise ValueError("invalid/different-unit expected returns")
    if not 0<budget<=1 or not 0<max_weight<=1 or n*max_weight<budget-1e-12 or not np.isfinite(gamma) or gamma<=0:
        raise ValueError("infeasible constraints or scaling")
    if method not in {"equal_weight","minimum_variance","regularized_mvo"}:raise ValueError("unregistered optimizer")
    x=np.full(n,budget/n)
    if method=="equal_weight":
        success=True;message="fixed_equal_weight";iterations=0
    else:
        m=np.zeros(n) if method=="minimum_variance" else mu
        risk=1. if method=="minimum_variance" else gamma
        result=minimize(lambda w:1e4*(risk*w@c@w-m@w),x,
            jac=lambda w:1e4*(2*risk*c@w-m),method="SLSQP",bounds=[(0.,max_weight)]*n,
            constraints=[dict(type="eq",fun=lambda w:w.sum()-budget,jac=lambda w:np.ones(n))],
            options=dict(maxiter=1000,ftol=1e-11))
        x=result.x;success=bool(result.success);message=str(result.message);iterations=int(result.nit)
    violation=max(float(np.max(-x)),float(np.max(x-max_weight)),abs(float(x.sum()-budget)),0.)
    if not success or violation>1e-7 or not np.isfinite(x).all():
        raise ValueError("solver/constraint failure; no silent fallback or renormalization: "+message)
    return x,dict(method=method,solver="fixed" if method=="equal_weight" else "scipy_SLSQP_convex_QP_with_analytic_gradient",
        success=success,message=message,iterations=iterations,maximum_constraint_violation=violation,
        cash_weight=1-float(x.sum()),equity_weight=float(x.sum()),max_stock_weight=float(x.max()),
        daily_expected_return=float(x@mu),daily_forecast_volatility=float(np.sqrt(x@c@x)),
        concentration_HHI=float(np.sum((x/budget)**2)),effective_holdings=float(budget**2/(x@x)),
        holdings_gt_1e_6=int((x>1e-6).sum()),units="daily decimal returns; hypothetical target weights, not realized trades")
