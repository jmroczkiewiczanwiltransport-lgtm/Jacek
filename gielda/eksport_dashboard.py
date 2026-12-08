#!/usr/bin/env python3
"""Zapisuje wyniki backtestu jako pliki JSON dla dashboardu (wyniki/dashboard/).

Uzycie:  python3 eksport_dashboard.py
Kazdy plik ma postac {rows, meta}; meta zawiera kod, ktory policzyl liczby.
"""
import json
import math
import pathlib
from dataclasses import replace

from backtest import VARIANTS, Params, run_portfolio, runs, signal_quality, stats

HERE = pathlib.Path(__file__).parent
OUT = HERE / "wyniki" / "dashboard"
KEYS = ["konto2", "konto1", "margin2", "badanie"]  # w kolejnosci VARIANTS
NAMES = ["Konto 2000 USD, tylko long, 2 spółki dziennie", "Konto 2000 USD, tylko long, 1 spółka dziennie",
         "2000 USD, dźwignia 2x, long i short, 2 spółki", "Układ z badania: 25 000 USD, dźwignia 4x, 20 spółek"]
MODES = dict(pessimistic="pes", optimistic="opt")
GROUPS = {"wszystkie spolki po filtrach": "Wszystkie spółki po filtrach",
          "RVOL >= 1": "Wolumen względny co najmniej 1",
          "20 najwyzszych RVOL, long i short": "20 spółek o najwyższym wolumenie względnym, long i short",
          "5 najwyzszych RVOL, long i short": "5 spółek o najwyższym wolumenie względnym, long i short",
          "2 najwyzsze RVOL, tylko long": "2 spółki o najwyższym wolumenie względnym, tylko long"}


def clean(v, nd=4):
    """Liczby do JSON: bez NaN, zaokraglone."""
    if isinstance(v, float):
        return None if math.isnan(v) or math.isinf(v) else round(v, nd)
    return v.item() if hasattr(v, "item") else v


def main():
    variants, equity, trades_out, signal = [], [], [], []
    for part, mode, sig, days, _ in runs(HERE / "dane" / "5m", HERE / "dane" / "1m"):
        tryb = MODES[mode]
        for key, name, (_, kw) in zip(KEYS, NAMES, VARIANTS):
            p = replace(Params(intrabar=mode), **kw)
            trades, curve = run_portfolio(sig, p, days)
            run_id = f"{part}-{tryb}-{key}"
            st = stats(trades, curve, p)
            variants.append(dict(id=run_id, czesc=part, tryb=tryb, wariant=key, nazwa=name, kapital_start=p.capital,
                                 od=str(days[0]), do=str(days[-1]), **{k: clean(v) for k, v in st.items()}))
            for _, c in curve.iterrows():
                equity.append(dict(id=f"{run_id}-{c['date']}", przebieg=run_id, data=str(c["date"]),
                                   kapital=round(c["equity_start"] + c["pnl"], 2), wynik_dnia=round(c["pnl"], 2)))
            for n, (_, t) in enumerate(trades.iterrows(), 1):
                trades_out.append(dict(
                    id=f"{run_id}-{n}", przebieg=run_id, data=str(t["date"]), spolka=t["ticker"],
                    kierunek="long" if t["direction"] > 0 else "short", rvol=clean(t["rvol"], 2),
                    wejscie=clean(t["entry"]), wyjscie=clean(t["exit"]), powod=t["reason"],
                    godz_wejscia=t["t_entry"], godz_wyjscia=t["t_exit"], akcje=int(t["shares"]),
                    wartosc=clean(t["value"], 2), koszt=clean(t["cost"], 2), wynik_usd=clean(t["pnl"], 2),
                    r=clean(t["r"], 2)))
        rows = signal_quality(sig, 0) if part == "A" else signal_quality(sig[sig["res"] == "1m"], 2)
        for n, r in enumerate(rows):
            r = dict(r, grupa=GROUPS[r["grupa"]])
            signal.append(dict(id=f"{part}-{tryb}-{n}", zestaw=f"{part}-{tryb}", **{k: clean(v) for k, v in r.items()}))

    code = [dict(label=f, value=(HERE / f).read_text(), type="code", lang="python")
            for f in ("eksport_dashboard.py", "backtest.py")]
    meta = code + [dict(label="Input", value="Yahoo Finance: świece 5-min (60 sesji) i 1-min (30 dni), "
                                             "ok. 660 spółek z universe.txt")]
    OUT.mkdir(parents=True, exist_ok=True)
    for name, rows in (("warianty", variants), ("kapital", equity), ("transakcje", trades_out), ("sygnal", signal)):
        (OUT / f"{name}.json").write_text(json.dumps(dict(rows=rows, meta=meta), ensure_ascii=False, allow_nan=False))
        print(name, len(rows))


if __name__ == "__main__":
    main()
