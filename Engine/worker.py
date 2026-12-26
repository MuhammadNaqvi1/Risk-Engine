import json

import psycopg
import redis

from cache import client, get_snapshot
from market import DATABASE
from risk import portfolio_positions, run_risk

QUEUE = "risk_jobs"


def load_portfolio(conn, portfolio_id):
    rows = conn.execute(
        """
        SELECT s.ticker, p.quantity
        FROM positions p
        JOIN securities s ON s.id = p.security_id
        WHERE p.portfolio_id = %s
        """,
        (portfolio_id,),
    ).fetchall()
    if not rows:
        raise ValueError(f"Portfolio {portfolio_id} is empty or does not exist")
    return {ticker: float(quantity) for ticker, quantity in rows}


def bond_risk(portfolio, snapshot):
    _, bonds, _ = portfolio_positions(portfolio, snapshot)
    total = sum(value for _, value, _, _ in bonds)
    if total == 0:
        return 0.0, 0.0
    duration = sum(value * dur for _, value, dur, _ in bonds) / total
    convexity = sum(value * conv for _, value, _, conv in bonds) / total
    return float(duration), float(convexity)


def process_job(conn, run_id):
    portfolio_id, paths = conn.execute(
        "UPDATE risk_runs SET status = 'running' WHERE id = %s RETURNING portfolio_id, paths",
        (run_id,),
    ).fetchone()

    portfolio = load_portfolio(conn, portfolio_id)
    snapshot, _ = get_snapshot()
    result = run_risk(portfolio, snapshot, paths)
    duration, convexity = bond_risk(portfolio, snapshot)

    with conn.transaction():
        conn.execute(
            """
            INSERT INTO risk_results
                (run_id, portfolio_value, var_95, var_99, expected_shortfall, duration, convexity)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                run_id,
                float(result["value"]),
                float(result["var_95"]),
                float(result["var_99"]),
                float(result["es_95"]),
                duration,
                convexity,
            ),
        )
        conn.execute(
            "UPDATE risk_runs SET status = 'done', finished_at = now() WHERE id = %s",
            (run_id,),
        )


def next_job():
    try:
        job = client.brpop(QUEUE, timeout=2)
    except redis.TimeoutError:
        return None
    return json.loads(job[1]) if job else None


def main():
    print("Worker is waiting for jobs. Press Ctrl + C to stop.")
    while True:
        job = next_job()
        if job is None:
            continue
        run_id = job["run_id"]
        print(f"Run {run_id}: started")
        with psycopg.connect(DATABASE, autocommit=True) as conn:
            try:
                process_job(conn, run_id)
                print(f"Run {run_id}: done")
            except Exception as error:
                conn.execute(
                    "UPDATE risk_runs SET status = 'failed', finished_at = now() WHERE id = %s",
                    (run_id,),
                )
                print(f"Run {run_id}: failed ({error})")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nWorker stopped.")