import os

import pandas as pd
import psycopg

DATABASE = os.environ.get("DATABASE_URL", "dbname=riskengine")


def query(conn, sql):
    with conn.cursor() as cur:
        cur.execute(sql)
        columns = [c.name for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)


def load_stock_prices(conn):
    rows = query(conn, """
        SELECT s.ticker, p.price_date, p.close
        FROM prices p
        JOIN securities s ON s.id = p.security_id
        WHERE s.asset_type = 'stock'
    """)
    rows["close"] = rows["close"].astype(float)
    prices = rows.pivot(index="price_date", columns="ticker", values="close")
    prices.index = pd.to_datetime(prices.index)
    return prices.sort_index()


def load_yields(conn):
    rows = query(conn, "SELECT curve_date, tenor_years, yield FROM yield_curves")
    rows["tenor_years"] = rows["tenor_years"].astype(float)
    rows["yield"] = rows["yield"].astype(float)
    yields = rows.pivot(index="curve_date", columns="tenor_years", values="yield")
    yields.index = pd.to_datetime(yields.index)
    return yields.sort_index().sort_index(axis=1)


def load_bonds(conn):
    rows = query(conn, "SELECT ticker, coupon, maturity FROM securities WHERE asset_type = 'bond'")
    return [
        {"name": r.ticker, "coupon": float(r.coupon), "maturity": str(r.maturity)}
        for r in rows.itertuples(index=False)
    ]


def load_market():
    with psycopg.connect(DATABASE) as conn:
        return load_stock_prices(conn), load_yields(conn), load_bonds(conn)