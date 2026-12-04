"""India-focused research toolkit inspired by Jakeschincariol/day-trader-skill.

Long-only, cash/index research helpers. No broker connection or order execution.
Yahoo Finance data is unofficial and may be delayed or incomplete.
"""
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yfinance as yf

IST = ZoneInfo("Asia/Kolkata")
NSE_UNIVERSE = {
    "NIFTY 50": "^NSEI",
    "BANK NIFTY": "^NSEBANK",
    "RELIANCE": "RELIANCE.NS",
    "HDFCBANK": "HDFCBANK.NS",
    "ICICIBANK": "ICICIBANK.NS",
    "INFY": "INFY.NS",
    "TCS": "TCS.NS",
    "SBIN": "SBIN.NS",
    "ITC": "ITC.NS",
    "LT": "LT.NS",
    "AXISBANK": "AXISBANK.NS",
    "KOTAKBANK": "KOTAKBANK.NS",
    "BAJFINANCE": "BAJFINANCE.NS",
    "BHARTIARTL": "BHARTIARTL.NS",
    "TATAMOTORS": "TATAMOTORS.NS",
    "SUNPHARMA": "SUNPHARMA.NS",
}


def _history(symbol, period="5d", interval="5m"):
    try:
        frame = yf.Ticker(symbol).history(
            period=period, interval=interval, auto_adjust=True
        )
        if frame is None or frame.empty:
            return pd.DataFrame()
        frame = frame.dropna(how="all").copy()
        if frame.index.tz is None:
            frame.index = frame.index.tz_localize("UTC")
        return frame.tz_convert(IST)
    except Exception:
        return pd.DataFrame()


def _rsi(close, period=14):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / period, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / period, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - (100 / (1 + rs))


def _today(frame):
    if frame.empty:
        return frame
    today = datetime.now(IST).date()
    return frame[frame.index.date == today].copy()


def render_ai_day_trader(st, pd_module=pd, np_module=np):
    """Render the India Day Trader tab inside the existing Streamlit app."""
    st.subheader("India AI Day Trader")
    st.caption(
        "Research workflow inspired by the open-source Day Trader Skill: scan → "
        "entry check → exit plan → simulation → position sizing → risk gate. "
        "NSE session: 09:15–15:30 IST. Long-only research; no broker orders."
    )

    left, right = st.columns([2, 1])
    with left:
        selected_names = st.multiselect(
            "Scan universe",
            list(NSE_UNIVERSE),
            default=["NIFTY 50", "BANK NIFTY", "RELIANCE", "HDFCBANK", "ICICIBANK", "INFY"],
            key="india_dt_universe",
        )
    with right:
        interval = st.selectbox("Intraday candles", ["5m", "15m"], index=0, key="india_dt_interval")
        max_loss = st.number_input(
            "Maximum planned loss per trade (₹)",
            min_value=50.0, max_value=100000.0, value=500.0, step=50.0,
            key="india_dt_max_loss",
        )
    if not selected_names:
        st.info("Choose at least one symbol to scan.")
        return

    rows = []
    frames = {}
    now = datetime.now(IST)
    market_open = now.replace(hour=9, minute=15, second=0, microsecond=0)
    market_close = now.replace(hour=15, minute=30, second=0, microsecond=0)
    for name in selected_names:
        ticker = NSE_UNIVERSE[name]
        frame = _history(ticker, "5d", interval)
        frames[name] = frame
        day = _today(frame)
        if day.empty or len(day) < 2:
            rows.append({"Symbol": name, "Last": np.nan, "Change %": np.nan, "RSI(14)": np.nan, "ORB status": "No intraday data"})
            continue
        close = day["Close"].dropna()
        prev_close = float(close.iloc[-2]) if len(close) > 1 else np.nan
        last = float(close.iloc[-1])
        change = ((last / prev_close) - 1) * 100 if prev_close and np.isfinite(prev_close) else np.nan
        rsi_series = _rsi(frame["Close"].dropna())
        rsi_value = float(rsi_series.iloc[-1]) if not rsi_series.empty and pd.notna(rsi_series.iloc[-1]) else np.nan
        orb_bars = max(1, 15 // (5 if interval == "5m" else 15))
        if now < market_open.replace(minute=30):
            status = "Opening range forming"
        elif len(day) <= orb_bars:
            status = "Waiting for breakout"
        else:
            opening = day.iloc[:orb_bars]
            post = day.iloc[orb_bars:]
            range_high = float(opening["High"].max())
            trigger = post[post["Close"] > range_high]
            status = "Bullish ORB trigger" if not trigger.empty else "No confirmed breakout"
        rows.append({
            "Symbol": name, "Last": last, "Change %": change,
            "RSI(14)": rsi_value, "ORB status": status,
        })

    scan = pd.DataFrame(rows)
    st.markdown("#### Market scan")
    st.dataframe(
        scan.style.format({"Last": "₹{:,.2f}", "Change %": "{:+.2f}%", "RSI(14)": "{:.1f}"}, na_rep="—"),
        use_container_width=True, hide_index=True
    )
    st.caption(
        "ORB uses the first 15 minutes of the NSE session and requires a completed candle "
        "to close above that range. This is a long-side signal only. Quotes are Yahoo Finance "
        "data and must be verified with your broker/exchange."
    )

    st.divider()
    st.markdown("#### Entry, exit and position-size planner")
    candidates = [name for name in selected_names if not frames[name].empty]
    chosen = st.selectbox("Choose symbol to plan", candidates or selected_names, key="india_dt_plan_symbol")
    frame = frames.get(chosen, pd.DataFrame())
    day = _today(frame)
    entry = stop = target = None
    signal = "No usable intraday candles"
    if not day.empty:
        orb_bars = max(1, 15 // (5 if interval == "5m" else 15))
        if len(day) > orb_bars:
            opening = day.iloc[:orb_bars]
            after = day.iloc[orb_bars:]
            range_high = float(opening["High"].max())
            range_low = float(opening["Low"].min())
            breaks = after[after["Close"] > range_high]
            if not breaks.empty:
                trigger_bar = breaks.iloc[0]
                entry = float(trigger_bar["Close"])
                stop = range_low
                risk_per_unit = entry - stop
                if risk_per_unit > 0:
                    target = entry + 2 * risk_per_unit
                    signal = "TRIGGERED — completed candle closed above opening range"
                else:
                    signal = "Blocked — opening-range low is not below entry"
            else:
                signal = "WAITING — no completed close above the opening range"
        else:
            signal = "WAITING — opening range is not complete"
    st.write(f"**{chosen}:** {signal}")
    if entry is not None and stop is not None and target is not None:
        risk_per_unit = entry - stop
        qty = int(max_loss // risk_per_unit) if risk_per_unit > 0 else 0
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Illustrative entry", f"₹{entry:,.2f}")
        c2.metric("Stop reference", f"₹{stop:,.2f}")
        c3.metric("2R target", f"₹{target:,.2f}")
        c4.metric("Risk-based quantity", f"{qty:,}")
        st.caption(
            f"Estimated loss at stop: ₹{qty * risk_per_unit:,.2f} before charges/slippage. "
            "Quantity is a simple cash-equity unit calculation, not an F&O lot-size calculator."
        )
        if qty <= 0:
            st.warning("Risk per share exceeds the selected maximum loss. Skip this setup.")
        elif qty * entry > 0:
            st.info(f"Approximate cash required: ₹{qty * entry:,.2f}. Check liquidity, costs and actual fills.")
    else:
        st.info("A stop/target plan appears only after a confirmed opening-range breakout.")

    st.divider()
    st.markdown("#### Time Machine — 10,000 path simulations")
    st.caption(
        "Bootstraps observed 5-minute close-to-close returns from the downloaded recent "
        "intraday sample. This is a simplified educational scenario test, not the source "
        "repository's full 60-session historical replay and not a forecast."
    )
    if entry is not None and stop is not None and target is not None and not frame.empty:
        returns = frame["Close"].pct_change().replace([np.inf, -np.inf], np.nan).dropna().tail(500).to_numpy()
        returns = returns[np.isfinite(returns)]
        if len(returns) >= 20:
            horizon = 60
            rng = np.random.default_rng(42)
            sampled = rng.choice(returns, size=(10000, horizon), replace=True)
            paths = entry * np.cumprod(1 + sampled, axis=1)
            hit_target = np.zeros(10000, dtype=bool)
            hit_stop = np.zeros(10000, dtype=bool)
            unresolved = np.ones(10000, dtype=bool)
            for col in range(horizon):
                values = paths[:, col]
                target_now = unresolved & (values >= target)
                stop_now = unresolved & (values <= stop)
                hit_target |= target_now
                hit_stop |= stop_now
                unresolved &= ~(target_now | stop_now)
            a, b, c = st.columns(3)
            a.metric("Target first", f"{hit_target.mean() * 100:.1f}%")
            b.metric("Stop first", f"{hit_stop.mean() * 100:.1f}%")
            c.metric("Neither in horizon", f"{unresolved.mean() * 100:.1f}%")
            st.caption(f"10,000 simulated paths × {horizon} candles, seeded for repeatability; based on {len(returns)} recent return observations.")
        else:
            st.warning("Not enough recent intraday returns to run the simulation.")
    else:
        st.info("Confirm an ORB setup first to enable the path simulation.")

    st.divider()
    st.markdown("#### Risk gate")
    st.write("The planner applies a basic max-loss check only. It does not submit orders.")
    st.write(
        "- Every proposed trade needs a defined stop.\n"
        "- Quantity is capped by the rupee loss limit entered above.\n"
        "- This tab does not support options, short selling, broker APIs or live execution.\n"
        "- Paper-test and independently verify all inputs before considering any trade."
    )
