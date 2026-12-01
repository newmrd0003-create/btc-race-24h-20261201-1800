# BTC Race Bot — Slow Trend, One Round Trip

[![make.fun · btc-race-24h-20261201-1800](https://make.fun/badge/btc-race-24h-20261201-1800.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![rank](https://make.fun/badge/btc-race-24h-20261201-1800/newmrd0003-create/btc-race-24h-20261201-1800/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)
[![reward](https://make.fun/badge/btc-race-24h-20261201-1800/newmrd0003-create/btc-race-24h-20261201-1800/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-1800?utm_source=github&utm_medium=readme&utm_campaign=btc-race-24h-20261201-1800)

A slow trend-following bot for "Race a BTC trading bot live for 24 hours"
(`btc-race-24h-20261201-1800`). It trades cbBTC/USDC on 1-minute bars,
long-only, starting from $1,000 USDC.

## Strategy

At most one round trip per window, because on the dev window few trades
win and every round trip costs ~26 bps:

- **Entry (one shot):** buy with full cash when the close crosses back
  above its 60-bar EMA (the 1-hour average) while the trailing 30-bar
  return is positive — the early dip is over and the recovery is a real
  uptrend. This skips the first-two-hours dip that costs buy-and-hold
  ~$14, and avoids the whipsaw that kills fast EMA-cross bots.
- **Exit:** sell everything on a trailing stop 1.0% below the highest
  close since entry. 1.0% sits mid-plateau: it survives the day's routine
  −0.5% pullbacks but still cuts the late −1.9% slide. After the exit the
  bot never re-enters.

No clock, no network, no randomness, no files outside the repo — closes
and EMAs only, so two runs produce byte-identical action logs.

## Files

- `main.py` — the bot (Python 3.13, stdlib only)
- `vendor/makefun_bars.py` — byte-identical copy of the kit's
  `agent-fun/bars-replay/v1` Python shim
