#!/usr/bin/env python3
"""Backtest strategii "wybicie z zakresu otwarcia na spolkach w grze" (ORB + RVOL).

Reguly (za: Zarattini, Barbon, Aziz 2024, z dostosowaniem do malego rachunku):
  1. Zakres otwarcia = pierwsza swieca 5-minutowa sesji (9:30-9:35 czasu NY).
  2. Spolka musi spelnic filtry liczone WYLACZNIE z poprzednich 14 sesji:
     cena otwarcia > 5 USD, sredni wolumen dzienny >= 1 mln, ATR(14) > 0,50 USD.
  3. Wolumen wzgledny (RVOL) = wolumen pierwszej swiecy / srednia z 14 poprzednich sesji.
     Gramy tylko RVOL >= 1 i tylko N spolek o najwyzszym RVOL danego dnia.
  4. Kierunek = kierunek pierwszej swiecy. Wejscie zleceniem stop na wybiciu
     maksimum (long) lub minimum (short) pierwszej swiecy.
  5. Stop loss = 10% ATR od ceny wejscia. Bez celu zysku: wyjscie na stopie
     albo na zamknieciu sesji. Zadna pozycja nie zostaje na noc.

Uzycie:  python3 backtest.py [--dane dane/5m] [--wyniki wyniki]
"""
import argparse
import math
import pathlib
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

NY = "America/New_York"
SESSION_START = "09:30"
SESSION_END = "16:00"
TICK = 0.01


@dataclass(frozen=True)
class Params:
    # --- rachunek ---
    capital: float = 2000.0        # kapital poczatkowy [USD]
    top_n: int = 2                 # ile spolek dziennie (ranking RVOL)
    leverage: float = 1.0          # 1.0 = rachunek gotowkowy, bez dzwigni
    allow_short: bool = False      # krotka sprzedaz wymaga rachunku margin
    risk_pct: float = 0.01         # ryzyko na transakcje jako czesc kapitalu
    # --- sygnal ---
    lookback: int = 14
    stop_atr_frac: float = 0.10
    rvol_min: float = 1.0
    min_price: float = 5.0
    min_avg_volume: float = 1_000_000
    min_atr: float = 0.50
    # --- koszty (IBKR, taryfa tiered; oplaty gieldowe to szacunek) ---
    commission_per_share: float = 0.0035
    commission_min: float = 0.35
    commission_max_pct: float = 0.01
    fees_per_share: float = 0.003  # oplaty gieldowe i rozliczeniowe doliczane do prowizji
    slippage_bps: float = 2.0      # poslizg na kazdej realizacji, w punktach bazowych ceny
    slippage_min: float = 0.01     # ...ale nie mniej niz 1 cent na akcje
    # --- niepewnosc swiecy 5-min: nie wiadomo, czy najpierw bylo wybicie, czy dolek ---
    intrabar: str = "pessimistic"  # "pessimistic" | "optimistic"


# ---------------------------------------------------------------- dane

def load_bars(path):
    """Wczytuje swiece 5-min jednej spolki, zostawia tylko sesje regularna (czas NY)."""
    df = pd.read_csv(path)
    idx = pd.to_datetime(df["ts"], unit="s", utc=True).dt.tz_convert(NY)
    df = df.drop(columns="ts").set_index(pd.DatetimeIndex(idx))
    df = df.between_time(SESSION_START, SESSION_END, inclusive="left")
    return df[~df.index.duplicated()].sort_index()


def daily_features(bars, lookback=14):
    """Tabela dzienna z cechami znanymi o 9:35 danego dnia (bez zagladania w przyszlosc).

    Kolumny atr, avg_vol i rvol_base sa przesuniete o jedna sesje, wiec dla dnia D
    korzystaja tylko z sesji D-1 ... D-lookback.
    """
    day = bars.index.normalize()
    g = bars.groupby(day)
    d = pd.DataFrame({
        "open": g["open"].first(), "high": g["high"].max(), "low": g["low"].min(),
        "close": g["close"].last(), "volume": g["volume"].sum(),
    })
    first = bars[bars.index.strftime("%H:%M") == SESSION_START]
    first = first.set_index(first.index.normalize())
    d = d.join(first.rename(columns=lambda c: "or_" + c), how="inner")  # dni bez swiecy 9:30 odpadaja

    prev_close = d["close"].shift(1)
    tr = pd.concat([d["high"] - d["low"], (d["high"] - prev_close).abs(),
                    (d["low"] - prev_close).abs()], axis=1).max(axis=1)
    tr[prev_close.isna()] = np.nan
    d["atr"] = tr.rolling(lookback).mean().shift(1)
    d["avg_vol"] = d["volume"].rolling(lookback).mean().shift(1)
    d["rvol_base"] = d["or_volume"].rolling(lookback).mean().shift(1)
    d["rvol"] = d["or_volume"] / d["rvol_base"]
    d["direction"] = np.sign(d["or_close"] - d["or_open"]).astype(int)
    return d


# ---------------------------------------------------------------- pojedyncza transakcja

def slip(price, p):
    return max(p.slippage_min, price * p.slippage_bps / 1e4)


def simulate_trade(o, h, l, c, direction, trigger, stop_dist, p):
    """Symuluje jedna transakcje na swiecach PO swiecy otwarcia.

    o, h, l, c - tablice cen kolejnych swiec; direction: +1 long, -1 short;
    trigger - poziom wybicia; stop_dist - odleglosc stopa od ceny wejscia.
    Zwraca slownik (entry, exit, reason, i_entry, i_exit) albo None, gdy nie bylo wybicia.
    Ceny entry/exit zawieraja poslizg. Wynik na akcje = direction * (exit - entry).
    """
    n = len(o)
    if direction < 0:  # short liczymy jako long na cenach odbitych wzgledem zera
        r = simulate_trade(-o, -l, -h, -c, 1, -trigger, stop_dist, p)
        if r:
            r["entry"], r["exit"] = -r["entry"], -r["exit"]
        return r

    for i in range(n - 1):  # nie wchodzimy na ostatniej swiecy sesji
        if h[i] < trigger:
            continue
        gap = o[i] >= trigger
        raw_entry = max(trigger, o[i])
        stop = raw_entry - stop_dist
        entry = raw_entry + slip(abs(raw_entry), p)
        # Swieca wejscia: dolek mogl byc przed wybiciem. Pewny stop tylko wtedy,
        # gdy weszlismy na otwarciu (luka) albo swieca zamknela sie pod stopem.
        certain = (gap and l[i] <= stop) or c[i] <= stop
        if certain or (p.intrabar == "pessimistic" and l[i] <= stop):
            return dict(entry=entry, exit=stop - slip(abs(stop), p), reason="stop",
                        i_entry=i, i_exit=i)
        for j in range(i + 1, n):
            if o[j] <= stop:  # luka przez stop: realizacja po cenie otwarcia
                return dict(entry=entry, exit=o[j] - slip(abs(o[j]), p), reason="stop",
                            i_entry=i, i_exit=j)
            if l[j] <= stop:
                return dict(entry=entry, exit=stop - slip(abs(stop), p), reason="stop",
                            i_entry=i, i_exit=j)
        return dict(entry=entry, exit=c[-1] - slip(abs(c[-1]), p), reason="koniec sesji",
                    i_entry=i, i_exit=n - 1)
    return None


def minute_path(minute_dir, ticker, day):
    return pathlib.Path(minute_dir) / f"{ticker}_{day}.csv.gz"


def load_universe(data_dir, p):
    """Wczytuje wszystkie spolki raz: (ticker, swiece wg dnia, sesje spelniajace filtry)."""
    out = []
    for path in sorted(pathlib.Path(data_dir).glob("*.csv.gz")):
        bars = load_bars(path)
        if bars.empty:
            continue
        d = daily_features(bars, p.lookback)
        ok = (d["rvol"].notna() & d["atr"].notna() & (d["direction"] != 0)
              & (d["open"] > p.min_price) & (d["avg_vol"] >= p.min_avg_volume)
              & (d["atr"] > p.min_atr))
        by_day = {k: v for k, v in bars.groupby(bars.index.normalize())}
        out.append((path.name.removesuffix(".csv.gz"), by_day, d[ok]))
    return out


def build_signals(universe, p, minute_dir=None):
    """Dla kazdej spolki i sesji spelniajacej filtry liczy wynik transakcji na 1 akcje.

    Zakres otwarcia i filtry zawsze pochodza ze swiec 5-min. Jesli w minute_dir jest plik
    ze swiecami 1-min dla danej spolki i sesji, przebieg transakcji liczony jest na nich
    (kolumna res = "1m"), co zmniejsza niepewnosc kolejnosci zdarzen wewnatrz swiecy.
    """
    rows = []
    for ticker, by_day, days in universe:
        for day, f in days.iterrows():
            b, res = by_day[day].iloc[1:], "5m"  # swiece po zakresie otwarcia
            if len(b) and minute_dir and minute_path(minute_dir, ticker, day.date()).exists():
                m = load_bars(minute_path(minute_dir, ticker, day.date()))
                m = m[(m.index.normalize() == day) & (m.index >= by_day[day].index[1])]
                if len(m) >= 2:
                    b, res = m, "1m"
            if len(b) < 2:
                continue
            direction = int(f["direction"])
            # zlecenie stop o 1 cent za zakresem: samo dotkniecie maksimum to jeszcze nie wybicie
            trigger = f["or_high"] + TICK if direction > 0 else f["or_low"] - TICK
            stop_dist = p.stop_atr_frac * f["atr"]
            t = simulate_trade(b["open"].to_numpy(), b["high"].to_numpy(), b["low"].to_numpy(),
                               b["close"].to_numpy(), direction, trigger, stop_dist, p)
            row = dict(date=day.date(), ticker=ticker, direction=direction, rvol=f["rvol"],
                       trigger=trigger, atr=f["atr"], stop_dist=stop_dist, res=res, traded=t is not None)
            if t:
                row.update(entry=t["entry"], exit=t["exit"], reason=t["reason"],
                           t_entry=b.index[t["i_entry"]].strftime("%H:%M"),
                           t_exit=b.index[t["i_exit"]].strftime("%H:%M"),
                           pnl_share=direction * (t["exit"] - t["entry"]))
            rows.append(row)
    return pd.DataFrame(rows)


def daily_picks(sig, p, long_only):
    """Spolki wybrane danego dnia: top_n wg RVOL sposrod spelniajacych prog RVOL."""
    cand = sig[sig["rvol"] >= p.rvol_min]
    if long_only:
        cand = cand[cand["direction"] > 0]
    cand = cand.sort_values(["date", "rvol"], ascending=[True, False])
    return cand.groupby("date").head(p.top_n)


# ---------------------------------------------------------------- portfel

def commission(shares, price, p):
    """Koszt jednego zlecenia: prowizja IBKR tiered + oplaty gieldowe."""
    base = max(p.commission_min, shares * p.commission_per_share)
    base = min(base, p.commission_max_pct * shares * price)
    return base + shares * p.fees_per_share


def run_portfolio(sig, p, all_days):
    """Wybiera dziennie top_n spolek wg RVOL, dobiera wielkosc pozycji, liczy wynik w USD."""
    by_day = {k: v for k, v in daily_picks(sig, p, not p.allow_short).groupby("date")}
    equity = p.capital
    trades, curve = [], []
    for day in all_days:
        day_pnl = 0.0
        picks = by_day.get(day)
        if picks is not None:
            budget = equity * p.leverage / len(picks)  # zlecenia na wszystkie wybrane spolki naraz
            for _, s in picks[picks["traded"]].iterrows():
                shares = min(math.floor(equity * p.risk_pct / s["stop_dist"]),
                             math.floor(budget / s["trigger"]))
                if shares < 1:
                    continue
                cost = commission(shares, s["entry"], p) + commission(shares, s["exit"], p)
                pnl = shares * s["pnl_share"] - cost
                day_pnl += pnl
                trades.append(dict(s, shares=shares, value=shares * s["entry"], cost=cost, pnl=pnl,
                                   r=pnl / (shares * s["stop_dist"])))
        curve.append((day, equity, day_pnl))
        equity += day_pnl
    curve = pd.DataFrame(curve, columns=["date", "equity_start", "pnl"])
    return pd.DataFrame(trades), curve


def stats(trades, curve, p):
    """Podsumowanie wariantu. Statystyka t mowi, czy sredni wynik rozni sie od zera."""
    out = dict(sesje=len(curve), transakcje=len(trades))
    if trades.empty:
        return out
    ret = curve["pnl"] / curve["equity_start"]
    end = curve["equity_start"].iloc[-1] + curve["pnl"].iloc[-1]
    eq = pd.concat([pd.Series([p.capital]), curve["equity_start"].iloc[1:], pd.Series([end])])
    wins, losses = trades.loc[trades.pnl > 0, "pnl"].sum(), -trades.loc[trades.pnl <= 0, "pnl"].sum()
    r = trades["r"]
    out.update(
        wynik_usd=end - p.capital,
        wynik_pct=100 * (end / p.capital - 1),
        trafnosc_pct=100 * (trades.pnl > 0).mean(),
        sredni_r=r.mean(),
        t_stat=r.mean() / (r.std(ddof=1) / math.sqrt(len(r))) if len(r) > 1 and r.std(ddof=1) > 0 else float("nan"),
        profit_factor=wins / losses if losses > 0 else float("inf"),
        max_obsuniecie_pct=100 * (1 - eq / eq.cummax()).max(),
        sharpe=ret.mean() / ret.std(ddof=1) * math.sqrt(252) if ret.std(ddof=1) > 0 else float("nan"),
        koszty_usd=trades["cost"].sum(),
        srednia_pozycja_usd=trades["value"].mean(),
    )
    return out


# ---------------------------------------------------------------- raport

VARIANTS = [
    ("Twoje konto: 2000 USD, gotowkowy, tylko long, 2 spolki", dict(capital=2000, top_n=2)),
    ("Twoje konto: 2000 USD, gotowkowy, tylko long, 1 spolka", dict(capital=2000, top_n=1)),
    ("2000 USD, margin 2x, long i short, 2 spolki", dict(capital=2000, top_n=2, leverage=2, allow_short=True)),
    ("Uklad z badania: 25 000 USD, dzwignia 4x, long i short, 20 spolek",
     dict(capital=25000, top_n=20, leverage=4, allow_short=True)),
]

COLS = [("transakcje", "{:.0f}"), ("wynik_usd", "{:+.0f}"), ("wynik_pct", "{:+.1f}%"),
        ("trafnosc_pct", "{:.0f}%"), ("sredni_r", "{:+.2f}"), ("t_stat", "{:+.1f}"),
        ("profit_factor", "{:.2f}"), ("max_obsuniecie_pct", "{:.1f}%"), ("koszty_usd", "{:.0f}")]


def fmt_row(s):
    return " | ".join(f.format(s[k]) if k in s else "-" for k, f in COLS)


def section(title, sig, days, lines, out_dir=None, tag=None):
    lines += [title, "wariant | " + " | ".join(k for k, _ in COLS)]
    for name, kw in VARIANTS:
        p = replace(Params(), **kw)
        trades, curve = run_portfolio(sig, p, days)
        lines.append(f"{name} | {fmt_row(stats(trades, curve, p))}")
        if out_dir and name == VARIANTS[0][0]:
            trades.to_csv(out_dir / f"transakcje_{tag}.csv", index=False, float_format="%.4f")
            curve.to_csv(out_dir / f"kapital_{tag}.csv", index=False, float_format="%.2f")
    lines.append("")


def signal_quality(sig, skip=0):
    """Sredni wynik jednej transakcji w jednostkach ryzyka (R), po poslizgu, przed prowizja.

    Pokazuje, czy sam sygnal ma przewage i czy filtr RVOL cokolwiek poprawia.
    Zwraca wiersze (grupa, transakcje, trafnosc_pct, sredni_r, t_stat).
    """
    p = Params()
    groups = [("wszystkie spolki po filtrach", sig),
              ("RVOL >= 1", sig[sig["rvol"] >= p.rvol_min]),
              ("20 najwyzszych RVOL, long i short", daily_picks(sig, replace(p, top_n=20), False)),
              ("5 najwyzszych RVOL, long i short", daily_picks(sig, replace(p, top_n=5), False)),
              ("2 najwyzsze RVOL, tylko long", daily_picks(sig, replace(p, top_n=2), True))]
    rows = []
    for name, g in groups[skip:]:
        g = g[g["traded"]]
        r = g["pnl_share"] / g["stop_dist"]
        rows.append(dict(grupa=name, transakcje=len(r), trafnosc_pct=100 * (r > 0).mean(), sredni_r=r.mean(),
                         t_stat=r.mean() / (r.std(ddof=1) / math.sqrt(len(r)))))
    return rows


def signal_lines(rows):
    return (["jakosc sygnalu | transakcje | trafnosc | sredni R | t_stat"]
            + [f"{r['grupa']} | {r['transakcje']} | {r['trafnosc_pct']:.0f}% | {r['sredni_r']:+.2f} | {r['t_stat']:+.1f}"
               for r in rows] + [""])


def runs(data_dir, minute_dir):
    """Wszystkie przebiegi raportu: (czesc, tryb, sygnaly, sesje). Czesc B tylko gdy sa swiece 1-min."""
    universe = load_universe(data_dir, Params())
    if not universe:
        raise SystemExit("Brak danych - najpierw uruchom pobierz_dane.py")
    has_minute = any(pathlib.Path(minute_dir).glob("*.csv.gz"))
    for part in ("A", "B") if has_minute else ("A",):
        for mode in ("pessimistic", "optimistic"):
            sig = build_signals(universe, Params(intrabar=mode), minute_dir if part == "B" else None)
            if part == "B":
                days = sorted(sig.loc[sig["res"] == "1m", "date"].unique())
                sig = sig[sig["date"].isin(days)]
            yield part, mode, sig, sorted(sig["date"].unique()), len(universe)


def main():
    here = pathlib.Path(__file__).parent
    ap = argparse.ArgumentParser()
    ap.add_argument("--dane", default=here / "dane" / "5m")
    ap.add_argument("--dane-1m", default=here / "dane" / "1m")
    ap.add_argument("--wyniki", default=here / "wyniki")
    args = ap.parse_args()
    out_dir = pathlib.Path(args.wyniki)
    out_dir.mkdir(parents=True, exist_ok=True)

    labels = dict(pessimistic="PESYMISTYCZNIE", optimistic="OPTYMISTYCZNIE")
    lines, seen = [], set()
    for part, mode, sig, days, n_tickers in runs(args.dane, args.dane_1m):
        if part not in seen:
            seen.add(part)
            if part == "A":
                lines += [f"CZESC A - swiece 5-min: {days[0]} - {days[-1]} ({len(days)} sesji), "
                          f"spolek z danymi: {n_tickers}",
                          f"Okazji spelniajacych filtry: {len(sig)}, z wybiciem: {int(sig['traded'].sum())}", ""]
            else:
                lines += [f"CZESC B - przebieg transakcji na swiecach 1-min: {days[0]} - {days[-1]} "
                          f"({len(days)} sesji)", "Wybrane spolki bez danych 1-min licza sie na swiecach 5-min.", ""]
        res = "5m" if part == "A" else "1m"
        section(f"== {part}: swieca wejscia liczona {labels[mode]} ==", sig, days, lines, out_dir, f"{res}_{mode}")
        # w czesci B swiece 1-min mamy tylko dla wybranych spolek, stad skip
        lines += signal_lines(signal_quality(sig, 0) if part == "A" else signal_quality(sig[sig["res"] == "1m"], 2))

    report = "\n".join(lines)
    print(report)
    (out_dir / "raport.txt").write_text(report + "\n")


if __name__ == "__main__":
    main()
