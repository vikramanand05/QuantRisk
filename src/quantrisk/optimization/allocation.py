import numpy as np
from scipy.optimize import minimize


def allocate(rates, cap: float = 0.6, penalty: float = 0.03) -> np.ndarray:
    r = np.asarray(rates, float)
    if r.ndim != 1 or not np.isfinite(r).all() or cap * len(r) < 1 or penalty <= 0:
        raise ValueError("Invalid allocation")
    x0 = np.ones(len(r)) / len(r)
    sol = minimize(
        lambda w: w @ r + penalty * (w @ w),
        x0,
        jac=lambda w: r + 2 * penalty * w,
        method="SLSQP",
        bounds=[(0, cap)] * len(r),
        constraints={"type": "eq", "fun": lambda w: w.sum() - 1, "jac": lambda w: np.ones_like(w)},
        tol=1e-10,
    )
    if not sol.success:
        raise ArithmeticError(sol.message)
    return sol.x
