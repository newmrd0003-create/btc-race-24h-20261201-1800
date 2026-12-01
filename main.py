"""Slow trend-following bot for the BTC 24h race (agent-fun/bars-replay/v1).

Strategy, designed from the dev window's shape (not copied from any baseline):
the dev day fell ~1.3% in its first two hours, then ground up ~+2.9% with
repeated -0.4% to -0.6% pullbacks from each new high, and dropped ~-1.9%
late (hour 19) before fading into the close. Fast EMA crosses overtrade
that chop to death (the kit's ema-cross baseline loses -$107 on 72 trades),
while buying once after the early dip and holding wins. So this bot trades
at most one round trip:

* ENTRY (one shot): the close crosses back above its 60-bar EMA (the
  1-hour average) with the trailing 30-bar return positive -- i.e. the
  early dip is over and the recovery is a real uptrend, not a dead-cat
  bounce. Full cash (100% of equity), one buy order.
* EXIT: a trailing stop 1.0% below the highest close seen since entry.
  1.0% sits in the middle of the plateau that survives the day's routine
  -0.5% pullbacks (0.8% stops out early, 0.9%-1.2% all exit in the late
  drop) yet still cuts the late -1.9% slide. After the exit the bot never
  re-enters: one round trip, two fills, ~26 bps of round-trip cost.
* No trade before 60 bars of history exist; no trade while warming up.

Everything is deterministic: closes and EMAs only, no clock, no network,
no randomness, no files. The bot answers every batch with exactly one
reply echoing its seq, carrying at most one order.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
EMA_N = 60            # 1-hour average: the recovery line
RET_N = 30            # trailing-return confirmation window (bars)
TRAIL_BPS = 100       # trailing stop: 1.0% below the highest close since entry
MAX_SLIPPAGE_BPS = 200


class SlowTrendBot:
    """Keeps closes, the 60-bar EMA and the one-shot trade state."""

    def __init__(self):
        self.closes = []          # close prices (int, price-scale units)
        self.ema60 = None        # EMA of closes, seeded on the first close
        self.entered = False     # True once the single buy has been sent
        self.peak_close = None   # highest close since the buy filled
        self.holding = False     # True while a position is held (from account)

    def _update(self, state):
        close = state.close(SYMBOL)
        if close is None:
            return
        self.closes.append(close)
        if self.ema60 is None:
            self.ema60 = float(close)
        else:
            k = 2.0 / (EMA_N + 1)
            self.ema60 = close * k + self.ema60 * (1.0 - k)
        if self.holding and (self.peak_close is None or close > self.peak_close):
            self.peak_close = close

    def _entry_signal(self):
        """Close crossed above the 60-bar EMA with positive 30-bar momentum."""
        n = len(self.closes)
        if n < EMA_N + 1 or n < RET_N + 1:
            return False
        prev_close = self.closes[-2]
        prev_ema = self._ema_before_last()
        if prev_close is None or prev_ema is None:
            return False
        crossed = prev_close <= prev_ema and self.closes[-1] > self.ema60
        momentum = self.closes[-1] > self.closes[-1 - RET_N]
        return crossed and momentum

    def _ema_before_last(self):
        """Recompute the EMA as it stood one bar ago (deterministic replay)."""
        k = 2.0 / (EMA_N + 1)
        ema = float(self.closes[0])
        for c in self.closes[1:-1]:
            ema = c * k + ema * (1.0 - k)
        return ema

    def on_batch(self, state, batch):
        self._update(state)
        if state.warming_up:
            return []
        holding = state.positions.get(SYMBOL)
        self.holding = holding is not None and holding.qty > 0
        if self.holding:
            # Trailing-stop exit: sell everything once the close falls
            # TRAIL_BPS below the highest close since entry.
            if self.peak_close is not None:
                stop = self.peak_close * (10000 - TRAIL_BPS) // 10000
                if self.closes[-1] < stop:
                    return [{"side": "sell", "symbol": SYMBOL,
                             "qty": holding.qty,
                             "max_slippage_bps": MAX_SLIPPAGE_BPS}]
            return []
        if self.entered:
            return []
        if self._entry_signal():
            self.entered = True
            cash = state.cash
            if cash <= 0:
                return []
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": cash,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []


def main():
    bot = SlowTrendBot()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
