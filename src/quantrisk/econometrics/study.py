"""One-step pseudo-out-of-sample forecasts at a complete-quarter information set."""

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from arch.unitroot import PhillipsPerron
from statsmodels.stats.diagnostic import acorr_ljungbox, het_breuschpagan
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.api import VAR, AutoReg
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.tsa.stattools import acf, adfuller, grangercausalitytests, kpss, pacf
from threadpoolctl import threadpool_limits

from quantrisk.data.prepare import load


def design(d: pd.DataFrame) -> pd.DataFrame:
    return pd.concat(
        [d.y, d.shift(1).add_suffix("_lag"), d.u.diff().shift(1).rename("du")], axis=1
    ).dropna()


def fit_ols(d, cols):
    z = design(d)
    return sm.OLS(z.y, sm.add_constant(z[cols])).fit()


def one_step(d: pd.DataFrame) -> dict[str, tuple[float, float, float]]:
    y = d.y
    result: dict[str, tuple[float, float, float]] = {}

    def add(name, point, errors):
        scale = float(np.std(errors, ddof=1))
        result[name] = (float(point), float(point - 1.96 * scale), float(point + 1.96 * scale))

    def interval(name, forecast):
        low, high = np.asarray(forecast.conf_int()).flatten()
        result[name] = (
            float(np.asarray(forecast.predicted_mean).item()),
            float(low),
            float(high),
        )

    add("Persistence", y.iloc[-1], y.diff().dropna())
    add("Mean", y.mean(), y)
    add("MA4", y.tail(4).mean(), (y - y.rolling(4).mean().shift()).dropna())
    last = {
        "y_lag": y.iloc[-1],
        "u_lag": d.u.iloc[-1],
        "r_lag": d.r.iloc[-1],
        "du": d.u.diff().iloc[-1],
    }
    for name, cols in [("OLS", ["u_lag"]), ("Multiple", list(last))]:
        fit = fit_ols(d, cols)
        pred = fit.get_prediction([[1, *[last[k] for k in cols]]])
        low, high = pred.conf_int(obs=True).flatten()
        result[name] = (float(pred.predicted_mean.item()), float(low), float(high))
    ar = AutoReg(y, lags=2).fit()
    interval("AR2", ar.get_prediction(start=len(y), end=len(y)))
    for name in ["ARIMA", "ARIMAX"]:
        # Regress first differences on lagged first differences via integrated errors.
        ex = d[["u", "r"]].to_numpy() if name == "ARIMAX" else None
        model = SARIMAX(
            y.to_numpy()[1:],
            exog=None if ex is None else ex[:-1],
            order=(1, 1, 0),
            concentrate_scale=True,
        )
        fit = model.fit(disp=False, maxiter=150)
        if not fit.mle_retvals["converged"]:
            fit = model.fit(method="powell", disp=False, maxiter=300)
            if not fit.mle_retvals["converged"]:
                raise ArithmeticError("ARIMA failed")
        interval(name, fit.get_forecast(1, exog=None if ex is None else ex[-1:]))
    v = VAR(d.diff().dropna()).fit(1)
    points = v.forecast_interval(d.diff().values[-1:], 1)
    point, lower, upper = (float(y.iloc[-1] + q[0, 0]) for q in points)
    result["VAR"] = (point, lower, upper)
    return result


def origins(d, start="2008Q1", end="2025Q4", window=None):
    if window is not None and window < 24:
        raise ValueError("Insufficient rolling history")
    for q in pd.period_range(start, end, freq="Q"):
        i = d.index.get_loc(q)
        if i < 24:
            raise ValueError("Insufficient history")
        yield q, d.iloc[0 if window is None else max(0, i - window) : i]


def walk(d, window=None, start="2008Q1", end="2025Q4"):
    rows = []
    with threadpool_limits(limits=1):
        for q, history in origins(d, start, end, window):
            for m, (p, lo, hi) in one_step(history).items():
                rows.append(
                    {
                        "quarter": str(q),
                        "model": m,
                        "actual": d.y[q],
                        "prediction": p,
                        "low": lo,
                        "high": hi,
                    }
                )
    return pd.DataFrame(rows)


def evaluate(f: pd.DataFrame) -> dict:
    rows = {}
    for n, a in f.groupby("model"):
        e = a.prediction - a.actual
        rows[n] = {
            "n": len(a),
            "mae": e.abs().mean(),
            "mae_bp": e.abs().mean() * 100,
            "rmse": np.sqrt((e**2).mean()),
            "bias_bp": e.mean() * 100,
            "coverage": a.actual.between(a.low, a.high).mean(),
        }
    for row in rows.values():
        row["mae_ratio"] = row["mae"] / rows["Persistence"]["mae"]
    return rows


def diagnostics(d: pd.DataFrame) -> dict:
    fit = fit_ols(d, ["y_lag", "u_lag", "r_lag", "du"])
    x = fit.model.exog
    residual = fit.resid
    stats = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", InterpolationWarning)
        for k in d:
            for diff, a in enumerate([d[k], d[k].diff().dropna()]):
                stats[f"{k} diff={diff}"] = {
                    "adf": adfuller(a)[1],
                    "kpss": kpss(a)[1],
                    "pp": PhillipsPerron(a).pvalue,
                }
        warnings.filterwarnings("ignore", category=FutureWarning)
        granger = {
            k: {
                str(lag): out[0]["ssr_ftest"][1]
                for lag, out in grangercausalitytests(
                    d[["y", k]].diff().dropna(), maxlag=4, verbose=False
                ).items()
            }
            for k in ["u", "r"]
        }
    return {
        "stationarity": stats,
        "granger": granger,
        "acf": acf(d.y, nlags=8).tolist(),
        "pacf": pacf(d.y, nlags=8).tolist(),
        "ljung_box_p": float(acorr_ljungbox(residual, lags=[4]).iloc[-1, 1]),
        "bp_p": float(het_breuschpagan(residual, x)[1]),
        "vif": {
            n: float(variance_inflation_factor(x, i))
            for i, n in enumerate(fit.model.exog_names)
            if i
        },
        "residuals": residual.tolist(),
        "lead_lag": {
            k: [d.y.diff().corr(d[k].diff().shift(i)) for i in range(5)] for k in ["u", "r"]
        },
    }


def research(out: Path = Path("artifacts")) -> dict:
    d = load("us").loc[:"2025Q4"]
    out.mkdir(parents=True, exist_ok=True)
    result = {"diagnostics": diagnostics(d), "next": one_step(d)}
    for k, w in [("expanding", None), ("rolling", 40)]:
        f = walk(d, w)
        f.to_csv(out / (k + ".csv"), index=False)
        result[k] = evaluate(f)
    (out / "forecast.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == "__main__":
    r = research()
    for k in ["expanding", "rolling"]:
        print(pd.DataFrame(r[k]).T)
