"use client";

import { useEffect, useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const API = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8080";

type Security = { ticker: string; asset_type: "stock" | "bond"; price: number };
type CurvePoint = { curve_date: string; tenor_years: number; yield: number };
type Holding = { ticker: string; quantity: number };
type RiskRun = {
  status: "queued" | "running" | "done" | "failed";
  portfolio_value: number;
  var_95: number;
  var_99: number;
  expected_shortfall: number;
  duration: number;
  convexity: number;
};

const STARTER: Holding[] = [
  { ticker: "AAPL", quantity: 50 },
  { ticker: "JPM", quantity: 40 },
  { ticker: "UST 4.500% 2036", quantity: 100 },
];

function dollars(amount: number) {
  return amount.toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  });
}

async function callApi<T>(path: string, body?: object): Promise<T> {
  const response = await fetch(API + path, {
    method: body ? "POST" : "GET",
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error(`The API answered with error ${response.status}`);
  return response.json();
}

function wait(milliseconds: number) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

export default function Home() {
  const [securities, setSecurities] = useState<Security[]>([]);
  const [curve, setCurve] = useState<CurvePoint[]>([]);
  const [holdings, setHoldings] = useState<Holding[]>(STARTER);
  const [ticker, setTicker] = useState("MSFT");
  const [quantity, setQuantity] = useState("10");
  const [result, setResult] = useState<RiskRun | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      callApi<Security[]>("/securities"),
      callApi<CurvePoint[]>("/yield-curve"),
    ])
      .then(([securityList, curvePoints]) => {
        setSecurities(securityList);
        setCurve(curvePoints);
      })
      .catch(() => setError("Could not reach the API. Check that it is running, then refresh."));
  }, []);

  const prices = new Map(securities.map((s) => [s.ticker, s.price]));
  const valueOf = (h: Holding) => (prices.get(h.ticker) ?? 0) * h.quantity;
  const total = holdings.reduce((sum, h) => sum + valueOf(h), 0);
  const chartData = curve.map((p) => ({ years: p.tenor_years, rate: p.yield * 100 }));

  function addHolding() {
    const amount = Number(quantity);
    if (!(amount > 0)) {
      setError("Enter a quantity above zero.");
      return;
    }
    setError("");
    setResult(null);
    setHoldings([
      ...holdings.filter((h) => h.ticker !== ticker),
      { ticker, quantity: amount },
    ]);
  }

  function removeHolding(name: string) {
    setResult(null);
    setHoldings(holdings.filter((h) => h.ticker !== name));
  }

  async function runRisk() {
    setRunning(true);
    setError("");
    setResult(null);
    try {
      const portfolio = await callApi<{ id: number }>("/portfolios", {
        name: "Website portfolio",
        positions: holdings,
      });
      const { run_id } = await callApi<{ run_id: number }>(
        `/portfolios/${portfolio.id}/risk-runs`,
        {},
      );
      for (let i = 0; i < 60; i++) {
        const run = await callApi<RiskRun>(`/risk-runs/${run_id}`);
        if (run.status === "done") {
          setResult(run);
          return;
        }
        if (run.status === "failed") throw new Error("The risk run failed. Check the worker window.");
        await wait(500);
      }
      throw new Error("No answer after 30 seconds. Check that the worker is running.");
    } catch (problem) {
      setError(problem instanceof Error ? problem.message : "Something went wrong.");
    } finally {
      setRunning(false);
    }
  }

  const share = (amount: number) =>
    result ? `${((amount / result.portfolio_value) * 100).toFixed(2)}% of the portfolio` : "";

  return (
    <main>
      <h1>Portfolio Risk Engine</h1>
      <p className="intro">
        Build a portfolio of stocks and U.S. Treasury bonds, then see how much it could lose in one day.
      </p>

      <section className="panel">
        <h2>Your portfolio</h2>
        <div className="add-row">
          <label>
            Stock or bond
            <select value={ticker} onChange={(e) => setTicker(e.target.value)}>
              <optgroup label="Stocks">
                {securities.filter((s) => s.asset_type === "stock").map((s) => (
                  <option key={s.ticker}>{s.ticker}</option>
                ))}
              </optgroup>
              <optgroup label="Bonds ($100 each)">
                {securities.filter((s) => s.asset_type === "bond").map((s) => (
                  <option key={s.ticker}>{s.ticker}</option>
                ))}
              </optgroup>
            </select>
          </label>
          <label>
            Quantity
            <input
              type="number"
              min="1"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
            />
          </label>
          <button onClick={addHolding} disabled={running || securities.length === 0}>
            Add
          </button>
        </div>

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Holding</th>
                <th>Quantity</th>
                <th>Price</th>
                <th>Value</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {holdings.map((h) => (
                <tr key={h.ticker}>
                  <td>{h.ticker}</td>
                  <td>{h.quantity}</td>
                  <td>${(prices.get(h.ticker) ?? 0).toFixed(2)}</td>
                  <td>{dollars(valueOf(h))}</td>
                  <td>
                    <button
                      className="remove"
                      aria-label={`Remove ${h.ticker}`}
                      onClick={() => removeHolding(h.ticker)}
                      disabled={running}
                    >
                      Remove
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td colSpan={3}>Total</td>
                <td>{dollars(total)}</td>
                <td></td>
              </tr>
            </tfoot>
          </table>
        </div>

        <div className="actions">
          <button
            className="primary"
            onClick={runRisk}
            disabled={running || holdings.length === 0 || securities.length === 0}
          >
            {running ? "Running..." : "Run risk"}
          </button>
          {error && <p className="error" role="alert">{error}</p>}
        </div>
      </section>

      {result && (
        <section className="panel">
          <h2>Risk over one day</h2>
          <dl className="results">
            <div>
              <dt>95% VaR</dt>
              <dd>{dollars(result.var_95)}</dd>
              <p>{share(result.var_95)}. Losses should be bigger than this on about 1 day in 20.</p>
            </div>
            <div>
              <dt>99% VaR</dt>
              <dd>{dollars(result.var_99)}</dd>
              <p>{share(result.var_99)}. Losses should be bigger than this on about 1 day in 100.</p>
            </div>
            <div>
              <dt>Expected Shortfall</dt>
              <dd>{dollars(result.expected_shortfall)}</dd>
              <p>The average loss on the worst 5% of days.</p>
            </div>
            <div>
              <dt>Bond duration</dt>
              <dd>{result.duration.toFixed(2)}</dd>
              <p>Roughly the % your bonds lose if rates rise by 1%.</p>
            </div>
            <div>
              <dt>Bond convexity</dt>
              <dd>{result.convexity.toFixed(1)}</dd>
              <p>Corrects the duration estimate when rates move a lot.</p>
            </div>
          </dl>
        </section>
      )}

      <section className="panel">
        <h2>U.S. Treasury yield curve{curve.length > 0 && `, ${curve[0].curve_date}`}</h2>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={chartData} margin={{ top: 8, right: 16, bottom: 20, left: 0 }}>
            <CartesianGrid stroke="#e6eaee" vertical={false} />
            <XAxis
              dataKey="years"
              type="number"
              domain={[0, 30]}
              ticks={[0, 5, 10, 15, 20, 25, 30]}
              label={{ value: "Years to maturity", position: "insideBottom", offset: -12 }}
            />
            <YAxis
              domain={["auto", "auto"]}
              tickFormatter={(v) => `${Number(v).toFixed(1)}%`}
            />
            <Tooltip
              formatter={(v) => [`${Number(v).toFixed(2)}%`, "Yield"]}
              labelFormatter={(v) => `${Number(v).toFixed(2)} years`}
            />
            <Line dataKey="rate" stroke="#0b5c4b" strokeWidth={2} dot={{ r: 3 }} />
          </LineChart>
        </ResponsiveContainer>
      </section>
    </main>
  );
}
