# Przekazanie projektu „Giełda” (stan na 9.12.2026)

Notatka dla kolejnej sesji Claude Code. Zawiera to, czego nie widać w kodzie: decyzje,
ustalenia i otwarte sprawy. Opis strategii i uruchomienia jest w `README.md`.

## Cel

Automat do krótkoterminowego handlu akcjami, bo właściciel nie ma czasu śledzić wykresów.
Kapitał na start: 1000–2000 USD. Etapy: backtest → konto demo → dopiero potem realne pieniądze.

## Decyzje i ustalenia

- **XTB odpada jako broker dla automatu**: wyłączył API 14.03.2025 i nie ma zamiennika.
  Konto w XTB zostaje do handlu ręcznego.
- **Kierunek: Interactive Brokers + płynne akcje USA.** GPW odrzucona (koszty, płynność, dane).
  Konto IBKR nie jest jeszcze założone.
- **Strategia v1 (wybicie z zakresu otwarcia + wolumen względny) nie pokazała przewagi.**
  Wynik ujemny we wszystkich 16 przebiegach; szczegóły w `wyniki/raport.txt`.
  - Trafność 15–17% przy progu opłacalności ok. 20% (średni zysk ok. 5 R, strata ok. 1,2 R).
  - Bez kosztów sygnał wychodzi około zera; koszty spychają go pod kreskę.
  - 39–50% transakcji kończy się na stopie w ciągu 5 minut od wejścia (stop 10% ATR jest ciasny).
  - Longi wypadły gorzej niż shorty; próba jest mała (ok. 170 transakcji na stronę), to może być szum.
- **Nie stroić parametrów na obecnych danych.** 45 sesji (5-min) i 21 sesji (1-min) to za mało;
  każda „poprawka” byłaby dopasowaniem do przypadku.
- **Żadnych realnych zleceń i żadnych kluczy brokera**, dopóki właściciel wyraźnie tego nie zmieni.

## Co jest zrobione

- `pobierz_dane.py`, `backtest.py`, `test_backtest.py` (16 testów), `eksport_dashboard.py`.
- Dashboard z wynikami backtestu: artefakt Claude „Giełda — dashboard strategii” (prywatny),
  kopia strony w `dashboard/index.html`. Dane dashboardu to pliki z `eksport_dashboard.py`;
  po nowym backteście trzeba je wgrać do artefaktu ponownie.
- Silnik sprawdzony ręcznie na przykładowych transakcjach; dane 5-min i 1-min są ze sobą zgodne.

## Uruchomienie na własnym komputerze

```bash
pip install pandas
cd gielda
python3 pobierz_dane.py && python3 pobierz_dane.py --minutowe
python3 backtest.py && python3 test_backtest.py
```

Dane (`dane/`) nie są w repozytorium. Yahoo trzyma świece 5-min z 60 sesji i 1-min z 30 dni,
więc ponowne pobranie da inny, przesunięty okres i inne liczby niż w `wyniki/`.

## Następny krok

Dłuższa historia: minimum 2 lata danych minutowych. Wymaga konta u dostawcy danych i klucza API
(kandydat: Massive, dawniej Polygon.io, plan darmowy). Dopiero na tych danych testować hipotezy:
szerszy stop, shorty, większa pozycja lub rzadsze transakcje.

## Otwarte sprawy

1. **Dostawca danych**: właściciel nie zdecydował, czy zakłada konto. Nie potwierdzono, czy plan
   darmowy Massive obejmuje dane minutowe.
2. **Konto IBKR** (demo jest darmowe): niezałożone. Minimum dla rachunku z dźwignią (2000 USD)
   i wdrożenie zniesienia reguły PDT w europejskim oddziale IBKR są niepotwierdzone.
3. **Repozytorium jest publiczne.** Właściciel chce prywatnego; zmiana widoczności wymaga uprawnień
   administratora konta. Rozważane przeniesienie na inne konto (patrz `PRZENIESIENIE.md`).
4. **Zewnętrzne pakiety skilli** (rozważane, nic nie zainstalowano):
   `Jakeschincariol/day-trader-skill`, `Jakeschincariol/trader-skill`,
   `christianjohnston-ai/claude-paper-trading`. Przeczytane tylko README. Ustalenie: instalować
   lokalnie, najwyżej jeden pakiet, wyłącznie paper trading, po przejrzeniu kodu skryptów.
   Rekomendowany: `claude-paper-trading` z kryterium oceny „3 miesiące względem SPY”.

## Preferencje właściciela

Odpowiedzi po polsku, krótko i konkretnie, z jawnym zaznaczeniem niepewności. Słabe założenia
wskazywać wprost. Bez zgadywania intencji.
