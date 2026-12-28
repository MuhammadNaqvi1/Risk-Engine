# Multi-Asset Portfolio Risk Engine

A web app that estimates how much a portfolio of stocks and U.S. Treasury bonds could lose in one day.

You pick your holdings and click **Run risk**. The engine simulates 100,000 possible next days, based on the last year of real price and interest-rate moves, and reports the likely losses.

## What it shows

- **Value at Risk (95% and 99%)**: the one-day loss you would expect to go past on only 5% or 1% of days
- **Expected Shortfall**: the average loss on the worst 5% of days
- **Bond duration and convexity**: how sensitive the bonds are to interest rates
- **The U.S. Treasury yield curve**, updated every weekday

## How it works

```
Website (Next.js) -> API (Spring Boot) -> Job queue (Redis) -> Worker (Python)
                           |                                        |
                           +------------- PostgreSQL ---------------+
```

1. The website sends the portfolio to the API.
2. The API saves it, puts a job in the Redis queue and answers right away.
3. The Python worker picks up the job, runs the simulation and saves the results.
4. The website checks for the results and shows them.

## Results

Measured on an Apple Silicon MacBook Pro.

| Test | Before | After |
|---|---|---|
| 100,000 simulated days (loop vs NumPy) | 0.395 s | 0.022 s (18x faster) |
| Loading market data (PostgreSQL vs Redis) | 0.061 s | 0.001 s (46x faster) |

API speed with 20 users at once: **23.6 ms p95**, 0 errors in 3,020 requests.

## Built with

- **Engine:** Python, NumPy, SciPy, pandas
- **API:** Java 25, Spring Boot
- **Website:** TypeScript, Next.js, Recharts
- **Data:** PostgreSQL, Redis
- **Packaging:** Docker Compose

## Run it

You need Docker.

```bash
echo "POSTGRES_PASSWORD=$(openssl rand -hex 16)" > .env
docker compose up -d --build
```

Wait about a minute for the first prices to load, then open http://localhost:3000.

## Data

- 44 U.S.-listed stocks, from Yahoo Finance
- 12 sample Treasury-style bonds, priced from the official U.S. Treasury yield curve

## Limits

- The simulation assumes moves follow a normal distribution, so it can understate very rare crashes.
- It looks one day ahead and learns from the past 252 trading days.
- This is a learning project, not financial advice.
