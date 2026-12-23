"""Annual migration and scenario-weighted discounted loss on first default."""

import numpy as np

from quantrisk.portfolio.book import check_range


def validate_transition(matrix):
    p = np.asarray(matrix, float)
    check_range(p)
    if p.ndim != 2 or p.shape[0] != p.shape[1] or len(p) < 2:
        raise ValueError("Square transition matrix required")
    if not np.allclose(p.sum(axis=1), 1, rtol=0, atol=1e-12) or not np.array_equal(
        p[-1], np.eye(len(p))[-1]
    ):
        raise ValueError("Rows must sum to one and default must absorb")
    return p


def path(matrix, grade, years):
    p = validate_transition(matrix)
    if years < 1 or not 0 <= grade < len(p):
        raise ValueError("Bad grade or horizon")
    state = np.eye(len(p))[grade]
    states = [state]
    for _ in range(years):
        state = state @ p
        states.append(state)
    return np.array(states)


def simulate_states(matrix, grade, years, n=100000, seed=41):
    """Exact cross-sectional counts via independent multinomial transitions."""
    p = validate_transition(matrix)
    if n < 1 or years < 1 or not 0 <= grade < len(p):
        raise ValueError("Invalid chain setup")
    rng = np.random.default_rng(seed)
    counts = np.eye(len(p), dtype=int)[grade] * n
    states = [counts]
    for _ in range(years):
        counts = sum(
            (rng.multinomial(int(c), row) for c, row in zip(counts, p)), start=np.zeros_like(counts)
        )
        states.append(counts)
    return np.array(states) / n


def ecl(matrices, weights, grade, ead, lgd, eir, stage=2):
    """Performing exposures. Annual end-period losses with LGD at default."""
    ead, lgd, w = [np.asarray(x, float) for x in (ead, lgd, weights)]
    check_range(ead, 0, np.inf)
    check_range(lgd)
    check_range(w)
    if (
        ead.ndim != 1
        or len(ead) == 0
        or ead.shape != lgd.shape
        or w.shape != (len(matrices),)
        or not np.isclose(w.sum(), 1, rtol=0, atol=1e-12)
        or stage not in (1, 2)
        or not np.isfinite(eir)
        or eir <= -1
    ):
        raise ValueError("Invalid ECL inputs")
    horizon = 1 if stage == 1 else len(ead)
    years = np.arange(1, horizon + 1)
    pv = ead[:horizon] * lgd[:horizon] / (1 + eir) ** years
    losses = []
    for matrix in matrices:
        p = validate_transition(matrix)
        if p.shape != np.shape(matrices[0]) or not 0 <= grade < len(p) - 1:
            raise ValueError("Consistent performing grades required")
        masses = np.diff(path(p, grade, horizon)[:, -1])
        losses.append(masses @ pv)
    return {"scenarios": np.array(losses).tolist(), "weighted": float(w @ losses)}


def impaired(carrying, recoveries, eir):
    """Separate simplified stage 3 example, annual expected net cash receipts."""
    r = np.asarray(recoveries, float)
    check_range(r, 0, np.inf)
    if (
        r.ndim != 1
        or not len(r)
        or not np.isfinite(carrying)
        or carrying < 0
        or not np.isfinite(eir)
        or eir <= -1
    ):
        raise ValueError("Invalid impaired cash flows")
    return max(0.0, float(carrying - r @ (1 + eir) ** (-np.arange(1.0, len(r) + 1))))
