import math
import time

import numpy as np

from data import price_bonds
from market import load_market

KEY_TENORS = [2.0, 5.0, 10.0, 30.0]

SAMPLE_PORTFOLIO = {
    "AAPL": 50, "MSFT": 30, "NVDA": 60, "JPM": 40, "MU": 10,
    "XOM": 50, "KO": 100, "LLY": 5, "CRWV": 50, "NBIS": 50,
    "UST 4.125% 2029": 100,
    "UST 4.500% 2036": 100,
    "UST 4.625% 2056": 50,
}


def build_factors(stock_prices, yields, window=252):
    stock_returns = np.log(stock_prices).diff()
    rate_changes = yields[KEY_TENORS].diff()
    rate_changes.columns = [f"rate_{int(t)}y" for t in KEY_TENORS]
    factors = stock_returns.join(rate_changes, how="inner").dropna().iloc[-window:]
    return factors


def portfolio_positions(portfolio, stock_prices, bond_table, factor_names):
    latest_stock = stock_prices.ffill().iloc[-1]
    bonds = bond_table.set_index("name")
    stocks, bond_list = [], []
    for name, quantity in portfolio.items():
        if name in bonds.index:
            b = bonds.loc[name]
            value = quantity * b["price"]
            bond_list.append((b["years_left"], value, b["duration"], b["convexity"]))
        else:
            value = quantity * latest_stock[name]
            stocks.append((factor_names.index(name), value))
    total = sum(v for _, v in stocks) + sum(b[1] for b in bond_list)
    return stocks, bond_list, total


def simulate_loop(chol, stocks, bonds, n_stock_factors, paths, seed=42):
    rng = np.random.default_rng(seed)
    n_factors = chol.shape[0]
    pnl = np.empty(paths)
    for p in range(paths):
        shock = chol @ rng.standard_normal(n_factors)
        total = 0.0
        for index, value in stocks:
            total += value * (math.exp(shock[index]) - 1)
        rate_shocks = shock[n_stock_factors:]
        for years, value, dur, conv in bonds:
            dy = np.interp(years, KEY_TENORS, rate_shocks)
            total += value * (-dur * dy + 0.5 * conv * dy * dy)
        pnl[p] = total
    return pnl


def risk_stats(pnl):
    var_95 = -np.percentile(pnl, 5)
    var_99 = -np.percentile(pnl, 1)
    es_95 = -pnl[pnl <= -var_95].mean()
    return var_95, var_99, es_95


if __name__ == "__main__":
    stock_prices, yields, bond_list = load_market()
    latest = yields.index[-1]
    bond_table = price_bonds(bond_list, yields, latest)

    factors = build_factors(stock_prices, yields)
    factor_names = list(factors.columns)
    chol = np.linalg.cholesky(np.cov(factors.values.T))
    n_stock_factors = len(stock_prices.columns)

    stocks, bonds, value = portfolio_positions(SAMPLE_PORTFOLIO, stock_prices, bond_table, factor_names)

    paths = 100_000
    start = time.perf_counter()
    pnl = simulate_loop(chol, stocks, bonds, n_stock_factors, paths)
    seconds = time.perf_counter() - start

    var_95, var_99, es_95 = risk_stats(pnl)
    print(f"Portfolio value:        ${value:,.0f}")
    print(f"Days of history used:   {len(factors)}")
    print(f"Simulated paths:        {paths:,}")
    print(f"1-day 95% VaR:          ${var_95:,.0f}  ({var_95 / value:.2%})")
    print(f"1-day 99% VaR:          ${var_99:,.0f}  ({var_99 / value:.2%})")
    print(f"1-day 95% Exp. Shortfall: ${es_95:,.0f}  ({es_95 / value:.2%})")
    print(f"Run time (loop version): {seconds:.2f} s")