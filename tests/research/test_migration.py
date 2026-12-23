import numpy as np
import pytest

from quantrisk.research.migration import ecl, impaired, path, simulate_states, validate_transition

P = np.array([[0.8, 0.19, 0.01], [0.06, 0.84, 0.1], [0, 0, 1]])


def test_migration():
    s = path(P, 0, 8)
    np.testing.assert_allclose(s[-1], np.linalg.matrix_power(P, 8)[0])
    assert np.all(np.diff(s[:, -1]) >= 0)
    np.testing.assert_allclose(s, simulate_states(P, 0, 8, 500000), atol=0.003)
    assert path(P, 2, 10)[-1, -1] == 1


@pytest.mark.parametrize(
    "m", [[[0.9, 0.1], [0.2, 0.8]], [[0.9, 0.2], [0, 1]], [[1.1, -0.1], [0, 1]], [1, 2]]
)
def test_bad_transition(m):
    with pytest.raises(ValueError):
        validate_transition(m)


def test_first_default_and_discount():
    p = [[0.8, 0.2], [0, 1]]
    args = ([p, np.eye(2)], [0.6, 0.4], 0, [100, 100], [0.5, 0.5], 0.05)
    assert ecl(*args)["weighted"] == pytest.approx(0.6 * 50 * (0.2 / 1.05 + 0.16 / 1.05**2))
    assert ecl(*args, stage=1)["weighted"] == pytest.approx(0.6 * 10 / 1.05)
    assert impaired(100, [55, 12.1], 0.1) == pytest.approx(40)
    with pytest.raises(ValueError):
        ecl([p], [0.5], 0, [100], [1], 0.01)
    with pytest.raises(ValueError):
        ecl([p], [1], 1, [100], [1], 0.01)
