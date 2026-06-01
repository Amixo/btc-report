#!/usr/bin/env python3
"""
Generate a self-contained HTML report for BTCUSDT from Binance PUBLIC data.
- Fetches monthly/weekly/daily klines (no API key, data-api.binance.vision)
- Computes MA overlays
- Embeds everything into one standalone .html with a vanilla-canvas
  candlestick renderer (no CDN, works fully offline once generated).
"""
import json, urllib.request

BASE = "https://data-api.binance.vision"

def klines(interval, limit):
    url = f"{BASE}/api/v3/klines?symbol=BTCUSDT&interval={interval}&limit={limit}"
    req = urllib.request.Request(url, headers={"User-Agent": "btc/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = json.load(r)
    return [[int(k[0]), float(k[1]), float(k[2]), float(k[3]), float(k[4]), float(k[5])] for k in raw]

def sma(vals, n):
    out = []
    for i in range(len(vals)):
        out.append(round(sum(vals[i-n+1:i+1])/n, 2) if i >= n-1 else None)
    return out

def frame(interval, fetch_limit, show, ma_keys, levels):
    kl = klines(interval, fetch_limit)
    closes = [c[4] for c in kl]
    ma = {str(n): sma(closes, n) for n in ma_keys}
    kl = kl[-show:]
    ma = {k: v[-show:] for k, v in ma.items()}
    return {"candles": [[c[0], c[1], c[2], c[3], c[4], c[5]] for c in kl],
            "ma": ma, "levels": levels}

# role: res=resistance, sup=support, pivot=decision, dem=demand
import os
from datetime import datetime, timezone
def dstr(ms): return datetime.fromtimestamp(ms/1000, tz=timezone.utc).strftime("%Y-%m-%d")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ANALYSIS_PATH = os.path.join(BASE_DIR, "btc_analysis.json")

# ============================================================================
# DEFAULT CONTENT (the narrative/levels). Overridden by btc_analysis.json if
# present, so the daily AI re-analysis only needs to write that one JSON file.
# Live data (candles, MAs, spot, drawdown) is always fetched fresh below.
# ============================================================================
DEFAULTS = {
    "ath": 126200,
    "stat_levels": {"pivot": "$74,191", "floor": "$72,467", "demand": "$59.8–61.6k"},
    "bias": [
        {"tf": "Monthly · Bias", "state": "neut", "label": "NEUTRAL-TO-BEAR",
         "text": "Short MA stack lost; long stack (SMA50 58.9k / EMA50 65.9k) holds. Lean short, no naked swing longs."},
        {"tf": "Weekly · Setup", "state": "bear", "label": "BEAR — SELL RALLIES",
         "text": "Confirmed lower-high/lower-low chain, relief bounce fading. Pivot 74,191."},
        {"tf": "Daily · Trigger", "state": "bear", "label": "BEAR — COILED",
         "text": "All 8 MAs overhead, RSI 37, volatility squeeze. Trade the break of 72,467 / 73,777."},
    ],
    "frame_levels": {
        "monthly": [{"price": 126200, "label": "ATH 126.2k", "role": "res"}, {"price": 91263, "label": "SMA20 91.3k", "role": "res"},
                    {"price": 73777, "label": "Pivot 73.8k", "role": "pivot"}, {"price": 63000, "label": "Primary ~63k", "role": "entry"},
                    {"price": 54000, "label": "Invalidation 54k", "role": "inval"}],
        "weekly": [{"price": 126200, "label": "ATH 126.2k", "role": "res"}, {"price": 82850, "label": "Supply 82.9k", "role": "res"},
                   {"price": 74191, "label": "Pivot 74.2k", "role": "pivot"}, {"price": 63000, "label": "Primary ~63k", "role": "entry"},
                   {"price": 61626, "label": "200W SMA 61.6k", "role": "dem"}, {"price": 54000, "label": "Invalidation 54k", "role": "inval"}],
        "daily": [{"price": 82850, "label": "Supply 82.9k", "role": "res"}, {"price": 76819, "label": "MA wall 76.8k", "role": "res"},
                  {"price": 74191, "label": "Pivot 74.2k", "role": "pivot"}, {"price": 72467, "label": "Floor 72.5k", "role": "sup"},
                  {"price": 68420, "label": "Support 68.4k", "role": "sup"}, {"price": 61626, "label": "Demand 61.6k", "role": "dem"}],
    },
    "accum_zones": [
        {"low": 60000, "high": 73000, "label": "Front block · 52%", "role": "accum"},
        {"low": 54000, "high": 60000, "label": "Golden pocket · 23%", "role": "golden"},
        {"low": 30000, "high": 54000, "label": "Deep reserve · 25%", "role": "deep"},
    ],
    "analysis": {
        "intro_html": "Same story at three speeds: a <b>confirmed daily + weekly downtrend nested inside a macro uptrend that is bent but not yet broken.</b> Five of six analytical lenses read bear (avg confidence ~0.69); the two volatility/volume lenses are neutral and flag a <b>coiled pre-expansion squeeze, not a bottom.</b>",
        "cards": [
            {"title": "Monthly — bias", "tag": "Neutral-Bear", "tagc": "neut", "bullets": [
                "<b>Short structure lost, long held:</b> −19% under SMA20 (91,263); but +25% above SMA50 (58,859) and +12% above EMA50 (65,858).",
                "May = decisive <b>lower high</b>, 4th red month in 5. RSI 47.3 — neutral, <b>not</b> oversold.",
                "MACD bear-crossed but both lines still positive; histogram only marginally improving.",
                "Volume 0.61× average — distribution done, but <b>no capitulation, no demand rebuild.</b>",
                "<b>Cycle:</b> −41.6% is deeper than a typical mid-bull dip (~30%) yet far shallower than real bear bottoms (2018 −84%, 2022 −77%)."]},
            {"title": "Weekly — setup", "tag": "Downtrend", "tagc": "bear", "bullets": [
                "<b>Bearish EMA stack</b> (12&lt;21&lt;50); price below SMA20/50/100, holding only above rising EMA200 (68,409) / SMA200 (61,626).",
                "Clean <b>lower-high / lower-low</b> chain 82,850 → 77,069 → 73,732; invalidates only on a weekly close above 82,850.",
                "<b>Key nuance:</b> MACD histogram positive (+1,724) but rolling over, both lines below zero — a <b>fading bounce, not a reversal.</b>",
                "Tape confirms: +10.4/+4.6/+6.6% run gave way to −5.8/−0.5/−4.3%. RSI 42.6.",
                "<b>Pivot = 74,191</b> (weekly SMA20 = Bollinger mid)."]},
            {"title": "Daily — trigger", "tag": "Coiled · most bearish TF", "tagc": "bear", "full": True, "bullets": [
                "<b>All 8 MAs sit above price.</b> Lone bullish thread: SMA100 (73,182), 0.7% under spot. RSI 37.1 — near but not oversold; no bullish divergence.",
                "<b>The squeeze:</b> ATR just 2.5%, Bollinger width 11.3%, volume 33% of average. ATR term structure backwardated (2.5% / 9.6% / 21.7%) = front-end vol crushed → energy storage that resolves directionally.",
                "<b>Release lines:</b> 73,777 (up) / 72,467–72,512 (down)."]},
        ],
        "confluence": [
            {"role": "piv", "zone": "<b>Decision pivot</b>", "price": "73,724–74,191", "stacks": "Swing pivot 73,777 (M/W/D) · weekly SMA20=BB-mid · daily SMA100 just below", "note": "Coin-flip — trade the break"},
            {"role": "res", "zone": "First supply", "price": "75,332–77,258", "stacks": "Weekly EMA12 · daily EMA12/21/50 · daily SMA20/50", "note": "Prime sell-rally rejection"},
            {"role": "res", "zone": "Second supply", "price": "82,850–84,738", "stacks": "Monthly high / weekly swing · monthly EMA12 · weekly EMA50", "note": "Weekly close above = bull flip"},
            {"role": "sup", "zone": "Intermediate support", "price": "66,835–68,420", "stacks": "Daily swing 68,420 · weekly EMA200 · cluster 67.4/66.8/65k", "note": "Transit shelf"},
            {"role": "dem", "zone": "<b>Major demand</b>", "price": "59,783–61,626", "stacks": "Weekly BB-lower · 60k round (M+W) · monthly BB-lower · weekly SMA200", "note": "Institutional shelf (~−52%)"},
            {"role": "dem", "zone": "Deep support", "price": "49,000 / 32,917", "stacks": "Monthly swings", "note": "Only if cycle breaks (monthly &lt;60k)"},
        ],
        "regime_html": "Confirmed daily + weekly downtrend nested inside a bent-but-not-broken macro uptrend (monthly transitional). RSI ladder ordered bearish by speed (M 47.3 &gt; W 42.6 &gt; D 37.1), <b>none oversold</b>, volume below average on all three frames at once (0.61× / 0.67× / 0.33×) — room to fall, and <b>no confirmed capitulation anywhere.</b> Bias is mechanically <b>short</b> until a weekly close above 76,000 (→ neutral) or 82,850 (→ bullish); converts to confirmed bear on a weekly close below 68,409 then 61,626; macro dies on a monthly close below 60,000.",
    },
    "today": {
        "intro_html": "Spot sits at the <b>lower edge</b> of the decision zone. Pick <b>ONE</b> of the two shorts — they're the same bet. The long is a small, earned counter-trend play.",
        "setups": [
            {"cls": "short", "title": "A · Scalp short the breakdown", "horizon": "Daily horizon",
             "rows": [["Trigger", "Daily close &lt; 72,467"], ["Entry", "72,350"], ["Stop", "close &gt; 74,300"], ["Size (0.5%, halved)", "~0.19 BTC"], ["Targets", ""]],
             "chips": [["T1 68,420 +2.0R", "g"], ["T2 66,835 +2.8R", "g"], ["trail 61,626", "g"]]},
            {"cls": "short", "title": "B · Swing short the rejection", "horizon": "Weekly horizon · cleaner R:R",
             "rows": [["Trigger", "reject 75,332–77,258"], ["Entry", "75,900"], ["Stop", "79,560 / wk close &gt;78,080"], ["Size (0.5%)", "~0.137 BTC"], ["Targets", ""]],
             "chips": [["T 68,420 +2.0R", "g"], ["66,835 +2.5R", "g"], ["61,626 +3.9R", "g"]]},
            {"cls": "long", "title": "C · Tactical long the reclaim", "horizon": "Counter-trend · small · B-grade",
             "rows": [["Trigger", "Daily close &gt; 74,191"], ["Entry", "74,300"], ["Stop", "close &lt; 72,400"], ["Size (0.5%, halved)", "~0.13 BTC"], ["Targets", ""]],
             "chips": [["T1 76,819 +1.3R", "r"], ["78,080 +2.0R", "r"], ["81,172 runner", "r"]]},
        ],
        "net_html": "Sell the 72,467 breakdown <b>or</b> the 75–77k rejection — not both. Buy only a volume-confirmed daily close above 74,191 (tiny). Flat inside 73.7–74.2k. Short bias until a weekly close above 76,000. Half size, plan −1.5% per stopped trade, hard-flatten the book at −6%/24h.",
    },
    "cycle": {
        "primary": "$60,000–$64,000", "avg": "~$64k", "invalidation": "monthly close < $54k",
        "window": "2026 H2 → 2027 · peak 2029", "ev_target": "~$160k",
        "ladder": [
            ["S0", "~$73.7k (spot)", "8%", "“low may already be in” starter", "Market now"],
            ["Z1", "$69k–$73k", "10%", "0.5 fib $70,838 / $70k round", "GTC limit ~$71k"],
            ["Z2", "$64k–$69k", "16%", "200d-SMA discount · prior-ATH $69k support", "GTC limit ~$66.5k"],
            ["Z3", "$60k–$64k", "18%", "200W SMA $61.6k + power-law −1σ + $60k + BB-low", "GTC limit ~$62k"],
            ["Z4", "$56k–$60k", "14%", "Golden pocket · 0.618 fib $57,772 · Mayer ~0.73", "Signal-gated"],
            ["Z5", "$52k–$56k", "9%", "0.65 fib $54,229 · Mayer ~0.68", "Signal-gated"],
            ["Z6", "$44k–$52k", "13%", "0.702 fib $48,472 · capitulation reserve", "Gated"],
            ["Z7", "$30k–$44k", "12%", "−72% to −78% recession low", "Gated"],
        ],
        "primary_row": 3,
        "targets": [
            ["Lower-high / returns die", "$95k–$118k", "0.75–0.94×", "~20%", "no real new ATH", "bear"],
            ["Bear · prior-ATH retest", "$118k–$140k", "0.94–1.11×", "~20%", "2027–2028", "bear"],
            ["BASE · modest new ATH", "$150k–$185k", "1.19–1.47×", "~38%", "peak Q2–Q4 2029", "base"],
            ["Bull · channel intact", "$200k–$250k", "1.6–2.0×", "~22%", "late-2029 / 2030", "bull"],
        ],
    },
}

# `python3 btc_report.py --dump-defaults` writes the current content as the
# btc_analysis.json seed (the schema the daily re-analysis overwrites), then exits.
import sys
if "--dump-defaults" in sys.argv:
    seed = json.loads(json.dumps(DEFAULTS))
    seed["asof"] = None
    with open(ANALYSIS_PATH, "w") as fh:
        json.dump(seed, fh, ensure_ascii=False, indent=2)
    print(f"wrote seed {ANALYSIS_PATH}")
    sys.exit(0)

# ---- merge defaults with btc_analysis.json (the daily AI writes that file) ----
content = json.loads(json.dumps(DEFAULTS))  # deep copy
if os.path.exists(ANALYSIS_PATH):
    try:
        override = json.load(open(ANALYSIS_PATH))
        content.update(override)
        print(f"loaded btc_analysis.json (asof {override.get('asof','?')})")
    except Exception as e:
        print(f"warn: btc_analysis.json unreadable ({e}); using defaults")

# ---- live data (always fresh) ----
mframe = frame("1M", 120, 60, [20, 50, 100], content["frame_levels"]["monthly"])
wframe = frame("1w", 400, 120, [20, 50, 200], content["frame_levels"]["weekly"])
dframe = frame("1d", 1000, 180, [20, 50, 200], content["frame_levels"]["daily"])
mframe["zones"] = content["accum_zones"]
wframe["zones"] = content["accum_zones"]
spot = round(float(json.load(urllib.request.urlopen(urllib.request.Request(
    f"{BASE}/api/v3/ticker/price?symbol=BTCUSDT", headers={"User-Agent": "btc/1.0"})))["price"]), 2)
ath = content["ath"]
payload = {
    "spot": spot, "ath": ath, "drawdown": round((spot - ath) / ath * 100, 1),
    "asof": content.get("asof") or dstr(dframe["candles"][-1][0]),
    "frames": {"monthly": mframe, "weekly": wframe, "daily": dframe},
    "stat_levels": content["stat_levels"], "bias": content["bias"],
    "analysis": content["analysis"], "today": content["today"], "cycle": content["cycle"],
}

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>BTC Multi-Timeframe Report</title>
<style>
:root{
  --bg:#0b0e11; --panel:#161a1e; --panel2:#1c2127; --bd:#2b3139; --bd2:#363d47;
  --tx:#eaecef; --mut:#848e9c; --orange:#f7931a; --green:#0ecb81; --red:#f6465d;
  --blue:#4a9eff; --gold:#f0b90b; --purple:#9b5de5; --teal:#2dd4bf;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--tx);
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  font-size:15px;line-height:1.55;-webkit-font-smoothing:antialiased}
.wrap{max-width:1180px;margin:0 auto;padding:0 20px 80px}
a{color:var(--blue);text-decoration:none}
code,.mono{font-family:"SF Mono",ui-monospace,Menlo,Consolas,monospace}

/* header */
header.hero{padding:38px 0 26px;border-bottom:1px solid var(--bd);margin-bottom:28px}
.kicker{color:var(--orange);font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:12px}
h1{font-size:30px;margin:8px 0 4px;font-weight:750;letter-spacing:-.5px}
.sub{color:var(--mut);font-size:14px}
.btc-dot{display:inline-block;width:11px;height:11px;border-radius:50%;background:var(--orange);
  box-shadow:0 0 12px var(--orange);margin-right:6px;vertical-align:middle}

/* stat cards */
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:24px 0}
.stat{background:var(--panel);border:1px solid var(--bd);border-radius:12px;padding:14px 16px}
.stat .lab{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.08em}
.stat .val{font-size:22px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums}
.stat .val.sm{font-size:16px}
.neg{color:var(--red)} .pos{color:var(--green)} .or{color:var(--orange)}

/* bias strip */
.bias{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0 8px}
.biasc{background:var(--panel);border:1px solid var(--bd);border-radius:12px;padding:16px;position:relative;overflow:hidden}
.biasc .tf{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.1em}
.badge{display:inline-block;font-size:12px;font-weight:700;padding:3px 10px;border-radius:999px;margin:8px 0}
.badge.bear{background:rgba(246,70,93,.15);color:var(--red);border:1px solid rgba(246,70,93,.4)}
.badge.neut{background:rgba(240,185,11,.13);color:var(--gold);border:1px solid rgba(240,185,11,.4)}
.badge.bull{background:rgba(14,203,129,.13);color:var(--green);border:1px solid rgba(14,203,129,.4)}
.biasc p{margin:4px 0 0;font-size:13.5px;color:#c7ccd4}
.biasc .stripe{position:absolute;left:0;top:0;bottom:0;width:4px}
.stripe.bear{background:var(--red)} .stripe.neut{background:var(--gold)} .stripe.bull{background:var(--green)}

/* sections */
section{margin:42px 0 0}
h2{font-size:21px;font-weight:700;margin:0 0 16px;padding-left:13px;border-left:4px solid var(--orange)}
h3{font-size:16.5px;font-weight:700;margin:22px 0 8px}
.lead{color:#c7ccd4;font-size:15px;max-width:90ch}

/* chart panels */
.chart-panel{background:var(--panel);border:1px solid var(--bd);border-radius:14px;padding:16px 16px 10px;margin:16px 0}
.chart-head{display:flex;justify-content:space-between;align-items:baseline;flex-wrap:wrap;gap:8px;margin-bottom:6px}
.chart-title{font-weight:700;font-size:15px}
.chart-title small{color:var(--mut);font-weight:500;margin-left:8px}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-size:12px;color:var(--mut)}
.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:5px;vertical-align:middle}
.chart-box{position:relative;width:100%}
canvas{display:block;width:100%;height:340px}
.tip{position:absolute;pointer-events:none;background:#0008;backdrop-filter:blur(6px);
  border:1px solid var(--bd2);border-radius:8px;padding:7px 10px;font-size:12px;
  font-family:"SF Mono",ui-monospace,Menlo,monospace;white-space:nowrap;opacity:0;
  transition:opacity .08s;z-index:5;transform:translate(-50%,0)}
.cap{color:var(--mut);font-size:12.5px;margin:8px 2px 2px}

/* generic cards / grid */
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.card{background:var(--panel);border:1px solid var(--bd);border-radius:12px;padding:18px}
.card h3{margin-top:0}
.card ul{margin:8px 0 0;padding-left:18px} .card li{margin:5px 0;color:#c7ccd4;font-size:13.6px}
.tag{display:inline-block;font-size:11px;font-weight:700;padding:2px 8px;border-radius:6px;margin-left:8px}
.tag.bear{background:rgba(246,70,93,.15);color:var(--red)}
.tag.neut{background:rgba(240,185,11,.13);color:var(--gold)}

/* tables */
table{width:100%;border-collapse:collapse;margin:10px 0;font-size:13.6px}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--bd)}
th{color:var(--mut);font-size:11px;text-transform:uppercase;letter-spacing:.07em;font-weight:600}
tbody tr:hover{background:var(--panel2)}
td.lvl{font-weight:700;font-variant-numeric:tabular-nums;white-space:nowrap}
.role{display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:7px;vertical-align:middle}
.r-res{background:var(--red)} .r-sup{background:var(--green)} .r-piv{background:var(--orange)} .r-dem{background:var(--teal)}

/* callout */
.callout{border-radius:12px;padding:16px 18px;margin:16px 0;border:1px solid}
.callout .ct{font-weight:700;margin-bottom:6px;display:flex;align-items:center;gap:8px}
.callout.warn{background:rgba(246,70,93,.07);border-color:rgba(246,70,93,.35)}
.callout.info{background:rgba(74,158,255,.07);border-color:rgba(74,158,255,.32)}
.callout.gold{background:rgba(240,185,11,.07);border-color:rgba(240,185,11,.32)}
.callout p{margin:6px 0 0;font-size:14px;color:#d4d9e0}

/* framework accordion */
details.rule{background:var(--panel);border:1px solid var(--bd);border-radius:12px;margin:10px 0;overflow:hidden}
details.rule>summary{cursor:pointer;padding:15px 18px;font-weight:700;list-style:none;display:flex;align-items:center;gap:12px}
details.rule>summary::-webkit-details-marker{display:none}
details.rule>summary .num{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;
  border-radius:7px;background:rgba(247,147,26,.14);color:var(--orange);font-size:13px;flex:0 0 auto}
details.rule>summary::after{content:"+";margin-left:auto;color:var(--mut);font-size:18px}
details.rule[open]>summary::after{content:"\2212"}
details.rule .body{padding:2px 20px 18px 56px;color:#c7ccd4;font-size:14px}
details.rule .body ul{padding-left:18px;margin:6px 0} details.rule .body li{margin:6px 0}

/* trade cards */
.trades{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px;margin-top:8px}
.trade{background:var(--panel);border:1px solid var(--bd);border-radius:14px;padding:16px;border-top:3px solid}
.trade.short{border-top-color:var(--red)} .trade.long{border-top-color:var(--green)}
.trade .tt{font-weight:700;font-size:14.5px}
.trade .horizon{font-size:11px;color:var(--mut);text-transform:uppercase;letter-spacing:.06em;margin-top:2px}
.row{display:flex;justify-content:space-between;gap:8px;padding:7px 0;border-bottom:1px dashed var(--bd);font-size:13px}
.row:last-child{border-bottom:none}
.row .k{color:var(--mut)} .row .v{font-weight:700;font-variant-numeric:tabular-nums;text-align:right}
.chipset{display:flex;flex-wrap:wrap;gap:6px;margin-top:4px}
.chip{font-size:11.5px;font-weight:700;padding:3px 8px;border-radius:6px;background:var(--panel2);border:1px solid var(--bd)}
.chip.g{color:var(--green)} .chip.r{color:var(--red)}

/* cycle map */
.zlegend{display:flex;gap:16px;flex-wrap:wrap;font-size:12px;color:var(--mut);margin:6px 2px 0}
.zlegend i{display:inline-block;width:13px;height:10px;border-radius:3px;margin-right:5px;vertical-align:middle;border:1px solid}
.cyc-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px;margin:6px 0 18px}
.kpi{background:var(--panel);border:1px solid var(--bd);border-radius:11px;padding:13px 15px}
.kpi .l{color:var(--mut);font-size:10.5px;text-transform:uppercase;letter-spacing:.07em}
.kpi .v{font-weight:700;font-size:17px;margin-top:3px;font-variant-numeric:tabular-nums}
table.ladder td.w{font-weight:700;color:var(--green)}
table.ladder tr.prim{background:rgba(34,211,238,.07)}
table.ladder tr.prim td:first-child{box-shadow:inset 3px 0 0 var(--teal)}
table.ladder .rg{font-weight:700;color:var(--teal)}
table.tgt td.sc{font-weight:700}
.sbar{position:relative;height:7px;border-radius:4px;background:var(--panel2);overflow:hidden;min-width:54px}
.sbar i{position:absolute;left:0;top:0;bottom:0;border-radius:4px}
.pill{display:inline-block;font-size:10.5px;font-weight:700;padding:2px 7px;border-radius:5px}
.pill.bear{background:rgba(246,70,93,.14);color:var(--red)} .pill.base{background:rgba(240,185,11,.14);color:var(--gold)} .pill.bull{background:rgba(14,203,129,.14);color:var(--green)}

/* code */
pre{background:#0a0d10;border:1px solid var(--bd);border-radius:10px;padding:14px 16px;overflow:auto;font-size:12.6px}
pre code{color:#c8d0da} .cm{color:var(--mut)} .st{color:var(--green)} .fn{color:var(--gold)}

footer{margin-top:54px;padding-top:22px;border-top:1px solid var(--bd);color:var(--mut);font-size:12.5px}
.disc{background:var(--panel);border:1px solid var(--bd);border-radius:10px;padding:12px 16px;margin-top:14px;font-size:12.5px;color:var(--mut)}
@media(max-width:880px){.grid2,.bias,.trades{grid-template-columns:1fr}}
</style>
</head>
<body>
<div class="wrap">

<header class="hero">
  <div class="kicker"><span class="btc-dot"></span>Bitcoin · BTC/USDT · Binance public data</div>
  <h1>Multi-Timeframe Analysis &amp; Trading Framework</h1>
  <div class="sub">As of <b id="asof"></b> (UTC) · monthly · weekly · daily · generated from <span class="mono">data-api.binance.vision</span> with no API key</div>
</header>

<div class="stats" id="stats"></div>

<div class="bias" id="bias"></div>

<section>
  <h2>Charts</h2>
  <p class="lead">Live candles with moving-average overlays and the key confluence levels marked. Hover for OHLC. Rendered from real Binance klines embedded in this file.</p>
  <div id="charts"></div>
</section>

<section>
  <h2>How the data is fetched (no API key)</h2>
  <p class="lead">Binance serves public market data with zero authentication through <span class="mono">data-api.binance.vision</span> (same schema as <span class="mono">api.binance.com</span>, but no geo-block). You only need a key for account/trading endpoints — never for charts.</p>
  <pre><code><span class="cm"># interval = 1M monthly | 1w weekly | 1d daily | 4h | 1h ...   limit <= 1000</span>
curl -s <span class="st">"https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&amp;interval=1M&amp;limit=120"</span>
curl -s <span class="st">"https://data-api.binance.vision/api/v3/ticker/price?symbol=BTCUSDT"</span>

<span class="cm"># each kline = [openTime, open, high, low, close, volume, closeTime, quoteVol, trades, ...]</span></code></pre>
  <p class="cap">Reproduce locally: <span class="mono">python3 btc_analyze.py</span> (indicators) · <span class="mono">python3 btc_report.py</span> (this HTML).</p>
</section>

<section>
  <h2>Deep analysis</h2>
  <p class="lead" id="anaIntro"></p>
  <div id="anaCards"></div>
  <h3>Confluence map (de-duplicated)</h3>
  <table>
    <thead><tr><th>Zone</th><th>Price</th><th>What stacks there</th><th>Role</th></tr></thead>
    <tbody id="anaConf"></tbody>
  </table>
  <div class="callout info" id="anaRegime"></div>
</section>

<section>
  <h2>The trading framework</h2>
  <p class="lead">A mechanical, top-down system that survived a two-pass adversarial red-team (risk-of-ruin + quant/overfitting). Click each rule to expand.</p>

  <div class="callout warn"><div class="ct">⛔ Rule 0 — The Golden Assumption</div>
    <p>Your stop is a market order at an unknown price the instant liquidity vanishes — and BTC removes liquidity exactly when it moves. <b>Plan for −2× to −3× your nominal stop per stopped trade</b> in a fast market. Size off the worst-case fill, not the stop price. Your "0.5% risk" is best-case; budget the real event at ~1–1.5%.</p></div>

  <details class="rule" open><summary><span class="num">1</span> Top-down MTF gate — Monthly=bias · Weekly=setup · Daily=trigger</summary>
    <div class="body">A-grade trade only when <b>≥2 of 3 timeframes align</b>. Today = M(bear-lean) + W(bear) + D(bear) → <b>shorts A-grade; longs counter-trend B-grade only.</b></div></details>
  <details class="rule"><summary><span class="num">2</span> Entry triggers — closed candle past the level, never anticipate</summary>
    <div class="body"><b>Confirmation gate (mandatory in this squeeze):</b> closed trigger candle + second-bar follow-through + volume &gt; 1.5× trailing-5-day avg AND &gt; prior day. A break on &lt;50% average volume is a trap.
      <ul><li><b>Short / breakdown:</b> daily close below 72,467 (confirmed by 72,512 failing) — daily horizon.</li>
      <li><b>Short / supply rejection</b> (cleaner R:R): bearish rejection candle into 75,332–77,258 — weekly horizon.</li>
      <li><b>Long / reclaim</b> (small): daily close above 74,191 on volume — enter <i>above</i> the trigger.</li>
      <li>No trade inside 73,724–74,191.</li></ul></div></details>
  <details class="rule"><summary><span class="num">3</span> Stops matched to horizon, buffered past the obvious level</summary>
    <div class="body">Scalp → ~1× daily ATR (1,833) past the pivot. Swing → structural, above 78,080 / SMA200 79,559. <b>Anti-stop-hunt:</b> use daily-close invalidations or buffer a full ATR past named pivots — a stop within 1 ATR of 74,191 / 72,467 will be swept in a 33%-volume tape. One invalidation per trade.</div></details>
  <details class="rule"><summary><span class="num">4</span> Volatility-based position sizing</summary>
    <div class="body"><span class="mono">Size = (Equity × Risk%) ÷ |Entry − Stop|</span>, <b>then halve it for slippage.</b> Confirmed-trend risk = 1.0% · today's coin-flip squeeze = 0.5% · deploy 50% of nominal until vol re-expands and confirms direction.</div></details>
  <details class="rule"><summary><span class="num">5</span> Staged profit-taking</summary>
    <div class="body">Scale out in thirds; stop to break-even after the first ≥1R scale; only ever tighten. Exit at market if price stalls 3 daily closes without progressing. "R:R ≥ 2" = to the first <i>meaningful</i> target.</div></details>
  <details class="rule"><summary><span class="num">6</span> Hard risk rules — the tail-risk fixes</summary>
    <div class="body"><ul>
      <li><b>One directional bet</b> — correlated setups collapse into one; combined short risk ≤ 0.5%. Don't run two shorts at full size.</li>
      <li><b>Portfolio kill-switch: −6% in any rolling 24h → flatten everything</b> (reduce-only market orders). Daily −2% / weekly −4% backstops. Max heat 2%.</li>
      <li><b>Leverage by liquidation distance, not margin</b> — liquidation ≥ 2× the stop away; cap at 2–3× in this coil.</li>
      <li><b>Weekend/illiquid:</b> halve size into Fri–Sun or hedge the tail; 33%-of-average volume is itself a gap-hazard flag.</li>
      <li><b>Bias flips:</b> Neutral on weekly close &gt;76,000 · Bullish &gt;82,850 · Confirmed bear &lt;68,409 then &lt;61,626 · macro dead on monthly close &lt;60,000.</li></ul></div></details>
  <details class="rule"><summary><span class="num">7</span> Pre-trade checklist — all YES to fire</summary>
    <div class="body">Direction allowed by monthly bias? → weekly location supports it? → daily candle closed past trigger + follow-through? → volume gate passed? → stop ATR matches horizon &amp; buffered? → size = risk ÷ worst-case stop, halved? → R:R ≥ 2 to first meaningful target? → only directional bet? → heat ≤ 2%? → single invalidation = stop? → liquidation ≥ 2× stop? → kill-switch set?</div></details>

  <h3>Today @ <span id="todayspot"></span> — concrete setups ($100k account)</h3>
  <p class="lead" id="todayIntro"></p>
  <div class="trades" id="trades"></div>
  <div class="callout gold" style="margin-top:16px" id="nettoday"></div>
</section>

<section>
  <h2>Next-cycle map — accumulation entry &amp; target</h2>
  <p class="lead">A longer-horizon overlay: where to <b>accumulate for the next halving cycle</b> (peak ~2029) and the realistic target band. Triangulated across 6 valuation methods (halving analog · 200W-SMA/Mayer · Fibonacci · power-law · diminishing-returns · regime-skeptic), then stress-tested by a bear and a bull red-team. The shaded bands on the monthly &amp; weekly charts above are these zones.</p>

  <div class="cyc-kpis" id="cyckpis"></div>

  <div class="callout warn"><div class="ct">⚠ The honest caveat first</div>
    <p>Cycle returns are <b>decaying hard</b>: top→top multiples ran 3.49× → 1.83× → a naive next-top projection of only <b>~$121k — below today's ATH</b>. The two bearish target branches carry ~40% combined weight. Plan for a <b>modest</b> new ATH; treat a euphoric blow-off as upside you let run, not as the thesis. Don't market-buy here — Mayer 0.93, price +19.6% above the 200W SMA: cheapness is incomplete.</p></div>

  <h3>Accumulation ladder <span style="color:var(--mut);font-weight:500;font-size:13px">— barbell: front block fills a shallow bear, gated reserve survives a deep one</span></h3>
  <table class="ladder"><thead><tr><th>Rung</th><th>Zone</th><th>Weight</th><th>Anchors / rationale</th><th>Order</th></tr></thead>
    <tbody id="ladderbody"></tbody></table>
  <p class="cap">Block structure: ~52% fills by <b>$62k</b>, 23% golden middle, <b>25% held below $54k</b> (12% strictly &lt; $45k). Gated tiers arm only on confirmed capitulation (Mayer &lt; 0.60, deeply negative funding, weekly RSI washout) — signal, not calendar.</p>

  <h3>Target — next cycle peak (~2029)</h3>
  <table class="tgt"><thead><tr><th>Scenario</th><th>Target</th><th>× ATH</th><th>Prob</th><th></th><th>When</th></tr></thead>
    <tbody id="tgtbody"></tbody></table>
  <p class="cap">Expected next top ≈ <b>$160k</b>. Cross-checks: decayed bottom→top 3.0× off ~$64k ≈ $192k; power-law 2029 fair ≈ $223k (bull only), −1σ ≈ $141k (base floor). I do <b>not</b> underwrite the power-law +1σ/+2σ ($354k/$561k) — those need a classic 4.8×+ cycle the data argues against.</p>

  <div class="grid2" style="margin-top:16px">
    <div class="card"><h3 style="color:var(--green)">Branch A — “it never dips”</h3>
      <ul>
        <li>If BTC reclaims/holds a weekly close above the 50W SMA <b>without</b> tagging the deep zones → deploy ~60% of stranded lower weight at-market in tranches (capture rises to ~81%).</li>
        <li>Chops &gt;2 quarters with no bottom signal → switch to scheduled at-market DCA on the front weight so the halving isn't met with an empty book.</li>
        <li><b>Don't</b> FOMO-chase above $84k (0.382 fib) with the deep tranches.</li>
      </ul></div>
    <div class="card"><h3 style="color:var(--red)">Branch B — “it breaks down”</h3>
      <ul>
        <li><b>First warning</b> — weekly close &lt; $69k (prior-ATH): pause adds above $66k, require signal-gates. Fires <i>before</i> the bulk deploys.</li>
        <li><b>Hard invalidation</b> — monthly close &lt; $54k: history-rhymes −72/−84% bear toward 0.786 fib ($39k). Stop the upper/middle ladder; hold the deep reserve for capitulation &lt; $45k only.</li>
        <li><b>Kill-switch</b> — sustained hold below $38–49k breaks the channel: stop accumulating, re-evaluate the 4-year-cycle premise.</li>
      </ul></div>
  </div>

  <div class="callout info" style="margin-top:16px"><div class="ct">↗ Exit — scale out in thirds</div>
    <p><b>First third at $118k</b> (prior-ATH retest — de-risk regardless of regime; prints even in the lower-high world). <b>Second third</b> in the $150k–$185k base zone. <b>Final third</b> trailed into $200k+. No leverage on a spot accumulation book; don't average below the $54k monthly-close invalidation.</p></div>
</section>

<footer>
  <div>Data: Binance public REST (<span class="mono">data-api.binance.vision</span>, no API key) · BTCUSDT · monthly/weekly/daily klines + spot ticker. Charts rendered locally from embedded data — fully offline.</div>
  <div class="disc">Risk note: technical analysis of supplied data, not financial advice. BTC trades 24/7 and can gap 10–50% with no liquidity — every "risk %" here is a best-case fill, and resting stops can be swept or jumped. Size for the worst case.</div>
</footer>

</div>

<script>
const DATA = __DATA__;

/* ---------- header stats + bias + deep-analysis + today (data-driven) ---------- */
(function(){
  document.getElementById('asof').textContent = DATA.asof;
  const f=n=>'$'+Math.round(n).toLocaleString('en-US');
  const sl=DATA.stat_levels||{};
  const stats=[
    ['Spot', f(DATA.spot), 'or'],
    ['All-time high', f(DATA.ath), ''],
    ['Drawdown from ATH', DATA.drawdown+'%', 'neg'],
    ['Cycle pivot', sl.pivot||'—', ''],
    ['Key floor', sl.floor||'—', ''],
    ['Major demand', sl.demand||'—', ''],
  ];
  document.getElementById('stats').innerHTML = stats.map(s=>
    `<div class="stat"><div class="lab">${s[0]}</div><div class="val ${s[2]} ${s[1].length>9?'sm':''}">${s[1]}</div></div>`).join('');
  document.getElementById('todayspot').textContent = f(DATA.spot);

  /* bias strip */
  document.getElementById('bias').innerHTML = (DATA.bias||[]).map(b=>
    `<div class="biasc"><div class="stripe ${b.state}"></div><div class="tf">${b.tf}</div>`+
    `<span class="badge ${b.state}">${b.label}</span><p>${b.text}</p></div>`).join('');

  /* deep analysis */
  const a=DATA.analysis||{};
  document.getElementById('anaIntro').innerHTML=a.intro_html||'';
  const cards=(a.cards||[]);
  const card=c=>`<div class="card"><h3>${c.title} <span class="tag ${c.tagc}">${c.tag}</span></h3>`+
    `<ul>${(c.bullets||[]).map(x=>`<li>${x}</li>`).join('')}</ul></div>`;
  const grid=cards.filter(c=>!c.full), full=cards.filter(c=>c.full);
  document.getElementById('anaCards').innerHTML=
    `<div class="grid2">${grid.map(card).join('')}</div>`+
    full.map(c=>`<div style="margin-top:16px">${card(c)}</div>`).join('');
  const rmap={piv:'r-piv',res:'r-res',sup:'r-sup',dem:'r-dem'};
  document.getElementById('anaConf').innerHTML=(a.confluence||[]).map(r=>
    `<tr><td><span class="role ${rmap[r.role]||'r-piv'}"></span>${r.zone}</td>`+
    `<td class="lvl">${r.price}</td><td>${r.stacks}</td><td>${r.note}</td></tr>`).join('');
  document.getElementById('anaRegime').innerHTML=
    `<div class="ct">⚖ Regime verdict</div><p>${a.regime_html||''}</p>`;

  /* today setups */
  const t=DATA.today||{};
  document.getElementById('todayIntro').innerHTML=t.intro_html||'';
  document.getElementById('trades').innerHTML=(t.setups||[]).map(s=>
    `<div class="trade ${s.cls}"><div class="tt">${s.title}</div><div class="horizon">${s.horizon}</div>`+
    (s.rows||[]).map(r=>`<div class="row"><span class="k">${r[0]}</span><span class="v">${r[1]}</span></div>`).join('')+
    `<div class="chipset">${(s.chips||[]).map(c=>`<span class="chip ${c[1]}">${c[0]}</span>`).join('')}</div></div>`).join('');
  document.getElementById('nettoday').innerHTML=`<div class="ct">▶ Net today</div><p>${t.net_html||''}</p>`;
})();

/* ---------- candlestick renderer (vanilla canvas) ---------- */
const MA_COLORS={'20':'#4a9eff','50':'#f0b90b','100':'#9b5de5','200':'#ff6b9d'};
const ROLE_COLORS={res:'#f6465d',sup:'#0ecb81',pivot:'#f7931a',dem:'#2dd4bf',entry:'#22d3ee',inval:'#ff5c8a'};
const ZONE_FILL={accum:'rgba(14,203,129,.15)',golden:'rgba(240,185,11,.17)',deep:'rgba(45,212,191,.14)'};
const ZONE_EDGE={accum:'#0ecb81',golden:'#f0b90b',deep:'#2dd4bf'};

function makeChart(container, frame, tf){
  const box=document.createElement('div'); box.className='chart-box';
  const cv=document.createElement('canvas');
  const tip=document.createElement('div'); tip.className='tip';
  box.appendChild(cv); box.appendChild(tip); container.appendChild(box);
  const ctx=cv.getContext('2d');
  let geo=null;

  function draw(){
    const dpr=window.devicePixelRatio||1;
    const cssW=cv.clientWidth, cssH=cv.clientHeight;
    cv.width=cssW*dpr; cv.height=cssH*dpr; ctx.setTransform(dpr,0,0,dpr,0,0);
    ctx.clearRect(0,0,cssW,cssH);
    const C=frame.candles;
    const M={l:6,r:74,t:12,b:22};
    const W=cssW-M.l-M.r, H=cssH-M.t-M.b;
    const volH=H*0.15, gap=6, priceH=H-volH-gap;
    const pTop=M.t, pBot=M.t+priceH, vTop=pBot+gap, vBot=pBot+gap+volH;
    let lo=Infinity,hi=-Infinity,maxV=0;
    for(const k of C){ if(k[3]<lo)lo=k[3]; if(k[2]>hi)hi=k[2]; if(k[5]>maxV)maxV=k[5]; }
    const pad=(hi-lo)*0.04; lo-=pad; hi+=pad;
    const n=C.length, cw=W/n;
    const x=i=>M.l+(i+0.5)*cw;
    const y=p=>pTop+(hi-p)/(hi-lo)*priceH;
    geo={x,y,cw,n,M,pTop,pBot,C};

    /* grid + price axis */
    ctx.font='11px ui-monospace,Menlo,monospace'; ctx.textBaseline='middle';
    const ticks=6;
    for(let i=0;i<=ticks;i++){
      const p=lo+(hi-lo)*i/ticks, yy=y(p);
      ctx.strokeStyle='#1f252c'; ctx.lineWidth=1;
      ctx.beginPath(); ctx.moveTo(M.l,yy); ctx.lineTo(M.l+W,yy); ctx.stroke();
      ctx.fillStyle='#5b6470'; ctx.textAlign='left';
      ctx.fillText((p/1000).toFixed(1)+'k', M.l+W+6, yy);
    }
    /* accumulation zone bands (next-cycle map) */
    if(frame.zones){
      ctx.font='10px ui-monospace,Menlo,monospace';
      for(const z of frame.zones){
        const yhi=Math.max(pTop,Math.min(pBot,y(z.high)));
        const ylo=Math.max(pTop,Math.min(pBot,y(z.low)));
        if(ylo<=pTop||yhi>=pBot) {} // partly off-range still drawn via clamp
        ctx.fillStyle=ZONE_FILL[z.role]||'rgba(255,255,255,.06)';
        ctx.fillRect(M.l,yhi,W,ylo-yhi);
        ctx.strokeStyle=ZONE_EDGE[z.role]||'#888'; ctx.globalAlpha=.5; ctx.lineWidth=1;
        ctx.setLineDash([3,3]);
        ctx.beginPath(); ctx.moveTo(M.l,yhi); ctx.lineTo(M.l+W,yhi); ctx.stroke();
        ctx.beginPath(); ctx.moveTo(M.l,ylo); ctx.lineTo(M.l+W,ylo); ctx.stroke();
        ctx.setLineDash([]); ctx.globalAlpha=1;
        if(ylo-yhi>13){ ctx.textAlign='left';
          const tw=ctx.measureText(z.label).width;
          ctx.fillStyle='rgba(11,14,17,.72)'; ctx.fillRect(M.l+4,(yhi+ylo)/2-7,tw+8,14);
          ctx.fillStyle=ZONE_EDGE[z.role]||'#888'; ctx.fillText(z.label, M.l+8, (yhi+ylo)/2); }
      }
    }
    /* volume */
    for(let i=0;i<n;i++){
      const k=C[i], up=k[4]>=k[1];
      const h=maxV?(k[5]/maxV)*volH:0;
      ctx.fillStyle=up?'rgba(14,203,129,.32)':'rgba(246,70,93,.32)';
      ctx.fillRect(x(i)-cw*0.35, vBot-h, cw*0.7, h);
    }
    /* MA overlays */
    for(const key of Object.keys(frame.ma)){
      const ser=frame.ma[key]; let started=false;
      ctx.strokeStyle=MA_COLORS[key]||'#888'; ctx.lineWidth=1.4; ctx.beginPath();
      for(let i=0;i<n;i++){ const v=ser[i]; if(v==null){started=false;continue;}
        const px=x(i),py=y(v); if(!started){ctx.moveTo(px,py);started=true;} else ctx.lineTo(px,py);}
      ctx.stroke();
    }
    /* candles */
    const bw=Math.max(1,cw*0.62);
    for(let i=0;i<n;i++){
      const k=C[i], up=k[4]>=k[1], col=up?'#0ecb81':'#f6465d';
      const px=x(i);
      ctx.strokeStyle=col; ctx.lineWidth=1;
      ctx.beginPath(); ctx.moveTo(px,y(k[2])); ctx.lineTo(px,y(k[3])); ctx.stroke();
      const yo=y(k[1]),yc=y(k[4]); const top=Math.min(yo,yc); let hgt=Math.abs(yc-yo);
      if(hgt<1)hgt=1; ctx.fillStyle=col; ctx.fillRect(px-bw/2,top,bw,hgt);
    }
    /* key levels */
    ctx.setLineDash([4,4]); ctx.font='10px ui-monospace,Menlo,monospace';
    for(const lv of frame.levels){
      if(lv.price<lo||lv.price>hi)continue;
      const yy=y(lv.price), c=ROLE_COLORS[lv.role]||'#888';
      ctx.strokeStyle=c; ctx.globalAlpha=.65; ctx.lineWidth=1;
      ctx.beginPath(); ctx.moveTo(M.l,yy); ctx.lineTo(M.l+W,yy); ctx.stroke();
      ctx.globalAlpha=1; ctx.fillStyle=c; ctx.textAlign='left';
      ctx.fillText(lv.label, M.l+4, yy-5);
    }
    ctx.setLineDash([]);
    /* spot line */
    if(DATA.spot>=lo&&DATA.spot<=hi){
      const yy=y(DATA.spot);
      ctx.strokeStyle='#f7931a'; ctx.lineWidth=1.3; ctx.setLineDash([2,2]);
      ctx.beginPath(); ctx.moveTo(M.l,yy); ctx.lineTo(M.l+W,yy); ctx.stroke(); ctx.setLineDash([]);
      ctx.fillStyle='#f7931a'; ctx.fillRect(M.l+W,yy-8,M.r-6,16);
      ctx.fillStyle='#0b0e11'; ctx.textAlign='left'; ctx.font='bold 11px ui-monospace,monospace';
      ctx.fillText((DATA.spot/1000).toFixed(1)+'k', M.l+W+6, yy);
    }
    /* date axis */
    ctx.fillStyle='#5b6470'; ctx.font='10px ui-monospace,monospace'; ctx.textAlign='center';
    const labelN=Math.min(6,n), step=Math.floor(n/labelN);
    for(let i=0;i<n;i+=step){
      const d=new Date(C[i][0]);
      const s=tf==='monthly'? d.toLocaleString('en',{month:'short',year:'2-digit'})
                            : d.toLocaleString('en',{month:'short',day:'numeric'});
      ctx.fillText(s, x(i), vBot+12);
    }
  }

  cv.addEventListener('mousemove',e=>{
    if(!geo)return; const r=cv.getBoundingClientRect();
    const mx=e.clientX-r.left;
    let i=Math.floor((mx-geo.M.l)/geo.cw);
    if(i<0||i>=geo.n){tip.style.opacity=0;return;}
    const k=geo.C[i], up=k[4]>=k[1], ch=((k[4]-k[1])/k[1]*100);
    const d=new Date(k[0]);
    const ds=tf==='monthly'?d.toLocaleString('en',{month:'short',year:'numeric'})
                           :d.toLocaleString('en',{month:'short',day:'numeric',year:'2-digit'});
    tip.innerHTML=`<b>${ds}</b>  O ${k[1].toFixed(0)} H ${k[2].toFixed(0)} L ${k[3].toFixed(0)} `+
      `C ${k[4].toFixed(0)} <span style="color:${up?'#0ecb81':'#f6465d'}">${ch>=0?'+':''}${ch.toFixed(2)}%</span>`;
    tip.style.left=Math.min(Math.max(geo.x(i),70),r.width-70)+'px';
    tip.style.top='6px'; tip.style.opacity=1;
  });
  cv.addEventListener('mouseleave',()=>tip.style.opacity=0);

  return draw;
}

(function(){
  const host=document.getElementById('charts');
  const defs=[
    ['monthly','BTC/USDT · Monthly','last 60 months · SMA 20 / 50 / 100'],
    ['weekly','BTC/USDT · Weekly','last 120 weeks · SMA 20 / 50 / 200'],
    ['daily','BTC/USDT · Daily','last 180 days · SMA 20 / 50 / 200'],
  ];
  const draws=[];
  for(const [key,title,sub] of defs){
    const panel=document.createElement('div'); panel.className='chart-panel';
    const head=document.createElement('div'); head.className='chart-head';
    const maKeys=Object.keys(DATA.frames[key].ma);
    let leg=maKeys.map(k=>`<span><i style="background:${MA_COLORS[k]}"></i>SMA${k}</span>`).join('')
      +`<span><i style="background:#f7931a"></i>spot</span>`;
    if(DATA.frames[key].zones) leg+=`<span><i style="width:12px;height:9px;border-radius:2px;background:rgba(14,203,129,.35)"></i>accum zones</span>`;
    head.innerHTML=`<div class="chart-title">${title}<small>${sub}</small></div><div class="legend">${leg}</div>`;
    panel.appendChild(head);
    const cc=document.createElement('div'); panel.appendChild(cc); host.appendChild(panel);
    draws.push(makeChart(cc, DATA.frames[key], key));
  }
  function redraw(){ draws.forEach(d=>d()); }
  redraw();
  let t; window.addEventListener('resize',()=>{clearTimeout(t);t=setTimeout(redraw,120);});
})();

/* ---------- next-cycle map tables ---------- */
(function(){
  const c=DATA.cycle; if(!c)return;
  const kpis=[
    ['Primary entry', c.primary],['Blended avg', c.avg],
    ['Invalidation', c.invalidation],['Accum window', c.window],['EV next top', c.ev_target],
  ];
  document.getElementById('cyckpis').innerHTML=kpis.map(k=>
    `<div class="kpi"><div class="l">${k[0]}</div><div class="v">${k[1]}</div></div>`).join('');

  document.getElementById('ladderbody').innerHTML=c.ladder.map((r,i)=>
    `<tr class="${i===c.primary_row?'prim':''}"><td class="rg">${r[0]}${i===c.primary_row?' ★':''}</td>`+
    `<td class="lvl">${r[1]}</td><td class="w">${r[2]}</td><td>${r[3]}</td><td>${r[4]}</td></tr>`).join('');

  const probW={'~20%':20,'~22%':22,'~38%':38};
  document.getElementById('tgtbody').innerHTML=c.targets.map(r=>{
    const col=r[5]==='bull'?'var(--green)':r[5]==='base'?'var(--gold)':'var(--red)';
    const pw=parseInt(r[3].replace(/[^0-9]/g,''))||10;
    return `<tr><td class="sc"><span class="pill ${r[5]}">${r[5].toUpperCase()}</span> ${r[0]}</td>`+
      `<td class="lvl" style="color:${col}">${r[1]}</td><td>${r[2]}</td><td>${r[3]}</td>`+
      `<td><div class="sbar"><i style="width:${pw*2.2}%;background:${col}"></i></div></td><td>${r[4]}</td></tr>`;
  }).join('');
})();
</script>
</body>
</html>
"""

out = HTML.replace("__DATA__", json.dumps(payload, separators=(",", ":")))
for _name in ("btc_report.html", "index.html"):  # index.html = GitHub Pages entry
    with open(os.path.join(BASE_DIR, _name), "w") as f:
        f.write(out)
print(f"Wrote btc_report.html + index.html  ({len(out):,} bytes)  spot=${payload['spot']:,.0f}  "
      f"candles M/W/D = {len(payload['frames']['monthly']['candles'])}/"
      f"{len(payload['frames']['weekly']['candles'])}/{len(payload['frames']['daily']['candles'])}")
