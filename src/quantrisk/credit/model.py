"""Next-month default only. Train, tune, calibrate, select, then test."""

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from scipy.optimize import check_grad, minimize
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from xgboost import DMatrix, XGBClassifier

from quantrisk.data.prepare import BILL, PAID, PAY, load
from quantrisk.validation.metrics import Calibrator, assess, psi


def features(d: pd.DataFrame) -> pd.DataFrame:
    limit = d.LIMIT_BAL
    if (limit <= 0).any():
        raise ValueError("Positive credit limit required")
    return pd.DataFrame(
        {
            "log_limit": np.log(limit),
            "util": d.BILL_AMT1 / limit,
            "avg_util": d[BILL].mean(axis=1) / limit,
            "payment_ratio": (d.PAY_AMT1 / d.BILL_AMT2.clip(lower=100)).clip(0, 5),
            "pay_trend": (d.PAY_AMT1 - d.PAY_AMT6) / limit,
            "avg_paid": d[PAID].mean(axis=1) / limit,
            "late_count": (d[PAY] > 0).sum(axis=1),
            "last_status": d.PAY_0,
            "max_status": d[PAY].max(axis=1),
            "deterioration": d.PAY_0 - d.PAY_2,
            "balance_change": (d.BILL_AMT1 - d.BILL_AMT2) / limit,
            "serious": (d.PAY_0 >= 2).astype(float),
        }
    )


def objective(b: np.ndarray, x: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    z = x @ b
    return np.logaddexp(0, (1 - 2 * y) * z).sum(), x.T @ (expit(z) - y)


def numpy_mle(x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    b = np.zeros(x.shape[1])
    for _ in range(80):
        p = expit(x @ b)
        h = (x.T * (p * (1 - p))) @ x
        step = np.linalg.solve(h, objective(b, x, y)[1])
        if np.linalg.norm(step) < 1e-8:
            return b, h
        scale = 1.0
        while objective(b - step * scale, x, y)[0] > objective(b, x, y)[0] + 1e-10:
            scale *= 0.5
            if scale < 1e-9:
                raise ArithmeticError("Newton stalled")
        b -= scale * step
    raise ArithmeticError("No Newton convergence")


def mle(frame: pd.DataFrame, y: np.ndarray) -> dict:
    x = np.column_stack([np.ones(len(y)), StandardScaler().fit_transform(frame)])
    b0 = np.zeros(x.shape[1])
    err = check_grad(
        lambda b: objective(b, x, y)[0] / len(y), lambda b: objective(b, x, y)[1] / len(y), b0
    )
    out = minimize(
        objective,
        b0,
        args=(x, y),
        jac=True,
        method="L-BFGS-B",
        options={"ftol": 1e-14, "gtol": 1e-7, "maxiter": 500},
    )
    if not out.success:
        raise ArithmeticError(out.message)
    b, h = numpy_mle(x, y)
    se = np.sqrt(np.diag(np.linalg.inv(h)))
    return {
        "gradient_error": err,
        "numpy_max_gap": float(max(abs(out.x - b))),
        "coefficients": pd.DataFrame(
            {
                "beta": b,
                "odds": np.exp(b),
                "low": np.exp(b - 1.96 * se),
                "high": np.exp(b + 1.96 * se),
            },
            index=["Intercept", *frame.columns],
        ).to_dict("index"),
    }


def split(y):
    def cut(idx, size):
        return train_test_split(idx, test_size=size, random_state=83, stratify=y[idx])

    train, test = cut(np.arange(len(y)), 0.2)
    train, select = cut(train, 0.125)
    train, cal = cut(train, 1 / 7)
    train, tune = cut(train, 1 / 6)
    return train, tune, cal, select, test


def score(model, x):
    return model.predict_proba(x)[:, 1].astype(float)


def explain(tree, x):
    return tree.get_booster().predict(DMatrix(x), pred_contribs=True)


def predict(bundle: dict, raw: pd.DataFrame) -> dict[str, list[float]]:
    x = features(raw)
    return {k: c.predict(score(m, x)).tolist() for k, (m, c) in bundle.items()}


def train(output: Path = Path("artifacts")) -> dict:
    with threadpool_limits(limits=2):
        return _train(output)


def _train(output: Path) -> dict:
    d = load("uci")
    x, y = features(d), d.default.to_numpy(dtype=float)
    tr, tu, ca, sel, te = split(y)
    a, b = x.iloc[tr], y[tr]
    logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)).fit(a, b)
    grid = []
    for depth in [3, 5]:
        for w in [1, float((1 - b.mean()) / b.mean())]:
            params: dict[str, Any] = {
                "max_depth": depth,
                "learning_rate": 0.06,
                "n_estimators": 320,
                "random_state": 39,
                "n_jobs": 2,
                "scale_pos_weight": w,
                "subsample": 0.9,
                "eval_metric": "auc",
            }
            trial = XGBClassifier(**params, early_stopping_rounds=20).fit(
                a, b, eval_set=[(x.iloc[tu], y[tu])], verbose=False
            )
            params["n_estimators"] = trial.best_iteration + 1
            grid.append((float(trial.best_score), params))
    tree = XGBClassifier(**max(grid, key=lambda r: r[0])[1]).fit(a, b)
    result: dict[str, Any] = {
        "mle": mle(a, b),
        "grid": grid,
        "split_sizes": list(map(len, [tr, tu, ca, sel, te])),
        "models": {},
    }
    bundle = {}
    for name, m in [("Logistic", logit), ("XGBoost", tree)]:
        calibrators = {
            method: Calibrator(method).fit(score(m, x.iloc[ca]), y[ca])
            for method in ["platt", "isotonic"]
        }
        validation = {
            k: float(brier_score_loss(y[sel], c.predict(score(m, x.iloc[sel]))))
            for k, c in calibrators.items()
        }
        best = min(validation, key=lambda method: validation[method])
        bundle[name] = (m, calibrators[best])
        cv = cross_val_score(
            m, a, b, cv=StratifiedKFold(5, shuffle=True, random_state=21), scoring="roc_auc"
        )
        result["models"][name] = {
            "method": best,
            "selection_brier": validation[best],
            "candidates": validation,
            "cv_auc": cv.tolist(),
            "train_auc": float(roc_auc_score(b, score(m, a))),
        }
    result["champion"] = min(bundle, key=lambda n: result["models"][n]["selection_brier"])
    test = x.iloc[te]
    for name, (m, c) in bundle.items():
        raw = score(m, test)
        prob = c.predict(raw)
        effects = {}
        for k in test:
            perturbed = test.copy()
            perturbed[k] = (test[k] + 0.25 * a[k].std()).clip(a[k].min(), a[k].max())
            effects[k] = float(np.mean(c.predict(score(m, perturbed)) - prob))
        result["models"][name].update(
            assess(y[te], prob),
            uncalibrated_brier=float(brier_score_loss(y[te], raw)),
            score_psi=psi(c.predict(score(m, a)), prob),
            effects=effects,
        )
    result["feature_psi"] = {k: psi(a[k], test[k]) for k in test}
    result["shap"] = dict(
        zip(x.columns, np.abs(explain(tree, test)[:, :-1]).mean(axis=0).astype(float).tolist())
    )
    output.mkdir(parents=True, exist_ok=True)
    joblib.dump(bundle, output / "credit.joblib")
    (output / "credit.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == "__main__":
    report = train()
    print(report["champion"], report["mle"]["numpy_max_gap"])
    for n, v in report["models"].items():
        print(
            n,
            {
                k: v[k]
                for k in ("auc", "auc_ci", "pr_auc", "brier", "ks", "method", "selection_brier")
            },
        )
