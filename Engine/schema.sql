CREATE TABLE IF NOT EXISTS securities (
    id         SERIAL PRIMARY KEY,
    ticker     TEXT UNIQUE NOT NULL,
    asset_type TEXT NOT NULL CHECK (asset_type IN ('stock', 'bond')),
    coupon     NUMERIC,
    maturity   DATE
);

CREATE TABLE IF NOT EXISTS prices (
    security_id INT REFERENCES securities(id),
    price_date  DATE NOT NULL,
    close       NUMERIC NOT NULL,
    PRIMARY KEY (security_id, price_date)
);

CREATE TABLE IF NOT EXISTS yield_curves (
    curve_date  DATE NOT NULL,
    tenor_years NUMERIC NOT NULL,
    yield       NUMERIC NOT NULL,
    PRIMARY KEY (curve_date, tenor_years)
);

CREATE TABLE IF NOT EXISTS portfolios (
    id         SERIAL PRIMARY KEY,
    name       TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT now()
);

CREATE TABLE IF NOT EXISTS positions (
    portfolio_id INT REFERENCES portfolios(id) ON DELETE CASCADE,
    security_id  INT REFERENCES securities(id),
    quantity     NUMERIC NOT NULL,
    PRIMARY KEY (portfolio_id, security_id)
);

CREATE TABLE IF NOT EXISTS risk_runs (
    id           SERIAL PRIMARY KEY,
    portfolio_id INT REFERENCES portfolios(id),
    status       TEXT NOT NULL DEFAULT 'queued',
    paths        INT NOT NULL,
    created_at   TIMESTAMPTZ DEFAULT now(),
    finished_at  TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS risk_results (
    run_id             INT PRIMARY KEY REFERENCES risk_runs(id),
    portfolio_value    NUMERIC,
    var_95             NUMERIC,
    var_99             NUMERIC,
    expected_shortfall NUMERIC,
    duration           NUMERIC,
    convexity          NUMERIC
);
