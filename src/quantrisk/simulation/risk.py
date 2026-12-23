import numpy as np
from scipy.stats import binom


def tail(losses, alpha: float) -> tuple[float, float]:
    x = np.asarray(losses, dtype=float)
    if x.ndim != 1 or not x.size or not np.all(np.isfinite(x)) or not 0 < alpha < 1:
        raise ValueError("Invalid losses or alpha")
    v = float(np.quantile(x, alpha, method="inverted_cdf"))
    return v, float(v + np.maximum(x - v, 0).mean() / (1 - alpha))


def risk(losses, counts, n: int, threshold: float) -> dict:
    x = np.asarray(losses)
    if len(x) < 2 or len(x) != len(counts) or n <= 0:
        raise ValueError("Sample sizes")
    mean = float(x.mean())
    se = float(x.std(ddof=1) / np.sqrt(len(x)))
    r: dict = {
        "mean": mean,
        "ul": float(x.std()),
        "mean_se": se,
        "mean_ci": [mean - 1.96 * se, mean + 1.96 * se],
        "default_rate": float(np.mean(counts) / n),
        "default_rate_sd": float(np.std(counts) / n),
        "exceedance": float((x > threshold).mean()),
        "threshold": float(threshold),
    }
    for q, name in [(0.95, "95"), (0.99, "99"), (0.999, "999")]:
        r["var" + name], r["es" + name] = tail(x, q)
        l, h = binom.interval(0.95, len(x), q)
        r["var" + name + "_ci"] = [
            float(np.sort(x)[int(l) - 1]) if l > 0 else None,
            float(np.sort(x)[int(h)]) if h < len(x) else None,
        ]
    r["percentiles"] = {
        str(k): float(np.percentile(x, k, method="inverted_cdf")) for k in (1, 5, 25, 50, 75, 90)
    }
    r["convergence"] = [
        {
            "scenarios": int(i),
            "mean": float(x[:i].mean()),
            "var99": tail(x[:i], 0.99)[0],
            "es99": tail(x[:i], 0.99)[1],
        }
        for i in np.unique(np.geomspace(min(100, len(x)), len(x), 12).astype(int))
    ]
    return r
