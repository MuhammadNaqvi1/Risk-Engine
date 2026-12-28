import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

API = "http://127.0.0.1:8080"
USERS = 20
ROUNDS = 50


def timed(session, method, path):
    start = time.perf_counter()
    response = session.request(method, API + path, timeout=10)
    milliseconds = (time.perf_counter() - start) * 1000
    return milliseconds, response


def one_user(portfolio_id, rounds):
    results = []
    with requests.Session() as session:
        ms, response = timed(session, "POST", f"/portfolios/{portfolio_id}/risk-runs")
        results.append(("Start a risk run", ms, response.ok))
        run_id = response.json()["run_id"]
        for _ in range(rounds):
            for name, path in [
                ("Get a risk result", f"/risk-runs/{run_id}"),
                ("List securities", "/securities"),
                ("Get yield curve", "/yield-curve"),
            ]:
                ms, response = timed(session, "GET", path)
                results.append((name, ms, response.ok))
    return results


def run_test(portfolio_id, rounds):
    with ThreadPoolExecutor(USERS) as pool:
        jobs = [pool.submit(one_user, portfolio_id, rounds) for _ in range(USERS)]
        return [row for job in jobs for row in job.result()]


if __name__ == "__main__":
    portfolio = {
        "name": "Speed test",
        "positions": [
            {"ticker": "AAPL", "quantity": 50},
            {"ticker": "UST 4.500% 2036", "quantity": 100},
        ],
    }
    response = requests.post(API + "/portfolios", json=portfolio, timeout=10)
    response.raise_for_status()
    portfolio_id = response.json()["id"]

    run_test(portfolio_id, 10)
    start = time.perf_counter()
    results = run_test(portfolio_id, ROUNDS)
    seconds = time.perf_counter() - start

    print(f"{USERS} users at once, {len(results):,} requests, {len(results) / seconds:,.0f} per second")
    print(f"Errors: {sum(not ok for _, _, ok in results)}")
    print()
    print(f"{'Request':<20}{'typical':>10}{'p95':>10}")
    for name in dict.fromkeys(row[0] for row in results):
        times = [ms for n, ms, _ in results if n == name]
        print(f"{name:<20}{np.percentile(times, 50):>7.1f} ms{np.percentile(times, 95):>7.1f} ms")
    everything = [ms for _, ms, _ in results]
    print(f"{'All requests':<20}{np.percentile(everything, 50):>7.1f} ms{np.percentile(everything, 95):>7.1f} ms")
