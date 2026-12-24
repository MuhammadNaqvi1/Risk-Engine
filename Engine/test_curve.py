import io

import pandas as pd

from curve import clean, tenor_in_years, yield_at

SAMPLE = (
    "Date,1 Mo,3 Mo,1 Yr,2 Yr,5 Yr,7 Yr,10 Yr,30 Yr\n"
    "12/23/2026,4.35,4.46,4.75,4.86,4.87,4.93,5.03,5.42\n"
)


def sample_yields():
    return clean(pd.read_csv(io.StringIO(SAMPLE)))


def test_tenor_names_become_years():
    assert tenor_in_years("3 Mo") == 0.25
    assert tenor_in_years("10 Yr") == 10


def test_rates_become_decimals():
    yields = sample_yields()
    assert round(yields.iloc[0][10.0], 4) == 0.0503


def test_curve_hits_published_points():
    yields = sample_yields()
    date = yields.index[0]
    assert round(yield_at(yields, date, 7), 4) == 0.0493


def test_in_between_rate_is_between_neighbours():
    yields = sample_yields()
    date = yields.index[0]
    rate = yield_at(yields, date, 7.5)
    assert 0.0493 < rate < 0.0503