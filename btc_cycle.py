#!/usr/bin/env python3
"""
BTC cycle-positioning analytics from Binance PUBLIC data (no API key).
Computes the inputs needed to define a NEXT-CYCLE accumulation entry + target:
  - past cycle tops/bottoms, drawdown depth & duration (2017->now)
  - 200-week SMA (historical bear floor) + its forward trajectory
  - Mayer multiple (price / 200d SMA)
  - Fibonacci retracement of the current cycle range
  - power-law (log-log) fair-value regression + bands
  - diminishing-returns multiple history (for target projection)
"""
import json, math, os, urllib.request
from datetime import datetime, timezone, timedelta

BASE = "https://data-api.binance.vision"
GENESIS = datetime(2009, 1, 3, tzinfo=timezone.utc)

def klines(interval, limit):
    url = f"{BASE}/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "btc/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = json.load(r)
    return [{"t": int(k[0]), "o": float(k[1]), "h": float(k[2]),
             "l": float(k[3]), "c": float(k[4]), "v": float(k[5])} for k in raw]

def dstr(ms): return datetime.fromtimestamp(ms/1000, tz=timezone.utc).strftime("%Y-%m-%d")
def dt(ms):  return datetime.fromtimestamp(ms/1000, tz=timezone.utc)

monthly = klines("1M", 120)
weekly  = klines("1w", 1000)
daily   = klines("1d", 1000)
spot = float(json.load(urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/v3/ticker/price?symbol=BTCUSDT", headers={"User-Agent":"x"})))["price"])

print("="*70)
print(f"BTC CYCLE ANALYTICS  | spot ${spot:,.0f} | as of {dstr(monthly[-1]['t'])}")
print(f"weekly history: {dstr(weekly[0]['t'])} -> {dstr(weekly[-1]['t'])} ({len(weekly)} wks)")
print("="*70)

# ---- cycle tops & bottoms (monthly closes) -> drawdowns & durations ----
closes_m = [m["c"] for m in monthly]
# Known cycle pivots; detect actual extreme values/dates from data near each.
def extreme(kind, lo_idx, hi_idx, field):
    seg = monthly[lo_idx:hi_idx]
    if kind == "max":
        k = max(seg, key=lambda x: x["h"]); return k["h"], k["t"]
    k = min(seg, key=lambda x: x["l"]); return k["l"], k["t"]

# index helpers by date
def idx_of(year, month):
    for i, m in enumerate(monthly):
        d = dt(m["t"])
        if d.year == year and d.month == month: return i
    return None

print("\n--- PAST CYCLE TOPS / BOTTOMS (from Binance monthly H/L) ---")
events = []
top17 = extreme("max", idx_of(2017,8) or 0, idx_of(2018,3), "h")
bot18 = extreme("min", idx_of(2018,9), idx_of(2019,3), "l")
top21 = extreme("max", idx_of(2021,3), idx_of(2021,12), "h")
bot22 = extreme("min", idx_of(2022,9), idx_of(2023,2), "l")
top25 = extreme("max", idx_of(2025,8), idx_of(2025,12), "h")
labels = [("2017 TOP",top17),("2018 BOTTOM",bot18),("2021 TOP",top21),
          ("2022 BOTTOM",bot22),("2025 TOP",top25)]
for name,(p,t) in labels:
    print(f"  {name:<13} ${p:>10,.0f}   {dstr(t)}")

def dd(top, bot):  # drawdown %
    return (bot[0]-top[0])/top[0]*100
def months_between(a, b):
    da, db = dt(a), dt(b); return (db.year-da.year)*12 + (db.month-da.month)

print("\n--- DRAWDOWN DEPTH & DURATION (top -> bottom) ---")
print(f"  2017->2018 : {dd(top17,bot18):6.1f}%  over {months_between(top17[1],bot18[1])} months")
print(f"  2021->2022 : {dd(top21,bot22):6.1f}%  over {months_between(top21[1],bot22[1])} months")
print(f"  current dd : {(spot-top25[0])/top25[0]*100:6.1f}%  ({months_between(top25[1], monthly[-1]['t'])} months since 2025 top)")

print("\n--- HALVING-TO-TOP & TOP-TO-BOTTOM CADENCE ---")
halvings = {"2012-11-28":"H1","2016-07-09":"H2","2020-05-11":"H3","2024-04-20":"H4","~2028-04":"H5(proj)"}
print("  halvings:", ", ".join(f"{k}({v})" for k,v in halvings.items()))
print(f"  H4 (2024-04-20) -> 2025 TOP : ~18 months")
print(f"  hist top->bottom: ~12-13 months  => projected cycle low window: ~late 2026 - Q1 2027")
print(f"  next halving ~Apr 2028  => accumulation typically 12-18 mo pre-halving (2026H2-2027)")

# ---- diminishing-returns multiples (bottom -> next top) ----
print("\n--- CYCLE ROI (prior bottom -> next top) : diminishing returns ---")
m1 = top21[0]/bot18[0]   # 2018 bottom -> 2021 top
m2 = top25[0]/bot22[0]   # 2022 bottom -> 2025 top
print(f"  2018bot ${bot18[0]:,.0f} -> 2021top ${top21[0]:,.0f}  = {m1:.1f}x")
print(f"  2022bot ${bot22[0]:,.0f} -> 2025top ${top25[0]:,.0f}  = {m2:.1f}x")
print(f"  ratio of ratios (decay): {m2/m1:.2f}  => next bottom->top plausibly ~{m2*(m2/m1):.1f}x")

# ---- top-to-top multiples (for direct next-top projection) ----
tt1 = top21[0]/top17[0]; tt2 = top25[0]/top21[0]
print(f"\n  top->top: 2017->2021 {tt1:.2f}x ; 2021->2025 {tt2:.2f}x ; decay {tt2/tt1:.2f}")
nextpk_tt = top25[0]*tt2*(tt2/tt1)
print(f"  next-top via decaying top->top multiple: ~${nextpk_tt:,.0f}")

# ---- 200-week SMA (historical bear floor) + trajectory ----
def sma_at(arr, n, i): return sum(x["c"] for x in arr[i-n+1:i+1])/n if i>=n-1 else None
sma200w = sma_at(weekly, 200, len(weekly)-1)
sma200w_prev52 = sma_at(weekly, 200, len(weekly)-1-52)
slope_yr = (sma200w - sma200w_prev52)  # $ rise per year
print("\n--- 200-WEEK SMA (the cycle floor magnet) ---")
print(f"  current 200W SMA : ${sma200w:,.0f}   (price is {(spot/sma200w-1)*100:+.1f}% vs it)")
print(f"  200W SMA rose ${slope_yr:,.0f} in last 52w -> proj[~mid-2026] ${sma200w+slope_yr*0.5:,.0f}, proj[~end-2026] ${sma200w+slope_yr:,.0f}")
print(f"  hist: 2018 & 2022 bottoms printed roughly AT / slightly BELOW the 200W SMA")

# ---- Mayer multiple (price / 200d SMA) ----
sma200d = sma_at(daily, 200, len(daily)-1)
print("\n--- MAYER MULTIPLE (price / 200d SMA) ---")
print(f"  200d SMA ${sma200d:,.0f} ; Mayer = {spot/sma200d:.2f}  (hist bottoms cluster ~0.5-0.8; tops >2.4)")

# ---- Fib retracement of CURRENT cycle range (cycle low -> ATH) ----
cyc_low = min(m["l"] for m in monthly if dt(m["t"]).year>=2022)
ath = top25[0]
rng = ath - cyc_low
print("\n--- FIB RETRACEMENT (cycle low -> ATH) ---")
print(f"  cycle low ${cyc_low:,.0f} (2022) -> ATH ${ath:,.0f}")
for f in (0.236,0.382,0.5,0.618,0.65,0.702,0.786):
    print(f"   {f:.3f} : ${ath - f*rng:,.0f}")

# ---- Power-law (log-log) fair value : ln(price) = a + b*ln(days_since_genesis) ----
pts = [(math.log((dt(m['t'])-GENESIS).days), math.log(m['c'])) for m in monthly]
nN=len(pts); sx=sum(p[0] for p in pts); sy=sum(p[1] for p in pts)
sxx=sum(p[0]**2 for p in pts); sxy=sum(p[0]*p[1] for p in pts)
b=(nN*sxy - sx*sy)/(nN*sxx - sx*sx); a=(sy-b*sx)/nN
resid=[p[1]-(a+b*p[0]) for p in pts]
sd=math.sqrt(sum(r*r for r in resid)/nN)
def fair(date):
    d=math.log((date-GENESIS).days); return math.exp(a+b*d)
print("\n--- POWER-LAW FAIR VALUE (log-log fit on 2017-2026; approximate) ---")
now=dt(monthly[-1]['t'])
for lbl,off in (("now",timedelta(0)),("end-2026",timedelta(days=210)),("end-2027",timedelta(days=575)),("2029 (next peak window)",timedelta(days=1300))):
    d=now+off; fv=fair(d)
    print(f"  {lbl:<26} fair ${fv:,.0f}  | -1sd ${fv*math.exp(-sd):,.0f}  +1sd ${fv*math.exp(sd):,.0f}  +2sd ${fv*math.exp(2*sd):,.0f}")
print(f"  (slope b={b:.2f}, residual sd={sd:.2f}) — treat as rough; short fit window")

# ---- Structural supports from prior-cycle reference ----
print("\n--- STRUCTURAL REFERENCES (prior-cycle levels as next-bear support) ---")
print(f"  2021 prior-cycle TOP ~${top21[0]:,.0f}  (lose it = lose prior-ATH support)")
print(f"  2024 pre-breakout range ~$38k-49k (consolidation shelf)")
print(f"  weekly SMA200 / 60k round / monthly BB-lower = 59.8-61.6k confluence")

out = {
 "spot":spot,"asof":dstr(monthly[-1]['t']),
 "ath":ath,"ath_date":dstr(top25[1]),"cycle_low":cyc_low,
 "current_drawdown_pct":round((spot-ath)/ath*100,1),
 "tops_bottoms":{k:[round(v[0]),dstr(v[1])] for k,v in labels},
 "dd_2018":round(dd(top17,bot18),1),"dd_2022":round(dd(top21,bot22),1),
 "sma200w":round(sma200w),"sma200w_proj_end2026":round(sma200w+slope_yr),
 "mayer":round(spot/sma200d,2),"sma200d":round(sma200d),
 "fib":{str(f):round(ath-f*rng) for f in (0.382,0.5,0.618,0.65,0.786)},
 "roi_decay_next_x":round(m2*(m2/m1),1),
 "next_top_toptop":round(nextpk_tt),
 "powerlaw_b":round(b,3),"powerlaw_sd":round(sd,3),
 "powerlaw_fair_2029":round(fair(now+timedelta(days=1300))),
 "powerlaw_2029_plus1sd":round(fair(now+timedelta(days=1300))*math.exp(sd)),
 "powerlaw_2029_plus2sd":round(fair(now+timedelta(days=1300))*math.exp(2*sd)),
}
_out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "btc_cycle.json")
with open(_out,"w") as f: json.dump(out,f,indent=2)
print("\nwrote btc_cycle.json")
