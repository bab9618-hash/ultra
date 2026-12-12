import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta

# ==============================================================================
# LATICCE v16.24 — MOTOR DE FLUJO EQUILIBRADO + HORA BOLIVIA (UTC-4) + TIMESTAMP ENTRADAS
# ==============================================================================

BOLIVIA_TZ = timezone(timedelta(hours=-4))

PAIRS = [
    {"symbol": "XAUUSD", "yahoo": "GC=F", "spot_yahoo": "XAUUSD=X", "type": "metal", "base": "XAU", "quote": "USD", "decimals": 2, "pip": 0.10},
    {"symbol": "XAGUSD", "yahoo": "SI=F", "spot_yahoo": "XAGUSD=X", "type": "metal", "base": "XAG", "quote": "USD", "decimals": 3, "pip": 0.01},
    {"symbol": "US30",   "yahoo": "^DJI", "type": "index", "base": "US30", "quote": "USD", "decimals": 1, "pip": 1.0},
    {"symbol": "USTEC",  "yahoo": "^IXIC","type": "index", "base": "USTEC", "quote": "USD", "decimals": 1, "pip": 1.0},
    {"symbol": "US500",  "yahoo": "^GSPC","type": "index", "base": "US500", "quote": "USD", "decimals": 1, "pip": 1.0},

    # Mayores
    {"symbol": "EURUSD", "yahoo": "EURUSD=X", "type": "forex", "base": "EUR", "quote": "USD", "decimals": 5, "pip": 0.0001},
    {"symbol": "GBPUSD", "yahoo": "GBPUSD=X", "type": "forex", "base": "GBP", "quote": "USD", "decimals": 5, "pip": 0.0001},
    {"symbol": "USDJPY", "yahoo": "USDJPY=X", "type": "forex", "base": "USD", "quote": "JPY", "decimals": 3, "pip": 0.01},
    {"symbol": "USDCHF", "yahoo": "USDCHF=X", "type": "forex", "base": "USD", "quote": "CHF", "decimals": 5, "pip": 0.0001},
    {"symbol": "USDCAD", "yahoo": "USDCAD=X", "type": "forex", "base": "USD", "quote": "CAD", "decimals": 5, "pip": 0.0001},
    {"symbol": "AUDUSD", "yahoo": "AUDUSD=X", "type": "forex", "base": "AUD", "quote": "USD", "decimals": 5, "pip": 0.0001},
    {"symbol": "NZDUSD", "yahoo": "NZDUSD=X", "type": "forex", "base": "NZD", "quote": "USD", "decimals": 5, "pip": 0.0001},

    # Cruces EUR
    {"symbol": "EURJPY", "yahoo": "EURJPY=X", "type": "forex", "base": "EUR", "quote": "JPY", "decimals": 3, "pip": 0.01},
    {"symbol": "EURGBP", "yahoo": "EURGBP=X", "type": "forex", "base": "EUR", "quote": "GBP", "decimals": 5, "pip": 0.0001},
    {"symbol": "EURAUD", "yahoo": "EURAUD=X", "type": "forex", "base": "EUR", "quote": "AUD", "decimals": 5, "pip": 0.0001},
    {"symbol": "EURCAD", "yahoo": "EURCAD=X", "type": "forex", "base": "EUR", "quote": "CAD", "decimals": 5, "pip": 0.0001},
    {"symbol": "EURCHF", "yahoo": "EURCHF=X", "type": "forex", "base": "EUR", "quote": "CHF", "decimals": 5, "pip": 0.0001},
    {"symbol": "EURNZD", "yahoo": "EURNZD=X", "type": "forex", "base": "EUR", "quote": "NZD", "decimals": 5, "pip": 0.0001},

    # Cruces GBP
    {"symbol": "GBPJPY", "yahoo": "GBPJPY=X", "type": "forex", "base": "GBP", "quote": "JPY", "decimals": 3, "pip": 0.01},
    {"symbol": "GBPAUD", "yahoo": "GBPAUD=X", "type": "forex", "base": "GBP", "quote": "AUD", "decimals": 5, "pip": 0.0001},
    {"symbol": "GBPCAD", "yahoo": "GBPCAD=X", "type": "forex", "base": "GBP", "quote": "CAD", "decimals": 5, "pip": 0.0001},
    {"symbol": "GBPCHF", "yahoo": "GBPCHF=X", "type": "forex", "base": "GBP", "quote": "CHF", "decimals": 5, "pip": 0.0001},
    {"symbol": "GBPNZD", "yahoo": "GBPNZD=X", "type": "forex", "base": "GBP", "quote": "NZD", "decimals": 5, "pip": 0.0001},

    # Cruces AUD / NZD / CAD / CHF / JPY
    {"symbol": "AUDJPY", "yahoo": "AUDJPY=X", "type": "forex", "base": "AUD", "quote": "JPY", "decimals": 3, "pip": 0.01},
    {"symbol": "AUDCAD", "yahoo": "AUDCAD=X", "type": "forex", "base": "AUD", "quote": "CAD", "decimals": 5, "pip": 0.0001},
    {"symbol": "AUDNZD", "yahoo": "AUDNZD=X", "type": "forex", "base": "AUD", "quote": "NZD", "decimals": 5, "pip": 0.0001},
    {"symbol": "NZDJPY", "yahoo": "NZDJPY=X", "type": "forex", "base": "NZD", "quote": "JPY", "decimals": 3, "pip": 0.01},
    {"symbol": "CADJPY", "yahoo": "CADJPY=X", "type": "forex", "base": "CAD", "quote": "JPY", "decimals": 3, "pip": 0.01},
]

NTFY_TOPIC = os.environ.get("NTFY_TOPIC", "laticce_radar_bab9618").strip()
ALERTS_FILE = "alerts_sent.json"
ACTIVE_SETUPS_FILE = "active_setups.json"
STREAKS_HISTORY_FILE = "streaks_history.json"


def now_bo():
    return datetime.now(BOLIVIA_TZ)


def format_bo_stamp(dt=None):
    d = dt or now_bo()
    return d.strftime("%d/%m %H:%M BOT")


def format_age_from_ts(created_ts, now_ts):
    if not created_ts or created_ts <= 0:
        return "Recién emitida"
    diff_sec = max(0, int(now_ts - created_ts))
    mins = diff_sec // 60
    if mins < 1:
        return "hace <1m"
    if mins < 60:
        return f"hace {mins}m"
    hrs = mins // 60
    rem_m = mins % 60
    if hrs < 24:
        return f"hace {hrs}h {rem_m:02d}m"
    days = hrs // 24
    rem_h = hrs % 24
    return f"hace {days}d {rem_h}h"


def get_bolivia_killzone(dt=None):
    d = dt or now_bo()
    total_min = d.hour * 60 + d.minute
    # Horarios en Bolivia (UTC-4):
    # Londres Killzone: 03:00 - 06:00 BOT
    # Nueva York Killzone: 08:00 - 12:00 BOT (incluye solapamiento Londres/NY)
    # Asia: 20:00 - 00:00 BOT
    if 180 <= total_min < 360:
        return {"active": True, "code": "LONDON", "name": "KILLZONE LONDRES", "window": "03:00–06:00 BOT", "color": "emerald"}
    if 480 <= total_min < 720:
        return {"active": True, "code": "NY", "name": "KILLZONE NUEVA YORK", "window": "08:00–12:00 BOT", "color": "amber"}
    if 1200 <= total_min < 1440:
        return {"active": True, "code": "ASIA", "name": "SESIÓN ASIA", "window": "20:00–00:00 BOT", "color": "cyan"}
    return {"active": False, "code": "OFF", "name": "FUERA DE KILLZONE", "window": "Próx: 03:00 / 08:00 BOT", "color": "slate"}


def fetch_yahoo_candles(ticker, interval="1h", range_str="1mo"):
    encoded = urllib.parse.quote(ticker)
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{encoded}?interval={interval}&range={range_str}"
    req = urllib.request.Request(url, headers={
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })
    try:
        with urllib.request.urlopen(req, timeout=14) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        result = raw.get("chart", {}).get("result", [])
        if not result:
            return []
        res0 = result[0]
        timestamps = res0.get("timestamp", [])
        quote = res0.get("indicators", {}).get("quote", [{}])[0]
        opens = quote.get("open", [])
        highs = quote.get("high", [])
        lows = quote.get("low", [])
        closes = quote.get("close", [])
        candles = []
        for i in range(len(timestamps)):
            o, h, l, c = opens[i], highs[i], lows[i], closes[i]
            if o is None or h is None or l is None or c is None:
                continue
            candles.append({
                "t": int(timestamps[i]),
                "o": float(o),
                "h": float(h),
                "l": float(l),
                "c": float(c)
            })
        return candles
    except Exception as e:
        print(f"[WARN] Error Yahoo {ticker} ({interval}): {e}")
        return []


def compute_ema(values, period):
    if not values:
        return []
    k = 2.0 / (period + 1)
    ema = [values[0]]
    for v in values[1:]:
        ema.append(v * k + ema[-1] * (1 - k))
    return ema


def compute_atr(candles, period=14):
    if len(candles) < 2:
        return 0.0
    trs = []
    for i in range(1, len(candles)):
        h = candles[i]["h"]
        l = candles[i]["l"]
        pc = candles[i - 1]["c"]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    if not trs:
        return 0.0
    slice_trs = trs[-period:]
    return sum(slice_trs) / len(slice_trs)


def get_tf_bias(candles, fast=20, slow=50):
    if len(candles) < slow + 3:
        if len(candles) >= 5:
            return "BULL" if candles[-1]["c"] >= candles[-5]["c"] else "BEAR"
        return "NEUTRAL"
    closes = [c["c"] for c in candles]
    e_fast = compute_ema(closes, fast)[-1]
    e_slow = compute_ema(closes, slow)[-1]
    last_c = closes[-1]
    if last_c > e_fast and e_fast > e_slow:
        return "BULL"
    if last_c < e_fast and e_fast < e_slow:
        return "BEAR"
    if last_c > e_slow and closes[-1] > closes[-4]:
        return "BULL"
    if last_c < e_slow and closes[-1] < closes[-4]:
        return "BEAR"
    return "NEUTRAL"


def compute_currency_strength(pair_candles_1d, pair_candles_4h):
    """
    Fuerza Relativa Institucional Equilibrada:
    - Combina impulso diario (1D) y estructura intradía (4H) sin que un solo cierre
      voltee la tendencia macro, pero permitiendo detectar pares fuertes vs débiles reales.
    """
    scores = {ccy: [] for ccy in ["USD", "EUR", "GBP", "JPY", "AUD", "NZD", "CAD", "CHF"]}
    for p in PAIRS:
        if p["type"] != "forex":
            continue
        sym = p["symbol"]
        c1d = pair_candles_1d.get(sym, [])
        c4h = pair_candles_4h.get(sym, [])
        if len(c1d) < 6:
            continue

        pct_1d = ((c1d[-1]["c"] - c1d[-2]["c"]) / max(c1d[-2]["c"], 1e-9)) * 100.0
        pct_3d = ((c1d[-1]["c"] - c1d[-4]["c"]) / max(c1d[-4]["c"], 1e-9)) * 100.0
        pct_5d = ((c1d[-1]["c"] - c1d[-6]["c"]) / max(c1d[-6]["c"], 1e-9)) * 100.0

        pct_4h = 0.0
        if len(c4h) >= 7:
            pct_4h = ((c4h[-1]["c"] - c4h[-7]["c"]) / max(c4h[-7]["c"], 1e-9)) * 100.0

        move_score = (pct_1d * 0.40) + (pct_3d * 0.25) + (pct_5d * 0.15) + (pct_4h * 0.20)

        base = p["base"]
        quote = p["quote"]
        if base in scores:
            scores[base].append(move_score)
        if quote in scores:
            scores[quote].append(-move_score)

    avg_scores = {}
    labels = {}
    for ccy, vals in scores.items():
        val = round(sum(vals) / len(vals), 3) if vals else 0.0
        avg_scores[ccy] = val
        if val >= 0.22:
            labels[ccy] = "FUERTE"
        elif val <= -0.22:
            labels[ccy] = "DÉBIL"
        else:
            labels[ccy] = "NEUTRAL"
    return avg_scores, labels


def get_macro_fundamentals(currency_scores, xau_bias, us500_bias):
    usd_s = currency_scores.get("USD", 0.0)
    jpy_s = currency_scores.get("JPY", 0.0)
    chf_s = currency_scores.get("CHF", 0.0)
    aud_s = currency_scores.get("AUD", 0.0)

    if usd_s >= 0.22:
        dxy_state = "ALCISTA"
        dxy_reason = "Flujo comprador hacia USD; bonos presionan pares contra dólar."
    elif usd_s <= -0.22:
        dxy_state = "BAJISTA"
        dxy_reason = "Debilidad estructural en USD; apetito por divisas mayores y metales."
    else:
        dxy_state = "NEUTRAL"
        dxy_reason = "DXY en rango de equilibrio; el flujo rota por cruces específicos."

    if us500_bias == "BULL" and aud_s >= 0.0 and jpy_s <= 0.10:
        sentiment = "RISK-ON"
        sent_desc = "Apetito por riesgo activo (bolsas al alza y salida de refugios JPY/CHF)."
    elif us500_bias == "BEAR" or (jpy_s >= 0.25 and chf_s >= 0.20):
        sentiment = "RISK-OFF"
        sent_desc = "Aversión al riesgo (flujo defensivo hacia JPY, CHF y cobertura)."
    else:
        sentiment = "MIXTO"
        sent_desc = "Rotación selectiva institucional por fuerza relativa de cada banco central."

    return {
        "dxy_state": dxy_state,
        "dxy_reason": dxy_reason,
        "sentiment": sentiment,
        "sentiment_desc": sent_desc,
        "gold_bias": xau_bias,
        "indices_bias": us500_bias
    }


def get_pair_macro_alignment(pair, direction, currency_scores, currency_labels, macro):
    if pair["type"] == "forex":
        b = pair["base"]
        q = pair["quote"]
        sb = currency_scores.get(b, 0.0)
        sq = currency_scores.get(q, 0.0)
        lb = currency_labels.get(b, "NEUTRAL")
        lq = currency_labels.get(q, "NEUTRAL")
        diff = sb - sq
        if direction == "BUY":
            if diff >= 0.12 or (lb == "FUERTE" and lq != "FUERTE"):
                return True, f"Flujo institucional a favor: {b} ({lb}) supera a {q} ({lq})."
            if diff <= -0.25:
                return False, f"Precaución macro: {q} ({lq}) muestra más presión que {b} ({lb})."
            return True, f"Cruce equilibrado ({b} {lb} / {q} {lq}) respaldado por estructura."
        else:
            if diff <= -0.12 or (lq == "FUERTE" and lb != "FUERTE"):
                return True, f"Flujo institucional bajista: {q} ({lq}) domina sobre {b} ({lb})."
            if diff >= 0.25:
                return False, f"Precaución macro: {b} ({lb}) aún conserva fortaleza frente a {q} ({lq})."
            return True, f"Cruce equilibrado ({b} {lb} / {q} {lq}) respaldado por estructura."

    if pair["type"] == "metal":
        usd_l = currency_labels.get("USD", "NEUTRAL")
        if direction == "BUY":
            if usd_l != "FUERTE":
                return True, f"USD ({usd_l}) no frena al metal; demanda institucional vigente."
            return False, "USD FUERTE presiona al metal; exigir confirmación estricta."
        else:
            if usd_l != "DÉBIL":
                return True, f"USD ({usd_l}) favorece corrección bajista en el metal."
            return False, "USD DÉBIL sostiene al metal; vigilar riesgo en ventas."

    if direction == "BUY":
        return True, f"Sentimiento {macro['sentiment']} acompaña continuidad alcista en índices."
    return True, f"Sentimiento {macro['sentiment']} acompaña retroceso estructural en índices."


def detect_weekly_1s_pivots(candles_1w, price, pip, decimals, asset_type):
    if len(candles_1w) < 30:
        return []
    pivots = []
    scan_candles = candles_1w[:-2]
    for i in range(2, len(scan_candles) - 2):
        c = scan_candles[i]
        dt_str = datetime.fromtimestamp(c["t"], tz=BOLIVIA_TZ).strftime("%Y-%m-%d")

        if (c["h"] > scan_candles[i - 1]["h"] and c["h"] > scan_candles[i - 2]["h"] and
                c["h"] > scan_candles[i + 1]["h"] and c["h"] > scan_candles[i + 2]["h"]):
            body_top = max(c["o"], c["c"])
            wick_top = c["h"]
            broken = False
            for j in range(i + 1, len(candles_1w) - 1):
                if candles_1w[j]["c"] > wick_top:
                    broken = True
                    break
            if not broken and price < body_top:
                dist_units = abs(body_top - price) / max(pip, 1e-9)
                pivots.append({
                    "direction": "SELL",
                    "date": dt_str,
                    "entry": round(body_top, decimals),
                    "extreme": round(wick_top, decimals),
                    "dist_units": round(dist_units, 1)
                })

        if (c["l"] < scan_candles[i - 1]["l"] and c["l"] < scan_candles[i - 2]["l"] and
                c["l"] < scan_candles[i + 1]["l"] and c["l"] < scan_candles[i + 2]["l"]):
            body_bot = min(c["o"], c["c"])
            wick_bot = c["l"]
            broken = False
            for j in range(i + 1, len(candles_1w) - 1):
                if candles_1w[j]["c"] < wick_bot:
                    broken = True
                    break
            if not broken and price > body_bot:
                dist_units = abs(price - body_bot) / max(pip, 1e-9)
                pivots.append({
                    "direction": "BUY",
                    "date": dt_str,
                    "entry": round(body_bot, decimals),
                    "extreme": round(wick_bot, decimals),
                    "dist_units": round(dist_units, 1)
                })

    pivots.sort(key=lambda x: x["dist_units"])
    return pivots[:4]


def calculate_trade_levels(direction, entry, raw_extreme, pip, decimals, asset_type, atr_val, is_day=False):
    if asset_type == "forex":
        min_sl = pip * (12 if is_day else 20)
        max_sl = pip * (45 if is_day else 95)
        pad = pip * (3 if is_day else 5)
    elif asset_type == "metal":
        min_sl = pip * (25 if is_day else 45)
        max_sl = pip * (120 if is_day else 240)
        pad = pip * (6 if is_day else 12)
    else:
        min_sl = max(atr_val * (0.45 if is_day else 0.75), pip * 15)
        max_sl = max(atr_val * (1.8 if is_day else 3.0), pip * 120)
        pad = max(atr_val * 0.12, pip * 4)

    if direction == "BUY":
        sl = min(raw_extreme - pad, entry - min_sl)
        if (entry - sl) > max_sl:
            sl = entry - max_sl
        risk = max(entry - sl, min_sl)
        be = entry + risk * 1.0
        tp1 = entry + risk * (1.8 if is_day else 2.2)
        tp2 = entry + risk * (2.8 if is_day else 3.5)
    else:
        sl = max(raw_extreme + pad, entry + min_sl)
        if (sl - entry) > max_sl:
            sl = entry + max_sl
        risk = max(sl - entry, min_sl)
        be = entry - risk * 1.0
        tp1 = entry - risk * (1.8 if is_day else 2.2)
        tp2 = entry - risk * (2.8 if is_day else 3.5)

    return {
        "entry": round(entry, decimals),
        "sl": round(sl, decimals),
        "be": round(be, decimals),
        "tp1": round(tp1, decimals),
        "tp2": round(tp2, decimals),
        "risk_pips": round(risk / max(pip, 1e-9), 1),
        "tp1_pips": round((abs(tp1 - entry)) / max(pip, 1e-9), 1),
        "tp2_pips": round((abs(tp2 - entry)) / max(pip, 1e-9), 1),
    }


def detect_institutional_zone(candles, direction, price, eq50, pip, decimals, asset_type, is_day=False):
    if len(candles) < 12:
        return None

    atr_val = compute_atr(candles, 14)
    recent = candles[-36:-1] if len(candles) > 37 else candles[:-1]
    n = len(recent)
    if n < 5:
        return None

    if asset_type == "forex":
        max_dist = pip * (32.0 if is_day else 55.0)
    elif asset_type == "metal":
        max_dist = pip * (130.0 if is_day else 240.0)
    else:
        max_dist = price * (0.008 if is_day else 0.016)

    candidates = []

    for i in range(n - 3, 1, -1):
        c0 = recent[i]
        c1 = recent[i + 1]
        c2 = recent[i + 2]

        if direction == "BUY":
            is_bear_ob = c0["c"] < c0["o"]
            impulsive = (c1["c"] > c1["o"]) and ((c1["c"] - c0["l"]) > atr_val * 0.9)
            has_fvg = c2["l"] > c0["h"]

            if is_bear_ob and impulsive:
                ob_top = max(c0["o"], c0["c"])
                ob_bot = c0["l"]
                entry = round((ob_top + ob_bot) * 0.5, decimals) if has_fvg else round(ob_top, decimals)

                if not is_day and entry > eq50 * 1.002:
                    continue

                invalidated = False
                for k in range(i + 2, n):
                    if recent[k]["c"] < ob_bot:
                        invalidated = True
                        break
                if invalidated:
                    continue

                dist = abs(price - entry)
                if dist <= max_dist and price >= ob_bot:
                    lvls = calculate_trade_levels("BUY", entry, ob_bot, pip, decimals, asset_type, atr_val, is_day)
                    if price < lvls["tp1"]:
                        z_kind = "OB + FVG" if has_fvg else "OB"
                        prio = 1 if has_fvg else 2
                        candidates.append({
                            "priority": prio,
                            "zone_kind": z_kind,
                            "zone_top": round(ob_top, decimals),
                            "zone_bot": round(ob_bot, decimals),
                            "dist": dist,
                            "dist_pips": round(dist / max(pip, 1e-9), 1),
                            **lvls
                        })

            elif has_fvg and (c1["c"] > c1["o"]) and ((c2["l"] - c0["h"]) >= atr_val * 0.25):
                fvg_top = c2["l"]
                fvg_bot = c0["h"]
                entry = round((fvg_top + fvg_bot) * 0.5, decimals)
                if not is_day and entry > eq50 * 1.002:
                    continue
                invalidated = False
                for k in range(i + 2, n):
                    if recent[k]["c"] < fvg_bot:
                        invalidated = True
                        break
                if invalidated:
                    continue
                dist = abs(price - entry)
                if dist <= max_dist and price >= fvg_bot:
                    lvls = calculate_trade_levels("BUY", entry, fvg_bot, pip, decimals, asset_type, atr_val, is_day)
                    if price < lvls["tp1"]:
                        candidates.append({
                            "priority": 3,
                            "zone_kind": "FVG",
                            "zone_top": round(fvg_top, decimals),
                            "zone_bot": round(fvg_bot, decimals),
                            "dist": dist,
                            "dist_pips": round(dist / max(pip, 1e-9), 1),
                            **lvls
                        })

        else:
            is_bull_ob = c0["c"] > c0["o"]
            impulsive = (c1["c"] < c1["o"]) and ((c0["h"] - c1["c"]) > atr_val * 0.9)
            has_fvg = c2["h"] < c0["l"]

            if is_bull_ob and impulsive:
                ob_bot = min(c0["o"], c0["c"])
                ob_top = c0["h"]
                entry = round((ob_bot + ob_top) * 0.5, decimals) if has_fvg else round(ob_bot, decimals)

                if not is_day and entry < eq50 * 0.998:
                    continue

                invalidated = False
                for k in range(i + 2, n):
                    if recent[k]["c"] > ob_top:
                        invalidated = True
                        break
                if invalidated:
                    continue

                dist = abs(entry - price)
                if dist <= max_dist and price <= ob_top:
                    lvls = calculate_trade_levels("SELL", entry, ob_top, pip, decimals, asset_type, atr_val, is_day)
                    if price > lvls["tp1"]:
                        z_kind = "OB + FVG" if has_fvg else "OB"
                        prio = 1 if has_fvg else 2
                        candidates.append({
                            "priority": prio,
                            "zone_kind": z_kind,
                            "zone_top": round(ob_top, decimals),
                            "zone_bot": round(ob_bot, decimals),
                            "dist": dist,
                            "dist_pips": round(dist / max(pip, 1e-9), 1),
                            **lvls
                        })

            elif has_fvg and (c1["c"] < c1["o"]) and ((c0["l"] - c2["h"]) >= atr_val * 0.25):
                fvg_top = c0["l"]
                fvg_bot = c2["h"]
                entry = round((fvg_top + fvg_bot) * 0.5, decimals)
                if not is_day and entry < eq50 * 0.998:
                    continue
                invalidated = False
                for k in range(i + 2, n):
                    if recent[k]["c"] > fvg_top:
                        invalidated = True
                        break
                if invalidated:
                    continue
                dist = abs(entry - price)
                if dist <= max_dist and price <= fvg_top:
                    lvls = calculate_trade_levels("SELL", entry, fvg_top, pip, decimals, asset_type, atr_val, is_day)
                    if price > lvls["tp1"]:
                        candidates.append({
                            "priority": 3,
                            "zone_kind": "FVG",
                            "zone_top": round(fvg_top, decimals),
                            "zone_bot": round(fvg_bot, decimals),
                            "dist": dist,
                            "dist_pips": round(dist / max(pip, 1e-9), 1),
                            **lvls
                        })

    if not candidates:
        return None

    candidates.sort(key=lambda x: (x["priority"], x["dist"]))
    return candidates[0]


def load_json_safe(path, default_val):
    if not os.path.exists(path):
        return default_val
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default_val


def save_json_safe(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_monday_ny_week_id(now_dt):
    bo_dt = now_dt.astimezone(BOLIVIA_TZ)
    days_since_mon = bo_dt.weekday()
    monday_open = bo_dt.replace(hour=7, minute=0, second=0, microsecond=0) - timedelta(days=days_since_mon)
    if bo_dt < monday_open:
        monday_open -= timedelta(days=7)
    return monday_open.strftime("%Y-W%W-%m%d")


def send_ntfy_alert(title, message, priority="default"):
    if not NTFY_TOPIC:
        return
    try:
        url = f"https://ntfy.sh/{urllib.parse.quote(NTFY_TOPIC)}"
        req = urllib.request.Request(
            url,
            data=message.encode("utf-8"),
            headers={
                "Title": title.encode("latin-1", "ignore").decode("latin-1"),
                "Priority": priority,
                "Tags": "chart_with_upwards_trend,zap"
            },
            method="POST"
        )
        urllib.request.urlopen(req, timeout=8)
    except Exception as e:
        print(f"[WARN] Error enviando ntfy: {e}")


def main():
    now_dt = now_bo()
    now_ts = int(now_dt.timestamp())
    week_id = get_monday_ny_week_id(now_dt)
    killzone_info = get_bolivia_killzone(now_dt)

    active_setups = load_json_safe(ACTIVE_SETUPS_FILE, {})
    alerts_sent = load_json_safe(ALERTS_FILE, {})
    streaks_data = load_json_safe(STREAKS_HISTORY_FILE, {
        "week_id": week_id,
        "swing": {"wins": 0, "losses": 0, "history": []},
        "day": {"wins": 0, "losses": 0, "history": []}
    })

    if streaks_data.get("week_id") != week_id:
        streaks_data = {
            "week_id": week_id,
            "swing": {"wins": 0, "losses": 0, "history": []},
            "day": {"wins": 0, "losses": 0, "history": []}
        }

    candles_1d_map = {}
    candles_4h_map = {}
    candles_1h_map = {}
    candles_15m_map = {}
    candles_1w_map = {}

    for p in PAIRS:
        sym = p["symbol"]
        c1d = fetch_yahoo_candles(p["yahoo"], "1d", "6mo")
        if not c1d and p.get("spot_yahoo"):
            c1d = fetch_yahoo_candles(p["spot_yahoo"], "1d", "6mo")
        c1h = fetch_yahoo_candles(p["yahoo"], "1h", "1mo")
        if not c1h and p.get("spot_yahoo"):
            c1h = fetch_yahoo_candles(p["spot_yahoo"], "1h", "1mo")
        c15m = fetch_yahoo_candles(p["yahoo"], "15m", "5d")
        if not c15m and p.get("spot_yahoo"):
            c15m = fetch_yahoo_candles(p["spot_yahoo"], "15m", "5d")
        c1w = fetch_yahoo_candles(p["yahoo"], "1wk", "5y")
        if not c1w and p.get("spot_yahoo"):
            c1w = fetch_yahoo_candles(p["spot_yahoo"], "1wk", "5y")

        c4h = []
        if c1h:
            for idx in range(0, len(c1h), 4):
                chunk = c1h[idx:idx + 4]
                if chunk:
                    c4h.append({
                        "t": chunk[0]["t"],
                        "o": chunk[0]["o"],
                        "h": max(x["h"] for x in chunk),
                        "l": min(x["l"] for x in chunk),
                        "c": chunk[-1]["c"]
                    })

        candles_1d_map[sym] = c1d
        candles_4h_map[sym] = c4h
        candles_1h_map[sym] = c1h
        candles_15m_map[sym] = c15m
        candles_1w_map[sym] = c1w
        time.sleep(0.12)

    currency_scores, currency_labels = compute_currency_strength(candles_1d_map, candles_4h_map)
    xau_bias = get_tf_bias(candles_1d_map.get("XAUUSD", []))
    us500_bias = get_tf_bias(candles_1d_map.get("US500", []))
    macro = get_macro_fundamentals(currency_scores, xau_bias, us500_bias)

    assets_output = []
    valid_swing_candidates = []

    for p in PAIRS:
        sym = p["symbol"]
        pip = p["pip"]
        dec = p["decimals"]
        atype = p["type"]

        c1d = candles_1d_map.get(sym, [])
        c4h = candles_4h_map.get(sym, [])
        c1h = candles_1h_map.get(sym, [])
        c15m = candles_15m_map.get(sym, [])
        c1w = candles_1w_map.get(sym, [])

        if not c1h and not c1d:
            continue

        ref_candles = c15m if c15m else (c1h if c1h else c1d)
        price = round(ref_candles[-1]["c"], dec)
        prev_close = c1d[-2]["c"] if len(c1d) >= 2 else ref_candles[0]["o"]
        chg_day = round(((price - prev_close) / max(prev_close, 1e-9)) * 100.0, 2)

        b_1w = get_tf_bias(c1w, 10, 30)
        b_1d = get_tf_bias(c1d, 20, 50)
        b_4h = get_tf_bias(c4h, 20, 50)
        b_1h = get_tf_bias(c1h, 20, 50)

        range_src = c4h[-30:] if len(c4h) >= 10 else (c1d[-20:] if c1d else ref_candles)
        swing_high = max(x["h"] for x in range_src)
        swing_low = min(x["l"] for x in range_src)
        eq50 = round((swing_high + swing_low) * 0.5, dec)

        if b_1d == "BULL":
            chart_bias = "BULL"
            direction = "BUY"
        elif b_1d == "BEAR":
            chart_bias = "BEAR"
            direction = "SELL"
        else:
            if b_4h == "BULL":
                chart_bias = "BULL"
                direction = "BUY"
            elif b_4h == "BEAR":
                chart_bias = "BEAR"
                direction = "SELL"
            else:
                chart_bias = "NEUTRAL"
                direction = "BUY" if price <= eq50 else "SELL"

        saved_key = f"{sym}_SWING"
        saved = active_setups.get(saved_key)
        cooldown_until = saved.get("cooldown_until", 0) if saved and saved.get("status") == "COOLDOWN" else 0

        if saved and saved.get("status") in ("ACTIVE", "TOUCHED"):
            s_dir = saved["direction"]
            s_entry = saved["entry"]
            s_sl = saved["sl"]
            s_tp1 = saved["tp1"]

            recent_hi = max(x["h"] for x in ref_candles[-4:])
            recent_lo = min(x["l"] for x in ref_candles[-4:])

            if not saved.get("touched"):
                if (s_dir == "BUY" and recent_lo <= s_entry) or (s_dir == "SELL" and recent_hi >= s_entry):
                    saved["touched"] = True
                    saved["touched_at"] = now_ts
                    saved["touched_at_bo"] = format_bo_stamp(now_dt)
                    saved["status"] = "TOUCHED"

            flipped_1d = (s_dir == "BUY" and b_1d == "BEAR") or (s_dir == "SELL" and b_1d == "BULL")
            hit_sl = (s_dir == "BUY" and recent_lo <= s_sl) or (s_dir == "SELL" and recent_hi >= s_sl)
            hit_tp1 = (s_dir == "BUY" and recent_hi >= s_tp1) or (s_dir == "SELL" and recent_lo <= s_tp1)

            if hit_sl and saved.get("touched"):
                streaks_data["swing"]["losses"] += 1
                streaks_data["swing"]["history"].insert(0, {
                    "symbol": sym, "direction": s_dir, "result": "LOSS",
                    "entry": s_entry, "exit": s_sl, "pips": -saved.get("risk_pips", 0),
                    "time": format_bo_stamp(now_dt)
                })
                active_setups[saved_key] = {"status": "COOLDOWN", "cooldown_until": now_ts + 4 * 3600}
                saved = None
            elif hit_tp1 and saved.get("touched"):
                streaks_data["swing"]["wins"] += 1
                streaks_data["swing"]["history"].insert(0, {
                    "symbol": sym, "direction": s_dir, "result": "WIN",
                    "entry": s_entry, "exit": s_tp1, "pips": saved.get("tp1_pips", 0),
                    "time": format_bo_stamp(now_dt)
                })
                active_setups[saved_key] = {"status": "COOLDOWN", "cooldown_until": now_ts + 4 * 3600}
                saved = None
            elif flipped_1d or (not saved.get("touched") and ((s_dir == "BUY" and price > s_tp1) or (s_dir == "SELL" and price < s_tp1))):
                active_setups.pop(saved_key, None)
                saved = None
            else:
                saved["dist_pips"] = round(abs(price - s_entry) / max(pip, 1e-9), 1)
                active_setups[saved_key] = saved

        swing_zone = None
        if saved and saved.get("status") in ("ACTIVE", "TOUCHED"):
            swing_zone = saved
            direction = saved["direction"]
            if not swing_zone.get("created_at"):
                swing_zone["created_at"] = now_ts
                swing_zone["created_at_bo"] = format_bo_stamp(now_dt)
        elif now_ts >= cooldown_until:
            detected = detect_institutional_zone(c4h if len(c4h) >= 15 else c1h, direction, price, eq50, pip, dec, atype, is_day=False)
            if detected:
                swing_zone = {
                    "status": "ACTIVE",
                    "direction": direction,
                    "touched": False,
                    "created_at": now_ts,
                    "created_at_bo": format_bo_stamp(now_dt),
                    **detected
                }
                active_setups[saved_key] = swing_zone
                alert_id = f"SWING_{sym}_{direction}_{detected['entry']}"
                if alert_id not in alerts_sent:
                    send_ntfy_alert(
                        f"LATICCE SWING: {sym} {direction}",
                        f"Zona {detected['zone_kind']} | Entrada: {detected['entry']} | SL: {detected['sl']} | TP1: {detected['tp1']} | Emitida: {swing_zone['created_at_bo']}"
                    )
                    alerts_sent[alert_id] = now_ts

        # Escáner Intraday / Ultrón Day (1H / 15M) con timestamp persistente
        day_dir = direction if direction in ("BUY", "SELL") else ("BUY" if b_1h == "BULL" else "SELL")
        day_key = f"{sym}_DAY"
        saved_day = active_setups.get(day_key)
        day_zone = None

        if saved_day and saved_day.get("status") in ("ACTIVE", "TOUCHED"):
            d_dir = saved_day["direction"]
            d_entry = saved_day["entry"]
            d_sl = saved_day["sl"]
            d_tp1 = saved_day["tp1"]
            recent_hi = max(x["h"] for x in ref_candles[-3:])
            recent_lo = min(x["l"] for x in ref_candles[-3:])
            if not saved_day.get("touched"):
                if (d_dir == "BUY" and recent_lo <= d_entry) or (d_dir == "SELL" and recent_hi >= d_entry):
                    saved_day["touched"] = True
                    saved_day["touched_at"] = now_ts
                    saved_day["touched_at_bo"] = format_bo_stamp(now_dt)
                    saved_day["status"] = "TOUCHED"

            hit_d_sl = (d_dir == "BUY" and recent_lo <= d_sl) or (d_dir == "SELL" and recent_hi >= d_sl)
            hit_d_tp1 = (d_dir == "BUY" and recent_hi >= d_tp1) or (d_dir == "SELL" and recent_lo <= d_tp1)
            expired_day = (now_ts - saved_day.get("created_at", now_ts)) > 18 * 3600

            if hit_d_sl and saved_day.get("touched"):
                streaks_data["day"]["losses"] += 1
                streaks_data["day"]["history"].insert(0, {
                    "symbol": sym, "direction": d_dir, "result": "LOSS",
                    "entry": d_entry, "exit": d_sl, "pips": -saved_day.get("risk_pips", 0),
                    "time": format_bo_stamp(now_dt)
                })
                active_setups.pop(day_key, None)
                saved_day = None
            elif hit_d_tp1 and saved_day.get("touched"):
                streaks_data["day"]["wins"] += 1
                streaks_data["day"]["history"].insert(0, {
                    "symbol": sym, "direction": d_dir, "result": "WIN",
                    "entry": d_entry, "exit": d_tp1, "pips": saved_day.get("tp1_pips", 0),
                    "time": format_bo_stamp(now_dt)
                })
                active_setups.pop(day_key, None)
                saved_day = None
            elif expired_day or (not saved_day.get("touched") and ((d_dir == "BUY" and price > d_tp1) or (d_dir == "SELL" and price < d_tp1))):
                active_setups.pop(day_key, None)
                saved_day = None
            else:
                saved_day["dist_pips"] = round(abs(price - d_entry) / max(pip, 1e-9), 1)
                active_setups[day_key] = saved_day
                day_zone = saved_day

        if not day_zone:
            detected_day = detect_institutional_zone(c15m if len(c15m) >= 15 else c1h, day_dir, price, eq50, pip, dec, atype, is_day=True)
            if detected_day:
                day_zone = {
                    "status": "ACTIVE",
                    "direction": day_dir,
                    "touched": False,
                    "created_at": now_ts,
                    "created_at_bo": format_bo_stamp(now_dt),
                    **detected_day
                }
                active_setups[day_key] = day_zone

        macro_ok, macro_note = get_pair_macro_alignment(p, direction, currency_scores, currency_labels, macro)
        weekly_pivots = detect_weekly_1s_pivots(c1w, price, pip, dec, atype)

        base_lbl = currency_labels.get(p["base"], "NEUTRAL") if atype == "forex" else b_1d
        quote_lbl = currency_labels.get(p["quote"], "NEUTRAL") if atype == "forex" else macro["dxy_state"]

        has_valid_ob = swing_zone is not None
        win_prob = 54
        if has_valid_ob:
            win_prob += 14 if swing_zone["zone_kind"] == "OB + FVG" else (10 if swing_zone["zone_kind"] == "OB" else 7)
        if b_1d == b_4h and b_1d != "NEUTRAL":
            win_prob += 8
        if b_4h == b_1h and b_4h != "NEUTRAL":
            win_prob += 5
        if macro_ok:
            win_prob += 6
        if (direction == "BUY" and price <= eq50) or (direction == "SELL" and price >= eq50):
            win_prob += 5
        win_prob = max(45, min(94, win_prob))

        swing_potential = bool(
            has_valid_ob and
            b_1d in ("BULL", "BEAR") and
            b_4h == b_1d and
            macro_ok and
            win_prob >= 76
        )

        # Hora de emisión legible y tiempo transcurrido
        sig_created_at = swing_zone.get("created_at", 0) if swing_zone else (day_zone.get("created_at", 0) if day_zone else 0)
        sig_created_bo = swing_zone.get("created_at_bo", "") if swing_zone else (day_zone.get("created_at_bo", "") if day_zone else "")
        sig_age_label = format_age_from_ts(sig_created_at, now_ts) if sig_created_at else ""

        day_created_at = day_zone.get("created_at", 0) if day_zone else 0
        day_created_bo = day_zone.get("created_at_bo", "") if day_zone else ""
        day_age_label = format_age_from_ts(day_created_at, now_ts) if day_created_at else ""

        chart_pack = c1h[-72:] if len(c1h) >= 20 else ref_candles[-72:]

        asset_obj = {
            "symbol": sym,
            "type": atype,
            "base": p["base"],
            "quote": p["quote"],
            "base_strength": base_lbl,
            "quote_strength": quote_lbl,
            "decimals": dec,
            "pip": pip,
            "price": price,
            "chg_day": chg_day,
            "direction": direction,
            "dir_label": "COMPRA" if direction == "BUY" else "VENTA",
            "chart_bias": chart_bias,
            "biases": {"1W": b_1w, "1D": b_1d, "4H": b_4h, "1H": b_1h},
            "eq50": eq50,
            "swing_high": round(swing_high, dec),
            "swing_low": round(swing_low, dec),
            "has_valid_ob": has_valid_ob,
            "entry_touched": bool(swing_zone.get("touched")) if swing_zone else False,
            "zone_kind": swing_zone["zone_kind"] if swing_zone else "SIN ZONA",
            "entry": swing_zone["entry"] if swing_zone else None,
            "sl": swing_zone["sl"] if swing_zone else None,
            "be": swing_zone["be"] if swing_zone else None,
            "tp1": swing_zone["tp1"] if swing_zone else None,
            "tp2": swing_zone["tp2"] if swing_zone else None,
            "zone_top": swing_zone["zone_top"] if swing_zone else None,
            "zone_bot": swing_zone["zone_bot"] if swing_zone else None,
            "dist_pips": swing_zone["dist_pips"] if swing_zone else None,
            "risk_pips": swing_zone["risk_pips"] if swing_zone else None,
            "tp1_pips": swing_zone["tp1_pips"] if swing_zone else None,
            "tp2_pips": swing_zone["tp2_pips"] if swing_zone else None,
            "signal_created_at": sig_created_at,
            "signal_created_bo": sig_created_bo,
            "signal_age_label": sig_age_label,
            "win_prob": win_prob,
            "swing_potential": swing_potential,
            "macro_aligned": macro_ok,
            "macro_note": macro_note,
            "day_setup": {
                "has_setup": day_zone is not None,
                "direction": day_zone["direction"] if day_zone else day_dir,
                "zone_kind": day_zone["zone_kind"] if day_zone else "SIN ZONA",
                "entry": day_zone["entry"] if day_zone else None,
                "sl": day_zone["sl"] if day_zone else None,
                "be": day_zone["be"] if day_zone else None,
                "tp1": day_zone["tp1"] if day_zone else None,
                "tp2": day_zone["tp2"] if day_zone else None,
                "dist_pips": day_zone["dist_pips"] if day_zone else None,
                "risk_pips": day_zone["risk_pips"] if day_zone else None,
                "tp1_pips": day_zone["tp1_pips"] if day_zone else None,
                "touched": bool(day_zone.get("touched")) if day_zone else False,
                "created_at": day_created_at,
                "created_bo": day_created_bo,
                "age_label": day_age_label
            },
            "weekly_1s": weekly_pivots,
            "candles": chart_pack
        }

        assets_output.append(asset_obj)
        if has_valid_ob:
            valid_swing_candidates.append(asset_obj)

    valid_swing_candidates.sort(key=lambda x: (x["win_prob"], -(x["dist_pips"] or 999)), reverse=True)
    primary_pick = valid_swing_candidates[0] if valid_swing_candidates else (
        sorted(assets_output, key=lambda x: x["win_prob"], reverse=True)[0] if assets_output else None
    )

    focus_pick = None
    if primary_pick:
        focus_pick = {
            "primary": {
                "symbol": primary_pick["symbol"],
                "direction": primary_pick["direction"],
                "dir_label": primary_pick["dir_label"],
                "probability": primary_pick["win_prob"],
                "zone_kind": primary_pick["zone_kind"],
                "entry": primary_pick["entry"],
                "sl": primary_pick["sl"],
                "tp1": primary_pick["tp1"],
                "signal_created_bo": primary_pick["signal_created_bo"],
                "signal_age_label": primary_pick["signal_age_label"],
                "reason": primary_pick["macro_note"]
            },
            "runners_up": [
                {
                    "symbol": c["symbol"],
                    "dir_label": c["dir_label"],
                    "probability": c["win_prob"],
                    "zone_kind": c["zone_kind"],
                    "signal_created_bo": c["signal_created_bo"]
                }
                for c in valid_swing_candidates[1:4]
            ]
        }

    streaks_data["swing"]["history"] = streaks_data["swing"]["history"][:30]
    streaks_data["day"]["history"] = streaks_data["day"]["history"][:30]

    output_payload = {
        "version": "16.24",
        "headline": "LATICCE Radar Institucional · Horario Bolivia (UTC-4)",
        "last_updated": now_dt.strftime("%Y-%m-%d %H:%M BOT"),
        "timezone": "America/La_Paz (UTC-4)",
        "killzone": killzone_info,
        "currency_strength": {
            "scores": currency_scores,
            "labels": currency_labels
        },
        "macro": macro,
        "focus_pick": focus_pick,
        "streaks": streaks_data,
        "assets": assets_output
    }

    save_json_safe("data.json", output_payload)
    save_json_safe(ACTIVE_SETUPS_FILE, active_setups)
    save_json_safe(ALERTS_FILE, alerts_sent)
    save_json_safe(STREAKS_HISTORY_FILE, streaks_data)
    print(f"[OK] LATICCE v16.24 actualizado: {len(assets_output)} activos | {len(valid_swing_candidates)} setups Swing activos | {now_dt.strftime('%Y-%m-%d %H:%M BOT')}")


if __name__ == "__main__":
    main()
