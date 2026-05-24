"""
Lab 6: ETL Pipeline
Extract  → yfinance API
Transform → pandas (clean, compute returns, map to schema)
Load      → SQLAlchemy into star schema
"""

import yfinance as yf
import pandas as pd
from datetime import date, timedelta
from sqlalchemy import text
from database import init_db, get_session, DimStock, DimDate, FactPrice


# ── EXTRACT ──────────────────────────────────────────────────────────────────

def extract(tickers: list[str], start: str, end: str) -> dict[str, pd.DataFrame]:
    """Download OHLCV data from Yahoo Finance."""
    raw = {}
    for ticker in tickers:
        try:
            df = yf.download(ticker, start=start, end=end, progress=False, auto_adjust=True)
            if not df.empty:
                df.columns = [c[0].lower() if isinstance(c, tuple) else c.lower() for c in df.columns]
                raw[ticker] = df
        except Exception as e:
            print(f"[ETL] Failed to fetch {ticker}: {e}")
    return raw


def get_stock_meta(ticker: str) -> dict:
    """Fetch company metadata from yfinance."""
    try:
        info = yf.Ticker(ticker).info
        return {
            "company":  info.get("longName", ticker),
            "sector":   info.get("sector", "Unknown"),
            "industry": info.get("industry", "Unknown"),
            "country":  info.get("country", "Unknown"),
        }
    except Exception:
        return {"company": ticker, "sector": "Unknown", "industry": "Unknown", "country": "Unknown"}


# ── TRANSFORM ────────────────────────────────────────────────────────────────

def transform(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Clean data and compute daily returns."""
    clean = {}
    for ticker, df in raw.items():
        df = df.copy()
        df.index = pd.to_datetime(df.index)
        df = df.dropna(subset=["close"])
        df["daily_return"] = df["close"].pct_change() * 100   # % return
        df = df.dropna(subset=["daily_return"])
        clean[ticker] = df
    return clean


# ── LOAD ─────────────────────────────────────────────────────────────────────

def _upsert_dim_stock(session, ticker: str, is_benchmark: bool = False) -> int:
    from sqlalchemy.exc import IntegrityError
    existing = session.query(DimStock).filter_by(ticker=ticker).first()
    if existing:
        return existing.stock_id
    meta = get_stock_meta(ticker)
    stock = DimStock(
        ticker=ticker,
        company=meta["company"],
        sector=meta["sector"],
        industry=meta["industry"],
        country=meta["country"],
        is_benchmark=is_benchmark,
    )
    try:
        session.add(stock)
        session.flush()
        return stock.stock_id
    except IntegrityError:
        session.rollback()
        existing = session.query(DimStock).filter_by(ticker=ticker).first()
        return existing.stock_id


def _upsert_dim_date(session, d: date) -> int:
    from sqlalchemy.exc import IntegrityError
    existing = session.query(DimDate).filter_by(date=d).first()
    if existing:
        return existing.date_id
    pd_d = pd.Timestamp(d)
    dim = DimDate(
        date=d,
        year=pd_d.year,
        month=pd_d.month,
        quarter=pd_d.quarter,
        week=int(pd_d.strftime("%W")),
        day_of_week=pd_d.dayofweek,
    )
    try:
        session.add(dim)
        session.flush()
        return dim.date_id
    except IntegrityError:
        session.rollback()
        existing = session.query(DimDate).filter_by(date=d).first()
        return existing.date_id


def load(clean: dict[str, pd.DataFrame], benchmarks: list[str] = None):
    """Load transformed data into the star schema."""
    benchmarks = benchmarks or []
    session = get_session()
    try:
        for ticker, df in clean.items():
            is_bench = ticker in benchmarks
            stock_id = _upsert_dim_stock(session, ticker, is_bench)

            # Remove already loaded rows for this ticker+date range
            loaded_dates = {
                r[0] for r in session.query(DimDate.date)
                .join(FactPrice, FactPrice.date_id == DimDate.date_id)
                .filter(FactPrice.stock_id == stock_id)
                .all()
            }

            rows = []
            for ts, row in df.iterrows():
                d = ts.date()
                if d in loaded_dates:
                    continue
                date_id = _upsert_dim_date(session, d)
                rows.append(FactPrice(
                    stock_id=stock_id,
                    date_id=date_id,
                    open=float(row.get("open", 0) or 0),
                    high=float(row.get("high", 0) or 0),
                    low=float(row.get("low", 0) or 0),
                    close=float(row["close"]),
                    volume=float(row.get("volume", 0) or 0),
                    daily_return=float(row["daily_return"]),
                ))
            session.bulk_save_objects(rows)
            session.commit()
            print(f"[ETL] Loaded {len(rows)} rows for {ticker}")
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()


# ── ORCHESTRATE ───────────────────────────────────────────────────────────────

def run_etl(tickers: list[str], benchmarks: list[str], start: str, end: str):
    """Full ETL run."""
    init_db()
    all_tickers = list(set(tickers + benchmarks))
    print(f"[ETL] Extracting {all_tickers} from {start} to {end}...")
    raw = extract(all_tickers, start, end)
    clean = transform(raw)
    load(clean, benchmarks=benchmarks)
    print("[ETL] Done.")