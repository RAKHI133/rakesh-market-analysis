"""India-adapted Trader Lab for Rakesh Market Analysis.

Research and paper-trading tools only. Yahoo Finance data is unofficial and may be delayed.
"""
from datetime import datetime, time
from zoneinfo import ZoneInfo
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf

IST = ZoneInfo("Asia/Kolkata")
UNIVERSE = {
    "NIFTY 50": "^NSEI", "BANK NIFTY": "^NSEBANK",
    "RELIANCE": "RELIANCE.NS", "HDFCBANK": "HDFCBANK.NS",
    "ICICIBANK": "ICICIBANK.NS", "SBIN": "SBIN.NS", "INFY": "INFY.NS",
    "TCS": "TCS.NS", "ITC": "ITC.NS", "LT": "LT.NS",
    "BHARTIARTL": "BHARTIARTL.NS", "AXISBANK": "AXISBANK.NS",
    "BAJFINANCE": "BAJFINANCE.NS", "TATAMOTORS": "TATAMOTORS.NS",
    "MARUTI": "MARUTI.NS", "SUNPHARMA": "SUNPHARMA.NS",
    "NTPC": "NTPC.NS", "TATASTEEL": "TATASTEEL.NS",
}

@st.cache_data(ttl=60, show_spinner=False)
def history(symbol, period="60d", interval="5m"):
    try:
        frame = yf.Ticker(symbol).history(period=period, interval=interval, auto_adjust=True)
        if frame is None or frame.empty:
            return pd.DataFrame()
        frame = frame.dropna(subset=["Open", "High", "Low", "Close"])
        idx = pd.to_datetime(frame.index)
        if idx.tz is None:
            idx = idx.tz_localize("UTC")
        frame.index = idx.tz_convert(IST)
        return frame
    except Exception:
        return pd.DataFrame()

def money(value):
    return f"₹{value:,.2f}"

def render():
    st.subheader("India Trader Lab")
    st.caption("Adapted from the Day Trader Skill guide: scan → news → entry → exit → replay → budget → risk → paper confirmation.")
    st.warning("Research and paper trading only. Yahoo Finance data is unofficial, can be delayed or incomplete, and is not a broker feed. No orders are placed.")

    scan_tab, plan_tab, replay_tab, news_tab, risk_tab = st.tabs([
        "🔎 Breakout scanner", "🎯 Entry & exit planner", "⏪ Time Machine",
        "📰 News & earnings", "🛡️ Risk gate & alerts"
    ])

    with scan_tab:
        st.markdown("**NSE opening-range breakout scan**")
        symbols = st.multiselect("Symbols to scan", list(UNIVERSE), default=["NIFTY 50", "BANK NIFTY", "RELIANCE", "HDFCBANK", "ICICIBANK"])
        range_minutes = st.selectbox("Opening range", [15, 30], index=0)
        if st.button("Run India breakout scan", key="itl_scan"):
            results = []
            for name in symbols:
                df = history(UNIVERSE[name], "5d", "5m")
                if df.empty:
                    results.append({"Symbol": name, "Status": "Data unavailable"})
                    continue
                today = df[df.index.date == df.index[-1].date()]
                if len(today) < max(3, range_minutes // 5 + 1):
                    results.append({"Symbol": name, "Status": "Insufficient intraday candles"})
                    continue
                bars = range_minutes // 5
                opening = today.iloc[:bars]
                after = today.iloc[bars:]
                hi, lo = float(opening.High.max()), float(opening.Low.min())
                last = float(today.Close.iloc[-1])
                if not after.empty and (after.Close > hi).any():
                    status = "Bullish breakout"
                elif not after.empty and (after.Close < lo).any():
                    status = "Bearish breakdown"
                elif last > hi:
                    status = "Above range · confirm close"
                elif last < lo:
                    status = "Below range · confirm close"
                else:
                    status = "Inside opening range"
                results.append({"Symbol": name, "Range high": round(hi, 2), "Range low": round(lo, 2),
                                "Last": round(last, 2), "Status": status})
            st.dataframe(pd.DataFrame(results), use_container_width=True, hide_index=True)
            st.caption("Opening-range signals use the latest available session in Yahoo 5-minute candles. They are not exchange-verified live alerts.")

    with plan_tab:
        st.markdown("**Entry trigger, stop and target before a trade**")
        col1, col2 = st.columns(2)
        with col1:
            symbol_name = st.selectbox("Instrument", list(UNIVERSE), key="itl_plan_symbol")
            side = st.radio("Trade direction", ["LONG", "SHORT"], horizontal=True)
            entry = st.number_input("Planned entry (₹ / index points)", min_value=0.0, value=25000.0, step=10.0)
            stop_pct = st.number_input("Stop distance (%)", min_value=0.05, max_value=10.0, value=0.5, step=0.05)
        with col2:
            rr = st.number_input("Reward-to-risk target", min_value=0.5, max_value=10.0, value=2.0, step=0.25)
            capital = st.number_input("Trading capital (₹)", min_value=0.0, value=5000.0, step=500.0)
            max_loss = st.number_input("Maximum loss allowed (₹)", min_value=1.0, value=100.0, step=25.0)
        distance = entry * stop_pct / 100
        stop = entry - distance if side == "LONG" else entry + distance
        target = entry + distance * rr if side == "LONG" else entry - distance * rr
        qty = int(max_loss / distance) if distance > 0 else 0
        qty = min(qty, int(capital / entry)) if entry > 0 else 0
        a, b, c, d = st.columns(4)
        a.metric("Planned stop", f"{stop:,.2f}")
        b.metric("Target", f"{target:,.2f}")
        c.metric("Risk per unit", f"₹{distance:,.2f}")
        d.metric("Indicative quantity", f"{qty:,}")
        st.caption(f"Maximum planned loss at stop: {money(qty * distance)} before charges and slippage. For options, enter the option premium and actual lot size; do not treat the underlying index level as an option premium.")
        if st.button("Save plan to paper queue", key="itl_save_plan"):
            st.session_state.setdefault("itl_paper_queue", []).append({
                "Time IST": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S"),
                "Instrument": symbol_name, "Side": side, "Entry": entry, "Stop": stop,
                "Target": target, "Quantity": qty, "Max risk": qty * distance, "Status": "PAPER ONLY"
            })
            st.success("Plan added to the paper queue. No order was sent.")

    with replay_tab:
        st.markdown("**Historical opening-range replay + 10,000 bootstrap trials**")
        replay_symbol = st.selectbox("Replay instrument", list(UNIVERSE), index=0, key="itl_replay_symbol")
        stop_multiple = st.slider("Stop distance as a multiple of opening-range width", 0.25, 2.0, 1.0, 0.25)
        reward_multiple = st.slider("Target distance as a multiple of risk", 0.5, 4.0, 2.0, 0.25)
        if st.button("Run 10,000-replay analysis", key="itl_replay"):
            df = history(UNIVERSE[replay_symbol], "60d", "5m")
            outcomes = []
            if not df.empty:
                for _, day in df.groupby(df.index.date):
                    if len(day) < 5:
                        continue
                    opening = day.iloc[:3]
                    later = day.iloc[3:]
                    high, low = float(opening.High.max()), float(opening.Low.min())
                    width = high - low
                    if width <= 0:
                        continue
                    direction = None
                    entry_price = None
                    entry_idx = None
                    for idx, candle in later.iterrows():
                        if float(candle.Close) > high:
                            direction, entry_price, entry_idx = "LONG", float(candle.Close), idx
                            break
                        if float(candle.Close) < low:
                            direction, entry_price, entry_idx = "SHORT", float(candle.Close), idx
                            break
                    if direction is None:
                        continue
                    risk = width * stop_multiple
                    target_dist = risk * reward_multiple
                    stop_price = entry_price - risk if direction == "LONG" else entry_price + risk
                    target_price = entry_price + target_dist if direction == "LONG" else entry_price - target_dist
                    result = "OPEN"
                    for _, candle in day.loc[entry_idx:].iloc[1:].iterrows():
                        if direction == "LONG":
                            hit_stop = float(candle.Low) <= stop_price
                            hit_target = float(candle.High) >= target_price
                        else:
                            hit_stop = float(candle.High) >= stop_price
                            hit_target = float(candle.Low) <= target_price
                        if hit_stop and hit_target:
                            result = "STOP (conservative same-bar rule)"
                            break
                        if hit_stop:
                            result = "STOP"
                            break
                        if hit_target:
                            result = "TARGET"
                            break
                    outcomes.append(result)
            if len(outcomes) < 5:
                st.info("Not enough historical breakout sessions to produce a meaningful replay. Try another instrument or later.")
            else:
                rng = np.random.default_rng(42)
                sample = rng.choice(outcomes, size=(10000, len(outcomes)), replace=True)
                target_rate = float((sample == "TARGET").mean(axis=1).mean() * 100)
                stop_rate = float(np.isin(sample, ["STOP", "STOP (conservative same-bar rule)"]).mean(axis=1).mean() * 100)
                open_rate = float((sample == "OPEN").mean(axis=1).mean() * 100)
                st.metric("Historical breakout sessions", len(outcomes))
                x, y, z = st.columns(3)
                x.metric("Target first · bootstrap share", f"{target_rate:.1f}%")
                y.metric("Stop first · bootstrap share", f"{stop_rate:.1f}%")
                z.metric("Neither before close", f"{open_rate:.1f}%")
                st.dataframe(pd.Series(outcomes).value_counts().rename_axis("Outcome").reset_index(name="Sessions"), hide_index=True, use_container_width=True)
                st.caption("10,000 bootstrap resamples of the observed historical session outcomes; this is not 10,000 independent market-path forecasts. Uses first 3 returned 5-minute candles as opening range, first close outside the range as entry, and conservative stop-first handling when both stop and target are inside one candle. Survivorship, gaps, slippage, fees and data gaps are not modelled.")
    
    with news_tab:
        st.markdown("**Latest company headlines and earnings dates**")
        news_symbol = st.selectbox("Company", [k for k in UNIVERSE if not k.endswith("NIFTY") and k not in ["NIFTY 50", "BANK NIFTY"]], key="itl_news_symbol")
        if st.button("Load news & earnings", key="itl_news_load"):
            ticker = yf.Ticker(UNIVERSE[news_symbol])
            try:
                news = ticker.news or []
            except Exception:
                news = []
            st.session_state["itl_news_items"] = news
            try:
                dates = ticker.get_earnings_dates(limit=8)
                st.session_state["itl_earnings_dates"] = dates
            except Exception:
                st.session_state["itl_earnings_dates"] = pd.DataFrame()
        if "itl_news_items" in st.session_state:
            items = st.session_state["itl_news_items"]
            if not items:
                st.info("No headlines returned by the data provider.")
            for item in items[:10]:
                content = item.get("content", item)
                title = content.get("title", "Headline")
                summary = content.get("summary", "")
                canonical = content.get("canonicalUrl", {})
                url = canonical.get("url", "") if isinstance(canonical, dict) else ""
                provider = content.get("provider", {})
                publisher = provider.get("displayName", "News source") if isinstance(provider, dict) else "News source"
                if url:
                    st.markdown(f"- **[{title}]({url})** · {publisher}")
                else:
                    st.markdown(f"- **{title}** · {publisher}")
                if summary:
                    st.caption(summary[:350])
            earnings = st.session_state.get("itl_earnings_dates")
            if isinstance(earnings, pd.DataFrame) and not earnings.empty:
                st.markdown("**Provider earnings calendar**")
                st.dataframe(earnings, use_container_width=True)
        st.caption("Headlines and earnings dates depend on Yahoo Finance availability and may be incomplete. Verify material announcements on NSE/BSE corporate filings.")

    with risk_tab:
        st.markdown("**Daily risk limits and price-alert monitor**")
        a, b, c = st.columns(3)
        daily_limit = a.number_input("Max daily loss (₹)", min_value=1.0, value=500.0, step=50.0)
        max_trades = b.number_input("Maximum trades per day", min_value=1, max_value=20, value=3)
        realized_loss = c.number_input("Today's realized loss (₹)", min_value=0.0, value=0.0, step=50.0)
        trades_taken = st.number_input("Trades already taken today", min_value=0, value=0, step=1)
        now = datetime.now(IST)
        reasons = []
        if realized_loss >= daily_limit:
            reasons.append("Daily loss limit reached")
        if trades_taken >= max_trades:
            reasons.append("Maximum trades reached")
        if now.time() < time(9, 30):
            reasons.append("No entries before 9:30 AM IST")
        if now.time() >= time(15, 15):
            reasons.append("Entry cutoff reached (3:15 PM IST)")
        if reasons:
            st.error("BLOCK — " + " · ".join(reasons))
        else:
            st.success("PASS — within the configured daily limits. This is a checklist, not an order authorization.")
        st.markdown("**Price alerts (checked on page refresh)**")
        alert_symbol = st.selectbox("Alert instrument", list(UNIVERSE), key="itl_alert_symbol")
        alert_price = st.number_input("Alert price", min_value=0.0, value=0.0, step=1.0)
        alert_condition = st.radio("Trigger when price is", ["at or above", "at or below"], horizontal=True)
        if st.button("Add price alert", key="itl_add_alert"):
            st.session_state.setdefault("itl_alerts", []).append({
                "Symbol": alert_symbol, "Ticker": UNIVERSE[alert_symbol],
                "Price": alert_price, "Condition": alert_condition, "Triggered": False
            })
            st.success("Alert saved for this Streamlit session.")
        alerts = st.session_state.get("itl_alerts", [])
        for alert in alerts:
            q = history(alert["Ticker"], "5d", "5m")
            if not q.empty and alert["Price"] > 0:
                last = float(q.Close.iloc[-1])
                triggered = last >= alert["Price"] if alert["Condition"] == "at or above" else last <= alert["Price"]
                alert["Triggered"] = bool(triggered)
                status = "TRIGGERED" if triggered else "Watching"
                st.write(f"{alert['Symbol']}: last {last:,.2f} · level {alert['Price']:,.2f} · {status}")
            else:
                st.write(f"{alert['Symbol']}: quote unavailable · alert not evaluated")
        if alerts and st.button("Clear all alerts", key="itl_clear_alerts"):
            st.session_state["itl_alerts"] = []
            st.rerun()
        st.markdown("**Paper order queue**")
        queue = st.session_state.get("itl_paper_queue", [])
        if queue:
            st.dataframe(pd.DataFrame(queue), use_container_width=True, hide_index=True)
            st.download_button("Download paper queue CSV", pd.DataFrame(queue).to_csv(index=False), "india_paper_order_queue.csv", "text/csv")
        else:
            st.caption("No paper plans saved yet.")
        st.caption("Alerts are evaluated only when this page reruns; there are no background push notifications. Three gates remain: risk checklist passes, you explicitly choose a paper action, and any future broker integration must require separate approval. No live broker connector is included.")
