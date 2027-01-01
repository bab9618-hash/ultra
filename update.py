import json
import os
import time
from datetime import datetime, timezone, timedelta
import urllib.parse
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

ASSETS = [
    # Metales e Indices (3)
    {"symbol": "XAUUSD", "yf": "GC=F", "type": "metal", "decimals": 2, "pip": 0.1, "base": "XAU", "quote": "USD"},
    {"symbol": "US30", "yf": "^DJI", "type": "index", "decimals": 2, "pip": 1.0, "base": "US30", "quote": "USD"},
    {"symbol": "USTEC", "yf": "^IXIC", "type": "index", "decimals": 2, "pip": 1.0, "base": "USTEC", "quote": "USD"},
    # Majors USD (7)
    {"symbol": "EURUSD", "yf": "EURUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "USD"},
    {"symbol": "GBPUSD", "yf": "GBPUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "USD"},
    {"symbol": "AUDUSD", "yf": "AUDUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "USD"},
    {"symbol": "NZDUSD", "yf": "NZDUSD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "USD"},
    {"symbol": "USDJPY", "yf": "JPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "USD", "quote": "JPY"},
    {"symbol": "USDCAD", "yf": "CAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CAD"},
    {"symbol": "USDCHF", "yf": "CHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CHF"},
    # Cruces Institucionales (8)
    {"symbol": "EURJPY", "yf": "EURJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "EUR", "quote": "JPY"},
    {"symbol": "GBPJPY", "yf": "GBPJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "GBP", "quote": "JPY"},
    {"symbol": "AUDJPY", "yf": "AUDJPY=X", "type": "forex", "decimals": 3, "pip": 0.01, "base": "AUD", "quote": "JPY"},
    {"symbol": "EURGBP", "yf": "EURGBP=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "GBP"},
    {"symbol": "EURCAD", "yf": "EURCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "CAD"},
    {"symbol": "GBPCAD", "yf": "GBPCAD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "CAD"},
    {"symbol": "AUDNZD", "yf": "AUDNZD=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "NZD"},
    {"symbol": "CADCHF", "yf": "CADCHF=X", "type": "forex", "decimals": 5, "pip": 0.0001, "base": "CAD", "quote": "CHF"},
]


def get_monday_ny_window(now_utc):
    """Devuelve (week_id, start_ts_utc) desde el lunes a las 07:00 AM hora Bolivia (UTC-4)."""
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
            "reset_at": now_utc.strftime("%Y-%m-%d %H:%M UTC"),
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


def is_within_40_pips_cap(asset_type, price, entry, pip):
    dist = abs(float(price) - float(entry))
    if asset_type == "forex":
        return (dist / pip) <= 65.0
    if asset_type == "metal":
        return (dist / pip) <= 260.0
    return (dist / max(float(price), 1e-9)) <= 0.018


def is_within_day_cap(asset_type, price, entry, pip):
    dist = abs(float(price) - float(entry))
    if asset_type == "forex":
        return (dist / pip) <= 40.0
    if asset_type == "metal":
        return (dist / pip) <= 160.0
    return (dist / max(float(price), 1e-9)) <= 0.011


def is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, max_pips=65.0):
    risk = max(abs(entry - sl), pip * 2)
    dist = abs(price - entry)

    if asset_type == "forex":
        within_near_range = (dist / pip) <= max_pips
    elif asset_type == "metal":
        within_near_range = (dist / pip) <= (max_pips * 4.0)
    else:
        within_near_range = (dist / max(price, 1e-9)) <= (0.016 if max_pips >= 30 else 0.0085)

    if not within_near_range:
        return False

    if direction == "BUY":
        not_already_run = price < (entry + risk * 0.85)
        return (price > sl) and not_already_run

    if direction == "SELL":
        not_already_run = price > (entry - risk * 0.85)
        return (price < sl) and not_already_run

    return False


def is_near_entry(asset_type, price, entry, pip):
    diff = abs(price - entry)
    if asset_type == "forex":
        units = diff / pip if pip else diff
        return units <= 28.0
    if asset_type == "metal":
        units = diff / pip if pip else diff
        return units <= 55.0
    return (diff / max(price, 1e-9)) <= 0.0045


def is_allowed_by_strength(direction, b_lbl, q_lbl):
    if direction == "SELL" and b_lbl == "FUERTE" and q_lbl == "DEBIL":
        return False
    if direction == "BUY" and b_lbl == "DEBIL" and q_lbl == "FUERTE":
        return False
    if direction == "BUY":
        return (b_lbl == "FUERTE" and q_lbl != "FUERTE") or (q_lbl == "DEBIL" and b_lbl != "DEBIL") or (b_lbl != "DEBIL" and q_lbl != "FUERTE")
    if direction == "SELL":
        return (b_lbl == "DEBIL" and q_lbl != "DEBIL") or (q_lbl == "FUERTE" and b_lbl != "FUERTE") or (b_lbl != "FUERTE" and q_lbl != "DEBIL")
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


def compute_tf_bias(df):
    if df is None or len(df) < 15:
        return "NEUTRAL"
    closes = df["Close"].astype(float)
    ema12 = closes.ewm(span=12).mean().iloc[-1]
    ema26 = closes.ewm(span=26).mean().iloc[-1]
    last_c = closes.iloc[-1]
    prev_c = closes.iloc[-5]
    if last_c > ema12 and last_c > prev_c and ema12 >= ema26 * 0.9990:
        return "SUBE"
    if last_c < ema12 and last_c < prev_c and ema12 <= ema26 * 1.0010:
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


def parse_numeric_metric(raw_val):
    if not raw_val:
        return None
    cleaned = raw_val.strip().replace(",", "")
    mult = 1.0
    if cleaned.endswith("%"):
        cleaned = cleaned[:-1]
    elif cleaned.endswith("K"):
        mult = 1e3
        cleaned = cleaned[:-1]
    elif cleaned.endswith("M"):
        mult = 1e6
        cleaned = cleaned[:-1]
    elif cleaned.endswith("B"):
        mult = 1e9
        cleaned = cleaned[:-1]
    try:
        return float(cleaned) * mult
    except Exception:
        return None


def explain_calendar_event(ccy, title):
    t = title.lower()
    if "fomc" in t or "minutes" in t:
        return (
            f"Actas de la Fed ({ccy}): revelan si el banco central mantendrá tasas altas (alcista para {ccy}) "
            f"o si planea recortarlas pronto (bajista para {ccy}). Suele generar mechazos fuertes los primeros minutos."
        )
    if "rate" in t or "monetary policy" in t:
        return (
            f"Decisión de tasas ({ccy}): si sube o mantiene un tono firme (hawkish), tiende a fortalecer al {ccy}; "
            f"si recorta o suena suave (dovish), suele debilitarlo. Evita abrir órdenes 15 min antes."
        )
    if "cpi" in t or "inflation" in t or "pce" in t or "ppi" in t:
        return (
            f"Inflación ({ccy}): si sale más alta de lo esperado, suele subir al {ccy} (retrasa recortes de tasas); "
            f"si sale más baja, suele debilitarlo."
        )
    if "non-farm" in t or "nfp" in t or "employment" in t or "unemployment" in t or "payrolls" in t:
        return (
            f"Empleo ({ccy}): más empleo / menos desempleo suele fortalecer al {ccy}; "
            f"cifras débiles suelen debilitarlo. Alta volatilidad en el primer minuto."
        )
    if "gdp" in t or "retail sales" in t or "pmi" in t or "ism" in t:
        return (
            f"Actividad económica ({ccy}): un dato por encima de lo esperado favorece al {ccy}; "
            f"por debajo suele presionarlo a la baja."
        )
    return f"Dato macro de alto impacto en {ccy} ({title}): alta volatilidad probable; evita abrir órdenes 15 min antes."


def build_event_lifecycle(ccy, title, time_bo, countdown, actual, forecast, previous, is_past):
    actual_n = parse_numeric_metric(actual)
    forecast_n = parse_numeric_metric(forecast)

    if not is_past:
        return {
            "status": "UPCOMING",
            "status_label": "PENDIENTE",
            "summary_es": f"A las {time_bo} sale {title} ({ccy}) [{countdown or 'pronto'}]. {explain_calendar_event(ccy, title)}",
            "post_reaction_es": "Aún no publicado; espera el disparo inicial y el barrido de liquidez antes de tomar dirección.",
            "action_es": "No abras órdenes 15 min antes; protege con BE o reduce exposición si ya estás dentro.",
        }

    if actual and actual_n is not None and forecast_n is not None:
        diff = actual_n - forecast_n
        if abs(diff) <= max(abs(forecast_n) * 0.01, 1e-9):
            surprise = "en línea con lo esperado"
            bias_txt = f"reacción mixta en {ccy} (prioriza estructura técnica en 1H/4H)"
        elif diff > 0:
            surprise = f"por encima del consenso ({actual} vs {forecast})"
            bias_txt = f"presión alcista inicial para {ccy} (si el mercado la sostiene tras el mechazo)"
        else:
            surprise = f"por debajo del consenso ({actual} vs {forecast})"
            bias_txt = f"presión bajista inicial para {ccy} (si el mercado la sostiene tras el mechazo)"
        return {
            "status": "RELEASED",
            "status_label": "PUBLICADO",
            "summary_es": f"Ya salió {title} ({ccy}): dato {surprise} (Previo: {previous or '—'}).",
            "post_reaction_es": f"Después de la noticia: {bias_txt}; vigila si el primer impulso se revierte (trampa de liquidez).",
            "action_es": "Espera el cierre de la vela de 15M/1H y opera solo reentradas limpias en OB/FVG a favor del nuevo flujo.",
        }

    if actual:
        return {
            "status": "RELEASED",
            "status_label": "PUBLICADO",
            "summary_es": f"Ya salió {title} ({ccy}): dato real {actual} (Consenso: {forecast or '—'}, Previo: {previous or '—'}).",
            "post_reaction_es": f"Tras el dato, {ccy} suele digerir el titular en 15–60 min; evita perseguir velas extendidas.",
            "action_es": "Confirma estructura en 15M/1H y retoma setups solo si no hay invalidación del sesgo diario.",
        }

    return {
        "status": "RELEASED",
        "status_label": "YA OCURRIÓ",
        "summary_es": f"Ya pasó {title} ({ccy}) de las {time_bo} (dato real aún no reflejado en el feed).",
        "post_reaction_es": f"En fase post-noticia: {ccy} suele normalizar spreads y definir continuación o reversión en 4H/1H.",
        "action_es": "Revisa si el mechazo barrió BSL/SSL; si hubo ruptura limpia, espera retroceso a EQ-50% / OB.",
    }


def format_countdown(delta_td):
    total_mins = int(delta_td.total_seconds() // 60)
    if total_mins <= 0:
        return "hace poco"
    days = total_mins // (60 * 24)
    rem_mins = total_mins % (60 * 24)
    hours = rem_mins // 60
    mins = rem_mins % 60
    if days > 0:
        return f"en {days} d {hours} h"
    if hours > 0:
        return f"en {hours} h {mins} min"
    return f"en {mins} min"


def fetch_forexfactory_calendar():
    upcoming_events = []
    released_today = []
    try:
        req = urllib.request.Request(
            "https://nfs.faireconomy.media/ff_calendar_thisweek.xml",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        raw = urllib.request.urlopen(req, timeout=8).read()
        root = ET.fromstring(raw)
        now_utc = datetime.now(timezone.utc)
        now_bo = now_utc.astimezone(BOLIVIA_TZ)
        today_str = now_bo.strftime("%m-%d-%Y")

        for ev in root.findall("event"):
            impact = (ev.findtext("impact") or "").strip()
            date_txt = (ev.findtext("date") or "").strip()
            tm_raw = (ev.findtext("time") or "").strip()
            if impact != "High":
                continue

            ccy = (ev.findtext("country") or "").strip()
            title = (ev.findtext("title") or "").strip()
            actual = (ev.findtext("actual") or "").strip()
            forecast = (ev.findtext("forecast") or "").strip()
            previous = (ev.findtext("previous") or "").strip()

            ev_utc = None
            ev_date_bo = date_txt
            ev_time_bo = tm_raw
            countdown = ""
            is_past = False
            try:
                ev_utc = datetime.strptime(f"{date_txt} {tm_raw}", "%m-%d-%Y %I:%M%p").replace(tzinfo=timezone.utc)
                ev_bo = ev_utc.astimezone(BOLIVIA_TZ)
                ev_date_bo = ev_bo.strftime("%m-%d-%Y")
                ev_time_bo = ev_bo.strftime("%I:%M%p").lstrip("0").lower() + " BOT"
                is_past = ev_utc <= now_utc
                countdown = "ya ocurrió" if is_past else format_countdown(ev_utc - now_utc)
            except Exception:
                pass

            if actual:
                probable_label = f"Real: {actual} (Cons: {forecast or '—'} · Prev: {previous or '—'})"
            elif forecast:
                probable_label = f"Consenso: {forecast} (Prev: {previous or '—'})"
            else:
                probable_label = "Sin consenso con fuente"

            lifecycle = build_event_lifecycle(
                ccy, title, ev_time_bo, countdown, actual, forecast, previous, is_past
            )

            item = {
                "currency": ccy,
                "title": title,
                "time": ev_time_bo,
                "date": ev_date_bo,
                "impact": "ALTO",
                "is_past": is_past,
                "status": lifecycle["status"],
                "status_label": lifecycle["status_label"],
                "actual": actual,
                "forecast": forecast,
                "previous": previous,
                "countdown": countdown,
                "probable_label": probable_label,
                "plain_es": lifecycle["summary_es"],
                "post_reaction_es": lifecycle["post_reaction_es"],
                "action_es": lifecycle["action_es"],
            }

            if ev_utc is not None:
                if ev_utc >= (now_utc - timedelta(minutes=30)):
                    upcoming_events.append(item)
                elif ev_date_bo == today_str:
                    released_today.append(item)
            elif ev_date_bo == today_str:
                released_today.append(item)

        return (upcoming_events + released_today)[:12]
    except Exception:
        pass
    return []


def translate_to_es(text):
    try:
        q = urllib.parse.quote(text)
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=en&tl=es&dt=t&q={q}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=6).read().decode("utf-8")
        data = json.loads(raw)
        return "".join(part[0] for part in data[0] if part and part[0])
    except Exception:
        return text


def fetch_market_news():
    items = []
    try:
        url = "https://feeds.finance.yahoo.com/rss/2.0/headline?s=GC=F,EURUSD=X,^GSPC&region=US&lang=en-US"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        raw = urllib.request.urlopen(req, timeout=8).read()
        root = ET.fromstring(raw)
        for it in root.findall(".//item")[:8]:
            title_en = (it.findtext("title") or "").strip()
            title_es = translate_to_es(title_en)
            link = (it.findtext("link") or "#").strip()
            pub = (it.findtext("pubDate") or "")[:16]
            items.append({
                "title": title_es,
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
    counts = {c: 0 for c in currencies}
    pairs_map = [
        ("EURUSD", "EUR", "USD"), ("GBPUSD", "GBP", "USD"), ("AUDUSD", "AUD", "USD"),
        ("NZDUSD", "NZD", "USD"), ("USDJPY", "USD", "JPY"), ("USDCAD", "USD", "CAD"),
        ("USDCHF", "USD", "CHF"), ("EURJPY", "EUR", "JPY"), ("GBPJPY", "GBP", "JPY"),
        ("AUDJPY", "AUD", "JPY"), ("EURGBP", "EUR", "GBP"), ("EURCAD", "EUR", "CAD"),
        ("GBPCAD", "GBP", "CAD"), ("AUDNZD", "AUD", "NZD"), ("CADCHF", "CAD", "CHF"),
    ]
    for sym, b, q in pairs_map:
        d1 = dfs_1d.get(sym)
        h4 = dfs_4h.get(sym)
        if d1 is not None and len(d1) >= 7 and h4 is not None and len(h4) >= 10:
            try:
                chg_d = (float(d1["Close"].iloc[-1]) - float(d1["Close"].iloc[-6])) / float(d1["Close"].iloc[-6])
                chg_h = (float(h4["Close"].iloc[-1]) - float(h4["Close"].iloc[-9])) / float(h4["Close"].iloc[-9])
                combo = (chg_d * 0.75 + chg_h * 0.25) * 100
                scores[b] += combo
                scores[q] -= combo
                counts[b] += 1
                counts[q] += 1
            except Exception:
                continue

    for c in currencies:
        if counts[c] > 0:
            scores[c] = (scores[c] / counts[c]) * 3.5

    labels = {}
    for c, sc in scores.items():
        if sc >= 0.35:
            labels[c] = "FUERTE"
        elif sc <= -0.35:
            labels[c] = "DEBIL"
        else:
            labels[c] = "NEUTRAL"
    return {"scores": {k: round(v, 2) for k, v in scores.items()}, "labels": labels}


def compute_weekly_currency_strength(dfs_1w, dfs_1d, dxy_df=None, us10y_df=None):
    """Fuerza semanal informativa (NO altera la estrategia diaria) + pulso semanal DXY y US10Y."""
    currencies = ["USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"]
    scores = {c: 0.0 for c in currencies}
    counts = {c: 0 for c in currencies}
    pairs_map = [
        ("EURUSD", "EUR", "USD"), ("GBPUSD", "GBP", "USD"), ("AUDUSD", "AUD", "USD"),
        ("NZDUSD", "NZD", "USD"), ("USDJPY", "USD", "JPY"), ("USDCAD", "USD", "CAD"),
        ("USDCHF", "USD", "CHF"), ("EURJPY", "EUR", "JPY"), ("GBPJPY", "GBP", "JPY"),
        ("AUDJPY", "AUD", "JPY"), ("EURGBP", "EUR", "GBP"), ("EURCAD", "EUR", "CAD"),
        ("GBPCAD", "GBP", "CAD"), ("AUDNZD", "AUD", "NZD"), ("CADCHF", "CAD", "CHF"),
    ]
    for sym, b, q in pairs_map:
        w1 = dfs_1w.get(sym)
        d1 = dfs_1d.get(sym)
        if w1 is not None and len(w1) >= 6 and d1 is not None and len(d1) >= 6:
            try:
                chg_w = (float(w1["Close"].iloc[-1]) - float(w1["Close"].iloc[-5])) / float(w1["Close"].iloc[-5])
                chg_d = (float(d1["Close"].iloc[-1]) - float(d1["Close"].iloc[-6])) / float(d1["Close"].iloc[-6])
                combo = (chg_w * 0.65 + chg_d * 0.35) * 100
                scores[b] += combo
                scores[q] -= combo
                counts[b] += 1
                counts[q] += 1
            except Exception:
                continue

    for c in currencies:
        if counts[c] > 0:
            scores[c] = (scores[c] / counts[c]) * 2.5

    labels = {}
    for c, sc in scores.items():
        if sc >= 0.40:
            labels[c] = "FUERTE"
        elif sc <= -0.40:
            labels[c] = "DEBIL"
        else:
            labels[c] = "NEUTRAL"

    def _macro_weekly_info(df, name, unit=""):
        if df is None or len(df) < 6:
            return {"name": name, "value": None, "chg_pct": 0.0, "trend": "NEUTRAL", "note_es": f"Sin suficientes velas semanales para {name}."}
        try:
            cur = float(df["Close"].iloc[-1])
            prev = float(df["Close"].iloc[-6])
            chg = round(((cur - prev) / prev) * 100, 2) if prev else 0.0
            if chg >= 0.35:
                trend = "SUBE"
                note = f"{name} sube {chg}% en la última semana ({round(prev, 2)}{unit} → {round(cur, 2)}{unit})."
            elif chg <= -0.35:
                trend = "BAJA"
                note = f"{name} baja {chg}% en la última semana ({round(prev, 2)}{unit} → {round(cur, 2)}{unit})."
            else:
                trend = "NEUTRAL"
                note = f"{name} se mantiene lateral ({chg}%) en la última semana."
            return {"name": name, "value": round(cur, 2), "chg_pct": chg, "trend": trend, "note_es": note}
        except Exception:
            return {"name": name, "value": None, "chg_pct": 0.0, "trend": "NEUTRAL", "note_es": f"Error leyendo {name}."}

    dxy_info = _macro_weekly_info(dxy_df, "DXY")
    us10y_info = _macro_weekly_info(us10y_df, "US10Y", "%")

    return {
        "scores": {k: round(v, 2) for k, v in scores.items()},
        "labels": labels,
        "dxy": dxy_info,
        "us10y": us10y_info,
        "note_es": "Cálculo semanal basado en velas 1S (65%) y 1D (35%) junto al pulso semanal de DXY y US10Y. Solo informativo, no altera las señales.",
    }


def detect_sr_zones(df_1d, df_4h, price, pip, decimals, asset_type):
    """Detecta zonas de Soporte y Resistencia con explicación del porqué están marcadas."""
    raw_levels = []
    tol = pip * 18 if asset_type == "forex" else (pip * 60 if asset_type == "metal" else max(price * 0.004, pip * 10))

    for tf_name, df, weight in [("1D", df_1d, 2), ("4H", df_4h, 1)]:
        if df is None or len(df) < 15:
            continue
        sub = df.tail(60).reset_index(drop=True)
        highs = sub["High"].astype(float).values
        lows = sub["Low"].astype(float).values
        for i in range(2, len(sub) - 2):
            if highs[i] >= highs[i - 1] and highs[i] >= highs[i - 2] and highs[i] >= highs[i + 1] and highs[i] >= highs[i + 2]:
                raw_levels.append({"level": highs[i], "tf": tf_name, "kind": "RESISTENCIA", "weight": weight})
            if lows[i] <= lows[i - 1] and lows[i] <= lows[i - 2] and lows[i] <= lows[i + 1] and lows[i] <= lows[i + 2]:
                raw_levels.append({"level": lows[i], "tf": tf_name, "kind": "SOPORTE", "weight": weight})

    if not raw_levels:
        return []

    clusters = []
    for item in sorted(raw_levels, key=lambda x: x["level"]):
        placed = False
        for cl in clusters:
            if abs(item["level"] - cl["center"]) <= tol:
                cl["levels"].append(item["level"])
                cl["center"] = sum(cl["levels"]) / len(cl["levels"])
                cl["touches"] += 1
                cl["tfs"].add(item["tf"])
                cl["weight"] += item["weight"]
                placed = True
                break
        if not placed:
            clusters.append({
                "center": item["level"],
                "levels": [item["level"]],
                "touches": 1,
                "tfs": {item["tf"]},
                "weight": item["weight"],
            })

    resistances = []
    supports = []
    for cl in clusters:
        lvl = round(cl["center"], decimals)
        zone_low = round(min(cl["levels"]), decimals)
        zone_high = round(max(cl["levels"]), decimals)
        tfs_str = "/".join(sorted(cl["tfs"], reverse=True))
        touches = cl["touches"]
        dist_pips = round(abs(lvl - price) / pip, 1) if pip else 0.0

        if lvl >= price:
            z_type = "RESISTENCIA"
            reason = (
                f"Zona de oferta en {tfs_str} con {touches} {'toque previo' if touches == 1 else 'toques previos'} "
                f"donde el precio frenó y rechazó al alza. A {dist_pips} pips sobre el precio actual."
            )
            resistances.append({
                "type": z_type,
                "level": lvl,
                "zone_low": zone_low,
                "zone_high": zone_high,
                "touches": touches,
                "tf": tfs_str,
                "dist_pips": dist_pips,
                "reason_es": reason,
            })
        else:
            z_type = "SOPORTE"
            reason = (
                f"Zona de demanda en {tfs_str} con {touches} {'toque previo' if touches == 1 else 'toques previos'} "
                f"donde el precio encontró compradores y rebotó. A {dist_pips} pips debajo del precio actual."
            )
            supports.append({
                "type": z_type,
                "level": lvl,
                "zone_low": zone_low,
                "zone_high": zone_high,
                "touches": touches,
                "tf": tfs_str,
                "dist_pips": dist_pips,
                "reason_es": reason,
            })

    resistances.sort(key=lambda z: (abs(z["level"] - price), -z["touches"]))
    supports.sort(key=lambda z: (abs(z["level"] - price), -z["touches"]))
    return list(reversed(resistances[:3])) + supports[:3]


def build_sr_directional_analysis(df_1d, df_4h, df_1h, sr_zones, price, pip, decimals, chart_bias, bias_d, bias_4h, bias_1h, atr_val):
    """
    Construye el análisis direccional tipo Trading Central / Exness:
    - Garantiza siempre al menos 1 soporte y 1 resistencia visibles (aunque el precio esté en mínimo/máximo reciente).
    - Elige el Pivote (nivel de control), escalonamiento • / •• / ••• y Objetivos.
    - Calcula RSI(14), MA(20), MA(50) y MACD para explicar en palabras sencillas.
    """
    resistances = [z for z in (sr_zones or []) if z.get("type") == "RESISTENCIA"]
    supports = [z for z in (sr_zones or []) if z.get("type") == "SOPORTE"]

    step = max(atr_val * 0.45, pip * 18) if atr_val and atr_val > 0 else pip * 25

    def _make_synth(lvl, z_type, reason):
        lvl_r = round(float(lvl), decimals)
        return {
            "type": z_type,
            "level": lvl_r,
            "zone_low": round(lvl_r - pip * 4, decimals),
            "zone_high": round(lvl_r + pip * 4, decimals),
            "touches": 1,
            "tf": "PROY",
            "dist_pips": round(abs(lvl_r - price) / pip, 1) if pip else 0.0,
            "reason_es": reason,
        }

    # Ordenar de más cercana a más lejana
    resistances.sort(key=lambda z: abs(z["level"] - price))
    supports.sort(key=lambda z: abs(z["level"] - price))

    # Garantizar 3 resistencias y 3 soportes escalonados (sin dejar un lado vacío)
    while len(resistances) < 3:
        base = resistances[-1]["level"] if resistances else price
        idx = len(resistances) + 1
        resistances.append(_make_synth(
            base + step * (0.9 if idx == 1 else 0.75),
            "RESISTENCIA",
            f"Resistencia proyectada (R{idx}) basada en volatilidad ATR cuando el precio está cerca de máximos recientes."
        ))
    while len(supports) < 3:
        base = supports[-1]["level"] if supports else price
        idx = len(supports) + 1
        supports.append(_make_synth(
            base - step * (0.9 if idx == 1 else 0.75),
            "SOPORTE",
            f"Soporte proyectado (S{idx}) basado en volatilidad ATR cuando el precio está presionando mínimos recientes."
        ))

    # Asignar fuerza (•, ••, •••)
    for idx, z in enumerate(resistances[:3]):
        z["dots"] = "•" * (idx + 1)
    for idx, z in enumerate(supports[:3]):
        z["dots"] = "•" * (idx + 1)

    is_bull = chart_bias == "SUBE"
    if is_bull:
        pivot = supports[0]
        target1 = resistances[0]
        target2 = resistances[1]
        alt1 = supports[1]
        alt2 = supports[2]
        headline = f"Intradía: Objetivo {target1['level']}"
        preference_es = (
            f"La subida se mantiene siempre que el soporte (pivote) se sitúe en {pivot['level']}, "
            f"con {target1['level']} y {target2['level']} como objetivos."
        )
        alt_es = f"Por debajo de {pivot['level']}, esperar caída hacia {alt1['level']} y {alt2['level']}."
    else:
        pivot = resistances[0]
        target1 = supports[0]
        target2 = supports[1]
        alt1 = resistances[1]
        alt2 = resistances[2]
        headline = f"Intradía: Presión bajista hacia {target1['level']}"
        preference_es = (
            f"La caída se mantiene siempre que la resistencia (pivote) se sitúe en {pivot['level']}, "
            f"con {target1['level']} y {target2['level']} como objetivos donde vigilar posible rebote."
        )
        alt_es = f"Por encima de {pivot['level']}, esperar rebote hacia {alt1['level']} y {alt2['level']}."

    pips_t1 = round(abs(target1["level"] - price) / pip, 1) if pip else 0.0
    pips_t2 = round(abs(target2["level"] - price) / pip, 1) if pip else 0.0
    range_label = (
        f"Puede {'subir' if is_bull else 'caer'} entre {int(round(min(pips_t1, pips_t2)))} y {int(round(max(pips_t1, pips_t2)))} pips"
    )

    # Indicadores técnicos para el comentario en palabras sencillas
    ref = df_1h if (df_1h is not None and len(df_1h) >= 35) else (df_4h if (df_4h is not None and len(df_4h) >= 35) else df_1d)
    rsi_val = None
    ma20 = None
    ma50 = None
    macd_above = None
    macd_pos = None
    comment_parts = []

    if ref is not None and len(ref) >= 25:
        closes = ref["Close"].astype(float)
        # RSI 14
        delta = closes.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean().replace(0, 1e-9)
        rs = gain / loss
        rsi_series = 100 - (100 / (1 + rs))
        if pd.notna(rsi_series.iloc[-1]):
            rsi_val = round(float(rsi_series.iloc[-1]), 1)
            if rsi_val >= 70:
                comment_parts.append(
                    f"El RSI está en {rsi_val} (sobrecompra): muestra mucha fuerza compradora, pero también riesgo de un descanso o corrección corta."
                )
            elif rsi_val <= 30:
                comment_parts.append(
                    f"El RSI está en {rsi_val} (sobreventa): muestra mucha presión vendedora, aunque cerca del piso fuerte podría dar un rebote técnico."
                )
            elif rsi_val >= 52:
                comment_parts.append(f"El RSI está en {rsi_val}: los compradores mantienen el control por ahora.")
            elif rsi_val <= 48:
                comment_parts.append(f"El RSI está en {rsi_val}: los vendedores mantienen el control por ahora.")
            else:
                comment_parts.append(f"El RSI está neutral en {rsi_val}: mercado equilibrado esperando definición.")

        # MACD
        ema12 = closes.ewm(span=12).mean()
        ema26 = closes.ewm(span=26).mean()
        macd_line = ema12 - ema26
        signal_line = macd_line.ewm(span=9).mean()
        if pd.notna(macd_line.iloc[-1]) and pd.notna(signal_line.iloc[-1]):
            macd_above = bool(macd_line.iloc[-1] > signal_line.iloc[-1])
            macd_pos = bool(macd_line.iloc[-1] >= 0)
            comment_parts.append(
                f"El MACD está {'por encima' if macd_above else 'por debajo'} de su línea de señal y es {'positivo (impulso alcista)' if macd_pos else 'negativo (impulso bajista)'}."
            )

        # Medias móviles 20 y 50
        if len(closes) >= 20:
            ma20 = round(float(closes.rolling(20).mean().iloc[-1]), decimals)
        if len(closes) >= 50:
            ma50 = round(float(closes.rolling(50).mean().iloc[-1]), decimals)
        if ma20 is not None and ma50 is not None:
            pos_txt = "por encima" if (price > ma20 and price > ma50) else ("por debajo" if (price < ma20 and price < ma50) else "entre")
            comment_parts.append(
                f"Además, el precio cotiza {pos_txt} de las medias móviles de 20 y 50 periodos ({ma20} y {ma50}, respectivamente)."
            )

    if not comment_parts:
        comment_parts.append("Estructura basada en los máximos y mínimos recientes de 1D/4H; vigila el respeto del pivote antes de tomar dirección.")

    return {
        "bias": "SUBE" if is_bull else "BAJA",
        "headline": headline,
        "range_label": range_label,
        "preference_es": preference_es,
        "alt_es": alt_es,
        "comment_es": " ".join(comment_parts),
        "pivot": pivot,
        "target1": target1,
        "target2": target2,
        "resistances": list(reversed(resistances[:3])),  # R3, R2, R1
        "supports": supports[:3],                        # S1, S2, S3
        "indicators": {
            "rsi": rsi_val,
            "ma20": ma20,
            "ma50": ma50,
            "macd_above": macd_above,
            "macd_pos": macd_pos,
        },
        "trend": {
            "intraday": bias_1h,
            "short_term": bias_4h,
            "medium_term": bias_d,
        },
    }


def detect_swing_zone(df_4h, df_1h, direction, price, pip, decimals, eq50, asset_type, atr_1h, is_pullback_4h=False):
    if direction not in ("BUY", "SELL"):
        return {"valid": False}

    candidates = []
    vol_pad = max(pip * 3.5, atr_1h * 0.45)
    reentry_prefix = "REENTRADA 1S/4H" if is_pullback_4h else "RETROCESO"
    eq_buy_cap = eq50 * 1.0025
    eq_sell_floor = eq50 * 0.9975

    for tf_name, df, tf_weight in [("1H", df_1h, 1.35), ("4H", df_4h, 1.25)]:
        if df is None or len(df) < 18:
            continue
        sub = df.tail(56).reset_index(drop=True)
        for i in range(len(sub) - 4, 2, -1):
            c0 = sub.iloc[i]
            c1 = sub.iloc[i + 1]
            c2 = sub.iloc[i + 2]
            after_slice = sub.iloc[i + 2:]
            body0 = abs(float(c0["Close"]) - float(c0["Open"]))
            body1 = abs(float(c1["Close"]) - float(c1["Open"]))

            if body1 >= max(body0 * 1.15, pip * 2.2):
                if direction == "BUY" and float(c0["Close"]) < float(c0["Open"]) and float(c1["Close"]) > float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    has_fvg = float(c2["Low"]) > float(c0["High"])
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_low - vol_pad, decimals)
                    not_broken = all(float(r["Low"]) > sl for _, r in after_slice.iterrows())
                    if not_broken and entry <= eq_buy_cap and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 60.0):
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
                    has_fvg = float(c2["High"]) < float(c0["Low"])
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_high + vol_pad, decimals)
                    not_broken = all(float(r["High"]) < sl for _, r in after_slice.iterrows())
                    if not_broken and entry >= eq_sell_floor and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 60.0):
                        tag = f"{reentry_prefix} VENTA OB + FVG ({tf_name})" if has_fvg else f"{reentry_prefix} VENTA OB ({tf_name})"
                        kind = "OB_FVG" if has_fvg else "OB"
                        candidates.append({
                            "valid": True, "has_fvg": has_fvg, "is_pure_fvg": False, "kind": kind, "tf": tf_name,
                            "entry": entry, "sl": sl, "ob_high": round(ob_high, decimals),
                            "ob_low": round(ob_low, decimals), "signal_tag": tag,
                            "safe_eq": entry >= eq50, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                        })

            if direction == "BUY" and float(c2["Low"]) > float(c0["High"]) + pip * 0.6:
                fvg_low = float(c0["High"])
                fvg_high = float(c2["Low"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(min(float(c1["Low"]), float(c0["Low"])) - vol_pad, decimals)
                not_broken = all(float(r["Low"]) > sl for _, r in after_slice.iterrows())
                if not_broken and entry <= eq_buy_cap and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 60.0):
                    candidates.append({
                        "valid": True, "has_fvg": True, "is_pure_fvg": True, "kind": "FVG", "tf": tf_name,
                        "entry": entry, "sl": sl, "ob_high": round(fvg_high, decimals),
                        "ob_low": round(fvg_low, decimals), "signal_tag": f"{reentry_prefix} COMPRA FVG ({tf_name})",
                        "safe_eq": entry <= eq50, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                    })

            if direction == "SELL" and float(c2["High"]) < float(c0["Low"]) - pip * 0.6:
                fvg_high = float(c0["Low"])
                fvg_low = float(c2["High"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(max(float(c1["High"]), float(c0["High"])) + vol_pad, decimals)
                not_broken = all(float(r["High"]) < sl for _, r in after_slice.iterrows())
                if not_broken and entry >= eq_sell_floor and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 60.0):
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


def detect_intraday_scalp_zone(df_1h, df_15m, direction, price, pip, decimals, asset_type, atr_15m, is_swing_reentry):
    if direction not in ("BUY", "SELL"):
        return {"valid": False}

    candidates = []
    vol_pad = max(pip * 3.0, atr_15m * 0.65)
    fvg_min_gap = pip * 0.8 if asset_type == "forex" else (pip * 3.0 if asset_type == "metal" else max(price * 0.0006, pip))

    for tf_name, df, tf_weight in [("1H", df_1h, 1.40), ("15M", df_15m, 1.20)]:
        if df is None or len(df) < 16:
            continue
        sub = df.tail(48).reset_index(drop=True)
        for i in range(len(sub) - 4, 2, -1):
            c0 = sub.iloc[i]
            c1 = sub.iloc[i + 1]
            c2 = sub.iloc[i + 2]
            after_slice = sub.iloc[i + 2:]
            body0 = abs(float(c0["Close"]) - float(c0["Open"]))
            body1 = abs(float(c1["Close"]) - float(c1["Open"]))

            prefix = "REENTRADA SCALP" if is_swing_reentry else "INTRADAY"

            if body1 >= max(body0 * 1.15, pip * 1.8):
                if direction == "BUY" and float(c0["Close"]) < float(c0["Open"]) and float(c1["Close"]) > float(c1["Open"]):
                    ob_low = float(c0["Low"])
                    ob_high = float(c0["High"])
                    has_fvg = float(c2["Low"]) > float(c0["High"])
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_low - vol_pad, decimals)
                    not_broken = all(float(r["Low"]) > sl for _, r in after_slice.iterrows())
                    if not_broken and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 30.0):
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
                    has_fvg = float(c2["High"]) < float(c0["Low"])
                    entry = round((ob_high + ob_low) / 2.0, decimals)
                    sl = round(ob_high + vol_pad, decimals)
                    not_broken = all(float(r["High"]) < sl for _, r in after_slice.iterrows())
                    if not_broken and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 30.0):
                        kind = "OB_FVG" if has_fvg else "OB"
                        tag = f"{prefix} VENTA OB + FVG ({tf_name})" if has_fvg else f"{prefix} VENTA OB ({tf_name})"
                        candidates.append({
                            "valid": True, "kind": kind, "tf": tf_name, "entry": entry, "sl": sl,
                            "ob_high": round(ob_high, decimals), "ob_low": round(ob_low, decimals),
                            "signal_tag": tag, "dist": abs(price - entry), "tf_weight": tf_weight, "recency": i,
                        })

            if direction == "BUY" and float(c2["Low"]) > float(c0["High"]) + fvg_min_gap:
                fvg_low = float(c0["High"])
                fvg_high = float(c2["Low"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(min(float(c1["Low"]), float(c0["Low"])) - vol_pad, decimals)
                not_broken = all(float(r["Low"]) > sl for _, r in after_slice.iterrows())
                if not_broken and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 30.0):
                    candidates.append({
                        "valid": True, "kind": "FVG", "tf": tf_name, "entry": entry, "sl": sl,
                        "ob_high": round(fvg_high, decimals), "ob_low": round(fvg_low, decimals),
                        "signal_tag": f"{prefix} COMPRA FVG ({tf_name})", "dist": abs(price - entry),
                        "tf_weight": tf_weight, "recency": i,
                    })

            if direction == "SELL" and float(c2["High"]) < float(c0["Low"]) - fvg_min_gap:
                fvg_high = float(c0["Low"])
                fvg_low = float(c2["High"])
                entry = round((fvg_high + fvg_low) / 2.0, decimals)
                sl = round(max(float(c1["High"]), float(c0["High"])) + vol_pad, decimals)
                not_broken = all(float(r["High"]) < sl for _, r in after_slice.iterrows())
                if not_broken and is_fresh_pullback_pending(direction, price, entry, sl, asset_type, pip, 30.0):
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
            z["recency"],
            z["tf_weight"],
            -z["dist"],
        ),
        reverse=True,
    )
    return candidates[0]


def update_streaks_tracker(
    streaks_store, sym, saved, direction, entry, sl, tp1, signal_tag,
    df_ref, price, now_str, now_ts, list_key="records", active_flag_key="has_valid_ob", candle_seconds=3600
):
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
    counted = False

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
            else:
                moved_tp1 = (high_v >= s_tp1) if s_dir == "BUY" else (low_v <= s_tp1)
                moved_sl = (low_v <= s_sl) if s_dir == "BUY" else (high_v >= s_sl)
                if moved_tp1 or moved_sl:
                    outcome = "NO_ENTRY"
                    status_label = "NO ENTRÓ · NUNCA TOCÓ ENTRADA"
                    counted = False
                    break
                continue

        if s_dir == "BUY":
            if high_v >= s_tp1:
                outcome = "WIN"
                status_label = "GANADA · LLEGÓ A TP1"
                counted = True
                break
            if low_v <= s_sl:
                outcome = "LOSS"
                status_label = "PERDIDA · TOCÓ STOP"
                counted = True
                break
        else:
            if low_v <= s_tp1:
                outcome = "WIN"
                status_label = "GANADA · LLEGÓ A TP1"
                counted = True
                break
            if high_v >= s_sl:
                outcome = "LOSS"
                status_label = "PERDIDA · TOCÓ STOP"
                counted = True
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
            "counted": counted,
            "date": now_str,
        })
        streaks_store[list_key] = records[:150]


def summarize_streaks(streaks_store, list_key="records"):
    records = streaks_store.get(list_key, [])
    counted = [r for r in records if r.get("counted") and r.get("outcome") in ("WIN", "LOSS")]
    wins = sum(1 for r in counted if r.get("outcome") == "WIN")
    losses = sum(1 for r in counted if r.get("outcome") == "LOSS")
    skipped = sum(1 for r in records if r.get("outcome") == "NO_ENTRY")
    total = wins + losses
    win_rate = round((wins / total) * 100, 1) if total > 0 else 0.0

    current_streak = 0
    streak_type = "NONE"
    for r in counted:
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
    for r in reversed(counted):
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
        "skipped_no_entry": skipped,
        "total_counted": total,
        "win_rate": win_rate,
        "current_streak": current_streak,
        "streak_type": streak_type,
        "best_win_streak": best_win_streak,
        "records": records[:100],
    }


def main():
    now_utc = datetime.now(timezone.utc)
    now_ts = int(now_utc.timestamp())
    now_str = now_utc.strftime("%Y-%m-%d %H:%M UTC")
    active_store = load_json_dict(ACTIVE_SETUPS_FILE)
    streaks_store = ensure_weekly_streaks_reset(load_json_dict(STREAKS_FILE), now_utc)
    active_day_store = load_json_dict(ACTIVE_DAY_SETUPS_FILE)
    if not active_day_store and isinstance(streaks_store.get("active_day_map"), dict):
        active_day_store = dict(streaks_store["active_day_map"])
    alerts_store = load_json_dict(ALERTS_FILE)
    calendar = fetch_forexfactory_calendar()
    news = fetch_market_news()

    dxy_df = fetch_df("DX-Y.NYB", period="15d", interval="1d")
    us10y_df = fetch_df("^TNX", period="15d", interval="1d")
    dxy_val = round(float(dxy_df["Close"].iloc[-1]), 2) if dxy_df is not None and not dxy_df.empty else 104.20
    us10y_val = round(float(us10y_df["Close"].iloc[-1]), 2) if us10y_df is not None and not us10y_df.empty else 4.25

    dfs_1d, dfs_4h, dfs_1h, dfs_15m, dfs_1w = {}, {}, {}, {}, {}
    for item in ASSETS:
        sym, ticker = item["symbol"], item["yf"]
        dfs_1w[sym] = fetch_df(ticker, period="1y", interval="1wk")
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

    strength = compute_currency_strength(dfs_1d, dfs_4h)
    weekly_strength = compute_weekly_currency_strength(dfs_1w, dfs_1d, dxy_df, us10y_df)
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

        if b_lbl == "FUERTE" and q_lbl != "FUERTE":
            macro_dir = "SUBE"
        elif b_lbl == "DEBIL" and q_lbl != "DEBIL":
            macro_dir = "BAJA"
        elif q_lbl == "FUERTE" and b_lbl != "FUERTE":
            macro_dir = "BAJA"
        elif q_lbl == "DEBIL" and b_lbl != "DEBIL":
            macro_dir = "SUBE"
        else:
            macro_dir = "NEUTRAL"

        if macro_dir in ("SUBE", "BAJA"):
            chart_bias = macro_dir
        elif bias_d in ("SUBE", "BAJA"):
            chart_bias = bias_d
        elif bias_4h in ("SUBE", "BAJA"):
            chart_bias = bias_4h
        elif bias_w in ("SUBE", "BAJA"):
            chart_bias = bias_w
        else:
            chart_bias = bias_1h

        direction = "BUY" if chart_bias == "SUBE" else ("SELL" if chart_bias == "BAJA" else "BUY")
        strength_ok = is_allowed_by_strength(direction, b_lbl, q_lbl)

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

        opposes_d1 = (bias_d != "NEUTRAL" and bias_d != chart_bias)
        opposes_macro = (macro_dir != "NEUTRAL" and macro_dir != chart_bias)
        is_pullback_ltf = (bias_d != chart_bias) or (bias_4h != chart_bias)
        quality_ok = strength_ok and (not has_news) and (not opposes_d1) and (not opposes_macro) and (chart_bias in ("SUBE", "BAJA"))

        saved = active_store.get(sym)
        if saved and saved.get("has_valid_ob"):
            update_streaks_tracker(
                streaks_store, sym, saved, direction,
                saved.get("entry", price), saved.get("sl", price), saved.get("tp1", price),
                saved.get("signal_tag", ""), h1, price, now_str, now_ts,
                list_key="records", active_flag_key="has_valid_ob", candle_seconds=3600
            )

        closed_ids = {r.get("setup_id") for r in streaks_store.get("records", []) if r.get("setup_id")}
        use_saved = False
        if saved and saved.get("has_valid_ob"):
            s_id = saved.get("setup_id")
            s_dir = saved.get("direction", "")
            s_entry = saved.get("entry", 0)
            s_sl = saved.get("sl", 0)
            s_tp1 = saved.get("tp1", 0)
            s_touched = bool(saved.get("entry_touched", False))
            already_closed = bool(s_id and s_id in closed_ids)
            strength_contradicts_saved = not is_allowed_by_strength(s_dir, b_lbl, q_lbl)
            htf_opposes_saved = (
                (s_dir == "BUY" and bias_d == "BAJA")
                or (s_dir == "SELL" and bias_d == "SUBE")
            )
            in_play = (s_sl < price < s_tp1) if s_dir == "BUY" else (s_tp1 < price < s_sl)
            within_40_cap = True if s_touched else is_within_40_pips_cap(item["type"], price, s_entry, pip)

            if (
                not already_closed
                and not has_news
                and not strength_contradicts_saved
                and not htf_opposes_saved
                and in_play
                and within_40_cap
                and is_geometry_valid(s_dir, s_entry, s_sl, s_tp1)
                and has_min_stop_margin(item["type"], s_entry, s_sl, pip)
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
            created_at = saved.get("created_at", now_ts)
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
                entry_touched = False
                setup_id = f"{sym}_{direction}_{entry}_{created_at}"
                active_store[sym] = {
                    "setup_id": setup_id,
                    "has_valid_ob": True, "has_fvg": has_fvg, "is_pure_fvg": is_pure_fvg,
                    "zone_kind": zone_kind, "direction": direction, "entry": entry, "sl": sl,
                    "be_trigger": be_trigger, "tp1": tp1, "tp2": tp2, "ob_high": ob_high,
                    "ob_low": ob_low, "signal_tag": signal_tag, "created_at": created_at,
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
                signal_tag = "SIN ZONA SWING - ESPERAR"
                zone_kind = "NONE"
                has_valid_ob = False
                has_fvg = False
                is_pure_fvg = False
                created_at = now_ts
                entry_touched = False
                active_store.pop(sym, None)

        if tp1 < entry < sl:
            direction = "SELL"
        elif sl < entry < tp1:
            direction = "BUY"

        if has_valid_ob and (has_news or not is_allowed_by_strength(direction, b_lbl, q_lbl)):
            has_valid_ob = False
            signal_tag = "FILTRADO POR FUERZA / NOTICIA"
            zone_kind = "NONE"
            active_store.pop(sym, None)

        caution_reasons = []
        if has_valid_ob:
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
        near_entry = has_valid_ob and is_near_entry(item["type"], price, entry, pip)

        intraday_ok = strength_ok and (not has_news) and (not opposes_d1) and (not opposes_macro) and (chart_bias in ("SUBE", "BAJA"))
        is_swing_reentry = bool(has_valid_ob or is_pullback_ltf or (bias_d == chart_bias))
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

        closed_day_ids = {r.get("setup_id") for r in streaks_store.get("day_records", []) if r.get("setup_id")}
        use_saved_day = False
        if saved_day and saved_day.get("has_valid"):
            ds_id = saved_day.get("setup_id")
            ds_dir = saved_day.get("direction", "")
            ds_entry = saved_day.get("entry", 0)
            ds_sl = saved_day.get("sl", 0)
            ds_tp1 = saved_day.get("tp1", 0)
            ds_touched = bool(saved_day.get("entry_touched", False))
            ds_closed = bool(ds_id and ds_id in closed_day_ids)
            ds_strength_opp = not is_allowed_by_strength(ds_dir, b_lbl, q_lbl)
            ds_htf_opp = (
                (ds_dir == "BUY" and bias_d == "BAJA")
                or (ds_dir == "SELL" and bias_d == "SUBE")
            )
            ds_in_play = (ds_sl < price < ds_tp1) if ds_dir == "BUY" else (ds_tp1 < price < ds_sl)
            ds_within_cap = True if ds_touched else is_within_day_cap(item["type"], price, ds_entry, pip)

            if (
                not ds_closed
                and not has_news
                and not ds_strength_opp
                and not ds_htf_opp
                and ds_in_play
                and ds_within_cap
                and is_geometry_valid(ds_dir, ds_entry, ds_sl, ds_tp1)
                and has_min_stop_margin(item["type"], ds_entry, ds_sl, pip)
            ):
                use_saved_day = True

        if use_saved_day:
            intraday_setup = {
                "has_valid": True,
                "is_reentry": bool(saved_day.get("is_reentry", is_swing_reentry)),
                "zone_kind": saved_day.get("zone_kind", "OB"),
                "tf": saved_day.get("tf", "15M"),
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
            }
            active_day_store[sym] = saved_day
        else:
            day_zone = detect_intraday_scalp_zone(h1, m15, direction, price, pip, dec, item["type"], atr_15m, is_swing_reentry) if intraday_ok else {"valid": False}
            if day_zone["valid"] and has_min_stop_margin(item["type"], day_zone["entry"], day_zone["sl"], pip) and is_allowed_by_strength(direction, b_lbl, q_lbl):
                d_entry = day_zone["entry"]
                d_sl = day_zone["sl"]
                d_risk = abs(d_entry - d_sl)
                d_be = round(d_entry + d_risk if direction == "BUY" else d_entry - d_risk, dec)
                d_tp1 = round(d_entry + d_risk * 1.5 if direction == "BUY" else d_entry - d_risk * 1.5, dec)
                d_tp2 = round(d_entry + d_risk * 2.5 if direction == "BUY" else d_entry - d_risk * 2.5, dec)
                day_score = min(95, 72 + (14 if day_zone["kind"] == "OB_FVG" else (10 if day_zone["kind"] == "OB" else 7)) + (4 if is_swing_reentry else 0))
                d_setup_id = f"DAY_{sym}_{direction}_{d_entry}_{now_ts}"
                intraday_setup = {
                    "has_valid": True,
                    "is_reentry": is_swing_reentry,
                    "zone_kind": day_zone["kind"],
                    "tf": day_zone["tf"],
                    "win_prob": day_score,
                    "direction": direction,
                    "signal_tag": day_zone["signal_tag"],
                    "entry": d_entry,
                    "sl": d_sl,
                    "be": d_be,
                    "tp1": d_tp1,
                    "tp2": d_tp2,
                    "ob_high": day_zone["ob_high"],
                    "ob_low": day_zone["ob_low"],
                }
                active_day_store[sym] = {
                    "setup_id": d_setup_id,
                    "has_valid": True,
                    "is_reentry": is_swing_reentry,
                    "zone_kind": day_zone["kind"],
                    "tf": day_zone["tf"],
                    "win_prob": day_score,
                    "direction": direction,
                    "signal_tag": day_zone["signal_tag"],
                    "entry": d_entry,
                    "sl": d_sl,
                    "be": d_be,
                    "tp1": d_tp1,
                    "tp2": d_tp2,
                    "ob_high": day_zone["ob_high"],
                    "ob_low": day_zone["ob_low"],
                    "created_at": now_ts,
                    "entry_touched": False,
                }
            else:
                intraday_setup = {
                    "has_valid": False,
                    "is_reentry": is_swing_reentry,
                    "zone_kind": "NONE",
                    "tf": "15M",
                    "win_prob": 45,
                    "direction": direction,
                    "signal_tag": "SIN ZONA INTRADAY 15M/1H",
                    "entry": price,
                    "sl": sl,
                    "be": be_trigger,
                    "tp1": tp1,
                    "tp2": tp2,
                    "ob_high": round(price + pip * 4, dec),
                    "ob_low": round(price - pip * 4, dec),
                }
                active_day_store.pop(sym, None)

        if not has_valid_ob:
            entry_mode = "ESPERAR"
            verdict_title = "ESPERAR · FILTRO SWING"
        elif swing_active and use_saved:
            entry_mode = "REENTRADA_SWING_PRECAUCION"
            verdict_title = "EN CURSO · ACTIVA" if entry_touched else "SWING PRINCIPAL (1D+4H)"
        elif swing_active:
            entry_mode = "SWING_PRINCIPAL"
            verdict_title = "SWING PRINCIPAL (1D+4H)" if not caution_reasons else "SWING PRINCIPAL · CON PRECAUCIÓN"
        elif is_pullback_ltf:
            entry_mode = "REENTRADA_1S_4H"
            verdict_title = "REENTRADA 4H/1H · CON PRECAUCIÓN"
        else:
            entry_mode = "SWING_SECUNDARIO"
            verdict_title = "SWING" if not caution_reasons else "SWING · CON PRECAUCIÓN"

        is_safe_entry = has_valid_ob and len(caution_reasons) == 0

        score = 65 if has_valid_ob else 45
        if has_valid_ob:
            score += 20 if zone_kind == "OB_FVG" else (15 if zone_kind == "OB" else 11)
        if swing_active:
            score += 8
        if near_entry:
            score += 4
        if caution_reasons:
            score -= min(14, len(caution_reasons) * 3)
        win_prob = max(35, min(96, score))

        alignment = "ALIGNED" if (macro_dir == chart_bias and chart_bias != "NEUTRAL") else ("OPPOSED" if (macro_dir != "NEUTRAL" and chart_bias != "NEUTRAL" and macro_dir != chart_bias) else "NEUTRAL")

        zone_desc = "OB + FVG" if zone_kind == "OB_FVG" else ("FVG limpio" if zone_kind == "FVG" else ("OB estructural" if zone_kind == "OB" else "Sin zona"))
        reason_detail = (
            "Bloqueado por noticia roja o choque con fuerza de divisas." if (has_news or not strength_ok or opposes_d1 or opposes_macro) else
            "Sin retroceso fresco en zona EQ-50% valida."
        )
        macro_reason = (
            f"{economy_short} | Zona: {zone_desc} | 1S:{bias_w}, 1D:{bias_d}, 4H:{bias_4h}, 1H:{bias_1h} | EQ-50% (4H): {eq50}. "
            + (f"Estado: {verdict_title}." if has_valid_ob else f"ESPERAR: {reason_detail}")
        )

        swing_plan = (
            f"1) Entrada Swing a favor de tendencia en {entry} con SL estructural en {sl}. "
            f"2) Al tocar {be_trigger} (+1R), mover SL a Break Even. "
            f"3) Asegurar parciales en TP1 (1:2.0 en {tp1}) y buscar Swing TP (1:3.5 en {tp2})."
        )

        if has_valid_ob and near_entry and is_safe_entry:
            alert_key = f"NEAR_{sym}_{direction}_{entry}"
            if alert_key not in alerts_store:
                send_push(
                    f"LATICCE: {sym} ({'COMPRA' if direction == 'BUY' else 'VENTA'})",
                    f"{verdict_title} | {signal_tag} | Ent: {entry} | SL: {sl} | TP1: {tp1}"
                )
                alerts_store[alert_key] = now_ts

        sr_zones = detect_sr_zones(d1, h4, price, pip, dec, item["type"])
        sr_analysis = build_sr_directional_analysis(
            d1, h4, h1, sr_zones, price, pip, dec, chart_bias, bias_d, bias_4h, bias_1h, atr_val
        )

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
            "sr_zones": sr_zones,
            "sr_analysis": sr_analysis,
            "ob_high": ob_high,
            "ob_low": ob_low,
            "created_at": created_at,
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
            },
            "intraday_setup": intraday_setup,
            "swing_potential": {"active": swing_active, "plan": swing_plan},
            "news_warning": {"active": has_news, "currencies": f"{item['base']}/{item['quote']}", "events": ev_today},
            "candles": {
                "1w": df_to_candles(w1, dec, 45),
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
            1 if x["swing_potential"]["active"] else 0,
            1 if x["has_valid_ob"] else 0,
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
                "is_safe": top["is_safe_entry"],
                "is_swing": top["swing_potential"]["active"],
                "near_entry": top["near_entry"],
                "entry_mode": top["entry_mode"],
            }
        }

    lead_ev = calendar[0] if calendar else None
    news_brief = (
        {
            "status": lead_ev["status"],
            "title": lead_ev["title"],
            "currency": lead_ev["currency"],
            "time": lead_ev["time"],
            "countdown": lead_ev["countdown"],
            "summary_es": lead_ev["plain_es"],
            "post_reaction_es": lead_ev["post_reaction_es"],
            "action_es": lead_ev["action_es"],
        }
        if lead_ev
        else {
            "status": "NONE",
            "title": "Sin evento de alto impacto",
            "currency": "",
            "time": "",
            "countdown": "",
            "summary_es": "Sin datos macro rojos pendientes en el radar inmediato.",
            "post_reaction_es": "Opera con estructura técnica y fuerza relativa normal.",
            "action_es": "Mantén disciplina en OB/FVG y gestión de riesgo.",
        }
    )

    payload = {
        "last_updated": now_str,
        "brief": {
            "dxy": dxy_val,
            "us10y": us10y_val,
            "headline": f"Radar Swing & Ultrón Day v16.4 · DXY {dxy_val} · Bonos US10Y {us10y_val}%",
            "summary": "Fuerza de divisas estable, FVG en 15M/1H y rachas desde apertura NY (lunes hora Bolivia).",
        },
        "currency_strength": strength,
        "weekly_strength": weekly_strength,
        "streaks": streaks_summary,
        "day_streaks": day_streaks_summary,
        "calendar": calendar,
        "news_brief": news_brief,
        "news": news,
        "focus_pick": focus_pick,
        "assets": assets_out,
    }

    save_json_atomic("data.json", payload)
    print(f"Actualizado LATICCE v16.4 ({len(assets_out)} activos · Swing {streaks_summary['wins']}W/{streaks_summary['losses']}L · Day {day_streaks_summary['wins']}W/{day_streaks_summary['losses']}L)")


if __name__ == "__main__":
    main()
