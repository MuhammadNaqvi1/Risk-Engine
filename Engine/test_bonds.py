from bonds import bond_price, duration, convexity


def test_price_at_par():
    assert round(bond_price(100, 0.04, 10, 0.04), 2) == 100.00


def test_price_when_rates_rise():
    assert round(bond_price(100, 0.04, 10, 0.05), 2) == 92.21


def test_price_when_rates_fall():
    assert round(bond_price(100, 0.04, 10, 0.03), 2) == 108.58


def test_duration():
    assert round(duration(100, 0.04, 10, 0.04), 2) == 8.18


def test_convexity_is_positive():
    assert convexity(100, 0.04, 10, 0.04) > 0