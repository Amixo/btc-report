#!/usr/bin/env python3
"""ASCII charts for BTCUSDT from Binance public data (no API key)."""
import json, urllib.request
from datetime import datetime, timezone

BASE = "https://data-api.binance.vision"

def klines(interval, limit):
    url = f"{BASE}/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "btc/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = json.load(r)
    return [(int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4])) for k in raw]

def sma(vals, n):
    return [None if i < n-1 else sum(vals[i-n+1:i+1])/n for i in range(len(vals))]

def chart(title, data, rows=18, cols=90):
    data = data[-cols:]
    closes = [c[4] for c in data]
    highs  = [c[2] for c in data]
    lows   = [c[3] for c in data]
    lo, hi = min(lows), max(highs)
    rng = hi - lo or 1
    s20 = sma(closes, 20); s50 = sma(closes, 50)
    grid = [[" "]*len(data) for _ in range(rows)]
    def y(v): return rows-1 - int((v-lo)/rng*(rows-1))
    # plot MAs first (so candles overwrite)
    for i in range(len(data)):
        for ser, ch in ((s20,"·"),(s50,":")):
            v = ser[i+len(closes)-len(data)] if False else None
    # recompute MAs aligned to the sliced window using full closes
    full_closes = [c[4] for c in data]
    s20 = sma(full_closes,20); s50 = sma(full_closes,50)
    for i in range(len(data)):
        if s50[i] is not None:
            yy=y(s50[i]); grid[yy][i]= "~" if grid[yy][i]==" " else grid[yy][i]
        if s20[i] is not None:
            yy=y(s20[i]); grid[yy][i]= "-" if grid[yy][i]==" " else grid[yy][i]
    # candles: body O-C with block, wick with |
    for i,(t,o,h,l,c) in enumerate(data):
        yh,yl = y(h),y(l)
        for yy in range(yh,yl+1):
            if grid[yy][i] in " ~-": grid[yy][i]="|"
        yo,yc = y(o),y(c)
        a,b = sorted((yo,yc))
        up = c>=o
        for yy in range(a,b+1):
            grid[yy][i] = "#" if up else "x"
        if a==b:
            grid[a][i] = "="
    print(f"\n{title}   range ${lo:,.0f} - ${hi:,.0f}   ( # up  x down  - SMA20  ~ SMA50 )")
    for r in range(rows):
        price = hi - (r/(rows-1))*rng
        print(f"{price:>10,.0f} |" + "".join(grid[r][i] for i in range(len(data))))
    first = datetime.fromtimestamp(data[0][0]/1000,tz=timezone.utc).strftime("%Y-%m")
    last  = datetime.fromtimestamp(data[-1][0]/1000,tz=timezone.utc).strftime("%Y-%m-%d")
    print(" "*11+"+"+"-"*len(data))
    print(" "*12+f"{first}"+" "*(len(data)-len(first)-len(last))+f"{last}")

chart("BTC/USDT  MONTHLY  (last ~60 months)", klines("1M",120), rows=20, cols=60)
chart("BTC/USDT  WEEKLY   (last ~90 weeks)",  klines("1w",400), rows=20, cols=90)
chart("BTC/USDT  DAILY    (last ~120 days)",  klines("1d",1000), rows=20, cols=120)
