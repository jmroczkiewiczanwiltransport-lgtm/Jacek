#!/usr/bin/env python3
"""Pobiera notowania 5-minutowe akcji USA z Yahoo Finance (ostatnie 60 sesji).

Uzycie:  python3 pobierz_dane.py             # swiece 5-min dla calego uniwersum
         python3 pobierz_dane.py --minutowe  # potem: swiece 1-min dla spolek wybranych przez strategie

Yahoo udostepnia swiece 5-minutowe tylko z ostatnich 60 sesji i nie jest
oficjalnym API - to zrodlo do pierwszego testu, nie do handlu na zywo.
Swiece 1-minutowe Yahoo trzyma tylko 30 dni, wiec pobieramy je wylacznie dla spolek
i sesji, ktore strategia wybralaby do gry (ranking RVOL liczony ze swiec 5-min).
Pliki: dane/5m/<TICKER>.csv.gz i dane/1m/<TICKER>_<RRRR-MM-DD>.csv.gz,
kolumny: ts (epoch UTC), open, high, low, close, volume.
"""
import argparse
import csv
import datetime as dt
import gzip
import json
import pathlib
import sys
import time
import urllib.error
import urllib.request

BASE = "https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
URL_5M = BASE + "?interval=5m&range=60d"
URL_1M = BASE + "?interval=1m&period1={p1}&period2={p2}"
HEADERS = {"User-Agent": "Mozilla/5.0"}


def read_universe(path):
    tickers = []
    for line in pathlib.Path(path).read_text().splitlines():
        line = line.split("#", 1)[0]
        tickers.extend(line.split())
    return list(dict.fromkeys(tickers))  # bez duplikatow, kolejnosc zachowana


def fetch(url, retries=4):
    """Zwraca liste wierszy (ts, o, h, l, c, v) albo None, gdy Yahoo nie ma takich danych."""
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=30) as resp:
                chart = json.load(resp)["chart"]
            break
        except urllib.error.HTTPError as e:
            if e.code in (404, 422):  # nieznany symbol albo zakres poza oknem 30 dni
                return None
            time.sleep(2 ** (attempt + 1))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            time.sleep(2 ** (attempt + 1))
    else:
        raise RuntimeError(f"{url}: brak odpowiedzi po {retries} probach")
    if chart.get("error") or not chart.get("result"):
        return None
    res = chart["result"][0]
    ts = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]
    rows = []
    for i, t in enumerate(ts):
        o, h, l, c, v = (q[k][i] for k in ("open", "high", "low", "close", "volume"))
        if None in (o, h, l, c, v):
            continue  # swieca bez transakcji
        rows.append((t, round(o, 4), round(h, 4), round(l, 4), round(c, 4), int(v)))
    return rows


def minute_jobs(data_dir, out, days_back=29):
    """Spolki i sesje do pobrania w 1-min: to, co strategia wybralaby w kazdym wariancie raportu."""
    import pandas as pd
    from dataclasses import replace
    from backtest import VARIANTS, Params, build_signals, daily_picks, load_universe, minute_path

    p = Params()
    sig = build_signals(load_universe(data_dir, p), p)
    since = dt.date.today() - dt.timedelta(days=days_back)
    sig = sig[sig["date"] >= since]
    picks = pd.concat(daily_picks(sig, replace(p, **kw), not kw.get("allow_short", False))
                      for _, kw in VARIANTS if kw.get("top_n", p.top_n) <= 20)
    jobs = []
    for sym, day in sorted(set(zip(picks["ticker"], picks["date"]))):
        p1 = int(dt.datetime(day.year, day.month, day.day, 9, tzinfo=dt.timezone.utc).timestamp())
        jobs.append((f"{sym} {day}", URL_1M.format(sym=sym, p1=p1, p2=p1 + 16 * 3600),
                     minute_path(out, sym, day)))
    return jobs


def main():
    ap = argparse.ArgumentParser()
    here = pathlib.Path(__file__).parent
    ap.add_argument("--universe", default=here / "universe.txt")
    ap.add_argument("--out", default=here / "dane")
    ap.add_argument("--minutowe", action="store_true", help="swiece 1-min dla spolek wybranych przez strategie")
    ap.add_argument("--pause", type=float, default=0.25, help="przerwa miedzy zapytaniami [s]")
    args = ap.parse_args()

    out = pathlib.Path(args.out)
    if args.minutowe:
        jobs = minute_jobs(out / "5m", out / "1m")
    else:
        jobs = [(sym, URL_5M.format(sym=sym), out / "5m" / f"{sym}.csv.gz")
                for sym in read_universe(args.universe)]
    ok, missing, failed = 0, [], []
    for n, (name, url, path) in enumerate(jobs, 1):
        try:
            rows = fetch(url)
        except RuntimeError as e:
            failed.append(name)
            print(e, file=sys.stderr)
            continue
        if not rows:
            missing.append(name)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path, "wt", newline="") as f:
            w = csv.writer(f)
            w.writerow(["ts", "open", "high", "low", "close", "volume"])
            w.writerows(rows)
        ok += 1
        if n % 50 == 0:
            print(f"{n}/{len(jobs)} ...", flush=True)
        time.sleep(args.pause)
    print(f"Pobrano: {ok}, brak danych w Yahoo: {len(missing)}, bledy sieci: {len(failed)}")
    if missing:
        print("Brak danych:", ", ".join(missing))
    if failed:
        print("Bledy:", ", ".join(failed))


if __name__ == "__main__":
    main()
