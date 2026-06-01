# BTC Multi-Timeframe Report

A self-contained Bitcoin (BTCUSDT) analysis report — monthly/weekly/daily
candlestick charts, a multi-timeframe trading framework, and a next-cycle
accumulation map — built entirely from **Binance public data (no API key)**.

**Live report:** see the GitHub Pages URL in the repo's *About* / *Pages* settings.

## What's here
| File | Role |
|---|---|
| `btc_report.html` / `index.html` | the generated report (open in any browser) |
| `btc_report.py` | generator — fetches live Binance data + merges `btc_analysis.json` → HTML |
| `btc_analysis.json` | the narrative/levels content (what the daily re-analysis rewrites) |
| `btc_analyze.py` | computes indicators (SMA/EMA/RSI/MACD/ATR/Bollinger/swings) → `btc_data.json` |
| `btc_cycle.py` | cycle analytics (200W SMA, Mayer, fibs, power-law, targets) → `btc_cycle.json` |
| `btc_chart.py` | terminal ASCII charts |
| `DAILY_UPDATE.md` | runbook the daily cloud routine follows |
| `btc_updates.log` | one line per daily update |

## Regenerate locally
```bash
python3 btc_analyze.py && python3 btc_cycle.py && python3 btc_report.py
```

## Daily updates
A scheduled Claude Code cloud routine runs `DAILY_UPDATE.md` every day: it pulls
fresh Binance data, re-analyzes, rewrites `btc_analysis.json`, regenerates the
report, and commits it back here — so the Pages URL stays current.

## Data source
`https://data-api.binance.vision` — Binance's public market-data mirror (no auth,
no geo-block). Only `/klines` and `/ticker` endpoints are used.

---
*Technical analysis, not financial advice.*
