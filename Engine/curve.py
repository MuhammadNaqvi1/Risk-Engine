import io
import re
from datetime import date

import pandas as pd
import requests
from scipy.interpolate import CubicSpline

URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
    "daily-treasury-rates.csv/{year}/all"
    "?type=daily_treasury_yield_curve&field_tdr_date_value={year}&page&_format=csv"
)


def tenor_in_years(column_name):
    number = float(re.findall(r"[\d.]+", column_name)[0])
    if "mo" in column_name.lower():
        return number / 12
    return number


def clean(raw):
    raw["Date"] = pd.to_datetime(raw["Date"])
    raw = raw.set_index("Date").sort_index()
    raw.columns = [tenor_in_years(c) for c in raw.columns]
    raw = raw[sorted(raw.columns)]
    return raw / 100


def download_year(year):
    response = requests.get(URL.format(year=year), headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    response.raise_for_status()
    return clean(pd.read_csv(io.StringIO(response.text)))


def download_years(start, end):
    frames = [download_year(y) for y in range(start, end + 1)]
    frames = [f for f in frames if len(f) > 0]
    return pd.concat(frames).sort_index().sort_index(axis=1)


def build_curve(yields, date):
    row = yields.loc[date].dropna().sort_index()
    return CubicSpline(row.index.values, row.values)


def yield_at(yields, date, years):
    return float(build_curve(yields, date)(years))


if __name__ == "__main__":
    yields = download_years(2024, date.today().year)
    yields.to_csv("treasury_yields.csv")
    latest = yields.index[-1]
    print("Days downloaded:", len(yields))
    print("Latest date:", latest.date())
    print("Latest curve:")
    print((yields.loc[latest] * 100).round(2))
    print("Yield at 7.5 years:", round(yield_at(yields, latest, 7.5) * 100, 2), "%")
