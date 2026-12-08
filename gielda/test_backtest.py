#!/usr/bin/env python3
"""Testy silnika backtestu na recznie zbudowanych swiecach.  Uruchomienie: python3 test_backtest.py"""
import unittest
from dataclasses import replace

import numpy as np
import pandas as pd

from backtest import NY, Params, commission, daily_features, run_portfolio, simulate_trade

# bez poslizgu, zeby ceny w testach byly okragle
P = Params(slippage_bps=0, slippage_min=0)


def sim(bars, direction, trigger, stop_dist, p=P):
    o, h, l, c = (np.array(x, dtype=float) for x in zip(*bars))
    return simulate_trade(o, h, l, c, direction, trigger, stop_dist, p)


class SimulateTrade(unittest.TestCase):
    def test_no_breakout(self):
        self.assertIsNone(sim([(10, 10.4, 9.9, 10.2), (10.2, 10.4, 10, 10.1)], 1, 10.5, 0.2))

    def test_long_held_to_close(self):
        t = sim([(10, 10.6, 10.4, 10.6), (10.6, 11, 10.5, 10.9), (10.9, 11.2, 10.8, 11.1)], 1, 10.5, 0.2)
        self.assertEqual((t["entry"], t["exit"], t["reason"]), (10.5, 11.1, "koniec sesji"))

    def test_long_stopped_later(self):
        t = sim([(10, 10.6, 10.4, 10.6), (10.6, 10.7, 10.2, 10.25), (10.2, 11, 10.2, 11)], 1, 10.5, 0.2)
        self.assertEqual((t["exit"], t["reason"], t["i_exit"]), (10.3, "stop", 1))

    def test_gap_through_stop_fills_at_open(self):
        t = sim([(10, 10.6, 10.4, 10.6), (10.0, 10.1, 9.9, 10.0), (10, 10, 10, 10)], 1, 10.5, 0.2)
        self.assertEqual(t["exit"], 10.0)

    def test_gap_entry_fills_at_open(self):
        t = sim([(10.8, 11, 10.7, 10.9), (10.9, 11, 10.8, 11)], 1, 10.5, 0.2)
        self.assertEqual(t["entry"], 10.8)

    def test_entry_bar_ambiguity(self):
        # swieca wejscia siega i wybicia, i stopa, ale zamyka sie wysoko
        bars = [(10.4, 10.6, 10.2, 10.55), (10.55, 10.9, 10.5, 10.9), (10.9, 11, 10.8, 11)]
        self.assertEqual(sim(bars, 1, 10.5, 0.2)["reason"], "stop")
        opt = sim(bars, 1, 10.5, 0.2, replace(P, intrabar="optimistic"))
        self.assertEqual((opt["reason"], opt["exit"]), ("koniec sesji", 11))

    def test_entry_bar_close_below_stop_is_certain(self):
        bars = [(10.4, 10.6, 10.1, 10.2), (10.2, 11, 10.2, 11), (11, 11, 11, 11)]
        self.assertEqual(sim(bars, 1, 10.5, 0.2, replace(P, intrabar="optimistic"))["reason"], "stop")

    def test_no_entry_on_last_bar(self):
        self.assertIsNone(sim([(10, 10.4, 9.9, 10.2), (10.2, 10.9, 10.2, 10.8)], 1, 10.5, 0.2))

    def test_short_mirrors_long(self):
        t = sim([(9.6, 9.65, 9.4, 9.45), (9.45, 9.5, 9.0, 9.1), (9.1, 9.2, 9.0, 9.05)], -1, 9.5, 0.2)
        self.assertEqual((t["entry"], t["exit"], t["reason"]), (9.5, 9.05, "koniec sesji"))
        t = sim([(9.6, 9.65, 9.4, 9.45), (9.45, 9.8, 9.4, 9.75), (9.7, 9.7, 9.7, 9.7)], -1, 9.5, 0.2)
        self.assertEqual((t["exit"], t["reason"]), (9.7, "stop"))

    def test_slippage_worsens_both_fills(self):
        p = Params(slippage_bps=0, slippage_min=0.01)
        t = sim([(10, 10.6, 10.4, 10.6), (10.6, 11, 10.5, 11), (11, 11, 11, 11)], 1, 10.5, 0.2, p)
        self.assertAlmostEqual(t["entry"], 10.51)
        self.assertAlmostEqual(t["exit"], 10.99)
        t = sim([(9.6, 9.65, 9.4, 9.45), (9.45, 9.5, 9.0, 9.0), (9, 9, 9, 9)], -1, 9.5, 0.2, p)
        self.assertAlmostEqual(t["entry"], 9.49)
        self.assertAlmostEqual(t["exit"], 9.01)


class Costs(unittest.TestCase):
    def test_commission(self):
        self.assertAlmostEqual(commission(40, 50, P), 0.35 + 40 * 0.003)     # minimum
        self.assertAlmostEqual(commission(1000, 50, P), 3.5 + 3.0)           # stawka za akcje
        self.assertAlmostEqual(commission(10, 2, P), 0.01 * 20 + 10 * 0.003)  # limit 1% wartosci


def make_bars(days, or_volumes):
    """Kazdego dnia 3 swiece: 9:30, 9:35, 15:55; pierwsza ma zadany wolumen."""
    rows, idx = [], []
    for day, vol in zip(days, or_volumes):
        for hhmm, v in (("09:30", vol), ("09:35", 1000), ("15:55", 1000)):
            idx.append(pd.Timestamp(f"{day} {hhmm}", tz=NY))
            rows.append((10.0, 10.5, 9.5, 10.2, v))
    return pd.DataFrame(rows, columns=["open", "high", "low", "close", "volume"], index=pd.DatetimeIndex(idx))


class Features(unittest.TestCase):
    def test_rvol_uses_only_previous_sessions(self):
        days = pd.bdate_range("2026-01-05", periods=4).strftime("%Y-%m-%d")
        d = daily_features(make_bars(days, [100, 300, 200, 900]), lookback=3)
        self.assertTrue(d["rvol"].iloc[:3].isna().all())
        self.assertAlmostEqual(d["rvol"].iloc[3], 900 / 200)  # srednia z 100, 300, 200
        self.assertEqual(d["direction"].iloc[3], 1)

    def test_atr_ignores_current_day(self):
        days = pd.bdate_range("2026-01-05", periods=5).strftime("%Y-%m-%d")
        bars = make_bars(days, [100] * 5)
        last = bars.index.normalize() == bars.index.normalize()[-1]
        bars.loc[last, "high"] = 99.0  # skok zmiennosci w dniu D nie moze zmienic ATR dnia D
        d = daily_features(bars, lookback=3)
        self.assertAlmostEqual(d["atr"].iloc[-1], 1.0)


class Portfolio(unittest.TestCase):
    def sig(self, **kw):
        base = dict(date="d1", ticker="AAA", direction=1, rvol=3.0, trigger=50.0, atr=2.0, stop_dist=0.2,
                    traded=True, entry=50.0, exit=51.0, reason="koniec sesji", pnl_share=1.0)
        return {**base, **kw}

    def test_cash_account_caps_position(self):
        sig = pd.DataFrame([self.sig()])
        trades, curve = run_portfolio(sig, replace(P, capital=2000, top_n=2), ["d1"])
        t = trades.iloc[0]
        self.assertEqual(t["shares"], 40)  # caly kapital 2000 USD / 50 USD; ryzyko 1% daloby 100 akcji
        self.assertAlmostEqual(t["pnl"], 40 * 1.0 - 2 * (0.35 + 40 * 0.003))
        self.assertAlmostEqual(curve["pnl"].iloc[0], t["pnl"])

    def test_ranking_and_long_only(self):
        sig = pd.DataFrame([self.sig(ticker="LOW", rvol=1.5), self.sig(ticker="TOP", rvol=9.0),
                            self.sig(ticker="SHORT", rvol=20.0, direction=-1),
                            self.sig(ticker="WEAK", rvol=0.5)])
        trades, _ = run_portfolio(sig, replace(P, top_n=1), ["d1"])
        self.assertEqual(list(trades["ticker"]), ["TOP"])
        trades, _ = run_portfolio(sig, replace(P, top_n=1, allow_short=True), ["d1"])
        self.assertEqual(list(trades["ticker"]), ["SHORT"])

    def test_untriggered_pick_uses_slot(self):
        # spolka z najwyzszym RVOL nie wybila - nie zastepujemy jej kolejna z listy
        sig = pd.DataFrame([self.sig(ticker="TOP", rvol=9.0, traded=False), self.sig(ticker="NEXT", rvol=2.0)])
        trades, _ = run_portfolio(sig, replace(P, top_n=1), ["d1"])
        self.assertTrue(trades.empty)


if __name__ == "__main__":
    unittest.main()
