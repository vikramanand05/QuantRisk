import numpy as np
from scipy.special import logit
from sklearn import metrics as m
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression


def psi(a, b) -> float:
    edges = np.r_[-np.inf, np.unique(np.quantile(a, np.arange(0.1, 1, 0.1))), np.inf]

    def freq(x):
        c = np.histogram(x, edges)[0] + 0.5
        return c / c.sum()

    p, q = freq(a), freq(b)
    return float((np.log(p / q) * (p - q)).sum())


class Calibrator:
    def __init__(self, method):
        self.method = method

    def fit(self, p, y):
        if self.method == "platt":
            self.model = LogisticRegression(C=1e5).fit(
                logit(np.clip(p, 1e-7, 1 - 1e-7))[:, None], y
            )
        elif self.method == "isotonic":
            self.model = IsotonicRegression(out_of_bounds="clip").fit(p, y)
        else:
            raise ValueError("Unknown calibration")
        return self

    def predict(self, p):
        if self.method == "isotonic":
            return np.clip(self.model.predict(p), 1e-6, 1 - 1e-6)
        return np.clip(
            self.model.predict_proba(logit(np.clip(p, 1e-7, 1 - 1e-7))[:, None])[:, 1],
            1e-6,
            1 - 1e-6,
        )


def assess(y, p: np.ndarray, reps: int = 300) -> dict:
    y = np.asarray(y)
    hard = p >= 0.5
    f, t, _ = m.roc_curve(y, p)
    precision, recall, _ = m.precision_recall_curve(y, p)
    obs, pred = calibration_curve(y, p, n_bins=10, strategy="quantile")
    auc = m.roc_auc_score(y, p)
    rng = np.random.default_rng(277)
    strata = [np.flatnonzero(y == k) for k in [0, 1]]
    scores = []
    for _ in range(reps):
        i = np.concatenate([rng.choice(s, len(s)) for s in strata])
        scores.append([m.roc_auc_score(y[i], p[i]), np.mean((y[i] - p[i]) ** 2)])

    def curve(x, y):
        j = np.linspace(0, len(x) - 1, min(180, len(x)), dtype=int)
        return [x[j].tolist(), y[j].tolist()]

    return {
        "auc": float(auc),
        "gini": float(2 * auc - 1),
        "pr_auc": float(m.auc(recall, precision)),
        "average_precision": float(m.average_precision_score(y, p)),
        "ks": float(max(t - f)),
        "brier": float(m.brier_score_loss(y, p)),
        "log_loss": float(m.log_loss(y, p)),
        "precision": float(m.precision_score(y, hard, zero_division=0)),
        "recall": float(m.recall_score(y, hard)),
        "f1": float(m.f1_score(y, hard)),
        "confusion": m.confusion_matrix(y, hard).tolist(),
        "auc_ci": np.quantile(scores, [0.025, 0.975], axis=0)[:, 0].tolist(),
        "brier_ci": np.quantile(scores, [0.025, 0.975], axis=0)[:, 1].tolist(),
        "roc": curve(f, t),
        "pr": curve(recall, precision),
        "calibration": curve(pred, obs),
        "observed": float(y.mean()),
        "predicted": float(p.mean()),
    }
