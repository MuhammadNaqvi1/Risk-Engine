import pandas as pd
import psycopg

from cache import clear_snapshot
from market import DATABASE


def load_securities(cur, stock_prices, bonds):
    for ticker in stock_prices.columns:
        cur.execute(
            "INSERT INTO securities (ticker, asset_type) VALUES (%s, 'stock') ON CONFLICT (ticker) DO NOTHING",
            (ticker,),
        )
    for _, bond in bonds.iterrows():
        cur.execute(
            "INSERT INTO securities (ticker, asset_type, coupon, maturity) VALUES (%s, 'bond', %s, %s) ON CONFLICT (ticker) DO NOTHING",
            (bond["name"], float(bond["coupon"]), bond["maturity"]),
        )
    cur.execute("SELECT ticker, id FROM securities")
    return dict(cur.fetchall())


def load_stock_prices(cur, stock_prices, ids):
    long = stock_prices.stack().dropna().reset_index()
    long.columns = ["price_date", "ticker", "close"]
    rows = [
        (ids[r.ticker], r.price_date.date(), float(r.close))
        for r in long.itertuples(index=False)
    ]
    cur.executemany(
        "INSERT INTO prices (security_id, price_date, close) VALUES (%s, %s, %s) "
        "ON CONFLICT (security_id, price_date) DO UPDATE SET close = EXCLUDED.close",
        rows,
    )
    return len(rows)


def load_bond_prices(cur, bonds, ids, on_date):
    rows = [(ids[b["name"]], on_date, float(b["price"])) for _, b in bonds.iterrows()]
    cur.executemany(
        "INSERT INTO prices (security_id, price_date, close) VALUES (%s, %s, %s) "
        "ON CONFLICT (security_id, price_date) DO UPDATE SET close = EXCLUDED.close",
        rows,
    )
    return len(rows)


def load_yields(cur, yields):
    long = yields.stack().dropna().reset_index()
    long.columns = ["curve_date", "tenor_years", "yield"]
    rows = [
        (r.curve_date.date(), float(r.tenor_years), float(r[2]))
        for r in long.itertuples(index=False)
    ]
    cur.executemany(
        "INSERT INTO yield_curves (curve_date, tenor_years, yield) VALUES (%s, %s, %s) "
        "ON CONFLICT (curve_date, tenor_years) DO UPDATE SET yield = EXCLUDED.yield",
        rows,
    )
    return len(rows)


if __name__ == "__main__":
    stock_prices = pd.read_csv("stock_prices.csv", index_col=0, parse_dates=True)
    bonds = pd.read_csv("bonds.csv")
    yields = pd.read_csv("treasury_yields.csv", index_col=0, parse_dates=True)
    yields.columns = yields.columns.astype(float)

    with psycopg.connect(DATABASE) as conn:
        with conn.cursor() as cur:
            with open("schema.sql") as f:
                cur.execute(f.read())
            ids = load_securities(cur, stock_prices, bonds)
            n_stock = load_stock_prices(cur, stock_prices, ids)
            n_bond = load_bond_prices(cur, bonds, ids, yields.index[-1].date())
            n_yield = load_yields(cur, yields)
    clear_snapshot()

    print("Securities loaded:", len(ids))
    print("Stock price rows:", n_stock)
    print("Bond price rows:", n_bond)
    print("Yield curve rows:", n_yield)
