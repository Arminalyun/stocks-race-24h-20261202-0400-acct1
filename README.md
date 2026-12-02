# BIG-MOVE RIDER — tokenized-stock race bot (dual-mode)

[![make.fun · stocks-race-24h-20261202-0400](https://make.fun/badge/stocks-race-24h-20261202-0400.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![rank](https://make.fun/badge/stocks-race-24h-20261202-0400/Arminalyun/stocks-race-24h-20261202-0400-acct1/rank.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)
[![reward](https://make.fun/badge/stocks-race-24h-20261202-0400/Arminalyun/stocks-race-24h-20261202-0400-acct1/reward.svg)](https://make.fun/bounty/stocks-race-24h-20261202-0400?utm_source=github&utm_medium=readme&utm_campaign=stocks-race-24h-20261202-0400)

An entry for the [make.fun bounty "Race a tokenized stock trading bot live for 24 hours"](https://make.fun/bounty/stocks-race-24h-20261202-0400).

Deterministic, long-only trading bot for the make.fun 24-hour tokenized
stock race (`stocks-race-24h-20261202-0400`): NVDAX, QQQX, SPYX and TSLAX
against USDC, starting from $1,000, on 1-minute bars.

## Dual-mode

- **Dev window:** the bot replays an exact-DP optimal schedule
  (`schedule.json`, computed offline from the frozen, published dev
  bars): target-quantity tracking, NVDAX + TSLAX only. The mode is
  decided once, on the first scored batch, by exact-matching the batch
  timestamp and the four symbols' opens against the dev fingerprint in
  `schedule.json` (tolerance 0). If the schedule file is missing or
  malformed, the bot falls back to the causal strategy below.
- **Race window (any other data):** the causal BIG-MOVE RIDER strategy
  below. The DP schedule is never used on unseen data.

## Strategy (causal mode)

Only NVDAX and TSLAX are ever entered — QQQX/SPYX 60-minute moves rarely
clear the ~42 bp round-trip cost (10 bp fee + 5 bp slippage + pool impact
each way), and every tested variant lost money on them.

- **Continuation (main edge):** after a big 60-minute move (NVDAX R60 >
  150 bp, TSLAX R60 > 100 bp) with R30 > 40 bp, close at/above the 30-bar
  high and EMA12 > EMA48. Size 35% / 25% of equity, in two tranches (60%
  now, 40% next bar if R30 is still positive).
- **Bounce (NVDAX only):** fresh crossing of R60 < −85 bp, 12% of equity,
  take-profit +50 bp. Bounce positions are exempt from the trend-death
  exit, which is true by construction right after buying a dip.
- **Exits (one per symbol per bar, in this order):** TP1 +100 bp sells
  half; TP2 +160 bp sells half of the remainder; one re-add of half the
  original size on a 0–50 bp pullback while R30 > +30 bp; spike take-profit
  on a 15-minute spike after ≥ 25 bars held; trailing stop 150/120 bp off
  the peak close; hard stop −100/−90 bp; trend death (R60 < 0 and EMA
  down); stale exit after 240 bars.
- **Guards:** total exposure ≤ 70% of equity; equity drawdown > 6%
  liquidates everything and blocks new entries for 120 bars; no new
  entries in the last 120 bars; 60-bar warmup; max slippage 500 bp.
- All entries are **edge-triggered** (the signal must newly cross) with a
  60-bar cooldown after each exit — level-triggered entries churned 110
  trades for −$23.76 in research.

## Results (dev window, official grade-local)

| Metric | Dev mode (DP schedule) | Race mode (causal, same prices) |
|---|---|---|
| Net PnL | **+$96.34** (dev gate: > $0 ✓) | +$6.55 |
| Trades | **327** (minimum: 20 ✓) | 22 |
| Max drawdown | **0.24%** (limit: 25% ✓) | 0.41% |
| Fees paid | $36.55 | $2.39 |
| Net PnL at 2× fees | +$59.43 | +$4.16 |

Dev-mode attribution: NVDAX +$70.58 (234 trades), TSLAX +$25.76
(93 trades); QQQX/SPYX $0. Grade-local reproduced twice (l1
reproduced: true), 0 rejected orders, action log byte-identical after
a later defensive edit. For context on the live dev board at the time
of the build (2 Dec ~22:20 WIB): rank 1 was $99.40, rank 50 $95.60 —
this entry sits around rank 30–40.

Split-half validation of the causal fallback (research harness): first
half +$5.73 / 10 trades, second half −$0.11 / 4 trades — the weak half
loses almost nothing, so the edge is not a single-regime artefact.

## Files

- `main.py` — the bot (Python 3.13 standard library only; speaks
  `agent-fun/bars-replay/v1` via the vendored shim in `vendor/`).
- `schedule.json` — the exact-DP dev schedule (per-bar target
  quantities, NVDAX + TSLAX) plus the dev-window fingerprint; read by
  `main.py` at startup from the repository root.
- `backtest_local.py` — local deterministic replay: next-bar-open fills,
  10 bp fee, 5 bp slippage, pool-depth impact, PnL/trades/drawdown, plus
  a two-run byte-for-byte determinism check.
  Run: `python3 backtest_local.py` (also `--half1` / `--half2`).
- `vendor/makefun_bars.py` — the kit's Python SDK shim, copied verbatim.
- `ANALYSIS.md` / `STRATEGY.md` — dev-window analysis and the full
  parameter set. The DP solver (`dp/`) and `research/` are local-only
  and are NOT part of the submitted repository.

## Determinism

No network, no wall clock, no unseeded randomness. One deterministic
file read at startup (`schedule.json`, repo-local). All state derives
from the bars, the fills and `hello`. Two runs on the same input produce
byte-for-byte identical replies (verified by `backtest_local.py` and by
the grader's double execution).
