"""SliceHold-24h — a 1-minute cbBTC bot for the make.fun 24-hour BTC race.

What the dev window (1,440 one-minute bars, 30 Nov-1 Dec 2026) actually
showed, measured rather than assumed:

  * One-minute cbBTC returns are ~7.25 bps of noise (std), lag-1
    autocorrelation +0.123, and every fast signal tried on the sibling
    4-hour race — EMA crosses, RSI/Bollinger, Donchian, SMA trend filters,
    buy-the-dip, delayed entry, partial profit, trailing stops, and eight
    published trader ideas (Orlov dip-buy, RSI-2, pivot/1MS, lag-1, VWAP)
    — lost money once the exact fill costs were counted. There is no
    short-horizon edge left after a ~15 bps round trip on a $100 slice.
  * The only durable profit source is the multi-hour drift. Buy-and-hold
    made about +$26 net on this dev window (BTC +2.867%), and this bot is
    that buy-and-hold executed cheaply: it buys the full $1,000 in ten
    $100 slices (the pool resets every bar, so slicing cuts price impact:
    a sliced $1,000 round trip costs ~$0.73 instead of ~$1.90 whole),
    holds it, and sells it back in ~$110 slices in the last 12 minutes.
  * The 4-hour race needed a small churn engine only because its
    guardrail was 20 trades. This race needs just 1 trade, so there is
    no churn at all here: every extra round trip is pure cost (about $3
    over 24 hours in the earlier measurements). Entry (10) + exit (~9)
    gives ~19 trades, far above the guardrail, at minimum cost.

The race is a coin flip on the direction of the 24-hour drift: if it
rises, this bot captures almost all of it; if it falls, it loses almost
as much, with no stop-loss — stop-losses were measured to lose money
through whipsaw. Nothing in this design pretends to predict the drift.

Costs (exact model, median pool depth ~$754k): a $100 slice pays ~7 bps
a leg (4 fee + 2 slippage + ~1 impact). No network, no wall clock, no
environment, no randomness: every decision is a pure function of the
bars the harness sent. All comparisons are integer arithmetic, so two
runs on the same data answer identically.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))

import makefun_bars

SYMBOL = "CBBTC"
ENTRY_SLICE_UNITS = 100_000_000  # $100 per entry slice (the minimum notional)
ENTRY_SLICES = 10                # 10 x $100 = the full $1,000
EXIT_SLICE_UNITS = 110_000_000   # each exit slice is worth ~$110
MAX_SLIP_BPS = 200               # 2% slippage cap: never binds on normal 1-min moves
# Race ends 2026-12-03T18:15:00Z (competition.yaml, final.ends_at); exit
# starts 12 minutes earlier, 2026-12-03T18:03:00Z.
RACE_EXIT_MS = 1796320980000
EXIT_MIN_SEQ = 200               # never exit on time alone before 200 bars seen


class SliceHold24h:
    """Three-phase state machine: accumulate -> hold -> liquidate -> done."""

    def __init__(self):
        self.phase = "accumulate"  # accumulate -> hold -> liquidate -> done
        self.slices_bought = 0
        self.trades = 0
        self.exit_total = 0
        self.exit_sent = 0

    def on_batch(self, state, batch):
        if state.warming_up:
            return []
        close = state.close(SYMBOL)
        if close is None:
            return []
        seq = state.seq
        cash = state.cash
        held = state.positions.get(SYMBOL)
        qty = held.qty if held is not None else 0
        pos_value = qty * close // 10**7
        orders = []

        # --- liquidation trigger: the race is about to end ---
        # The absolute time is what matters (the dev window never reaches
        # it, so there the harness simply flattens at the last close);
        # the sequence guard only stops a stray early trigger.
        if state.t >= RACE_EXIT_MS and seq >= EXIT_MIN_SEQ and self.phase in ("accumulate", "hold"):
            self.phase = "liquidate"
            self.exit_total = max(1, min(10, pos_value // EXIT_SLICE_UNITS))
            self.exit_sent = 0

        # --- accumulate: ten $100 slices, one per bar ---
        # Driven by the ACCOUNT (cash / position value), not by a counter
        # of decided orders: a slice that is ever rejected is simply
        # retried on the next bar instead of being counted as bought.
        if self.phase == "accumulate":
            if cash >= ENTRY_SLICE_UNITS and self.slices_bought < ENTRY_SLICES and pos_value < 990_000_000:
                orders.append({"side": "buy", "symbol": SYMBOL,
                               "notional_quote_units": ENTRY_SLICE_UNITS,
                               "max_slippage_bps": MAX_SLIP_BPS})
                self.slices_bought += 1
                self.trades += 1
            if self.slices_bought >= ENTRY_SLICES or cash < ENTRY_SLICE_UNITS or pos_value >= 990_000_000:
                self.phase = "hold"

        # --- hold: deliberately nothing ---
        # No stop-loss, no churn, no rebalancing. Every extra trade in
        # this phase was measured to cost more than it saves, and the
        # guardrail (1 trade) is already cleared many times over by the
        # entry slices alone. The position rides the drift to the exit.
        if self.phase == "hold":
            pass

        # --- liquidate: the position out in ~$110 slices, one per bar ---
        if self.phase == "liquidate" and qty > 0:
            remaining = self.exit_total - self.exit_sent
            q = qty // remaining if remaining > 1 else qty
            if q > 0:
                if q * close // 10**7 < ENTRY_SLICE_UNITS and q != qty:
                    q = qty  # a slice below the minimum: empty the position instead
                orders.append({"side": "sell", "symbol": SYMBOL, "qty": q,
                               "max_slippage_bps": MAX_SLIP_BPS})
                self.exit_sent += 1
                self.trades += 1
                if qty - q <= 0:
                    self.phase = "done"
        return orders


def main():
    bot = SliceHold24h()
    makefun_bars.run(bot.on_batch)


if __name__ == "__main__":
    main()
