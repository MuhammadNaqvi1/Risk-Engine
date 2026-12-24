def bond_price(face, coupon_rate, years, ytm, freq=2):
    n = int(years * freq)
    c = face * coupon_rate / freq
    r = ytm / freq
    price = 0.0
    for t in range(1, n + 1):
        price += c / (1 + r) ** t
    price += face / (1 + r) ** n
    return price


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


    
