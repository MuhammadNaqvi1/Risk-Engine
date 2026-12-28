# Multi-Asset Portfolio Risk Engine

**Estimates how much a portfolio of stocks and U.S. Treasury bonds could lose in one day, using 100,000 Monte Carlo simulations.**

![Python](https://img.shields.io/badge/Python-3.14-3776AB)
![Java](https://img.shields.io/badge/Java-25-ED8B00)
![Spring Boot](https://img.shields.io/badge/Spring_Boot-4.2-6DB33F)
![Next.js](https://img.shields.io/badge/Next.js-16-000000)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-19-4169E1)
![Redis](https://img.shields.io/badge/Redis-8-DC382D)

## Overview

Pick your holdings on the website and click **Run risk**. The engine learns from the last year of real price and interest-rate moves, simulates 100,000 possible next days, and reports the likely losses.

It covers 56 securities: 44 U.S.-listed stocks and 12 sample Treasury-style bonds priced from the official U.S. Treasury yield curve.

## Features

| Area | What it does |
|---|---|
| Portfolio builder | Mix stocks and bonds, with values shown at the latest closing prices |
| Value at Risk | One-day loss at the 95% and 99% levels |
| Expected Shortfall | Average loss on the worst 5% of days |
| Bond risk | Price, duration and convexity for each bond |
| Yield curve | A smooth curve through the Treasury's published rates, so a bond of any length can be priced |
| Background jobs | Simulations run in a separate worker, so the API answers right away |
| Caching | Prepared market data is kept in Redis for up to 24 hours and cleared after each update |
| Daily updates | New prices and rates load every weekday at 6:30 PM New York time |

## Results

Measured on an Apple Silicon MacBook Pro.

| Test | Before | After | Speedup |
|---|---|---|---|
| 100,000 simulated days (Python loop vs NumPy) | 0.395 s | 0.022 s | 18x |
| Loading market data (PostgreSQL vs Redis) | 0.061 s | 0.001 s | 46x |

**API speed:** 23.6 ms p95 with 20 users at once, and 0 errors in 3,020 requests.

## Technology

| Layer | Technology |
|---|---|
| Risk engine | Python, NumPy, SciPy, pandas |
| API | Java, Spring Boot |
| Website | TypeScript, Next.js, React, Recharts |
| Database | PostgreSQL |
| Queue and cache | Redis |
| Packaging | Docker Compose |
| Tests | pytest |

## Architecture

```
Browser --> Website (Next.js, port 3000)
   |
   +------> API (Spring Boot, port 8080)
              |                    |
              | saves portfolio    | adds a job
              v                    v
          PostgreSQL             Redis
              ^                    |
              | saves results      | next job
              |                    v
              +----------- Worker (Python)

Updater (Python) --> loads new prices and rates into PostgreSQL
```

1. The website sends the portfolio to the API.
2. The API saves it, adds a job to the Redis queue and replies with a run ID.
3. The worker takes the job, runs the simulation and saves the results.
4. The website checks the run ID until the results are ready.

## How the risk is calculated

1. **History:** take the last 252 trading days of stock returns, plus changes in the 2, 5, 10 and 30-year Treasury rates.
2. **Relationships:** measure how they all move together (the covariance matrix).
3. **Simulation:** use a Cholesky decomposition to create 100,000 random days that keep those relationships.
4. **Revaluation:** reprice stocks from their simulated returns, and bonds using duration and convexity.
5. **Results:** read VaR and Expected Shortfall from the simulated gains and losses.

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/securities` | Lists every stock and bond with its latest price |
| GET | `/yield-curve` | Returns the latest Treasury yield curve |
| POST | `/portfolios` | Saves a portfolio |
| GET | `/portfolios/{id}` | Returns a portfolio and its holdings |
| POST | `/portfolios/{id}/risk-runs` | Starts a simulation and returns a run ID |
| GET | `/risk-runs/{id}` | Returns the status and results |

## Project structure

```
Risk-Engine/
├── engine/                Python
│   ├── bonds.py           bond price, duration and convexity
│   ├── curve.py           Treasury yield curve
│   ├── data.py            stock prices and bond list
│   ├── risk.py            Monte Carlo simulation
│   ├── cache.py           Redis cache
│   ├── worker.py          runs jobs from the queue
│   ├── update.py          daily updates
│   ├── benchmark.py       simulation speed test
│   ├── loadtest.py        API speed test
│   └── schema.sql         database tables
├── api/                   Java API
├── frontend/              Website
└── docker-compose.yml     starts everything
```

## Run it

You need Docker.

```bash
echo "POSTGRES_PASSWORD=$(openssl rand -hex 16)" > .env
docker compose up -d --build
```

Wait about a minute for the first prices to load, then open http://localhost:3000.

## Tests

```bash
cd engine
pip install -r requirements.txt
pytest
```

The tests check the bond math against known answers, the yield curve, and that the fast simulation matches the simple loop version.

## Known limitations

- **Normal distribution:** real markets crash more often than this model assumes, so rare losses can be understated.
- **One day ahead:** it doesn't estimate risk over weeks or months.
- **Bond moves are approximated** with duration and convexity instead of a full reprice in every simulation.
- **Jobs aren't retried:** if the worker crashes in the middle of a run, that run has to be started again.
- **No user accounts:** it's built to run locally for one person.
- **No automated website tests** yet.

This is a learning project and not financial advice.
