"""
Financial Market Alpha Tracker — Premium UI
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import date, timedelta
from html import escape
import sys, os

sys.path.insert(0, os.path.dirname(__file__))
from database import init_db
from etl import extract, transform, load
from analytics import (
    get_cumulative_return, get_moving_averages, get_price_series, get_alpha,
    rank_stocks_by_alpha, get_drawdown, get_sector_performance,
    get_loaded_tickers, get_stock_info, delete_ticker,
)

# ── PAGE CONFIG ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Alpha Tracker",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── PREMIUM CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=Inter:wght@300;400;500;600&family=Outfit:wght@400;600;700;800&display=swap');

* { box-sizing: border-box; }
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* ── Background ── */
.stApp {
    background: radial-gradient(1200px 600px at 10% -10%, rgba(99,102,241,0.18), transparent 60%),
                radial-gradient(900px 500px at 90% 10%, rgba(14,165,233,0.12), transparent 55%),
                #07090f;
    color: #e5e7eb;
}
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, rgba(10,14,24,0.96), rgba(9,12,20,0.9)) !important;
    border-right: 1px solid #1a2035 !important;
    backdrop-filter: blur(16px) saturate(120%);
}

/* ── Hide default streamlit chrome ── */
#MainMenu, footer, header { visibility: hidden; }
.block-container { padding: 2rem 2.5rem 2rem 2.5rem !important; max-width: 100% !important; }

/* ── Sidebar styling ── */
section[data-testid="stSidebar"] .block-container { padding: 1.5rem 1.2rem !important; }

/* ── Logo / Brand ── */
.brand {
    display: flex; align-items: center; gap: 10px;
    margin-bottom: 28px;
}
.brand-icon {
    width: 36px; height: 36px; border-radius: 10px;
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    display: flex; align-items: center; justify-content: center;
    font-size: 18px;
}
.brand-name {
    font-family: 'Syne', sans-serif;
    font-size: 1.15rem; font-weight: 800;
    color: #fff; letter-spacing: -0.02em;
}
.brand-sub { font-size: 0.65rem; color: #475569; letter-spacing: 0.08em; text-transform: uppercase; }

/* ── Sidebar section labels ── */
.sidebar-label {
    font-size: 0.62rem; font-weight: 600; letter-spacing: 0.12em;
    text-transform: uppercase; color: #475569;
    margin: 20px 0 8px 0;
}

/* ── Loaded ticker pills ── */
.ticker-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.ticker-pill {
    background: #131929; border: 1px solid rgba(99,102,241,0.3);
    border-radius: 8px; padding: 5px 10px;
    font-size: 0.72rem; font-weight: 700; color: #c7d2fe;
    font-family: 'Outfit', sans-serif;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.04), 0 4px 14px rgba(0,0,0,0.18);
}
.ticker-editor { display: flex; flex-direction: column; gap: 6px; margin: 8px 0 14px 0; }
.ticker-pill-row { display: flex; align-items: center; gap: 6px; margin-bottom: 5px; }
.ticker-pill-row .ticker-pill { flex: 1; text-align: center; }
.preset-row { display: flex; gap: 6px; margin: 6px 0 12px 0; flex-wrap: wrap; }
.preset-pill {
    display: inline-flex; align-items: center; justify-content: center;
    border-radius: 20px; padding: 4px 12px;
    font-size: 0.75rem; font-weight: 700; font-family: 'Outfit', sans-serif;
    text-decoration: none !important; color: #94a3b8 !important;
    background: #131929; border: 1px solid rgba(99,102,241,0.2);
    transition: all 0.2s ease;
}
.preset-pill:hover { color: #fff !important; border-color: rgba(99,102,241,0.55); transform: translateY(-1px); }
.preset-pill.active {
    background: #6366f1; color: #fff !important;
    box-shadow: 0 6px 18px rgba(99,102,241,0.35);
}

/* ── Page header ── */
.page-header { margin-bottom: 28px; }
.page-title {
    font-family: 'Syne', sans-serif;
    font-size: 1.9rem; font-weight: 800;
    color: #fff; letter-spacing: -0.03em;
    line-height: 1.1;
}
.page-subtitle { font-size: 0.85rem; color: #475569; margin-top: 4px; }

/* ── Stat cards (top row) ── */
.stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 24px; }
.stat-card {
    background: linear-gradient(180deg, rgba(18,26,40,0.85), rgba(12,18,30,0.75));
    border: 1px solid rgba(99,102,241,0.18);
    border-radius: 16px;
    padding: 18px 20px;
    position: relative; overflow: hidden;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    backdrop-filter: blur(16px) saturate(130%);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.stat-card:hover {
    transform: translateY(-3px);
    border-color: rgba(99,102,241,0.3);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px rgba(99,102,241,0.08);
}
.stat-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
}
.stat-card.green::before  { background: linear-gradient(90deg, #22c55e, transparent); }
.stat-card.red::before    { background: linear-gradient(90deg, #ef4444, transparent); }
.stat-card.blue::before   { background: linear-gradient(90deg, #6366f1, transparent); }
.stat-card.purple::before { background: linear-gradient(90deg, #a855f7, transparent); }
.stat-card.amber::before  { background: linear-gradient(90deg, #f59e0b, transparent); }

.stat-label { font-size: 0.68rem; font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; color: #8b97b3; margin-bottom: 10px; }
.stat-value { font-family: 'Syne', sans-serif; font-size: 1.6rem; font-weight: 800; line-height: 1; }
.stat-value.green  { color: #22c55e; }
.stat-value.red    { color: #ef4444; }
.stat-value.blue   { color: #818cf8; }
.stat-value.white  { color: #f1f5f9; }
.stat-value.amber  { color: #fbbf24; }
.stat-badge { display: inline-flex; align-items: center; gap: 4px; margin-top: 8px; font-size: 0.7rem; font-weight: 500; }
.badge-up   { color: #22c55e; } .badge-down { color: #ef4444; }

/* ── Section headers ── */
.sec-header {
    display: flex; align-items: center; gap: 10px;
    margin: 28px 0 16px 0;
}
.sec-header-line { flex: 1; height: 1px; background: #202842; }
.sec-header-text {
    font-size: 0.68rem; font-weight: 600; letter-spacing: 0.12em;
    text-transform: uppercase; color: #8b97b3; white-space: nowrap;
}

/* ── Rank cards ── */
.rank-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-bottom: 20px; }
.rank-card {
    background: linear-gradient(180deg, rgba(18,26,40,0.85), rgba(12,18,30,0.75)); border: 1px solid rgba(99,102,241,0.18);
    border-radius: 16px; padding: 20px;
    display: flex; align-items: center; gap: 16px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    backdrop-filter: blur(16px) saturate(130%);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.rank-card:hover {
    transform: translateY(-3px);
    border-color: rgba(99,102,241,0.3);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px rgba(99,102,241,0.08);
}
.rank-badge {
    width: 42px; height: 42px; border-radius: 12px;
    display: flex; align-items: center; justify-content: center;
    font-family: 'Syne', sans-serif; font-size: 1rem; font-weight: 800;
    flex-shrink: 0;
}
.rank-badge.gold   { background: rgba(251,191,36,0.15); color: #fbbf24; border: 1px solid rgba(251,191,36,0.3); }
.rank-badge.silver { background: rgba(148,163,184,0.15); color: #94a3b8; border: 1px solid rgba(148,163,184,0.3); }
.rank-badge.bronze { background: rgba(180,83,9,0.15); color: #d97706; border: 1px solid rgba(180,83,9,0.3); }
.rank-badge.other  { background: rgba(99,102,241,0.1); color: #818cf8; border: 1px solid rgba(99,102,241,0.2); }
.rank-info { flex: 1; min-width: 0; }
.rank-ticker { font-family: 'Syne', sans-serif; font-size: 1.1rem; font-weight: 800; color: #f1f5f9; }
.rank-sector { font-size: 0.68rem; color: #9aa5c1; margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.rank-alpha { text-align: right; flex-shrink: 0; }
.rank-alpha-val { font-family: 'Syne', sans-serif; font-size: 1.05rem; font-weight: 700; }
.rank-alpha-label { font-size: 0.63rem; color: #9aa5c1; margin-top: 2px; }
.rank-vol { font-size: 0.65rem; color: #9aa5c1; margin-top: 5px; }
.stock-logo {
    width: 36px; height: 36px; border-radius: 10px;
    object-fit: cover; flex-shrink: 0;
    background: #131929; border: 1px solid rgba(99,102,241,0.18);
}
.stock-logo-fallback {
    width: 36px; height: 36px; border-radius: 50%;
    display: inline-flex; align-items: center; justify-content: center;
    background: linear-gradient(135deg, #6366f1, #a855f7);
    color: #fff; font-weight: 800; font-family: 'Outfit', sans-serif;
    flex-shrink: 0;
}
.company-card-row { display: flex; align-items: center; gap: 12px; }

/* ── Info tooltip ── */
.info-box {
    background: linear-gradient(180deg, rgba(18,26,40,0.85), rgba(12,18,30,0.75)); border: 1px solid rgba(99,102,241,0.2);
    border-left: 3px solid #6366f1;
    border-radius: 16px; padding: 14px 18px;
    font-size: 0.8rem; color: #b5bfd3; line-height: 1.6;
    margin-bottom: 20px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    backdrop-filter: blur(16px) saturate(130%);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.info-box:hover {
    transform: translateY(-3px);
    border-color: rgba(99,102,241,0.3);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px rgba(99,102,241,0.08);
}
.info-box strong { color: #d7dcf3; }
.quick-insights {
    background: linear-gradient(180deg, rgba(17,23,36,0.9), rgba(12,18,30,0.8)); border-left: 3px solid #6366f1;
    border-radius: 12px; padding: 18px 20px;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    backdrop-filter: blur(16px) saturate(130%);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
    margin: 8px 0 22px 0;
}
.quick-insights:hover {
    transform: translateY(-3px);
    border-color: rgba(99,102,241,0.3);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px rgba(99,102,241,0.08);
}
.quick-insight-line { margin-bottom: 8px; font-size: 0.85rem; color: #c2cbdf; }
.quick-insight-line:last-child { margin-bottom: 0; }

/* ── Welcome screen ── */
.welcome-wrap { text-align: center; padding: 80px 40px; }
.welcome-icon { font-size: 3.5rem; margin-bottom: 20px; }
.welcome-title { font-family: 'Syne', sans-serif; font-size: 2rem; font-weight: 800; color: #fff; margin-bottom: 10px; }
.welcome-sub { font-size: 0.9rem; color: #aab4c8; max-width: 420px; margin: 0 auto 30px auto; line-height: 1.7; }
.steps { display: flex; gap: 20px; justify-content: center; flex-wrap: wrap; margin-top: 30px; }
.step {
    background: linear-gradient(180deg, rgba(18,26,40,0.85), rgba(12,18,30,0.75));
    border: 1px solid rgba(99,102,241,0.2); border-radius: 16px; padding: 18px 22px;
    max-width: 200px; text-align: left;
    box-shadow: 0 10px 30px rgba(0,0,0,0.35);
    backdrop-filter: blur(16px) saturate(130%);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.step:hover {
    transform: translateY(-3px);
    border-color: rgba(99,102,241,0.3);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4), 0 0 0 1px rgba(99,102,241,0.08);
}
.step-num { font-family: 'Syne', sans-serif; font-size: 0.7rem; color: #6366f1; font-weight: 700; margin-bottom: 6px; letter-spacing: 0.1em; }
.step-text { font-size: 0.8rem; color: #c2cbdf; line-height: 1.5; }

/* ── Streamlit overrides ── */
div[data-testid="stTabs"] button {
    font-family: 'Inter', sans-serif !important;
    font-size: 0.8rem !important; font-weight: 500 !important;
    color: #475569 !important; padding: 8px 16px !important;
}
div[data-testid="stTabs"] button[aria-selected="true"] {
    color: #818cf8 !important; border-bottom-color: #6366f1 !important;
}
div[data-testid="stSelectbox"] label,
div[data-testid="stTextInput"] label,
div[data-testid="stDateInput"] label {
    font-size: 0.72rem !important; font-weight: 600 !important;
    color: #9aa5c1 !important; text-transform: uppercase !important;
    letter-spacing: 0.08em !important;
}
div[data-testid="stSelectbox"] > div > div,
div[data-testid="stTextInput"] > div > div > input {
    background: rgba(19,25,41,0.85) !important; border: 1px solid rgba(99,102,241,0.25) !important;
    border-radius: 10px !important; color: #e8edf7 !important;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.03);
}
div[data-testid="stDateInput"] input {
    background: rgba(19,25,41,0.85) !important; border: 1px solid rgba(99,102,241,0.25) !important;
    color: #e8edf7 !important; border-radius: 10px !important;
    box-shadow: inset 0 1px 0 rgba(255,255,255,0.03);
}
.stButton > button {
    border-radius: 10px !important; font-weight: 600 !important;
    font-size: 0.82rem !important; transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1) !important;
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #6366f1, #8b5cf6) !important;
    border: none !important; color: white !important;
    padding: 0.85rem 1rem !important;
    box-shadow: 0 6px 28px rgba(99,102,241,0.5) !important;
}
.stButton > button[kind="primary"]:hover {
    opacity: 0.96;
    transform: translateY(-2px);
    box-shadow: 0 10px 34px rgba(99,102,241,0.58) !important;
}
section[data-testid="stSidebar"] .stButton > button:not([kind="primary"]) {
    min-height: 30px !important;
    padding: 0.25rem 0.6rem !important;
    border-radius: 20px !important;
    background: rgba(19,25,41,0.9) !important;
    border: 1px solid rgba(99,102,241,0.35) !important;
    color: #e3e8f7 !important;
    font-family: 'Outfit', sans-serif !important;
    line-height: 1 !important;
}
section[data-testid="stSidebar"] .stButton > button:not([kind="primary"]):hover {
    background: rgba(99,102,241,0.18) !important;
    border-color: rgba(99,102,241,0.5) !important;
}
.kpi {
    border-radius: 16px;
    box-shadow: 0 4px 24px rgba(0,0,0,0.3);
    backdrop-filter: blur(12px);
    transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}
.kpi:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
    border-color: rgba(99,102,241,0.3);
}

div[data-testid="stDataFrame"] {
    border-radius: 12px !important;
    overflow: hidden;
    border: 1px solid rgba(99,102,241,0.18);
    background: linear-gradient(180deg, rgba(14,20,32,0.9), rgba(12,18,30,0.8));
    backdrop-filter: blur(14px) saturate(130%);
}
div[data-testid="stDataFrame"] thead tr th {
    background: rgba(11,18,32,0.98) !important;
    color: #e2e8f7 !important;
    border-bottom: 1px solid rgba(99,102,241,0.2) !important;
    font-weight: 700 !important;
}
div[data-testid="stDataFrame"] tbody tr td {
    background: rgba(15,22,35,0.92) !important;
    color: #e8edf7 !important;
    border-bottom: 1px solid rgba(99,102,241,0.12) !important;
}
div[data-testid="stDataFrame"] tbody tr:hover td {
    background: rgba(24,32,48,0.92) !important;
}
</style>
""", unsafe_allow_html=True)

# ── HELPERS ───────────────────────────────────────────────────────────────────
PLOT_THEME = dict(
    template="plotly_dark",
    paper_bgcolor="#07090f",
    plot_bgcolor="#0f1623",
    font=dict(family="Inter", color="#94a3b8", size=11),
    margin=dict(l=10, r=10, t=40, b=10),
    xaxis=dict(gridcolor="#1a2035", linecolor="#1a2035", showgrid=True),
    yaxis=dict(gridcolor="#1a2035", linecolor="#1a2035", showgrid=True),
    legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="#1a2035"),
)

def section_header(text):
    st.markdown(f"""
    <div class="sec-header">
        <span class="sec-header-text">{text}</span>
        <div class="sec-header-line"></div>
    </div>""", unsafe_allow_html=True)

def badge_cls(rank):
    return ["gold", "silver", "bronze"][rank - 1] if rank <= 3 else "other"

def clean_ticker_symbols(raw):
    if not raw:
        return []
    tokens = raw.replace(",", " ").split()
    cleaned = []
    for token in tokens:
        symbol = "".join(ch for ch in token.upper() if ch.isalnum() or ch in ".-^")
        if symbol and symbol not in cleaned:
            cleaned.append(symbol)
    return cleaned

def add_ticker_input():
    pending = st.session_state.setdefault("pending_tickers", [])
    existing = st.session_state.get("tickers", [])
    for symbol in clean_ticker_symbols(st.session_state.get("ticker_input", "")):
        if symbol not in existing and symbol not in pending:
            pending.append(symbol)
    st.session_state["ticker_input"] = ""
    st.rerun()

def remove_db_ticker(ticker):
    delete_ticker(ticker)
    loaded = get_loaded_tickers()
    st.session_state["tickers"] = [t for t in loaded if t not in BENCHMARKS.values()]
    st.session_state["pending_tickers"] = [t for t in st.session_state.get("pending_tickers", []) if t != ticker]
    st.rerun()

def logo_html(ticker):
    safe_ticker = escape(str(ticker).upper())
    initial = escape(safe_ticker[:1] or "?")
    fallback = f"<div class=&quot;stock-logo-fallback&quot;>{initial}</div>"
    return (
        f'<img class="stock-logo" src="https://financialmodelingprep.com/image-stock/{safe_ticker}.png" '
        f'alt="{safe_ticker} logo" onerror="this.onerror=null;this.outerHTML=\'{fallback}\';">'
    )

DATE_PRESETS = {"1M": 30, "3M": 90, "6M": 182, "1Y": 365, "3Y": 1095}

def apply_date_preset(label):
    today = date.today()
    st.session_state["active_date_preset"] = label
    st.session_state["end_date"] = today
    st.session_state["start_date"] = today - timedelta(days=DATE_PRESETS[label])

# ── INIT ──────────────────────────────────────────────────────────────────────
init_db()
BENCHMARKS = {"S&P 500": "^GSPC", "NASDAQ": "^IXIC", "NIFTY 50": "^NSEI"}

loaded = get_loaded_tickers()
st.session_state["tickers"] = [t for t in loaded if t not in BENCHMARKS.values()]
st.session_state.setdefault("pending_tickers", [])
if "active_date_preset" not in st.session_state:
    apply_date_preset("1Y")

preset_from_query = st.query_params.get("preset")
if isinstance(preset_from_query, list):
    preset_from_query = preset_from_query[0] if preset_from_query else None
if preset_from_query in DATE_PRESETS:
    apply_date_preset(preset_from_query)
    st.query_params.clear()

# ── SIDEBAR ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div class="brand">
        <div class="brand-icon">📈</div>
        <div>
            <div class="brand-name">AlphaTracker</div>
            <div class="brand-sub">Market Intelligence</div>
        </div>
    </div>""", unsafe_allow_html=True)

    st.markdown('<div class="sidebar-label">Add Stocks</div>', unsafe_allow_html=True)
    input_col, add_col = st.columns([0.72, 0.28])
    with input_col:
        st.text_input(
            "",
            placeholder="e.g. AAPL",
            key="ticker_input",
            label_visibility="collapsed",
            on_change=add_ticker_input,
        )
    with add_col:
        st.button("Add", use_container_width=True, on_click=add_ticker_input)

    if st.session_state["tickers"]:
        st.markdown('<div class="ticker-editor">', unsafe_allow_html=True)
        for ticker in st.session_state["tickers"]:
            pill_col, remove_col = st.columns([0.78, 0.22])
            with pill_col:
                st.markdown(f'<div class="ticker-pill">{escape(ticker)}</div>', unsafe_allow_html=True)
            with remove_col:
                st.button("✕", key=f"remove_{ticker}", on_click=remove_db_ticker, args=(ticker,))
        st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.markdown('<span style="font-size:0.75rem;color:#334155">Add tickers to analyze</span>', unsafe_allow_html=True)

    st.markdown('<div class="sidebar-label">Benchmark Index</div>', unsafe_allow_html=True)
    bench_label = st.selectbox("", list(BENCHMARKS.keys()), label_visibility="collapsed")
    benchmark = BENCHMARKS[bench_label]

    st.markdown('<div class="sidebar-label">Date Range</div>', unsafe_allow_html=True)
    preset_links = "".join(
        f'<a class="preset-pill {"active" if st.session_state.get("active_date_preset") == label else ""}" href="?preset={label}">{label}</a>'
        for label in DATE_PRESETS
    )
    st.markdown(f'<div class="preset-row">{preset_links}</div>', unsafe_allow_html=True)
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input("From", key="start_date")
    with col2:
        end_date = st.date_input("To", key="end_date")

    matched_preset = next(
        (
            label
            for label, days in DATE_PRESETS.items()
            if st.session_state["end_date"] == date.today()
            and st.session_state["start_date"] == date.today() - timedelta(days=days)
        ),
        None,
    )
    st.session_state["active_date_preset"] = matched_preset

    st.markdown("<div style='margin-top:16px'></div>", unsafe_allow_html=True)
    fetch_btn = st.button("🚀  Analyze Stocks", use_container_width=True, type="primary")

    st.markdown("""
    <div style="margin-top:auto;padding-top:30px;border-top:1px solid #1a2035;margin-top:30px">
        <div style="font-size:0.65rem;color:#334155;line-height:1.8">
            📊 Data via Yahoo Finance<br>
            🗄️ SQLite star schema<br>
            ⚙️ ETL + SQL window functions
        </div>
    </div>""", unsafe_allow_html=True)

# ── ETL TRIGGER ───────────────────────────────────────────────────────────────
stock_refresh_list = st.session_state.get("tickers", [])
pending_tickers = st.session_state.get("pending_tickers", [])

if fetch_btn and (pending_tickers or stock_refresh_list):
    tickers_to_fetch = pending_tickers if pending_tickers else stock_refresh_list
    progress_bar = st.progress(0)
    status_text = st.empty()
    try:
        all_tickers = sorted(set(tickers_to_fetch + [benchmark]))

        status_text.markdown("📡 Fetching data from Yahoo Finance...")
        progress_bar.progress(0.33)
        raw = extract(all_tickers, str(start_date), str(end_date))

        status_text.markdown("🔄 Running ETL pipeline...")
        progress_bar.progress(0.66)
        clean = transform(raw)
        load(clean, benchmarks=[benchmark])

        status_text.markdown("📊 Calculating alpha metrics...")
        progress_bar.progress(0.90)
        rank_stocks_by_alpha(tickers_to_fetch, benchmark, str(start_date), str(end_date))

        status_text.markdown("✅ Analysis complete!")
        progress_bar.progress(1.0)
        loaded = get_loaded_tickers()
        st.session_state["tickers"] = [t for t in loaded if t not in BENCHMARKS.values()]
        st.session_state["pending_tickers"] = []
        st.success(f"✓ Data loaded for: {', '.join(tickers_to_fetch)}")
        st.rerun()
    except Exception as e:
        st.error(f"ETL error: {e}")
    finally:
        progress_bar.empty()
        status_text.empty()
elif fetch_btn:
    st.warning("Add at least one ticker before analyzing.")

stock_tickers = st.session_state.get("tickers", [])
start_str = str(start_date)
end_str   = str(end_date)

# ── WELCOME SCREEN ────────────────────────────────────────────────────────────
if not stock_tickers:
    st.markdown("""
    <div class="welcome-wrap">
        <div class="welcome-icon">📈</div>
        <div class="welcome-title">Financial Alpha Tracker</div>
        <div class="welcome-sub">
            Discover which stocks are genuinely outperforming the market —
            not just riding the wave. Powered by real data, SQL analytics, and ETL pipelines.
        </div>
        <div class="steps">
            <div class="step">
                <div class="step-num">STEP 01</div>
                <div class="step-text">Type ticker symbols in the sidebar (e.g. AAPL, TSLA)</div>
            </div>
            <div class="step">
                <div class="step-num">STEP 02</div>
                <div class="step-text">Choose a benchmark index and date range</div>
            </div>
            <div class="step">
                <div class="step-num">STEP 03</div>
                <div class="step-text">Click Analyze Stocks to run the ETL pipeline</div>
            </div>
            <div class="step">
                <div class="step-num">STEP 04</div>
                <div class="step-text">Explore rankings, charts, drawdowns & sector views</div>
            </div>
        </div>
    </div>""", unsafe_allow_html=True)
    st.stop()

# ── TABS ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "🏆  Rankings",
    "📊  Performance",
    "⚠️  Risk",
    "🏢  Sectors",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — ALPHA RANKINGS
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown('<div class="page-header"><div class="page-title">Alpha Rankings</div><div class="page-subtitle">Stocks ranked by outperformance vs ' + bench_label + ' over the selected period</div></div>', unsafe_allow_html=True)

    st.markdown("""<div class="info-box">Alpha = stock return minus benchmark return — positive means genuinely beating the market.</div>""", unsafe_allow_html=True)

    rank_df = rank_stocks_by_alpha(stock_tickers, benchmark, start_str, end_str)

    if rank_df.empty:
        st.warning("Not enough data. Try fetching data first.")
    else:
        # ── Top stat cards ──
        bench_c = get_cumulative_return(benchmark, start_str, end_str)
        bench_ret = bench_c["cumulative_return"].iloc[-1] if not bench_c.empty else 0
        best_alpha = rank_df["alpha"].max()
        worst_alpha = rank_df["alpha"].min()
        best_ticker = rank_df.iloc[0]["ticker"]

        st.markdown(f"""
        <div class="stat-grid">
            <div class="stat-card blue">
                <div class="stat-label">Stocks Tracked</div>
                <div class="stat-value blue">{len(rank_df)}</div>
                <div class="stat-badge">vs {bench_label}</div>
            </div>
            <div class="stat-card {'green' if bench_ret >= 0 else 'red'}">
                <div class="stat-label">{bench_label} Return</div>
                <div class="stat-value {'green' if bench_ret >= 0 else 'red'}">{bench_ret:+.1f}%</div>
                <div class="stat-badge">benchmark period</div>
            </div>
            <div class="stat-card green">
                <div class="stat-label">Best Alpha</div>
                <div class="stat-value green">{best_alpha:+.1f}%</div>
                <div class="stat-badge badge-up">▲ {best_ticker}</div>
            </div>
            <div class="stat-card {'red' if worst_alpha < 0 else 'green'}">
                <div class="stat-label">Worst Alpha</div>
                <div class="stat-value {'red' if worst_alpha < 0 else 'green'}">{worst_alpha:+.1f}%</div>
                <div class="stat-badge badge-down">▼ {rank_df.iloc[-1]['ticker']}</div>
            </div>
        </div>""", unsafe_allow_html=True)

        # ── Rank cards ──
        volatility_by_ticker = {}
        for ticker in rank_df["ticker"].tolist():
            vol_df = get_moving_averages(ticker, start_str, end_str)
            vol = vol_df["daily_return"].std() if not vol_df.empty and "daily_return" in vol_df else 0
            volatility_by_ticker[ticker] = 0 if pd.isna(vol) else vol

        section_header("Top Performers")
        cards_html = '<div class="rank-grid">'
        for _, row in rank_df.head(6).iterrows():
            rank = int(row["rank"])
            alpha = row["alpha"]
            color = "#22c55e" if alpha >= 0 else "#ef4444"
            sign  = "+" if alpha >= 0 else ""
            info  = get_stock_info(row["ticker"])
            sector = info.get("sector", "—")
            bc = badge_cls(rank)
            cards_html += f"""
            <div class="rank-card">
                <div class="rank-badge {bc}">#{rank}</div>
                {logo_html(row['ticker'])}
                <div class="rank-info">
                    <div class="rank-ticker">{row['ticker']}</div>
                    <div class="rank-sector">{sector}</div>
                </div>
                <div class="rank-alpha">
                    <div class="rank-alpha-val" style="color:{color}">{sign}{alpha:.1f}%</div>
                    <div class="rank-alpha-label">alpha</div>
                    <div class="rank-vol">σ {volatility_by_ticker.get(row['ticker'], 0):.2f}%</div>
                </div>
            </div>"""
        cards_html += '</div>'
        st.markdown(cards_html, unsafe_allow_html=True)

        # ── Alpha bar chart ──
        section_header("Alpha vs Benchmark — All Stocks")
        colors = ["#22c55e" if v >= 0 else "#ef4444" for v in rank_df["alpha"]]
        fig = go.Figure(go.Bar(
            x=rank_df["ticker"], y=rank_df["alpha"],
            marker_color=colors,
            marker_line_width=0,
            text=[f"{v:+.1f}%" for v in rank_df["alpha"]],
            textposition="outside",
            textfont=dict(size=11, color="#94a3b8"),
        ))
        fig.add_hline(y=0, line_color="#334155", line_dash="dot")
        fig.update_layout(**PLOT_THEME, height=340, yaxis_title="Alpha (%)", showlegend=False,
                          title=dict(text="", x=0))
        fig.update_xaxes(showgrid=False)
        st.plotly_chart(fig, use_container_width=True)

        # ── Cumulative return comparison ──
        section_header("Cumulative Return Race")
        COLORS = ["#6366f1","#22c55e","#f59e0b","#ef4444","#a855f7","#0ea5e9","#ec4899","#14b8a6"]
        fig2 = go.Figure()
        for i, ticker in enumerate(stock_tickers):
            df_c = get_cumulative_return(ticker, start_str, end_str)
            if not df_c.empty:
                fig2.add_trace(go.Scatter(
                    x=df_c["date"], y=df_c["cumulative_return"],
                    name=ticker, mode="lines",
                    line=dict(width=2, color=COLORS[i % len(COLORS)]),
                    hovertemplate=f"<b>{ticker}</b><br>%{{x}}<br>Return: %{{y:.1f}}%<extra></extra>",
                ))
        if not bench_c.empty:
            fig2.add_trace(go.Scatter(
                x=bench_c["date"], y=bench_c["cumulative_return"],
                name=f"{bench_label} (benchmark)", mode="lines",
                line=dict(color="#475569", width=2, dash="dash"),
                hovertemplate=f"<b>{bench_label}</b><br>%{{x}}<br>%{{y:.1f}}%<extra></extra>",
            ))
            bench_last = bench_c.dropna(subset=["cumulative_return"]).iloc[-1]
            fig2.add_annotation(
                x=bench_last["date"],
                y=bench_last["cumulative_return"],
                text=bench_label,
                showarrow=False,
                xanchor="left",
                font=dict(color="#475569", size=10),
                xshift=8,
            )
        fig2.add_hline(y=0, line_color="#1e293b", line_dash="dot")
        fig2.update_layout(**PLOT_THEME, height=420, yaxis_title="Cumulative Return (%)", xaxis_title="")
        st.plotly_chart(fig2, use_container_width=True)

        # ── Full table ──
        section_header("Full Rankings Table")
        display_df = rank_df[["rank","ticker","stock_cumulative_return","bench_cumulative_return","alpha","trading_days"]].copy()
        display_df.columns = ["Rank","Ticker","Stock Return","Benchmark Return","Alpha","Trading Days"]

        def alpha_row_style(row):
            if row["Alpha"] >= 0:
                bg = "background-color: rgba(12, 28, 20, 0.95)"
            else:
                bg = "background-color: rgba(32, 16, 20, 0.95)"
            return [bg] * len(row)

        st.dataframe(
            display_df.style
                .apply(alpha_row_style, axis=1)
                .format({"Stock Return":"{:+.2f}%","Benchmark Return":"{:+.2f}%","Alpha":"{:+.2f}%"})
                .map(lambda v: "color:#22c55e" if v >= 0 else "color:#ef4444", subset=["Alpha"])
                .set_table_styles([
                    {"selector": "table", "props": [("width", "100%"), ("border-collapse", "collapse")]},
                    {"selector": "th", "props": [("background-color", "#0b1220"), ("color", "#cbd5f5"), ("border-bottom", "1px solid #1a2035"), ("font-weight", "700")]},
                    {"selector": "td", "props": [("background-color", "#0f1623"), ("color", "#e2e8f0"), ("border-bottom", "1px solid #131b2b")]},
                ], overwrite=False)
                .set_properties(**{"color":"#e2e8f0"}),
            use_container_width=True, hide_index=True,
        )

        section_header("💡 Quick Insights")
        top_row = rank_df.iloc[0]
        weak_row = rank_df.iloc[-1]
        beating_count = int((rank_df["alpha"] > 0).sum())
        total_count = len(rank_df)
        insights = [
            f"🏆 {top_row['ticker']} leads with {top_row['alpha']:+.1f}% alpha — strongest performer this period",
            f"⚠️ {weak_row['ticker']} is the weakest with {weak_row['alpha']:+.1f}% alpha — consider reviewing",
            f"📈 {beating_count} of {total_count} stocks are beating {bench_label}",
            f"📉 {weak_row['ticker']} has the highest drawdown risk — fetch drawdown tab for details",
        ]
        if beating_count == total_count:
            insights.append(f"🎯 All tracked stocks are outperforming {bench_label} — strong portfolio period")
        insight_lines = "".join(f'<div class="quick-insight-line">{escape(line)}</div>' for line in insights)
        st.markdown(f'<div class="quick-insights">{insight_lines}</div>', unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — STOCK DEEP DIVE
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown('<div class="page-header"><div class="page-title">Stock Deep-Dive</div><div class="page-subtitle">Detailed analysis for individual stocks</div></div>', unsafe_allow_html=True)

    selected = st.selectbox("Select a stock to analyze", stock_tickers, key="deep")
    if selected:
        info       = get_stock_info(selected)
        alpha_data = get_alpha(selected, benchmark, start_str, end_str)
        ma_df      = get_moving_averages(selected, start_str, end_str)
        if not ma_df.empty:
            ma_df["date"] = pd.to_datetime(ma_df["date"])
            missing_ohlc = [col for col in ["open", "high", "low"] if col not in ma_df.columns]
            if missing_ohlc:
                price_df = get_price_series(selected, start_str, end_str)
                if not price_df.empty:
                    price_df["date"] = pd.to_datetime(price_df["date"])
                    ma_df = ma_df.merge(price_df[["date", "open", "high", "low"]], on="date", how="left")

        sr  = alpha_data.get("stock_cumulative_return", 0)
        br  = alpha_data.get("bench_cumulative_return", 0)
        alp = alpha_data.get("alpha", 0)
        days = alpha_data.get("trading_days", 0)

        st.markdown(f"""
        <div class="stat-grid">
            <div class="stat-card blue">
                <div class="stat-label">Company</div>
                <div class="company-card-row">
                    {logo_html(selected)}
                    <div>
                        <div class="stat-value white" style="font-size:1rem;margin-top:4px">{info.get('company', selected)}</div>
                        <div class="stat-badge" style="color:#475569">{info.get('sector','—')}</div>
                    </div>
                </div>
            </div>
            <div class="stat-card {'green' if sr >= 0 else 'red'}">
                <div class="stat-label">Stock Return</div>
                <div class="stat-value {'green' if sr >= 0 else 'red'}">{sr:+.1f}%</div>
                <div class="stat-badge" style="color:#475569">{days} trading days</div>
            </div>
            <div class="stat-card {'green' if alp >= 0 else 'red'}">
                <div class="stat-label">Alpha vs {bench_label}</div>
                <div class="stat-value {'green' if alp >= 0 else 'red'}">{alp:+.1f}%</div>
                <div class="stat-badge {'badge-up' if alp >= 0 else 'badge-down'}">{'▲ Outperforming' if alp >= 0 else '▼ Underperforming'}</div>
            </div>
            <div class="stat-card {'green' if br >= 0 else 'red'}">
                <div class="stat-label">{bench_label} Return</div>
                <div class="stat-value {'green' if br >= 0 else 'red'}">{br:+.1f}%</div>
                <div class="stat-badge" style="color:#475569">benchmark</div>
            </div>
        </div>""", unsafe_allow_html=True)

        if not ma_df.empty:
            # Price + MAs
            section_header("Price Chart with Moving Averages")
            st.markdown("""<div class="info-box">MA20 = short-term trend · MA50 = medium-term trend · crossover above MA = bullish signal.</div>""", unsafe_allow_html=True)
            chart_type = st.radio("Chart Type", ["Line + MA", "Candlestick"], horizontal=True)

            fig3 = go.Figure()
            if chart_type == "Candlestick" and {"open", "high", "low", "close"}.issubset(ma_df.columns):
                fig3.add_trace(go.Candlestick(
                    x=ma_df["date"],
                    open=ma_df["open"],
                    high=ma_df["high"],
                    low=ma_df["low"],
                    close=ma_df["close"],
                    name="OHLC",
                    increasing_line_color="#22c55e",
                    increasing_fillcolor="#22c55e",
                    decreasing_line_color="#ef4444",
                    decreasing_fillcolor="#ef4444",
                ))
                fig3.update_xaxes(rangeslider_visible=False)
            else:
                fig3.add_trace(go.Scatter(
                    x=ma_df["date"], y=ma_df["close"], name="Price",
                    line=dict(color="#6366f1", width=2),
                    fill="tozeroy", fillcolor="rgba(99,102,241,0.05)",
                ))
            fig3.add_trace(go.Scatter(
                x=ma_df["date"], y=ma_df["ma20"], name="MA 20",
                line=dict(color="#f59e0b", width=1.5, dash="dot"),
            ))
            fig3.add_trace(go.Scatter(
                x=ma_df["date"], y=ma_df["ma50"], name="MA 50",
                line=dict(color="#a855f7", width=1.5, dash="dash"),
            ))
            fig3.update_layout(**PLOT_THEME, height=400, yaxis_title=f"{selected} Price (USD)")
            st.plotly_chart(fig3, use_container_width=True)

            # Side by side: returns dist + stock vs bench
            c1, c2 = st.columns(2)
            with c1:
                section_header("Daily Returns Distribution")
                fig4 = px.histogram(ma_df, x="daily_return", nbins=50,
                    color_discrete_sequence=["#6366f1"])
                fig4.add_vline(x=0, line_dash="dash", line_color="#ef4444", line_width=1.5)
                fig4.update_layout(**PLOT_THEME, height=280,
                    xaxis_title="Daily Return (%)", yaxis_title="Days",
                    bargap=0.05)
                st.plotly_chart(fig4, use_container_width=True)

            with c2:
                section_header("Stock vs Benchmark")
                s_c = get_cumulative_return(selected, start_str, end_str)
                b_c = get_cumulative_return(benchmark, start_str, end_str)
                fig5 = go.Figure()
                if not s_c.empty:
                    fig5.add_trace(go.Scatter(x=s_c["date"], y=s_c["cumulative_return"],
                        name=selected, line=dict(color="#6366f1", width=2)))
                if not b_c.empty:
                    fig5.add_trace(go.Scatter(x=b_c["date"], y=b_c["cumulative_return"],
                        name=bench_label, line=dict(color="#475569", width=2, dash="dash")))
                fig5.add_hline(y=0, line_color="#1e293b", line_dash="dot")
                fig5.update_layout(**PLOT_THEME, height=280, yaxis_title="Cumulative Return (%)")
                st.plotly_chart(fig5, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — DRAWDOWN RISK
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown('<div class="page-header"><div class="page-title">Drawdown Risk</div><div class="page-subtitle">How far did each stock fall from its peak?</div></div>', unsafe_allow_html=True)

    st.markdown("""<div class="info-box">Drawdown = % drop from the running peak — deeper means riskier ride.</div>""", unsafe_allow_html=True)

    dd_ticker = st.selectbox("Select stock", stock_tickers, key="dd")
    dd_df = get_drawdown(dd_ticker, start_str, end_str)

    if not dd_df.empty:
        max_dd  = dd_df["drawdown_pct"].min()
        avg_dd  = dd_df[dd_df["drawdown_pct"] < 0]["drawdown_pct"].mean()
        days_dd = (dd_df["drawdown_pct"] < -10).sum()

        st.markdown(f"""
        <div class="stat-grid">
            <div class="stat-card red">
                <div class="stat-label">Max Drawdown</div>
                <div class="stat-value red">{max_dd:.1f}%</div>
                <div class="stat-badge badge-down">▼ worst peak-to-trough</div>
            </div>
            <div class="stat-card amber">
                <div class="stat-label">Avg Drawdown</div>
                <div class="stat-value amber">{avg_dd:.1f}%</div>
                <div class="stat-badge" style="color:#475569">when in drawdown</div>
            </div>
            <div class="stat-card {'red' if days_dd > 30 else 'amber'}">
                <div class="stat-label">Days Below -10%</div>
                <div class="stat-value {'red' if days_dd > 30 else 'amber'}">{days_dd}</div>
                <div class="stat-badge" style="color:#475569">trading days</div>
            </div>
            <div class="stat-card blue">
                <div class="stat-label">Risk Level</div>
                <div class="stat-value {'red' if max_dd < -30 else 'amber' if max_dd < -15 else 'green'}" style="font-size:1rem;margin-top:6px">
                    {'🔴 High' if max_dd < -30 else '🟡 Medium' if max_dd < -15 else '🟢 Low'}
                </div>
            </div>
        </div>""", unsafe_allow_html=True)

        section_header(f"{dd_ticker} — Drawdown History")
        fig6 = go.Figure()
        fig6.add_trace(go.Scatter(
            x=dd_df["date"], y=dd_df["drawdown_pct"],
            fill="tozeroy", fillcolor="rgba(239,68,68,0.1)",
            line=dict(color="#ef4444", width=2),
            name="Drawdown %",
            hovertemplate="<b>%{x}</b><br>Drawdown: %{y:.2f}%<extra></extra>",
        ))
        fig6.add_hline(y=-10, line_color="#f59e0b", line_dash="dot", line_width=1,
                       annotation_text="-10% warning", annotation_font_color="#f59e0b")
        fig6.add_hline(y=-20, line_color="#ef4444", line_dash="dot", line_width=1,
                       annotation_text="-20% danger", annotation_font_color="#ef4444")
        fig6.update_layout(**PLOT_THEME, height=400, yaxis_title="Drawdown (%)")
        st.plotly_chart(fig6, use_container_width=True)

        section_header("Price vs Running Peak")
        fig7 = go.Figure()
        fig7.add_trace(go.Scatter(x=dd_df["date"], y=dd_df["running_max"],
            name="Running Peak", line=dict(color="#475569", width=1.5, dash="dash")))
        fig7.add_trace(go.Scatter(x=dd_df["date"], y=dd_df["close"],
            name="Actual Price", line=dict(color="#6366f1", width=2),
            fill="tonexty", fillcolor="rgba(239,68,68,0.07)"))
        fig7.update_layout(**PLOT_THEME, height=320, yaxis_title="Price (USD)")
        st.plotly_chart(fig7, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — SECTOR OLAP
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown('<div class="page-header"><div class="page-title">Sector View</div><div class="page-subtitle">OLAP roll-up — which sectors are generating returns?</div></div>', unsafe_allow_html=True)

    st.markdown("""<div class="info-box">OLAP roll-up aggregates stock performance to sector level — add diverse sectors for richer insights.</div>""", unsafe_allow_html=True)

    sector_df = get_sector_performance(start_str, end_str)

    if sector_df.empty:
        st.info("Add stocks from different sectors to see sector breakdown.")
    else:
        best_sector  = sector_df.iloc[0]["sector"]
        worst_sector = sector_df.iloc[-1]["sector"]

        st.markdown(f"""
        <div class="stat-grid">
            <div class="stat-card green">
                <div class="stat-label">Best Sector</div>
                <div class="stat-value white" style="font-size:1.1rem;margin-top:4px">{best_sector}</div>
                <div class="stat-badge badge-up">▲ {sector_df.iloc[0]['avg_daily_return']:+.3f}% avg/day</div>
            </div>
            <div class="stat-card red">
                <div class="stat-label">Worst Sector</div>
                <div class="stat-value white" style="font-size:1.1rem;margin-top:4px">{worst_sector}</div>
                <div class="stat-badge badge-down">▼ {sector_df.iloc[-1]['avg_daily_return']:+.3f}% avg/day</div>
            </div>
            <div class="stat-card blue">
                <div class="stat-label">Sectors Tracked</div>
                <div class="stat-value blue">{len(sector_df)}</div>
            </div>
            <div class="stat-card purple">
                <div class="stat-label">Total Stocks</div>
                <div class="stat-value blue">{sector_df['num_stocks'].sum()}</div>
            </div>
        </div>""", unsafe_allow_html=True)

        section_header("Average Daily Return by Sector")
        fig8 = go.Figure(go.Bar(
            x=sector_df["sector"],
            y=sector_df["avg_daily_return"],
            marker_color=["#22c55e" if v >= 0 else "#ef4444" for v in sector_df["avg_daily_return"]],
            marker_line_width=0,
            text=[f"{v:+.3f}%" for v in sector_df["avg_daily_return"]],
            textposition="outside",
            textfont=dict(color="#94a3b8", size=11),
        ))
        fig8.update_layout(**PLOT_THEME, height=360, yaxis_title="Avg Daily Return (%)", showlegend=False)
        fig8.update_xaxes(showgrid=False)
        st.plotly_chart(fig8, use_container_width=True)

        section_header("Sector Details")
        disp = sector_df.copy()
        disp.columns = ["Sector","# Stocks","Avg Daily Ret","Total Return Sum","Best Day","Worst Day"]
        st.dataframe(
            disp.style.format({
                "Avg Daily Ret": "{:+.3f}%",
                "Total Return Sum": "{:+.1f}",
                "Best Day": "{:+.2f}%",
                "Worst Day": "{:.2f}%",
            }).set_properties(**{"background-color":"#0f1623","color":"#e2e8f0"}),
            use_container_width=True, hide_index=True,
        )
