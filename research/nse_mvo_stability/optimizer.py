"""Minimal convex extension of existing A3.5 numerical risk primitives."""
from dataclasses import dataclass
import numpy as np
from scipy.optimize import minimize
from research.nse_direct_a35.numerics import validate_covariance,target_weights
from . import LABEL

METHODS=("equal_weight","inverse_volatility","minimum_variance","regularized_mvo","shrinkage_mvo","uncertainty_mvo")


@dataclass(frozen=True)
class Constraints:
    min_exposure:float=0.
    max_exposure:float=.9
    risk_only_exposure:float=.9
    max_weight:float=.1
    max_turnover:float|None=None
    max_stock_hhi:float|None=None
    gamma:float=10.
    l2:float=.02
    turnover_penalty:float=.00005
    shrinkage:float=.1
    uncertainty_kappa:float=1.96
    ftol:float=1e-11
    maxiter:int=500


def target_turnover(weights,previous):
    """Half L1 INCLUDING cash; hypothetical target distance, not executed trades."""
    w,p=np.asarray(weights,float),np.asarray(previous,float)
    if w.shape!=p.shape or w.ndim!=1 or not np.isfinite(w).all() or not np.isfinite(p).all():
        raise ValueError("turnover requires finite aligned stock vectors")
    return .5*(float(abs(w-p).sum())+abs(float(w.sum()-p.sum())))


def capped_proportional(scores,budget,cap):
    s=np.asarray(scores,float)
    if len(s)*cap<budget-1e-12:raise ValueError("infeasible risk-only exposure/caps")
    w=np.zeros(len(s));free=np.ones(len(s),bool);left=budget
    while free.any() and left>1e-14:
        values=s[free];values=values if values.sum()>0 else np.ones(len(values))
        proposed=left*values/values.sum();ids=np.flatnonzero(free);hit=proposed>cap
        if not hit.any():w[ids]=proposed;break
        w[ids[hit]]=cap;free[ids[hit]]=False;left=budget-w.sum()
    return w


def allocate(mu,covariance,uncertainty,previous,eligibility,config=Constraints(),*,method,
             expected_units="decimal_simple_return_per_session",covariance_units="daily_decimal_return_squared",horizon=1,provenance=None):
    """Max mu'w-gamma*w'Cw-kappa*SE'w-l2||w-reference||²-tau*T.

    T=.5*(sum |stock changes|+|cash change|) via an exact L1 epigraph.
    All terms are daily decimal-return utility: gamma has inverse-return
    units, l2/tau daily-return units. kappa/shrinkage/weights are dimensionless.
    A-C deliberately use explicit risk_only_exposure; D-F have only exposure
    bounds and may hold extra cash. No silent full-investment/failure fallback.
    """
    if expected_units!="decimal_simple_return_per_session" or covariance_units!="daily_decimal_return_squared" or horizon!=1:
        raise ValueError("daily unit/horizon mismatch")
    if method not in METHODS:raise ValueError("unregistered constructor")
    cfg=config
    vals=[cfg.min_exposure,cfg.max_exposure,cfg.risk_only_exposure,cfg.max_weight,cfg.gamma,cfg.l2,cfg.turnover_penalty,cfg.shrinkage,cfg.uncertainty_kappa,cfg.ftol]
    if not np.isfinite(vals).all() or not 0<=cfg.min_exposure<=cfg.max_exposure<=1 or not 0<=cfg.risk_only_exposure<=cfg.max_exposure or not 0<cfg.max_weight<=1 or cfg.gamma<=0 or min(cfg.l2,cfg.turnover_penalty,cfg.uncertainty_kappa)<0 or not 0<=cfg.shrinkage<=1 or cfg.ftol<=0 or not isinstance(cfg.maxiter,int) or cfg.maxiter<1:
        raise ValueError("invalid constraint/penalty configuration")
    if cfg.max_turnover is not None and (not np.isfinite(cfg.max_turnover) or not 0<=cfg.max_turnover<=1):raise ValueError("invalid turnover limit")
    if cfg.max_stock_hhi is not None and (not np.isfinite(cfg.max_stock_hhi) or cfg.max_stock_hhi<0):raise ValueError("invalid absolute stock HHI limit")
    m,se,p=np.asarray(mu,float),np.asarray(uncertainty,float),np.asarray(previous,float)
    mask=np.asarray(eligibility)
    if m.ndim!=1 or se.shape!=m.shape or p.shape!=m.shape or mask.shape!=m.shape or mask.dtype!=bool:
        raise ValueError("aligned vectors and boolean eligibility required")
    fullc=np.asarray(covariance,float)
    if fullc.shape!=(len(m),len(m)):raise ValueError("covariance dimension mismatch")
    if not np.isfinite(p).all() or p.min(initial=0)<0 or p.sum()>1+1e-12:raise ValueError("invalid prior hypothetical targets")
    ids=np.flatnonzero(mask);n=len(ids)
    if n*cfg.max_weight<cfg.min_exposure-1e-12:raise ValueError("infeasible minimum exposure")
    if n==0 or cfg.max_exposure==0:
        if cfg.max_turnover is not None and target_turnover(np.zeros(len(m)),p)>cfg.max_turnover+1e-9:raise ValueError("mandatory liquidation violates turnover")
        return np.zeros(len(m)),dict(status="CASH_ONLY",cash=1.,equity=0.,turnover=target_turnover(np.zeros(len(m)),p),variance=0.,volatility=0.,expected_return=0.,constraint_violation=0.,stock_hhi=0.,normalized_stock_hhi=None,effective_holdings=0.,active_bound_indices=list(range(len(m))),method=method,label=LABEL)
    c=validate_covariance(fullc[np.ix_(ids,ids)])
    if not np.isfinite(m[ids]).all() or (abs(m[ids])>.02).any() or not np.isfinite(se[ids]).all() or (se[ids]<0).any():raise ValueError("invalid eligible mean/uncertainty")
    rawmu=m[ids];u=se[ids]
    before=float(np.linalg.eigvalsh(c).min());ridge=max(0.,max(np.trace(c)/n*1e-8,1e-12)-before);c=c+np.eye(n)*ridge
    budget=min(cfg.risk_only_exposure,n*cfg.max_weight)
    anchor=target_weights(np.zeros(n),c,"minimum_variance",budget=budget,max_weight=cfg.max_weight)[0] if budget>0 else np.zeros(n)
    actual_mu=rawmu if method=="regularized_mvo" else rawmu.mean()+cfg.shrinkage*(rawmu-rawmu.mean())
    adjusted_mu=actual_mu-cfg.uncertainty_kappa*u if method=="uncertainty_mvo" else actual_mu
    if method in METHODS[:3]:
        if not cfg.min_exposure<=cfg.risk_only_exposure<=n*cfg.max_weight+1e-12:raise ValueError("infeasible explicit risk-only exposure")
        w=capped_proportional(np.ones(n) if method=="equal_weight" else 1/np.sqrt(np.diag(c)),cfg.risk_only_exposure,cfg.max_weight) if method!="minimum_variance" else anchor
        success=True;message="explicit risk-only constructor";iterations=0
    else:
        # z = eligible stocks + full-portfolio absolute stock/cash changes.
        # Ineligible previous holdings contribute mandatory liquidation to T.
        previous_eligible=p[ids];mandatory=float(p[~mask].sum());oldcash=1-float(p.sum())
        initial=anchor.copy()
        if initial.sum()>cfg.max_exposure:initial*=cfg.max_exposure/initial.sum()
        abs0=np.r_[abs(initial-previous_eligible),abs(1-initial.sum()-oldcash)]
        z0=np.r_[initial,abs0]
        # Equivalent objective, normalized by curvature rather than an
        # arbitrary 1e4 multiplier. Avoids unnecessarily stiff SQP subproblems.
        objective_scale=1/max(2*cfg.gamma*float(np.linalg.eigvalsh(c).max())+2*cfg.l2,1e-8)
        def obj(z):
            w=z[:n];return objective_scale*(cfg.gamma*w@c@w-adjusted_mu@w+cfg.l2*np.sum((w-anchor)**2)+cfg.turnover_penalty*.5*(z[n:].sum()+mandatory))
        def jac(z):return objective_scale*np.r_[2*cfg.gamma*c@z[:n]-adjusted_mu+2*cfg.l2*(z[:n]-anchor),np.full(n+1,cfg.turnover_penalty*.5)]
        a=np.zeros((2*n+4,2*n+1));b=np.zeros(2*n+4)
        for i in range(n):
            a[2*i,n+i]=1;a[2*i,i]=-1;b[2*i]=previous_eligible[i]
            a[2*i+1,n+i]=1;a[2*i+1,i]=1;b[2*i+1]=-previous_eligible[i]
        a[2*n,-1]=1;a[2*n,:n]=1;b[2*n]=-float(p.sum())
        a[2*n+1,-1]=1;a[2*n+1,:n]=-1;b[2*n+1]=float(p.sum())
        a[2*n+2,:n]=1;b[2*n+2]=-cfg.min_exposure
        a[2*n+3,:n]=-1;b[2*n+3]=cfg.max_exposure
        if cfg.max_turnover is not None:
            extra=np.r_[np.zeros(n),np.full(n+1,-.5)]
            a=np.vstack([a,extra]);b=np.r_[b,cfg.max_turnover-.5*mandatory]
        cons=[dict(type="ineq",fun=lambda z:a@z+b,jac=lambda z:a)]
        if cfg.max_stock_hhi is not None:
            cons.append(dict(type="ineq",fun=lambda z:cfg.max_stock_hhi-z[:n]@z[:n],jac=lambda z:np.r_[-2*z[:n],np.zeros(n+1)]))
        result=minimize(obj,z0,jac=jac,method="SLSQP",bounds=[(0,cfg.max_weight)]*n+[(0,1)]*(n+1),constraints=cons,options=dict(ftol=cfg.ftol,maxiter=cfg.maxiter))
        w=result.x[:n];success=bool(result.success);message=str(result.message);iterations=int(result.nit)
    full=np.zeros(len(m));full[ids]=w;equity=float(full.sum());cash=1-equity
    turnover=target_turnover(full,p);hhi=float(full@full)
    violation=max(float(np.maximum(-full,0).max(initial=0)),float(np.maximum(full-cfg.max_weight,0).max(initial=0)),cfg.min_exposure-equity,equity-cfg.max_exposure,-cash,0.)
    if cfg.max_turnover is not None:violation=max(violation,turnover-cfg.max_turnover)
    if cfg.max_stock_hhi is not None:violation=max(violation,hhi-cfg.max_stock_hhi)
    if not success or not np.isfinite(full).all() or violation>1e-7:raise ValueError("solver/constraint failure; no target emitted: "+message)
    normalized_hhi=hhi/equity**2 if equity>1e-10 else None
    active=np.flatnonzero((full<1e-7)|(abs(full-cfg.max_weight)<1e-7)).tolist()
    return full,dict(method=method,status="SUCCESS",solver_message=message,iterations=iterations,
        cash=cash,equity=equity,turnover=turnover,constraint_violation=violation,stock_hhi=hhi,
        normalized_stock_hhi=normalized_hhi,effective_holdings=1/normalized_hhi if normalized_hhi else 0.,
        variance=float(w@c@w),volatility=float(np.sqrt(max(w@c@w,0.))),expected_return=float(w@rawmu),
        uncertainty_charge=float(cfg.uncertainty_kappa*(u@w)) if method=="uncertainty_mvo" else 0.,
        ridge=ridge,min_eigenvalue=before,condition_number=float(np.linalg.cond(c)),active_bound_indices=active,
        budget_bound_active=abs(equity-cfg.max_exposure)<1e-7,anchor_equity=budget,
        units="daily decimal returns / daily squared returns",horizon_sessions=1,label=LABEL,provenance=provenance or {})
