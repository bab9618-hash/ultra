import json
import os
import time
from datetime import datetime, timezone, timedelta
import urllib.request
import xml.etree.ElementTree as ET
import pandas as pd
import yfinance as yf

ACTIVE_SETUPS_FILE = "active_setups.json"
ACTIVE_DAY_SETUPS_FILE = "active_day_setups.json"
STREAKS_FILE = "streaks_history.json"
ALERTS_FILE = "alerts_sent.json"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "laticce_brian_ultra_alerts").strip()

BOLIVIA_TZ = timezone(timedelta(hours=-4))
NY_OPEN_HOUR_BO = 7  # 07:00 AM hora Bolivia (UTC-4) -> apertura sesión NY
POST_TP1_COOLDOWN_SEC = 4 * 3600  # 4 horas de enfriamiento obligatorio tras ganar TP1

ASSETS = [
    # Metales e Indices CFD (3) -> US30 en YM=F y USTEC en NQ=F
    {"symbol": "XAUUSD", "yf": "GC=F", "type": "metal", "decimals": 2, "pip": 0.1, "base": "XAU", "quote": "USD"},
    {"symbol": "US30", "yf": "YM=F", "type": "index", "decimals": 2, "pip": 1.0, "base": "US30", "quote": "USD"},
    {"symbol": "USTEC", "yf": "NQ=F", "type": "index", "decimals": 2, "pip": 1.0, "base": "USTEC", "quote": "USD"},
    # Majors USD CFD (7)
    {"symbol": "EURUSD", "yf": "EURUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "USD"},
    {"symbol": "GBPUSD", "yf": "GBPUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "USD"},
    {"symbol": "AUDUSD", "yf": "AUDUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "USD"},
    {"symbol": "NZDUSD", "yf": "NZDUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "USD"},
    {"symbol": "USDJPY", "yf": "JPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "USD", "quote": "JPY"},
    {"symbol": "USDCAD", "yf": "CAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CAD"},
    {"symbol": "USDCHF", "yf": "CHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CHF"},
    # Cruces Institucionales Forex CFD (18)
    {"symbol": "EURJPY", "yf": "EURJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "EUR", "quote": "JPY"},
    {"symbol": "GBPJPY", "yf": "GBPJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "GBP", "quote": "JPY"},
    {"symbol": "AUDJPY", "yf": "AUDJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "AUD", "quote": "JPY"},
    {"symbol": "NZDJPY", "yf": "NZDJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "NZD", "quote": "JPY"},
    {"symbol": "CADJPY", "yf": "CADJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "CAD", "quote": "JPY"},
    {"symbol": "CHFJPY", "yf": "CHFJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "CHF", "quote": "JPY"},
    {"symbol": "EURGBP", "yf": "EURGBP=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "GBP"},
    {"symbol": "EURAUD", "yf": "EURAUD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "AUD"},
    {"symbol": "EURNZD", "yf": "EURNZD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "NZD"},
    {"symbol": "EURCAD", "yf": "EURCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "CAD"},
    {"symbol": "GBPAUD", "yf": "GBPAUD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "AUD"},
    {"symbol": "GBPNZD", "yf": "GBPNZD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "NZD"},
    {"symbol": "GBPCAD", "yf": "GBPCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "CAD"},
    {"symbol": "AUDCAD", "yf": "AUDCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "CAD"},
    {"symbol": "AUDNZD", "yf": "AUDNZD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "NZD"},
    {"symbol": "NZDCAD", "yf": "NZDCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "CAD"},
    {"symbol": "NZDCHF", "yf": "NZDCHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "CHF"},
    {"symbol": "CADCHF", "yf": "CADCHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "CAD", "quote": "CHF"},
]


def format_bolivia_time(ts):
    try:
        dt = datetime.fromtimestamp(int(ts), tz=timezone.utc).astimezone(BOLIVIA_TZ)
        return dt.strftime("%d/%m %H:%M BOT")
    except Exception:
        return ""


def get_monday_ny_window(now_utc):
    local_now = now_utc.astimezone(BOLIVIA_TZ)
    days_since_monday = local_now.weekday()
    monday_date = local_now.date() - timedelta(days=days_since_monday)
    monday_ny_open = datetime(
        monday_date.year, monday_date.month, monday_date.day,
        NY_OPEN_HOUR_BO, 0, 0, tzinfo=BOLIVIA_TZ
    )
    if local_now < monday_ny_open:
        monday_ny_open = monday_ny_open - timedelta(days=7)
    week_id = monday_ny_open.strftime("%Y-%m-%d_07hNY_UTC-4")
    start_ts_utc = int(monday_ny_open.astimezone(timezone.utc).timestamp())
    return week_id, start_ts_utc


def ensure_weekly_streaks_reset(streaks_store, now_utc):
    current_week, start_ts_utc = get_monday_ny_window(now_utc)
    if streaks_store.get("week_id") != current_week:
        return {
            "week_id": current_week,
            "week_start_ts": start_ts_utc,
            "reset_at": now_utc.astimezone(BOLIVIA_TZ).strftime("%Y-%m-%d %H:%M BOT"),
            "records": [],
            "day_records": [],
            "active_day_map": {},
        }
    streaks_store["week_start_ts"] = start_ts_utc
    if "records" not in streaks_store or not isinstance(streaks_store["records"], list):
        streaks_store["records"] = []
    if "day_records" not in streaks_store or not isinstance(streaks_store["day_records"], list):
        streaks_store["day_records"] = []
    if "active_day_map" not in streaks_store or not isinstance(streaks_store["active_day_map"], dict):
        streaks_store["active_day_map"] = {}
    return streaks_store


def is_geometry_valid(direction, entry, sl, tp1):
    if direction == "BUY":
        return sl < entry < tp1
    if direction == "SELL":
        return sl > entry > tp1
    return False


def has_min_stop_margin(asset_type, entry, sl, pip):
    if entry is None or sl is None:
        return False
    return abs(float(entry) - float(sl)) > 0


def is_zone_still_respected_by_price(direction, price, ob_low, ob_high):
    """Invalida una zona pendiente si el precio actual ya cerró atravesando el extremo opuesto del bloque."""
    if ob_low is None or ob_high is None:
        return True
    p = float(price)
    if direction == "BUY":
        return p >= float(ob_low)
    if direction == "SELL":
        return p <= float(ob_high)
    return False


def is_in_post_tp1_cooldown(streaks_store, sym, now_ts, list_key="records", cooldown_sec=POST_TP1_COOLDOWN_SEC):
    """Bloquea nuevas entradas en el mismo activo durante 4H después de haber ganado TP1."""
    records = streaks_store.get(list_key, [])
    for r in records:
        if r.get("symbol") != sym:
            continue
        if r.get("outcome") == "WIN":
            closed_ts = int(r.get("closed_at", 0) or 0)
            if closed_ts <= 0 and r.get("date"):
                try:
                    dt = datetime.strptime(str(r["date"]), "%Y-%m-%d %H:%M UTC").replace(tzinfo=timezone.utc)
                    closed_ts = int(dt.timestamp())
                except Exception:
                    closed_ts = 0
            if closed_ts > 0 and (now_ts - closed_ts) < cooldown_sec:
                return True
        break
    return False


def evaluate_swing_run_away(asset_type, direction, price, entry, sl, tp1, pip):
    """Detecta si la entrada Swing avanzó >=40 pips (Forex) / >=150 pts (Oro) / >=0.8% (índices) hacia TP1."""
    risk = max(abs(float(entry) - float(sl)), pip)
    favorable_move = (float(price) - float(entry)) if direction == "BUY" else (float(entry) - float(price))
    abs_dist = abs(float(price) - float(entry))
    remaining_to_tp1 = (float(tp1) - float(price)) if direction == "BUY" else (float(price) - float(tp1))

    if asset_type == "forex":
        far_threshold = 40.0 * pip
        min_rem_tp1 = 15.0 * pip
    elif asset_type == "metal":
        far_threshold = 150.0 * pip
        min_rem_tp1 = 60.0 * pip
    else:
        far_threshold = float(entry) * 0.008
        min_rem_tp1 = float(entry) * 0.0035

    moved_40p = (favorable_move >= far_threshold) or (abs_dist >= far_threshold)
    needs_day_reentry = moved_40p and (remaining_to_tp1 > min_rem_tp1)
    return {
        "moved_40p": moved_40p,
        "run_away": moved_40p,
        "needs_day_reentry": needs_day_reentry,
        "dist_pips": round(abs_dist / max(pip, 1e-9), 1),
        "risk": risk,
    }


def is_distinct_from_swing(asset_type, day_entry, swing_entry, pip):
    """Evita que DAY repita exactamente el mismo nivel de entrada que ya tiene Swing."""
    if swing_entry is None:
        return True
    diff = abs(float(day_entry) - float(swing_entry))
    if asset_type == "forex":
        return (diff / max(pip, 1e-9)) >= 10.0
    if asset_type == "metal":
        return (diff / max(pip, 1e-9)) >= 40.0
    return (diff / max(float(day_entry), 1e-9)) >= 0.0020


def is_within_40_pips_cap(asset_type, price, entry, pip):
    dist = abs(float(price) - float(entry))
    if asset_type == "forex":
        return (dist / pip) <= 115.0
    if asset_type == "metal":
        return (dist / pip) <= 450.0
    return (dist / max(float(price), 1e-9)) <= 0.030


def is_within_day_cap(asset_type, price, entry, pip):
    dist = abs(float(price) - float(entry))
    if asset_type == "forex":
        return (dist / pip) <= 75.0
    if asset_type == "metal":
        return (dist / pip) <= 280.0
    return (dist / max(float(price), 1e-9)) <= 0.020


def is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, max_pips=115.0):
    """Permite estructuras limpias pendientes de mitigación."""
    risk = max(abs(entry - sl), pip * 2)
    dist = abs(price - entry)

    if asset_type == "forex":
        within_near_range = (dist / pip) <= max_pips
    elif asset_type == "metal":
        within_near_range = (dist / pip) <= (max_pips * 4.0)
    else:
        within_near_range = (dist / max(price, 1e-9)) <= (0.028 if max_pips >= 45 else (0.012 if max_pips <= 40 else 0.018))

    if not within_near_range:
        return False

    if direction == "BUY":
        not_already_run = price < (entry + risk * 1.75)
        return (price > sl) and not_already_run

    if direction == "SELL":
        not_already_run = price > (entry - risk * 1.75)
        return (price < sl) and not_already_run

    return False


def _is_block_intact(direction, zone_low, zone_high, sl, after_slice, is_pure_fvg=False):
    """Verifica que ninguna vela posterior haya perforado el Stop Loss o cerrado atravesando el bloque."""
    if after_slice is None or after_slice.empty:
        return True
    if is_pure_fvg:
        if direction == "BUY":
            return all(float(r["Low"]) > zone_low for _, r in after_slice.iterrows())
        if direction == "SELL":
            return all(float(r["High"]) < zone_high for _, r in after_slice.iterrows())
        return False
    if direction == "BUY":
        return all(float(r["Low"]) > sl and float(r["Close"]) >= zone_low for _, r in after_slice.iterrows())
    if direction == "SELL":
        return all(float(r["High"]) < sl and float(r["Close"]) <= zone_high for _, r in after_slice.iterrows())
    return False


def is_near_entry(asset_type, price, entry, pip):
    diff = abs(price - entry)
    if asset_type == "forex":
        units = diff / pip if pip else diff
        return units <= 40.0
    if asset_type == "metal":
        units = diff / pip if pip else diff
        return units <= 100.0
    return (diff / max(price, 1e-9)) <= 0.008


def resolve_strength_direction(b_lbl, q_lbl):
    """Determina la dirección lógica dictada por fuerza relativa (FUERTE vs DEBIL)."""
    if b_lbl == "FUERTE" and q_lbl == "DEBIL":
        return "BUY", "STRICT"
    if b_lbl == "DEBIL" and q_lbl == "FUERTE":
        return "SELL", "STRICT"
    if b_lbl == "FUERTE" and q_lbl == "NEUTRAL":
        return "BUY", "BIAS"
    if b_lbl == "NEUTRAL" and q_lbl == "DEBIL":
        return "BUY", "BIAS"
    if b_lbl == "DEBIL" and q_lbl == "NEUTRAL":
        return "SELL", "BIAS"
    if b_lbl == "NEUTRAL" and q_lbl == "FUERTE":
        return "SELL", "BIAS"
    return "NEUTRAL", "NONE"


def is_allowed_by_strength(direction, b_lbl, q_lbl):
    """Garantiza coherencia lógica: nunca permite operar en contra de una divisa fuerte o a favor de una débil."""
    implied_dir, mode = resolve_strength_direction(b_lbl, q_lbl)
    if direction == "BUY":
        if b_lbl == "DEBIL" or q_lbl == "FUERTE":
            return False
        if mode in ("STRICT", "BIAS") and implied_dir != "BUY":
            return False
        return True
    if direction == "SELL":
        if b_lbl == "FUERTE" or q_lbl == "DEBIL":
            return False
        if mode in ("STRICT", "BIAS") and implied_dir != "SELL":
            return False
        return True
    return False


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


def send_push(title, message, tags="dart,bell"):
    if not NTFY_TOPIC:
        return
    try:
        req = urllib.request.Request(
            f"https://ntfy.sh/{NTFY_TOPIC}",
            data=message.encode("utf-8"),
            headers={
                "Title": title.encode("latin-1", "ignore"),
                "Tags": tags,
                "Priority": "high",
                "Click": "https://bab9618-hash.github.io/ultra/",
            },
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


def detect_weekly_turn_zones(df_1w, chart_bias, price, pip, decimals):
    """Escanea velas semanales (1W) hasta 2020 buscando pares limpios opuestos de giro histórico."""
    if df_1w is None or len(df_1w) < 6:
        return []

    sub = df_1w.iloc[:-1].reset_index() if len(df_1w) > 6 else df_1w.reset_index()
    date_col = sub.columns[0]
    turns = []

    for i in range(len(sub) - 2, 0, -1):
        c_prev = sub.iloc[i - 1]
        c_curr = sub.iloc[i]
        c_next = sub.iloc[i + 1]

        try:
            ts_val = pd.to_datetime(c_curr[date_col])
            year_num = int(ts_val.year)
            year_str = str(year_num)
            date_str = ts_val.strftime("%Y-%m-%d")
        except Exception:
            continue

        if year_num > 2020:
            continue

        o1, h1, l1, cl1 = float(c_prev["Open"]), float(c_prev["High"]), float(c_prev["Low"]), float(c_prev["Close"])
        o2, h2, l2, cl2 = float(c_curr["Open"]), float(c_curr["High"]), float(c_curr["Low"]), float(c_curr["Close"])
        o3, h3, l3, cl3 = float(c_next["Open"]), float(c_next["High"]), float(c_next["Low"]), float(c_next["Close"])

        body1 = abs(cl1 - o1)
        body2 = abs(cl2 - o2)
        body3 = abs(cl3 - o3)
        range2 = max(h2 - l2, pip * 0.5)

        if cl1 > o1 and cl2 < o2 and body1 >= pip * 3 and body2 >= pip * 3:
            upper_wick2 = h2 - max(o2, cl2)
            if upper_wick2 <= range2 * 0.45 and (body3 >= body2 * 0.6 or cl3 < cl2):
                outer_wick = round(max(h1, h2), decimals)
                inner_body = round(min(o2, max(o1, cl1)), decimals)
                if outer_wick <= inner_body:
                    inner_body = round(outer_wick - max(body2 * 0.5, pip * 4), decimals)
                entry_lvl = round((outer_wick + inner_body) / 2.0, decimals)
                turns.append({
                    "direction": "SELL",
                    "side_label": "VENTA",
                    "year": year_str,
                    "date": date_str,
                    "box_label": f"Venta: {year_str}",
                    "color": "purple",
                    "outer_wick": outer_wick,
                    "inner_body": inner_body,
                    "entry": entry_lvl,
                    "dist_pips": round(abs(price - entry_lvl) / pip, 1) if pip else 0,
                    "counter_trend": (chart_bias == "SUBE"),
                })

        if cl1 < o1 and cl2 > o2 and body1 >= pip * 3 and body2 >= pip * 3:
            lower_wick2 = min(o2, cl2) - l2
            if lower_wick2 <= range2 * 0.45 and (body3 >= body2 * 0.6 or cl3 > cl2):
                outer_wick = round(min(l1, l2), decimals)
                inner_body = round(max(o2, min(o1, cl1)), decimals)
                if outer_wick >= inner_body:
                    inner_body = round(outer_wick + max(body2 * 0.5, pip * 4), decimals)
                entry_lvl = round((outer_wick + inner_body) / 2.0, decimals)
                turns.append({
                    "direction": "BUY",
                    "side_label": "COMPRA",
                    "year": year_str,
                    "date": date_str,
                    "box_label": f"Compra: {year_str}",
                    "color": "purple",
                    "outer_wick": outer_wick,
                    "inner_body": inner_body,
                    "entry": entry_lvl,
                    "dist_pips": round(abs(price - entry_lvl) / pip, 1) if pip else 0,
                    "counter_trend": (chart_bias == "BAJA"),
                })

    if chart_bias == "SUBE":
        preferred = [t for t in turns if t["direction"] == "SELL" and t["entry"] >= price * 0.995]
    elif chart_bias == "BAJA":
        preferred = [t for t in turns if t["direction"] == "BUY" and t["entry"] <= price * 1.005]
    else:
        preferred = turns

    pool = preferred if preferred else turns
    pool.sort(key=lambda x: (1 if x["counter_trend"] else 0, -x["dist_pips"]))
    return pool[:6]


def compute_tf_bias(df):
    if df is None or len(df) < 15:
        return "NEUTRAL"
    closes = df["Close"].astype(float)
    ema12 = closes.ewm(span=12).mean().iloc[-1]
    ema26 = closes.ewm(span=26).mean().iloc[-1]
    last_c = closes.iloc[-1]
    prev_c = closes.iloc[-5]
    if last_c > ema12 and last_c > prev_c and ema12 >= ema26 * 0.9985:
        return "SUBE"
    if last_c < ema12 and last_c < prev_c and ema12 <= ema26 * 1.0015:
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
        for it in root.findall(".//item")[:8]:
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


def _pct_change(df, lookback):
    if df is None or len(df) < lookback + 1:
        return 0.0
    try:
        c_now = float(df["Close"].iloc[-1])
        c_prev = float(df["Close"].iloc[-(lookback + 1)])
        if c_prev == 0:
            return 0.0
        return ((c_now - c_prev) / c_prev) * 100.0
    except Exception:
        return 0.0


def compute_currency_strength(dfs_1d, dfs_4h, dxy_1d=None, dxy_4h=None, us10y_1d=None, us10y_4h=None, spx_1d=None, spx_4h=None):
    """Fuerza de divisas equilibrada (1D + 4H) manteniendo umbral estable ±0.22."""
    def blend(sym):
        return (_pct_change(dfs_4h.get(sym), 6) * 0.50) + (_pct_change(dfs_1d.get(sym), 5) * 0.50)

    dxy_chg = (_pct_change(dxy_4h, 6) * 0.50) + (_pct_change(dxy_1d, 5) * 0.50)
    us10y_chg = (_pct_change(us10y_4h, 6) * 0.50) + (_pct_change(us10y_1d, 5) * 0.50)
    spx_chg = (_pct_change(spx_4h, 6) * 0.50) + (_pct_change(spx_1d, 5) * 0.50)

    if dxy_chg != 0.0 or us10y_chg != 0.0:
        usd_score = (dxy_chg * 1.75) + (us10y_chg * 0.55)
    else:
        usd_score = -(blend("EURUSD") + blend("GBPUSD") + blend("AUDUSD") - blend("USDJPY")) / 4.0

    gbp_score = (blend("GBPUSD") + blend("GBPJPY") + blend("GBPAUD")) / 3.0
    aud_score = ((blend("AUDUSD") + blend("AUDJPY") + blend("AUDNZD")) / 3.0) + (spx_chg * 0.20)
    eur_score = (blend("EURUSD") + blend("EURJPY") + blend("EURAUD")) / 3.0
    jpy_score = -((blend("USDJPY") + blend("GBPJPY") + blend("EURJPY") + blend("AUDJPY")) / 4.0)
    nzd_score = (blend("NZDUSD") - blend("AUDNZD")) / 2.0
    cad_score = (-blend("USDCAD") - blend("AUDCAD")) / 2.0
    chf_score = (-blend("USDCHF") + blend("CHFJPY")) / 2.0
    xau_score = -(usd_score * 1.05) - (us10y_chg * 0.25)
    us30_score = spx_chg
    ustec_score = spx_chg

    scores = {
        "USD": usd_score,
        "GBP": gbp_score,
        "AUD": aud_score,
        "EUR": eur_score,
        "JPY": jpy_score,
        "NZD": nzd_score,
        "CAD": cad_score,
        "CHF": chf_score,
        "XAU": xau_score,
        "US30": us30_score,
        "USTEC": ustec_score,
    }

    labels = {}
    for c, sc in scores.items():
        if sc > 0.22:
            labels[c] = "FUERTE"
        elif sc < -0.22:
            labels[c] = "DEBIL"
        else:
            labels[c] = "NEUTRAL"

    core_currencies = ["USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"]
    return {
        "scores": {k: round(scores[k], 2) for k in core_currencies},
        "labels": labels,
        "all_scores": {k: round(v, 2) for k, v in scores.items()},
        "drivers": {
            "dxy_chg": round(dxy_chg, 2),
            "us10y_chg": round(us10y_chg, 2),
            "spx_chg": round(spx_chg, 2),
        },
    }


def compute_institutional_flow(strength, dfs_1d, dfs_4h):
    """Calcula flujo de inyección/retiro de liquidez, posicionamiento neto de fondos, rotación Risk-On/Off y divergencia SMT."""
    drivers = strength.get("drivers", {})
    dxy_chg = float(drivers.get("dxy_chg", 0.0))
    us10y_chg = float(drivers.get("us10y_chg", 0.0))
    spx_chg = float(drivers.get("spx_chg", 0.0))
    scores = strength.get("scores", {})
    labels = strength.get("labels", {})

    # 1) Flujo de Liquidez (Inyección vs. Retiro)
    if us10y_chg < -0.35 and dxy_chg <= 0.15:
        liq_regime = "INYECCIÓN DE LIQUIDEZ"
        liq_detail = "Caen rendimientos US10Y y cede presión DXY: entra liquidez hacia Oro, índices y divisas frente al USD."
    elif us10y_chg > 0.35 and dxy_chg >= -0.10:
        liq_regime = "RETIRO / DRENAJE DE LIQUIDEZ"
        liq_detail = "Suben bonos US10Y y se absorbe liquidez hacia el Dólar: presión bajista sobre XAUUSD y pares XXX/USD."
    else:
        liq_regime = "EQUILIBRIO SELECTIVO DE LIQUIDEZ"
        liq_detail = "Sin drenaje agresivo de bonos: los fondos rotan de forma selectiva por diferencial de tasas."

    # 2) Posicionamiento Neto de Grandes Fondos (Cesta de divisas)
    sorted_ccy = sorted(scores.items(), key=lambda x: x[1], reverse=True)
    long_funds = [f"{c} ({sc:+.2f})" for c, sc in sorted_ccy if sc > 0.22]
    short_funds = [f"{c} ({sc:+.2f})" for c, sc in reversed(sorted_ccy) if sc < -0.22]
    net_bias_txt = (
        f"Acumulación neta en {', '.join(long_funds[:3])}" if long_funds else "Sin acumulación extrema"
    ) + " · " + (
        f"Distribución neta en {', '.join(short_funds[:3])}" if short_funds else "Sin liquidación extrema"
    )

    # 3) Rotación Risk-On vs. Risk-Off
    audjpy_chg = (_pct_change(dfs_4h.get("AUDJPY"), 6) * 0.5) + (_pct_change(dfs_1d.get("AUDJPY"), 5) * 0.5)
    risk_score = (spx_chg * 0.6) + (audjpy_chg * 0.4)
    if risk_score > 0.25:
        risk_regime = "RISK-ON (APETITO POR RIESGO)"
        risk_detail = "Bolsas y AUDJPY al alza: los fondos rotan hacia AUD, NZD, CAD e índices."
    elif risk_score < -0.25:
        risk_regime = "RISK-OFF (AVERSIÓN / REFUGIO)"
        risk_detail = "Caída en apetito al riesgo: capitales buscan refugio en USD, JPY, CHF y Oro."
    else:
        risk_regime = "ROTACIÓN NEUTRAL / MIXTA"
        risk_detail = "Mercado sin pánico ni euforia global; priorizar cruces con asimetría FUERTE vs DÉBIL."

    # 4) Divergencia Institucional (SMT) entre correlacionados
    eur_chg = _pct_change(dfs_4h.get("EURUSD"), 6)
    gbp_chg = _pct_change(dfs_4h.get("GBPUSD"), 6)
    xau_chg = _pct_change(dfs_4h.get("XAUUSD"), 6)
    smt_alerts = []
    if dxy_chg > 0.25 and xau_chg > 0.25:
        smt_alerts.append("Divergencia SMT Alcista en XAUUSD: Oro sube pese a DXY fuerte (acumulación institucional).")
    elif dxy_chg < -0.25 and xau_chg < -0.25:
        smt_alerts.append("Divergencia SMT Bajista en XAUUSD: Oro no sube pese a DXY débil (distribución).")
    if (eur_chg > 0.22 and gbp_chg < -0.15) or (gbp_chg > 0.22 and eur_chg < -0.15):
        smt_alerts.append(f"Divergencia SMT EUR/GBP (EUR {eur_chg:+.2f}% vs GBP {gbp_chg:+.2f}%): flujo selectivo en EURGBP.")
    if not smt_alerts:
        smt_alerts.append("Correlaciones intermercado alineadas sin ruptura SMT anómala en 4H.")

    return {
        "liquidity_regime": liq_regime,
        "liquidity_detail": liq_detail,
        "net_positioning": net_bias_txt,
        "long_currencies": [c for c, lbl in labels.items() if lbl == "FUERTE"],
        "short_currencies": [c for c, lbl in labels.items() if lbl == "DEBIL"],
        "risk_regime": risk_regime,
        "risk_detail": risk_detail,
        "risk_score": round(risk_score, 2),
        "smt_alerts": smt_alerts,
    }


def build_asset_institutional_footprint(sym, item, direction, has_valid_ob, zone_kind, price, bsl, ssl, eq50, inst_flow):
    """Describe la huella institucional en el gráfico del activo + divergencia y flujo de fondos."""
    base, quote = item["base"], item["quote"]
    long_ccys = set(inst_flow.get("long_currencies", []))
    short_ccys = set(inst_flow.get("short_currencies", []))

    if base in long_ccys and quote in short_ccys:
        fund_flow = f"Flujo neto comprador institucional ({base} acumulado / {quote} distribuido)"
    elif base in short_ccys and quote in long_ccys:
        fund_flow = f"Flujo neto vendedor institucional ({base} distribuido / {quote} acumulado)"
    elif base in long_ccys or quote in short_ccys:
        fund_flow = f"Sesgo de fondos favorable a compra ({base} sobre {quote})"
    elif base in short_ccys or quote in long_ccys:
        fund_flow = f"Sesgo de fondos favorable a venta ({quote} sobre {base})"
    else:
        fund_flow = "Posicionamiento de fondos equilibrado en este cruce"

    if has_valid_ob:
        if zone_kind == "OB_FVG":
            footprint = "Huella institucional doble: Order Block + Vacío de Liquidez (FVG) con desplazamiento limpio"
        elif zone_kind == "OB":
            footprint = "Huella institucional de absorción: Order Block estructural pendiente de mitigación"
        else:
            footprint = "Huella de desequilibrio rápido: Fair Value Gap (FVG) sin mitigar"
    else:
        footprint = "Sin huella de bloque fresco intacto en ventana actual"

    zone_pos = "Descuento (<EQ50)" if price <= eq50 else "Prima (>EQ50)"
    smt_note = inst_flow["smt_alerts"][0] if inst_flow.get("smt_alerts") else ""

    return {
        "liquidity_regime": inst_flow["liquidity_regime"],
        "risk_regime": inst_flow["risk_regime"],
        "fund_flow": fund_flow,
        "chart_footprint": footprint,
        "equilibrium_zone": zone_pos,
        "smt_note": smt_note,
    }


def detect_swing_zone(df_4h, df_1h, direction, price, pip, decimals, eq50, asset_type, atr_1h, is_pullback_4h=False):
    if direction not in ("BUY", "SELL"):
        return {"valid": False}

    candidates = []
    vol_pad = max(pip * 3.5, atr_1h * 0.42)
    fvg_min_gap = pip * 2.0 if asset_type == "forex" else (pip * 5.0 if asset_type == "metal" else max(price * 0.0010, pip * 1.2))
    reentry_prefix = "REENTRADA 1D/4H" if is_pullback_4h else "ESTRUCTURA"

    for tf_name, df, tf_weight in [("1H", df_1h, 1.40), ("4H", df_4h, 1.30)]:
        if df is None or len(df) < 18:
            continue
        sub = df.tail(60).reset_index(drop=True)
        for i in range(len(sub) - 4, 2, -1):
            c0 = sub.iloc[i]
            c1 = sub.iloc[i + 1]
            c2 = sub.iloc[i + 2]
            after_slice = sub.iloc[i + 3:] if (i + 3) < len(sub) else sub.iloc[0:0]
            body0 = abs(float(c0["Close"]) - float(c0["Open"]))
            body1 = abs(float(c1["Close"]) - float(c1["Open"]))

            if body1 >= max(body0 * 1.15, pip * 2.2):
                if direction == "BUY" and float(c0["Close"]) < float(c0["Open"]) and float(c1["Close"]) > float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    fvg_low = float(c0["High"])
                    fvg_high = float(c2["Low"])
                    has_fvg = (fvg_high - fvg_low) >= fvg_min_gap
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_low - vol_pad, decimals)
                    intact = _is_block_intact("BUY", ob_low, ob_high, sl, after_slice, is_pure_fvg=False)
                    if intact and is_zone_still_respected_by_price("BUY", price, ob_low, ob_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 115.0):
                        tag = f"{reentry_prefix} COMPRA OB + FVG ({tf_name})" if has_fvg else f"{reentry_prefix} COMPRA OB ({tf_name})"
                        kind = "OB_FVG" if has_fvg else "OB"
                        candidates.append({
                            "valid": True, "has_fvg": has_fvg, "is_pure_fvg": False, "kind": kind, "tf": tf_name,
                            "entry": entry, "sl": sl, "ob_high": round(ob_high, decimals),
                            "ob_low": round(ob_low, decimals), "signal_tag": tag,
                            "safe_eq": entry <= eq50, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                        })

                if direction == "SELL" and float(c0["Close"]) > float(c0["Open"]) and float(c1["Close"]) < float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    fvg_high = float(c0["Low"])
                    fvg_low = float(c2["High"])
                    has_fvg = (fvg_high - fvg_low) >= fvg_min_gap
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_high + vol_pad, decimals)
                    intact = _is_block_intact("SELL", ob_low, ob_high, sl, after_slice, is_pure_fvg=False)
                    if intact and is_zone_still_respected_by_price("SELL", price, ob_low, ob_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 115.0):
                        tag = f"{reentry_prefix} VENTA OB + FVG ({tf_name})" if has_fvg else f"{reentry_prefix} VENTA OB ({tf_name})"
                        kind = "OB_FVG" if has_fvg else "OB"
                        candidates.append({
                            "valid": True, "has_fvg": has_fvg, "is_pure_fvg": False, "kind": kind, "tf": tf_name,
                            "entry": entry, "sl": sl, "ob_high": round(ob_high, decimals),
                            "ob_low": round(ob_low, decimals), "signal_tag": tag,
                            "safe_eq": entry >= eq50, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                        })

            if direction == "BUY" and float(c1["Close"]) > float(c1["Open"]) and (float(c2["Low"]) - float(c0["High"])) >= fvg_min_gap:
                fvg_low = float(c0["High"])
                fvg_high = float(c2["Low"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(min(float(c1["Low"]), float(c0["Low"])) - vol_pad, decimals)
                intact = _is_block_intact("BUY", fvg_low, fvg_high, sl, after_slice, is_pure_fvg=True)
                if intact and is_zone_still_respected_by_price("BUY", price, fvg_low, fvg_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 115.0):
                    candidates.append({
                        "valid": True, "has_fvg": True, "is_pure_fvg": True, "kind": "FVG", "tf": tf_name,
                        "entry": entry, "sl": sl, "ob_high": round(fvg_high, decimals),
                        "ob_low": round(fvg_low, decimals), "signal_tag": f"{reentry_prefix} COMPRA FVG ({tf_name})",
                        "safe_eq": entry <= eq50, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                    })

            if direction == "SELL" and float(c1["Close"]) < float(c1["Open"]) and (float(c0["Low"]) - float(c2["High"])) >= fvg_min_gap:
                fvg_high = float(c0["Low"])
                fvg_low = float(c2["High"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(max(float(c1["High"]), float(c0["High"])) + vol_pad, decimals)
                intact = _is_block_intact("SELL", fvg_low, fvg_high, sl, after_slice, is_pure_fvg=True)
                if intact and is_zone_still_respected_by_price("SELL", price, fvg_low, fvg_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 115.0):
                    candidates.append({
                        "valid": True, "has_fvg": True, "is_pure_fvg": True, "kind": "FVG", "tf": tf_name,
                        "entry": entry, "sl": sl, "ob_high": round(fvg_high, decimals),
                        "ob_low": round(fvg_low, decimals), "signal_tag": f"{reentry_prefix} VENTA FVG ({tf_name})",
                        "safe_eq": entry >= eq50, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                    })

    if not candidates:
        return {"valid": False}

    candidates.sort(
        key=lambda z: (
            1 if z["safe_eq"] else 0,
            1 if z["kind"] == "OB_FVG" else (0.75 if z["kind"] == "OB" else 0.35),
            z["recency"],
            z["tf_weight"],
            -z["dist"],
        ),
        reverse=True,
    )
    return candidates[0]


def detect_intraday_scalp_zone(
    df_1h, df_15m, direction, price, pip, decimals, asset_type, atr_15m,
    is_swing_reentry, swing_tp1=None, swing_entry=None, prioritize_m15=False
):
    """Escanea bloques en 15M/1H y activa REENTRADA CAMINO A TP1 cuando Swing se aleja >40 pips/puntos."""
    if direction not in ("BUY", "SELL"):
        return {"valid": False}

    candidates = []
    vol_pad = max(pip * 3.0, atr_15m * 0.75)
    fvg_min_gap = pip * 1.2 if asset_type == "forex" else (pip * 3.5 if asset_type == "metal" else max(price * 0.0007, pip))
    max_pullback_pips = 40.0 if prioritize_m15 else 70.0

    tf_order = [("15M", df_15m, 1.70), ("1H", df_1h, 1.25)] if prioritize_m15 else [("1H", df_1h, 1.55), ("15M", df_15m, 1.15)]

    for tf_name, df, tf_weight in tf_order:
        if df is None or len(df) < 16:
            continue
        sub = df.tail(52).reset_index(drop=True)
        for i in range(len(sub) - 4, 2, -1):
            c0 = sub.iloc[i]
            c1 = sub.iloc[i + 1]
            c2 = sub.iloc[i + 2]
            after_slice = sub.iloc[i + 3:] if (i + 3) < len(sub) else sub.iloc[0:0]
            body0 = abs(float(c0["Close"]) - float(c0["Open"]))
            body1 = abs(float(c1["Close"]) - float(c1["Open"]))

            prefix = "REENTRADA CAMINO A TP1" if prioritize_m15 else ("REENTRADA SCALP" if is_swing_reentry else "INTRADAY")

            if body1 >= max(body0 * 1.15, pip * 1.8):
                if direction == "BUY" and float(c0["Close"]) < float(c0["Open"]) and float(c1["Close"]) > float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    fvg_low = float(c0["High"])
                    fvg_high = float(c2["Low"])
                    has_fvg = (fvg_high - fvg_low) >= fvg_min_gap
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_low - vol_pad, decimals)
                    if not is_distinct_from_swing(asset_type, entry, swing_entry, pip):
                        continue
                    if swing_tp1 is not None and entry >= swing_tp1:
                        continue
                    intact = _is_block_intact("BUY", ob_low, ob_high, sl, after_slice, is_pure_fvg=False)
                    if intact and is_zone_still_respected_by_price("BUY", price, ob_low, ob_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, max_pullback_pips):
                        kind = "OB_FVG" if has_fvg else "OB"
                        tag = f"{prefix} COMPRA OB + FVG ({tf_name})" if has_fvg else f"{prefix} COMPRA OB ({tf_name})"
                        candidates.append({
                            "valid": True, "kind": kind, "tf": tf_name, "entry": entry, "sl": sl,
                            "ob_high": round(ob_high, decimals), "ob_low": round(ob_low, decimals),
                            "signal_tag": tag, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                        })

                if direction == "SELL" and float(c0["Close"]) > float(c0["Open"]) and float(c1["Close"]) < float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    fvg_high = float(c0["Low"])
                    fvg_low = float(c2["High"])
                    has_fvg = (fvg_high - fvg_low) >= fvg_min_gap
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_high + vol_pad, decimals)
                    if not is_distinct_from_swing(asset_type, entry, swing_entry, pip):
                        continue
                    if swing_tp1 is not None and entry <= swing_tp1:
                        continue
                    intact = _is_block_intact("SELL", ob_low, ob_high, sl, after_slice, is_pure_fvg=False)
                    if intact and is_zone_still_respected_by_price("SELL", price, ob_low, ob_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, max_pullback_pips):
                        kind = "OB_FVG" if has_fvg else "OB"
                        tag = f"{prefix} VENTA OB + FVG ({tf_name})" if has_fvg else f"{prefix} VENTA OB ({tf_name})"
                        candidates.append({
                            "valid": True, "kind": kind, "tf": tf_name, "entry": entry, "sl": sl,
                            "ob_high": round(ob_high, decimals), "ob_low": round(ob_low, decimals),
                            "signal_tag": tag, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                        })

            if direction == "BUY" and float(c1["Close"]) > float(c1["Open"]) and (float(c2["Low"]) - float(c0["High"])) >= fvg_min_gap:
                fvg_low = float(c0["High"])
                fvg_high = float(c2["Low"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(min(float(c1["Low"]), float(c0["Low"])) - vol_pad, decimals)
                if not is_distinct_from_swing(asset_type, entry, swing_entry, pip):
                    continue
                if swing_tp1 is not None and entry >= swing_tp1:
                    continue
                intact = _is_block_intact("BUY", fvg_low, fvg_high, sl, after_slice, is_pure_fvg=True)
                if intact and is_zone_still_respected_by_price("BUY", price, fvg_low, fvg_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, max_pullback_pips):
                    candidates.append({
                        "valid": True, "kind": "FVG", "tf": tf_name, "entry": entry, "sl": sl,
                        "ob_high": round(fvg_high, decimals), "ob_low": round(fvg_low, decimals),
                        "signal_tag": f"{prefix} COMPRA FVG ({tf_name})", "dist": abs(price - entry),
                        "tf_weight": tf_weight, "recency": i,
                    })

            if direction == "SELL" and float(c1["Close"]) < float(c1["Open"]) and (float(c0["Low"]) - float(c2["High"])) >= fvg_min_gap:
                fvg_high = float(c0["Low"])
                fvg_low = float(c2["High"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(max(float(c1["High"]), float(c0["High"])) + vol_pad, decimals)
                if not is_distinct_from_swing(asset_type, entry, swing_entry, pip):
                    continue
                if swing_tp1 is not None and entry <= swing_tp1:
                    continue
                intact = _is_block_intact("SELL", fvg_low, fvg_high, sl, after_slice, is_pure_fvg=True)
                if intact and is_zone_still_respected_by_price("SELL", price, fvg_low, fvg_high) and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, max_pullback_pips):
                    candidates.append({
                        "valid": True, "kind": "FVG", "tf": tf_name, "entry": entry, "sl": sl,
                        "ob_high": round(fvg_high, decimals), "ob_low": round(fvg_low, decimals),
                        "signal_tag": f"{prefix} VENTA FVG ({tf_name})", "dist": abs(price - entry),
                        "tf_weight": tf_weight, "recency": i,
                    })

    if not candidates:
        return {"valid": False}

    candidates.sort(
        key=lambda z: (
            1 if z["kind"] == "OB_FVG" else (0.75 if z["kind"] == "OB" else 0.45),
            z["tf_weight"],
            z["recency"],
            -z["dist"],
        ),
        reverse=True,
    )
    return candidates[0]


def update_streaks_tracker(
    streaks_store, sym, saved, direction, entry, sl, tp1, signal_tag,
    df_ref, price, now_str, now_ts, list_key="records", active_flag_key="has_valid_ob", candle_seconds=3600
):
    """Audita cada operación congelada hasta TP1 (WIN) o SL (LOSS) sin borrarla antes."""
    week_start_ts = int(streaks_store.get("week_start_ts", 0) or 0)
    records = streaks_store.get(list_key, [])
    seen_ids = {r.get("setup_id") for r in records if r.get("setup_id")}

    if not saved or not saved.get(active_flag_key):
        return

    setup_id = saved.get("setup_id")
    if not setup_id:
        return

    created_ts = int(saved.get("created_at", 0))
    if created_ts <= 0 or (now_ts - created_ts) < 60:
        return

    if week_start_ts > 0 and created_ts < week_start_ts:
        return

    s_dir = saved.get("direction", direction)
    s_entry = float(saved.get("entry", entry))
    s_sl = float(saved.get("sl", sl))
    s_tp1 = float(saved.get("tp1", tp1))
    entry_touched = bool(saved.get("entry_touched", False))

    outcome = None
    status_label = ""

    candles_to_check = []
    if df_ref is not None and not df_ref.empty:
        for idx, row in df_ref.tail(120).iterrows():
            try:
                ts = int(idx.timestamp()) if hasattr(idx, "timestamp") else 0
            except Exception:
                ts = 0
            if ts >= max(created_ts + candle_seconds, week_start_ts):
                candles_to_check.append((float(row["Low"]), float(row["High"])))
    candles_to_check.append((price, price))

    for low_v, high_v in candles_to_check:
        if not entry_touched:
            if s_dir == "BUY" and low_v <= s_entry:
                entry_touched = True
            elif s_dir == "SELL" and high_v >= s_entry:
                entry_touched = True

        if s_dir == "BUY":
            if high_v >= s_tp1:
                outcome = "WIN"
                status_label = "GANADA · LLEGÓ A TP1"
                break
            if low_v <= s_sl:
                outcome = "LOSS"
                status_label = "PERDIDA · TOCÓ STOP"
                break
        else:
            if low_v <= s_tp1:
                outcome = "WIN"
                status_label = "GANADA · LLEGÓ A TP1"
                break
            if high_v >= s_sl:
                outcome = "LOSS"
                status_label = "PERDIDA · TOCÓ STOP"
                break

    saved["entry_touched"] = entry_touched

    if outcome and setup_id not in seen_ids:
        records.insert(0, {
            "setup_id": setup_id,
            "symbol": sym,
            "direction": s_dir,
            "signal_tag": saved.get("signal_tag", signal_tag),
            "entry": s_entry,
            "sl": s_sl,
            "tp1": s_tp1,
            "outcome": outcome,
            "status_label": status_label,
            "counted": True,
            "closed_at": now_ts,
            "date": now_str,
        })
        streaks_store[list_key] = records[:150]


def summarize_streaks(streaks_store, list_key="records"):
    records = streaks_store.get(list_key, [])
    deduped = []
    seen = set()
    for r in records:
        if r.get("outcome") not in ("WIN", "LOSS"):
            continue
        sid = r.get("setup_id") or f"{r.get('symbol')}_{r.get('entry')}_{r.get('date')}"
        if sid in seen:
            continue
        seen.add(sid)
        deduped.append(r)

    wins = sum(1 for r in deduped if r.get("outcome") == "WIN")
    losses = sum(1 for r in deduped if r.get("outcome") == "LOSS")
    total = wins + losses
    win_rate = round((wins / total) * 100, 1) if total > 0 else 0.0

    current_streak = 0
    streak_type = "NONE"
    for r in deduped:
        out = r.get("outcome")
        if current_streak == 0:
            streak_type = out
            current_streak = 1
        elif out == streak_type:
            current_streak += 1
        else:
            break

    best_win_streak = 0
    cur_w = 0
    for r in reversed(deduped):
        if r.get("outcome") == "WIN":
            cur_w += 1
            best_win_streak = max(best_win_streak, cur_w)
        else:
            cur_w = 0

    return {
        "week_id": streaks_store.get("week_id", ""),
        "reset_at": streaks_store.get("reset_at", ""),
        "wins": wins,
        "losses": losses,
        "skipped_no_entry": 0,
        "total_counted": total,
        "win_rate": win_rate,
        "current_streak": current_streak,
        "streak_type": streak_type,
        "best_win_streak": best_win_streak,
        "records": deduped[:100],
    }


def main():
    now_utc = datetime.now(timezone.utc)
    now_ts = int(now_utc.timestamp())
    now_str = now_utc.strftime("%Y-%m-%d %H:%M UTC")
    now_bo_str = now_utc.astimezone(BOLIVIA_TZ).strftime("%Y-%m-%d %H:%M BOT")
    active_store = load_json_dict(ACTIVE_SETUPS_FILE)
    streaks_store = ensure_weekly_streaks_reset(load_json_dict(STREAKS_FILE), now_utc)
    active_day_store = load_json_dict(ACTIVE_DAY_SETUPS_FILE)
    if not active_day_store and isinstance(streaks_store.get("active_day_map"), dict):
        active_day_store = dict(streaks_store["active_day_map"])
    alerts_store = load_json_dict(ALERTS_FILE)
    calendar = fetch_forexfactory_calendar()
    news = fetch_market_news()

    dxy_1d = fetch_df("DX-Y.NYB", period="30d", interval="1d")
    dxy_h1 = fetch_df("DX-Y.NYB", period="15d", interval="1h")
    dxy_4h = dxy_h1.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna() if (dxy_h1 is not None and not dxy_h1.empty) else None

    us10y_1d = fetch_df("^TNX", period="30d", interval="1d")
    us10y_h1 = fetch_df("^TNX", period="15d", interval="1h")
    us10y_4h = us10y_h1.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna() if (us10y_h1 is not None and not us10y_h1.empty) else None

    spx_1d = fetch_df("^GSPC", period="30d", interval="1d")
    spx_h1 = fetch_df("^GSPC", period="15d", interval="1h")
    spx_4h = spx_h1.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna() if (spx_h1 is not None and not spx_h1.empty) else None

    dxy_val = round(float(dxy_1d["Close"].iloc[-1]), 2) if dxy_1d is not None and not dxy_1d.empty else 104.20
    us10y_val = round(float(us10y_1d["Close"].iloc[-1]), 2) if us10y_1d is not None and not us10y_1d.empty else 4.25

    dfs_1d, dfs_4h, dfs_1h, dfs_15m, dfs_1w = {}, {}, {}, {}, {}
    for item in ASSETS:
        sym, ticker = item["symbol"], item["yf"]
        dfs_1w[sym] = fetch_df(ticker, period="max", interval="1wk")
        dfs_1d[sym] = fetch_df(ticker, period="90d", interval="1d")
        h1_raw = fetch_df(ticker, period="30d", interval="1h")
        dfs_1h[sym] = h1_raw
        dfs_15m[sym] = fetch_df(ticker, period="7d", interval="15m")
        if h1_raw is not None and not h1_raw.empty:
            try:
                dfs_4h[sym] = h1_raw.resample("4h").agg({"Open": "first", "High": "max", "Low": "min", "Close": "last"}).dropna()
            except Exception:
                dfs_4h[sym] = None
        else:
            dfs_4h[sym] = None

    strength = compute_currency_strength(dfs_1d, dfs_4h, dxy_1d, dxy_4h, us10y_1d, us10y_4h, spx_1d, spx_4h)
    inst_flow = compute_institutional_flow(strength, dfs_1d, dfs_4h)
    assets_out = []

    for item in ASSETS:
        sym = item["symbol"]
        dec = item["decimals"]
        pip = item["pip"]
        d1, h4, h1, m15, w1 = dfs_1d.get(sym), dfs_4h.get(sym), dfs_1h.get(sym), dfs_15m.get(sym), dfs_1w.get(sym)

        ref_df = h1 if (h1 is not None and not h1.empty) else d1
        if ref_df is None or ref_df.empty:
            continue

        price = round(float(ref_df["Close"].iloc[-1]), dec)
        prev_day = float(d1["Close"].iloc[-2]) if (d1 is not None and len(d1) >= 2) else price
        chg_day = round(((price - prev_day) / prev_day) * 100, 2) if prev_day else 0.0

        bias_w = compute_tf_bias(w1)
        bias_d = compute_tf_bias(d1)
        bias_4h = compute_tf_bias(h4)
        bias_1h = compute_tf_bias(h1)

        b_lbl = strength["labels"].get(item["base"], "NEUTRAL")
        q_lbl = strength["labels"].get(item["quote"], "NEUTRAL")
        economy_short = f"{item['base']} {b_lbl} / {item['quote']} {q_lbl}"

        implied_dir, strength_mode = resolve_strength_direction(b_lbl, q_lbl)
        if implied_dir == "BUY":
            macro_dir = "SUBE"
        elif implied_dir == "SELL":
            macro_dir = "BAJA"
        else:
            macro_dir = "NEUTRAL"

        if bias_d in ("SUBE", "BAJA"):
            chart_bias = bias_d
        elif bias_4h in ("SUBE", "BAJA"):
            chart_bias = bias_4h
        elif bias_1h in ("SUBE", "BAJA"):
            chart_bias = bias_1h
        elif macro_dir in ("SUBE", "BAJA"):
            chart_bias = macro_dir
        else:
            chart_bias = bias_w

        # Lógica estricta: si hay FUERTE vs DEBIL (o sesgo claro de fuerza), jamás operar en contra
        if strength_mode == "STRICT":
            direction = implied_dir
            logical_conflict = (chart_bias in ("SUBE", "BAJA") and chart_bias != macro_dir)
        elif strength_mode == "BIAS":
            direction = implied_dir
            logical_conflict = (chart_bias in ("SUBE", "BAJA") and chart_bias != macro_dir)
        else:
            direction = "BUY" if chart_bias == "SUBE" else ("SELL" if chart_bias == "BAJA" else "BUY")
            logical_conflict = False

        weekly_turns = detect_weekly_turn_zones(w1, chart_bias, price, pip, dec)
        weekly_setup = weekly_turns[0] if weekly_turns else None

        strength_ok = is_allowed_by_strength(direction, b_lbl, q_lbl) and (not logical_conflict)

        atr_val = compute_atr(d1 if d1 is not None else ref_df, 14)
        if atr_val <= 0:
            atr_val = max(price * 0.004, pip * 20)
        atr_units = round(atr_val / pip, 1) if pip else 0

        atr_1h = compute_atr(h1 if h1 is not None else ref_df, 14)
        if atr_1h <= 0:
            atr_1h = max(pip * 4.0, atr_val * 0.25)

        atr_15m = compute_atr(m15 if m15 is not None else h1, 14)
        if atr_15m <= 0:
            atr_15m = max(pip * 2.0, atr_1h * 0.45)

        r_df = d1 if (d1 is not None and len(d1) >= 20) else ref_df
        r20_val = float(r_df["High"].tail(20).max() - r_df["Low"].tail(20).min())
        r20_units = round(r20_val / pip, 1) if pip else 0

        eq_df = h4.tail(30) if (h4 is not None and len(h4) >= 12) else ref_df.tail(48)
        bsl = round(float(eq_df["High"].max()), dec)
        ssl = round(float(eq_df["Low"].min()), dec)
        eq50 = round((bsl + ssl) / 2.0, dec)

        ev_today = [e["title"] for e in calendar if e["currency"] in (item["base"], item["quote"])]
        has_news = len(ev_today) > 0

        opposes_d1 = (bias_d != "NEUTRAL" and bias_d != macro_dir and macro_dir != "NEUTRAL")
        opposes_macro = (macro_dir != "NEUTRAL" and chart_bias != "NEUTRAL" and macro_dir != chart_bias)
        is_pullback_ltf = (bias_4h != chart_bias) or (bias_1h != chart_bias)

        saved = active_store.get(sym)
        if saved and saved.get("has_valid_ob"):
            update_streaks_tracker(
                streaks_store, sym, saved, direction,
                saved.get("entry", price), saved.get("sl", price), saved.get("tp1", price),
                saved.get("signal_tag", ""), h1, price, now_str, now_ts,
                list_key="records", active_flag_key="has_valid_ob", candle_seconds=3600
            )

        swing_cooldown = is_in_post_tp1_cooldown(streaks_store, sym, now_ts, list_key="records")
        quality_ok = (
            strength_ok
            and (not has_news)
            and (not swing_cooldown)
            and (not opposes_d1)
            and (not opposes_macro)
            and (chart_bias in ("SUBE", "BAJA"))
        )

        closed_ids = {r.get("setup_id") for r in streaks_store.get("records", []) if r.get("setup_id")}
        use_saved = False
        if saved and saved.get("has_valid_ob"):
            s_id = saved.get("setup_id")
            s_dir = saved.get("direction", "")
            s_entry = saved.get("entry", 0)
            s_sl = saved.get("sl", 0)
            s_tp1 = saved.get("tp1", 0)
            s_ob_low = saved.get("ob_low")
            s_ob_high = saved.get("ob_high")
            s_touched = bool(saved.get("entry_touched", False))
            already_closed = bool(s_id and s_id in closed_ids)
            in_play = (s_sl < price < s_tp1) if s_dir == "BUY" else (s_tp1 < price < s_sl)

            pending_valid = (
                is_zone_still_respected_by_price(s_dir, price, s_ob_low, s_ob_high)
                and is_allowed_by_strength(s_dir, b_lbl, q_lbl)
                and is_within_40_pips_cap(item["type"], price, s_entry, pip)
            )

            if (
                not already_closed
                and in_play
                and is_geometry_valid(s_dir, s_entry, s_sl, s_tp1)
                and has_min_stop_margin(item["type"], s_entry, s_sl, pip)
                and (s_touched or pending_valid)
            ):
                use_saved = True

        if use_saved:
            direction = saved["direction"]
            entry = saved["entry"]
            sl = saved["sl"]
            be_trigger = saved["be_trigger"]
            tp1 = saved["tp1"]
            tp2 = saved["tp2"]
            ob_high = saved["ob_high"]
            ob_low = saved["ob_low"]
            signal_tag = saved["signal_tag"]
            zone_kind = saved.get("zone_kind", "OB")
            has_valid_ob = True
            has_fvg = saved.get("has_fvg", False)
            is_pure_fvg = saved.get("is_pure_fvg", False)
            created_at = int(saved.get("created_at", now_ts))
            created_bo = saved.get("created_bo") or format_bolivia_time(created_at)
            saved["created_bo"] = created_bo
            entry_touched = bool(saved.get("entry_touched", False))
            active_store[sym] = saved
        else:
            zone = detect_swing_zone(h4, h1, direction, price, pip, dec, eq50, item["type"], atr_1h, is_pullback_ltf) if quality_ok else {"valid": False}
            if zone["valid"] and has_min_stop_margin(item["type"], zone["entry"], zone["sl"], pip):
                entry = zone["entry"]
                sl = zone["sl"]
                risk = abs(entry - sl)
                be_trigger = round(entry + risk if direction == "BUY" else entry - risk, dec)
                tp1 = round(entry + risk * 2.0 if direction == "BUY" else entry - risk * 2.0, dec)
                tp2 = round(entry + risk * 3.5 if direction == "BUY" else entry - risk * 3.5, dec)
                ob_high = zone["ob_high"]
                ob_low = zone["ob_low"]
                signal_tag = zone["signal_tag"]
                zone_kind = zone["kind"]
                has_valid_ob = True
                has_fvg = zone["has_fvg"]
                is_pure_fvg = zone["is_pure_fvg"]
                created_at = now_ts
                created_bo = format_bolivia_time(created_at)
                entry_touched = False
                setup_id = f"{sym}_{direction}_{entry}_{created_at}"
                active_store[sym] = {
                    "setup_id": setup_id,
                    "has_valid_ob": True, "has_fvg": has_fvg, "is_pure_fvg": is_pure_fvg,
                    "zone_kind": zone_kind, "direction": direction, "entry": entry, "sl": sl,
                    "be_trigger": be_trigger, "tp1": tp1, "tp2": tp2, "ob_high": ob_high,
                    "ob_low": ob_low, "signal_tag": signal_tag, "created_at": created_at,
                    "created_bo": created_bo,
                    "entry_touched": False,
                }
            else:
                entry = price
                sl = round(price - atr_val * 0.85 if direction == "BUY" else price + atr_val * 0.85, dec)
                risk = max(pip * 25, abs(entry - sl))
                be_trigger = round(entry + risk if direction == "BUY" else entry - risk, dec)
                tp1 = round(entry + risk * 2.0 if direction == "BUY" else entry - risk * 2.0, dec)
                tp2 = round(entry + risk * 3.5 if direction == "BUY" else entry - risk * 3.5, dec)
                ob_high = round(price + pip * 6, dec)
                ob_low = round(price - pip * 6, dec)
                signal_tag = (
                    "BLOQUEADO POR NOTICIA ALTO IMPACTO" if has_news else
                    ("ENFRIAMIENTO 4H POST-TP1" if swing_cooldown else
                    ("CHOQUE FUERZA VS GRÁFICO - ESPERAR" if logical_conflict else "SIN ZONA SWING - ESPERAR"))
                )
                zone_kind = "NONE"
                has_valid_ob = False
                has_fvg = False
                is_pure_fvg = False
                created_at = now_ts
                created_bo = format_bolivia_time(created_at)
                entry_touched = False
                active_store.pop(sym, None)

        if tp1 < entry < sl:
            direction = "SELL"
        elif sl < entry < tp1:
            direction = "BUY"

        run_away_info = (
            evaluate_swing_run_away(item["type"], direction, price, entry, sl, tp1, pip)
            if has_valid_ob
            else {"moved_40p": False, "run_away": False, "needs_day_reentry": False, "dist_pips": 0.0, "risk": pip}
        )

        caution_reasons = []
        if has_valid_ob:
            if has_news:
                caution_reasons.append(f"Noticia de alto impacto hoy ({', '.join(ev_today[:2])})")
            if run_away_info["run_away"]:
                if run_away_info["needs_day_reentry"]:
                    caution_reasons.append(f"Se alejó {run_away_info['dist_pips']} pips (>40p) · Ver reentrada en DAY")
                else:
                    caution_reasons.append(f"Se alejó {run_away_info['dist_pips']} pips y está cerca de TP1 ({tp1})")
            if bias_w == "NEUTRAL":
                caution_reasons.append("Semanal (1S) lateral")
            if macro_dir == "NEUTRAL":
                caution_reasons.append("Divisas en equilibrio (NEUTRAL)")
            if bias_d != "NEUTRAL" and bias_d != chart_bias:
                caution_reasons.append(f"Rebote diario ({bias_d})")
            if bias_4h != "NEUTRAL" and bias_4h != chart_bias:
                caution_reasons.append(f"Retroceso 4H ({bias_4h})")
            if (direction == "BUY" and entry > eq50) or (direction == "SELL" and entry < eq50):
                caution_reasons.append("Zona en borde EQ-50% (4H)")

        swing_active = has_valid_ob and (bias_d == chart_bias) and (macro_dir == chart_bias)
        near_entry = has_valid_ob and (not run_away_info["run_away"]) and is_near_entry(item["type"], price, entry, pip)

        is_swing_reentry = bool(
            run_away_info["needs_day_reentry"]
            or has_valid_ob
            or (bias_d == chart_bias and bias_1h == chart_bias)
        )
        day_ref_df = m15 if (m15 is not None and not m15.empty) else h1
        day_candle_sec = 60 if (m15 is not None and not m15.empty) else 300

        saved_day = active_day_store.get(sym)
        if saved_day and saved_day.get("has_valid"):
            update_streaks_tracker(
                streaks_store, sym, saved_day, direction,
                saved_day.get("entry", price), saved_day.get("sl", price), saved_day.get("tp1", price),
                saved_day.get("signal_tag", ""), day_ref_df, price, now_str, now_ts,
                list_key="day_records", active_flag_key="has_valid", candle_seconds=day_candle_sec
            )

        day_cooldown = is_in_post_tp1_cooldown(streaks_store, sym, now_ts, list_key="day_records")
        blocked_near_swing_tp1 = bool(has_valid_ob and run_away_info["run_away"] and not run_away_info["needs_day_reentry"])
        intraday_ok = (
            strength_ok
            and (not has_news)
            and (not day_cooldown)
            and (not blocked_near_swing_tp1)
            and (not opposes_d1)
            and (not opposes_macro)
            and (chart_bias in ("SUBE", "BAJA"))
        )

        closed_day_ids = {r.get("setup_id") for r in streaks_store.get("day_records", []) if r.get("setup_id")}
        use_saved_day = False
        if saved_day and saved_day.get("has_valid"):
            ds_id = saved_day.get("setup_id")
            ds_dir = saved_day.get("direction", "")
            ds_entry = saved_day.get("entry", 0)
            ds_sl = saved_day.get("sl", 0)
            ds_tp1 = saved_day.get("tp1", 0)
            ds_ob_low = saved_day.get("ob_low")
            ds_ob_high = saved_day.get("ob_high")
            ds_touched = bool(saved_day.get("entry_touched", False))
            ds_closed = bool(ds_id and ds_id in closed_day_ids)
            ds_in_play = (ds_sl < price < ds_tp1) if ds_dir == "BUY" else (ds_tp1 < price < ds_sl)

            ds_pending_valid = (
                is_zone_still_respected_by_price(ds_dir, price, ds_ob_low, ds_ob_high)
                and is_allowed_by_strength(ds_dir, b_lbl, q_lbl)
                and is_within_day_cap(item["type"], price, ds_entry, pip)
            )

            if (
                not ds_closed
                and ds_in_play
                and is_geometry_valid(ds_dir, ds_entry, ds_sl, ds_tp1)
                and has_min_stop_margin(item["type"], ds_entry, ds_sl, pip)
                and (ds_touched or ds_pending_valid)
            ):
                use_saved_day = True

        if use_saved_day:
            d_created_at = int(saved_day.get("created_at", now_ts))
            d_created_bo = saved_day.get("created_bo") or format_bolivia_time(d_created_at)
            saved_day["created_at"] = d_created_at
            saved_day["created_bo"] = d_created_bo
            intraday_setup = {
                "has_valid": True,
                "is_reentry": bool(saved_day.get("is_reentry", is_swing_reentry)),
                "zone_kind": saved_day.get("zone_kind", "OB"),
                "tf": saved_day.get("tf", "1H"),
                "win_prob": int(saved_day.get("win_prob", 80)),
                "direction": saved_day["direction"],
                "signal_tag": saved_day["signal_tag"],
                "entry": saved_day["entry"],
                "sl": saved_day["sl"],
                "be": saved_day["be"],
                "tp1": saved_day["tp1"],
                "tp2": saved_day["tp2"],
                "ob_high": saved_day["ob_high"],
                "ob_low": saved_day["ob_low"],
                "created_at": d_created_at,
                "created_bo": d_created_bo,
            }
            active_day_store[sym] = saved_day
        else:
            swing_target_cap = tp1 if (has_valid_ob and run_away_info["needs_day_reentry"]) else None
            swing_entry_ref = entry if has_valid_ob else None
            prioritize_m15 = bool(has_valid_ob and run_away_info["needs_day_reentry"])
            day_zone = detect_intraday_scalp_zone(
                h1, m15, direction, price, pip, dec, item["type"], atr_15m,
                is_swing_reentry, swing_tp1=swing_target_cap, swing_entry=swing_entry_ref,
                prioritize_m15=prioritize_m15
            ) if intraday_ok else {"valid": False}
            if day_zone["valid"] and has_min_stop_margin(item["type"], day_zone["entry"], day_zone["sl"], pip):
                d_entry = day_zone["entry"]
                d_sl = day_zone["sl"]
                d_risk = abs(d_entry - d_sl)
                d_be = round(d_entry + d_risk if direction == "BUY" else d_entry - d_risk, dec)
                d_tp1 = round(d_entry + d_risk * 2.0 if direction == "BUY" else d_entry - d_risk * 2.0, dec)
                d_tp2 = round(d_entry + d_risk * 3.0 if direction == "BUY" else d_entry - d_risk * 3.0, dec)
                day_score = min(95, 74 + (14 if day_zone["kind"] == "OB_FVG" else (10 if day_zone["kind"] == "OB" else 7)) + (5 if is_swing_reentry else 0))
                d_setup_id = f"DAY_{sym}_{direction}_{d_entry}_{now_ts}"
                d_tag = day_zone["signal_tag"]
                d_created_bo = format_bolivia_time(now_ts)
                intraday_setup = {
                    "has_valid": True,
                    "is_reentry": is_swing_reentry,
                    "zone_kind": day_zone["kind"],
                    "tf": day_zone["tf"],
                    "win_prob": day_score,
                    "direction": direction,
                    "signal_tag": d_tag,
                    "entry": d_entry,
                    "sl": d_sl,
                    "be": d_be,
                    "tp1": d_tp1,
                    "tp2": d_tp2,
                    "ob_high": day_zone["ob_high"],
                    "ob_low": day_zone["ob_low"],
                    "created_at": now_ts,
                    "created_bo": d_created_bo,
                }
                active_day_store[sym] = {
                    "setup_id": d_setup_id,
                    "has_valid": True,
                    "is_reentry": is_swing_reentry,
                    "zone_kind": day_zone["kind"],
                    "tf": day_zone["tf"],
                    "win_prob": day_score,
                    "direction": direction,
                    "signal_tag": d_tag,
                    "entry": d_entry,
                    "sl": d_sl,
                    "be": d_be,
                    "tp1": d_tp1,
                    "tp2": d_tp2,
                    "ob_high": day_zone["ob_high"],
                    "ob_low": day_zone["ob_low"],
                    "created_at": now_ts,
                    "created_bo": d_created_bo,
                    "entry_touched": False,
                }
            else:
                no_day_tag = (
                    "BLOQUEADO POR NOTICIA ALTO IMPACTO" if has_news else
                    ("ENFRIAMIENTO 4H POST-TP1" if day_cooldown else
                    ("ESPERAR · CERCA DE TP1 SWING" if blocked_near_swing_tp1 else
                    ("CHOQUE FUERZA VS GRÁFICO - ESPERAR" if logical_conflict else "SIN ZONA INTRADAY 1H/15M")))
                )
                intraday_setup = {
                    "has_valid": False,
                    "is_reentry": is_swing_reentry,
                    "zone_kind": "NONE",
                    "tf": "15M" if prioritize_m15 else "1H",
                    "win_prob": 45,
                    "direction": direction,
                    "signal_tag": no_day_tag,
                    "entry": price,
                    "sl": sl,
                    "be": be_trigger,
                    "tp1": tp1,
                    "tp2": tp2,
                    "ob_high": round(price + pip * 4, dec),
                    "ob_low": round(price - pip * 4, dec),
                    "created_at": now_ts,
                    "created_bo": format_bolivia_time(now_ts),
                }
                active_day_store.pop(sym, None)

        if not has_valid_ob:
            entry_mode = "ESPERAR"
            verdict_title = (
                "ESPERAR · NOTICIA ALTO IMPACTO" if has_news else
                ("ESPERAR · ENFRIAMIENTO 4H" if swing_cooldown else
                ("ESPERAR · CHOQUE FUERZA/GRÁFICO" if logical_conflict else "ESPERAR · SIN ZONA / FILTRO"))
            )
        elif run_away_info["run_away"]:
            entry_mode = "REENTRADA_EN_DAY"
            verdict_title = "YA REACCIONÓ · REENTRADA EN DAY" if run_away_info["needs_day_reentry"] else "YA REACCIONÓ · CERCA DE TP1"
        elif swing_active and use_saved:
            entry_mode = "REENTRADA_SWING_PRECAUCION"
            verdict_title = "EN CURSO · ACTIVA" if entry_touched else "SWING PRINCIPAL · ZONA"
        elif swing_active:
            entry_mode = "SWING_PRINCIPAL"
            verdict_title = "SWING PRINCIPAL · ZONA" if not caution_reasons else "SWING PRINCIPAL · PRECAUCIÓN"
        elif is_pullback_ltf:
            entry_mode = "REENTRADA_1D_4H"
            verdict_title = "REENTRADA 4H/1H · ZONA" if not caution_reasons else "REENTRADA 4H/1H · PRECAUCIÓN"
        else:
            entry_mode = "SWING_SECUNDARIO"
            verdict_title = "SWING · ZONA" if not caution_reasons else "SWING · PRECAUCIÓN"

        is_safe_entry = has_valid_ob and len(caution_reasons) == 0

        score = 65 if has_valid_ob else 45
        if has_valid_ob:
            score += 20 if zone_kind == "OB_FVG" else (15 if zone_kind == "OB" else 11)
        if swing_active:
            score += 8
        if strength_mode == "STRICT" and not logical_conflict:
            score += 5
        if near_entry:
            score += 4
        if caution_reasons:
            score -= min(14, len(caution_reasons) * 3)
        win_prob = max(35, min(96, score))

        alignment = (
            "ALIGNED" if (macro_dir == chart_bias and chart_bias != "NEUTRAL" and not logical_conflict) else
            ("OPPOSED" if (logical_conflict or (macro_dir != "NEUTRAL" and chart_bias != "NEUTRAL" and macro_dir != chart_bias)) else "NEUTRAL")
        )

        asset_footprint = build_asset_institutional_footprint(
            sym, item, direction, has_valid_ob, zone_kind, price, bsl, ssl, eq50, inst_flow
        )

        zone_desc = "OB + FVG" if zone_kind == "OB_FVG" else ("FVG limpio" if zone_kind == "FVG" else ("OB estructural" if zone_kind == "OB" else "Sin zona"))
        reason_detail = (
            "Bloqueado por noticia de alto impacto hoy." if has_news else
            ("En enfriamiento obligatorio de 4H tras ganar TP1." if swing_cooldown else
            ("Choque lógico: la fuerza relativa y el gráfico apuntan en direcciones opuestas." if logical_conflict else
            ("Bloqueado por fuerza relativa o flujo contrario." if (not strength_ok or opposes_d1 or opposes_macro) else
            "Sin estructura de bloque intacto en ventana actual.")))
        )
        reentry_hint = (
            f" Entrada Swing ya se alejó {run_away_info['dist_pips']} pips (>40p): ver reentrada limpia 15M/1H en DAY rumbo a {tp1}."
            if (has_valid_ob and run_away_info["needs_day_reentry"]) else
            (f" Entrada Swing ya corrió {run_away_info['dist_pips']} pips y está cerca de TP1 ({tp1})."
             if (has_valid_ob and run_away_info["run_away"]) else "")
        )
        macro_reason = (
            f"{economy_short} | {asset_footprint['fund_flow']} | {asset_footprint['chart_footprint']} | "
            f"1S:{bias_w}, 1D:{bias_d}, 4H:{bias_4h}, 1H:{bias_1h} | EQ-50% (4H): {eq50}. "
            + (f"Estado: {verdict_title}.{reentry_hint}" if has_valid_ob else f"ESPERAR: {reason_detail}")
        )

        swing_plan = (
            f"1) Entrada Swing en {entry} con SL estructural en {sl}. "
            f"2) Al tocar {be_trigger} (+1R), mover SL a Break Even. "
            f"3) Asegurar parciales en TP1 (1:2.0 en {tp1}) y buscar Swing TP (1:3.5 en {tp2})."
        )

        if has_valid_ob and near_entry and is_safe_entry and (not run_away_info["run_away"]):
            alert_key = f"NEAR_{sym}_{direction}_{entry}"
            if alert_key not in alerts_store:
                send_push(
                    f"LATICCE: {sym} ({'COMPRA' if direction == 'BUY' else 'VENTA'})",
                    f"{verdict_title} | {signal_tag} | Ent: {entry} | SL: {sl} | TP1: {tp1}"
                )
                alerts_store[alert_key] = now_ts

        assets_out.append({
            "symbol": sym,
            "type": item["type"],
            "base": item["base"],
            "quote": item["quote"],
            "decimals": dec,
            "pip": pip,
            "price": price,
            "chg_day": chg_day,
            "win_prob": win_prob,
            "has_valid_ob": has_valid_ob,
            "entry_touched": entry_touched,
            "run_away": run_away_info["run_away"],
            "zone_kind": zone_kind,
            "entry_mode": entry_mode,
            "near_entry": near_entry,
            "is_safe_entry": is_safe_entry,
            "caution_reasons": caution_reasons,
            "economy_short": economy_short,
            "macro_dir": macro_dir,
            "chart_bias": chart_bias,
            "structure_event": "BULLISH BOS" if direction == "BUY" else "BEARISH BOS",
            "tf_bias": {"weekly": bias_w, "daily": bias_d, "h4": bias_4h, "h1": bias_1h},
            "volatility": {"atr_units": atr_units, "range20_units": r20_units},
            "liquidity": {"bsl": bsl, "ssl": ssl, "eq50": eq50},
            "institutional_footprint": asset_footprint,
            "ob_high": ob_high,
            "ob_low": ob_low,
            "created_at": created_at,
            "created_bo": created_bo,
            "macro_reason": macro_reason,
            "confluence": {
                "score": win_prob,
                "alignment": alignment,
                "verdict_title": verdict_title,
                "verdict_sub": f"{zone_desc} · {signal_tag}",
            },
            "setup": {
                "direction": direction,
                "signal_tag": signal_tag,
                "entry": entry,
                "sl": sl,
                "be": be_trigger,
                "tp1": tp1,
                "tp2": tp2,
                "created_at": created_at,
                "created_bo": created_bo,
            },
            "intraday_setup": intraday_setup,
            "weekly_setup": weekly_setup,
            "weekly_turns": weekly_turns,
            "swing_potential": {"active": swing_active, "plan": swing_plan},
            "news_warning": {"active": has_news, "currencies": f"{item['base']}/{item['quote']}", "events": ev_today},
            "candles": {
                "1w": df_to_candles(w1, dec, 160),
                "1d": df_to_candles(d1, dec, 45),
                "4h": df_to_candles(h4, dec, 45),
                "1h": df_to_candles(h1, dec, 45),
                "15m": df_to_candles(m15, dec, 50),
            },
        })

    if len(alerts_store) > 150:
        alerts_store = dict(sorted(alerts_store.items(), key=lambda x: x[1])[-150:])

    valid_syms = {a["symbol"] for a in assets_out}
    active_store = {k: v for k, v in active_store.items() if k in valid_syms}
    active_day_store = {k: v for k, v in active_day_store.items() if k in valid_syms}

    streaks_store["active_day_map"] = active_day_store
    save_json_atomic(ACTIVE_SETUPS_FILE, active_store)
    save_json_atomic(ACTIVE_DAY_SETUPS_FILE, active_day_store)
    save_json_atomic(STREAKS_FILE, streaks_store)
    save_json_atomic(ALERTS_FILE, alerts_store)
    streaks_summary = summarize_streaks(streaks_store, list_key="records")
    day_streaks_summary = summarize_streaks(streaks_store, list_key="day_records")

    ranked = sorted(
        assets_out,
        key=lambda x: (
            1 if (x["swing_potential"]["active"] and not x.get("run_away")) else 0,
            1 if (x["has_valid_ob"] and not x.get("run_away")) else 0,
            1 if x["near_entry"] else 0,
            x["win_prob"],
        ),
        reverse=True,
    )
    top = ranked[0] if ranked and ranked[0]["has_valid_ob"] else None
    focus_pick = {}
    if top:
        focus_pick = {
            "primary": {
                "symbol": top["symbol"],
                "dir_label": "COMPRA" if top["setup"]["direction"] == "BUY" else "VENTA",
                "probability": top["win_prob"],
                "signal_tag": top["setup"]["signal_tag"],
                "entry": top["setup"]["entry"],
                "sl": top["setup"]["sl"],
                "tp1": top["setup"]["tp1"],
                "created_at": top.get("created_at", now_ts),
                "created_bo": top.get("created_bo", ""),
                "is_safe": top["is_safe_entry"],
                "is_swing": top["swing_potential"]["active"],
                "near_entry": top["near_entry"],
                "entry_mode": top["entry_mode"],
            }
        }

    payload = {
        "last_updated": now_bo_str,
        "last_updated_utc": now_str,
        "brief": {
            "dxy": dxy_val,
            "us10y": us10y_val,
            "headline": f"Radar Swing & Ultrón Day v16.26 · DXY {dxy_val} · Bonos US10Y {us10y_val}%",
            "summary": f"{inst_flow['liquidity_regime']} · {inst_flow['risk_regime']} · Horario Bolivia (BOT UTC-4).",
        },
        "currency_strength": strength,
        "institutional_flow": inst_flow,
        "streaks": streaks_summary,
        "day_streaks": day_streaks_summary,
        "calendar": calendar,
        "news": news,
        "focus_pick": focus_pick,
        "assets": assets_out,
    }

    save_json_atomic("data.json", payload)
    print(f"Actualizado LATICCE v16.26 ({len(assets_out)} activos · Swing {streaks_summary['wins']}W/{streaks_summary['losses']}L · Day {day_streaks_summary['wins']}W/{day_streaks_summary['losses']}L)")


if __name__ == "__main__":
    main()
