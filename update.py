import json
import os
import time
from datetime import datetime, timezone, timedelta
import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd
import numpy as np
import yfinance as yf

ACTIVE_SETUPS_FILE = "active_setups.json"
STREAKS_FILE = "streaks_history.json"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "laticce_brian_ultra_alerts")

ASSETS = [
    {"symbol": "XAUUSD", "yf": "GC=F", "type": "metal", "decimals": 2, "pip": 0.1, "base": "XAU", "quote": "USD"},
    {"symbol": "EURUSD", "yf": "EURUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "USD"},
    {"symbol": "USDJPY", "yf": "JPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "USD", "quote": "JPY"},
    {"symbol": "GBPUSD", "yf": "GBPUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "USD"},
    {"symbol": "GBPJPY", "yf": "GBPJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "GBP", "quote": "JPY"},
    {"symbol": "GBPAUD", "yf": "GBPAUD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "AUD"},
    {"symbol": "GBPNZD", "yf": "GBPNZD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "NZD"},
    {"symbol": "GBPCAD", "yf": "GBPCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "CAD"},
    {"symbol": "AUDUSD", "yf": "AUDUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "USD"},
    {"symbol": "AUDJPY", "yf": "AUDJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "AUD", "quote": "JPY"},
    {"symbol": "AUDCAD", "yf": "AUDCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "CAD"},
    {"symbol": "AUDNZD", "yf": "AUDNZD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "NZD"},
    {"symbol": "EURAUD", "yf": "EURAUD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "AUD"},
    {"symbol": "AUDCHF", "yf": "AUDCHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "CHF"},
    {"symbol": "NZDUSD", "yf": "NZDUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "USD"},
    {"symbol": "USDCAD", "yf": "CAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CAD"},
    {"symbol": "USDCHF", "yf": "CHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CHF"},
    {"symbol": "EURJPY", "yf": "EURJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "EUR", "quote": "JPY"},
    {"symbol": "BTCUSD", "yf": "BTC-USD", "type": "crypto", "decimals": 2, "pip": 1.0, "base": "BTC", "quote": "USD"},
    {"symbol": "US30", "yf": "^DJI", "type": "index", "decimals": 2, "pip": 1.0, "base": "US30", "quote": "USD"},
    {"symbol": "USTEC", "yf": "^IXIC", "type": "index", "decimals": 2, "pip": 1.0, "base": "USTEC", "quote": "USD"},
    {"symbol": "US500", "yf": "^GSPC", "type": "index", "decimals": 2, "pip": 1.0, "base": "US500", "quote": "USD"},
]


def get_sunday_morning_week_id(now_utc):
    local_tz = timezone(timedelta(hours=-4))
    local_now = now_utc.astimezone(local_tz)
    days_since_sunday = (local_now.weekday() + 1) % 7
    sunday_date = local_now.date() - timedelta(days=days_since_sunday)
    sunday_8am = datetime(sunday_date.year, sunday_date.month, sunday_date.day, 8, 0, 0, tzinfo=local_tz)
    if local_now < sunday_8am:
        sunday_8am = sunday_8am - timedelta(days=7)
    return sunday_8am.strftime("%Y-%m-%d_08h_UTC-4")


def ensure_weekly_streaks_reset(streaks_store, now_utc):
    current_week = get_sunday_morning_week_id(now_utc)
    if streaks_store.get("week_id") != current_week:
        return {
            "week_id": current_week,
            "reset_at": now_utc.strftime("%Y-%m-%d %H:%M UTC"),
            "records": [],
        }
    if "records" not in streaks_store or not isinstance(streaks_store["records"], list):
        streaks_store["records"] = []
    return streaks_store


def is_geometry_valid(direction, entry, sl, tp1):
    if direction == "BUY":
        return sl < entry < tp1
    if direction == "SELL":
        return sl > entry > tp1
    return False


def has_min_stop_margin(asset_type, entry, sl, pip):
    diff = abs(entry - sl)
    if asset_type == "forex":
        return (diff / max(pip, 1e-9)) >= 18.0
    if asset_type == "metal":
        return (diff / max(pip, 1e-9)) >= 35.0
    return (diff / max(abs(entry), 1e-9)) >= 0.0025


def is_within_max_distance(asset_type, price, entry, pip):
    diff = abs(price - entry)
    if diff <= 0:
        return False
    if asset_type == "forex":
        units = diff / pip if pip else diff
        return 3.0 <= units <= 65.0
    if asset_type == "metal":
        units = diff / pip if pip else diff
        return 8.0 <= units <= 320.0
    return (diff / max(price, 1e-9)) <= 0.018


def is_near_entry(asset_type, price, entry, pip):
    diff = abs(price - entry)
    if asset_type == "forex":
        units = diff / pip if pip else diff
        return units <= 25.0
    if asset_type == "metal":
        units = diff / pip if pip else diff
        return units <= 55.0
    return (diff / max(price, 1e-9)) <= 0.0035


def load_json_dict(filepath):
    if os.path.exists(filepath):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)
                return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return {}


def save_json_atomic(filepath, data):
    tmp_path = f"{filepath}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, filepath)


def send_push(title, message, tags="chart_with_upwards_trend"):
    if not NTFY_TOPIC:
        return
    try:
        req = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=message.encode("utf-8"),
            headers={"Title": title.encode("latin-1", "ignore"), "Tags": tags, "Priority": "high"},
        )
        urllib.request.urlopen(req, timeout=6)
    except Exception:
        pass


def fetch_df(ticker, period="60d", interval="1h"):
    try:
        df = yf.download(ticker, period=period, interval=interval, progress=False, auto_adjust=True, threads=False)
        if df is None or df.empty:
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        required = {"Open", "High", "Low", "Close"}
        if not required.issubset(set(df.columns)):
            return None
        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        return df if not df.empty else None
    except Exception:
        return None


def df_to_candles(df, decimals, limit=50):
    if df is None or df.empty:
        return []
    sub = df.tail(limit)
    out = []
    for idx, row in sub.iterrows():
        try:
            ts = int(idx.timestamp()) if hasattr(idx, "timestamp") else int(time.time())
            out.append({
                "t": ts,
                "o": round(float(row["Open"]), decimals),
                "h": round(float(row["High"]), decimals),
                "l": round(float(row["Low"]), decimals),
                "c": round(float(row["Close"]), decimals),
            })
        except Exception:
            continue
    return out


def compute_tf_bias(df):
    if df is None or len(df) < 15:
        return "NEUTRAL"
    closes = df["Close"].astype(float)
    ema9 = closes.ewm(span=9).mean().iloc[-1]
    ema21 = closes.ewm(span=21).mean().iloc[-1]
    last_c = closes.iloc[-1]
    prev_c = closes.iloc[-4]
    if last_c > ema9 > ema21 and last_c >= prev_c * 0.999:
        return "SUBE"
    if last_c < ema9 < ema21 and last_c <= prev_c * 1.001:
        return "BAJA"
    return "NEUTRAL"


def compute_atr(df, period=14):
    if df is None or len(df) < period + 2:
        return 0.0
    h = df["High"].astype(float)
    l = df["Low"].astype(float)
    c = df["Close"].astype(float)
    tr = pd.concat([(h - l), (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    val = tr.rolling(period).mean().iloc[-1]
    return float(val) if pd.notna(val) else 0.0


def fetch_forexfactory_calendar():
    events = []
    try:
        req = urllib.request.Request(
            "https://nfs.faireconomy.media/ff_calendar_thisweek.xml",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        raw = urllib.request.urlopen(req, timeout=8).read()
        root = ET.fromstring(raw)
        today_str = datetime.now(timezone.utc).strftime("%m-%d-%Y")
        for ev in root.findall("event"):
            impact = (ev.findtext("impact") or "").strip()
            date_txt = (ev.findtext("date") or "").strip()
            if impact == "High" and date_txt == today_str:
                ccy = (ev.findtext("country") or "").strip()
                title = (ev.findtext("title") or "").strip()
                tm = (ev.findtext("time") or "").strip()
                events.append({
                    "currency": ccy,
                    "title": title,
                    "time": tm,
                    "date": date_txt,
                    "impact": "ALTO",
                    "plain_es": f"Dato macro de alto impacto en {ccy} ({title}). Evita abrir ordenes 15 min antes.",
                })
    except Exception:
        pass
    return events


def fetch_market_news():
    items = []
    try:
        url = "https://feeds.finance.yahoo.com/rss/2.0/headline?s=GC=F,EURUSD=X,^GSPC&region=US&lang=en-US"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=8).read()
        root = ET.fromstring(raw)
        for it in root.findall(".//item")[:6]:
            title = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "#").strip()
            pub = (it.findtext("pubDate") or "")[:16]
            items.append({
                "title": title,
                "link": link,
                "source": "Yahoo Finance",
                "time": pub,
                "plain_es": "Titular institucional de seguimiento macro en vivo.",
            })
    except Exception:
        pass
    return items


def compute_currency_strength(dfs_1d, dfs_4h):
    currencies = ["USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"]
    scores = {c: 0.0 for c in currencies}
    pairs_map = [
        ("EURUSD", "EUR", "USD"), ("GBPUSD", "GBP", "USD"), ("AUDUSD", "AUD", "USD"),
        ("NZDUSD", "NZD", "USD"), ("USDJPY", "USD", "JPY"), ("USDCAD", "USD", "CAD"),
        ("USDCHF", "USD", "CHF"), ("GBPJPY", "GBP", "JPY"), ("EURJPY", "EUR", "JPY"),
        ("AUDJPY", "AUD", "JPY"), ("GBPAUD", "GBP", "AUD"), ("EURAUD", "EUR", "AUD"),
        ("AUDNZD", "AUD", "NZD"), ("AUDCAD", "AUD", "CAD"), ("GBPCAD", "GBP", "CAD"),
    ]
    for sym, b, q in pairs_map:
        d1 = dfs_1d.get(sym)
        h4 = dfs_4h.get(sym)
        if d1 is not None and len(d1) >= 5 and h4 is not None and len(h4) >= 6:
            try:
                chg_d = (float(d1["Close"].iloc[-1]) - float(d1["Close"].iloc[-4])) / float(d1["Close"].iloc[-4])
                chg_h = (float(h4["Close"].iloc[-1]) - float(h4["Close"].iloc[-6])) / float(h4["Close"].iloc[-6])
                combo = (chg_d * 0.65 + chg_h * 0.35) * 100
                scores[b] += combo
                scores[q] -= combo
            except Exception:
                continue

    labels = {}
    for c, sc in scores.items():
        if sc >= 0.35:
            labels[c] = "FUERTE"
        elif sc <= -0.35:
            labels[c] = "DEBIL"
        else:
            labels[c] = "NEUTRAL"
    return {"scores": {k: round(v, 2) for k, v in scores.items()}, "labels": labels}


def detect_swing_zone(df_4h, df_1h, direction, price, pip, decimals, eq50, asset_type):
    if direction not in ("BUY", "SELL"):
        return {"valid": False}

    candidates = []
    min_sl_units = 18.0 if asset_type == "forex" else (35.0 if asset_type == "metal" else 4.0)

    for tf_name, df, tf_weight in [("4H", df_4h, 1.35), ("1H", df_1h, 1.0)]:
        if df is None or len(df) < 20:
            continue
        sub = df.tail(55).reset_index(drop=True)
        for i in range(len(sub) - 4, 2, -1):
            c0 = sub.iloc[i]
            c1 = sub.iloc[i + 1]
            c2 = sub.iloc[i + 2]
            body0 = abs(float(c0["Close"]) - float(c0["Open"]))
            body1 = abs(float(c1["Close"]) - float(c1["Open"]))

            if body1 >= max(body0 * 1.15, pip * 4):
                if direction == "BUY" and float(c0["Close"]) < float(c0["Open"]) and float(c1["Close"]) > float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    has_fvg = float(c2["Low"]) > float(c0["High"])
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl_pad = max(pip * 6, min_sl_units * pip * 0.6)
                    sl = round(min(ob_low - sl_pad, entry - min_sl_units * pip), decimals)
                    if entry < price and entry <= eq50 and is_within_max_distance(asset_type, price, entry, pip):
                        tag = f"SWING COMPRA OB + FVG ({tf_name})" if has_fvg else f"SWING COMPRA OB ({tf_name})"
                        kind = "OB_FVG" if has_fvg else "OB"
                        candidates.append({
                            "valid": True, "has_fvg": has_fvg, "is_pure_fvg": False, "kind": kind, "tf": tf_name,
                            "entry": entry, "sl": sl, "ob_high": round(ob_high, decimals),
                            "ob_low": round(ob_low, decimals), "signal_tag": tag,
                            "safe_eq": True, "dist": abs(price - entry), "tf_weight": tf_weight,
                        })

                if direction == "SELL" and float(c0["Close"]) > float(c0["Open"]) and float(c1["Close"]) < float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    has_fvg = float(c2["High"]) < float(c0["Low"])
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl_pad = max(pip * 6, min_sl_units * pip * 0.6)
                    sl = round(max(ob_high + sl_pad, entry + min_sl_units * pip), decimals)
                    if entry > price and entry >= eq50 and is_within_max_distance(asset_type, price, entry, pip):
                        tag = f"SWING VENTA OB + FVG ({tf_name})" if has_fvg else f"SWING VENTA OB ({tf_name})"
                        kind = "OB_FVG" if has_fvg else "OB"
                        candidates.append({
                            "valid": True, "has_fvg": has_fvg, "is_pure_fvg": False, "kind": kind, "tf": tf_name,
                            "entry": entry, "sl": sl, "ob_high": round(ob_high, decimals),
                            "ob_low": round(ob_low, decimals), "signal_tag": tag,
                            "safe_eq": True, "dist": abs(price - entry), "tf_weight": tf_weight,
                        })

            if direction == "BUY" and float(c2["Low"]) > float(c0["High"]) + pip * 1.5:
                fvg_low = float(c0["High"])
                fvg_high = float(c2["Low"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(min(float(c1["Low"]) - pip * 5, entry - min_sl_units * pip), decimals)
                if entry < price and entry <= eq50 and is_within_max_distance(asset_type, price, entry, pip):
                    candidates.append({
                        "valid": True, "has_fvg": True, "is_pure_fvg": True, "kind": "FVG", "tf": tf_name,
                        "entry": entry, "sl": sl, "ob_high": round(fvg_high, decimals),
                        "ob_low": round(fvg_low, decimals), "signal_tag": f"SWING COMPRA FVG ({tf_name})",
                        "safe_eq": True, "dist": abs(price - entry), "tf_weight": tf_weight,
                    })

            if direction == "SELL" and float(c2["High"]) < float(c0["Low"]) - pip * 1.5:
                fvg_high = float(c0["Low"])
                fvg_low = float(c2["High"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(max(float(c1["High"]) + pip * 5, entry + min_sl_units * pip), decimals)
                if entry > price and entry >= eq50 and is_within_max_distance(asset_type, price, entry, pip):
                    candidates.append({
                        "valid": True, "has_fvg": True, "is_pure_fvg": True, "kind": "FVG", "tf": tf_name,
                        "entry": entry, "sl": sl, "ob_high": round(fvg_high, decimals),
                        "ob_low": round(fvg_low, decimals), "signal_tag": f"SWING VENTA FVG ({tf_name})",
                        "safe_eq": True, "dist": abs(price - entry), "tf_weight": tf_weight,
                    })

    if not candidates:
        return {"valid": False}

    candidates.sort(
        key=lambda z: (
            z["tf_weight"],
            1 if z["kind"] == "OB_FVG" else (0.7 if z["kind"] == "OB" else 0.45),
            -z["dist"],
        ),
        reverse=True,
    )
    return candidates[0]


def update_streaks_tracker(streaks_store, sym, saved, direction, entry, sl, tp1, signal_tag, df_1h, price, now_str):
    records = streaks_store.get("records", [])
    seen_ids = {r.get("setup_id") for r in records if r.get("setup_id")}

    if not saved or not saved.get("has_valid_ob"):
        return

    setup_id = saved.get("setup_id")
    if not setup_id:
        return

    s_dir = saved.get("direction", direction)
    s_entry = float(saved.get("entry", entry))
    s_sl = float(saved.get("sl", sl))
    s_tp1 = float(saved.get("tp1", tp1))
    created_ts = int(saved.get("created_at", 0))
    entry_touched = bool(saved.get("entry_touched", False))

    if not entry_touched and df_1h is not None and not df_1h.empty:
        for idx, row in df_1h.tail(48).iterrows():
            try:
                ts = int(idx.timestamp()) if hasattr(idx, "timestamp") else 0
            except Exception:
                ts = 0
            if ts >= created_ts:
                low_v = float(row["Low"])
                high_v = float(row["High"])
                if s_dir == "BUY" and low_v <= s_entry:
                    entry_touched = True
                    break
                if s_dir == "SELL" and high_v >= s_entry:
                    entry_touched = True
                    break

    if not entry_touched:
        if s_dir == "BUY" and price <= s_entry:
            entry_touched = True
        elif s_dir == "SELL" and price >= s_entry:
            entry_touched = True

    saved["entry_touched"] = entry_touched

    if not entry_touched:
        moved_to_tp1 = (price >= s_tp1) if s_dir == "BUY" else (price <= s_tp1)
        moved_to_sl = (price <= s_sl) if s_dir == "BUY" else (price >= s_sl)
        if (moved_to_tp1 or moved_to_sl) and setup_id not in seen_ids:
            records.insert(0, {
                "setup_id": setup_id,
                "symbol": sym,
                "direction": s_dir,
                "signal_tag": saved.get("signal_tag", signal_tag),
                "entry": s_entry,
                "sl": s_sl,
                "tp1": s_tp1,
                "outcome": "NO_ENTRY",
                "status_label": "NO ENTRÓ · NUNCA TOCÓ ENTRADA",
                "counted": False,
                "date": now_str,
            })
            streaks_store["records"] = records[:150]
        return

    hit_tp1 = (price >= s_tp1) if s_dir == "BUY" else (price <= s_tp1)
    hit_sl = (price <= s_sl) if s_dir == "BUY" else (price >= s_sl)

    if hit_tp1 and setup_id not in seen_ids:
        records.insert(0, {
            "setup_id": setup_id,
            "symbol": sym,
            "direction": s_dir,
            "signal_tag": saved.get("signal_tag", signal_tag),
            "entry": s_entry,
            "sl": s_sl,
            "tp1": s_tp1,
            "outcome": "WIN",
            "status_label": "GANADA · LLEGÓ A TP1",
            "counted": True,
            "date": now_str,
        })
        streaks_store["records"] = records[:150]
    elif hit_sl and setup_id not in seen_ids:
        records.insert(0, {
            "setup_id": setup_id,
            "symbol": sym,
            "direction": s_dir,
            "signal_tag": saved.get("signal_tag", signal_tag),
            "entry": s_entry,
            "sl": s_sl,
            "tp1": s_tp1,
            "outcome": "LOSS",
            "status_label": "PERDIDA · TOCÓ STOP",
            "counted": True,
            "date": now_str,
        })
        streaks_store["records"] = records[:150]


def summarize_streaks(streaks_store):
    records
