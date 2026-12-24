from datetime import date

import pandas as pd
import yfinance as yf

from bonds import bond_price, duration, convexity
from curve import yield_at

STOCKS = [
    "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "ORCL", "CSCO", "IBM",
    "INTC", "NFLX", "JPM", "BAC", "WFC", "GS", "MS", "C", "V", "MA",
    "AXP", "BRK-B", "JNJ", "PFE", "UNH", "MRK", "ABBV", "LLY", "XOM", "CVX",
    "COP", "KO", "PEP", "PG", "WMT", "COST", "HD", "MCD", "NKE", "DIS",
    "NBIS", "CRWV", "SNDK", "MU",
]

BONDS = [
    {"name": "UST 4.250% 2028", "coupon": 0.04250, "maturity": "2028-12-31"},
    {"name": "UST 4.125% 2029", "coupon": 0.04125, "maturity": "2029-12-15"},
    {"name": "UST 1.500% 2030", "coupon": 0.01500, "maturity": "2030-02-15"},
    {"name": "UST 1.250% 2031", "coupon": 0.01250, "maturity": "2031-08-15"},
    {"name": "UST 4.000% 2031", "coupon": 0.04000, "maturity": "2031-11-30"},
    {"name": "UST 2.875% 2032", "coupon": 0.02875, "maturity": "2032-05-15"},
    {"name": "UST 3.500% 2033", "coupon": 0.03500, "maturity": "2033-02-15"},
    {"name": "UST 4.250% 2033", "coupon": 0.04250, "maturity": "2033-11-30"},
    {"name": "UST 4.500% 2036", "coupon": 0.04500, "maturity": "2036-11-15"},
    {"name": "UST 4.750% 2046", "coupon": 0.04750, "maturity": "2046-11-15"},
    {"name": "UST 3.000% 2049", "coupon": 0.03000, "maturity": "2049-02-15"},
    {"name": "UST 4.625% 2056", "coupon": 0.04625, "maturity": "2056-11-15"},
]


def download_stock_prices(tickers, start="2024-01-01"):
    data = yf.download(tickers, start=start, auto_adjust=True, progress=False)
    prices = data["Close"]
    return prices.dropna(how="all")


def price_bonds(bonds, yields, on_date):
    rows = []
    for bond in bonds:
        years = (pd.Timestamp(bond["maturity"]) - on_date).days / 365.25
        ytm = yield_at(yields, on_date, years)
        rows.append({
            "name": bond["name"],
            "coupon": bond["coupon"],
            "maturity": bond["maturity"],
            "years_left": round(years, 2),
            "yield": round(ytm, 4),
            "price": round(bond_price(100, bond["coupon"], years, ytm), 2),
            "duration": round(duration(100, bond["coupon"], years, ytm), 2),
            "convexity": round(convexity(100, bond["coupon"], years, ytm), 1),
        })
    return pd.DataFrame(rows)


if __name__ == "__main__":
    prices = download_stock_prices(STOCKS)
    prices.to_csv("stock_prices.csv")
    print("Stocks:", prices.shape[1], "| Days:", prices.shape[0])
    print("Latest prices:")
    print(prices.iloc[-1].round(2))
    print("\nFirst day with data for each stock (newer companies start later):")
    print(prices.apply(lambda col: col.first_valid_index().date()).sort_values().tail(5))

    yields = pd.read_csv("treasury_yields.csv", index_col=0, parse_dates=True)
    yields.columns = yields.columns.astype(float)
    latest = yields.index[-1]
    bonds = price_bonds(BONDS, yields, latest)
    bonds.to_csv("bonds.csv", index=False)
    print("\nBonds priced on", latest.date())
    print(bonds.to_string(index=False))
    print("\nTotal securities:", prices.shape[1] + len(bonds))