package com.naqvi.api;

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

import org.springframework.data.redis.core.StringRedisTemplate;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.CrossOrigin;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

@RestController
@CrossOrigin(origins = "http://localhost:3000")
public class RiskController {

    private static final String QUEUE = "risk_jobs";
    private static final int PATHS = 100_000;

    private final JdbcClient db;
    private final StringRedisTemplate redis;

    public RiskController(JdbcClient db, StringRedisTemplate redis) {
        this.db = db;
        this.redis = redis;
    }

    public record Position(String ticker, BigDecimal quantity) {}

    public record NewPortfolio(String name, List<Position> positions) {}

    @GetMapping("/securities")
    public List<Map<String, Object>> securities() {
        return db.sql("""
                SELECT s.ticker, s.asset_type, s.coupon,
                       CAST(s.maturity AS text) AS maturity, p.close AS price
                FROM securities s
                JOIN LATERAL (
                    SELECT close FROM prices
                    WHERE security_id = s.id
                    ORDER BY price_date DESC LIMIT 1
                ) p ON true
                ORDER BY s.asset_type DESC, s.ticker
                """).query().listOfRows();
    }

    @GetMapping("/yield-curve")
    public List<Map<String, Object>> yieldCurve() {
        return db.sql("""
                SELECT CAST(curve_date AS text) AS curve_date, tenor_years, yield
                FROM yield_curves
                WHERE curve_date = (SELECT MAX(curve_date) FROM yield_curves)
                ORDER BY tenor_years
                """).query().listOfRows();
    }

    @PostMapping("/portfolios")
    @ResponseStatus(HttpStatus.CREATED)
    @Transactional
    public Map<String, Object> createPortfolio(@RequestBody NewPortfolio request) {
        if (request.name() == null || request.name().isBlank()
                || request.positions() == null || request.positions().isEmpty()) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Name and positions are required");
        }
        int id = db.sql("INSERT INTO portfolios (name) VALUES (?) RETURNING id")
                .param(request.name())
                .query(Integer.class)
                .single();

        for (Position position : request.positions()) {
            if (position.quantity() == null || position.quantity().signum() <= 0) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Quantity must be above zero");
            }
            int added = db.sql("""
                    INSERT INTO positions (portfolio_id, security_id, quantity)
                    SELECT ?, id, ? FROM securities WHERE ticker = ?
                    """)
                    .param(id)
                    .param(position.quantity())
                    .param(position.ticker())
                    .update();
            if (added == 0) {
                throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unknown ticker: " + position.ticker());
            }
        }
        return Map.of("id", id, "name", request.name());
    }

    @GetMapping("/portfolios/{id}")
    public Map<String, Object> portfolio(@PathVariable("id") int id) {
        Map<String, Object> portfolio = findOne("SELECT id, name FROM portfolios WHERE id = ?", id);
        List<Map<String, Object>> positions = db.sql("""
                SELECT s.ticker, s.asset_type, p.quantity
                FROM positions p
                JOIN securities s ON s.id = p.security_id
                WHERE p.portfolio_id = ?
                ORDER BY s.ticker
                """).param(id).query().listOfRows();
        return Map.of("id", id, "name", portfolio.get("name"), "positions", positions);
    }

    @PostMapping("/portfolios/{id}/risk-runs")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public Map<String, Object> startRiskRun(@PathVariable("id") int id) {
        findOne("SELECT id FROM portfolios WHERE id = ?", id);
        int runId = db.sql("INSERT INTO risk_runs (portfolio_id, paths) VALUES (?, ?) RETURNING id")
                .param(id)
                .param(PATHS)
                .query(Integer.class)
                .single();
        redis.opsForList().leftPush(QUEUE, "{\"run_id\": " + runId + "}");
        return Map.of("run_id", runId, "status", "queued");
    }

    @GetMapping("/risk-runs/{id}")
    public Map<String, Object> riskRun(@PathVariable("id") int id) {
        return findOne("""
                SELECT r.id, r.portfolio_id, r.status, r.paths,
                       x.portfolio_value, x.var_95, x.var_99,
                       x.expected_shortfall, x.duration, x.convexity
                FROM risk_runs r
                LEFT JOIN risk_results x ON x.run_id = r.id
                WHERE r.id = ?
                """, id);
    }

    private Map<String, Object> findOne(String sql, int id) {
        List<Map<String, Object>> rows = db.sql(sql).param(id).query().listOfRows();
        if (rows.isEmpty()) {
            throw new ResponseStatusException(HttpStatus.NOT_FOUND, "Not found: " + id);
        }
        return rows.get(0);
    }
}
