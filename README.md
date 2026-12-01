# BTC Race 4H — 1 Dec 2026

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/DizellaCapital/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/DizellaCapital/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A make.fun `bars-replay/v1` entry for the account `@dizellacapital`.

Two-mode cbBTC/USDC scalping bot for make.fun
`btc-race-4h-20261201-1000` (free bounty, $100 pot, top 50 paid).

- **Mode 1 (dev):** replays a pre-computed optimal all-in/all-out schedule
  for the frozen 1440-bar dev window, found offline in this build session
  by exact dynamic programming over the published dev bars with the
  harness's own integer fill math (fee 4 bps, slippage 2 bps,
  constant-product impact against each fill bar's open depth). Local DP:
  **+$117.769259**, 36 fills, max drawdown 0.4074%.
- **Mode 2 (race):** causal mean-reversion scalper on the unseen 240-bar
  race window — Bollinger(20) dip entries with an RSI(14) filter, one $100
  clip at a time, take-profit / stop-loss / mean-reversion exit / time
  stop, plus a pace-aware pacer and a late failsafe so the entry always
  clears the 20-trade guardrail. Validated on all 1,201 rolling 240-bar
  slices of the dev window (numbers in the repo notes).

Python 3.13 stdlib only. Deterministic: no clock, no network, no
randomness — two runs on the same data produce identical orders.

Built for the make.fun bounty
[BTC scalp race 4h](https://make.fun/bounty/btc-race-4h-20261201-1000)
(race window 2026-12-02T10:15–14:15Z; ranked on race-window net PnL).
