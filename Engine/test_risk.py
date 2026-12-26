import numpy as np

from risk import interp_weights, risk_stats, simulate_fast, simulate_loop


def small_setup():
    rng = np.random.default_rng(1)
    a = rng.normal(size=(6, 6)) * 0.01
    chol = np.linalg.cholesky(a @ a.T + np.eye(6) * 1e-4)
    stocks = [(0, 5000.0), (1, 3000.0)]
    bonds = [(7.5, 10000.0, 6.5, 50.0), (25.0, 5000.0, 14.0, 250.0)]
    return chol, stocks, bonds, 2


def test_fast_matches_loop():
    chol, stocks, bonds, n_stock = small_setup()
    slow = simulate_loop(chol, stocks, bonds, n_stock, 2000)
    fast = simulate_fast(chol, stocks, bonds, n_stock, 2000)
    assert np.allclose(slow, fast)


def test_interp_weights_add_to_one():
    assert np.isclose(interp_weights(7.5).sum(), 1.0)


def test_var_99_is_bigger_than_var_95():
    chol, stocks, bonds, n_stock = small_setup()
    pnl = simulate_fast(chol, stocks, bonds, n_stock, 50_000)
    var_95, var_99, es_95 = risk_stats(pnl)
    assert 0 < var_95 < var_99
    assert es_95 > var_95