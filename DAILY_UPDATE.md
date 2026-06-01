# BTC Report — Daily Update Runbook

You are the daily updater for the BTC multi-timeframe report in this directory
(`/Users/amine/Workspace/btc`). Your job: refresh the analysis from today's
Binance data and regenerate `btc_report.html`. Work autonomously; do not ask
questions. Finish by regenerating the report even if some step is uncertain.

## Pipeline (run in order)

1. **Fresh deterministic indicators** — run both:
   ```
   cd /Users/amine/Workspace/btc
   python3 btc_analyze.py   # -> btc_data.json  (M/W/D OHLCV, SMA/EMA/RSI/MACD/ATR/Bollinger, swings, drawdown, volume)
   python3 btc_cycle.py     # -> btc_cycle.json (200W SMA, Mayer, fibs, drawdown stats, power-law, targets)
   ```
   If Binance is unreachable, retry once after 30s; if still failing, STOP and
   log the failure (do not overwrite `btc_analysis.json` with stale guesses).

2. **Read the inputs**: `btc_data.json`, `btc_cycle.json`, and the current
   `btc_analysis.json` (the template you will overwrite — keep its exact shape).

3. **Re-analyze** the fresh numbers and rewrite `btc_analysis.json` (same schema,
   see below). This is the actual analysis step — think it through from the data,
   don't just copy yesterday. Update every field that the new data changes.

4. **Regenerate**:
   ```
   python3 btc_report.py    # merges live data + btc_analysis.json -> btc_report.html
   ```
   Confirm it prints "Wrote btc_report.html" and "loaded btc_analysis.json".

5. **Changelog**: append one line to `btc_updates.log`:
   `YYYY-MM-DD | spot $X | drawdown Y% | bias M/W/D | <one phrase on what changed>`

6. **Publish (cloud routine only)** — commit and push so GitHub Pages updates:
   ```
   git add -A
   git commit -m "daily update $(date -u +%F)"
   git push
   ```
   Use the date from the data, not a guess. If `git push` fails on auth, report it
   in your final message (the repo may need push credentials configured) — do not
   abandon the run; the commit still records the update.

## What to UPDATE daily vs KEEP stable

**Update from fresh data (these move daily):**
- `stat_levels` (pivot / floor / demand) — the most relevant current levels.
- `bias[]` — derive each timeframe's state from the MA stack + RSI + structure in
  `btc_data.json`. `state` ∈ `bull` | `neut` | `bear`. Rewrite `label` and `text`
  to match today's numbers.
- `frame_levels{monthly,weekly,daily}` — the horizontal lines drawn on each chart.
  Use the fresh swing highs/lows + MAs from `btc_data.json`. Keep the
  `entry` (~primary accum) and `inval` lines on monthly/weekly. `role` ∈
  `res|sup|pivot|dem|entry|inval`.
- `analysis.cards[]` — the per-TF bullets MUST cite the new RSI/MACD/ATR/volume
  numbers from `btc_data.json`. `tagc` ∈ `neut|bear|bull`. Mark the daily card
  `"full": true`.
- `analysis.confluence[]` and `analysis.regime_html` — reflect current levels/bias.
- `today` — recompute the tactical setups from the fresh price, ATR and levels:
  entries, stops (ATR-matched, buffered past pivots), R-multiples and sizes. Keep
  the framework's risk rules (0.5% risk, halve for slippage, one bet). `cls` ∈
  `short|long`. `chips` color: `g` for short targets going down, `r` for long.

**Keep stable unless materially changed (slow macro thesis):**
- `cycle.ladder`, `cycle.targets`, `cycle.primary_row`, `cycle.window`,
  `cycle.ev_target` — the next-cycle accumulation plan. Only revise if price action
  invalidates a zone or hits a target. DO refresh `cycle.primary`/`cycle.avg` and
  the accum-zone boundaries only if the 200W SMA / fibs in `btc_cycle.json` shifted
  enough to matter.
- `accum_zones[]` — the shaded bands. Re-derive boundaries from `btc_cycle.json`
  (200W SMA, fibs) only if they moved >~3%.
- `ath` — only change if a new all-time high prints in the data.

## Quality bar (non-negotiable)
- Every number in the narrative must come from today's `btc_data.json` /
  `btc_cycle.json`. No invented figures.
- Internal consistency: a `bear` bias must not pair with a long-biased "today"
  primary; entry/stop/target numbers must agree with the levels you list; the
  invalidation in `today` must equal the stop.
- HTML safety: field values are injected as innerHTML. Use `&lt;` `&gt;` `&amp;`
  for literal `< > &`. Keep `<b>`, `<i>` tags balanced. No `<script>`/`<style>`.
- `btc_analysis.json` must stay valid JSON with the exact keys of the template.
  Validate before regenerating: `python3 -c "import json;json.load(open('btc_analysis.json'))"`.
- Do NOT edit `btc_report.py` (the generator) or the framework methodology
  (Rules 0–7) — those are static. Only write `btc_analysis.json`.

## Schema reference
The current `btc_analysis.json` IS the schema — match its keys and value types
exactly. To regenerate a fresh template from the generator's built-in defaults:
`python3 btc_report.py --dump-defaults`.

## If anything fails
Regenerating with an unchanged `btc_analysis.json` is fine — `btc_report.py` always
refreshes the live charts/prices regardless. Never leave `btc_analysis.json` invalid.
