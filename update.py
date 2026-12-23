import os
import json
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

BOT_TZ = timezone(timedelta(hours=-4))
ACTIVE_STATE_FILE = "active_signals_state.json"
SWING_STREAKS_FILE = "streaks.json"
DAY_STREAKS_FILE = "day_streaks.json"
ALERTS_SENT_FILE = "alerts_sent.json"
NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "").strip()

MAX_STALE_PIPS_FOREX = 55.0
MAX_STALE_PIPS_METAL = 220.0

ASSETS_CONFIG = [
    {"symbol": "XAUUSD", "yahoo": "GC=F", "decimals": 2, "pip": 0.1, "base": "XAU", "quote": "USD"},
    {"symbol": "EURUSD", "yahoo": "EURUSD=X", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "USD"},
    {"symbol": "GBPUSD", "yahoo": "GBPUSD=X", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "USD"},
    {"symbol": "USDJPY", "yahoo": "USDJPY=X", "decimals": 3, "pip": 0.01, "base": "USD", "quote": "JPY"},
    {"symbol": "USDCHF", "yahoo": "USDCHF=X", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CHF"},
    {"symbol": "USDCAD", "yahoo": "USDCAD=X", "decimals": 5, "pip": 0.0001, "base": "USD", "quote": "CAD"},
    {"symbol": "AUDUSD", "yahoo": "AUDUSD=X", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "USD"},
    {"symbol": "NZDUSD", "yahoo": "NZDUSD=X", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "USD"},
    {"symbol": "EURJPY", "yahoo": "EURJPY=X", "decimals": 3, "pip": 0.01, "base": "EUR", "quote": "JPY"},
    {"symbol": "GBPJPY", "yahoo": "GBPJPY=X", "decimals": 3, "pip": 0.01, "base": "GBP", "quote": "JPY"},
    {"symbol": "AUDJPY", "yahoo": "AUDJPY=X", "decimals": 3, "pip": 0.01, "base": "AUD", "quote": "JPY"},
    {"symbol": "NZDJPY", "yahoo": "NZDJPY=X", "decimals": 3, "pip": 0.01, "base": "NZD", "quote": "JPY"},
    {"symbol": "CADJPY", "yahoo": "CADJPY=X", "decimals": 3, "pip": 0.01, "base": "CAD", "quote": "JPY"},
    {"symbol": "CHFJPY", "yahoo": "CHFJPY=X", "decimals": 3, "pip": 0.01, "base": "CHF", "quote": "JPY"},
    {"symbol": "EURGBP", "yahoo": "EURGBP=X", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "GBP"},
    {"symbol": "EURAUD", "yahoo": "EURAUD=X", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "AUD"},
    {"symbol": "EURNZD", "yahoo": "EURNZD=X", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "NZD"},
    {"symbol": "EURCAD", "yahoo": "EURCAD=X", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "CAD"},
    {"symbol": "EURCHF", "yahoo": "EURCHF=X", "decimals": 5, "pip": 0.0001, "base": "EUR", "quote": "CHF"},
    {"symbol": "GBPAUD", "yahoo": "GBPAUD=X", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "AUD"},
    {"symbol": "GBPNZD", "yahoo": "GBPNZD=X", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "NZD"},
    {"symbol": "GBPCAD", "yahoo": "GBPCAD=X", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "CAD"},
    {"symbol": "GBPCHF", "yahoo": "GBPCHF=X", "decimals": 5, "pip": 0.0001, "base": "GBP", "quote": "CHF"},
    {"symbol": "AUDNZD", "yahoo": "AUDNZD=X", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "NZD"},
    {"symbol": "AUDCAD", "yahoo": "AUDCAD=X", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "CAD"},
    {"symbol": "AUDCHF", "yahoo": "AUDCHF=X", "decimals": 5, "pip": 0.0001, "base": "AUD", "quote": "CHF"},
    {"symbol": "NZDCAD", "yahoo": "NZDCAD=X", "decimals": 5, "pip": 0.0001, "base": "NZD", "quote": "CAD"},
    {"symbol": "CADCHF", "yahoo": "CADCHF=X", "decimals": 5, "pip": 0.0001, "base": "CAD", "quote": "CHF"}
]


def load_json_file(path, default_obj):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if data is not None:
                    return data
        except Exception:
            pass
    return default_obj


def save_json_file(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)


def send_ntfy(message):
    if not NTFY_TOPIC:
        return
    try:
        req = urllib.request.Request(
            f"https://ntfy.sh/{urllib.parse.quote(NTFY_TOPIC)}",
            data=message.encode("utf-8"),
            headers={"Title": "LATICCE ALERTA", "Priority": "high"},
            method="POST"
        )
        urllib.request.urlopen(req, timeout=8)
    except Exception:
        pass


def fmt_bot_ts(unix_ts):
    dt = datetime.fromtimestamp(int(unix_ts), tz=timezone.utc).astimezone(BOT_TZ)
    return dt.strftime("%d/%m %H:%M BOT")


def current_week_monday_07_bot_ts():
    now_bot = datetime.now(BOT_TZ)
    days_since_monday = now_bot.weekday()
    monday_dt = (now_bot - timedelta(days=days_since_monday)).replace(hour=7, minute=0, second=0, microsecond=0)
    if now_bot < monday_dt:
        monday_dt -= timedelta(days=7)
    return int(monday_dt.timestamp()), monday_dt.strftime("%Y-%m-%d 07:00 BOT")


def ensure_weekly_streaks_reset(st_obj):
    wk_ts, wk_label = current_week_monday_07_bot_ts()
    if not isinstance(st_obj, dict):
        st_obj = {}

    saved_wk = st_obj.get("week_start_ts")
    if saved_wk is not None and int(saved_wk) != wk_ts:
        return {
            "week_start_ts": wk_ts,
            "reset_at": wk_label,
            "wins": 0,
            "losses": 0,
            "win_rate": 0,
            "current_streak": 0,
            "streak_type": "NONE",
            "best_win_streak": 0,
            "skipped_no_entry": 0,
            "records": []
        }

    st_obj.setdefault("week_start_ts", wk_ts)
    st_obj.setdefault("reset_at", wk_label)
    st_obj.setdefault("wins", 0)
    st_obj.setdefault("losses", 0)
    st_obj.setdefault("win_rate", 0)
    st_obj.setdefault("current_streak", 0)
    st_obj.setdefault("streak_type", "NONE")
    st_obj.setdefault("best_win_streak", 0)
    st_obj["skipped_no_entry"] = 0
    st_obj.setdefault("records", [])
    return st_obj


def recalculate_streak_stats(st_obj):
    recs = st_obj.get("records", [])
    chrono = sorted(recs, key=lambda r: int(r.get("closed_at", 0)))
    wins = 0
    losses = 0
    cur_streak = 0
    cur_type = "NONE"
    best_win = 0

    for r in chrono:
        if r.get("outcome") == "WIN":
            wins += 1
            cur_streak = (cur_streak + 1) if cur_type == "WIN" else 1
            cur_type = "WIN"
            best_win = max(best_win, cur_streak)
        elif r.get("outcome") == "LOSS":
            losses += 1
            cur_streak = (cur_streak + 1) if cur_type == "LOSS" else 1
            cur_type = "LOSS"

    total = wins + losses
    st_obj["wins"] = wins
    st_obj["losses"] = losses
    st_obj["win_rate"] = round((wins / total) * 100) if total > 0 else 0
    st_obj["current_streak"] = cur_streak
    st_obj["streak_type"] = cur_type
    st_obj["best_win_streak"] = best_win
    st_obj["skipped_no_entry"] = 0
    st_obj["records"] = sorted(recs, key=lambda r: int(r.get("closed_at", 0)), reverse=True)
    return st_obj


def record_streak_outcome(st_obj, sig, outcome, closed_ts):
    st_obj = ensure_weekly_streaks_reset(st_obj)
    is_win = (outcome == "WIN")
    sig_id = f"{sig['symbol']}_{sig['direction']}_{sig['entry']}_{sig.get('created_at', 0)}"

    recs = st_obj.get("records", [])
    if any(r.get("sig_id") == sig_id for r in recs):
        return recalculate_streak_stats(st_obj)

    rec = {
        "sig_id": sig_id,
        "symbol": sig["symbol"],
        "signal_tag": sig["signal_tag"],
        "direction": sig["direction"],
        "entry": sig["entry"],
        "sl": sig["sl"],
        "tp1": sig["tp1"],
        "outcome": "WIN" if is_win else "LOSS",
        "status_label": "✅ TP1 GANADA" if is_win else "⛔ STOP LOSS",
        "closed_at": int(closed_ts),
        "date": fmt_bot_ts(closed_ts)
    }
    recs.insert(0, rec)
    st_obj["records"] = recs
    return recalculate_streak_stats(st_obj)


def fetch_forexfactory_calendar():
    events = []
    try:
        req = urllib.request.Request(
            "https://nfs.faireconomy.media/ff_calendar_thisweek.xml",
            headers={"User-Agent": "Mozilla/5.0"}
        )
        raw = urllib.request.urlopen(req, timeout=10).read()
        root = ET.fromstring(raw)
        now_bot = datetime.now(BOT_TZ)
        today_bot_str = now_bot.strftime("%m-%d-%Y")
        today_utc_str = datetime.now(timezone.utc).strftime("%m-%d-%Y")

        for ev in root.findall("event"):
            impact = (ev.findtext("impact") or "").strip()
            date_txt = (ev.findtext("date") or "").strip()
            if impact != "High":
                continue
            if date_txt not in (today_bot_str, today_utc_str):
                continue

            ccy = (ev.findtext("country") or "").strip().upper()
            title = (ev.findtext("title") or "").strip()
            tm_raw = (ev.findtext("time") or "").strip()
            forecast = (ev.findtext("forecast") or "").strip()
            previous = (ev.findtext("previous") or "").strip()

            time_bot_label = tm_raw
            try:
                if tm_raw and ("am" in tm_raw.lower() or "pm" in tm_raw.lower()):
                    dt_utc = datetime.strptime(f"{date_txt} {tm_raw}", "%m-%d-%Y %I:%M%p").replace(tzinfo=timezone.utc)
                    time_bot_label = dt_utc.astimezone(BOT_TZ).strftime("%H:%M BOT")
            except Exception:
                pass

            events.append({
                "currency": ccy,
                "title": title,
                "time": time_bot_label,
                "date": date_txt,
                "impact": "ALTO",
                "forecast": forecast,
                "previous": previous,
                "plain_es": f"⚠️ Noticia fuerte en {ccy}: {title} ({time_bot_label}). Operar con cuidado."
            })
    except Exception:
        pass
    return events


def fetch_yahoo_candles(ticker, interval="1h", range_str="1mo"):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?interval={interval}&range={range_str}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=14) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        res = raw["chart"]["result"][0]
        ts_list = res.get("timestamp") or []
        q = res["indicators"]["quote"][0]
        opens = q.get("open") or []
        highs = q.get("high") or []
        lows = q.get("low") or []
        closes = q.get("close") or []
        candles = []
        for i in range(len(ts_list)):
            if opens[i] is None or highs[i] is None or lows[i] is None or closes[i] is None:
                continue
            candles.append({
                "t": int(ts_list[i]),
                "o": float(opens[i]),
                "h": float(highs[i]),
                "l": float(lows[i]),
                "c": float(closes[i])
            })
        return candles
    except Exception:
        return []


def is_setup_stale_by_distance(sig, sym, pip, current_price):
    if not sig:
        return False
    entry = float(sig.get("entry") or 0.0)
    unit = float(pip or 0.0001)
    if entry <= 0 or current_price <= 0 or unit <= 0:
        return False
    dist_pips = abs(float(current_price) - entry) / unit
    max_pips = MAX_STALE_PIPS_METAL if sym == "XAUUSD" else MAX_STALE_PIPS_FOREX
    return dist_pips > max_pips


def evaluate_locked_signal_on_candles(sig, candles_15m, current_price, now_unix):
    direction = sig["direction"]
    sl = float(sig["sl"])
    tp1 = float(sig["tp1"])
    created_at = int(sig.get("created_at", 0))

    relevant = [c for c in candles_15m if int(c["t"]) >= (created_at - 900)]

    for c in relevant:
        c_ts = int(c["t"])
        hi = float(c["h"])
        lo = float(c["l"])

        if direction == "BUY":
            if lo <= sl:
                return "LOSS", sig, max(c_ts, created_at)
            if hi >= tp1:
                return "WIN", sig, max(c_ts, created_at)
        else:
            if hi >= sl:
                return "LOSS", sig, max(c_ts, created_at)
            if lo <= tp1:
                return "WIN", sig, max(c_ts, created_at)

    if direction == "BUY":
        if current_price <= sl:
            return "LOSS", sig, now_unix
        if current_price >= tp1:
            return "WIN", sig, now_unix
    else:
        if current_price >= sl:
            return "LOSS", sig, now_unix
        if current_price <= tp1:
            return "WIN", sig, now_unix

    return "ACTIVE", sig, None


def calc_atr(candles, period=14):
    if len(candles) < 2:
        return 0.0
    trs = []
    for i in range(1, len(candles)):
        h, l, pc = candles[i]["h"], candles[i]["l"], candles[i - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    sub = trs[-period:] if len(trs) >= period else trs
    return sum(sub) / max(len(sub), 1)


def apply_atr_sl_padding(direction, entry, structural_sl, atr, mult=0.5):
    if atr <= 0:
        return structural_sl
    pad = atr * mult
    if direction == "BUY":
        return min(structural_sl, entry - pad) if structural_sl > entry else structural_sl - pad
    return max(structural_sl, entry + pad) if structural_sl < entry else structural_sl + pad


def has_post_touch_reaction(candles, direction, entry, zone_high=None, zone_low=None, pip=0.0001):
    """
    Valida reacción tras llegar a la zona (OB / FVG / OB+FVG):
    - Exige que el rango reciente haya entrado o rozado la zona (con tolerancia de mechas),
      NO que haya tocado exactamente 'entry' ni que vuelva a él.
    - Exige cierre a favor en la última vela (fin del retroceso).
    """
    if not candles or len(candles) < 2:
        return False

    pad = float(pip or 0.0001) * 3.0
    z_hi = float(zone_high) if zone_high is not None else float(entry)
    z_lo = float(zone_low) if zone_low is not None else float(entry)
    if z_lo > z_hi:
        z_lo, z_hi = z_hi, z_lo

    window = candles[-3:] if len(candles) >= 3 else candles[-2:]
    last_c = candles[-1]

    if direction == "BUY":
        entered_zone = any(float(c["l"]) <= (z_hi + pad) and float(c["h"]) >= (z_lo - pad) for c in window)
        rejected = (float(last_c["c"]) > float(last_c["o"])) and (float(last_c["c"]) >= (z_lo - pad))
        return entered_zone and rejected

    entered_zone = any(float(c["h"]) >= (z_lo - pad) and float(c["l"]) <= (z_hi + pad) for c in window)
    rejected = (float(last_c["c"]) < float(last_c["o"])) and (float(last_c["c"]) <= (z_hi + pad))
    return entered_zone and rejected


def detect_trend_reversal_alert(locked_sig, base_strength, quote_strength, candles_ref, current_price, threshold=0.25):
    """
    Alerta de precaución (NO descongela ni cambia la señal a dirección opuesta).
    """
    if not locked_sig:
        return False, ""
    s_dir = locked_sig.get("direction")
    s_entry = float(locked_sig.get("entry", current_price))
    strength_diff = float(base_strength) - float(quote_strength)

    price_moving_against = False
    if candles_ref and len(candles_ref) >= 3:
        closes = [float(c["c"]) for c in candles_ref[-3:]]
        if s_dir == "SELL":
            price_moving_against = (closes[-1] > closes[0]) and (current_price > s_entry)
        elif s_dir == "BUY":
            price_moving_against = (closes[-1] < closes[0]) and (current_price < s_entry)

    if s_dir == "SELL" and strength_diff > threshold and price_moving_against:
        return True, "ALERTA CAMBIO DE TENDENCIA · Fuerza giró a COMPRA"
    if s_dir == "BUY" and strength_diff < -threshold and price_moving_against:
        return True, "ALERTA CAMBIO DE TENDENCIA · Fuerza giró a VENTA"

    return False, ""


def find_latest_fvg(candles, bias, dec, pip):
    """Detecta el FVG de 3 velas más reciente sin mitigar."""
    if len(candles) < 5:
        return None
    for i in range(len(candles) - 2, max(1, len(candles) - 18), -1):
        c1, c2, c3 = candles[i - 1], candles[i], candles[i + 1]
        if bias == "ALCISTA" and c1["h"] < c3["l"]:
            gap_low = round(c1["h"], dec)
            gap_high = round(c3["l"], dec)
            if (gap_high - gap_low) >= pip * 2:
                later = candles[i + 2:]
                if not any(x["l"] <= gap_low for x in later):
                    return {"low": gap_low, "high": gap_high, "mid": round((gap_high + gap_low) / 2.0, dec), "idx": i}
        if bias == "BAJISTA" and c1["l"] > c3["h"]:
            gap_low = round(c3["h"], dec)
            gap_high = round(c1["l"], dec)
            if (gap_high - gap_low) >= pip * 2:
                later = candles[i + 2:]
                if not any(x["h"] >= gap_high for x in later):
                    return {"low": gap_low, "high": gap_high, "mid": round((gap_high + gap_low) / 2.0, dec), "idx": i}
    return None


def detect_smc_zone(candles, bias, price, atr, dec, pip, is_day=False):
    """
    Cascada real:
    1) OB + FVG
    2) OB Estructural
    3) FVG aislado
    """
    if len(candles) < 12 or atr <= 0:
        return None
    recent = candles[-18:-1]
    fvg = find_latest_fvg(candles, bias, dec, pip)

    if bias == "ALCISTA":
        candidates = [c for c in recent if c["c"] < c["o"] and c["l"] < price]
        ob_zone = None
        if candidates:
            ob = candidates[-1]
            ob_high = round(max(ob["o"], ob["c"]), dec)
            ob_low = round(ob["l"], dec)
            ob_zone = {"high": ob_high, "low": ob_low, "mid": round((ob_high + ob_low) / 2.0, dec)}

        if ob_zone and fvg and abs(ob_zone["mid"] - fvg["mid"]) <= atr * 1.1:
            zone_type = "OB + FVG"
            z_high = max(ob_zone["high"], fvg["high"])
            z_low = min(ob_zone["low"], fvg["low"])
            entry = round((z_high + z_low) / 2.0, dec)
            zone_detail = f"OB {ob_zone['low']}-{ob_zone['high']} confluente con FVG {fvg['low']}-{fvg['high']}"
        elif ob_zone:
            zone_type = "OB"
            z_high, z_low = ob_zone["high"], ob_zone["low"]
            entry = ob_zone["mid"]
            zone_detail = f"OB estructural {z_low}-{z_high} sin FVG activo"
        elif fvg:
            zone_type = "FVG"
            z_high, z_low = fvg["high"], fvg["low"]
            entry = fvg["mid"]
            zone_detail = f"FVG aislado {z_low}-{z_high} de retroceso"
        else:
            return None

        raw_sl = z_low - max(atr * 0.45, pip * 8)
        if is_day:
            raw_sl = apply_atr_sl_padding("BUY", entry, raw_sl, atr, mult=0.5)
        sl = round(raw_sl, dec)
        risk = max(entry - sl, pip * 6)
        be = round(entry + risk, dec)
        tp1 = round(entry + risk * 2.0, dec)
        tp2 = round(entry + risk * 3.5, dec)
        dist_atr = abs(price - entry) / atr
        if dist_atr > 2.2 or price <= sl or price >= tp1:
            return None
        return {
            "has_valid": True,
            "direction": "BUY",
            "zone_type": zone_type,
            "zone_detail": zone_detail,
            "entry": entry,
            "sl": sl,
            "be": be,
            "tp1": tp1,
            "tp2": tp2,
            "ob_high": z_high,
            "ob_low": z_low,
            "near_entry": dist_atr <= 0.45,
            "run_away": dist_atr > 1.15
        }

    elif bias == "BAJISTA":
        candidates = [c for c in recent if c["c"] > c["o"] and c["h"] > price]
        ob_zone = None
        if candidates:
            ob = candidates[-1]
            ob_high = round(ob["h"], dec)
            ob_low = round(min(ob["o"], ob["c"]), dec)
            ob_zone = {"high": ob_high, "low": ob_low, "mid": round((ob_high + ob_low) / 2.0, dec)}

        if ob_zone and fvg and abs(ob_zone["mid"] - fvg["mid"]) <= atr * 1.1:
            zone_type = "OB + FVG"
            z_high = max(ob_zone["high"], fvg["high"])
            z_low = min(ob_zone["low"], fvg["low"])
            entry = round((z_high + z_low) / 2.0, dec)
            zone_detail = f"OB {ob_zone['low']}-{ob_zone['high']} confluente con FVG {fvg['low']}-{fvg['high']}"
        elif ob_zone:
            zone_type = "OB"
            z_high, z_low = ob_zone["high"], ob_zone["low"]
            entry = ob_zone["mid"]
            zone_detail = f"OB estructural {z_low}-{z_high} sin FVG activo"
        elif fvg:
            zone_type = "FVG"
            z_high, z_low = fvg["high"], fvg["low"]
            entry = fvg["mid"]
            zone_detail = f"FVG aislado {z_low}-{z_high} de retroceso"
        else:
            return None

        raw_sl = z_high + max(atr * 0.45, pip * 8)
        if is_day:
            raw_sl = apply_atr_sl_padding("SELL", entry, raw_sl, atr, mult=0.5)
        sl = round(raw_sl, dec)
        risk = max(sl - entry, pip * 6)
        be = round(entry - risk, dec)
        tp1 = round(entry - risk * 2.0, dec)
        tp2 = round(entry - risk * 3.5, dec)
        dist_atr = abs(entry - price) / atr
        if dist_atr > 2.2 or price >= sl or price <= tp1:
            return None
        return {
            "has_valid": True,
            "direction": "SELL",
            "zone_type": zone_type,
            "zone_detail": zone_detail,
            "entry": entry,
            "sl": sl,
            "be": be,
            "tp1": tp1,
            "tp2": tp2,
            "ob_high": z_high,
            "ob_low": z_low,
            "near_entry": dist_atr <= 0.45,
            "run_away": dist_atr > 1.15
        }
    return None


def get_bias(candles):
    if len(candles) < 10:
        return "NEUTRAL"
    c_now = candles[-1]["c"]
    c_prev = candles[-8]["c"]
    ema = sum(x["c"] for x in candles[-10:]) / 10.0
    if c_now > ema and c_now > c_prev:
        return "ALCISTA"
    if c_now < ema and c_now < c_prev:
        return "BAJISTA"
    return "NEUTRAL"


def detect_weekly_turns(candles_1w, price, dec, pip):
    if len(candles_1w) < 6:
        return []
    turns = []
    for i in range(len(candles_1w) - 2, max(1, len(candles_1w) - 12), -1):
        c1, c2 = candles_1w[i - 1], candles_1w[i]
        if c1["c"] > c1["o"] and c2["c"] < c2["o"]:
            outer_wick = round(max(c1["h"], c2["h"]), dec)
            inner_body = round(min(c1["c"], c2["o"]), dec)
            if outer_wick > inner_body and price < outer_wick:
                turns.append({
                    "direction": "SELL",
                    "side_label": "VENTA",
                    "box_label": "GIRO BAJISTA 1S",
                    "outer_wick": outer_wick,
                    "inner_body": inner_body,
                    "dist_pips": round(abs(outer_wick - price) / pip),
                    "date": fmt_bot_ts(c2["t"])
                })
                break
        if c1["c"] < c1["o"] and c2["c"] > c2["o"]:
            outer_wick = round(min(c1["l"], c2["l"]), dec)
            inner_body = round(max(c1["c"], c2["o"]), dec)
            if inner_body > outer_wick and price > outer_wick:
                turns.append({
                    "direction": "BUY",
                    "side_label": "COMPRA",
                    "box_label": "GIRO ALCISTA 1S",
                    "outer_wick": outer_wick,
                    "inner_body": inner_body,
                    "dist_pips": round(abs(price - outer_wick) / pip),
                    "date": fmt_bot_ts(c2["t"])
                })
                break
    return turns


def fetch_news_headlines():
    try:
        url = "https://feeds.finance.yahoo.com/rss/2.0/headline?s=EURUSD=X,GC=F,DX-Y.NYB&region=US&lang=en-US"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        out = []
        for item in root.findall(".//item")[:6]:
            title = item.findtext("title") or ""
            link = item.findtext("link") or "#"
            pub = item.findtext("pubDate") or ""
            out.append({"title": title, "link": link, "source": "Yahoo Finance", "time": pub[:22]})
        return out
    except Exception:
        return []


def main():
    now_unix = int(time.time())
    now_bot_str = datetime.now(BOT_TZ).strftime("%Y-%m-%d %H:%M BOT")

    active_state = load_json_file(ACTIVE_STATE_FILE, {"swing": {}, "day": {}, "cooldowns": {}})
    if not isinstance(active_state, dict):
        active_state = {"swing": {}, "day": {}, "cooldowns": {}}
    active_state.setdefault("swing", {})
    active_state.setdefault("day", {})
    active_state.setdefault("cooldowns", {})

    alerts_sent = load_json_file(ALERTS_SENT_FILE, {"sent": {}})
    if not isinstance(alerts_sent, dict):
        alerts_sent = {"sent": {}}
    alerts_sent.setdefault("sent", {})

    swing_streaks = ensure_weekly_streaks_reset(load_json_file(SWING_STREAKS_FILE, {}))
    day_streaks = ensure_weekly_streaks_reset(load_json_file(DAY_STREAKS_FILE, {}))

    calendar_events = fetch_forexfactory_calendar()

    c_dxy = fetch_yahoo_candles("DX-Y.NYB", "1d", "1mo")
    dxy_val = round(c_dxy[-1]["c"], 2) if c_dxy else 105.50
    dxy_chg = round(((c_dxy[-1]["c"] - c_dxy[-2]["c"]) / c_dxy[-2]["c"]) * 100, 2) if len(c_dxy) >= 2 else 0.0

    c_us10y = fetch_yahoo_candles("^TNX", "1d", "1mo")
    us10y_val = round(c_us10y[-1]["c"], 2) if c_us10y else 4.45

    raw_assets = []
    ccy_scores = {"USD": 0.0, "EUR": 0.0, "GBP": 0.0, "JPY": 0.0, "CHF": 0.0, "CAD": 0.0, "AUD": 0.0, "NZD": 0.0}

    for cfg in ASSETS_CONFIG:
        sym = cfg["symbol"]
        dec = cfg["decimals"]
        pip = cfg["pip"]
        c_1w = fetch_yahoo_candles(cfg["yahoo"], "1wk", "6mo")
        c_1d = fetch_yahoo_candles(cfg["yahoo"], "1d", "3mo")
        c_4h = fetch_yahoo_candles(cfg["yahoo"], "1h", "1mo")
        c_15m = fetch_yahoo_candles(cfg["yahoo"], "15m", "5d")

        if not c_1d:
            continue

        candles_4h = []
        for i in range(0, len(c_4h), 4):
            chunk = c_4h[i:i + 4]
            if chunk:
                candles_4h.append({
                    "t": chunk[0]["t"],
                    "o": chunk[0]["o"],
                    "h": max(x["h"] for x in chunk),
                    "l": min(x["l"] for x in chunk),
                    "c": chunk[-1]["c"]
                })

        price = round(c_15m[-1]["c"] if c_15m else c_1d[-1]["c"], dec)
        prev_day = c_1d[-2]["c"] if len(c_1d) >= 2 else price
        chg_day = round(((price - prev_day) / prev_day) * 100, 2) if prev_day else 0.0

        base_c, quote_c = cfg["base"], cfg["quote"]
        if base_c in ccy_scores:
            ccy_scores[base_c] += chg_day
        if quote_c in ccy_scores:
            ccy_scores[quote_c] -= chg_day

        bias_w = get_bias(c_1w)
        bias_d = get_bias(c_1d)
        bias_4h = get_bias(candles_4h)
        atr_d = calc_atr(c_1d, 14)
        atr_15m = calc_atr(c_15m, 14) if c_15m else atr_d * 0.25
        hi20 = max(x["h"] for x in c_1d[-20:])
        lo20 = min(x["l"] for x in c_1d[-20:])

        locked_swing = active_state["swing"].get(sym)
        if locked_swing:
            status_sw, locked_swing, hit_ts_sw = evaluate_locked_signal_on_candles(
                locked_swing, c_15m or c_4h, price, now_unix
            )
            if status_sw in ("WIN", "LOSS"):
                swing_streaks = record_streak_outcome(
                    swing_streaks, locked_swing, status_sw, hit_ts_sw or now_unix
                )
                if status_sw == "LOSS":
                    active_state["cooldowns"][f"SWING_{sym}_{locked_swing['direction']}"] = now_unix + 4 * 3600
                active_state["swing"].pop(sym, None)
                locked_swing = None
            elif is_setup_stale_by_distance(locked_swing, sym, pip, price):
                active_state["swing"].pop(sym, None)
                locked_swing = None
            else:
                active_state["swing"][sym] = locked_swing

        locked_day = active_state["day"].get(sym)
        if locked_day:
            status_dy, locked_day, hit_ts_dy = evaluate_locked_signal_on_candles(
                locked_day, c_15m or c_4h, price, now_unix
            )
            if status_dy in ("WIN", "LOSS"):
                day_streaks = record_streak_outcome(
                    day_streaks, locked_day, status_dy, hit_ts_dy or now_unix
                )
                if status_dy == "LOSS":
                    active_state["cooldowns"][f"DAY_{sym}_{locked_day['direction']}"] = now_unix + 3 * 3600
                active_state["day"].pop(sym, None)
                locked_day = None
            elif is_setup_stale_by_distance(locked_day, sym, pip, price):
                active_state["day"].pop(sym, None)
                locked_day = None
            else:
                active_state["day"][sym] = locked_day

        raw_assets.append({
            "cfg": cfg,
            "price": price,
            "chg_day": chg_day,
            "c_1w": c_1w,
            "c_1d": c_1d,
            "candles_4h": candles_4h,
            "c_1h": c_4h,
            "c_15m": c_15m,
            "bias_w": bias_w,
            "bias_d": bias_d,
            "bias_4h": bias_4h,
            "atr_d": atr_d,
            "atr_15m": atr_15m,
            "range20": hi20 - lo20,
            "locked_swing": locked_swing,
            "locked_day": locked_day
        })

    ccy_scores = {k: round(v, 2) for k, v in ccy_scores.items()}
    ccy_labels = {}
    for k, v in ccy_scores.items():
        if v >= 0.45:
            ccy_labels[k] = "FUERTE"
        elif v <= -0.45:
            ccy_labels[k] = "DEBIL"
        else:
            ccy_labels[k] = "NEUTRAL"

    assets_out = []
    for item in raw_assets:
        cfg = item["cfg"]
        sym = cfg["symbol"]
        dec = cfg["decimals"]
        pip = cfg["pip"]
        price = item["price"]
        base_c, quote_c = cfg["base"], cfg["quote"]
        b_lbl = ccy_labels.get(base_c, "NEUTRAL")
        q_lbl = ccy_labels.get(quote_c, "NEUTRAL")

        pair_ccys = {base_c, quote_c}
        if base_c == "XAU":
            pair_ccys.add("USD")
        pair_news = [ev for ev in calendar_events if ev.get("currency") in pair_ccys]
        has_high_news = len(pair_news) > 0
        news_banner = ""
        if has_high_news:
            ev0 = pair_news[0]
            extra_cnt = f" (+{len(pair_news)-1})" if len(pair_news) > 1 else ""
            news_banner = f"⚠️ NOTICIA FUERTE {ev0['currency']}: {ev0['title']} ({ev0['time']}){extra_cnt} · OPERAR CON CUIDADO"

        macro_bias = "NEUTRAL"
        if b_lbl == "FUERTE" and q_lbl in ("DEBIL", "NEUTRAL"):
            macro_bias = "ALCISTA"
        elif q_lbl == "FUERTE" and b_lbl in ("DEBIL", "NEUTRAL"):
            macro_bias = "BAJISTA"
        elif b_lbl == "DEBIL" and q_lbl == "NEUTRAL":
            macro_bias = "BAJISTA"
        elif q_lbl == "DEBIL" and b_lbl == "NEUTRAL":
            macro_bias = "ALCISTA"

        chart_bias = item["bias_d"] if item["bias_d"] != "NEUTRAL" else item["bias_4h"]
        if macro_bias != "NEUTRAL" and chart_bias == macro_bias:
            alignment = "ALIGNED"
            verdict_title = f"CONFLUENCIA {chart_bias}"
        elif macro_bias != "NEUTRAL" and chart_bias != "NEUTRAL" and macro_bias != chart_bias:
            alignment = "OPPOSED"
            verdict_title = "MACRO VS GRÁFICO CHOCAN"
        else:
            alignment = "NEUTRAL"
            verdict_title = f"SESGO {chart_bias}"

        # --- SETUP SWING ---
        l_sw = item["locked_swing"]
        sw_zone_type = "OB"
        sw_zone_detail = "Sin zona válida confirmada"
        sw_reaction_ok = False
        if l_sw:
            has_valid_ob = True
            near_entry = abs(price - float(l_sw["entry"])) <= (item["atr_d"] * 0.45)
            run_away = abs(price - float(l_sw["entry"])) > (item["atr_d"] * 1.15)
            created_at = int(l_sw["created_at"])
            created_bo = l_sw.get("created_bo") or fmt_bot_ts(created_at)
            sw_zone_type = l_sw.get("zone_type", "OB")
            sw_zone_detail = l_sw.get("zone_detail", f"Zona {l_sw['ob_low']}-{l_sw['ob_high']}")
            sw_reaction_ok = True
            sw_tag = f"🔒 ACTIVA · {l_sw['signal_tag']}"
            if has_high_news:
                sw_tag = f"{sw_tag} · ⚠️ NOTICIA HOY"
            setup = {
                "direction": l_sw["direction"],
                "signal_tag": sw_tag,
                "zone_type": sw_zone_type,
                "zone_detail": sw_zone_detail,
                "reaction_confirmed": True,
                "entry": l_sw["entry"],
                "sl": l_sw["sl"],
                "be": l_sw["be"],
                "tp1": l_sw["tp1"],
                "tp2": l_sw["tp2"],
                "ob_high": l_sw["ob_high"],
                "ob_low": l_sw["ob_low"],
                "created_at": created_at,
                "created_bo": created_bo,
                "has_news": has_high_news,
                "news_alert": news_banner
            }
            ob_high, ob_low = l_sw["ob_high"], l_sw["ob_low"]
        else:
            z_sw = detect_smc_zone(item["candles_4h"], chart_bias, price, item["atr_d"], dec, pip, is_day=False) if alignment != "OPPOSED" else None
            cd_key_sw = f"SWING_{sym}_{z_sw['direction']}" if z_sw else ""
            in_cd_sw = bool(cd_key_sw and int(active_state["cooldowns"].get(cd_key_sw, 0)) > now_unix)
            sw_reaction_ok = bool(z_sw and has_post_touch_reaction(item["candles_4h"], z_sw["direction"], z_sw["entry"], z_sw["ob_high"], z_sw["ob_low"], pip))
            if z_sw and z_sw["has_valid"] and not in_cd_sw and sw_reaction_ok:
                has_valid_ob = True
                near_entry = z_sw["near_entry"]
                run_away = z_sw["run_away"]
                created_at = now_unix
                created_bo = fmt_bot_ts(created_at)
                sw_zone_type = z_sw["zone_type"]
                sw_zone_detail = z_sw["zone_detail"]
                base_tag = f"{'COMPRA' if z_sw['direction']=='BUY' else 'VENTA'} {sw_zone_type} (4H)"
                disp_tag = f"{base_tag} · ⚠️ NOTICIA HOY" if has_high_news else base_tag
                setup = {
                    "direction": z_sw["direction"],
                    "signal_tag": disp_tag,
                    "zone_type": sw_zone_type,
                    "zone_detail": sw_zone_detail,
                    "reaction_confirmed": True,
                    "entry": z_sw["entry"],
                    "sl": z_sw["sl"],
                    "be": z_sw["be"],
                    "tp1": z_sw["tp1"],
                    "tp2": z_sw["tp2"],
                    "ob_high": z_sw["ob_high"],
                    "ob_low": z_sw["ob_low"],
                    "created_at": created_at,
                    "created_bo": created_bo,
                    "has_news": has_high_news,
                    "news_alert": news_banner
                }
                ob_high, ob_low = z_sw["ob_high"], z_sw["ob_low"]
                active_state["swing"][sym] = {
                    "symbol": sym,
                    "direction": z_sw["direction"],
                    "signal_tag": base_tag,
                    "zone_type": sw_zone_type,
                    "zone_detail": sw_zone_detail,
                    "entry": z_sw["entry"],
                    "sl": z_sw["sl"],
                    "be": z_sw["be"],
                    "tp1": z_sw["tp1"],
                    "tp2": z_sw["tp2"],
                    "ob_high": z_sw["ob_high"],
                    "ob_low": z_sw["ob_low"],
                    "created_at": created_at,
                    "created_bo": created_bo
                }
            else:
                has_valid_ob = False
                near_entry = False
                run_away = False
                created_at = now_unix
                created_bo = fmt_bot_ts(created_at)
                ob_high = round(price + item["atr_d"] * 0.25, dec)
                ob_low = round(price - item["atr_d"] * 0.25, dec)
                sw_zone_detail = (
                    f"{z_sw['zone_detail']} (sin toque + reacción de cierre a favor aún)"
                    if z_sw else "Sin OB, FVG ni confluencia OB+FVG limpia en 4H"
                )
                wait_tag = "ESPERANDO REACCIÓN EN ZONA · ⚠️ NOTICIA HOY" if has_high_news else "ESPERANDO REACCIÓN EN ZONA"
                setup = {
                    "direction": "BUY" if chart_bias == "ALCISTA" else "SELL",
                    "signal_tag": wait_tag,
                    "zone_type": z_sw["zone_type"] if z_sw else "NONE",
                    "zone_detail": sw_zone_detail,
                    "reaction_confirmed": False,
                    "entry": price,
                    "sl": round(price - item["atr_d"], dec) if chart_bias == "ALCISTA" else round(price + item["atr_d"], dec),
                    "be": round(price + item["atr_d"], dec) if chart_bias == "ALCISTA" else round(price - item["atr_d"], dec),
                    "tp1": round(price + item["atr_d"] * 2, dec) if chart_bias == "ALCISTA" else round(price - item["atr_d"] * 2, dec),
                    "tp2": round(price + item["atr_d"] * 3, dec) if chart_bias == "ALCISTA" else round(price - item["atr_d"] * 3, dec),
                    "ob_high": ob_high,
                    "ob_low": ob_low,
                    "created_at": created_at,
                    "created_bo": created_bo,
                    "has_news": has_high_news,
                    "news_alert": news_banner
                }

        # --- SETUP ULTRÓN DAY ---
        l_dy = item["locked_day"]
        if l_dy:
            dy_disp_tag = f"🔒 ACTIVA · {l_dy['signal_tag']}"
            if has_high_news:
                dy_disp_tag = f"{dy_disp_tag} · ⚠️ NOTICIA HOY"
            intraday_setup = {
                "has_valid": True,
                "tf": l_dy.get("tf", "15M"),
                "direction": l_dy["direction"],
                "signal_tag": dy_disp_tag,
                "zone_type": l_dy.get("zone_type", "OB"),
                "zone_detail": l_dy.get("zone_detail", f"Zona {l_dy['ob_low']}-{l_dy['ob_high']}"),
                "reaction_confirmed": True,
                "entry": l_dy["entry"],
                "sl": l_dy["sl"],
                "be": l_dy["be"],
                "tp1": l_dy["tp1"],
                "tp2": l_dy["tp2"],
                "ob_high": l_dy["ob_high"],
                "ob_low": l_dy["ob_low"],
                "created_at": int(l_dy["created_at"]),
                "created_bo": l_dy.get("created_bo") or fmt_bot_ts(l_dy["created_at"]),
                "win_prob": l_dy.get("win_prob", 88),
                "is_reentry": True,
                "has_news": has_high_news,
                "news_alert": news_banner
            }
        else:
            z_dy = detect_smc_zone(item["c_15m"], chart_bias, price, item["atr_15m"], dec, pip, is_day=True) if alignment != "OPPOSED" else None
            cd_key_dy = f"DAY_{sym}_{z_dy['direction']}" if z_dy else ""
            in_cd_dy = bool(cd_key_dy and int(active_state["cooldowns"].get(cd_key_dy, 0)) > now_unix)
            dy_reaction_ok = bool(z_dy and has_post_touch_reaction(item["c_15m"], z_dy["direction"], z_dy["entry"], z_dy["ob_high"], z_dy["ob_low"], pip))
            if z_dy and z_dy["has_valid"] and not in_cd_dy and dy_reaction_ok:
                dy_zone_type = z_dy["zone_type"]
                dy_zone_detail = z_dy["zone_detail"]
                dy_tag = f"REENTRADA CAMINO A TP1 {'COMPRA' if z_dy['direction']=='BUY' else 'VENTA'} {dy_zone_type} (15M)"
                dy_disp_tag = f"{dy_tag} · ⚠️ NOTICIA HOY" if has_high_news else dy_tag
                dy_wp = 93 if alignment == "ALIGNED" else 84
                dy_bo = fmt_bot_ts(now_unix)
                intraday_setup = {
                    "has_valid": True,
                    "tf": "15M",
                    "direction": z_dy["direction"],
                    "signal_tag": dy_disp_tag,
                    "zone_type": dy_zone_type,
                    "zone_detail": dy_zone_detail,
                    "reaction_confirmed": True,
                    "entry": z_dy["entry"],
                    "sl": z_dy["sl"],
                    "be": z_dy["be"],
                    "tp1": z_dy["tp1"],
                    "tp2": z_dy["tp2"],
                    "ob_high": z_dy["ob_high"],
                    "ob_low": z_dy["ob_low"],
                    "created_at": now_unix,
                    "created_bo": dy_bo,
                    "win_prob": dy_wp,
                    "is_reentry": True,
                    "has_news": has_high_news,
                    "news_alert": news_banner
                }
                active_state["day"][sym] = {
                    "symbol": sym,
                    "tf": "15M",
                    "direction": z_dy["direction"],
                    "signal_tag": dy_tag,
                    "zone_type": dy_zone_type,
                    "zone_detail": dy_zone_detail,
                    "entry": z_dy["entry"],
                    "sl": z_dy["sl"],
                    "be": z_dy["be"],
                    "tp1": z_dy["tp1"],
                    "tp2": z_dy["tp2"],
                    "ob_high": z_dy["ob_high"],
                    "ob_low": z_dy["ob_low"],
                    "created_at": now_unix,
                    "created_bo": dy_bo,
                    "win_prob": dy_wp
                }
            else:
                dy_wait_detail = (
                    f"{z_dy['zone_detail']} (sin toque + reacción de cierre a favor en 15M aún)"
                    if z_dy else "Sin OB, FVG ni confluencia OB+FVG limpia en 15M"
                )
                intraday_setup = {
                    "has_valid": False,
                    "zone_type": z_dy["zone_type"] if z_dy else "NONE",
                    "zone_detail": dy_wait_detail,
                    "reaction_confirmed": False,
                    "signal_tag": "SIN ZONA INTRADAY · ⚠️ NOTICIA HOY" if has_high_news else "SIN ZONA INTRADAY",
                    "has_news": has_high_news,
                    "news_alert": news_banner
                }

        active_ref = l_sw or l_dy
        rev_alert, rev_msg = detect_trend_reversal_alert(
            active_ref,
            ccy_scores.get(base_c, 0.0),
            ccy_scores.get(quote_c, 0.0),
            item["candles_4h"] if l_sw else item["c_15m"],
            price,
            threshold=0.25
        )
        if rev_alert and active_ref:
            alert_key = f"rev_{sym}_{active_ref.get('direction')}_{active_ref.get('created_at', 0)}"
            if alert_key not in alerts_sent["sent"]:
                send_ntfy(f"{sym} | {rev_msg} — Evalúa cerrar o proteger en BE.")
                alerts_sent["sent"][alert_key] = now_unix

        win_prob = (91 if alignment == "ALIGNED" else 80) if has_valid_ob else 55
        weekly_turns = detect_weekly_turns(item["c_1w"], price, dec, pip)
        caution_reasons = []
        if has_high_news:
            caution_reasons.append(news_banner)
        if alignment == "OPPOSED":
            caution_reasons.append("Macro y gráfico en direcciones opuestas")

        rx_txt = "Reacción confirmada (retroceso frenado)" if sw_reaction_ok else "Sin reacción confirmada aún"
        macro_reason_txt = (
            f"Fuerza relativa {base_c} ({ccy_scores.get(base_c, 0):+.2f}) frente a {quote_c} ({ccy_scores.get(quote_c, 0):+.2f}). "
            f"Zona 4H: {sw_zone_detail}. {rx_txt}."
        )

        assets_out.append({
            "symbol": sym,
            "price": price,
            "chg_day": item["chg_day"],
            "decimals": dec,
            "pip": pip,
            "economy_short": f"{base_c} ({b_lbl}) vs {quote_c} ({q_lbl})",
            "macro_bias": macro_bias,
            "chart_bias": chart_bias,
            "win_prob": win_prob,
            "has_valid_ob": has_valid_ob,
            "near_entry": near_entry,
            "run_away": run_away,
            "reversal_alert": rev_alert,
            "reversal_msg": rev_msg,
            "ob_high": ob_high,
            "ob_low": ob_low,
            "created_at": created_at,
            "created_bo": created_bo,
            "has_high_news": has_high_news,
            "news_alert": news_banner,
            "high_impact_news": pair_news,
            "caution_reasons": caution_reasons,
            "macro_reason": macro_reason_txt,
            "confluence": {
                "alignment": alignment,
                "verdict_title": verdict_title
            },
            "swing_potential": {
                "active": alignment == "ALIGNED" and has_valid_ob
            },
            "institutional_footprint": {
                "chart_footprint": f"{sw_zone_type} · {sw_zone_detail} ({rx_txt})",
                "fund_flow": f"Flujo neto favorece {base_c if chart_bias == 'ALCISTA' else quote_c}",
                "equilibrium_zone": "Zona Descuento" if chart_bias == "ALCISTA" else "Zona Prima",
                "liquidity_regime": "EQUILIBRIO SELECTIVO DE LIQUIDEZ",
                "risk_regime": "RISK-OFF" if ccy_scores["JPY"] > 0 or ccy_scores["USD"] > 0 else "RISK-ON"
            },
            "tf_bias": {
                "weekly": item["bias_w"],
                "daily": item["bias_d"],
                "h4": item["bias_4h"]
            },
            "volatility": {
                "atr_units": round(item["atr_d"] / pip),
                "range20_units": round(item["range20"] / pip)
            },
            "setup": setup,
            "intraday_setup": intraday_setup,
            "weekly_setup": weekly_turns[0] if weekly_turns else None,
            "weekly_turns": weekly_turns,
            "candles": {
                "1w": item["c_1w"][-45:],
                "1d": item["c_1d"][-55:],
                "4h": item["candles_4h"][-60:],
                "1h": item["c_1h"][-65:],
                "15m": item["c_15m"][-70:]
            }
        })

    valid_sorted = sorted([a for a in assets_out if a["has_valid_ob"]], key=lambda x: x["win_prob"], reverse=True)
    primary_pick = None
    if valid_sorted:
        top = valid_sorted[0]
        primary_pick = {
            "symbol": top["symbol"],
            "dir_label": "COMPRA" if top["setup"]["direction"] == "BUY" else "VENTA",
            "probability": top["win_prob"],
            "signal_tag": top["setup"]["signal_tag"],
            "entry": top["setup"]["entry"],
            "sl": top["setup"]["sl"],
            "tp1": top["setup"]["tp1"],
            "created_at": top["created_at"],
            "created_bo": top["created_bo"],
            "has_high_news": top["has_high_news"],
            "news_alert": top["news_alert"]
        }

    strongest = max(ccy_scores.items(), key=lambda x: x[1])
    weakest = min(ccy_scores.items(), key=lambda x: x[1])
    risk_reg = "RISK-OFF (AVERSIÓN / REFUGIO)" if (ccy_scores["USD"] > 0 or ccy_scores["JPY"] > 0) else "RISK-ON (APETITO POR RIESGO)"

    out_data = {
        "updated_ts": now_unix,
        "last_updated": now_bot_str,
        "last_updated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "brief": {
            "dxy": dxy_val,
            "us10y": us10y_val,
            "headline": f"DXY {dxy_val} ({dxy_chg:+.2f}%) · US10Y {us10y_val}% · Noticias fuertes hoy: {len(calendar_events)}",
            "summary": f"Líder actual: {strongest[0]} ({strongest[1]:+.2f}) · Más débil: {weakest[0]} ({weakest[1]:+.2f}). Señales activas auditadas hasta TP1 o Stop."
        },
        "institutional_flow": {
            "liquidity_regime": "EQUILIBRIO SELECTIVO DE LIQUIDEZ",
            "liquidity_detail": "Sin drenaje agresivo de bonos: los fondos rotan de forma selectiva por diferencial de tasas.",
            "risk_regime": risk_reg,
            "risk_detail": f"Rotación hacia {strongest[0]} mientras se distribuye {weakest[0]}.",
            "net_positioning": f"Acumulación neta en {strongest[0]} ({strongest[1]:+.2f}) · Distribución neta en {weakest[0]} ({weakest[1]:+.2f}).",
            "smt_alerts": []
        },
        "currency_strength": {
            "scores": ccy_scores,
            "labels": ccy_labels
        },
        "focus_pick": {
            "primary": primary_pick
        },
        "streaks": swing_streaks,
        "day_streaks": day_streaks,
        "calendar": calendar_events,
        "news": fetch_news_headlines(),
        "assets": assets_out
    }

    save_json_file(ACTIVE_STATE_FILE, active_state)
    save_json_file(SWING_STREAKS_FILE, swing_streaks)
    save_json_file(DAY_STREAKS_FILE, day_streaks)
    save_json_file(ALERTS_SENT_FILE, alerts_sent)
    save_json_file("data.json", out_data)
    print(f"OK LATICCE actualizado: {now_bot_str} | Swing: {swing_streaks['wins']}W/{swing_streaks['losses']}L | Day: {day_streaks['wins']}W/{day_streaks['losses']}L")


if __name__ == "__main__":
    main()
