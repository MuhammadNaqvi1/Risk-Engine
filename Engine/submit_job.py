import json
import time

import psycopg

from cache import client
from market import DATABASE
from risk import SAMPLE_PORTFOLIO
from worker import QUEUE


def create_sample_portfolio(conn):
    portfolio_id = conn.execute(
        "INSERT INTO portfolios (name) VALUES ('Sample portfolio') RETURNING id"
    ).fetchone()[0]
    for ticker, quantity in SAMPLE_PORTFOLIO.items():
        conn.execute(
            """
            INSERT INTO positions (portfolio_id, security_id, quantity)
            SELECT %s, id, %s FROM securities WHERE ticker = %s
            """,
            (portfolio_id, quantity, ticker),
        )
    return portfolio_id


def submit(conn, portfolio_id, paths=100_000):
    run_id = conn.execute(
        "INSERT INTO risk_runs (portfolio_id, paths) VALUES (%s, %s) RETURNING id",
        (portfolio_id, paths),
    ).fetchone()[0]
    client.lpush(QUEUE, json.dumps({"run_id": run_id}))
    return run_id


def wait_for_result(conn, run_id, seconds=30):
    for _ in range(seconds * 10):
        status = conn.execute("SELECT status FROM risk_runs WHERE id = %s", (run_id,)).fetchone()[0]
        if status in ("done", "failed"):
            return status
        time.sleep(0.1)
    return "still waiting (is the worker running?)"


if __name__ == "__main__":
    with psycopg.connect(DATABASE, autocommit=True) as conn:
        row = conn.execute("SELECT id FROM portfolios WHERE name = 'Sample portfolio'").fetchone()
        portfolio_id = row[0] if row else create_sample_portfolio(conn)
        run_id = submit(conn, portfolio_id)
        print(f"Submitted run {run_id}")
        status = wait_for_result(conn, run_id)
        print(f"Status: {status}")

        if status == "done":
            value, var_95, var_99, shortfall, duration, convexity = conn.execute(
                """
                SELECT portfolio_value, var_95, var_99, expected_shortfall, duration, convexity
                FROM risk_results WHERE run_id = %s
                """,
                (run_id,),
            ).fetchone()
            print(f"Portfolio value:    ${value:,.0f}")
            print(f"95% VaR:            ${var_95:,.0f}")
            print(f"99% VaR:            ${var_99:,.0f}")
            print(f"Expected Shortfall: ${shortfall:,.0f}")
            print(f"Bond duration:      {duration:.2f}")
            print(f"Bond convexity:     {convexity:.1f}")