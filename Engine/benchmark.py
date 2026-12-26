import time

import numpy as np

from cache import clear_snapshot, get_snapshot
from risk import SAMPLE_PORTFOLIO, portfolio_positions, simulate_fast, simulate_loop

PATHS = 100_000
REPEATS = 5


def best_time(func, *args):
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        result = func(*args)
        times.append(time.perf_counter() - start)
    return min(times), result


if __name__ == "__main__":
    clear_snapshot()
    start = time.perf_counter()
    snapshot, hit = get_snapshot()
    cold = time.perf_counter() - start

    start = time.perf_counter()
    snapshot, hit = get_snapshot()
    warm = time.perf_counter() - start

    stocks, bonds, value = portfolio_positions(SAMPLE_PORTFOLIO, snapshot)
    args = (snapshot["chol"], stocks, bonds, snapshot["n_stock_factors"], PATHS)

    loop_time, loop_pnl = best_time(simulate_loop, *args)
    fast_time, fast_pnl = best_time(simulate_fast, *args)

    print(f"Paths per run:              {PATHS:,}")
    print(f"Same answers (loop vs fast): {np.allclose(loop_pnl, fast_pnl)}")
    print()
    print(f"Simulation, loop version:   {loop_time:.3f} s")
    print(f"Simulation, fast version:   {fast_time:.3f} s")
    print(f"Simulation speedup:         {loop_time / fast_time:.0f}x")
    print()
    print(f"Market data, from database: {cold:.3f} s")
    print(f"Market data, from Redis:    {warm:.3f} s  (cache hit: {hit})")
    print(f"Caching speedup:            {cold / warm:.0f}x")