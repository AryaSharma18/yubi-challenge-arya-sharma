"""Price elasticity of demand via log-log OLS: ln Q = a + e ln P  ->  e = d lnQ / d lnP.

Interpretation used here: demand for a bond issue (quantity bid) as a function of offered
price. Returns elasticity with a 95% confidence interval.
"""
import numpy as np

def elasticity(prices, quantities):
    p, qty = np.log(np.asarray(prices, float)), np.log(np.asarray(quantities, float))
    if len(p) < 3 or np.ptp(p) == 0:
        raise ValueError("need >=3 observations with varying price")
    X = np.column_stack([np.ones_like(p), p])
    beta, res, *_ = np.linalg.lstsq(X, qty, rcond=None)
    resid = qty - X @ beta
    dof = len(p) - 2
    s2 = resid @ resid / dof
    se = np.sqrt(s2 * np.linalg.inv(X.T @ X)[1, 1])
    return {"elasticity": float(beta[1]), "se": float(se),
            "ci95": (float(beta[1] - 1.96 * se), float(beta[1] + 1.96 * se))}
