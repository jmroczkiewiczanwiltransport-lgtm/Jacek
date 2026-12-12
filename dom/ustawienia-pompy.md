# Pompa ciepła — dziennik ustawień

Zapis tego, co i kiedy zostało zmienione w sterowniku, żeby po sezonie dało się
odtworzyć decyzje. Sterownik: ACOND THERM, sw 160.36, panel pod `192.168.88.9`.

## 30.08.2026 — przygotowanie do sezonu

Cel: przesunąć grzanie na godziny własnej produkcji z fotowoltaiki. Taryfa G11
(płaska cena), więc noc nie jest tańsza — jedyne, co się opłaca, to zużywać własny
prąd zamiast go oddawać. W net-billingu oddana kilowatogodzina jest warta trzy do
czterech razy mniej niż kupiona, a w lipcu 2026 oddane 1066 kWh było warte 0 zł.

Wszystkie trzy harmonogramy były **skonfigurowane, ale wyłączone**.

| Harmonogram | Ustawienie | Stan po zmianie |
|---|---|---|
| Grzanie CWU (`PAGE118`) | **10:00–15:00 wszystkie dni** (od 26.10) | **włączony** |
| Temperatura wody grzewczej (`PAGE117`) | **10:00–15:00 wszystkie dni, 45,0 °C** (od 26.10) | **włączony, ale bezczynny** |
| Temperatura pokojowa (`PAGE116`) | okna wieczorne 16:00–18:00, 19–20 °C | wyłączony — celowo |

Harmonogram temperatury pokojowej zostaje wyłączony świadomie: przy ogrzewaniu
podłogowym głębokie obniżenia nocne szkodzą, bo jastrych stygnie godzinami, a potem
pompa odrabia to dużą mocą przy gorszej sprawności. Jedna stała nastawa przez dobę
jest dla podłogówki lepsza.

Godziny ujednolicone na **10:00–16:00 we wszystkich dniach obu harmonogramów**. Zastane
ustawienia miały trzy różne warianty w tygodniu i start o 12:00, co przesypiało szczyt
produkcji — z danych godzinowych za lipiec 2026 najwięcej energii szło do sieci
o 10:00, 11:00 i 12:00.

Szersze okno nic nie kosztuje: okno nie mówi, jak długo pompa grzeje, tylko kiedy wolno
jej zacząć. Pompa dogrzewa do nastawy i staje. Przy taryfie G11 grzanie o 15:30 kosztuje
tyle samo co o 21:00, więc szerokie okno wyłącznie zmniejsza ryzyko zimnej wody przy
włączonej blokadzie.

Poprawione przy okazji: sobotnie okno 07:31–08:30 w harmonogramie wody grzewczej
(przypadkowy wpis) wyzerowane do 00:00–00:00.

Kłódka przy ikonie kranu na ekranie CWU pokazuje stan blokady na żywo: zamknięta poza
oknem, otwarta w oknie. Przydaje się do sprawdzenia, czy zmiana weszła.

### Stan wyjściowy liczników

Spisany przed sezonem, do porównania w lutym:

| Licznik | 30.08.2026 |
|---|---|
| Energia elektryczna | 4506 kWh |
| Motogodziny sprężarki | 6039 h |
| Motogodziny wentylatora | 6108 h |
| Biwalencja 1 (grzałka) | 119 h |
| Biwalencja 2 (grzałka) | 43 h |
| Motogodziny CWU | 1218 h |

Najważniejszy jest przyrost biwalencji: grzałka robi kilowatogodzinę ciepła
z kilowatogodziny prądu, pompa z jednej trzeciej.

## 27.09.2026 — pierwsze tygodnie sezonu

**Próg końca sezonu grzewczego: 14,5 → 12,8 °C**, zmienione świadomie przez
Jacka. Sezon rusza, gdy średnia zewnętrzna spadnie poniżej progu — niższy próg
odsuwa start o jakieś dwa tygodnie (z początku na połowę października). Dom przy
średniej 15 °C trzyma 21,8 °C bez grzania, więc zwłoka nic nie kosztuje
w komforcie, a oszczędza.

**Nastawa pokojowa:** 20 września podniesiona z letnich 15,3 na 21 °C, ale
27 września sterownik pokazuje **19,4**. Wartość do ustalenia i zapisania tutaj,
gdy Jacek zdecyduje.

### Odczyt licznika

| | 30.08.2026 | 27.09.2026 | przyrost |
|---|---|---|---|
| Energia elektryczna | 4506 kWh | 4540 kWh | **+34 kWh / 4 tyg.** |

Nieco ponad kilowatogodzina na dobę, przy ogrzewaniu jeszcze nieruszonym — to
jest koszt samej ciepłej wody i punkt odniesienia dla pierwszego miesiąca
z grzaniem.

### Sprawy techniczne

Sterownik zmienił adres w sieci (9 → 8 → 23) i przez trzy tygodnie panel nie
zbierał danych — stąd dziura w historii od 2 do 27 września. Odnalazł się
dopiero po adresie MAC (`f8:dc:7a:7d:24:89`). Panel robi to teraz sam.
**Rezerwacja adresu w routerze wciąż niezrobiona** i to ona usunęłaby przyczynę.

## 17–18.10.2026 — pierwszy mierzony weekend

Nastawa pokojowa podniesiona z 18,1 na **20,5 °C** w sobotę rano. Przez cały
weekend bez zmian — pierwszy pomiar przy jednej, stałej wartości.

### Przebieg i liczby

| Chwila | Licznik | W domu | Na dworze |
|---|---|---|---|
| sob. 07:43 | 4565 kWh | 18,7 °C | 6,7 °C |
| sob. 12:15 | 4569 kWh | — | — |
| sob. 21:15 | 4573 kWh | 20,1 °C | 9,8 °C |
| nd. 00:38 | 4575 kWh | **20,5 °C** | 9,9 °C |
| nd. 08:37 | 4578 kWh | 20,9 °C | 9,7 °C |
| nd. 10:29 | 4579 kWh | 21,0 °C | 11,8 °C |

**Podniesienie domu o 1,8 °C kosztowało 10 kWh** — tyle, ile cała doba
utrzymywania. Dom doszedł do nastawy przed północą, czyli po jakichś
czternastu godzinach.

**Utrzymanie: 3 kWh przez osiem godzin nocy**, czyli **0,37 kWh/h** przy 20,5 °C
w domu i 9–10 °C na dworze. W przeliczeniu na dobę około **9 kWh**.

Po naładowaniu płyty dom przestrzelił do 20,9–21,0 °C i pompa zeszła z 7,2 kW
do 1,35 kW. Przestrzelenie jest normalne — beton oddaje to, co wziął.

### Harmonogramy — stan faktyczny odczytany ze sterownika

**Poprawka do wcześniejszych notatek: okno to 10:00–16:00, nie 12:00–14:00.**

| Harmonogram | Stan | Godziny | Wartość |
|---|---|---|---|
| Temperatury wody grzewczej | włączony | codziennie 10:00–16:00 | 45,0 °C |
| Blokada ogrzewania CWU poza harmonogramem | włączona | codziennie 10:00–16:00 | CWU 45,0 °C |
| Temperatury pokojowej (obieg 1) | **wyłączony** | stare okna wieczorne | 19,0–20,0 °C |

Harmonogram wody grzewczej **nadpisuje termostat pokojowy**. Zmierzone 18.10
o 10:29: w domu 21,0 °C przy nastawie 20,5, a pompa i tak grzała 4,7 kW,
bo woda szła na 45 °C (o 8:37 było 24,8 °C, o 10:29 już 40,4 °C). Krzywa
pogodowa chciałaby wtedy około 28 °C.

### Zimny prysznic — poprawione

Blokada CWU od 16:00 do 10:00 okazała się za ostra. Zbiornik stygnie
**0,7 °C na godzinę**: z 45 °C o 16:00 schodzi do 33 °C nad ranem. Woda pod
prysznicem o siódmej była za chłodna.

Rozwiązanie: **okno poranne 05:00–07:00** w pierwszym, dotąd pustym wierszu
harmonogramu CWU. Koszt około 0,8–1 kWh z sieci dziennie, bo o piątej rano
paneli nie ma. Samo podniesienie temperatury zbiornika z 45 na 50 °C nie
wystarczy — rano i tak byłoby około 38 °C.

Wieczorna kąpiel jest bezpieczna: ostatnie dogrzanie o 16:00, o dwudziestej
zbiornik ma jeszcze około 42 °C.

### Pogoda i czego ten weekend nie zmierzył

**Niedziela 18.10 cały dzień pod cienką, równą warstwą chmur** — bez cieni,
produkcja rzędu 30–40 % pogodnego dnia. Czyli zmierzyliśmy strategię
południowego podbicia w jej **najgorszym przypadku**: 45 °C wody przez sześć
godzin, z obniżoną sprawnością, głównie za prąd z sieci.

Zostawione celowo, żeby mieć z czym porównać dzień słoneczny.

### Czujnik zewnętrzny stoi w słońcu

17.10: **6,7 °C o 8:08 i 17,4 °C o 12:15**, przy średniej dobowej 11,5 °C.
Jedenaście stopni skoku w cztery godziny w połowie października to nie
powietrze, tylko nasłoneczniona obudowa.

Działa przeciwko strategii południowej: sterownik dobiera temperaturę wody po
tym odczycie, więc **im mocniej świeci, tym bardziej odpuszcza** — dokładnie
wtedy, gdy prąd jest z paneli. Do sprawdzenia, po której stronie elewacji wisi.

### Sprawy techniczne

Panel przez dwa dni pokazywał świeże dane i **nie zapisywał ani jednego
wiersza** — wątek zbierający padł po cichu na nieoczekiwanym wyjątku, bo
łapaliśmy wyłącznie `OSError`. Poprawione: pętla łapie wszystko, a panel
zapala ostrzeżenie, gdy historia nie rośnie od kwadransa.

Chodziły też **dwa panele naraz**, oba pukające pod nieaktualny adres
`192.168.88.8` (pompa jest na `.23`). Znajduje ją po MAC-u, ale to kolejny
argument za rezerwacją w routerze.

Dołożony **dziennik palenia w kominku** — przycisk w panelu, zapis do
`kominek.csv`, pas na wykresie ostatniej doby.

## 18.10.2026 wieczorem — monitoring na komputerze stacjonarnym

Panel przeniesiony z laptopa na stacjonarny. Przy okazji wyszły trzy rzeczy.

### Dziury w historii to nie był wyłączony laptop

Najpierw tak to zdiagnozowałem i **była to zła diagnoza**. Dane mówią inaczej:

| Dzień | Od | Do | Wpisów | Powinno być |
|---|---|---|---|---|
| 12.10 | 00:04 | 23:19 | 49 | ~280 |
| 14.10 | 00:00 | 23:58 | 64 | ~288 |
| 15.10 | 00:03 | **00:53** | 11 | ~288 |
| 17.10 | **21:08** | 23:59 | 35 | — |
| 18.10 | 00:04 | 19:09 | **230** | 230 ✓ |

Zapisy ciągną się przez całą dobę, tylko jest ich pięć razy za mało. Wyłączony
komputer zostawiłby jedną dziurę, nie dwieście małych. To był wątek zbierający,
który padał i wracał. **15.10 o 00:53 padł na dobre** i nie zapisał nic aż do
21:08 w sobotę — czyli do chwili, gdy ruszyła poprawiona wersja. Od tamtej
godziny 265 wpisów bez przerwy. Pierwszy taki ciąg w tej historii.

Wniosek na przyszłość: **zanim zwalisz dziurę na sprzęt, popatrz na rozkład
wpisów w dobie.** Awaria programu i wyłączony komputer wyglądają inaczej.

### Liczniki nie zapisały się ani razu przez półtora miesiąca

W paczce z laptopa nie było `liczniki.csv`. Odliczanie doby szło od zegara
`monotonic`, czyli od **włączenia komputera**, a nie od startu panelu — przy
komputerze gaszonym na noc warunek „minęła doba" nie spełniał się nigdy.
Naprawione: pierwszy spis idzie przy pierwszym obiegu pętli, więc każde
uruchomienie zostawia odczyt.

### Antywirus na stacjonarnym zgłosił trojana

Podejrzany jest `autostart.szablon.vbs` — skrypt VBS, który startuje
z autostartu i odpala ukryte okno `cmd` (`shell.Run ..., 0, False`). To jest
podręcznikowy kształt droppera; heurystyka zapala się od samej formy, nie od
treści. **Do wymiany na `pythonw.exe`** — robi to samo, a jest normalnym,
podpisanym programem. To nie jest obchodzenie antywirusa, tylko usunięcie
rzeczy, która słusznie wygląda podejrzanie.

### Mina w `_URUCHOM-PANEL.bat`

Plik wciąż podaje `http://192.168.88.8/PAGE115.XML` — stary adres pompy,
sprzed przeprowadzki na `.23`. Pod ósemką siedzi teraz **monitor domofonu**.
Panel działa, bo najpierw sięga po adres z `adres-pompy.txt`, ale gdyby `.23`
kiedyś zamilkło, zacznie pukać do domofonu. Do poprawienia.

### Oba okna grzania przesunięte na 11:00

Wieczorem przestawione w sterowniku, z 10:00 na 11:00, koniec bez zmian o 16:00:

- `PAGE117.XML` — temperatura wody grzewczej, 45 °C, siedem dni, 10:00–15:00
- `PAGE118.XML` — blokada ogrzewania CWU poza harmonogramem, 45 °C, siedem dni, 10:00–15:00

Powód: o dziesiątej w październiku panele dopiero ruszają, więc ta godzina była
grzaniem z sieci. Od środy porównamy z danymi godzinowymi Enei za 17–18.10, czyli
jeszcze sprzed zmiany — i wtedy będzie widać, ile ta godzina naprawdę kosztowała.

Razem z tym zmieniłem `OKNO_GRZANIA` w panelu na `(11, 16)`, żeby kafel „Słońce"
liczył sumę promieniowania dla tego samego okna, co sterownik.

**Uwaga na pomyłkę przy klikaniu:** strona harmonogramu pokojowego wygląda
prawie identycznie jak ta z wodą grzewczą. Różnica jest w wierszu TEMPERATURE —
**45,0** to woda, **19–20** to pokój. Pokojowy ma zostać wyłączony; włączenie go
nadpisałoby nastawę 20,5 starymi oknami z zeszłego sezonu.

### Stan na teraz

Panel chodzi z `C:\Users\jacek\Downloads\PanelPompy` — **tymczasowo**, bo
tak wylądował rozpakowany zip. Do przeniesienia do `%LOCALAPPDATA%` razem
z autostartem. Pogoda z Open-Meteo działa: o zmroku czujnik 10,9 °C przy
modelu 11,2 °C, czyli zgodnie. Dzień wyszedł pośredni — 1,4 kWh/m² w oknie
10:00–16:00 przy zachmurzeniu 91 %.

## 19.10.2026 — pierwszy zmierzony dzień z oknem 11:00–16:00

Poniedziałek, dom pusty, pogodnie (prognoza 2,1 kWh/m²). Pierwszy dzień
z przesuniętymi harmonogramami i pierwszy policzony co do godziny.

| | |
|---|---|
| Prąd z licznika | **6 kWh** (4582 → 4588) |
| Ciepło oddane | **25,1 kWh** |
| **COP dobowy** | **4,2** |
| Ciepło w oknie 11:00–16:00 | **19,0 kWh (76 %)** |
| Prąd w oknie | 4 z 6 kWh |

Do 11:00 pompa nie zrobiła nic — jedenaście godzin postoju, licznik bez ruchu.
O 11:07, siedem minut po otwarciu okna, ruszyła od ciepłej wody: 38,4 → 46,1 °C
w 35 minut. Potem, od 12:47 do 20:18, praca ciągła ze szczytem **6,5 kW**
o 13:50 i zejściem do 1,3 kW wieczorem.

**Strategia południowa działa.** Trzy czwarte ciepła powstaje w oknie, w którym
pracują panele.

### Pas martwy termostatu pokojowego — zmierzony

Twierdziłem rano, że powyżej nastawy pompa nie ruszy. **Było to zbyt
kategoryczne.** Z dwóch dni widać:

- zatrzymuje się przy **+1,1 °C** nad nastawą (18.10, 21,6 przy 20,5),
- wraca przy **+0,6 °C** (19.10, 21,1 przy 20,5).

Czyli pas martwy to około pół stopnia. Wieczorne grzanie powyżej nastawy nie
jest błędem, tylko normalną pracą w tym paśmie.

### Czujnik zewnętrzny — 19,6 °C o 12:22

O 12:22 pokazał **19,6 °C**, o 13:57 — **9,9 °C**. Dziesięć stopni w półtorej
godziny to nie powietrze, tylko stygnąca ściana. Dokładnego błędu nie ma, bo
zapis pogody ruszy dopiero po podmianie plików.

### Dwie rzeczy niewyjaśnione

**Postój 11:47–12:42, 55 minut w środku słońca.** Sprawdzona i **odrzucona**
hipoteza, że to przekroczenie progu „koniec sezonu grzewczego" (13,9 °C):
18.10 czujnik był ponad progiem od 11:24 do 14:00 i pompa grzała normalnie,
nawet 4,5 kW. Najprawdopodobniej opóźnienie po cyklu CWU — ale to zgadywanie.

**CWU poszło do 53,8 °C**, dziewięć stopni ponad nastawę 45. Drugi cykl ruszył
o 14:07. Może antylegionella, poniedziałek by pasował. Do sprawdzenia
w sterowniku.

## 18.10.2026 — ile z rachunku to naprawdę pompa

Pierwsze zestawienie danych godzinowych Enei z własnym pomiarem pompy. Niedziela,
dane „po bilansowaniu":

| | kWh | udział |
|---|---|---|
| **Cały dom** (Enea) | **18,355** | 100 % |
| Pompa ciepła (licznik sterownika) | **7,0** | **38 %** |
| **Reszta domu** | **11,4** | **62 %** |

Oddane przed bilansowaniem 2,376 kWh, po bilansowaniu **0,000** — bilansowanie
godzinowe skasowało wszystko. To samo 17.10: 2,589 → 0,028. **Autokonsumpcja
jest praktycznie stuprocentowa**, czyli dokładnie to, o co chodzi w net-billingu.

**Wniosek, który zmienia priorytety:** pompa to mniej niż dwie piąte rachunku.
Harmonogramy, krzywa i nasłoneczniony czujnik dotyczą tej mniejszej części.

Pompa pracowała 18.10 przez siedemnaście godzin bez przerwy, od północy do
17:00, ale na minimum — po około **0,4 kWh na godzinę**. Potem stanęła o 17:42
i do końca doby nie wzięła nic.

A najwyższy słupek Enei tego dnia to **godzina 21**, i godziny 18–23 są
wszystkie wysokie. Pompa w żadnej z nich nie pracowała. **Wieczorny szczyt to
dom, nie ogrzewanie** — i to po pełnej cenie, bo po ciemku.

**Do ustalenia:** co składa się na te 11,4 kWh. Najprościej odczytać w aplikacji
Enei wartość dla godziny 3:00 (pobór podstawowy) i 21:00 (szczyt), odjąć 0,4 kWh
pompy. Wysoki pobór podstawowy to zwykle najtańsza oszczędność, jaka istnieje.

## 20.10.2026 — skąd się biorą te 11,4 kWh „reszty domu"

Z danych godzinowych Enei za 18.10, po odjęciu pompy (0,41 kWh/h przy pracy
na minimum):

| Godzina | Enea | Pompa | Dom |
|---|---|---|---|
| 3:00 (pobór podstawowy) | 0,694 kWh | 0,41 | **0,28 kWh/h ≈ 280 W** |
| 21:00 (szczyt) | 1,428 kWh | 0 (stała) | **1,43 kWh**, z tego ~1,15 to aktywność |

**280 W non stop to 6,7 kWh na dobę — prawie 60 % „reszty domu".** W skali roku
2450 kWh, około 2200 zł. Większość rachunku poza ogrzewaniem to nie pralka,
tylko rzeczy, które po prostu stoją i ciągną.

Jacek wskazał składniki: **rekuperacja chodząca 24 h**, **osobna lodówka na
napoje**, oraz **ledy wokół domu, automat 19:30–22:30** (te ostatnie nie wchodzą
do poboru nocnego, ale trafiają w najdroższe godziny doby).

**Rekuperacji nie ruszamy** — odzyskuje więcej ciepła, niż zużywa prądu. Do
sprawdzenia: stan filtrów (zapchane podnoszą pobór o połowę) i czy jest
elektryczna nagrzewnica wstępna. Taka grzałka bierze 500–1500 W i włącza się
przy mrozie; w styczniu zobaczymy ją jako skok poboru nocnego.

**Metoda pomiaru bez żadnego sprzętu:** wartość godziny 3:00 w aplikacji Enei to
czysty pobór podstawowy. Wyłączyć badane urządzenie na jedną dobę i porównać
z poprzednią nocą. Odpowiedź przychodzi z dwudniowym opóźnieniem, ale jest
dokładna.

### Zmiany wprowadzone

- **20.10 wieczorem:** ledy ograniczone do frontu domu i do najniższej jasności
  (było: całość, pełna jasność, 19:30–22:30). Porównanie: godzina 21:00
  z 18.10 = 1,428 kWh, pompa wtedy stała.

### Uwaga o koszcie samego monitoringu

Stacjonarny komputer chodzi od 18.10 przez całą dobę i **wszedł do poboru
podstawowego**. Przy typowym biegu jałowym 60–80 W to 1,5–2 kWh dziennie,
czyli 40–55 zł miesięcznie — możliwe, że więcej, niż wynosi cała oszczędność
z poprawienia nasłonecznionego czujnika. Do zmierzenia watomierzem; docelowo
panel wart przeniesienia na coś, co bierze 3 W zamiast siedemdziesięciu.

## 19–23.10.2026 — błąd czujnika zmierzony, i czego przy okazji nie zauważyliśmy

Pierwszy tydzień, w którym panel zapisywał **jednocześnie** odczyt czujnika
i temperaturę z modelu. 1035 par pomiarów w odstępie do 7,5 minuty.

### Krzywa błędu — średnia z pięciu dni

| Godzina | Różnica czujnik − model |
|---|---|
| 00:00–08:00 | **−0,3 … +0,3** (zero) |
| 10:00 | +1,0 |
| 11:00 | +1,4 |
| 12:00 | +2,6 |
| **13:00** | **+2,9** |
| 14:00 | +0,8 |
| 16:00 | +0,6 |

**W nocy czujnik mówi prawdę.** To obala moją hipotezę z 20.10, postawioną na
podstawie jednego odczytu o 01:17, że nagrzana ściana oddaje mu ciepło przez
całą noc. Pięć dni danych tego nie pokazuje — tamten odczyt był wyjątkiem.

**Cały błąd to bezpośrednie słońce, od 9:00 do 14:00.** Potwierdza to rozkład
dzienny:

| Dzień | Szczyt różnicy | Czujnik | Model | Pogoda |
|---|---|---|---|---|
| 21.10 | **+6,9** o 13:24 | 23,5 | 16,6 | słonecznie |
| 23.10 | **+7,6** o 13:30 | 20,7 | 13,1 | słonecznie |
| 20.10 | +1,3 | — | — | 100 % chmur |
| 22.10 | +0,7 | — | — | 100 % chmur |

**Siedem stopni w południe przy słońcu, zero przy chmurach.** Sprawa
rozstrzygnięta: daszek osłonowy albo przewieszenie na ścianę północną.

### Zużycie dobowe

| Dzień | kWh | Czas pracy | Śr. zewn |
|---|---|---|---|
| 19.10 | 7 | 12 h | 8,6 °C |
| 20.10 | ~6 | 16 h | 8,5 °C (zanik prądu) |
| 21.10 | **2** | 2,5 h | 14,5 °C |
| 22.10 | **9** | **24 h** | 10,3 °C |
| 23.10 | 5 (do 19:20) | 10,5 h | 8,9 °C |

### Zbiornik CWU stoi zimny przez pół doby

Znalezione przy okazji, nie szukane:

```
21.10  18:00   44 → 24 → 20 °C      ← kąpiel opróżniła zbiornik
       19:00–23:00     19–20 °C
22.10  00:00–11:00     19–20 °C     ← jedenaście godzin
23.10  06:00   40 → 24 °C           ← poranny prysznic
       07:00–12:00     20–24 °C     ← pięć godzin
```

**Blokada CWU nie pozwala dogrzać zbiornika przed 11:00**, więc po każdym
większym poborze dom zostaje bez ciepłej wody do południa. Przesunięcie okna
z 10:00 na 11:00 (19.10) wydłużyło tę dziurę o godzinę — skutek uboczny
optymalizacji, którego nie przewidziałem.

**Porzucone 26.10: okno CWU 05:00–07:00** w pustym górnym rzędzie `PAGE118.XML`.
Grzanie wody o piątej rano to grzanie z sieci, przed wschodem słońca — czyli
dokładnie to, co wycięliśmy z ogrzewania domu przez `nastawa_noc`. Wracamy do
tematu dopiero, jeśli zabraknie ciepłej wody; niech zadecyduje brak wody,
a nie przeczucie.
Koszt około 0,5 kWh na dobę z sieci.

### Licznik energii cofa się przy zaniku prądu

20.10: **4595 kWh o 16:06 → 4590 kWh po powrocie prądu.** Sterownik zapisuje
licznik do pamięci trwałej tylko co jakiś czas. Te 5 kWh nigdy się nie pojawi;
przyrost miesięczny będzie o tyle zaniżony. Licznik jest wiarygodny **między**
zanikami, nie **przez** nie. Panel tego nie wykrywa i pokazał wtedy „1,0 kWh"
zamiast rzeczywistych ~6 — do poprawienia w kodzie.

### 21.10 — pierwszy dzień z prawdziwym oddaniem do sieci

Enea, po bilansowaniu: pobrana 7,733 kWh, **oddana 2,988 kWh**. Wcześniej
bilansowanie godzinowe kasowało oddanie do zera (17.10: 2,589 → 0,028;
18.10: 2,376 → 0,000).

Powód: pompa przepracowała tego dnia **2,5 godziny**, bo było ciepło,
a nasłoneczniony czujnik pokazywał w południe 23,5 °C. Panele produkowały,
dom nie miał co z tym zrobić, nadwyżka poszła do sieci — a w net-billingu
wraca droższa.

**Kierunek na przyszłość:** w dni, gdy pompa nie ma czego grzać, nadwyżkę
opłaca się wsadzić w zbiornik CWU zamiast oddawać. Podniesienie go z 45 na
55 °C zmieściłoby około 2 kWh, czyli dokładnie tyle, ile wtedy uciekło.
Do przemyślenia razem z antysepsą i spadkiem COP przy gorętszej wodzie.

## 23.10.2026 wieczorem — automat słoneczny włączony

Po obserwacji Jacka („pompa za mało pracuje w dzień, dziś grzała w nocy, a w dzień
na słońcu grzała tylko wodę") — potwierdzonej co do godziny w danych — włączone
sterowanie nastawą z panelu.

```json
{"wlaczone": true, "okno": [10, 16], "prog_kwh": 1.5,
 "nastawa_slonce": 22.0, "nastawa_baza": 20.0}
```

Baza zmieniona z 20,5 na **20,0 °C**. Przy okazji sprawdzone na żywo, że
sterownik przyjmuje serię impulsów po 0,1 °C — droga 20,5 → 20,0 doszła
dokładnie do celu. To był jedyny element, którego nie dało się sprawdzić
na atrapie.

**Harmonogram pokojowy w sterowniku zostaje wyłączony.** Jacek chciał go
włączyć, ale automat w panelu robi to samo, a dodatkowo wie, czy dziś świeci —
sterownik ustawiałby 22 °C także w dzień pochmurny, co jest czystą stratą.

**Do porównania w niedzielę:** czy zużycie przesunęło się z nocy na okno
10:00–16:00. Punkt odniesienia — 23.10: noc 9,8 kWh ciepła, okno 6,3 kWh,
popołudnie 13:00–19:00 zero.

## Ile daje słońce w ciągu roku — i dlaczego stały próg nie wystarczy

Zmierzone u Jacka (prognoza Open-Meteo, okno grzania i cała doba):

| Dzień | W oknie | Doba | Jaki był |
|---|---|---|---|
| 23.10 | **1,7** | **2,3** | bezchmurny, czujnik +7,6 °C |
| 21.10 | **1,42** | 1,9 | bezchmurny, czujnik +6,9 °C |
| 22.10 | 0,33 | 0,45 | 100 % chmur |
| 20.10 | 0,33 | 0,50 | 100 % chmur |

**Sufit na koniec października to ~1,8 kWh/m² w oknie, ~2,3 na dobę.** Słońce
stoi wtedy 26° nad horyzontem, model pokazał w południe 400 W/m².

Dzień bezchmurny przez rok, cała doba:

| czerwiec | marzec / wrzesień | październik | listopad | grudzień |
|---|---|---|---|---|
| 7–8 | 4–5 | 2,2 | 1,2 | **0,8** |

### Błąd w automacie słonecznym, do poprawienia przed listopadem

**Próg `prog_kwh = 1.5` przestanie działać.** W grudniu nawet bezchmurny dzień
da około 0,8 — połowę progu. Automat nie włączy się ani razu przez całą zimę,
choćby świeciło bez jednej chmury.

Próg ustawiłem na podstawie pięciu październikowych dni i nie sprawdziłem, co
będzie za sześć tygodni.

**Rozwiązanie:** kryterium względne zamiast bezwzględnego. Z szerokości
geograficznej i daty da się policzyć, ile maksymalnie może dać słońce tego dnia
— bez dodatkowej usługi, sama astronomia. Warunek brzmiałby wtedy „dziś będzie
ponad 60 % tego, co w tym dniu możliwe" i działałby jednakowo w czerwcu
i w grudniu.

Do zrobienia **przed 1 listopada**. Do tego czasu 1,5 jest w porządku.

### Przy okazji: próg 1,5 pomija dni, na których zysk byłby największy

21.10 miało 1,42 — odpadło o osiem setnych. A był to akurat dzień, w którym
pompa przepracowała 2,5 godziny i **3 kWh poszły do sieci** zamiast do domu.
Czyli dzień, na którym automat zarobiłby najwięcej. Po tygodniu obserwacji
warto zejść do 1,2.

### 24.10.2026 — schody zamiast jednej nastawy, i czas zimowy

Jedna nastawa na całe okno marnuje jego brzegi. O 9:00 i o 14:30 panele dają
ułamek tego, co w południe; grzanie do 22 °C o tych porach dobiera prąd z sieci
dokładnie wtedy, gdy nie ma nadwyżki.

Stąd dwa poziomy: **21,5 °C na całe okno, 22,0 °C w szczycie**. Szczyt wybrany
z pomiaru, nie z intuicji — promieniowanie w Dąbrówce kulminuje o 12:44 czasu
letniego, czyli **11:44 czasu zimowego**. Blok 10:00–12:30 zimowego obejmuje
godziny przed kulminacją, bo jastrych odbiera ciepło z opóźnieniem — podłoga
nagrzana o 11:00 oddaje je o 14:00.

Dziś w nocy zmiana czasu, więc całe okno schodzi o godzinę: `[10, 16]` → `[9, 15]`.
**Słońce zegarka nie przestawia.** Gdyby okna nie ruszyć, automat grzałby
godzinę po szczycie i kończył, gdy produkcja już spada.

To samo w sterowniku zrobione 26.10 wieczorem: harmonogramy `PAGE117`
i `PAGE118` przestawione z 11:00–16:00 na 10:00–15:00, wszystkie siedem dni.

### 24.10.2026 — pierwszy pełny dzień automatu, zmierzony

| | |
|---|---|
| pompa stała | 00:00–10:07, dziesięć godzin |
| strata w tym czasie | 21,6 → 20,8 °C, czyli **0,08 °C/h** |
| automat ruszył | 10:07:43, nastawa 20,0 → 22,1 |
| okno 10:07–16:05 | **37,1 kWh ciepła za 7 kWh prądu — COP 5,3** |
| poza oknem przez dobę | 0,6 kWh ciepła |
| CWU | podgrzane 11:07–13:00, 37,6 → 45,8 °C |

**Całe dzienne ciepło domu zmieściło się w sześciu godzinach okna.**

**Nastawa nie jest włącznikiem, tylko przesunięciem temperatury wody.** Pokój
doszedł w oknie najwyżej do 21,4 °C przy nastawie 22,1 — pompa jechała bez
przerwy i nawet się nie zbliżyła. Schody w środku okna nie każą jej grzać
dłużej, tylko goręcej, a gorętsza woda to gorszy COP. Ich sens jest taki, że
przesuwają kilowatogodziny na godziny, za które płaci dach.

**Jastrych oddaje jeszcze cztery godziny po wyłączeniu.** Pompa stanęła
o 16:05 przy 21,4 °C, pokój rósł do **22,0 °C o 19:46** i tak został.

**Okno było dobrze postawione.** Godziny z promieniowaniem ≥150 W/m² to
dokładnie 10:00–16:00 czasu letniego — czyli całe okno. Najlepszy blok 2,5 h
liczony z pomiaru: **10:30–13:00 czasu zimowego** (0,87 kWh/m² dnia 23.10
i 0,83 dnia 24.10), ale przewaga nad 10:00–12:30 to 1–4 %. Optimum jest płaskie.

**Dwie usterki, obie naprawione w kodzie:**

Prognoza drgała w oknie między 1,53 a 1,68 kWh/m² przy progu 1,50. Jeden
schodek niżej i nastawa spadłaby o dwa stopnie w południe, żeby zaraz wrócić.
Werdykt zapada teraz raz, przy wejściu w okno.

Zapis impulsowy przestrzelił: kazaliśmy 22,0, sterownik stanął na 22,1.
Rozpoznawanie ręcznej zmiany miało ten sam próg co zapis (0,15 °C), więc przy
przestrzeleniu o dwa impulsy automat uznałby to za cudzą rękę i zamilkł na
resztę dnia. Teraz ręczną zmianą jest dopiero 0,5 °C.

**Próg zejdzie z 1,5 na 1,2 kWh/m².** Z sześciu dni pomiarów: 19.10 — 1,89,
21.10 — 1,42, 23.10 — 1,70, 24.10 — 1,60, a dni naprawdę pochmurne (20.10
i 22.10) miały 0,3–0,5. Próg 1,2 łapie wszystkie cztery pogodne i żadnego
pochmurnego. Przy 1,5 wypadłoby 21.10 — dzień, w którym 3 kWh poszły do sieci.

**Do obserwacji: dom się podnosi.** 22.10 wieczorem 21,6 °C, 24.10 — 22,0.
Okno wkłada więcej ciepła, niż dom traci. Jeśli trend się utrzyma, zejść
z `nastawa_slonce` na 21,0 — wtedy schody w szczycie zaczną mieć realny sens.

### 25.10.2026 — kominek grzeje powietrze, nie jastrych

Jacek zapytał, co się stanie, gdy rozpali, i czy po kominku podnieść nastawę
na okno słoneczne. Odpowiedź dały dane z poprzedniego palenia, 20.10 w godzinach
17:00–22:15:

| | przed kominkiem 14:01 | po kominku 22:03 | rano 07:03 |
|---|---|---|---|
| pokój | 21,0 °C | **22,2 °C** | 21,2 °C |
| woda w obiegu (wstęp) | 23,6 °C | **19,1 °C** | 19,5 °C |

Przy odczycie 23,6 pompa pracowała, więc ta liczba mówi o wodzie pod
sprężarką, nie o podłodze. Wartościowy jest odczyt nocny: **gdy pompa stoi,
woda w obiegu wyrównuje się z jastrychem** — i przez całą noc trzymała się
19–21 °C, podczas gdy powietrze pokazywało 22,2. **Podłoga była o jeden do
trzech stopni chłodniejsza niż powietrze.**

Pompa stała potem ponad dobę (licznik 4590 w piątek o 22:00, 4591 nazajutrz
w południe), ale tego nie wolno zapisać na konto kominka: 21.10 było
wyjątkowo ciepło, model dawał 17–18 °C po południu. Dom i tak by nie grzał.

Z tego wynikają dwie rzeczy.

**Temperatura pokojowa jest złym miernikiem naładowania domu.** Dobrym jest
**wstęp wody do PC** — to w przybliżeniu temperatura jastrychu. Po kominku
powietrze kłamie na korzyść.

**Stała nastawa w oknie marnowałaby słoneczny dzień po kominku.** Przy pokoju
22,2 nastawa 21,5 nie uruchomi niczego. Dlatego automat odnosi teraz cel do
temperatury zastanej przy wejściu w okno: `podbicie_nad_pokojem` stopni wyżej,
z sufitem `nastawa_max`. Odniesienie brane raz, żeby cel nie gonił własnego
ogona.

Ustawione: podbicie 0,8 °C, sufit 23,5 °C. W zwykły dzień (pokój ~21) daje to
21,9 w oknie i 22,4 w szczycie — czyli praktycznie to samo, co dotąd, bo
i tak nastawa nie jest tam ograniczeniem. Różnica pojawia się dopiero po
kominku, i o to chodzi.

### 25–26.10.2026 — ładunek starcza na dobę, ale noc zjada jedną trzecią

**25.10, pochmurno.** Pompa nie grzała w ogóle: 1 kWh przez całą dobę, i to
na ciepłą wodę o 11:00. Dom zszedł z 21,9 na 20,4 — **0,065 °C/h**, nie 0,11,
jak zapowiadałem. Myliłem się o czterdzieści procent, bo nie uwzględniłem, że
jastrych wciąż oddaje 37 kWh z okna 24.10.

To jest pierwszy policzalny zysk z automatu: **jedno słoneczne okno przeniosło
dom przez całą następną, pochmurną dobę.**

**26.10, słonecznie.** Schody zadziałały co do minuty — cztery przestawienia
w `slonce.csv`: 09:04 na 21,5, 10:34 na 22,0, 13:00 z powrotem na 21,5,
15:01 na 20,0. Podbicie nad pokojem wyszło zero i tak miało być: o dziewiątej
dom miał 20,2, czyli 20,2 + 0,8 < 21,5.

Ale doba rozpadła się tak:

| | ciepło | prąd | COP | na dworze |
|---|---|---|---|---|
| noc 03:00–09:00 | 23,3 kWh | **5 kWh** | 4,7 | 6 °C |
| okno 09:00–15:00 | 35,4 kWh | 7 kWh | **5,1** | 8–12 °C |
| cała doba | 61,1 kWh | 12 kWh | 5,1 | |

**Czterdzieści dwa procent prądu doby poszło przed wschodem słońca.** Dom
zszedł pod nastawę 20,0 o czwartej i sterownik zrobił to, co do niego należy.
Automat nie mógł pomóc, bo poza oknem trzyma bazę.

Stąd `nastawa_noc`: przed słonecznym dniem pozwalamy domowi zejść niżej
i nadrabiamy w oknie. 25.10 pokazało, że dom to wytrzymuje.

**Do sprawdzenia: CWU przekracza nastawę.** 25.10 doszło do 47,0 °C,
26.10 do **53,6** — przy nastawie 45. Dwa dni z rzędu. Antysepsa czy
harmonogram wody grzewczej — nie wiadomo, trzeba zajrzeć w sterownik.

### 26.10.2026 — Enea potwierdza, że automat zjada produkcję na miejscu

Dane godzinowe za **24.10**, pierwszy dzień pracy automatu:

| | 23.10 (bez automatu) | 24.10 (z automatem) |
|---|---|---|
| oddana przed bilansowaniem | 0,948 kWh | **1,733 kWh** |
| oddana po bilansowaniu | 0,129 kWh | **0,055 kWh** |
| skasowane w tej samej godzinie | 0,819 (86 %) | **1,678 (97 %)** |

**Z 1,733 kWh nadwyżki tylko 55 watogodzin naprawdę opuściło posesję.** Reszta
poszła w pompę w tej samej godzinie, w której powstała. A kilowatogodzina
zjedzona na miejscu jest warta tyle, co kupiona — dwa, trzy razy więcej niż
sprzedana po cenie rynkowej.

Nie przypisuję automatowi całej różnicy: 23.10 dwie osoby były w domu cały
dzień, 24.10 nie. Pobór bytowy był inny. Ale kierunek się zgadza.

### 26.10.2026 — panel przeczesywał sieć dwanaście razy na dobę

W `panel.log` z 26.10 dwanaście wpisów „sterownik zmienił adres — teraz
192.168.88.10". Za każdym razem ten sam adres. Sterownik zacina się na kilka
sekund (dwa razy widać wprost: 13:10 i 19:21, po pięć minut ciszy), panel
traktuje jedno nieudane pobranie jako przeprowadzkę i rusza z przeczesywaniem
254 adresów.

Dwie poprawki. Przeszukanie dopiero po **dwóch** nieudanych odczytach z rzędu.
I komunikat mówi prawdę: gdy adres się nie zmienił, pisze „adres bez zmian".
Zdanie „sterownik zmienił adres", gdy nic się nie zmieniło, to gotowa pułapka
— łatwo z tego wnioskować, że sieć się sypie, i szukać problemu tam, gdzie
go nie ma.

### 26.10.2026 wieczorem — harmonogramy przesunięte, antysepsa wyjaśnia 51 °C

`PAGE117` i `PAGE118` przestawione z **11:00–16:00 na 10:00–15:00**, wszystkie
siedem dni. Od jutra grzanie zbiornika rusza o 10:0x zamiast 11:0x, czyli
w szczycie produkcji zamiast godzinę po nim.

**Zagadka 51 °C rozwiązana: na stronie głównej sterownika jest ANTYSEPSA
DOZWOL. ✓.** To jedyna funkcja, która ma prawo przekroczyć nastawę 45 °C — po
to istnieje. Zbiornik dochodził do 52,6 (18.10), 47,0 (25.10) i 53,6 (26.10);
pompa pcha tak wysoko, jak potrafi bez grzałki, i odpuszcza koło 53.

**Nie wyłączać.** Zbiornik stoi przez większość doby w przedziale 36–45 °C,
czyli dokładnie tam, gdzie legionella mnoży się najlepiej. Wycofuję to, co
napisałem wcześniej o „ośmiu stopniach nadmiaru codziennie przy gorszym COP" —
to nie był nadmiar, tylko funkcja robiąca swoje.

Czego nadal nie wiem: **jak często się włącza**. Harmonogramu antysepsy nie ma
na tej stronie, a z trzech punktów nie odczytam cyklu. Do obserwacji przez
tydzień: w które dni zbiornik przekracza 50 °C.

**Zmierzone przy okazji — zbiornik stygnie 0,40 °C/h** (sześć nocy, 0,34–0,46),
czyli blisko dziesięć stopni na dobę bez poboru. Na każde 100 litrów to
0,47 kWh ciepła dziennie. Objętość zbiornika nieznana — do spisania z tabliczki.

### 27.10.2026 — noc niżej: cztery kilowatogodziny mniej, przy zimniejszej nocy

Pierwsza doba z `nastawa_noc`. Porównanie z poprzednią, też słoneczną,
obcięte do 18:11, żeby było uczciwe:

| | 26.10 | 27.10 |
|---|---|---|
| noc 00:00–09:00 | 23,3 kWh ciepła / **5 kWh prądu** | 0,5 / **1 kWh** |
| okno 09:00–15:00 | 35,4 / 7 (COP 5,1) | 38,3 / 7 (**COP 5,5**) |
| razem | 61,1 / **12 kWh** | 39,6 / **8 kWh** |
| najzimniej w nocy | 4,9 °C | **1,9 °C** |
| pokój o 18:00 | 21,2 °C | **21,2 °C** |

**Cztery kilowatogodziny mniej, przy nocy o trzy stopnie zimniejszej, przy
identycznej temperaturze w domu wieczorem.** Nastawa 19,4 sprawiła, że dom
przespał noc bez grzania: spadek 0,078 °C/h z 21,1 na 20,4, czyli o 0,9 stopnia
powyżej nastawy nad ranem.

Zastrzeżenie: 26.10 włożyło w dom 61 kWh, a 27.10 tylko 40 — część wczorajszego
nadmiaru przeszła na dziś. Prawdziwa oszczędność ustabilizuje się po kilku
dobach. Ale kierunek i mechanizm są jednoznaczne.

**Ciepła woda nie grzała się dziś ani razu.** Zbiornik zszedł z 48,9 o północy
na 40,0 o 18:00, czyli przez całe okno 10:00–15:00 nie spadł dość nisko, żeby
sterownik ruszył. Przy nastawie 45 i histerezie progiem jest gdzieś 40.
Jutro rano zbiornik będzie miał ~33 °C. **Do obserwacji: czy wystarczy
ciepłej wody.** Jeśli nie, problemem nie jest brak porannego okna, tylko to,
że pięciogodzinne okno potrafi minąć się z progiem i przepuścić całą dobę.

### 27.10.2026 — kafelek „do zrobienia" gubił zadania powtarzalne

Po podmianie przypomnień Jacek zauważył, że na kafelku brakuje spisania
liczników — a termin wypada za pięć dni. Przyczyna w `_najblizsze_zadania`:
funkcja patrzyła wyłącznie na pole `data` i odrzucała wszystko, co minęło.
Zadania z `powtarzaj_miesiecy` mają w tym polu **pierwszy** termin, więc
spisywanie liczników zniknęło z panelu **1 października** i nie wróciło. Sześć
kolejnych terminów było dla kafelka niewidzialne.

Rozwijanie powtórzeń umiało już `przypomnienia.py`, bo robi z nich plik do
kalendarza. Panel bierze je teraz stamtąd — jedno źródło prawdy, żeby kafelek
i kalendarz nie rozjechały się po raz drugi. Gdyby `przypomnienia.py` zniknęło
albo się wywaliło, zostaje stare zachowanie zamiast pustego kafelka.

Skutek praktyczny: **liczniki nie były spisane ani razu od 1 października.**
Punkt zerowy z 30.08 zostaje bez porównania przez dwa miesiące.

### 29.10.2026 — nocna decyzja skakała sześć razy w trzynaście godzin

Zapowiedziałem 25.10, że jeśli prognoza zawiśnie koło progu, nastawa nocna
zacznie skakać, i że wtedy dorobię zatrzask. Zawisła:

```
27.10 18:01  19,5   jutro słońce (1.4 kWh/m²)
27.10 19:56  20,0   poza oknem            <- prognoza pod próg
27.10 20:56  19,5   jutro słońce (1.2)    <- wróciła
28.10 02:57  20,0   poza oknem
28.10 03:57  19,5   dziś słońce (1.3)
28.10 06:58  20,0   poza oknem
```

Sześć przestawień, każde po kilka impulsów do sterownika, bez żadnego pożytku.
Werdykt nocny jest teraz zatrzaskiwany tak samo jak dzienny, kluczem jest doba
**poranka kończącego noc** — dzięki temu wieczorny werdykt i nadranny dotyczą
tego samego klucza i nie rozjeżdżają się o północy.

### 29.10.2026 — blokada CWU pokazała zęby

28.10 o 21:00 zbiornik zszedł z 43,2 na **19,5 °C** w ciągu godziny. To nie jest
stygnięcie, tylko opróżnienie — ktoś zużył praktycznie cały zasób. I przez
blokadę poza harmonogramem **nie dało się go dogrzać aż do 11:00 następnego
dnia**: czternaście godzin z zimną wodą w zbiorniku.

To jest realna cena harmonogramu 10:00–15:00 i trzeba ją znać. Dopisanie okna
porannego nic by tu nie dało — zbiornik opróżnił się wieczorem, nie w nocy.
Jeśli ma się to powtarzać, rozwiązaniem jest raczej wyjątek: pozwolić na
dogrzanie poza harmonogramem, gdy zbiornik spadnie poniżej np. 25 °C.

### 29.10.2026 — panel ostrzega o czymś, czego nie widać w plikach

Zrzut z 20:14 pokazuje „Historia nie rośnie od 4 h", pogodę sprzed 4 h i błąd
automatu `OSError: nie wiem, w jakiej jestem sieci`. A w plikach **nie ma
żadnej przerwy**: historia co 5 minut, pogoda co 15, obie aż do 20:14.

Dwa źródła mówią co innego. Najprostsze wyjaśnienie: **działają dwa panele
naraz** — jeden z autostartu, drugi uruchomiony ręcznie. Jeden pisze pliki,
drugi obsługuje przeglądarkę. Do sprawdzenia poleceniem
`Get-Process python,pythonw | Select Id,ProcessName,StartTime`.

Przy okazji: błąd na kafelku nie miał daty, więc wyglądał na świeży. Teraz
dopisuje „trwa od X" — awaria, która minęła, nie będzie udawać trwającej.

### 30.10.2026 w nocy — panel i przeglądarka biły się o jedną sesję

Po restarcie panelu o 00:33 sterownik zaczął odsyłać formularz logowania:
`sterownik nie przyjął loginu lub hasła`, nastawa jako kreska, timeouty.
Hasło się nie zmieniło, `ciasteczko.txt` nie istnieje, a sesję panel trzyma
w jednym wspólnym słoiku — więc żadna z moich trzech pierwszych hipotez.

Rozstrzygnął prosty test: **logowanie przez przeglądarkę działało.** Czyli
sterownik żyje i ma miejsce — tyle że dokładnie jedno, a zajmowała je
otwarta strona pompy. Po zamknięciu zakładek panel wrócił w kilka minut.

To tłumaczy też wcześniejsze zagadki tego tygodnia: timeouty i wpisy
„sterownik zmienił adres" pod tym samym adresem pojawiały się za każdym razem,
gdy siedzieliśmy w przeglądarce przy harmonogramach.

**Reguła: nie trzymać stron sterownika otwartych.** Panel z już założoną sesją
to przeżywa, ale po jego restarcie miejsca nie ma.

### 1.11.2026 — autostart blokował antywirus, nie kod

Przez półtora tygodnia autostart „nie działał" i dwa razy szukaliśmy przyczyny
w kodzie. Zrzut z 1.11 pokazał prawdę: **360 Total Security przechwytywał go
po cichu.** Najpierw ostrzeżenie „A program is modifying startup directory"
z odliczaniem, które po 24 sekundach samo wybiera *Block* — więc wystarczyło
odejść od komputera. A po kliknięciu *Allow* drugie okno: założony plik
`Panel pompy.vbs` uznany za **Trojan.Generic**.

Avast zgłosił ten sam plik już 18.10. **Dwa niezależne antywirusy, ta sama
technika** — skrypt `.vbs` w folderze Autostartu uruchamiający ukryte okno
konsoli. To jest dokładnie to, co robi złośliwe oprogramowanie, więc obie
reakcje były słuszne co do techniki, choć nie co do pliku.

**Nie dodaliśmy wyjątku.** Wpisywanie własnych skryptów na białą listę uczy
odruchu klikania „zezwól" przy ostrzeżeniach o katalogu startowym, a to odruch
drogi. Zamiast tego autostart przeszedł na **Harmonogram zadań Windows** —
mechanizm, który system daje właśnie do tego. Nie dotyka folderu startowego,
niczego nie ukrywa, nie podszywa się pod nic.

Okna konsoli i tak nie widać: panel chodzi pod **pythonw**, który żadnego
okna nie otwiera. Pisze wtedy do `panel.log` sam — funkcja
`_dziennik_zamiast_konsoli` istnieje dokładnie po to.

*Dopisek 2.11:* pierwsza wersja tego zadania wołała `_URUCHOM-PANEL.bat cicho`,
a ten odpalał pythona przez `start /b` i kończył się po sekundzie. To było
błędne i panel z Harmonogramu nie wstawał wcale — patrz wpis z 2.11 niżej.

`autostart.szablon.vbs` usunięty z projektu, żeby nikt go nie wskrzesił.

### 1.11.2026 — pogoda stoi na tłumaczeniu nazw

W dzienniku panelu: `pogoda niedostępna — URLError: [Errno 11001]
getaddrinfo failed`. To nie brak internetu, tylko brak rozwiązywania nazw —
komputer nie zamienia `api.open-meteo.com` na adres IP.

Potwierdzają to dwie rzeczy z tego samego startu. Panel wypisał
`Z telefonu w tej samej sieci: http://ten-komputer:8125` zamiast adresu IP,
bo przy starcie o 09:48:30 **nie miał jeszcze żadnego adresu**. I `[WinError
10051] na nieosiągalnej sieci` sekundę później. O 09:53 sieć wróciła
(`pompa znów odpowiada`), ale pompa stoi pod **numerem** 192.168.88.10 —
nazw nie potrzebuje. Open-Meteo potrzebuje.

Przeglądarka działa, bo Edge i Chrome mają własne tłumaczenie nazw
(DNS-over-HTTPS) i omijają systemowe. Python korzysta z systemowego.

**Rozwiązało się po restarcie panelu** — świeży proces, uruchomiony przy
działającej sieci, pobrał prognozę od razu. Czyli nie DNS był trwale zepsuty,
tylko panel wystartował przed siecią i przez ponad dwie godziny się z tego nie
podniósł, mimo że ponawia co kwadrans.

Dlatego: **dopóki nie ma ani jednej udanej prognozy, wątek pogody pyta co
minutę zamiast co kwadrans.** Przy zimnym starcie kwadrans to za rzadko —
a od 1.11 autostart uruchamia panel przy logowaniu, często zanim wstanie WiFi.
Bez tej poprawki każde włączenie komputera zaczynałoby się od godziny bez
prognozy, czyli od godziny bez automatu.

### 1.11.2026 — liczniki: grzałka elektryczna nie ruszyła ani razu

Pierwszy automatyczny spis liczników (panel zrobił go sam o 09:53) porównany
z punktem zerowym z 30.08.2026.

| licznik | 30.08 | 18.10 | 01.11 |
|---|---|---|---|
| energia elektryczna | 4506 kWh | 4582 | **4652** |
| **biwalencja 1** | **119 h** | **119** | **119** |
| **biwalencja 2** | **43 h** | **43** | **43** |

**Obie biwalencje stoją w miejscu.** Grzałka elektryczna nie włączyła się ani
razu od końca sierpnia — przez cały październik, łącznie z nocami przy dwóch
stopniach. To była rzecz, która mogła po cichu zjeść rachunek i nie zjadła.

Energia: **146 kWh przez 63 dni**, z czego **70 kWh w ostatnie dwa tygodnie**.
Połowa dwumiesięcznego zużycia przypadła na pół miesiąca — sezon grzewczy
zaczął się naprawdę dopiero w połowie października.

**Czego nie wiem:** pozostałe liczniki (przyrosty +109, +149, +120, +122, +13
przez dwa tygodnie) nie mają u nas nazw — w `liczniki.csv` figurują jako same
skróty `__T…`. Żeby je nazwać raz a dobrze, potrzebny jest zrzut ekranu
informacyjnego sterownika, gdzie stoją z opisami. Wtedy każdy kolejny spis
będzie czytelny bez zgadywania.

### 1.11.2026 wieczorem — zawieszone 2,4 GHz zabrało całą drobnicę

Aplikacja Hue wisiała na „Podłączanie do mostka", a w MiBoxerze wszystkie
cztery sterowniki LED pokazywały „poza siecią". Telefon i panel pompy działały
normalnie.

To wykluczyło awarię pojedynczego urządzenia: mostek i sterowniki nie mają ze
sobą nic wspólnego poza siecią domową. A że telefon i komputer siedzą na 5 GHz
albo na kablu — **padło radio 2,4 GHz w routerze**, na którym wisi cała
drobnica.

**Restart routera** (wyjęcie z prądu na 10 sekund, nigdy reset fabryczny)
przywrócił wszystkie cztery sterowniki w kilka minut. Mostek Hue wymagał
dodatkowo własnego restartu — po dłuższym braku sieci przestaje szukać
i potrzebuje świeżego startu.

Po drodze pomyliłem się dwa razy. Najpierw uznałem, że mostek łączy się
kablem — czarny, nowszy model ma WiFi, a ja mówiłem o starszych wersjach.
Potem zgadywałem wzmacniacz WiFi jako wspólny punkt awarii. Jacek poprawił
mnie w obu przypadkach i dopiero wtedy obraz się ułożył.

### 2.11.2026 — pusta strona panelu to był nieobsłużony wyjątek

Po restarcie routera panel pokazał sam nagłówek i nic więcej. Wyglądało to
jak „umarło", a w `panel.log` stoi:

```
Exception occurred during processing of request from ('127.0.0.1', 56921)
Traceback (most recent call last):
```

Czyli `/api/stan` wysypało się na czymś, czego nie łapał `except OSError`,
serwer oddał pięćsetkę, a strona nie miała czego narysować **ani czym o tym
powiedzieć**. To najgorszy możliwy objaw: awaria bez komunikatu.

`do_GET` i `do_POST` mają teraz zewnętrzną klamrę na wszystko. Cokolwiek się
wysypie, przeglądarka dostaje JSON-a z nazwą wyjątku, a ten sam tekst trafia
do dziennika. Pusta strona przestaje być możliwa.

Przy okazji z tego samego dziennika: **restart routera zmienił adres
komputera z `192.168.88.14` na `.24`.** Sterownik został na `.10`. To drugi
raz w dwa tygodnie, kiedy adresy się przestawiają — rezerwacje DHCP
w routerze przestają być wygodą, a stają się koniecznością.

### 2.11.2026 — autostart zabijał panel w trakcie startu Pythona

Instalator przeszedł czysto („Zadanie w Harmonogramie juz jest", „Uruchamiam
go teraz"), a `localhost:8125` odpowiedział `ERR_CONNECTION_REFUSED`. W
`panel.log` **ani jednej nowej linijki**. To jest ten trop, nie brak linijki
o błędzie: `_dziennik_zamiast_konsoli()` jest pierwszą rzeczą, jaką robi
`__main__`, więc brak wpisu znaczy, że Python nigdy tam nie doszedł.

Winny był sposób uruchamiania:

```
start "" /b %PYTHONW% pompa-acond.py panel ...
exit /b 0
```

Harmonogram zadań trzyma zadanie w obiekcie *job* i zamyka go, gdy kończy się
proces akcji — a razem z nim idzie całe potomstwo. Skrypt kończył się po
ułamku sekundy, import 120-kilobajtowego pliku trwa około sekundy. Panel
ginął w trakcie własnego startu. Z folderu Autostartu ta sama konstrukcja
działała, bo tam rodzicem jest Explorer, który nigdzie się nie wybiera.

Trzy poprawki, bo trzy osobne rzeczy były zepsute:

1. **Zadaniem jest sam panel.** Akcja to `pythonw.exe` z argumentem
   `pompa-acond.py panel` — bez pośrednika w `.bat`, bez odłączania. Proces
   zadania żyje tak długo jak panel, więc nie ma czego zabijać. `pythonw.exe`
   nie otwiera okna, więc nadal nie trzeba niczego ukrywać — a to ukrywanie
   okna brało nam po kolei Avasta i 360 Total Security.
2. **Adresu sterownika w zadaniu nie ma.** Panel trzyma go sam
   w `adres-pompy.txt` i sam poprawia po zmianie DHCP. Wcześniej ten sam
   adres stał w trzech miejscach, z czego dwa cicho się rozjeżdżały —
   `panel` bez argumentu bierze teraz zapamiętany.
3. **Instalator sprawdza, a nie zapewnia.** `schtasks /Run` miał na sobie
   `>nul 2>&1`, więc „Odmowa dostępu" na zadaniu założonym przez
   administratora wyglądała identycznie jak sukces. Teraz: gdy Harmonogram
   odmówi, instalator startuje panel sam; potem **puka do portu 8125** i
   dopiero wtedy mówi „działa". Gdy nie wstanie — wypisuje ostatnie 15 linijek
   `panel.log` na miejscu, zamiast kazać je przepisywać z PowerShella.

Punkt 3 jest najważniejszy z całej trójki. Każda runda tej historii wyglądała
tak samo: instalator mówił „Gotowe", panelu nie było, a diagnoza zaczynała się
od proszenia Jacka o wklejenie logu. Narzędzie, które melduje sukces, nie
sprawdziwszy go, kosztowało tu więcej czasu niż sam błąd.

### 5.11.2026 — pusta strona wróciła, tym razem od strony przeglądarki

Zrzut: nagłówek „Pompa ciepła", w rogu wciąż `…` z pliku, pod spodem nic.
Brak zegara w rogu jest tu całą diagnozą — `$('#czas')` ustawia się
w **ostatniej** linijce rysowania, więc skoro został placeholder, funkcja
rzuciła wyjątkiem gdzieś w środku. Do tego Jacek mówi, że od 2.11 00:55 nic
się nie zapisuje — trzy doby dziury.

2.11 zamknąłem tę samą awarię po stronie serwera: `do_GET` oddaje teraz
JSON-a z powodem zamiast pięćsetki. Nie wystarczyło. **Ten sam błąd miał
drugie wejście — po stronie strony.** Jedna linijka rysowania rzuca
wyjątkiem, `odswiez()` kończy się po cichu i zostaje pusty dokument. Żadnego
śladu w dzienniku, bo błąd jest w przeglądarce, nie w Pythonie.

Rysowanie poszło do osobnej funkcji `rysuj()`, wołanej w `try`. Gdy coś
w niej padnie, strona pokazuje czerwoną ramkę z nazwą wyjątku i stawia `!`
w rogu. Pusta strona przestaje być możliwa **z obu stron naraz** — i to jest
ta sama lekcja, co z instalatorem: awaria bez komunikatu kosztuje tydzień.

Sprawdzone zawczasu Playwrightem, że to nie jest zwykły brak danych:
przy pustej odpowiedzi sterownika i przy awaryjnym `{'blad', 'pompa': {}}`
strona rysuje się w całości. Wywraca ją coś w konkretnych danych Jacka,
czego stąd nie odtworzę.

Dlatego powstał **`_DIAGNOZA.bat`** — jeden dwuklik zamiast przepisywania
poleceń ze zrzutu ekranu. Zbiera do `diagnoza.txt`: procesy Pythona z
godziną startu (tu wyjdzie, czy od 2.11 wisi zombie), kto trzyma port 8125,
definicję zadania w Harmonogramie, **surową odpowiedź `/api/stan`**, ogon
`panel.log`, daty ostatniego zapisu wszystkich CSV-ek i wersje plików
panelu. Potem, już po zapisaniu diagnozy, zatrzymuje wszystko i stawia panel
od nowa.

Treści `logowanie.txt` nie czyta — tylko liczy niepuste linijki. Plik
diagnozy wędruje przez czat i hasło do sterownika nie ma w nim czego szukać.

### 5.11.2026 — panel walczył sam ze sobą o jedyną sesję sterownika

`_DIAGNOZA.bat` przyniósł to, czego pięć rund zrzutów ekranu nie przyniosło.
Trzy fakty i jeden wniosek.

**Fakt pierwszy: `/api/stan` nie odpowiedział w 25 sekund.** Nie wysypał się
— czekał. Stąd pusta strona: `fetch` wisiał, `odswiez()` nigdy nie doszło do
końca, więc w rogu został `…` prosto z pliku. Nie było żadnego wyjątku do
złapania.

Przyczyna w kodzie: `/api/stan` wołał `czytaj_pompe()` **na żywo, przy każdym
odświeżeniu strony**. Ta funkcja próbuje trzech adresów po 8 sekund, a po
dwóch nieudanych odczytach przeczesuje 254 adresy w sieci. Żądanie HTTP
czekało na to wszystko. Pogoda miała tę rzecz rozwiązaną od początku —
osobny wątek, a `/api/stan` oddaje ostatni udany odczyt z jego wiekiem.
Pompa nie miała, i nikt tego nie zauważył, dopóki sterownik odpowiadał.

**Fakt drugi: w dzienniku co kilkanaście minut „sterownik nie przyjął loginu
lub hasła" i „strona odpowiedziała 404".** Przy jednym działającym panelu.
Bo panel rozmawiał ze sterownikiem z trzech miejsc naraz: każde żądanie
`/api/stan` (a tych jest tyle, ile otwartych kart i telefonów), wątek zapisu
historii i automat słoneczny. **Sterownik wpuszcza jedną sesję.** Wygrywał
ostatni, pozostali dostawali 404. Panel odbierał sesję sam sobie.

**Fakt trzeci: `slonce.csv` nie urósł od 28.10.** Automat słoneczny nie
przestawił nastawy ani razu przez osiem dni — każda próba kończyła się tym
404. Podbicie w południe i obniżka na noc, zmierzone pod koniec października
jako warte ok. 4 kWh na dobę, przez ten czas nie działały wcale. To jest
najdroższy skutek tej usterki, a widać go było tylko w dacie pliku.

Naprawa:

- **Jedna kłódka na całą rozmowę ze sterownikiem.** Odczyt, spis liczników,
  impuls nastawy, dojście automatu do celu — po kolei, nigdy dwa naraz.
  Seria impulsów po 0,1 °C nie może zostać przerwana w połowie drogi.
- **`/api/stan` nigdy nie sięga do sieci.** Oddaje ostatni udany odczyt wraz
  z jego wiekiem, dokładnie tak jak pogoda. Zmierzone: przy martwym
  sterowniku odpowiada w **3 ms zamiast 25 sekund**.
- **Jeden wątek pyta sterownik co 30 s**, po nieudanej próbie co 60.
  Wcześniej liczba zapytań rosła z liczbą otwartych kart.
- Strona mówi, ile liczby mają lat (`odczyt_sprzed`), i osobno, że dopiero
  wstała. Panel pokazujący dane sprzed godziny wyglądał identycznie jak
  panel pokazujący dane sprzed minuty.

**Przy okazji: Jacek nigdy nie wgrał poprawek z 2.11.** Daty plików:
`pompa-acond.py` 2.11 00:55, `_URUCHOM-PANEL.bat` 1.11 12:00. Dlatego
zadanie w Harmonogramie nadal wołało `.bat` z `cicho`, a panel stał od
2.11 00:44 do 5.11 17:34 — trzy doby dziury w `dane-pompy.csv`. Wniosek na
przyszłość: **pytać o datę pliku, nie o to, czy wgrane.** Diagnoza pokazuje
to w sekcji 7 i nie wymaga niczyjej pamięci.

### 8.11.2026 — nowe pliki na dysku, stary panel w pamięci

Druga diagnoza. `pompa-acond.py` ma już 126 850 B z datą 8.11 10:44 — nowa
wersja leży na dysku. A procesy Pythona nadal mają godzinę startu **5.11
17:34**, zadanie w Harmonogramie wciąż wskazuje na `_URUCHOM-PANEL.bat cicho`,
a `/api/stan` dalej milczy 25 sekund. **Python czyta plik raz, przy starcie.**
Podmiana pliku pod działającym panelem nie zmienia niczego, dopóki ktoś go
nie zrestartuje — a restart robi instalator, którego jeszcze nie odpalono.

`dane-pompy.csv` wciąż stoi na 2.11 00:44. Panel z 5.11 chodzi od trzech dni
i nie dopisał ani jednego wiersza — żaden odczyt pompy mu się nie udał.
Pogoda w tym czasie zapisywała się normalnie, więc to nie jest awaria sieci.

**`slonce.json` potwierdzony** — dokładnie zamierzone wartości: okno 9–15,
schody 10:30–13:00 na 22,0, poza nimi 21,5, baza 20,0, noc 19,5 od 18:00,
podbicie 0,8 nad pokojową, sufit 23,5. Automat nie działał przez złe
ustawienia, tylko przez to, że nie mógł się dogadać ze sterownikiem.

**Dowód na rywalizację o sesję, czarno na białym:**

```
23:01:46  automat słoneczny — BadStatusLine: Content-Length  56
          Host  192.168.88.14  User-Agent  Mozilla/5.0 (Windows NT 10.0 ...
          Chrome/145.0.0.0 ...
```

Automat poprosił sterownik o stronę, a w odpowiedzi dostał **kawałek cudzego
żądania z Chrome'a**. Wbudowany serwer WWW sterownika ma jedno gniazdo
na rozmowę i przy dwóch klientach naraz potrafi oddać jednemu bajty drugiego.
To nie jest awaria sieci ani błąd hasła — to dwóch rozmówców jednocześnie.
Kłódka z 5.11 zamyka dokładnie to.

Do tego seria `ConnectionAbortedError [WinError 10053]` po stronie serwera
panelu, 5.11 między 17:52 a 18:23 — czyli wtedy, gdy Jacek odświeżał pustą
stronę. Przeglądarka rezygnowała z żądania, które wisiało 25 sekund, a panel
próbował jeszcze pisać w zamknięte połączenie. Objaw tej samej usterki.

**I jeszcze jeden błąd w moim instalatorze**, znaleziony przy czytaniu tej
diagnozy. Po `Register-ScheduledTask` sprawdzał tylko, czy zadanie *istnieje*.
Stare zadanie istnieje zawsze — więc odmowa dostępu przechodziła jako
„Zadanie założone", a zadanie dalej wskazywało na `.bat`. Przy nowym
`_URUCHOM-PANEL.bat`, który nie odłącza Pythona, skończyłoby się to
konsolą otwartą przez cały dzień. Teraz po rejestracji idzie **to samo**
sprawdzenie co przed nią (co uruchamia, z jakiego katalogu), w jednym
podprogramie `:sprawdz_zadanie` — żeby dwie kopie warunku nie mogły się
znów rozjechać. Złamałem regułę, którą sam zapisałem trzy dni wcześniej.

### 8.11.2026, przed południem — „Panel działa", a strona dalej pusta

Instalator jako administrator przeszedł czysto: zadanie założone (od
poprawki sprawdzone naprawdę), „Panel działa: http://localhost:8125".
Strona dalej pusta — nagłówek i `…` w rogu.

Przeszedłem całą drogę `/api/stan` w nowym kodzie szukając czegokolwiek, co
może czekać: pogoda, historia, zużycie, kominek, automat. Locki pogody,
historii i automatu trzymane są tylko na moment podmiany słownika, bez sieci
w środku; `zamek_sterownika` nie jest w tej drodze wcale. Przy dziurze
w danych `_historia_z_pliku` i `_zuzycie_z_licznika` zwracają pusty wynik,
nie pętlą. **Nowy kod nie może dać pustej strony.**

Zostaje jedno wyjaśnienie: **port nadal trzyma proces z 5.11.** Instalator
zabijał panele po nazwie polecenia, po cichu (`>nul 2>&1`), i szedł dalej.
Nowy panel odbił się od zajętego portu — od 5.11 robi to czysto, z komunikatem
w `panel.log` — a test na końcu zapukał do **starego** procesu, który
połączenie przyjął i oznajmił „Panel działa". Test sprawdzał, czy ktoś
odbiera, a nie czy odpowiada.

Dwie poprawki, obie z tej samej rodziny co wszystkie poprzednie:

- **Zatrzymanie sprawdza wynik.** Zabija po nazwie polecenia *i* to, co
  faktycznie trzyma port 8125, a potem czeka, aż port będzie wolny. Gdy się
  nie da — mówi wprost, kto go trzyma i od kiedy, i radzi restart.
- **„Działa" znaczy: `/api/stan` odpowiedział w kilka sekund**, nie „port
  przyjął połączenie". Obok pisze PID i godzinę startu procesu na porcie —
  panel z 5.11 nie może już udawać panelu z 8.11.

Te same dwie zmiany w części restartującej `_DIAGNOZA.bat`, a sekcja 2
pokazuje godzinę startu właściciela portu.

Na teraz zalecenie: **restart komputera.** Zabija każdy zawieszony proces na
pewno, a przy logowaniu zadanie stawia nowy panel — pierwszy prawdziwy test
autostartu po dwóch tygodniach.

### 8.11.2026 po restarcie — autostart działa, historia stanęła po jednym wierszu

**Autostart zadziałał.** Po restarcie komputera panel wstał sam przy
logowaniu — pierwszy prawdziwy test od dwóch tygodni. Strona rysuje się
w całości, liczby ze sterownika świeże. Kłódka i pamięć odczytu z 5.11
robią swoje: pustej strony już nie ma.

Dwie rzeczy na stronie: „Historia nie rośnie od 21 min" i „Nie mam
prognozy — getaddrinfo failed", przez co automat „nic nie zmienia".

**Historia — moja wina, i to wprost z 5.11.** Automat słoneczny czytał
sterownik w KAŻDYM obiegu, także bez prognozy, a bez prognozy obieg trwa
15 sekund. Pogoda nie wstała od startu, więc automat logował się do
sterownika cztery razy na minutę tylko po to, żeby napisać „nic nie
zmieniam". Do tego wątek odczytu co 30 s. Sterownik z jedną sesją nie
nadążał; zapis historii, pytający raz na 5 minut, trafiał w odmowy.
Zmierzone na atrapie sterownika, ta sama sytuacja (brak prognozy):
**6,1 rozmowy na minutę** w wersji z 5.11.

Naprawa — sterownik czyta jeden wątek, reszta korzysta z jego odczytu:

- **Historia zapisuje z pamięci** (`swiezy_odczyt`, do 90 s). Jeśli strona
  ma świeże liczby, historia rośnie — dokładnie tej rozbieżności („strona
  świeża, historia stoi") nie da się już uzyskać.
- **Automat decyduje z pamięci**, a sterownik czyta dopiero, gdy ma coś
  zrobić — ruszyć nastawę albo ustąpić człowiekowi. Obie decyzje
  potwierdza odczytem na żywo, pod tą samą kłódką co impulsy. Bez tego
  stara pamięć mogłaby nie znać ręcznej zmiany sprzed kilkunastu sekund
  albo — odwrotnie — pokazać nastawę sprzed NASZEJ zmiany, i automat
  wziąłby własny ruch za ręczny.
- Po każdej zmianie nastawy (automat i przyciski) pamięć odświeża się od
  razu — strona i historia nie pokazują już nastawy sprzed impulsów.
- Gdy pamięć jest jeszcze pusta, automat pyta o nią co 15 s zamiast spać
  5 minut. Bez tego po każdym restarcie tracił pierwszy obieg.

Na atrapie, ta sama sytuacja: **2,2 rozmowy na minutę**, czyli praktycznie
sam wątek odczytu. Podniesienie 20,0 → 21,5 dokładnie 15 impulsami, już
w pierwszej minucie po starcie; ręczne 19,0 na sterowniku — automat
ustępuje do końca okna, nastawa zostaje 19,0. To samo zachowanie co w
wersji z 5.11, przy jednej trzeciej rozmów.

Atrapa i scenariusze leżą teraz w `dom/testy/` (opis w `scenariusz.sh`).
Każdy błąd z ostatnich dwóch tygodni — rywalizacja o sesję, zawieszone
`/api/stan`, automat pukający co 15 s — dało się na nich złapać przed
wysłaniem. Wcześniej nie było na czym.

**Pogoda — nie kod, tylko ten komputer.** Po starcie przez ponad 20 minut
`getaddrinfo failed`; 1.11 przez dwie godziny. Pobieranie w `pogoda.py` to
zwykłe `urlopen` z limitem 10 s, bez żadnej pamięci między próbami — więc
nazwy nie zamienia system. Przeglądarka tego nie pokaże, bo ma własny DNS
przez HTTPS. Do diagnozy doszła sekcja 10: DNS osobno według Windowsa
i według Pythona, pobranie prognozy świeżym procesem, serwery DNS każdej
karty, metryki kart, proxy, i co o pogodzie mówi panel. Podejrzani, bez
dowodu: karta Ethernet z adresem 169.254 (podłączona, bez DHCP) albo 360
Total Security — ten sam, który blokował autostart, a `WinError 10053`
z 5.11 („przerwane przez oprogramowanie zainstalowane w komputerze-
hoście") to podpis właśnie takiego oprogramowania.

### 8.11.2026 po południu — panel znów wisi, tym razem całkiem

Po godzinie poprawnej pracy (prognoza wróciła, automat słusznie zostawił
20,0 przy 0,9 kWh/m²) strona znów stanęła na samym nagłówku. Różnica wobec
poprzednich razów: w pasku adresu **✕ zamiast ↻** — przeglądarka czeka na
samą stronę, nie na dane. Panel nie odpowiada nawet na `GET /`, czyli na
odczyt pliku z dysku.

Przeszedłem w kodzie wszystko, co obsługa zapytania robi: plik strony,
pamięć odczytu, historia, zużycie, zadania (pętla `range(ile_razy)`,
skończona), kominek, pogoda, automat. Locki trzymane są na chwilę, bez
sieci w środku. **W kodzie nie ma czego, co mogłoby tu stać.** Zostaje
podejrzenie, że stoi cały proces — wstrzymany z zewnątrz — ale to
podejrzenie, nie wynik.

Zamiast zgadywać dalej, przyrządy:

- **Strażnik zawieszenia** (`faulthandler.dump_traceback_later`). Ma własny
  wątek w C, niezależny od Pythona. Pętla serwera co pół sekundy woła
  `service_actions()`, a ta co 30 s przesuwa strażnikowi termin. Gdy pętla
  przez 2 minuty milczy — do `panel.log` idzie stos KAŻDEGO wątku. Brak
  zrzutu przy zawieszonym panelu też jest odpowiedzią: wtedy stoi proces,
  nie kod. Sprawdzone w obie strony: przy żywej pętli cisza, przy stojącej
  zrzut wskazujący wątek i linijkę, na której czeka.
- **Puls co godzinę** w `panel.log`: liczba wątków, wiek odczytu, wiek
  historii. Ostatni puls mówi, kiedy panel stanął; rosnąca liczba wątków —
  że coś się piętrzy.
- **Diagnoza, sekcja 2:** stan wątków procesu na porcie (Wait / Suspended
  rozstrzyga, czy proces wstrzymał ktoś z zewnątrz) i zużycie procesora
  przez dwie sekundy (czy coś się nie kręci w kółko). Sekcja 5 — 150
  linijek dziennika, żeby zmieścił się cały zrzut.

### 16.11.2026 — automat działa, ale komputer zasypia

Automat wrócił do pracy: 14.11 o 18:08 obniżka na noc (jutro 1,3 kWh/m²),
15.11 pełny dzień — 9:02 21,5, 10:35 22,0, 13:01 21,5, 15:03 20,0. Wszystkie
zmiany udane. W oknie 9–15 ok. 27 kWh ciepła za ok. 7 kWh prądu, w domu
19,4 → 20,2 °C. Prognoza 1,26 kWh/m² — ledwo nad progiem 1,2, co potwierdza,
że próg względny trzeba zrobić jeszcze w listopadzie.

Za to historia ma dziury: 10.11 21:35 → 13.11 18:15 (prawie trzy doby),
kilka przerw 14.11, noc 14/15.11 (23:29 → 07:01), 15.11 19:49 → 16.11 20:35.
Historia i pogoda urywają się w tej samej minucie — stoi cały proces albo
cały komputer. Układ przerw (noce, dni poza domem) wskazuje na **usypianie
komputera**; do potwierdzenia u Jacka.

Z tego wynika ryzyko, którego automat nie przewidywał: **komputer, który
zaśnie w trakcie podbicia, nie obniży nastawy o 15:00** — pompa grzałaby do
22 °C, dopóki ktoś go nie obudzi. Odwrotnie przy obniżce na noc: uśpiony
komputer zostawi dom na 19,5 zamiast 20, co jest niegroźne.

Naprawa (wariant wybrany przez Jacka): **dopóki nastawa stoi powyżej
bazowej, automat prosi Windowsa, żeby nie usypiał komputera**
(`SetThreadExecutionState` z `ES_SYSTEM_REQUIRED`, ten sam mechanizm co
w odtwarzaczach filmów; ekran może gasnąć, ręczne uśpienie działa). Gdy
nastawa wróci do bazowej albo zejdzie niżej — prośbę cofa. Prośba należy do
wątku, więc składa ją i cofa zawsze wątek automatu. Sprawdzone na atrapie:
podbicie 20,0 → 21,5 włącza trzymanie, ręczne 19,0 je zwalnia; na
podstawionym `windll` lecą flagi `0x80000001` i `0x80000000`.

Zostaje do decyzji: komputer nigdy nie śpi (koszt ok. 1–2 kWh na dobę
stacjonarnego komputera — do zmierzenia; zimą może przewyższyć oszczędności
automatu) albo docelowo osobny mały komputer na panel (Raspberry Pi, ok. 4 W).

### 19.11.2026 — Harmonogram zignorował „uruchom", komputer śpi

Instalator z paczki 16.11: zadanie poprawne, `schtasks /Run` poszedł, a panel
nie wstał — w `panel.log` ani jednej nowej linijki startu. Ręczny start
z instalatora podniósł panel od razu. Najbardziej prawdopodobne: Harmonogram
wciąż uważał poprzednie uruchomienie za trwające (proces dopiero co zabity)
i przy domyślnym „nie uruchamiaj drugiej instancji" po cichu zignorował
polecenie. Instalator czeka teraz do 15 s, aż zadanie przestanie być
„Running", a gdy nie przestaje — kończy je `schtasks /End`, i dopiero wtedy
uruchamia. Komunikat „sam po restarcie nie wstanie" był fałszywy (zadanie
było dobre) — poprawiony.

W tym samym logu nocne błędy pogody co ok. 47 minut (00:40, 01:27, 02:14)
przy odstępie pobierania 15 minut i **brak pulsu** przez całą noc — proces
żył tylko w krótkich chwilach. To kolejny ślad usypiania komputera. Poranna
seria `WinError 10053` (06:47–07:03) pasuje do tego samego: po przebudzeniu
zrywają się połączenia, które przeglądarka trzymała otwarte, więc 10053
sam w sobie nie dowodzi winy antywirusa.

### 29.11.2026 — przycisk „Słonecznie dziś"

20.11 i 29.11 rano niebo bez chmury, a prognoza nie przekraczała progu
i automat zostawał na 20 °C. Jacek: „prognozy pogody mogą nie być
precyzyjne". Racja — dlatego w kafelku automatu jest teraz przycisk
**☀ Słonecznie dziś**. Kliknięcie traktuje dzisiejszy dzień jako słoneczny
(sztuczna suma okna = próg), unieważnia werdykt dnia i budzi automat od razu
(sen w krokach po 5 s zamiast pięciu minut). Podbicie idzie normalnie, ze
schodami, a na koniec okna automat sam wraca do bazowej; komputer nie zaśnie
w trakcie. Drugie kliknięcie („Odwołaj") wraca do prognozy. Tylko na dziś.

Test przycisku w prawdziwej przeglądarce na atrapie złapał błąd starszy niż
przycisk: **bez prognozy automat „nic nie zmieniał" także wtedy, gdy sam
wcześniej podbił nastawę** — odwołanie przy martwej pogodzie zostawiało
21,5 °C. To samo stałoby się, gdyby Open-Meteo padło w środku słonecznego
okna: podbicie na zawsze. Teraz automat, który sam podbił, a stracił
prognozę, wraca do bazowej („brak prognozy — wracam do bazowej").

### 29.11.2026, 9:06 — nowy panel stanął przed otwarciem portu

Po rozpakowaniu paczki z przyciskiem zadanie uruchomiło panel o 09:06:34:
w `panel.log` jest linijka startu, ale nie ma „Panel pompy: …", którą
panel wypisuje zaraz po zajęciu portu. Między jednym a drugim są tylko
odczyty dwóch małych plików i definicje funkcji — w kodzie nie ma tu na
co czekać. Ręczny start z instalatora chwilę później przeszedł od razu.
Najbardziej prawdopodobne: antywirus wstrzymał świeżo podmieniony program
w chwili otwierania portu sieciowego (pierwsze uruchomienie po
aktualizacji). Instalator to obsłużył; jeśli powtórzy się przy zwykłym
logowaniu, to już nie jest „pierwsze uruchomienie" i trzeba szukać dalej.

Przy okazji: **komputer dostał nowy adres, 192.168.88.20** (wcześniej .24,
jeszcze wcześniej .14). Zakładka w telefonie przestała działać po raz
kolejny — rezerwacja DHCP w routerze jest coraz bardziej potrzebna.

### 29.11.2026 — próg zimowy i przycisk, który przejmuje sterowanie

**Próg względem bezchmurnego nieba.** Próg 1,2 kWh/m² nie przeżywał zimy:
29.11 przy chmurach 14 % prognoza okna dawała 1,0 i automat mówił
„pochmurno". `pogoda.py` liczy teraz, ile dałoby w oknie niebo bez jednej
chmury (położenie słońca wzorami NOAA, natężenie modelem Haurwitza),
a automat uznaje dzień za słoneczny, gdy prognoza przekracza 1,2 kWh/m²
**albo** 60 % bezchmurnego (`prog_wzgledny`, domyślnie 0,6, null wyłącza).
Sprawdzone na znanych dniach: 26.10 97 %, 15.11 101 %, 29.11 102 % —
wszystkie słoneczne; dzień pochmurny ok. 36 %. Latem rozstrzyga stary próg,
więc żaden dotychczas słoneczny dzień nie staje się pochmurny. Powód
w kafelku pokazuje teraz procent bezchmurnego.

**Przycisk przejmuje sterowanie.** 29.11 ktoś przestawił podbite 21,6 na
19,9 i automat ustąpił do 15:00 — kliknięcie nic na to nie mogło. Teraz
kliknięcie zdejmuje pauzę i to, co stoi w sterowniku, automat traktuje jak
własne; przy pauzie przycisk pokazuje „☀ Wróć do podbicia". Na atrapie,
w przeglądarce: podbicie → ręczne 19,9 → pauza → „Wróć" → 21,5 → „Odwołaj"
→ 20,0. Przycisk ustawia teraz znacznik „wymuszone" zamiast sztucznej
sumy w prognozie.

### 29.11.2026, 10:05 — dwa panele na jednym porcie; strona milczy, panel pracuje

Diagnoza z 10:04 pokazała dwie rzeczy.

**Próg zimowy zadziałał sam:** 10:01 „słońce 0,9 kWh/m², 85 % bezchmurnego
— grzeję do 15:00", bez przycisku.

**Dwa panele naraz na porcie 8125** — ukryty z Harmonogramu (10:01) i ręczny
z czarnego okna (10:03). Python ustawia gniazdu SO_REUSEADDR, a na Windowsie
to pozwala drugiemu procesowi zająć zajęty port. Ochrona „drugi odbije się
od portu" działała więc tylko na Linuksie, gdzie ją testowałem. Teraz serwer
na Windowsie bierze port z SO_EXCLUSIVEADDRUSE — drugi egzemplarz dostaje
odmowę i kończy z komunikatem.

**Ukryty panel pracował (automat, zapis co 5 min), a na `/api/stan` nie
odpowiadał** — PowerShell czekał 25 s. Pętla serwera żyła (strażnik
zawieszenia milczał). Przyczyny nie znam; zamiast zgadywać: rejestr zapytań
w toku i wątek, który po 30 s zawieszenia któregokolwiek z nich wypisuje
do dziennika stos każdego wątku. Sprawdzone sztucznie zawieszonym
zapytaniem — dziennik wskazał funkcję i linijkę. Do tego limit 60 s na
gnieździe zapytania, żeby martwe połączenie nie trzymało wątku na zawsze.

Przy okazji: `przypomnienia.py` sypał ostrzeżeniem o `'\;'` (Python 3.15
ostrzega o nieznanych ucieczkach) — poprawione bez zmiany działania.

### 29.11.2026, 11:00 — PRZYCZYNA zawieszeń strony: parsowanie całego CSV co zapytanie

Strażnik z etapami i stosami wątków wreszcie pokazał, na czym stoi
`/api/stan`: sześć wątków zapytań naraz w `_historia_z_pliku`
i `_zuzycie_z_licznika`, a obok przeczesywanie sieci na 254 wątkach.
Każde odświeżenie strony czytało i parsowało **cały** `dane-pompy.csv`,
dwa razy. W październiku plik był mały, 29.11 miał 2,4 MB i 5500 wierszy
po 130 kolumn — i rósł co dzień, stąd zawieszenia coraz częstsze.

Odtworzone na pliku tej wielkości: jedno zapytanie 0,28 s, **osiem naraz
po 7,5–8 s każde** — wątki bijące się o jeden procesor Pythona są wolniejsze
niż te same zapytania po kolei. Na wolniejszym komputerze, z Pythonem 3.15
i przeczesywaniem sieci w tle, wychodziło ponad cierpliwość przeglądarki;
ta ponawiała, wątków przybywało, panel nie wstawał. Wszystkie wcześniejsze
tropy — antywirus, 10053, „zawieszony proces" — były objawami tego samego.

Naprawa: `_z_pamieci` — wynik przeliczenia pliku liczy jeden wątek naraz,
reszta czeka na gotowy, a trzymamy go, dopóki plik się nie zmieni (zapis co
5 minut), najdłużej 10 minut. Osiem zapytań naraz: **2–12 ms**. Do tego
przeczesywanie sieci partiami po 32 wątki zamiast 254 naraz.

Lekcja na przyszłość: test na atrapie z pustą historią nie mógł tego złapać.
Testy obciążeniowe trzeba robić na pliku o rozmiarze z produkcji —
`dom/testy` tego jeszcze nie robią.

### 12.12.2026, 20:23 — blokada CWU wyłączona na zimę

Wieczorem zimna woda w kranie. Ekran główny sterownika o 20:19: **CWU 13,6 °C**
przy nastawie 45, kłódka przy kranie zamknięta, pompa 4,1 kW na ogrzewanie domu,
na zewnątrz −1,2 °C. Ten sam scenariusz co 28.10: zbiornik opróżniony albo
wystygły po 15:00, a blokada nie pozwala go dogrzać do 10:00 następnego dnia.

Jacek wyłączył na stronie `PAGE118` przełącznik **„Blokada ogrzewania CWU poza
harmonogram dozwolona"** (puste kółko = wyłączona). O 20:23 kłódka otwarta,
godziny 10:00–15:00 zostały wpisane bez zmian. Wkrótce potem woda z kranu
bardzo gorąca — pompa dogrzała zbiornik. Nastawa CWU zostaje **45 °C**.

Uzasadnienie: w grudniu panele prawie nic nie dają, więc blokada nie przesuwa
grzania wody na prąd z dachu, a odbiera ciepłą wodę na całą noc po każdej
wieczornej kąpieli. **Włączyć z powrotem w marcu**, gdy wrócą nadwyżki.

Przy okazji widoczne: na stronie `PAGE117` przełącznik **„Harmonogram
temperatury wody grzewczej dozwolony" jest wyłączony** (puste kółko) — notatki
wyżej mówią „włączony, ale bezczynny". Stan faktyczny ze zrzutu z 12.12 wygrywa;
nie ruszamy.

## Do zrobienia

- [ ] **Przed sezonem (wrzesień):** podnieść nastawę pokojową z 15,3 °C (ustawienie
      letnie) na normalną, ok. 21 °C. Bez tego podbicie wody w południe nie ma się
      gdzie zatrzymać, a dom nie będzie grzany.
- [ ] **Pierwszy tydzień po włączeniu blokady CWU:** sprawdzić, czy nie brakuje
      ciepłej wody wieczorem. Jeśli brakuje — podnieść nastawę CWU z 45 na 48 °C.
- [ ] ~~**Grudzień:** wyłączyć harmonogram temperatury wody grzewczej.~~ **Nie ma
      czego wyłączać** — 26.10 sprawdzone: `PAGE117` każe trzymać 45 °C w oknie,
      a pomiary z 24 i 26.10 pokazują w tych godzinach 25–30 °C. W trybie
      pogodowym to ustawienie nie przebija krzywej. Zostaje wpisane i bezczynne.
      Pierwotne uzasadnienie poniżej zachowane dla porządku: zimą nie ma
      nadwyżki z paneli, a wymuszanie 45 °C wody to sam gorszy COP bez zysku.
- [ ] **Marzec:** włączyć go z powrotem.
- [ ] **Marzec:** włączyć z powrotem blokadę CWU poza harmonogramem (`PAGE118`),
      wyłączoną 12.12.2026 na zimę. Godziny 10:00–15:00 są wpisane.
- [ ] **Zima:** odśnieżać panele. Kilowatogodzina ze stycznia była warta 0,68 zł,
      z lipca 0,00 zł — zimowa produkcja jest najcenniejsza w roku.

## Czego nie robimy i dlaczego

**Wejście HDO / SG Ready** — niepotrzebne, skoro harmonogramy w pompie robią to samo
bez ingerencji w instalację.

**Zmiana taryfy na G12/G12w** — nie opłaca się. Z danych godzinowych: zimą tylko 31 %
poboru wypada w tanich godzinach G12 i 51 % w G12w, przy progu opłacalności ok. 55 %.

**Automatyka reagująca na rzeczywistą nadwyżkę** — sensowna dopiero, gdy dane pokażą,
jak często podbicie w południe trafia w dzień pochmurny. Harmonogram grzeje 10:00–16:00
niezależnie od pogody; automat robiłby to tylko wtedy, gdy naprawdę świeci.
