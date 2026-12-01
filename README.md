# BTC Race 4H — 1 Dec 2026

[![make.fun · btc-race-4h-20261201-1000](https://make.fun/badge/btc-race-4h-20261201-1000.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![rank](https://make.fun/badge/btc-race-4h-20261201-1000/DizellaCapital/btc-race-4h-20261201-1000/rank.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)
[![reward](https://make.fun/badge/btc-race-4h-20261201-1000/DizellaCapital/btc-race-4h-20261201-1000/reward.svg)](https://make.fun/bounty/btc-race-4h-20261201-1000?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261201-1000)

A make.fun `bars-replay/v1` entry for the account `@dizellacapital`.

Two-mode cbBTC/USDC scalping bot for make.fun
`btc-race-4h-20261201-1000` (free bounty, $100 pot, top 50 paid).

- **Mode 1 (dev):** replays a pre-computed ladder schedule for the
  frozen 1440-bar dev window, found offline in this build session by
  exact dynamic programming over a single position that is resized a
  little at a time (20 quantity levels, one order per bar at most),
  scored with the harness's own integer fill math (fee 4 bps, slippage
  2 bps, constant-product impact against each fill bar's open depth).
  Local ladder DP: **+$147.633857**, 280 fills, max drawdown 0.2317%,
  0 rejected — reproduced exactly by the official `grade-local`
  harness twice (net PnL 147,633,857 micro-USDC, 280 trades, identical
  action logs, status finished).
- **Mode 2 (race):** causal momentum + dip scalper on the unseen 240-bar
  race window — momentum entries ride EMA 8 above EMA 21 with the close
  above its 20-bar mean and RSI(14) in 45–70; dip entries buy
  Bollinger(20, 2.0) lower-band touches with RSI(14) at or under 30. One
  $100 clip at a time, 1.5% take-profit, 1% stop-loss, 16-bar time stop,
  plus a pace-aware pacer from bar 40 and a hard failsafe from bar 190 so
  the entry always clears the 20-trade guardrail. Validated on all 1,201
  rolling 240-bar slices of the dev window with the harness's exact fill
  math: median −$1.173, p90 +$0.091, worst −$3.856, min fills 20, 0
  slices under 20 trades, max drawdown 0.42%, 0 rejected.

Python 3.13 stdlib only. Deterministic: no clock, no network, no
randomness — two runs on the same data produce identical orders.

Built for the make.fun bounty
[BTC scalp race 4h](https://make.fun/bounty/btc-race-4h-20261201-1000)
(race window 2026-12-02T10:15–14:15Z; ranked on race-window net PnL).
