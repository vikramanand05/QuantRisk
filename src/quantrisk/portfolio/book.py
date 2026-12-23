from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy.special import expit, logit


def check_range(x, lo=0.0, hi=1.0):
    a = np.asarray(x)
    if not np.isfinite(a).all() or (a < lo).any() or (a > hi).any():
        raise ValueError(f"Expected finite inputs in [{lo},{hi}]")


def exposure(drawn, limit, ccf):
    check_range(ccf)
    check_range(drawn, 0, np.inf)
    check_range(limit, 0, np.inf)
    return drawn + ccf * np.maximum(limit - drawn, 0)


def expected_loss(pd_, lgd, ead):
    check_range(pd_)
    check_range(lgd)
    check_range(ead, 0, np.inf)
    return pd_ * lgd * ead


def hhi(weights) -> float:
    a = np.asarray(weights, dtype=float)
    check_range(a, 0, np.inf)
    if a.sum() == 0:
        raise ValueError("Zero total")
    return float(np.sum((a / a.sum()) ** 2))


@dataclass(frozen=True)
class Assumptions:
    n: int = 10000
    seed: int = 42
    weights: tuple = (0.55, 0.32, 0.13)
    annual_pd: tuple = (0.008, 0.032, 0.105)
    lgd: tuple = (0.38, 0.5, 0.64)
    limits: tuple = (12500.0, 8000.0, 4500.0)
    utilization: tuple = (0.28, 0.5, 0.76)
    rho: tuple = (0.1, 0.15, 0.22)
    ccf: float = 0.5
    grade_mix: tuple = (0.25, 0.5, 0.25)
    lgd_precision: float = 25
    utilization_precision: float = 6
    limit_sigma: float = 0.65
    pd_sigma: float = 0.48
    sector_weights: tuple = (0.4, 0.3, 0.2, 0.1)


def validate(p: pd.DataFrame) -> None:
    if p.empty or p.id.isna().any() or p.id.duplicated().any():
        raise ValueError("Borrower ids")
    for k in ["pd", "lgd", "rho", "ccf"]:
        check_range(p[k])
    for k in ["ead", "limit", "balance"]:
        check_range(p[k], 0, np.inf)
    if not np.allclose(p.ead, exposure(p.balance, p.limit, p.ccf)):
        raise ValueError("Inconsistent EAD")
    if not np.allclose(p.el, expected_loss(p.pd, p.lgd, p.ead)):
        raise ValueError("Inconsistent EL")


def generate(c: Assumptions = Assumptions()) -> pd.DataFrame:
    if c.n <= 0 or c.lgd_precision < 0 or c.utilization_precision <= 0:
        raise ValueError("Bad distribution settings")
    g = np.random.default_rng(c.seed)
    s = g.choice(3, c.n, p=c.weights)
    grade = g.choice(3, c.n, p=c.grade_mix)

    def by(v):
        if len(v) != 3:
            raise ValueError("Three segments required")
        return np.array(v, dtype=float)[s]

    def beta(m, k):
        check_range(m)
        j = (m > 0) & (m < 1)
        if k > 0:
            m[j] = g.beta(m[j] * k, (1 - m[j]) * k)
        return m

    limit = g.lognormal(np.log(by(c.limits)), c.limit_sigma)
    drawn = limit * beta(by(c.utilization), c.utilization_precision)
    prob = expit(logit(by(c.annual_pd)) + g.normal(0, c.pd_sigma, c.n) + 0.22 * (grade - 1))
    book = pd.DataFrame(
        {
            "id": np.arange(1, c.n + 1),
            "segment": np.array(["Prime", "Core", "Higher risk"])[s],
            "sector": g.choice(["Services", "Industry", "Trade", "Other"], c.n, p=c.sector_weights),
            "grade": np.array(list("ABCDEFGHI"))[3 * s + grade],
            "pd": prob,
            "lgd": beta(by(c.lgd), c.lgd_precision),
            "limit": limit,
            "balance": drawn,
            "ccf": c.ccf,
            "rho": by(c.rho),
        }
    )
    book["ead"] = exposure(drawn, limit, c.ccf)
    book["el"] = expected_loss(book.pd, book.lgd, book.ead)
    validate(book)
    book.attrs["synthetic"] = asdict(c)
    return book


def summary(p: pd.DataFrame) -> dict[str, object]:
    out: dict[str, object] = {
        "borrowers": len(p),
        "exposure": float(p.ead.sum()),
        "el": float(p.el.sum()),
        "weighted_pd": float(np.average(p.pd, weights=p.ead)),
        "borrower_hhi": hhi(p.ead),
    }
    for k in ["segment", "sector", "grade"]:
        a = p.groupby(k)[["ead", "el"]].sum()
        out[k] = a.to_dict("index")
        out[k + "_hhi"] = hhi(a.ead)
    out["sensitivity_10pct"] = {
        k: float(
            expected_loss(p.pd, p.lgd, p.ead * 1.1).sum()
            if k == "ead"
            else (p.el / p[k].replace(0, np.inf) * (p[k] * 1.1).clip(upper=1)).sum()
        )
        for k in ["pd", "lgd", "ead"]
    }
    return out


if __name__ == "__main__":
    import json

    p = generate()
    p.to_parquet("data/synthetic/annual.parquet")
    print(summary(p)["el"])
    with open("configs/portfolio.json", "w") as f:
        json.dump(p.attrs["synthetic"], f, indent=2)
