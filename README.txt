============================================================
  FINANCIAL MARKET ALPHA TRACKER
  A Data Engineering & Analytics Web Application
============================================================

OVERVIEW
--------
Financial Market Alpha Tracker is an interactive web application
that helps investors identify stocks genuinely outperforming the
market — not just riding the overall market wave. It combines
real-time data fetching, ETL pipelines, dimensional modeling,
and advanced SQL analytics into a single dashboard.

Built as part of a Data Engineering lab project covering:
  - Lab 3: Advanced SQL (window functions, CTEs, aggregations)
  - Lab 6: ETL Pipelines (Extract, Transform, Load)
  - Lab 7: Dimensional Modeling & OLAP (star schema)


WHAT IT DOES
------------
  - Fetches real stock price data from Yahoo Finance
  - Runs an ETL pipeline to clean and store data in a star schema
  - Calculates Alpha (how much a stock beats/loses to a benchmark)
  - Ranks stocks by outperformance against S&P 500, NASDAQ, or NIFTY 50
  - Shows moving averages (MA20, MA50) using SQL window functions
  - Analyzes drawdown risk (peak-to-trough loss)
  - Provides sector-level OLAP roll-up performance
  - Generates rule-based AI insights from the data


PROJECT STRUCTURE
-----------------
  financial_alpha_tracker/
  │
  ├── app.py            → Streamlit web app (all UI and interaction)
  ├── etl.py            → ETL pipeline (Extract, Transform, Load)
  ├── analytics.py      → SQL analytics engine (window functions, CTEs, OLAP)
  ├── database.py       → Star schema models (SQLAlchemy + SQLite)
  ├── requirements.txt  → Python dependencies
  └── README.txt        → This file


DATABASE SCHEMA (Star Schema)
------------------------------
  FACT TABLE:
    fact_prices       → price_id, stock_id, date_id, open, high,
                        low, close, volume, daily_return

  DIMENSION TABLES:
    dim_stock         → stock_id, ticker, company, sector,
                        industry, country, is_benchmark
    dim_date          → date_id, date, year, month, quarter,
                        week, day_of_week


ETL PIPELINE
------------
  EXTRACT   → Pulls OHLCV data from Yahoo Finance using yfinance
  TRANSFORM → Cleans data, computes daily % returns using pandas
  LOAD      → Inserts into SQLite star schema via SQLAlchemy
              Handles duplicates gracefully with upsert logic


SQL CONCEPTS USED (Lab 3)
--------------------------
  - Window Functions : MA20, MA50, running max for drawdown
  - CTEs             : Alpha calculation, excess return analysis
  - Aggregations     : Sector-level OLAP roll-up
  - JOINs            : fact_prices ↔ dim_stock ↔ dim_date
  - Ranking          : Stocks sorted by cumulative alpha


SETUP & INSTALLATION
--------------------
  Prerequisites:
    - Python 3.9 or higher
    - pip

  Step 1: Clone or download the project folder

  Step 2: Create and activate a virtual environment
    python -m venv venv

    On Mac/Linux:
      source venv/bin/activate

    On Windows:
      venv\Scripts\activate

  Step 3: Install dependencies
    pip install -r requirements.txt

  Step 4: Run the app
    streamlit run app.py

  Step 5: Open in browser
    http://localhost:8501


HOW TO USE
----------
  1. Type a stock ticker in the sidebar (e.g. AAPL, TSLA, NVDA)
  2. Click Add — it appears as a removable pill
  3. Select a benchmark index (S&P 500 / NASDAQ / NIFTY 50)
  4. Choose a date range using presets (1M, 3M, 6M, 1Y, 3Y)
     or set custom From/To dates
  5. Click "Analyze Stocks" — ETL runs and data loads
  6. Explore the 4 tabs:

     🏆 Rankings  → Alpha scores, top performers, cumulative return chart
     📊 Performance → Price chart, moving averages, return distribution
     ⚠️  Risk       → Drawdown history, peak vs actual price
     🏢 Sectors    → Sector-level OLAP performance breakdown


SUPPORTED TICKERS
-----------------
  Any valid Yahoo Finance ticker symbol:
    US Stocks   : AAPL, MSFT, GOOGL, AMZN, TSLA, NVDA, META ...
    Indian NSE  : RELIANCE.NS, TCS.NS, INFY.NS, HDFCBANK.NS ...
    Indices     : ^GSPC (S&P 500), ^IXIC (NASDAQ), ^NSEI (NIFTY 50)
    Crypto      : BTC-USD, ETH-USD


BENCHMARKS AVAILABLE
--------------------
  S&P 500   → ^GSPC  (US large cap benchmark)
  NASDAQ    → ^IXIC  (US tech-heavy benchmark)
  NIFTY 50  → ^NSEI  (Indian market benchmark)


KEY METRICS EXPLAINED
---------------------
  Alpha       : Stock cumulative return MINUS benchmark return.
                Positive = genuinely beating the market.
                Negative = underperforming even if stock went up.

  MA20        : 20-day moving average — short-term price trend.
  MA50        : 50-day moving average — medium-term price trend.

  Drawdown    : % drop from the stock's running peak price.
                -30% means you'd have lost 30% from the highest point.

  Volatility  : Standard deviation of daily returns.
                Higher σ = more unpredictable price swings.


TECH STACK
----------
  Language    : Python 3.9+
  Web App     : Streamlit
  Data Fetch  : yfinance (Yahoo Finance API)
  Data Manip  : pandas
  Database    : SQLite via SQLAlchemy ORM
  Charts      : Plotly (interactive)
  Schema      : Star schema (dimensional modeling)


DEPENDENCIES
------------
  streamlit >= 1.32.0
  yfinance  >= 0.2.36
  pandas    >= 2.0.0
  sqlalchemy>= 2.0.0
  plotly    >= 5.18.0


NOTES
-----
  - Data is stored locally in alpha_tracker.db (SQLite)
  - First fetch may take 10-30 seconds depending on
    number of tickers and date range
  - Internet connection required for data fetching
  - All subsequent analyses run offline from local DB


============================================================

============================================================