# Giełda — backtest strategii krótkoterminowej (akcje USA)

Projekt roboczy: sprawdzenie, czy strategia „wybicie z zakresu otwarcia na spółkach w grze”
(ORB + wolumen względny) nadaje się do zautomatyzowania na małym rachunku (1000–2000 USD).
Na razie to wyłącznie **backtest** — nic tutaj nie składa zleceń.

## Reguły strategii v1

1. Zakres otwarcia = pierwsza świeca 5-minutowa sesji (9:30–9:35 czasu nowojorskiego).
2. Filtry z 14 poprzednich sesji: cena > 5 USD, średni wolumen ≥ 1 mln akcji, ATR > 0,50 USD.
3. Wolumen względny (RVOL) = wolumen pierwszej świecy / średnia z 14 sesji; gramy N spółek
   o najwyższym RVOL (≥ 1).
4. Kierunek zgodny z pierwszą świecą; wejście zleceniem stop 1 cent za zakresem otwarcia.
5. Stop loss 10% ATR od wejścia; wyjście na stopie albo na zamknięciu sesji.

Źródło pomysłu: Zarattini, Barbon, Aziz (2024), *A Profitable Day Trading Strategy For The
U.S. Equity Market*.

## Uruchomienie

```bash
python3 pobierz_dane.py             # świece 5-min, 60 sesji, ok. 660 spółek (kilka minut)
python3 pobierz_dane.py --minutowe  # świece 1-min dla spółek wybranych przez strategię (30 dni)
python3 backtest.py                 # raport na ekran i do wyniki/
python3 test_backtest.py            # testy silnika
python3 eksport_dashboard.py        # pliki JSON dla dashboardu (wyniki/dashboard/)
```

Wymaga Pythona 3 z `pandas`. Dane trafiają do `dane/` (poza repozytorium).

## Założenia kosztowe

- prowizja IBKR tiered: 0,0035 USD/akcję, min. 0,35 USD, maks. 1% wartości zlecenia,
- opłaty giełdowe i rozliczeniowe: szacunkowo 0,003 USD/akcję,
- poślizg na każdej realizacji: 2 punkty bazowe ceny, nie mniej niż 1 cent.

## Ograniczenia, o których trzeba pamiętać

- **Krótki okres**: Yahoo daje świece 5-min z 60 sesji i 1-min z 30 dni. To za mało, żeby
  cokolwiek przesądzić — jeden rynkowy miesiąc to nie próba.
- **Niepewność wewnątrz świecy**: przy stopie 10% ATR często nie wiadomo, czy w świecy wejścia
  najpierw było wybicie, czy dołek. Raport podaje dwa skrajne założenia (pesymistyczne
  i optymistyczne); prawda leży między nimi. Część B (świece 1-min) zawęża ten rozrzut.
- **Uniwersum**: ok. 660 dużych i średnich spółek z listy `universe.txt`, a nie cały rynek
  (badanie źródłowe: ponad 7000 spółek, lata 2016–2023).
- **Yahoo Finance** to nieoficjalne źródło; wystarcza do pierwszego testu, nie do handlu.
- Tylko całe akcje: spółka droższa niż budżet na pozycję jest pomijana.

## Pliki

| Plik | Zawartość |
|---|---|
| `PRZEKAZANIE.md` | stan projektu, decyzje i otwarte sprawy dla kolejnej sesji |
| `universe.txt` | lista spółek |
| `pobierz_dane.py` | pobieranie notowań z Yahoo |
| `backtest.py` | silnik strategii, portfel, raport |
| `test_backtest.py` | testy na ręcznie zbudowanych świecach |
| `eksport_dashboard.py` | eksport wyników do plików dashboardu |
| `dashboard/index.html` | kopia strony dashboardu (artefakt Claude „Giełda — dashboard strategii”) |
| `wyniki/raport.txt` | ostatni raport |
| `wyniki/transakcje_*.csv`, `wyniki/kapital_*.csv` | transakcje i kapitał dla wariantu „2000 USD, 2 spółki” |
