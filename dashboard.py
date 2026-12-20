import json
import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import numpy as np
import yfinance as yf
from india_trader_lab import render as render_india_trader_lab
import plotly.graph_objects as go
from datetime import date, datetime
from zoneinfo import ZoneInfo
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="Rakesh Market Analysis", page_icon="📈", layout="wide")

# ---------- Temporary maintenance switch (controlled in Streamlit Cloud Secrets) ----------
try:
    maintenance_mode = st.secrets["app"]["maintenance_mode"]
except (KeyError, FileNotFoundError):
    maintenance_mode = False

if maintenance_mode:
    st.markdown("""
    <div style="max-width:760px;margin:12vh auto 0;padding:3rem 2rem;text-align:center;
                background:linear-gradient(145deg,#152744,#101b30);border:1px solid #2a4261;
                border-radius:20px;color:#f2f6fc;">
      <div style="font-size:3rem;">🛠️</div>
      <h1 style="margin:.6rem 0;">Temporarily under maintenance</h1>
      <p style="color:#b5c5d9;font-size:1.05rem;">
        Rakesh Market Analysis is being updated. Please check back soon.
      </p>
      <p style="color:#8fb8df;font-size:.85rem;">Thank you for your patience.</p>
    </div>
    """, unsafe_allow_html=True)
    st.stop()

refresh_seconds = st.session_state.get("refresh_rate", 15)
refresh_epoch = st.session_state.get("refresh_epoch", 0)
refresh_tick = 0
if refresh_seconds:
    refresh_tick = st_autorefresh(interval=refresh_seconds * 1000, debounce=False,
                                 key=f"market_refresh_{refresh_seconds}_{refresh_epoch}")
refresh_label = f"{refresh_seconds}s" if refresh_seconds else "Off"

PLOT_BG = "#101C2C"
import plotly.io as pio
PLOTLY_TEMPLATE = go.layout.Template(pio.templates["plotly_dark"])
PLOTLY_TEMPLATE.layout.update(
    colorway=["#50dfc3", "#ffca79", "#999aff", "#68c2ff", "#ff8296"],
    font=dict(color="#d9e6f7"), hoverlabel=dict(bgcolor="#182e42"),
    xaxis=dict(gridcolor="#213348"), yaxis=dict(gridcolor="#213348")
)

st.markdown("""
<style>
[data-testid="stMainBlockContainer"] {max-width:1480px;padding:2rem 4% 3rem}
[data-testid="stMain"] {background:radial-gradient(ellipse 90% 520px at 65% 0,#102335,transparent),#080f1b;color:#eaf2fc}
[data-testid="stHeader"] {background:#080f1bf5}
[data-testid="stMetric"],[data-testid="stForm"],[data-testid="stPlotlyChart"] {background:#101c2c;border:1px solid #223449;border-radius:16px;padding:16px}
[data-testid="stExpander"] details {background:#0e1929;border:1px solid #23344a;border-radius:12px}
[data-testid="stTabs"] [role="tablist"] {gap:.55rem;height:auto;padding:6px;background:#101c2c;border-radius:12px}
[data-testid="stTabs"] [role="tab"] {padding:0 12px!important;color:#b5c5da;border-radius:8px;height:39px}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {background:#183e42!important;color:#75f6da!important}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"] {display:none}
[data-testid="stButton"] button,[data-testid="stDownloadButton"] button {border-radius:10px;border-color:#325066;background:#15293d;color:#e4f8ff}
[data-testid="stButton"] button:hover,[data-testid="stDownloadButton"] button:hover {border-color:#50dfc3;color:#72f9da}
.st-key-load_chart button {background:#50dfc3!important;color:#08212b!important}
.section-note,[data-testid="stCaptionContainer"] p {color:#a3b5cb!important;font-size:.88rem}
h3 {letter-spacing:-.035em}
.market-heading {display:flex;align-items:center;gap:10px;font-size:1.05rem;font-weight:650;margin:4px 0 12px}
.market-heading:before {content:"";width:4px;height:17px;border-radius:3px;background:var(--accent)}
.market-heading:after {content:"";height:1px;background:#203146;flex:1}
.quotes {margin-bottom:16px;display:grid;grid-template-columns:repeat(var(--cols),minmax(0,1fr));gap:14px}
.quote {position:relative;border-radius:16px;background:linear-gradient(120deg,#132235,#0e1929);border:1px solid #25374d;padding:17px 19px;font-variant-numeric:tabular-nums;transition:border-color .2s}
.quote:hover {border-color:var(--accent)}
.qname {font-weight:650;font-size:.8rem;color:#bfd0e4;letter-spacing:.045em}
.qprice {font-size:clamp(1.35rem,2.1vw,2rem);line-height:1.4;letter-spacing:-.04em;font-weight:650;margin:5px 0}
.qprice small,.qtime {font-size:.74rem;font-weight:400;color:#97acc5;letter-spacing:0}
.qmove {display:flex;gap:8px;align-items:center;flex-wrap:wrap;color:var(--move);font-size:.85rem;font-weight:550}
.qmove b {border-radius:7px;background:color-mix(in srgb,var(--move) 12%,transparent);padding:3px 7px}
.qtime {margin-top:10px}
.quote img {position:absolute;right:16px;bottom:12px;width:26%;max-width:140px;height:34px}
@media(max-width:1100px){.quote img{position:static;display:block;width:100%;max-width:none;margin-top:10px;height:32px}}
@media(max-width:850px){.quotes {grid-template-columns:repeat(2,minmax(0,1fr));gap:9px}.quote{padding:13px}.qmove{font-size:.76rem;gap:4px}.qname{font-size:.73rem}}
@media(max-width:380px){.quotes{grid-template-columns:1fr}}
[data-testid="stSidebar"] {background:#0d1929;border-right:1px solid #203147}
.brand {color:#70eed2;font-size:1.55rem;letter-spacing:-.05em;font-weight:800;margin-bottom:8px}
.brand span {font-size:.7rem;letter-spacing:.18em;color:#9fb6cf;margin-left:6px}
.st-key-market_page [role="radiogroup"] {gap:3px}
.st-key-market_page label {width:100%;padding:6px 12px;border-radius:9px;cursor:pointer}
.st-key-market_page label:hover {background:#192a41}
.st-key-market_page label:has(input:checked) {background:#14373e;color:#7aefd5}
.st-key-market_page label p {font-size:.92rem}
[data-testid="stMainBlockContainer"] {container-type:inline-size}
@container (max-width:1140px){.quote img{position:static;display:block;width:100%;max-width:none;margin-top:10px;height:32px}}
@container (max-width:840px){.quotes{grid-template-columns:repeat(2,minmax(0,1fr))}}
@container (max-width:365px){.quotes{grid-template-columns:1fr}}
</style>
""",unsafe_allow_html=True)

PAGES = ["Charts", "Compare", "Alerts", "Scanner", "Intraday", "FII / DII", "Risk", "Paper journal", "Watchlists", "Portfolio", "Trader Lab", "Resources"]
with st.sidebar:
    st.markdown('<div class="brand">RMA <span>MARKETS</span></div>', unsafe_allow_html=True)
    page = st.radio("Navigation", ["Overview"] + PAGES, key="market_page", label_visibility="collapsed")
    st.divider()
    st.caption("NSE equities · Regular session · 09:15–15:30 IST. Schedule only. Special sessions and trading halts may differ.")
    st.markdown("[NSE trading calendar](https://www.nseindia.com/resources/exchange-communication-holidays)")

@st.cache_data(ttl=21600, show_spinner=False)
def equity_holidays(year):
    # NSE/CMTR/71775 and the additional January election closure
    if year == 2026:
        return ["2026-" + d for d in "01-15 01-26 03-03 03-26 03-31 04-03 04-14 05-01 05-28 06-26 09-14 10-02 10-20 11-10 11-24 12-25".split()]
    try:
        import requests
        response = requests.get("https://www.nseindia.com/api/holiday-master?type=trading",
                                headers={"User-Agent":"Mozilla/5.0"}, timeout=4)
        response.raise_for_status()
        days = [datetime.strptime(row["tradingDate"], "%d-%b-%Y").date() for row in response.json()["CM"]]
        return [day.isoformat() for day in days if day.year == year]
    except (requests.RequestException, KeyError, ValueError, TypeError):
        return []

calendar_year = datetime.now(ZoneInfo("Asia/Kolkata")).year
holidays = equity_holidays(calendar_year)

waves = "".join(
    f'<path d="M0 {105+i*3} C180 {175-i*5} 240 {-60+i*7} 425 {60+i*3} S680 {90-i*6} 800 {8+i*4}" />'
    for i in range(25)
)
components.html(f"""
<style>
body{{margin:0;font-family:system-ui,sans-serif;color:#f3fbff}}
header{{position:relative;overflow:hidden;box-sizing:border-box;height:142px;border-radius:20px;border:1px solid #245061;background:linear-gradient(110deg,#122639,#113343 58%,#142448);display:flex;align-items:center;justify-content:space-between;padding:0 3%}}
svg{{position:absolute;right:0;width:65%;height:100%;opacity:.53}}
section,aside{{position:relative}}
strong{{display:flex;align-items:center;gap:9px;color:#73f3de;letter-spacing:.17em;font-size:11px}}
i{{display:block;width:22px;height:18px;background:linear-gradient(90deg,#59e4c1,#87c6ff);clip-path:polygon(0 60%,23% 60%,23% 100%,0 100%,0 60%,38% 60%,38% 30%,61% 30%,61% 100%,38% 100%,38% 60%,76% 60%,76% 0,100% 0,100% 100%,76% 100%,76% 60%)}}
h1{{margin:6px 0 4px;font-size:clamp(20px,3.1vw,39px);letter-spacing:-.045em;line-height:1.2}}
aside{{padding:12px 17px;border-radius:12px;background:#081a30db;text-align:right;border:1px solid #345365}}
small{{font-size:13px;color:#bdd0e4}}
#countdown{{font-variant-numeric:tabular-nums;color:#73f3de;font-weight:600}}
aside{{margin-left:auto;margin-right:22px}}
.timerbox{{position:relative;text-align:center;color:#adc7df;font-size:9px;letter-spacing:.12em;font-weight:700}}
#countdown{{display:grid;place-items:center;border-radius:50%;width:62px;height:62px;margin:0 auto 5px;background:conic-gradient(#66edcf var(--arc),#345067 0)}}
#remaining{{display:grid;place-items:center;width:54px;height:54px;border-radius:50%;background:#0e2136;font-size:17px;letter-spacing:0}}
@media(max-width:650px){{.timerbox{{position:absolute;right:12px;top:17px}}#countdown{{width:46px;height:46px}}#remaining{{width:39px;height:39px;font-size:13px}}section{{padding-right:50px}}}}
@media(max-width:400px){{h1{{font-size:17px}}strong{{font-size:9px;letter-spacing:.09em}}#session{{display:block}}}}
#clock{{font-size:19px;font-weight:600;font-variant-numeric:tabular-nums}}
@media(max-width:650px){{header{{display:block;padding:15px}}aside{{display:flex;align-items:center;gap:8px;padding:0;background:none;border:0;margin-top:10px}}#clock,small{{font-size:11px}}svg{{opacity:.22}}}}
</style>
<header><svg viewBox="0 0 800 142" preserveAspectRatio="none" fill="none" stroke="url(#wave)" stroke-width="1"><defs><linearGradient id="wave"><stop stop-color="#48edd0" stop-opacity="0"/><stop offset=".48" stop-color="#48edd0"/><stop offset="1" stop-color="#8d99ff"/></linearGradient></defs>{waves}</svg>
<section><strong><i></i> INDIA &amp; GLOBAL MARKETS</strong><h1>Rakesh Market Analysis</h1><small><b id="session" title="NSE regular equity schedule in IST">NSE schedule</b> · Quotes may be delayed</small></section>
<aside><div id="clock"></div><small id="today"></small></aside><div class="timerbox"><div title="Next automatic refresh" role="timer" id="countdown" data-cycle="{refresh_epoch}-{refresh_tick}" style="--arc:{360 if refresh_seconds else 0}deg"><span id="remaining">{refresh_label}</span></div>REFRESH</div></header>
<script>
(function () {{
  const holidays = {json.dumps(holidays)};
  const status = document.getElementById("session");
  function updateSession(now) {{
    const local = new Date(now.getTime()+330*60000);
    const day = local.toISOString().slice(0,10);
    const minute = 60*local.getUTCHours()+local.getUTCMinutes();
    const weekend = [0,6].includes(local.getUTCDay());
    const known = holidays.length>0 && local.getUTCFullYear()==={calendar_year};
    let label = "Closed";
    if (weekend) label = "Closed · Weekend";
    else if (holidays.includes(day)) label = "Closed · Holiday";
    else if (minute >= 555 && minute < 930) label = known ? "Open" : "Calendar unavailable";
    else if (minute>=540 && minute<555 && known) label = "Pre-open";
    status.textContent = "NSE · "+label;
    status.style.color = label==="Open" ? "#72f3ce" : "#ffcf89";
  }}
  const seconds = {refresh_seconds};
  if (seconds > 0) {{
    const timer = document.getElementById("countdown");
    const deadline = Date.now() + seconds * 1000;
    function countDown() {{
      const ms = deadline - Date.now();
      const left = Math.ceil(ms / 1000);
      document.getElementById("remaining").textContent = left > 0 ? left + "s" : "↻";
      timer.style.setProperty("--arc", Math.max(0, left / seconds * 360) + "deg");
      if (left > 0) setTimeout(countDown, ms - (left - 1) * 1000 + 5);
    }}
    countDown();
  }}
  const clock = document.getElementById("clock");
  const dateFormatter = new Intl.DateTimeFormat("en-IN", {{
    timeZone:"Asia/Kolkata", weekday:"long", day:"2-digit", month:"short", year:"numeric"
  }});
  const timeFormatter = new Intl.DateTimeFormat("en-IN", {{
    timeZone:"Asia/Kolkata", hour:"2-digit", minute:"2-digit", second:"2-digit", hour12:true
  }});
  function updateIndiaClock() {{
    const now = new Date();
    updateSession(now);
    clock.textContent = timeFormatter.format(now) + " IST";
    document.getElementById("today").textContent = dateFormatter.format(now);
  }}
  updateIndiaClock();
  setInterval(updateIndiaClock, 1000);
}})();
</script>
""", height=145, scrolling=False)

details, speed = st.columns([3,1])
with speed:
    st.selectbox("Auto-refresh interval", [10, 15, 30, 60, 0], index=1, key="refresh_rate",
                 format_func=lambda n: f"Refresh every {n}s" if n else "Pause auto-refresh",
                 label_visibility="collapsed")
with details.expander("About market data & important limitations", expanded=False):
    st.caption("Gold 22K is estimated from COMEX gold futures × USD/INR × 22/24 purity; silver is estimated at 999 fineness from COMEX silver futures. Values are indicative global-market conversions, not verified Indian IBJA/MCX/jeweller rates. They exclude local premiums, import duty, GST and making charges. Yahoo Finance supplies 5-minute interval data where available; the refresh interval controls how often the page checks for updates. The displayed refresh clock does not mean the underlying market quote changes every second.")
    st.caption("NSE status follows regular scheduled equity hours in IST. Special sessions and unexpected halts may differ. Metals in the ticker are indicative INR per gram.")
    st.caption("Quote age uses the candle timestamp. Older quotes can reflect closed markets or delayed data.")
    st.info("Market prices use Yahoo Finance intraday data where available. It is unofficial, may be delayed or unavailable, and is not guaranteed exchange real-time data. This dashboard is for research and paper trading, not investment advice.")

@st.cache_data(ttl=30, show_spinner=False)
def get_history(symbol, period="6mo", interval="1d"):
    try:
        data = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=True, timeout=8)
        return data.dropna(how="all") if data is not None else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

symbols = {
    "NIFTY 50":"^NSEI", "SENSEX":"^BSESN", "NIFTY BANK":"^NSEBANK",
    "INDIA VIX":"^INDIAVIX", "S&P 500":"^GSPC", "NASDAQ":"^IXIC", "DOW JONES":"^DJI",
    "Gold 22K (indicative)":"GC=F", "Silver 999 (indicative)":"SI=F", "USD/INR":"INR=X",
}
# Values are displayed in their native market convention. Index values are points, not currency.
QUOTE_FORMAT = {
    "NIFTY 50": ("", "pts"), "NIFTY BANK": ("", "pts"), "SENSEX": ("", "pts"),
    "INDIA VIX": ("", ""), "S&P 500": ("", "pts"), "NASDAQ": ("", "pts"), "DOW JONES": ("", "pts"),
    "Gold 22K (indicative)": ("₹", "/gram"), "Silver 999 (indicative)": ("₹", "/gram"),
}

@st.cache_data(ttl=9, show_spinner=False)
def get_market_quotes():
    """Fetch all overview instruments together, with a short timeout."""
    try:
        data = yf.download(
            tickers=list(symbols.values()),
            period="5d",
            interval="5m",
            group_by="ticker",
            auto_adjust=True,
            threads=True,
            progress=False,
            timeout=8,
        )
        quotes = {}
        for name, symbol in symbols.items():
            try:
                frame = data[symbol] if isinstance(data.columns, pd.MultiIndex) else data
                close = frame["Close"].dropna()
                if len(close) >= 2:
                    latest = float(close.iloc[-1])
                    latest_day = close.index[-1].date()
                    prior = close[close.index.date < latest_day]
                    previous = float(prior.iloc[-1]) if not prior.empty else float(close.iloc[-2])
                    quotes[name] = (latest, latest - previous, ((latest / previous) - 1) * 100 if previous else 0, close.index[-1], previous, close.tail(60).tolist())
                else:
                    quotes[name] = None
            except Exception:
                quotes[name] = None
        # Convert COMEX USD/troy-ounce futures into indicative INR per gram.
        # Gold is adjusted to 22K (22/24 purity); silver is shown as 999 fine.
        # This is a global spot/futures-derived estimate, not a domestic jeweller/MCX quote.
        fx = quotes.get("USD/INR")
        if fx and fx[0] > 0:
            grams_per_troy_ounce = 31.1034768
            metal_specs = {
                "Gold 22K (indicative)": 22 / 24,
                "Silver 999 (indicative)": 0.999,
            }
            for metal, purity in metal_specs.items():
                q = quotes.get(metal)
                if q:
                    factor = fx[0] * purity / grams_per_troy_ounce
                    latest_inr_g = q[0] * factor
                    prior_inr = q[4] * fx[4] * purity / grams_per_troy_ounce
                    quotes[metal] = (latest_inr_g, latest_inr_g-prior_inr, (latest_inr_g/prior_inr-1)*100, min(q[3],fx[3]))
        else:
            quotes["Gold 22K (indicative)"] = quotes["Silver 999 (indicative)"] = None

        return quotes
    except Exception:
        return {name: None for name in symbols}

def rsi(series, n=14):
    delta = series.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100/(1+rs)


@st.cache_data(ttl=9, show_spinner=False)
def get_watchlist_quotes(tickers):
    """Fetch watchlist quotes in one batch; results may be delayed or unavailable."""
    if not tickers:
        return {}
    try:
        data = yf.download(
            tickers=list(tickers),
            period="5d",
            interval="5m",
            group_by="ticker",
            auto_adjust=True,
            threads=True,
            progress=False,
            timeout=8,
        )
    except Exception:
        return {ticker: None for ticker in tickers}

    quotes = {}
    for ticker in tickers:
        try:
            if isinstance(data.columns, pd.MultiIndex):
                level0 = data.columns.get_level_values(0)
                level1 = data.columns.get_level_values(1)
                if ticker in level0:
                    frame = data[ticker]
                elif ticker in level1:
                    frame = data.xs(ticker, axis=1, level=1)
                else:
                    quotes[ticker] = None
                    continue
            else:
                frame = data
            close = frame["Close"].dropna()
            if close.empty:
                quotes[ticker] = None
                continue
            latest = float(close.iloc[-1])
            latest_day = close.index[-1].date()
            prior = close[close.index.date < latest_day]
            if not prior.empty:
                previous = float(prior.iloc[-1])
            elif len(close) >= 2:
                previous = float(close.iloc[-2])
            else:
                previous = None
            if previous and previous != 0:
                quotes[ticker] = (latest, latest - previous, (latest / previous - 1) * 100)
            else:
                quotes[ticker] = (latest, None, None)
        except Exception:
            quotes[ticker] = None
    return quotes


def ticker_currency(ticker):
    """Return the native display currency for common Yahoo Finance ticker formats."""
    if ticker.endswith((".NS", ".BO")):
        return "₹"
    if ticker.startswith("^"):
        return ""
    return "$"

with st.spinner("Updating market prices..."):
    quotes = get_market_quotes()

from base64 import b64encode
from html import escape

def show_ticker(quotes):
    cells = []
    for name in symbols:
        q = quotes.get(name)
        label = escape(name.replace(" (indicative)", ""))
        if q is None:
            cells.append(f"<span>{label} &nbsp; —</span>")
            continue
        prefix, suffix = QUOTE_FORMAT.get(name, ("₹" if name == "USD/INR" else "", ""))
        unit = "/g" if suffix == "/gram" else ""
        color = "#55e0b5" if q[2] > 0 else "#ff8796" if q[2] < 0 else "#adc1da"
        cells.append(f'<span>{label} <b>{prefix}{q[0]:,.2f}{unit}</b> <em style="color:{color}">{q[2]:+.2f}%</em></span>')
    tape = "".join(cells)
    components.html(f"""
<style>
body{{margin:0;color:#adbed4;font:600 12px system-ui;font-variant-numeric:tabular-nums}}
main{{display:flex;align-items:center;background:#0f1d2f;border:1px solid #22374c;border-radius:12px;height:44px;overflow:hidden}}
button{{align-self:stretch;min-width:82px;border:none;border-right:1px solid #31435b;background:#153039;color:#72e7cd;font:inherit;cursor:pointer}}
section{{overflow:hidden;flex:1}}
div{{display:flex;width:max-content;animation:scroll 68s linear infinite}}
article{{display:flex;align-items:center}}
span{{padding:0 20px;white-space:nowrap;border-right:1px solid #324256}}
b{{margin:0 7px;color:#f0f6ff}}em{{font-style:normal}}
@keyframes scroll{{to{{transform:translateX(-50%)}}}}
section:hover div, .still div{{animation-play-state:paused}}
.still section{{overflow-x:auto;scrollbar-width:thin}}.still div{{animation:none}}
</style>
<main><button aria-label="Pause ticker">Ⅱ Pause</button><section><div><article>{tape}</article><article aria-hidden="true">{tape}</article></div></section></main>
<script>
const main=document.querySelector("main"), btn=document.querySelector("button");
const viewport=main.querySelector("section"), belt=main.querySelector("div");
belt.style.animationDelay=-(Date.now()%68000)+"ms";
function toggleTicker(still){{
 const width=belt.scrollWidth/2;
 const offset=viewport.getBoundingClientRect().left-belt.getBoundingClientRect().left;
 main.classList.toggle("still",still);
 if(still) viewport.scrollLeft=Math.max(0,offset);
 else {{
   viewport.scrollLeft=0;
   belt.style.animationDelay=-(offset%width)/width*68+"s";
 }}
 btn.textContent=still?"▶ Play":"Ⅱ Pause";
 btn.setAttribute("aria-label",still?"Play ticker":"Pause ticker");
}}
if(matchMedia("(prefers-reduced-motion: reduce)").matches) toggleTicker(true);
btn.onclick=()=>toggleTicker(!main.classList.contains("still"));
</script>""", height=48, scrolling=False)

show_ticker(quotes)

def alert_met(price, rule, level):
    return price >= level if rule == "At or above" else price <= level

alerts = st.session_state.setdefault("quote_alerts", [])
for asset, rule, level in alerts:
    quote = quotes.get(asset)
    if quote and alert_met(quote[0], rule, level):
        stamp = quote[3].tz_convert("Asia/Kolkata").strftime("%d %b %H:%M IST") if quote[3].tzinfo else str(quote[3])
        st.warning(f"{asset} · {quote[0]:,.2f} is {rule.lower()} {level:,.2f} · Quote from {stamp}")


def spark(values, color):
    if len(values) < 2 or not np.isfinite(values).all():
        return ""
    low, high = min(values), max(values)
    points = " ".join(f"{i*140/(len(values)-1):.1f},{35-30*(v-low)/(high-low):.1f}" if high>low else f"{i*140/(len(values)-1):.1f},20" for i,v in enumerate(values))
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 140 40" preserveAspectRatio="none"><defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="{color}" stop-opacity=".25"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></linearGradient></defs><polygon points="0,40 {points} 140,40" fill="url(#g)"/><polyline points="{points}" stroke="{color}" stroke-width="1.7" fill="none" stroke-linejoin="round"/></svg>'
    return f'<img alt="Recent price trend" title="Last {len(values)} available 5-minute closes" src="data:image/svg+xml;base64,{b64encode(svg.encode()).decode()}">'

def render_market_group(title, names, accent):
    cards = []
    for name in names:
        q = quotes.get(name)
        prefix, suffix = QUOTE_FORMAT.get(name, ("₹" if name=="USD/INR" else "", ""))
        label = escape(name.replace(" (indicative)", ""))
        body = '<div class="qprice">Unavailable</div><div class="qtime">No recent quote</div>'
        if q:
            color, arrow = ("#55e0b5","▲") if q[1]>0 else ("#ff8796","▼") if q[1]<0 else ("#adc1da","•")
            stamp = q[3].tz_convert("Asia/Kolkata").strftime("%d %b · %H:%M IST") if q[3].tzinfo else str(q[3])
            if q[3].tzinfo:
                age = (pd.Timestamp.now(tz="UTC") - q[3]).total_seconds()
                if age >= 900:
                    stamp += " · 15m+" if age < 3600 else f" · {int(age//3600)}h old"
            chart = spark(q[5], color) if len(q)>5 else ""
            body = (f'<div class="qprice">{prefix}{q[0]:,.2f} <small>{suffix}</small></div>'
                    f'<div class="qmove" style="--move:{color}"><b>{arrow} {abs(q[2]):.2f}%</b> {q[1]:+,.2f}</div>'
                    f'<div class="qtime">{escape(stamp)}</div>{chart}')
        cards.append(f'<div class="quote"><div class="qname">{label}</div>{body}</div>')
    st.markdown(f'<div style="--accent:{accent}"><div class="market-heading">{title}</div><div class="quotes" style="--cols:{len(names)}">{"".join(cards)}</div></div>', unsafe_allow_html=True)

if page == "Overview":
    render_market_group("Indian markets", ["NIFTY 50", "SENSEX", "NIFTY BANK", "INDIA VIX"], "#50dfc3")
    render_market_group("US indices", ["S&P 500", "NASDAQ", "DOW JONES"], "#91a5ff")
    render_market_group("Indicative metals &amp; currency", ["Gold 22K (indicative)", "Silver 999 (indicative)", "USD/INR"], "#ffca79")

refresh_col, status_col = st.columns([1, 4])
with refresh_col:
    if st.button("↻ Refresh data now", key="clear_market_data", use_container_width=True):
        st.session_state["refresh_epoch"] = refresh_epoch + 1
        get_market_quotes.clear()
        st.rerun()
with status_col:
    st.caption(f"Last page refresh: {datetime.now(ZoneInfo('Asia/Kolkata')):%I:%M:%S %p IST}")

chart_symbols = {
    # Indian indices
    "NIFTY 50":"^NSEI", "NIFTY BANK":"^NSEBANK", "SENSEX":"^BSESN",
    # Indian equities
    "RELIANCE · Reliance Industries":"RELIANCE.NS",
    "HDFCBANK · HDFC Bank":"HDFCBANK.NS",
    "ICICIBANK · ICICI Bank":"ICICIBANK.NS",
    "INFY · Infosys":"INFY.NS", "TCS · Tata Consultancy Services":"TCS.NS",
    "SBIN · State Bank of India":"SBIN.NS", "ITC · ITC Ltd":"ITC.NS",
    "LT · Larsen & Toubro":"LT.NS", "AXISBANK · Axis Bank":"AXISBANK.NS",
    "KOTAKBANK · Kotak Mahindra Bank":"KOTAKBANK.NS",
    "BAJFINANCE · Bajaj Finance":"BAJFINANCE.NS",
    "TATAMOTORS · Tata Motors":"TATAMOTORS.NS",
    "MARUTI · Maruti Suzuki":"MARUTI.NS",
    "SUNPHARMA · Sun Pharma":"SUNPHARMA.NS",
    "BHARTIARTL · Bharti Airtel":"BHARTIARTL.NS",
    "HINDUNILVR · Hindustan Unilever":"HINDUNILVR.NS",
    "ADANIENT · Adani Enterprises":"ADANIENT.NS",
    "ONGC · Oil & Natural Gas Corp":"ONGC.NS",
    "POWERGRID · Power Grid":"POWERGRID.NS",
    "TATASTEEL · Tata Steel":"TATASTEEL.NS",
    "WIPRO · Wipro":"WIPRO.NS", "HCLTECH · HCL Technologies":"HCLTECH.NS",
    "ASIANPAINT · Asian Paints":"ASIANPAINT.NS", "NTPC · NTPC":"NTPC.NS",
    "BEL · Bharat Electronics":"BEL.NS", "TRENT · Trent":"TRENT.NS",
    "ADANIPORTS · Adani Ports":"ADANIPORTS.NS",
    "ADANIGREEN · Adani Green Energy":"ADANIGREEN.NS",
    "AMBUJACEM · Ambuja Cements":"AMBUJACEM.NS",
    "APOLLOHOSP · Apollo Hospitals":"APOLLOHOSP.NS",
    "AUROPHARMA · Aurobindo Pharma":"AUROPHARMA.NS",
    "ABB · ABB India":"ABB.NS",
    "ABCAPITAL · Aditya Birla Capital":"ABCAPITAL.NS",
    "BANKBARODA · Bank of Baroda":"BANKBARODA.NS",
    "BHEL · Bharat Heavy Electricals":"BHEL.NS",
    "CANBK · Canara Bank":"CANBK.NS",
    "CHOLAFIN · Cholamandalam Finance":"CHOLAFIN.NS",
    "CIPLA · Cipla":"CIPLA.NS",
    "COALINDIA · Coal India":"COALINDIA.NS",
    "COLPAL · Colgate-Palmolive India":"COLPAL.NS",
    "DABUR · Dabur India":"DABUR.NS",
    "DIVISLAB · Divi's Laboratories":"DIVISLAB.NS",
    "DLF · DLF":"DLF.NS",
    "DMART · Avenue Supermarts":"DMART.NS",
    "EICHERMOT · Eicher Motors":"EICHERMOT.NS",
    "FEDERALBNK · Federal Bank":"FEDERALBNK.NS",
    "GODREJCP · Godrej Consumer Products":"GODREJCP.NS",
    "GRASIM · Grasim Industries":"GRASIM.NS",
    "HAL · Hindustan Aeronautics":"HAL.NS",
    "HEROMOTOCO · Hero MotoCorp":"HEROMOTOCO.NS",
    "INDHOTEL · Indian Hotels":"INDHOTEL.NS",
    "INDUSINDBK · IndusInd Bank":"INDUSINDBK.NS",
    "IOC · Indian Oil":"IOC.NS",
    "IRCTC · IRCTC":"IRCTC.NS",
    "JSWSTEEL · JSW Steel":"JSWSTEEL.NS",
    "JINDALSTEL · Jindal Steel & Power":"JINDALSTEL.NS",
    "LICI · Life Insurance Corporation":"LICI.NS",
    "M&M · Mahindra & Mahindra":"M&M.NS",
    "MOTHERSON · Samvardhana Motherson":"MOTHERSON.NS",
    "PIDILITIND · Pidilite Industries":"PIDILITIND.NS",
    "PNB · Punjab National Bank":"PNB.NS",
    "PERSISTENT · Persistent Systems":"PERSISTENT.NS",
    "POLYCAB · Polycab India":"POLYCAB.NS",
    "RECLTD · REC Limited":"RECLTD.NS",
    "SBILIFE · SBI Life Insurance":"SBILIFE.NS",
    "SHRIRAMFIN · Shriram Finance":"SHRIRAMFIN.NS",
    "TATACONSUM · Tata Consumer Products":"TATACONSUM.NS",
    "TECHM · Tech Mahindra":"TECHM.NS",
    "TITAN · Titan Company":"TITAN.NS",
    "ULTRACEMCO · UltraTech Cement":"ULTRACEMCO.NS",
    "UNIONBANK · Union Bank of India":"UNIONBANK.NS",
    "VEDL · Vedanta":"VEDL.NS",
    "ZOMATO · Eternal (formerly Zomato)":"ETERNAL.NS",
    "APLAPOLLO · APL Apollo Tubes":"APLAPOLLO.NS",
    "ATGL · Adani Total Gas":"ATGL.NS",
    "BALKRISIND · Balkrishna Industries":"BALKRISIND.NS",
    "BERGEPAINT · Berger Paints":"BERGEPAINT.NS",
    "BIOCON · Biocon":"BIOCON.NS",
    "BOSCHLTD · Bosch":"BOSCHLTD.NS",
    "BRITANNIA · Britannia Industries":"BRITANNIA.NS",
    "CUMMINSIND · Cummins India":"CUMMINSIND.NS",
    "ESCORTS · Escorts Kubota":"ESCORTS.NS",
    "EXIDEIND · Exide Industries":"EXIDEIND.NS",
    "GAIL · GAIL India":"GAIL.NS",
    "GLENMARK · Glenmark Pharmaceuticals":"GLENMARK.NS",
    "HAVELLS · Havells India":"HAVELLS.NS",
    "ICICIGI · ICICI Lombard":"ICICIGI.NS",
    "IDFCFIRSTB · IDFC First Bank":"IDFCFIRSTB.NS",
    "INDIGO · InterGlobe Aviation":"INDIGO.NS",
    "LUPIN · Lupin":"LUPIN.NS",
    "MANKIND · Mankind Pharma":"MANKIND.NS",
    "MAXHEALTH · Max Healthcare":"MAXHEALTH.NS",
    "MPHASIS · Mphasis":"MPHASIS.NS",
    "NAUKRI · Info Edge":"NAUKRI.NS",
    "NMDC · NMDC":"NMDC.NS",
    "PETRONET · Petronet LNG":"PETRONET.NS",
    "PFC · Power Finance Corporation":"PFC.NS",
    "PIIND · PI Industries":"PIIND.NS",
    "RBLBANK · RBL Bank":"RBLBANK.NS",
    "SAIL · Steel Authority of India":"SAIL.NS",
    "SUPREMEIND · Supreme Industries":"SUPREMEIND.NS",
    "TVSMOTOR · TVS Motor":"TVSMOTOR.NS",
    "VBL · Varun Beverages":"VBL.NS",
    "YESBANK · Yes Bank":"YESBANK.NS",
    # Additional Indian-listed companies across sectors
    "AARTIIND · Aarti Industries":"AARTIIND.NS",
    "ABBOTINDIA · Abbott India":"ABBOTINDIA.NS",
    "ABCAPITAL · Aditya Birla Capital":"ABCAPITAL.NS",
    "ABFRL · Aditya Birla Fashion":"ABFRL.NS",
    "ALKEM · Alkem Laboratories":"ALKEM.NS",
    "ANGELONE · Angel One":"ANGELONE.NS",
    "ASTRAL · Astral":"ASTRAL.NS",
    "BANDHANBNK · Bandhan Bank":"BANDHANBNK.NS",
    "BATAINDIA · Bata India":"BATAINDIA.NS",
    "BHARATFORG · Bharat Forge":"BHARATFORG.NS",
    "BSE · BSE Limited":"BSE.NS",
    "CDSL · Central Depository Services":"CDSL.NS",
    "CROMPTON · Crompton Greaves Consumer":"CROMPTON.NS",
    "DEEPAKNTR · Deepak Nitrite":"DEEPAKNTR.NS",
    "FORTIS · Fortis Healthcare":"FORTIS.NS",
    "GODREJPROP · Godrej Properties":"GODREJPROP.NS",
    "INDIANB · Indian Bank":"INDIANB.NS",
    "JUBLFOOD · Jubilant FoodWorks":"JUBLFOOD.NS",
    "KEI · KEI Industries":"KEI.NS",
    "KPITTECH · KPIT Technologies":"KPITTECH.NS",
    "LALPATHLAB · Dr Lal PathLabs":"LALPATHLAB.NS",
    "MANAPPURAM · Manappuram Finance":"MANAPPURAM.NS",
    "MFSL · Max Financial Services":"MFSL.NS",
    "OBEROIRLTY · Oberoi Realty":"OBEROIRLTY.NS",
    "PAGEIND · Page Industries":"PAGEIND.NS",
    "PAYTM · One 97 Communications":"PAYTM.NS",
    "PHOENIXLTD · Phoenix Mills":"PHOENIXLTD.NS",
    "RVNL · Rail Vikas Nigam":"RVNL.NS",
    "SONACOMS · Sona BLW Precision Forgings":"SONACOMS.NS",
    "TATAPOWER · Tata Power":"TATAPOWER.NS",
    "TORNTPHARM · Torrent Pharmaceuticals":"TORNTPHARM.NS",
    "TORNTPOWER · Torrent Power":"TORNTPOWER.NS",
    "UNOMINDA · Uno Minda":"UNOMINDA.NS",
    "ZEEL · Zee Entertainment":"ZEEL.NS",
    # Precious metals only (Yahoo Finance continuous COMEX futures)
    "Gold Futures (COMEX)":"GC=F", "Silver Futures (COMEX)":"SI=F"
}


if page == PAGES[0]:
    st.subheader("Price charts")
    st.markdown('<div class="section-note">Explore price history, moving averages, RSI and volume.</div>', unsafe_allow_html=True)
    instrument = st.selectbox("Instrument", list(chart_symbols))
    chart_symbol = chart_symbols[instrument]
    if chart_symbol.endswith((".NS", ".BO")):
        chart_currency = "₹"
        currency_label = "INR (₹)"
    elif chart_symbol.startswith("^"):
        chart_currency = ""
        currency_label = "index points"
    else:
        chart_currency = "$"
        currency_label = "USD ($)"
    st.caption("Selected instrument: " + instrument + " · Display currency: " + currency_label)
    period = st.selectbox("Period", ["1d","5d","1mo","3mo","6mo","1y","2y"], index=2)
    interval = st.selectbox("Interval", ["1d","1m","5m","15m"] if period in ("1d","5d") else ["1d"])


    chart_key = (chart_symbol, period, interval)
    if st.button("Load chart", key="load_chart"):
        st.session_state["loaded_chart"] = chart_key
    if st.session_state.get("loaded_chart") == chart_key:
        d = get_history(*chart_key).copy()
        if not d.empty:
            st.caption(f"Latest candle · {d.index[-1]} · Rechecked on refresh with a 30-second cache.")
        if d.empty:
            st.info("No chart data returned. Try another instrument or period.")
        else:
            d["SMA20"] = d.Close.rolling(20).mean()
            d["SMA50"] = d.Close.rolling(50).mean()
            fig = go.Figure()
            if st.toggle("Candlesticks", key="candles"):
                fig.add_trace(go.Candlestick(x=d.index, open=d.Open, high=d.High, low=d.Low, close=d.Close, name="OHLC"))
                fig.update_layout(xaxis_rangeslider_visible=False)
            else:
                fig.add_trace(go.Scatter(x=d.index, y=d.Close, mode="lines", name="Price"))
            for n in (20,50):
                if len(d) >= n:
                    fig.add_trace(go.Scatter(x=d.index, y=d[f"SMA{n}"], name=f"SMA {n}"))
            if st.toggle("Bollinger bands") and len(d) >= 20:
                spread = 2*d.Close.rolling(20).std(ddof=0)
                for label, line in [("Upper", d.SMA20+spread), ("Lower", d.SMA20-spread)]:
                    fig.add_trace(go.Scatter(x=d.index, y=line, name=label, line=dict(dash="dot")))


            fig.update_layout(height=480, xaxis_rangeslider_visible=False, template=PLOTLY_TEMPLATE, paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, yaxis_tickprefix=chart_currency, margin=dict(l=12,r=12,t=35,b=12), legend=dict(orientation="h", y=1.02))
            st.plotly_chart(fig, use_container_width=True, theme=None)
            c1,c2 = st.columns(2)
            with c1: st.line_chart(rsi(d.Close).rename("RSI 14"))
            with c2:
                if "Volume" in d: st.bar_chart(d.Volume)
    else:
        st.info("Choose an instrument and click Load chart to retrieve its data.")

def aligned_closes(series):
    frame = pd.concat(series, axis=1).sort_index()
    return frame.replace([np.inf, -np.inf], np.nan).dropna().loc[lambda x: (x > 0).all(axis=1)]

def comparison_stats(frame):
    returns = (frame / frame.iloc[0] - 1) * 100
    dips = (frame / frame.cummax() - 1) * 100
    summary = pd.DataFrame({
        "Return (%)": returns.iloc[-1],
        "Max drawdown (%)": dips.min(),
        "First close": frame.iloc[0],
        "Last close": frame.iloc[-1],
    }).rename_axis("Instrument").reset_index()
    return returns, summary

if page == PAGES[1]:
    st.subheader("Compare performance")
    st.caption("Compare 2–5 instruments from the same starting date. Each line starts at 0%.")
    options = {name.split(" · ")[0]: code for name,code in chart_symbols.items()}
    with st.form("comparison_settings"):
        selection = st.multiselect("Instruments", list(options), default=["NIFTY 50","NIFTY BANK","SENSEX"], max_selections=5)
        horizon = st.selectbox("Lookback", ["1mo","3mo","6mo","1y","2y"], index=1)
        run_compare = st.form_submit_button("Compare performance")
    if run_compare:
        st.session_state.pop("comparison_result", None)
        if len(selection) < 2:
            st.warning("Select at least two instruments.")
        else:
            series = {}
            with st.spinner("Aligning daily closes…"):
                for name in selection:
                    data = get_history(options[name], horizon, "1d")
                    if not data.empty and "Close" in data:
                        close = data["Close"].dropna().copy()
                        close.index = pd.to_datetime(close.index).tz_localize(None).normalize()
                        if len(close) >= 2:
                            series[name] = close[~close.index.duplicated(keep="last")]
            missing = [name for name in selection if name not in series]
            if missing:
                st.warning("Insufficient history for " + ", ".join(missing) + ". Try another period or remove the instrument.")
            else:
                frame = aligned_closes(series)
                if len(frame) < 2:
                    st.warning("Fewer than two common trading dates. Try a longer period.")
                else:
                    st.session_state["comparison_result"] = frame
    frame = st.session_state.get("comparison_result")
    if frame is not None:
        changes, summary = comparison_stats(frame)
        st.caption(f"{frame.index[0]:%d %b %Y} – {frame.index[-1]:%d %b %Y} · {len(frame)} shared dates · Adjusted daily prices in native units, without currency conversion. The latest day may be incomplete.")
        fig_compare = go.Figure()
        for label in changes:
            fig_compare.add_scatter(x=changes.index, y=changes[label], name=label, mode="lines",
                                    hovertemplate="%{y:+.2f}%<extra>%{fullData.name}</extra>")
        fig_compare.update_layout(template=PLOTLY_TEMPLATE, paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
                                  hovermode="x unified", height=400, margin=dict(l=10,r=15,t=30,b=10),
                                  legend=dict(orientation="h"), yaxis_ticksuffix="%")
        st.plotly_chart(fig_compare, use_container_width=True, theme=None)
        st.dataframe(summary.round(2), hide_index=True, use_container_width=True)
        st.caption("Max drawdown is the largest percentage drop from an earlier peak on the shared dates.")
        st.download_button("Download comparison CSV", changes.round(4).to_csv(index_label="Date"), "returns_percent.csv", "text/csv")

if page == PAGES[2]:
    st.subheader("Price alerts")
    st.caption("On-screen alerts for this session only. Checks run on page refresh, at your selected interval while open. Quotes can be delayed or from a previous session. No background notifications.")
    asset = st.selectbox("Market", list(symbols), key="alert_market")
    current = quotes.get(asset)
    if current:
        st.caption(f"Last available value · {current[0]:,.2f} {QUOTE_FORMAT.get(asset, ('',''))[1]} · {current[3]}")
    else:
        st.info("Quote unavailable. Alerts will wait for data.")
    with st.form("alert_settings_" + asset):
        rule = st.radio("Condition", ["At or above", "At or below"], horizontal=True)
        level = st.number_input("Target in displayed units", min_value=0.01, value=max(0.01,round(current[0],2)) if current else 1.0, step=0.01, key="level_"+asset)
        if st.form_submit_button("Add alert"):
            item = (asset, rule, level)
            if item in alerts:
                st.info("This alert already exists.")
            elif len(alerts) >= 10:
                st.warning("Remove an alert to add another. This session supports 10.")
            else:
                alerts.append(item)
                st.rerun()
    if alerts:
        st.markdown("**Active alerts**")
    for idx, (asset, rule, level) in enumerate(alerts):
        quote = quotes.get(asset)
        status = "No quote" if not quote else ("Target met" if alert_met(quote[0], rule, level) else "Waiting")
        info, action = st.columns([4,1])
        info.write(f"{asset} · {rule} {level:,.2f} · {status}")
        if action.button("Remove", key=f"remove_alert_{idx}"):
            alerts.pop(idx)
            st.rerun()

if page == PAGES[3]:
    st.subheader("Technical scanner")
    st.markdown('<div class="section-note">Scan a wider basket of Indian large-cap stocks across banking, IT, energy, pharma, auto, FMCG, industrials and other sectors using SMA and RSI checks.</div>', unsafe_allow_html=True)
    scanner_presets = {
        "Indian large caps · Core": "RELIANCE.NS,HDFCBANK.NS,ICICIBANK.NS,INFY.NS,TCS.NS,SBIN.NS,ITC.NS,LT.NS,AXISBANK.NS,KOTAKBANK.NS,BAJFINANCE.NS,BHARTIARTL.NS,HINDUNILVR.NS,ASIANPAINT.NS,MARUTI.NS,SUNPHARMA.NS,TITAN.NS,ULTRACEMCO.NS,NTPC.NS,POWERGRID.NS",
        "Indian large caps · Expanded": "RELIANCE.NS,HDFCBANK.NS,ICICIBANK.NS,INFY.NS,TCS.NS,SBIN.NS,ITC.NS,LT.NS,AXISBANK.NS,KOTAKBANK.NS,BAJFINANCE.NS,BHARTIARTL.NS,HINDUNILVR.NS,ASIANPAINT.NS,MARUTI.NS,SUNPHARMA.NS,TITAN.NS,ULTRACEMCO.NS,NTPC.NS,POWERGRID.NS,ADANIENT.NS,ADANIPORTS.NS,COALINDIA.NS,ONGC.NS,TATASTEEL.NS,JSWSTEEL.NS,GRASIM.NS,TECHM.NS,HCLTECH.NS,WIPRO.NS,DRREDDY.NS,CIPLA.NS,DIVISLAB.NS,APOLLOHOSP.NS,MAXHEALTH.NS,SBILIFE.NS,ICICIGI.NS,BAJAJFINSV.NS,SHRIRAMFIN.NS,CHOLAFIN.NS,M&M.NS,TATAMOTORS.NS,EICHERMOT.NS,HEROMOTOCO.NS,TVSMOTOR.NS,INDIGO.NS,DMART.NS,TRENT.NS,TATACONSUM.NS,BRITANNIA.NS,VBL.NS,PIDILITIND.NS,HAVELLS.NS,POLYCAB.NS,BEL.NS,HAL.NS,DLF.NS,INDHOTEL.NS,IOC.NS,GAIL.NS,PFC.NS,RECLTD.NS",
        "Custom symbols": ""
    }
    scanner_preset = st.radio("Watchlist preset", list(scanner_presets), horizontal=True)
    raw = st.text_input("Yahoo symbols, comma-separated", scanner_presets[scanner_preset], key="scanner_symbols_" + scanner_preset)
    st.caption("The expanded preset covers 60+ Indian-listed large-cap names across sectors. Symbols use Yahoo Finance format (.NS). You can edit the list or enter your own symbols. Scanning a larger basket may take longer; data can be delayed or unavailable.")
    if st.button("Run scanner"):
        rows = []
        symbols_to_scan = list(dict.fromkeys(x.strip().upper() for x in raw.split(",") if x.strip()))
        progress = st.progress(0)
        for idx, symbol in enumerate(symbols_to_scan):
            progress.progress((idx+1)/len(symbols_to_scan), text=f"Checking {symbol} · {idx+1}/{len(symbols_to_scan)}")
            d = get_history(symbol, "6mo")
            if len(d) >= 20:
                c = d.Close.dropna()
                s20 = c.rolling(20).mean().iloc[-1]
                s50 = c.rolling(50).mean().iloc[-1] if len(c) >= 50 else np.nan
                last_close = float(c.iloc[-1])
                if symbol.endswith((".NS", ".BO")):
                    currency = "₹"
                elif symbol.startswith("^"):
                    currency = ""
                else:
                    currency = "$"
                if pd.notna(s50) and last_close > s20 > s50:
                    trend = "Bullish trend"
                elif pd.notna(s50) and last_close < s20 < s50:
                    trend = "Bearish trend"
                else:
                    trend = "Mixed / neutral"
                rows.append({"Symbol":symbol,"Price":f"{currency}{last_close:,.2f}","SMA20":f"{currency}{float(s20):,.2f}","SMA50":f"{currency}{float(s50):,.2f}" if pd.notna(s50) else "—","RSI14":round(float(rsi(c).iloc[-1]),1),"Trend":trend})
        progress.empty()
        st.session_state["scan_result"] = (raw, pd.DataFrame(rows))
    if "scan_result" in st.session_state and st.session_state["scan_result"][0] == raw:
        result = st.session_state["scan_result"][1]
        if not result.empty:
            st.dataframe(result, use_container_width=True, hide_index=True)
            st.download_button("Download scanner CSV", result.to_csv(index=False), "scanner.csv", "text/csv")
        else:
            st.warning("No scanner data returned.")





if page == PAGES[4]:
    st.subheader("Intraday trading toolkit")
    st.caption("Intraday charts and indicators from Yahoo Finance. Quotes can be delayed, incomplete or unavailable; confirm prices with your broker before trading.")

    intraday_symbols = {
        "NIFTY 50": "^NSEI", "NIFTY BANK": "^NSEBANK", "SENSEX": "^BSESN",
        "RELIANCE": "RELIANCE.NS", "HDFCBANK": "HDFCBANK.NS", "ICICIBANK": "ICICIBANK.NS",
        "SBIN": "SBIN.NS", "INFY": "INFY.NS", "TCS": "TCS.NS", "ITC": "ITC.NS",
        "LT": "LT.NS", "AXISBANK": "AXISBANK.NS", "TATAMOTORS": "TATAMOTORS.NS",
        "AAPL (US)": "AAPL", "TSLA (US)": "TSLA"
    }
    controls = st.columns([2, 1, 1])
    selected_name = controls[0].selectbox("Instrument", list(intraday_symbols.keys()), key="intraday_symbol")
    interval = controls[1].selectbox("Candle interval", ["1m", "2m", "5m", "15m", "30m", "60m"], index=2, key="intraday_interval")
    period = controls[2].selectbox("Lookback", ["1d", "5d"], index=1 if interval not in ("1m", "2m") else 0, key="intraday_period")
    ticker = intraday_symbols[selected_name]

    @st.cache_data(ttl=30, show_spinner=False)
    def get_intraday_history(symbol, selected_period, selected_interval):
        try:
            frame = yf.Ticker(symbol).history(period=selected_period, interval=selected_interval, auto_adjust=False)
            if frame is None or frame.empty:
                return pd.DataFrame()
            return frame.dropna(subset=["Open", "High", "Low", "Close"])
        except Exception:
            return pd.DataFrame()

    with st.spinner("Loading intraday price data..."):
        intraday = get_intraday_history(ticker, period, interval)

    if intraday.empty:
        st.warning("Intraday data is unavailable for this instrument and interval. Try another interval or lookback.")
    else:
        intraday = intraday.copy()
        intraday["EMA 9"] = intraday["Close"].ewm(span=9, adjust=False).mean()
        intraday["EMA 20"] = intraday["Close"].ewm(span=20, adjust=False).mean()
        typical_price = (intraday["High"] + intraday["Low"] + intraday["Close"]) / 3
        volume = intraday["Volume"].fillna(0)
        days = intraday.index.date
        session = intraday.loc[days == days[-1]]
        cumulative_volume = volume.groupby(days).cumsum()
        intraday["VWAP"] = (typical_price * volume).groupby(days).cumsum() / cumulative_volume.replace(0, np.nan)

        intraday["RSI 14"] = rsi(intraday["Close"], 14)

        last = intraday.iloc[-1]
        previous_close = float(intraday["Close"].iloc[-2]) if len(intraday) > 1 else float(last["Open"])
        day_change = float(last["Close"]) - previous_close
        day_change_pct = day_change / previous_close * 100 if previous_close else 0
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Price · vs previous candle", f"{last['Close']:,.2f}", f"{day_change:+,.2f} ({day_change_pct:+.2f}%)")
        m2.metric("Session high", f"{session['High'].max():,.2f}")
        m3.metric("Session low", f"{session['Low'].min():,.2f}")
        m4.metric("RSI (14)", f"{last['RSI 14']:.1f}" if pd.notna(last["RSI 14"]) else "—")

        price_fig = go.Figure()
        price_fig.add_trace(go.Scatter(
            x=intraday.index, y=intraday["Close"], name="Price",
            mode="lines", line=dict(width=2.2)
        ))
        price_fig.add_trace(go.Scatter(
            x=intraday.index, y=intraday["EMA 9"], name="EMA 9",
            mode="lines", line=dict(width=1.4)
        ))
        price_fig.add_trace(go.Scatter(
            x=intraday.index, y=intraday["EMA 20"], name="EMA 20",
            mode="lines", line=dict(width=1.4)
        ))
        if intraday["VWAP"].notna().any():
            price_fig.add_trace(go.Scatter(
                x=intraday.index, y=intraday["VWAP"], name="VWAP",
                mode="lines", line=dict(width=1.5, dash="dot")
            ))
        price_fig.update_layout(
            height=520, title="Intraday price line",
            xaxis_title="Time", yaxis_title="Price",
            template=PLOTLY_TEMPLATE, paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG,
            legend_orientation="h"
        )
        st.plotly_chart(price_fig, use_container_width=True, theme=None)

        volume_fig = go.Figure(go.Bar(x=intraday.index, y=volume, name="Volume"))
        volume_fig.update_layout(height=190, title="Intraday volume", template=PLOTLY_TEMPLATE,
                                 paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG, xaxis_title="Time", yaxis_title="Volume")
        st.plotly_chart(volume_fig, use_container_width=True, theme=None)

        st.markdown("**Intraday reference levels**")
        levels = pd.DataFrame([{
            "Open": float(session["Open"].iloc[0]),
            "High": float(session["High"].max()),
            "Low": float(session["Low"].min()),
            "Last": float(last["Close"]),
            "VWAP": float(last["VWAP"]) if pd.notna(last["VWAP"]) else np.nan,
            "EMA 9": float(last["EMA 9"]),
            "EMA 20": float(last["EMA 20"])
        }])
        st.dataframe(levels, use_container_width=True, hide_index=True)
        st.caption("Open, high and low refer to the latest trading session. VWAP resets each session and requires volume data.")
        st.download_button("Download intraday data CSV", intraday.to_csv(), f"{selected_name.lower().replace(' ', '_')}_intraday.csv", "text/csv")



@st.cache_data(ttl=900, show_spinner=False)
def fetch_nse_fii_dii():
    import requests
    import re
    session = requests.Session()
    session.headers.update({"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122 Safari/537.36",
        "Accept":"application/json, text/plain, */*","Referer":"https://www.nseindia.com/reports/fii-dii"})
    session.get("https://www.nseindia.com/", timeout=4)
    response = session.get("https://www.nseindia.com/api/fiidiiTradeReact", timeout=6)
    response.raise_for_status()
    payload = response.json()
    if isinstance(payload, dict):
        payload = payload.get("data", payload.get("records", []))
    if not isinstance(payload, list) or not payload:
        raise ValueError("NSE returned no FII/DII records.")

    rows = {}
    def number(value):
        try:
            return float(str(value).replace(",", "").replace("₹", "").strip())
        except (TypeError, ValueError):
            return None

    for item in payload:
        if not isinstance(item, dict):
            continue
        normalized = {re.sub(r"[^a-z0-9]", "", str(k).lower()): v for k, v in item.items()}
        date_value = next((normalized[k] for k in ("date", "tradingdate", "tradedate") if normalized.get(k)), None)
        if not date_value:
            continue
        dt = pd.to_datetime(date_value, errors="coerce", dayfirst=True)
        if pd.isna(dt):
            continue
        key = dt.strftime("%Y-%m-%d")

        # NSE's combined response contains FII and DII fields in each daily record.
        combined_aliases = {
            "fii_buy": ("fiibuy", "fiibuyvalue", "fiigrossbuy"),
            "fii_sell": ("fiisell", "fiisellvalue", "fiigrosssell"),
            "fii_net": ("fiinet", "fiinetvalue"),
            "dii_buy": ("diibuy", "diibuyvalue", "diigrossbuy"),
            "dii_sell": ("diisell", "diisellvalue", "diigrosssell"),
            "dii_net": ("diinet", "diinetvalue"),
        }
        combined = {
            target: number(next((normalized[name] for name in aliases if normalized.get(name) is not None), None))
            for target, aliases in combined_aliases.items()
        }
        if all(value is not None for value in combined.values()):
            rows[key] = {"date": dt.strftime("%d-%b-%Y"), "date_sort": dt, **combined}
            continue

        # Backward-compatible parsing for NSE responses split into FII and DII category rows.
        category = str(normalized.get("category", normalized.get("investor", normalized.get("clienttype", "")))).lower()
        buy = next((normalized[k] for k in ("buyvalue", "grossbuy", "buy", "purchasevalue") if k in normalized), None)
        sell = next((normalized[k] for k in ("sellvalue", "grosssell", "sell", "salevalue") if k in normalized), None)
        net = next((normalized[k] for k in ("netvalue", "net", "netpurchase") if k in normalized), None)
        values = [number(v) for v in (buy, sell, net)]
        if any(value is None for value in values):
            continue
        row = rows.setdefault(key, {"date": dt.strftime("%d-%b-%Y"), "date_sort": dt})
        if "fii" in category or "fpi" in category:
            row.update({"fii_buy": values[0], "fii_sell": values[1], "fii_net": values[2]})
        elif "dii" in category:
            row.update({"dii_buy": values[0], "dii_sell": values[1], "dii_net": values[2]})

    required = ("fii_buy", "fii_sell", "fii_net", "dii_buy", "dii_sell", "dii_net")
    records = [row for row in rows.values() if all(row.get(field) is not None for field in required)]
    df = pd.DataFrame(records)
    if df.empty:
        raise ValueError("NSE response did not contain complete daily FII and DII records.")
    return df.sort_values("date_sort", ascending=False).drop_duplicates("date_sort").reset_index(drop=True)

@st.cache_data(ttl=900, show_spinner=False)
def fetch_fii_dii():
    try:
        return fetch_nse_fii_dii(), None
    except Exception as e:
        return pd.DataFrame(), str(e)

if page == PAGES[5]:
    st.subheader("FII / DII tracker · NSE")
    st.markdown("[Open NSE official FII/DII report](https://www.nseindia.com/reports/fii-dii)")
    st.caption("NSE-only daily cash-market data. This is separate from live intraday prices and is generally published after market close.")
    if "fii_dii_data" not in st.session_state:
        st.info("Load FII/DII history when you need it. Keeping this request on-demand helps the dashboard open faster.")
    if st.button("Load / refresh NSE FII/DII data"):
        with st.spinner("Requesting the latest available NSE FII/DII report..."):
            data, error = fetch_fii_dii()
        st.session_state["fii_dii_data"] = data
        st.session_state["fii_dii_error"] = error
    if "fii_dii_data" in st.session_state:
        data = st.session_state["fii_dii_data"]
        error = st.session_state.get("fii_dii_error")
        if data.empty:
            st.error("NSE FII/DII data is currently unavailable.")
            st.caption(f"NSE error: {error}")
            st.info("Open the official NSE report link above to check the latest published figures. No values are fabricated.")
        else:
            # Show the latest five trading sessions (one trading week), one row per day.
            history = data.head(5).copy().sort_values("date_sort")
            latest = data.iloc[0]
            a,b = st.columns(2)
            a.metric("Latest FII/FPI net (₹ crore)", f"{latest.fii_net:,.2f}")
            b.metric("Latest DII net (₹ crore)", f"{latest.dii_net:,.2f}")
            st.caption(f"Source: NSE · Latest available date: {latest.date_sort:%d %b %Y} · {len(history)} of 5 sessions available")
            totals = history[["fii_buy","fii_sell","fii_net","dii_buy","dii_sell","dii_net"]].sum()
            c1,c2,c3 = st.columns(3)
            c1.metric(f"FII net · {len(history)} sessions", f"₹{totals.fii_net:,.2f} Cr")
            c2.metric(f"DII net · {len(history)} sessions", f"₹{totals.dii_net:,.2f} Cr")
            c3.metric("Combined net", f"₹{totals.fii_net + totals.dii_net:,.2f} Cr")
            trend = history.set_index("date_sort")[["fii_net","dii_net"]].rename(columns={"fii_net":"FII/FPI net","dii_net":"DII net"})
            if len(history) > 1: st.line_chart(trend, use_container_width=True)
            table = history[["date","fii_buy","fii_sell","fii_net","dii_buy","dii_sell","dii_net"]].rename(columns={
                "date":"Date","fii_buy":"FII Buy (₹ Cr)","fii_sell":"FII Sell (₹ Cr)","fii_net":"FII Net (₹ Cr)",
                "dii_buy":"DII Buy (₹ Cr)","dii_sell":"DII Sell (₹ Cr)","dii_net":"DII Net (₹ Cr)"
            })
            st.dataframe(table.iloc[::-1], use_container_width=True, hide_index=True)
            st.download_button("Download FII/DII CSV", table.to_csv(index=False), "fii_dii_history.csv", "text/csv")
            st.caption("Daily cash flows in ₹ crore. Totals cover only the dates shown.")

if page == PAGES[6]:
    st.subheader("Position sizing and risk")
    st.markdown('<div class="section-note">Estimate position size from capital, stop distance and chosen risk.</div>', unsafe_allow_html=True)
    a,b = st.columns(2)
    with a:
        capital = st.number_input("Trading capital (₹)", min_value=0.0, value=100000.0, step=5000.0)
        risk_pct = st.slider("Risk per trade (%)", 0.1, 5.0, 1.0, 0.1)
        entry = st.number_input("Entry price (₹)", min_value=0.0, value=500.0)
        stop = st.number_input("Stop-loss price (₹)", min_value=0.0, value=490.0)
    with b:
        target = st.number_input("Target price (₹)", min_value=0.0, value=530.0)
        lot = st.number_input("Quantity step / lot size", min_value=1, value=1)
    if entry > 0 and stop > 0 and entry != stop:
        risk_budget = capital*risk_pct/100
        unit_risk = abs(entry-stop)
        quantity = int(risk_budget/unit_risk)//int(lot)*int(lot)
        st.metric("Risk budget", f"₹{risk_budget:,.2f}")
        st.metric("Indicative quantity", f"{quantity:,}")
        st.metric("Risk at stop", f"₹{quantity*unit_risk:,.2f}")
        st.metric("Reward / risk", f"1 : {abs(target-entry)/unit_risk:.2f}")
    else: st.warning("Enter a positive entry and a different positive stop.")

if page == PAGES[7]:
    st.subheader("Paper trading journal")
    st.caption("Paper trades stay in this session only. Download a CSV before refreshing or closing this tab.")
    columns = ["Date","Symbol","Side","Entry","Exit","Quantity","Stop Loss","Notes"]
    trades = st.session_state.get("paper_trades", pd.DataFrame(columns=columns))
    with st.form("paper_trade"):
        a,b,c = st.columns(3)
        with a:
            trade_date = st.date_input("Trade date", date.today())
            symbol = st.text_input("Symbol", "RELIANCE")
            side = st.selectbox("Side", ["BUY","SELL"])
        with b:
            buy = st.number_input("Entry", min_value=0.0, value=0.0)
            sell = st.number_input("Exit (0 if open)", min_value=0.0, value=0.0)
            quantity = st.number_input("Quantity", min_value=1, value=1)
        with c:
            sl = st.number_input("Stop loss", min_value=0.0, value=0.0)
            notes = st.text_input("Notes")
        submitted = st.form_submit_button("Save paper trade")
        if submitted and (not symbol.strip() or buy <= 0):
            st.warning("Enter a symbol and a positive entry price.")
        elif submitted:
            new = pd.DataFrame([{"Date":str(trade_date),"Symbol":symbol.upper(),"Side":side,"Entry":buy,"Exit":sell,"Quantity":quantity,"Stop Loss":sl,"Notes":notes}])
            st.session_state["paper_trades"] = pd.concat([trades, new], ignore_index=True)
            st.success("Paper trade saved in this session.")
            st.rerun()
    if not trades.empty:
        view = trades.copy()
        view["P/L before costs"] = np.where(view.Exit>0,(view.Exit-view.Entry)*view.Quantity*np.where(view.Side=="BUY",1,-1),np.nan)
        closed = view["P/L before costs"].dropna().astype(float)
        pending = view.index[view.Exit == 0].tolist()
        metrics = st.columns(4)
        metrics[0].metric("Open", len(pending))
        metrics[1].metric("Closed", len(closed))
        metrics[2].metric("Win rate", f"{(closed>0).mean():.1%}" if len(closed) else "—")
        metrics[3].metric("Realized P/L", f"{closed.sum():+,.2f}" if len(closed) else "—")
        st.caption("Closed trades only, before costs. Use one currency for all journal entries.")
        if pending:
            with st.form("close_trade", clear_on_submit=True):
                row = st.selectbox("Open trade", pending, format_func=lambda i: f"#{i+1} · {view.at[i,'Symbol']} · {view.at[i,'Side']} @ {view.at[i,'Entry']}")
                exit_price = st.number_input("Closing price", min_value=0.0, step=0.01, key="journal_close_price")
                if st.form_submit_button("Close paper trade"):
                    if exit_price > 0:
                        trades.at[row, "Exit"] = exit_price
                        st.session_state["paper_trades"] = trades
                        st.rerun()
                    else:
                        st.warning("Enter a positive closing price.")
        st.dataframe(view,use_container_width=True,hide_index=True)
        st.download_button("Download paper journal CSV",view.to_csv(index=False),"paper_trades_backup.csv","text/csv")

if page == PAGES[11]:
    st.subheader("Official resources")
    st.caption("Curated links to Indian exchanges, regulators, government departments and financial-market institutions. These links open official websites; they do not automatically provide live data to this dashboard.")
    resource_groups = {
        "Stock Exchanges": {
            "NSE India":"https://www.nseindia.com/",
            "NSE Market Data":"https://www.nseindia.com/market-data",
            "BSE India":"https://www.bseindia.com/",
            "NSE India VIX":"https://www.nseindia.com/market-data/live-market-indices",
        },
        "F&O and Derivatives": {
            "NSE Equity Derivatives":"https://www.nseindia.com/market-data/equity-derivatives",
            "NSE Contract Information":"https://www.nseindia.com/market-data/securities-available-for-trading",
            "NSE Clearing":"https://www.nscclindia.com/",
            "BSE Derivatives":"https://www.bseindia.com/markets/Derivatives/DeriReports/deriReports.aspx",
            "India Clearing Corporation":"https://www.icclindia.com/",
        },
        "Commodities": {
            "Multi Commodity Exchange (MCX)":"https://www.mcxindia.com/",
            "National Commodity & Derivatives Exchange (NCDEX)":"https://www.ncdex.com/",
        },
        "FII/FPI and DII": {
            "NSE FII/DII Activity":"https://www.nseindia.com/reports/fii-dii",
            "NSDL FPI Reports":"https://www.fpi.nsdl.co.in/web/Reports/Latest.aspx",
            "CDSL":"https://www.cdslindia.com/",
            "NSDL":"https://nsdl.co.in/",
        },
        "Corporate Filings and IPOs": {
            "NSE Corporate Filings":"https://www.nseindia.com/companies-listing/corporate-filings-announcements",
            "BSE Corporate Announcements":"https://www.bseindia.com/corporates/ann.html",
            "Ministry of Corporate Affairs":"https://www.mca.gov.in/",
            "SEBI Public Issues and Disclosures":"https://www.sebi.gov.in/",
        },
        "Regulators and Investor Protection": {
            "SEBI":"https://www.sebi.gov.in/",
            "SEBI Investor Portal":"https://investor.sebi.gov.in/",
            "SEBI SCORES Complaints":"https://scores.sebi.gov.in/",
            "SMART ODR":"https://smartodr.in/",
            "IFSCA":"https://www.ifsca.gov.in/",
            "PFRDA":"https://www.pfrda.org.in/",
            "IRDAI":"https://irdai.gov.in/",
            "IEPFA":"https://www.iepf.gov.in/",
        },
        "Banking and Forex": {
            "Reserve Bank of India":"https://www.rbi.org.in/",
            "RBI Database on Indian Economy":"https://data.rbi.org.in/",
            "CCIL":"https://www.ccilindia.com/",
            "Financial Benchmarks India (FBIL)":"https://www.fbil.org.in/",
            "FEDAI":"https://www.fedai.org.in/",
        },
        "Economic Indicators and Government Data": {
            "Ministry of Statistics and Programme Implementation":"https://www.mospi.gov.in/",
            "Ministry of Finance":"https://finmin.gov.in/",
            "Union Budget of India":"https://www.indiabudget.gov.in/",
            "Press Information Bureau":"https://pib.gov.in/",
            "Open Government Data Platform":"https://www.data.gov.in/",
        },
        "Mutual Funds and Depositories": {
            "Association of Mutual Funds in India (AMFI)":"https://www.amfiindia.com/",
            "AMFI NAV":"https://www.amfiindia.com/net-asset-value/nav",
            "National Institute of Securities Markets (NISM)":"https://www.nism.ac.in/",
        },
    }
    search_resource = st.text_input("Search official resources", placeholder="Search NSE, FII, RBI, IPO, mutual funds...")
    for category, resources in resource_groups.items():
        filtered = {name:url for name,url in resources.items() if search_resource.lower() in name.lower() or search_resource.lower() in category.lower()}
        if filtered:
            with st.expander(f"{category} ({len(filtered)})", expanded=bool(search_resource)):
                for label, url in filtered.items():
                    st.markdown(f"- **[{label}]({url})**")
    st.caption(f"{sum(len(items) for items in resource_groups.values())} official resource links across {len(resource_groups)} categories.")
    st.markdown("**Important:** These are links to official institutional websites, not guaranteed live-data feeds or APIs. No broker connection, credentials, or order execution. Options payoff uses manual inputs. Verify prices, expiry dates, lot sizes, and charges with official exchange/broker sources before trading.")
if page == PAGES[8]:
    st.subheader("⭐ Favourite stocks & watchlists")
    st.markdown('<div class="section-note">Keep your preferred Indian and US symbols together and review their latest available quotes.</div>', unsafe_allow_html=True)

    starter_watchlists = {
        "India starter": ["RELIANCE.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS", "TCS.NS"],
    }
    if "personal_watchlists" not in st.session_state:
        st.session_state["personal_watchlists"] = {name: tickers.copy() for name, tickers in starter_watchlists.items()}

    watchlists = st.session_state["personal_watchlists"]
    if not watchlists:
        watchlists["My Watchlist"] = []

    top_left, top_right = st.columns([3, 2])
    with top_left:
        active_watchlist = st.selectbox("Select watchlist", list(watchlists.keys()), key="active_watchlist")
    with top_right:
        st.metric("Saved symbols in this list", len(watchlists.get(active_watchlist, [])))

    with st.form("create_watchlist_form", clear_on_submit=True):
        new_name_col, create_col = st.columns([3, 1])
        with new_name_col:
            new_watchlist_name = st.text_input("Create a watchlist", placeholder="Example: Swing trades")
        with create_col:
            st.markdown("<div style='height: 1.85rem'></div>", unsafe_allow_html=True)
            create_submitted = st.form_submit_button("＋ Create", use_container_width=True)
        if create_submitted:
            clean_name = new_watchlist_name.strip()
            if not clean_name:
                st.warning("Enter a name for the new watchlist.")
            elif clean_name in watchlists:
                st.warning("A watchlist with that name already exists.")
            elif len(clean_name) > 32:
                st.warning("Keep watchlist names within 32 characters.")
            else:
                watchlists[clean_name] = []
                st.session_state["personal_watchlists"] = watchlists
                st.success(f"Created {clean_name}.")
                st.rerun()

    with st.form("add_watchlist_symbol_form", clear_on_submit=True):
        add_symbol_col, add_button_col = st.columns([3, 1])
        with add_symbol_col:
            new_ticker = st.text_input("Add a stock symbol", placeholder="RELIANCE.NS, AAPL, MSFT")
        with add_button_col:
            st.markdown("<div style='height: 1.85rem'></div>", unsafe_allow_html=True)
            add_submitted = st.form_submit_button("＋ Add stock", use_container_width=True)
        if add_submitted:
            ticker = new_ticker.strip().upper()
            valid_ticker = bool(ticker) and len(ticker) <= 24 and all(ch.isalnum() or ch in ".-^=" for ch in ticker)
            if not valid_ticker:
                st.warning("Enter one valid Yahoo Finance ticker, for example RELIANCE.NS or AAPL.")
            elif ticker in watchlists[active_watchlist]:
                st.info(f"{ticker} is already in {active_watchlist}.")
            else:
                watchlists[active_watchlist].append(ticker)
                st.session_state["personal_watchlists"] = watchlists
                st.success(f"Added {ticker} to {active_watchlist}.")
                st.rerun()

    current_tickers = watchlists.get(active_watchlist, [])
    manage_left, manage_right = st.columns([3, 1])
    with manage_left:
        remove_ticker = st.selectbox("Remove a symbol", ["Select a symbol"] + current_tickers, key="remove_watchlist_ticker")
    with manage_right:
        st.markdown("<div style='height: 1.85rem'></div>", unsafe_allow_html=True)
        if st.button("Remove", use_container_width=True, disabled=remove_ticker == "Select a symbol"):
            watchlists[active_watchlist].remove(remove_ticker)
            st.session_state["personal_watchlists"] = watchlists
            st.session_state.pop("remove_watchlist_ticker", None)
            st.rerun()

    st.markdown("#### Live watchlist snapshot")
    if current_tickers:
        with st.spinner("Loading watchlist quotes..."):
            watchlist_quotes = get_watchlist_quotes(tuple(current_tickers))
        watchlist_rows = []
        for ticker in current_tickers:
            quote = watchlist_quotes.get(ticker)
            currency = ticker_currency(ticker)
            if quote:
                price = f"{currency}{quote[0]:,.2f}"
                change = f"{currency}{quote[1]:+,.2f}" if quote[1] is not None else "—"
                change_pct = f"{quote[2]:+.2f}%" if quote[2] is not None else "—"
                status = "Quote available"
            else:
                price, change, change_pct, status = "Unavailable", "—", "—", "No quote returned"
            market = "India" if ticker.endswith((".NS", ".BO")) else ("Index" if ticker.startswith("^") else "US / international")
            watchlist_rows.append({
                "Symbol": ticker,
                "Market": market,
                "Last price": price,
                "Change": change,
                "Change %": change_pct,
                "Data status": status,
            })
        st.dataframe(pd.DataFrame(watchlist_rows), use_container_width=True, hide_index=True)
        st.caption("Watchlist quotes use the existing Yahoo Finance source and may be delayed, stale or unavailable. Watchlist quotes are cached for up to 9 seconds.")
    else:
        st.info("This watchlist is empty. Add a ticker above to start tracking it.")

    with st.expander("Backup and restore watchlists"):
        st.caption("Watchlists are held in this active Streamlit session. Download a JSON backup to keep them, then upload that file to restore them in a later session.")
        watchlist_json = json.dumps(watchlists, indent=2)
        st.download_button(
            "Download watchlists backup",
            data=watchlist_json,
            file_name="rakesh_market_watchlists.json",
            mime="application/json",
            use_container_width=True,
        )
        uploaded_watchlists = st.file_uploader("Restore watchlists from JSON", type=["json"], key="watchlist_restore_upload")
        if uploaded_watchlists is not None and st.button("Restore uploaded watchlists", key="restore_watchlists_button"):
            try:
                restored = json.loads(uploaded_watchlists.getvalue().decode("utf-8"))
                if not isinstance(restored, dict) or not restored:
                    raise ValueError("The file must contain a non-empty object of watchlist names and ticker lists.")
                cleaned = {}
                for name, tickers in restored.items():
                    if not isinstance(name, str) or not name.strip() or not isinstance(tickers, list):
                        raise ValueError("Each watchlist must have a name and a list of ticker symbols.")
                    clean_tickers = []
                    for item in tickers:
                        ticker = str(item).strip().upper()
                        if ticker and len(ticker) <= 24 and all(ch.isalnum() or ch in ".-^=" for ch in ticker) and ticker not in clean_tickers:
                            clean_tickers.append(ticker)
                    cleaned[name.strip()[:32]] = clean_tickers
                if not cleaned:
                    raise ValueError("No valid watchlists were found.")
                st.session_state["personal_watchlists"] = cleaned
                st.success("Watchlists restored successfully.")
                st.rerun()
            except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
                st.error(f"Could not restore this backup: {error}")

    with st.expander("Delete a watchlist"):
        deletable_lists = list(watchlists.keys())
        if len(deletable_lists) > 1:
            list_to_delete = st.selectbox("Choose a watchlist to delete", deletable_lists, key="delete_watchlist_choice")
            if st.button("Delete selected watchlist", key="delete_watchlist_button"):
                del watchlists[list_to_delete]
                st.session_state["personal_watchlists"] = watchlists
                st.session_state.pop("active_watchlist", None)
                st.session_state.pop("remove_watchlist_ticker", None)
                st.session_state.pop("delete_watchlist_choice", None)
                st.rerun()
        else:
            st.caption("Keep at least one watchlist. You can remove all its symbols instead.")

# ---------- Portfolio analytics: session holdings and CSV backup ----------
if page == PAGES[9]:
    st.subheader("Portfolio analytics")
    st.caption("Manually entered holdings valued using available Yahoo Finance quotes. Not connected to a broker.")
    columns = ["Symbol", "Quantity", "Average Cost"]
    if "portfolio_holdings" not in st.session_state:
        st.session_state["portfolio_holdings"] = []
    with st.form("portfolio_add_holding", clear_on_submit=True):
        a, b, d = st.columns([2, 1, 1])
        symbol = a.text_input("Yahoo Finance symbol", placeholder="RELIANCE.NS or RELIANCE.BO")
        quantity = b.number_input("Quantity", min_value=0.0001, value=1.0, step=1.0)
        avg_cost = d.number_input("Average buy price", min_value=0.01, value=100.0, step=1.0)
        submitted = st.form_submit_button("Add holding")
        if submitted:
            ticker = symbol.strip().upper()
            valid = ticker.endswith((".NS", ".BO")) and len(ticker) <= 24 and len(ticker)>3
            if not valid:
                st.warning("Use an INR-listed symbol ending in .NS or .BO.")
            else:
                holdings = st.session_state["portfolio_holdings"]
                old = next((x for x in holdings if x["Symbol"] == ticker), None)
                if old:
                    total_qty = float(old["Quantity"]) + float(quantity)
                    old["Average Cost"] = (float(old["Quantity"]) * float(old["Average Cost"]) + float(quantity) * float(avg_cost)) / total_qty
                    old["Quantity"] = total_qty
                else:
                    holdings.append({"Symbol": ticker, "Quantity": float(quantity), "Average Cost": float(avg_cost)})
                st.session_state["portfolio_holdings"] = holdings
                st.rerun()
    holdings = st.session_state["portfolio_holdings"]
    if holdings:
        quote_map = get_watchlist_quotes(tuple(x["Symbol"] for x in holdings))
        rows = []
        for holding in holdings:
            quote = quote_map.get(holding["Symbol"])
            price = float(quote[0]) if quote else np.nan
            invested = float(holding["Quantity"]) * float(holding["Average Cost"])
            value = float(holding["Quantity"]) * price if pd.notna(price) else np.nan
            pnl = value - invested if pd.notna(value) else np.nan
            rows.append({"Symbol": holding["Symbol"], "Quantity": holding["Quantity"], "Average Cost": holding["Average Cost"],
                         "Latest Price": price, "Invested": invested, "Market Value": value, "Unrealized P/L": pnl,
                         "Return %": pnl / invested * 100 if pd.notna(pnl) and invested else np.nan})
        pf = pd.DataFrame(rows)
        invested_total = pf["Invested"].sum()
        value_total = pf["Market Value"].sum(min_count=len(pf))
        if pd.isna(value_total): st.warning("Missing quotes. Portfolio totals are unavailable.")
        pnl_total = value_total - invested_total if pd.notna(value_total) else np.nan
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Invested", f"₹{invested_total:,.2f}")
        m2.metric("Quoted value", f"₹{value_total:,.2f}" if pd.notna(value_total) else "Unavailable")
        m3.metric("Unrealized P/L", f"₹{pnl_total:+,.2f}" if pd.notna(pnl_total) else "Unavailable")
        m4.metric("Return", f"{pnl_total / invested_total * 100:+.2f}%" if pd.notna(pnl_total) and invested_total else "Unavailable")
        st.dataframe(pf, use_container_width=True, hide_index=True)
        alloc = pf.dropna(subset=["Market Value"])
        if not alloc.empty and alloc["Market Value"].sum() > 0:
            fig_alloc = go.Figure(go.Pie(labels=alloc["Symbol"], values=alloc["Market Value"], hole=0.62))
            fig_alloc.update_layout(title="Portfolio allocation", height=350, template=PLOTLY_TEMPLATE, paper_bgcolor=PLOT_BG, plot_bgcolor=PLOT_BG)
            st.plotly_chart(fig_alloc, use_container_width=True, theme=None)
        remove = st.selectbox("Remove holding", ["Select"] + [x["Symbol"] for x in holdings], key="portfolio_remove")
        if st.button("Remove selected holding", key="portfolio_remove_btn", disabled=remove == "Select"):
            st.session_state["portfolio_holdings"] = [x for x in holdings if x["Symbol"] != remove]
            st.rerun()
        st.download_button("Download portfolio CSV backup", pd.DataFrame(holdings, columns=columns).to_csv(index=False), "rakesh_portfolio_backup.csv", "text/csv")
    else:
        st.info("Your portfolio is empty. Add a holding above to begin tracking.")
    st.caption("Holdings are stored in this Streamlit session and may reset after a restart. Download a CSV backup regularly. Quotes may be delayed or unavailable.")

if page == PAGES[10]:
    render_india_trader_lab()

st.divider()
st.caption("Rakesh Market Analysis · Educational research and paper trading only · Not investment advice")