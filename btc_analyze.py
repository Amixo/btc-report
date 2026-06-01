#!/usr/bin/env python3
"""
BTC multi-timeframe analyzer using Binance PUBLIC data (no API key).

Endpoint: https://data-api.binance.vision  (public market-data mirror,
no auth, no geo-block). Same schema as api.binance.com.

Pure standard library: urllib + math + json. No numpy/pandas needed.
"""
import json
import math
import urllib.request
import urllib.error
from datetime import datetime, timezone

BASE = "https://data-api.binance.vision"
SYMBOL = "BTCUSDT"


# ----------------------------- data fetch ---------------------------------
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "btc-analyzer/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch_klines(interval, limit):
    url = f"{BASE}/api/v3/klines?symbol={SYMBOL}&interval={interval}&limit={limit}"
    raw = get(url)
    out = []
    for k in raw:
        out.append({
            "open_time": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low":  float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),        # base asset (BTC)
            "close_time": int(k[6]),
            "quote_vol": float(k[7]),     # USDT volume
            "trades": int(k[8]),
        })
    return out


# ----------------------------- indicators ---------------------------------
def sma(vals, n):
    if len(vals) < n:
        return None
    return sum(vals[-n:]) / n


def ema_series(vals, n):
    if len(vals) < n:
        return []
    k = 2 / (n + 1)
    e = sum(vals[:n]) / n  # seed with SMA
    out = [e]
    for v in vals[n:]:
        e = v * k + e * (1 - k)
        out.append(e)
    return out


def ema(vals, n):
    s = ema_series(vals, n)
    return s[-1] if s else None


def rsi(closes, n=14):
    if len(closes) < n + 1:
        return None
    gains, losses = [], []
    for i in range(1, len(closes)):
        ch = closes[i] - closes[i - 1]
        gains.append(max(ch, 0))
        losses.append(max(-ch, 0))
    # Wilder smoothing
    ag = sum(gains[:n]) / n
    al = sum(losses[:n]) / n
    for i in range(n, len(gains)):
        ag = (ag * (n - 1) + gains[i]) / n
        al = (al * (n - 1) + losses[i]) / n
    if al == 0:
        return 100.0
    rs = ag / al
    return 100 - (100 / (1 + rs))


def macd(closes, fast=12, slow=26, sig=9):
    if len(closes) < slow + sig:
        return None
    ef = ema_series(closes, fast)
    es = ema_series(closes, slow)
    # align (es is shorter; trim ef to match the slow start)
    diff = len(ef) - len(es)
    ef = ef[diff:]
    macd_line = [a - b for a, b in zip(ef, es)]
    sig_line = ema_series(macd_line, sig)
    d = len(macd_line) - len(sig_line)
    macd_line_al = macd_line[d:]
    hist = [m - s for m, s in zip(macd_line_al, sig_line)]
    return {
        "macd": macd_line[-1],
        "signal": sig_line[-1],
        "hist": hist[-1],
        "hist_prev": hist[-2] if len(hist) > 1 else None,
    }


def atr(highs, lows, closes, n=14):
    if len(closes) < n + 1:
        return None
    trs = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    a = sum(trs[:n]) / n
    for i in range(n, len(trs)):
        a = (a * (n - 1) + trs[i]) / n
    return a


def bollinger(closes, n=20, mult=2):
    if len(closes) < n:
        return None
    m = sma(closes, n)
    var = sum((c - m) ** 2 for c in closes[-n:]) / n
    sd = math.sqrt(var)
    return {"mid": m, "upper": m + mult * sd, "lower": m - mult * sd,
            "width_pct": (2 * mult * sd) / m * 100}


def swings(highs, lows, left=3, right=3):
    """Fractal swing highs/lows: pivot higher/lower than `left`/`right` bars."""
    sh, sl = [], []
    n = len(highs)
    for i in range(left, n - right):
        if all(highs[i] > highs[i - j] for j in range(1, left + 1)) and \
           all(highs[i] >= highs[i + j] for j in range(1, right + 1)):
            sh.append((i, highs[i]))
        if all(lows[i] < lows[i - j] for j in range(1, left + 1)) and \
           all(lows[i] <= lows[i + j] for j in range(1, right + 1)):
            sl.append((i, lows[i]))
    return sh, sl


def pct(a, b):
    return (a - b) / b * 100 if b else None


def fmt_ts(ms):
    return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")


# ----------------------------- per-timeframe ------------------------------
def analyze(label, kl):
    closes = [k["close"] for k in kl]
    highs = [k["high"] for k in kl]
    lows = [k["low"] for k in kl]
    vols = [k["volume"] for k in kl]
    last = kl[-1]
    price = closes[-1]

    ath = max(highs)
    ath_i = highs.index(ath)
    atl_window = min(lows)

    bb = bollinger(closes)
    md = macd(closes)
    a = atr(highs, lows, closes)
    sh, sl = swings(highs, lows)

    # nearest support (swing low below price) & resistance (swing high above)
    res = sorted([v for _, v in sh if v > price])
    sup = sorted([v for _, v in sl if v < price], reverse=True)

    # recent candle returns
    rets = [pct(closes[i], closes[i - 1]) for i in range(max(1, len(closes) - 13), len(closes))]

    # realized vol (stdev of last 30 log returns, annualization left to caller note)
    lrs = [math.log(closes[i] / closes[i - 1]) for i in range(1, len(closes))][-30:]
    mu = sum(lrs) / len(lrs)
    vol_sd = math.sqrt(sum((x - mu) ** 2 for x in lrs) / len(lrs))

    res_obj = {
        "label": label,
        "candles": len(kl),
        "first_date": fmt_ts(kl[0]["open_time"]),
        "last_date": fmt_ts(last["open_time"]),
        "price": price,
        "last_candle": {
            "open": last["open"], "high": last["high"],
            "low": last["low"], "close": last["close"],
            "change_pct": pct(last["close"], last["open"]),
            "range_pct": pct(last["high"], last["low"]),
        },
        "sma": {n: sma(closes, n) for n in (20, 50, 100, 200)},
        "ema": {n: ema(closes, n) for n in (12, 21, 50, 200)},
        "rsi14": rsi(closes),
        "macd": md,
        "atr14": a,
        "atr_pct": (a / price * 100) if a else None,
        "bollinger": bb,
        "ath": ath, "ath_date": fmt_ts(kl[ath_i]["open_time"]),
        "drawdown_from_ath_pct": pct(price, ath),
        "range_low": atl_window,
        "vol_last": vols[-1],
        "vol_avg20": sma(vols, 20),
        "resistances_above": res[:4],
        "supports_below": sup[:4],
        "recent_returns_pct": [round(x, 2) for x in rets],
        "realized_vol_30_sd_pct": vol_sd * 100,
    }
    return res_obj


def main():
    spot = get(f"{BASE}/api/v3/ticker/price?symbol={SYMBOL}")
    monthly = fetch_klines("1M", 120)
    weekly = fetch_klines("1w", 400)
    daily = fetch_klines("1d", 1000)

    result = {
        "symbol": SYMBOL,
        "spot_price": float(spot["price"]),
        "generated_utc": fmt_ts(monthly[-1]["close_time"]),
        "monthly": analyze("MONTHLY", monthly),
        "weekly": analyze("WEEKLY", weekly),
        "daily": analyze("DAILY", daily),
    }
    import os
    _out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "btc_data.json")
    with open(_out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
