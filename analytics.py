"""
Lab 3: Advanced SQL Analytics
- Window functions: rolling returns, moving averages, ranking
- CTEs: alpha calculation, Sharpe ratio, drawdown
- OLAP: sector-wise aggregation, benchmark comparison
"""

import pandas as pd
from sqlalchemy import text
from database import ENGINE


def _q(sql: str, **params) -> pd.DataFrame:
    with ENGINE.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


# ── PRICE + RETURN DATA ───────────────────────────────────────────────────────

def get_price_series(ticker: str, start: str, end: str) -> pd.DataFrame:
    """OHLCV + daily return for a ticker in date range."""
    sql = """
        SELECT  dd.date,
                fp.open, fp.high, fp.low, fp.close, fp.volume,
                fp.daily_return
        FROM    fact_prices fp
        JOIN    dim_stock   ds ON ds.stock_id = fp.stock_id
        JOIN    dim_date    dd ON dd.date_id  = fp.date_id
        WHERE   ds.ticker = :ticker
          AND   dd.date BETWEEN :start AND :end
        ORDER BY dd.date
    """
    return _q(sql, ticker=ticker, start=start, end=end)


def get_cumulative_return(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Cumulative % return from start date (base = 100)."""
    df = get_price_series(ticker, start, end)
    if df.empty:
        return df
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values("date")
    first_close = df["close"].iloc[0]
    df["cumulative_return"] = (df["close"] / first_close - 1) * 100
    return df


# ── MOVING AVERAGES (Window Function equivalent in pandas) ────────────────────

def get_moving_averages(ticker: str, start: str, end: str) -> pd.DataFrame:
    """20-day and 50-day moving averages using SQL window functions."""
    sql = """
        WITH price_window AS (
            SELECT  dd.date,
                    fp.close,
                    fp.daily_return,
                    AVG(fp.close) OVER (
                        PARTITION BY ds.stock_id
                        ORDER BY dd.date
                        ROWS BETWEEN 19 PRECEDING AND CURRENT ROW
                    ) AS ma20,
                    AVG(fp.close) OVER (
                        PARTITION BY ds.stock_id
                        ORDER BY dd.date
                        ROWS BETWEEN 49 PRECEDING AND CURRENT ROW
                    ) AS ma50
            FROM    fact_prices fp
            JOIN    dim_stock   ds ON ds.stock_id = fp.stock_id
            JOIN    dim_date    dd ON dd.date_id  = fp.date_id
            WHERE   ds.ticker = :ticker
              AND   dd.date BETWEEN :start AND :end
        )
        SELECT * FROM price_window ORDER BY date
    """
    return _q(sql, ticker=ticker, start=start, end=end)


# ── ALPHA CALCULATION ─────────────────────────────────────────────────────────

def get_alpha(ticker: str, benchmark: str, start: str, end: str) -> dict:
    """
    Alpha = cumulative return of stock − cumulative return of benchmark.
    Uses CTE to compute both and subtract.
    """
    sql = """
        WITH stock_ret AS (
            SELECT  dd.date,
                    fp.close,
                    fp.daily_return
            FROM    fact_prices fp
            JOIN    dim_stock   ds ON ds.stock_id = fp.stock_id
            JOIN    dim_date    dd ON dd.date_id  = fp.date_id
            WHERE   ds.ticker = :ticker
              AND   dd.date BETWEEN :start AND :end
        ),
        bench_ret AS (
            SELECT  dd.date,
                    fp.close,
                    fp.daily_return
            FROM    fact_prices fp
            JOIN    dim_stock   ds ON ds.stock_id = fp.stock_id
            JOIN    dim_date    dd ON dd.date_id  = fp.date_id
            WHERE   ds.ticker = :benchmark
              AND   dd.date BETWEEN :start AND :end
        ),
        combined AS (
            SELECT  s.date,
                    s.daily_return AS stock_return,
                    b.daily_return AS bench_return,
                    (s.daily_return - b.daily_return) AS excess_return
            FROM    stock_ret s
            JOIN    bench_ret b ON s.date = b.date
        )
        SELECT
            COUNT(*)                        AS trading_days,
            AVG(stock_return)               AS avg_stock_return,
            AVG(bench_return)               AS avg_bench_return,
            AVG(excess_return)              AS avg_alpha,
            SUM(excess_return)              AS total_alpha,
            AVG(excess_return) /
                NULLIF(
                    (SELECT AVG((excess_return - avg_sub.avg_exc) * (excess_return - avg_sub.avg_exc))
                     FROM combined,
                     (SELECT AVG(excess_return) AS avg_exc FROM combined) avg_sub
                    ), 0
                )                           AS information_ratio
        FROM combined,
        (SELECT AVG(excess_return) AS avg_exc FROM combined) avg_sub
    """
    df = _q(sql, ticker=ticker, benchmark=benchmark, start=start, end=end)
    if df.empty:
        return {}
    row = df.iloc[0]

    # Cumulative returns
    s_df = get_cumulative_return(ticker, start, end)
    b_df = get_cumulative_return(benchmark, start, end)
    stock_cum = s_df["cumulative_return"].iloc[-1] if not s_df.empty else 0
    bench_cum = b_df["cumulative_return"].iloc[-1] if not b_df.empty else 0

    return {
        "ticker": ticker,
        "benchmark": benchmark,
        "stock_cumulative_return": round(stock_cum, 2),
        "bench_cumulative_return": round(bench_cum, 2),
        "alpha": round(stock_cum - bench_cum, 2),
        "avg_daily_alpha": round(float(row["avg_alpha"] or 0), 4),
        "trading_days": int(row["trading_days"] or 0),
    }


# ── SHARPE-LIKE RANKING ───────────────────────────────────────────────────────

def rank_stocks_by_alpha(tickers: list[str], benchmark: str, start: str, end: str) -> pd.DataFrame:
    """Rank all tickers by alpha against benchmark."""
    results = []
    for ticker in tickers:
        if ticker == benchmark:
            continue
        a = get_alpha(ticker, benchmark, start, end)
        if a:
            results.append(a)
    if not results:
        return pd.DataFrame()
    df = pd.DataFrame(results).sort_values("alpha", ascending=False)
    df["rank"] = range(1, len(df) + 1)
    return df


# ── DRAWDOWN ─────────────────────────────────────────────────────────────────

def get_drawdown(ticker: str, start: str, end: str) -> pd.DataFrame:
    """Max drawdown series using window function (running max)."""
    sql = """
        WITH prices AS (
            SELECT  dd.date,
                    fp.close,
                    MAX(fp.close) OVER (
                        PARTITION BY ds.stock_id
                        ORDER BY dd.date
                        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
                    ) AS running_max
            FROM    fact_prices fp
            JOIN    dim_stock   ds ON ds.stock_id = fp.stock_id
            JOIN    dim_date    dd ON dd.date_id  = fp.date_id
            WHERE   ds.ticker = :ticker
              AND   dd.date BETWEEN :start AND :end
        )
        SELECT  date,
                close,
                running_max,
                (close - running_max) / running_max * 100 AS drawdown_pct
        FROM    prices
        ORDER BY date
    """
    return _q(sql, ticker=ticker, start=start, end=end)


# ── OLAP: SECTOR PERFORMANCE ──────────────────────────────────────────────────

def get_sector_performance(start: str, end: str) -> pd.DataFrame:
    """OLAP roll-up: average return per sector."""
    sql = """
        SELECT  ds.sector,
                COUNT(DISTINCT ds.ticker)   AS num_stocks,
                AVG(fp.daily_return)        AS avg_daily_return,
                SUM(fp.daily_return)        AS total_return_sum,
                MAX(fp.daily_return)        AS best_single_day,
                MIN(fp.daily_return)        AS worst_single_day
        FROM    fact_prices fp
        JOIN    dim_stock   ds ON ds.stock_id = fp.stock_id
        JOIN    dim_date    dd ON dd.date_id  = fp.date_id
        WHERE   dd.date BETWEEN :start AND :end
          AND   ds.is_benchmark = 0
        GROUP BY ds.sector
        ORDER BY avg_daily_return DESC
    """
    return _q(sql, start=start, end=end)


# ── LOADED TICKERS ────────────────────────────────────────────────────────────

def get_loaded_tickers() -> list[str]:
    """Return all tickers currently in the DB."""
    sql = "SELECT ticker FROM dim_stock ORDER BY ticker"
    df = _q(sql)
    return df["ticker"].tolist() if not df.empty else []


def delete_ticker(ticker: str) -> None:
    """Remove a ticker and its price history from the DB."""
    with ENGINE.begin() as conn:
        row = conn.execute(
            text("SELECT stock_id, is_benchmark FROM dim_stock WHERE ticker = :ticker"),
            {"ticker": ticker},
        ).fetchone()
        if not row or row[1]:
            return
        conn.execute(
            text("DELETE FROM fact_prices WHERE stock_id = :stock_id"),
            {"stock_id": row[0]},
        )
        conn.execute(
            text("DELETE FROM dim_stock WHERE stock_id = :stock_id"),
            {"stock_id": row[0]},
        )


def get_stock_info(ticker: str) -> dict:
    sql = "SELECT * FROM dim_stock WHERE ticker = :ticker"
    df = _q(sql, ticker=ticker)
    return df.iloc[0].to_dict() if not df.empty else {}