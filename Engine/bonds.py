import math


def bond_price(face, coupon_rate, years, ytm, freq=2):
    periods = years * freq
    n = math.ceil(periods - 1e-9)
    first = periods - (n - 1)
    c = face * coupon_rate / freq
    r = ytm / freq
    price = 0.0
    for i in range(n):
        price += c / (1 + r) ** (first + i)
    price += face / (1 + r) ** periods
    accrued = c * (1 - first)
    return price - accrued


def duration(face, coupon_rate, years, ytm, bump=0.0001):
    p = bond_price(face, coupon_rate, years, ytm)
    up = bond_price(face, coupon_rate, years, ytm + bump)
    down = bond_price(face, coupon_rate, years, ytm - bump)
    return (down - up) / (2 * p * bump)


def convexity(face, coupon_rate, years, ytm, bump=0.0001):
    p = bond_price(face, coupon_rate, years, ytm)
    up = bond_price(face, coupon_rate, years, ytm + bump)
    down = bond_price(face, coupon_rate, years, ytm - bump)
    return (up + down - 2 * p) / (p * bump ** 2)


if __name__ == "__main__":
    print("Price at 4%:", round(bond_price(100, 0.04, 10, 0.04), 2))
    print("Price at 5%:", round(bond_price(100, 0.04, 10, 0.05), 2))
    print("Duration:", round(duration(100, 0.04, 10, 0.04), 2))
    print("Convexity:", round(convexity(100, 0.04, 10, 0.04), 2))