#!/usr/bin/env python3
"""Rozpoznawanie i odczyt pompy ciepła ACOND przez Modbus TCP.

Sterowniki ACOND wystawiają Modbus TCP na porcie 502 po tym samym kablu, którym
pompa jest wpięta do sieci. Tablica rejestrów jest w dokumentacji producenta
(AC-Z010), ale nie trzeba jej mieć, żeby zacząć: te narzędzia odczytują rejestry
wprost z pompy i pomagają rozpoznać, co jest czym.

    python3 pompa-acond.py strona http://192.168.88.9/PAGE115.XML
    python3 pompa-acond.py dopasuj http://192.168.88.9/PAGE115.XML --panel panel-acond.json
    python3 pompa-acond.py yaml http://192.168.88.9/PAGE115.XML

Sterownik ACOND serwuje swoje ekrany jako XML z wartościami w środku, więc
odczyty można brać wprost stamtąd — bez Modbusa. Gdy strona nie wystarcza,
zostaje droga przez rejestry:

    python3 pompa-acond.py sprawdz 192.168.88.9
    python3 pompa-acond.py skanuj 192.168.88.9
    python3 pompa-acond.py dopasuj 192.168.88.9 --panel panel-acond.json
    python3 pompa-acond.py obserwuj 192.168.88.9 --od 0 --ile 60
    python3 pompa-acond.py czytaj 192.168.88.9 --od 10 --ile 4
    python3 pompa-acond.py yaml 192.168.88.9 --opisy opisy-pompy.json

Bez zależności zewnętrznych — Modbus TCP to na tyle prosty protokół, że własna
obsługa jest pewniejsza niż biblioteka zmieniająca API między wersjami.
"""

import argparse
import base64
import faulthandler
import json
import os
import re
import socket
import subprocess
import sys
import time
import traceback
import unicodedata
import gzip
import hashlib
import threading
import time
import http.cookiejar
import zlib
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KATALOG = os.path.dirname(os.path.abspath(__file__))

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modbus import (CZYTAJ_HOLDING, CZYTAJ_INPUT, ZAPISZ_JEDEN, BLEDY, Modbus,   # noqa: E402
                    ze_znakiem, podpowiedz)

# ──────────────────── odczyt ze strony WWW sterownika ────────────────────
# Panel ACOND THERM serwuje strony XML, w których wartości siedzą wprost —
# każda jako <INPUT NAME="__T<skrót>_<typ>_<format>" VALUE="…" />. Nazwy są
# skrótami, ale stałymi: dopóki nie zmieni się program sterownika, ten sam
# skrót zawsze oznacza tę samą wielkość.

# Sterownik nadaje ciasteczko sesji (SoftPLC) przy pierwszym zapytaniu, ale
# świeża sesja jest bezużyteczna, dopóki się nią nie zalogujemy. Trzymamy je
# między zapytaniami, tak jak robi to przeglądarka.
# Sterownik odpowiada inaczej, gdy nie ma nas za przeglądarkę, więc
# przedstawiamy się dokładnie tak jak Chrome na panelu.
_NAGLOWKI = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                  '(KHTML, like Gecko) Chrome/145.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7',
    'Accept-Encoding': 'gzip, deflate',
    'Upgrade-Insecure-Requests': '1',
    'Connection': 'keep-alive',
}

_OTWIERACZ = None
_SLOIK = None


def _otwieracz():
    global _OTWIERACZ, _SLOIK
    if _OTWIERACZ is None:
        _SLOIK = http.cookiejar.CookieJar()
        _OTWIERACZ = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(_SLOIK))
    return _OTWIERACZ


def _numer_sesji():
    """Wartość ciasteczka SoftPLC, którą sterownik nam nadał."""
    _otwieracz()
    for ciastko in _SLOIK:
        if ciastko.name == 'SoftPLC':
            return ciastko.value
    return None


def zaloguj(baza, uzytkownik, haslo, limit=15):
    """Przechodzi procedurę logowania sterownika Tecomat.

    Hasło nie idzie po sieci otwartym tekstem: przeglądarka wysyła
    SHA-1 z numeru sesji sklejonego z hasłem (SHA1.JS → ProccessLogin).
    Numer sesji jest inny za każdym razem, więc gotowego skrótu nie da się
    zapamiętać — trzeba przejść całą procedurę od nowa, i to właśnie tu
    robimy."""
    adres = urllib.parse.urljoin(baza, 'SYSWWW/LOGIN.XML')
    try:
        _pobierz(adres, limit, None, None, None)      # po sesję; oddaje stronę logowania
    except _Logowanie:
        pass
    sesja = _numer_sesji()
    if not sesja:
        raise OSError('sterownik nie nadał sesji — nie mam z czego policzyć skrótu hasła')

    skrot = hashlib.sha1((sesja + haslo).encode('utf-8')).hexdigest()
    tresc = urllib.parse.urlencode({'USER': uzytkownik, 'PASS': skrot}).encode()
    zadanie = urllib.request.Request(adres, data=tresc, headers=dict(
        _NAGLOWKI, **{'Content-Type': 'application/x-www-form-urlencoded',
                      'Origin': baza.rstrip('/'), 'Referer': adres}))
    try:
        with _otwieracz().open(zadanie, timeout=limit) as odpowiedz:
            wynik = _rozpakuj(odpowiedz.read(), odpowiedz.headers.get('Content-Encoding', ''))
    except urllib.error.HTTPError as powod:
        raise OSError(f'logowanie odrzucone ({powod.code})')
    except urllib.error.URLError as powod:
        raise OSError(f'nie mogę się zalogować: {powod.reason}')

    # Po udanym logowaniu sterownik przekierowuje na stronę z danymi. Gdy
    # wraca formularz, znaczy, że nie przyjął loginu albo hasła.
    if b'LOGIN' in wynik[:400].upper():
        raise OSError('sterownik nie przyjął loginu lub hasła')
    return _numer_sesji()


# ─────────────────────── szukanie sterownika w sieci ───────────────────────
#
# Sterownik siedzi na DHCP i router potrafi mu zmienić adres. Wtedy wszystko
# przestaje działać naraz — panel, zapis historii, sterowanie — a przyczyna
# wygląda jak awaria pompy. Dlatego zamiast trzymać się zaszytego adresu,
# umiemy go odnaleźć i zapamiętać.

PLIK_ADRESU = os.path.join(KATALOG, 'adres-pompy.txt')


def _prywatny(adres):
    """Czy to adres z sieci domowej (RFC 1918), a nie z VPN-a albo publiczny."""
    czesci = adres.split('.')
    if len(czesci) != 4 or not all(c.isdigit() for c in czesci):
        return False
    a, b = int(czesci[0]), int(czesci[1])
    return a == 10 or (a == 172 and 16 <= b <= 31) or (a == 192 and b == 168)


def _adres_lokalny():
    """Adres tego komputera w sieci domowej — stąd bierzemy, którą sieć przeczesać.

    Samo „jakim adresem wychodzę na świat" nie wystarcza: gdy na komputerze
    działa VPN (Radmin, Hamachi, firmowy), trasa domyślna prowadzi przez niego
    i dostajemy adres w rodzaju 26.x, który z pompą nie ma nic wspólnego.
    Dlatego zbieramy kandydatów i wybieramy spośród adresów sieci domowych."""
    kandydaci = []
    for cel in (('192.168.88.1', 1), ('192.168.1.1', 1), ('10.0.0.1', 1), ('8.8.8.8', 1)):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gniazdo:
                gniazdo.connect(cel)          # nic nie wysyła, tylko wybiera trasę
                kandydaci.append(gniazdo.getsockname()[0])
        except OSError:
            continue
    try:
        kandydaci += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass

    prywatne = [a for a in kandydaci if _prywatny(a) and not a.startswith('127.')]
    return (prywatne or [a for a in kandydaci if not a.startswith('127.')] or [None])[0]


def zapamietany_adres():
    """Ostatni działający adres sterownika."""
    return (_zapamietane() or [None])[0]


def zapamietany_mac():
    """Adres MAC sterownika — po nim odnajdziemy go pod każdym nowym adresem."""
    zapis = _zapamietane()
    return zapis[1] if len(zapis) > 1 else None


def _zapamietane():
    try:
        with open(PLIK_ADRESU, encoding='utf-8') as f:
            return [w.strip() for w in f if w.strip()]
    except OSError:
        return []


def zapamietaj_adres(url, mac=None):
    """Zapisuje adres, a pod nim MAC — dwie linijki, żeby dało się czytać okiem."""
    if mac is None:
        czesci = urllib.parse.urlsplit(url if '//' in url else 'http://' + url)
        mac = _mac_dla(czesci.hostname or '') or zapamietany_mac()
    try:
        with open(PLIK_ADRESU, 'w', encoding='utf-8') as f:
            f.write(url + '\n')
            if mac:
                f.write(mac + '\n')
    except OSError:
        pass                                   # brak zapisu nie może psuć odczytu
    if not mac:
        # Bez MAC-a odnajdywanie pompy zależy od tego, czy jej serwer WWW
        # akurat odpowiada — a to zawodzi dokładnie wtedy, gdy jest potrzebne.
        print(f'   Uwaga: nie poznałem adresu MAC pompy, więc {PLIK_ADRESU} ma '
              f'tylko adres IP.', flush=True)
        print('   Po zmianie adresu przez router trzeba będzie szukać jej po '
              'treści stron, a to bywa mylące.', flush=True)


# Po czym poznajemy Tecomata w treści odpowiedzi.
ZNAKI_STEROWNIKA = (b'<LOGIN', b'__T', b'ACOND', b'SoftPLC', b'PLCFORM', b'x-tecomat')


def _to_sterownik(adres, port, limit):
    """Jak bardzo to wygląda na Tecomata: 2 — na pewno, 1 — może, 0 — nie.

    Pierwsza wersja patrzyła wyłącznie na treść strony i przegapiła sterownik
    stojący tuż przed nią. Bez sesji sterownik odpowiada rozmaicie — raz stroną
    logowania, raz odmową — więc bierzemy pod uwagę także ciasteczko `SoftPLC`
    i samą odmowę dostępu.

    Ale odmowa sama w sobie nie jest dowodem. 20.10.2026 przeszukanie wskazało
    mostek Philips Hue, bo on też odpowiada „403" na nieznane ścieżki — i panel
    zacząłby odpytywać oświetlenie zamiast pompy. Dlatego odmowa to już tylko
    poszlaka: bierzemy ją pod uwagę dopiero wtedy, gdy nic w całej sieci nie
    pasuje mocniej."""
    otwieracz = urllib.request.build_opener()  # osobny, żeby nie mieszać ciasteczek
    poszlaka = 0
    for sciezka in ('/SYSWWW/LOGIN.XML', '/PAGE115.XML', '/'):
        zadanie = urllib.request.Request(f'http://{adres}:{port}{sciezka}', headers=_NAGLOWKI)
        try:
            with otwieracz.open(zadanie, timeout=limit) as odpowiedz:
                naglowki = odpowiedz.headers
                tresc = _rozpakuj(odpowiedz.read(16384),
                                  naglowki.get('Content-Encoding', ''))
        except urllib.error.HTTPError as powod:
            if powod.code in (401, 403):
                poszlaka = 1
            continue
        except (urllib.error.URLError, OSError):
            continue
        if 'SoftPLC' in (naglowki.get('Set-Cookie') or ''):
            return 2
        if any(znak in tresc for znak in ZNAKI_STEROWNIKA):
            return 2
    return poszlaka


def _tablica_arp():
    """Mapa {MAC: adres IP} z tablicy ARP systemu.

    Adres MAC jest jedyną rzeczą, która przy sterowniku na DHCP się nie zmienia,
    więc gdy raz go poznamy, odnalezienie pompy przestaje zależeć od tego, czy
    jej serwer WWW akurat odpowiada."""
    try:
        wynik = subprocess.run(['arp', '-a'], capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return {}
    mapa = {}
    wzor = re.compile(r'(\d{1,3}(?:\.\d{1,3}){3}).*?((?:[0-9a-fA-F]{2}[:-]){5}[0-9a-fA-F]{2})')
    for linia in wynik.stdout.splitlines():
        trafienie = wzor.search(linia)
        if trafienie:
            mac = trafienie.group(2).lower().replace('-', ':')
            mapa[mac] = trafienie.group(1)
    return mapa


def _mac_dla(adres):
    """Adres MAC urządzenia o tym adresie IP, jeśli system go zna."""
    return next((mac for mac, ip in _tablica_arp().items() if ip == adres), None)


def znajdz_sterownik(wzor_url, siec=None, limit=0.6, mow=False):
    """Przeczesuje sieć domową i zwraca adres sterownika w formie pełnego URL-a.

    Zachowujemy port i ścieżkę ze wzorca — zmieniamy wyłącznie sam adres."""
    czesci = urllib.parse.urlsplit(wzor_url if '//' in wzor_url else 'http://' + wzor_url)
    port = czesci.port or 80
    sciezka = czesci.path if czesci.path not in ('', '/') else '/PAGE115.XML'

    if siec:
        poczatek = siec.split('/')[0].rsplit('.', 1)[0]
    else:
        moj = _adres_lokalny()
        if not moj:
            raise OSError('nie wiem, w jakiej jestem sieci — podaj ją przez --siec')
        poczatek = moj.rsplit('.', 1)[0]

    if mow:
        print(f'Szukam sterownika w sieci {poczatek}.1–254 (port {port})…', flush=True)

    otwarte, zamek = [], threading.Lock()

    def puknij(numer):
        adres = f'{poczatek}.{numer}'
        with socket.socket() as gniazdo:
            gniazdo.settimeout(limit)
            if gniazdo.connect_ex((adres, port)) == 0:
                with zamek:
                    otwarte.append(adres)

    # Partiami po 32, nie 254 wątki naraz. 29.11 przeczesywanie sieci trwało
    # akurat wtedy, gdy strona prosiła o dane — dwieście kilkadziesiąt wątków
    # dokładało się do kolejki po procesor i zapytania strony nie kończyły się.
    numery = list(range(1, 255))
    for poczatek_partii in range(0, len(numery), 32):
        watki = [threading.Thread(target=puknij, args=(n,), daemon=True)
                 for n in numery[poczatek_partii:poczatek_partii + 32]]
        for w in watki:
            w.start()
        for w in watki:
            w.join()

    zlozenie = (lambda a: f'http://{a}:{port}{sciezka}' if port != 80
                else f'http://{a}{sciezka}')

    # Najpierw po adresie MAC: pukanie po całej sieci wypełniło tablicę ARP,
    # więc jeśli znamy MAC sterownika, wiemy o nim więcej niż z jakiejkolwiek
    # strony — i wiemy to nawet wtedy, gdy jego serwer WWW akurat nie odpowiada.
    mac = zapamietany_mac()
    if mac:
        znaleziony_adres = _tablica_arp().get(mac)
        if znaleziony_adres:
            if mow:
                print(f'Rozpoznałem sterownik po adresie MAC: {znaleziony_adres}')
            return zlozenie(znaleziony_adres)

    # Najpierw pewne trafienia, dopiero potem poszlaki — inaczej pierwsze
    # urządzenie odmawiające dostępu wygrywa z prawdziwym sterownikiem,
    # który stoi dalej w kolejności adresów.
    posortowane = sorted(otwarte, key=lambda a: int(a.rsplit('.', 1)[1]))
    watpliwe = []
    for adres in posortowane:
        pewnosc = _to_sterownik(adres, port, max(limit, 3.0))
        if pewnosc == 2:
            znaleziony = zlozenie(adres)
            if mow:
                print(f'Znalazłem sterownik: {znaleziony}')
            return znaleziony
        if pewnosc == 1:
            watpliwe.append(adres)
    if watpliwe:
        znaleziony = zlozenie(watpliwe[0])
        if mow:
            print(f'Nie mam pewności, ale pod {watpliwe[0]} coś broni dostępu — '
                  f'przyjmuję {znaleziony}')
            print('   Sprawdź, czy to naprawdę pompa, zanim na tym polegniesz.')
            if len(watpliwe) > 1:
                print(f'   Odmawiały też: {", ".join(watpliwe[1:])}')
        return znaleziony

    raise OSError(f'nie znalazłem sterownika w sieci {poczatek}.0/24'
                  + (f' — port {port} otwarty na: {", ".join(sorted(otwarte))}' if otwarte else ''))


def pobierz_strone(url, uzytkownik=None, haslo=None, limit=15, ciasteczko=None):
    """Pobiera stronę sterownika i zwraca {nazwa zmiennej: wartość}.

    Sterownik zachowuje się różnie zależnie od tego, za kogo nas ma. Wejście
    „jak przeglądarka" oddaje komplet danych bez logowania. Nagłówek
    „x-tecomat: data" oznacza odpytanie z już otwartego panelu i wtedy
    sterownik chce sesji — więc używamy go dopiero jako drugiej próby,
    po odwiedzeniu strony głównej, która sesję zakłada."""
    czesci = urllib.parse.urlsplit(url)
    baza = urllib.parse.urlunsplit((czesci.scheme, czesci.netloc, '/', '', ''))

    try:
        return czytaj_zmienne(_pobierz(url, limit, ciasteczko, uzytkownik, haslo))
    except _Logowanie:
        pass

    # Sterownik chce sesji. Rozdaje ją sam (nagłówek Set-Cookie), więc najpierw
    # pukamy na stronę główną po ciasteczko — słoik zapamięta je za nas.
    try:
        _pobierz(baza, limit, ciasteczko, uzytkownik, haslo)
    except (_Logowanie, OSError):
        pass
    # Mając już sesję powtarzamy zwykłe zapytanie: tak właśnie robi przeglądarka.
    try:
        return czytaj_zmienne(_pobierz(url, limit, ciasteczko, uzytkownik, haslo))
    except _Logowanie:
        pass
    # Wariant „z otwartego panelu".
    try:
        return czytaj_zmienne(_pobierz(url, limit, ciasteczko, uzytkownik, haslo, jak_panel=True))
    except _Logowanie:
        pass

    # Zostało prawdziwe logowanie. Wymaga loginu i hasła — z wiersza poleceń
    # albo z pliku logowanie.txt obok skryptu.
    if not uzytkownik:
        uzytkownik, haslo = wczytaj_logowanie()
    if uzytkownik:
        zaloguj(baza, uzytkownik, haslo, limit)
        try:
            return czytaj_zmienne(_pobierz(url, limit, None, None, None))
        except _Logowanie:
            raise OSError('zalogowałem się, ale sterownik dalej nie oddaje danych')
    raise OSError(
        'sterownik żąda zalogowania, a nie mam loginu ani hasła.\n'
        '   Załóż obok skryptu plik logowanie.txt — nazwa użytkownika w pierwszej\n'
        '   linijce, hasło w drugiej. Skrypt zaloguje się wtedy sam, także po\n'
        '   restarcie sterownika. Można też podać je w wierszu poleceń:\n'
        '   --uzytkownik NAZWA --haslo HASLO')


class _Logowanie(Exception):
    """Sterownik odesłał stronę logowania zamiast danych."""


def _pobierz(url, limit, ciasteczko, uzytkownik, haslo, jak_panel=False):
    naglowki = dict(_NAGLOWKI)
    if jak_panel:
        naglowki['x-tecomat'] = 'data'
    zadanie = urllib.request.Request(url, headers=naglowki)
    if ciasteczko:
        zadanie.add_header('Cookie', ciasteczko)
    if uzytkownik:
        poswiadczenie = base64.b64encode(f'{uzytkownik}:{haslo or ""}'.encode()).decode()
        zadanie.add_header('Authorization', 'Basic ' + poswiadczenie)
    try:
        with _otwieracz().open(zadanie, timeout=limit) as odpowiedz:
            surowe = _rozpakuj(odpowiedz.read(), odpowiedz.headers.get('Content-Encoding', ''))
    except urllib.error.HTTPError as powod:
        if powod.code in (401, 403):
            raise _Logowanie()
        raise OSError(f'strona odpowiedziała {powod.code}')
    except urllib.error.URLError as powod:
        raise OSError(f'nie mogę pobrać strony: {powod.reason}')
    if b'LOGIN' in surowe[:400].upper():
        raise _Logowanie()
    return surowe


def _rozpakuj(surowe, kodowanie):
    """Sterownik potrafi spakować odpowiedź, nawet gdy o to nie prosimy."""
    # Przy urwanym strumieniu (czytamy czasem tylko początek odpowiedzi)
    # gzip rzuca EOFError, a to nie jest OSError — stąd szeroki wyjątek.
    if surowe[:2] == b'\x1f\x8b' or 'gzip' in kodowanie.lower():
        try:
            return gzip.decompress(surowe)
        except Exception:                                        # noqa: BLE001
            pass
    if 'deflate' in kodowanie.lower():
        try:
            return zlib.decompress(surowe, -zlib.MAX_WBITS)
        except Exception:                                        # noqa: BLE001
            pass
    return surowe


# ───────────────────────────── sterowanie ─────────────────────────────
#
# Panel sterownika nie wysyła nowej wartości, tylko impuls „naciśnięto przycisk":
# POST na tę samą stronę, treść `<nazwa zmiennej>=1`. Sterownik sam przesuwa
# nastawę o 0,1 °C i sam pilnuje swoich granic — więc błąd po naszej stronie
# może co najwyżej przesunąć nastawę o dziesiątą stopnia, a nie ustawić
# bezsensownej wartości.
#
# Sterujemy wyłącznie tym, co jest w tej tabeli. Panel po sieci podaje **nazwę
# akcji**, nigdy nazwę zmiennej — inaczej każdy w sieci domowej mógłby zapisać
# dowolny parametr sterownika, łącznie z tymi, których cofnięcie wymaga serwisu.

STEROWANIE = {
    'nastawa-w-gore': ('__TCA37B6A0_BOOL_i', 'Nastawa pokojowa w górę'),
    'nastawa-w-dol':  ('__TF795EE37_BOOL_i', 'Nastawa pokojowa w dół'),
}

# Poza tym zakresem nie ustawiamy nic, nawet gdyby sterownik pozwalał.
NASTAWA_MIN, NASTAWA_MAX = 15.0, 24.0
KROK_NASTAWY = 0.1


def impuls(url, akcja, uzytkownik=None, haslo=None, limit=15, ciasteczko=None):
    """Wysyła jedno „naciśnięcie przycisku" do sterownika."""
    if akcja not in STEROWANIE:
        raise OSError(f'nieznana akcja: {akcja}')
    zmienna = STEROWANIE[akcja][0]
    czesci = urllib.parse.urlsplit(url)
    baza = urllib.parse.urlunsplit((czesci.scheme, czesci.netloc, '/', '', ''))

    def wyslij():
        tresc = urllib.parse.urlencode({zmienna: '1'}).encode()
        zadanie = urllib.request.Request(url, data=tresc, headers=dict(
            _NAGLOWKI, **{'Content-Type': 'application/x-www-form-urlencoded',
                          'Origin': baza.rstrip('/'), 'Referer': url}))
        if ciasteczko:
            zadanie.add_header('Cookie', ciasteczko)
        try:
            with _otwieracz().open(zadanie, timeout=limit) as odpowiedz:
                return _rozpakuj(odpowiedz.read(), odpowiedz.headers.get('Content-Encoding', ''))
        except urllib.error.HTTPError as powod:
            if powod.code in (401, 403):
                raise _Logowanie()
            raise OSError(f'sterownik odpowiedział {powod.code}')
        except urllib.error.URLError as powod:
            raise OSError(f'nie mogę wysłać polecenia: {powod.reason}')

    wynik = wyslij()
    if b'LOGIN' in wynik[:400].upper():
        # Sesja wygasła między odczytem a zapisem — logujemy się i powtarzamy raz.
        if not uzytkownik:
            uzytkownik, haslo = wczytaj_logowanie()
        if not uzytkownik:
            raise OSError('sterownik żąda zalogowania, a nie mam loginu ani hasła')
        zaloguj(baza, uzytkownik, haslo, limit)
        wynik = wyslij()
        if b'LOGIN' in wynik[:400].upper():
            raise OSError('zalogowałem się, ale sterownik nie przyjął polecenia')
    return czytaj_zmienne(wynik)


def ustaw_nastawe(url, cel, zmienna_nastawy, uzytkownik=None, haslo=None,
                  ciasteczko=None, najwiecej_krokow=120):
    """Doprowadza nastawę pokojową do celu serią impulsów.

    Jeden impuls to 0,1 °C, więc droga z 15,3 na 21,0 to blisko sześćdziesiąt
    kliknięć. Nie liczymy ich w ciemno: po każdym impulsie czytamy, ile
    faktycznie jest, i przerywamy, gdy odczyt przestaje się ruszać — inaczej
    przy zablokowanej nastawie wysyłalibyśmy setki poleceń w nieskończoność."""
    cel = max(NASTAWA_MIN, min(NASTAWA_MAX, round(float(cel), 1)))
    zmienne = pobierz_strone(url, uzytkownik, haslo, ciasteczko=ciasteczko)
    teraz = liczba(zmienne.get(zmienna_nastawy))
    if teraz is None:
        raise OSError('nie widzę nastawy pokojowej na tej stronie')

    bez_ruchu = 0
    for _ in range(najwiecej_krokow):
        if abs(teraz - cel) < KROK_NASTAWY / 2:
            return {'nastawa': teraz, 'cel': cel, 'osiagnieto': True}
        akcja = 'nastawa-w-gore' if cel > teraz else 'nastawa-w-dol'
        zmienne = impuls(url, akcja, uzytkownik, haslo, ciasteczko=ciasteczko)
        po = liczba(zmienne.get(zmienna_nastawy))
        if po is None or abs(po - teraz) < KROK_NASTAWY / 2:
            bez_ruchu += 1
            if bez_ruchu >= 3:
                return {'nastawa': teraz, 'cel': cel, 'osiagnieto': False,
                        'powod': 'sterownik nie przyjmuje dalszych zmian'}
        else:
            bez_ruchu = 0
            teraz = po
        time.sleep(0.25)          # sterownik nie lubi serii bez przerwy
    return {'nastawa': teraz, 'cel': cel, 'osiagnieto': False,
            'powod': f'przerwałem po {najwiecej_krokow} krokach'}


def czytaj_zmienne(surowe):
    """Z treści strony wyciąga {nazwa zmiennej: wartość jako tekst}."""
    try:
        korzen = ET.fromstring(surowe)
        zmienne = {w.get('NAME'): w.get('VALUE', '') for w in korzen.iter('INPUT') if w.get('NAME')}
        if zmienne:
            return zmienne
    except ET.ParseError:
        pass
    # gdyby XML był niedomknięty albo w innym kodowaniu — bierzemy po znaku
    tekst = surowe.decode('windows-1250', errors='replace') if isinstance(surowe, bytes) else surowe
    zmienne = dict(re.findall(r'<INPUT\s+NAME="([^\"]+)"\s+VALUE="([^\"]*)"', tekst))
    if not zmienne:
        poczatek = ' '.join(tekst[:200].split())
        raise OSError('sterownik odpowiedział, ale nie widzę w odpowiedzi żadnych wartości.\n'
                      f'   Początek tego, co przyszło: {poczatek[:160] or "(pusto)"}')
    return zmienne


def bez_ogonkow(tekst):
    rozlozone = unicodedata.normalize('NFD', str(tekst or ''))
    return ''.join(z for z in rozlozone if unicodedata.category(z) != 'Mn').lower().strip()


def liczba(tekst):
    try:
        return float(str(tekst).replace(',', '.'))
    except (TypeError, ValueError):
        return None


def rodzaj_zmiennej(nazwa):
    """Z nazwy zmiennej czyta jej typ: __T9E13248E_REAL_.1f → REAL."""
    trafienie = re.match(r'_*T[0-9A-Fa-f]+_([A-Z]+)', str(nazwa))
    return trafienie.group(1) if trafienie else '?'


def strona(argumenty):
    zmienne = pobierz_strone(argumenty.host, argumenty.uzytkownik, argumenty.haslo,
                             ciasteczko=argumenty.ciasteczko)
    print(f'Zmiennych na stronie: {len(zmienne)}\n')

    liczbowe = {n: w for n, w in zmienne.items() if rodzaj_zmiennej(n) in ('REAL', 'INT', 'UINT', 'USINT', 'DINT')}
    napisy = {n: w for n, w in zmienne.items() if rodzaj_zmiennej(n) == 'STRING' and w.strip()}
    logiczne = {n: w for n, w in zmienne.items() if rodzaj_zmiennej(n) == 'BOOL'}
    inne = {n: w for n, w in zmienne.items()
            if n not in liczbowe and n not in napisy and n not in logiczne}

    print('LICZBY  (to z nich robimy czujniki)')
    for n, w in sorted(liczbowe.items(), key=lambda x: -abs(liczba(x[1]) or 0)):
        print(f'   {n:<30} {w:>10}')
    if inne:
        print('\nDATY I GODZINY')
        for n, w in sorted(inne.items()):
            print(f'   {n:<30} {w:>10}')
    print('\nNAPISY  (podpisy z ekranu — pomagają rozpoznać, co jest czym)')
    for n, w in sorted(napisy.items()):
        print(f'   {n:<30} {w}')
    print(f'\nWARTOŚCI LOGICZNE: {len(logiczne)} (włączniki i sygnalizacja)')
    print('\nDalej: przepisz odczyty z ekranu do panel-acond.json i uruchom')
    print(f'   python3 pompa-acond.py dopasuj {argumenty.host} --panel panel-acond.json')


SZUKANE_DOMYSLNE = ('hdo', 'sg ', 'sg-', 'sgready', 'sg ready', 'blokad', 'wejscie', 'wejsc',
                    'styk', 'sygnal', 'zewnetrzn', 'g12', 'taryf', 'nadrzedn', 'modbus',
                    'harmonogram', 'program', 'czas')


def strony(argumenty):
    """Przegląda ekrany sterownika i pokazuje, co na nich jest.

    Panel ACOND THERM serwuje kolejne ekrany jako PAGE<numer>.XML. Przejrzenie ich
    wszystkich to najprostszy sposób, żeby dowiedzieć się, jakie funkcje sterownik
    w ogóle ma — bez dokumentacji i bez serwisu."""
    baza = argumenty.host.rstrip('/')
    baza = re.sub(r'/PAGE\d+\.XML$', '', baza, flags=re.I)
    szukane = ([bez_ogonkow(x) for x in argumenty.szukaj.split(',')]
               if argumenty.szukaj else list(SZUKANE_DOMYSLNE))

    print(f'Przeglądam {baza}/PAGE{argumenty.od}.XML … PAGE{argumenty.do_strony}.XML\n')
    znalezione, trafienia = [], []
    for numer in range(argumenty.od, argumenty.do_strony + 1):
        adres = f'{baza}/PAGE{numer}.XML'
        try:
            zmienne = pobierz_strone(adres, argumenty.uzytkownik, argumenty.haslo, limit=6,
                                             ciasteczko=argumenty.ciasteczko)
        except OSError:
            continue
        if not zmienne:
            continue
        napisy = [w.strip() for n, w in zmienne.items()
                  if rodzaj_zmiennej(n) == 'STRING' and w.strip()]
        znalezione.append((numer, len(zmienne), napisy))
        pasujace = [n for n in napisy if any(sz in bez_ogonkow(n) for sz in szukane)]
        etykieta = f'PAGE{numer}'
        print(f'   {etykieta:<10} zmiennych: {len(zmienne):<4} napisów: {len(napisy)}'
              + ('   ← ' + ' | '.join(pasujace[:3]) if pasujace else ''))
        if pasujace:
            trafienia.append((numer, pasujace))

    if not znalezione:
        return print('\nNie odpowiedziała żadna strona. Sprawdź adres i to, czy jesteś zalogowany.')

    print(f'\nOdpowiedziało stron: {len(znalezione)}')
    if trafienia:
        print('\nSTRONY Z INTERESUJĄCYMI NAPISAMI')
        for numer, pasujace in trafienia:
            print(f'\n   PAGE{numer}.XML')
            for napis in pasujace:
                print(f'      {napis}')
    else:
        print('\nŻaden napis nie pasował do szukanych słów. Wypisz wszystko:')
        print(f'   python3 pompa-acond.py strony {baza} --szukaj-wszystko')

    if argumenty.szukaj_wszystko:
        print('\nWSZYSTKIE NAPISY ZE WSZYSTKICH STRON')
        for numer, ile, napisy in znalezione:
            print(f'\n   ── PAGE{numer}.XML ──')
            for napis in napisy:
                print(f'      {napis}')


_ZAMEK_HISTORII = threading.Lock()


def _kolumny_historii(plik, zmienne, opisy):
    """Kolejność kolumn CSV. Gdy plik już jest, trzyma się jego nagłówka."""
    nazwa = lambda z: opisy.get(z, [z])[0]
    liczbowe = sorted((n for n, w in zmienne.items() if liczba(w) is not None),
                      key=lambda n: (nazwa(n) == n, nazwa(n)))
    if os.path.exists(plik):
        with open(plik, encoding='utf-8') as f:
            naglowek = f.readline().rstrip('\n').split(';')[1:]
        wg_nazwy = {nazwa(n): n for n in liczbowe}
        return [wg_nazwy.get(n) for n in naglowek], False
    return liczbowe, True


def _dopisz_odczyt(plik, zmienne, opisy):
    """Dokłada jeden wiersz do CSV — z niego bierze się wykres na panelu."""
    with _ZAMEK_HISTORII:
        kolumny, nowy = _kolumny_historii(plik, zmienne, opisy)
        wiersz = [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
        wiersz += ['' if z is None else str(zmienne.get(z, '')).strip() for z in kolumny]
        with open(plik, 'a', encoding='utf-8') as f:
            if nowy:
                f.write(';'.join(['czas'] + [opisy.get(n, [n])[0] for n in kolumny]) + '\n')
            f.write(';'.join(wiersz) + '\n')


_PAMIEC_PLIKOW = {}
_ZAMEK_PAMIECI_PLIKOW = threading.Lock()


def _z_pamieci(funkcja, plik, waznosc_s=600):
    """Wynik przeliczenia pliku — liczony raz na zmianę pliku, nie co zapytanie.

    Do 29.11 każde odświeżenie strony czytało i parsowało CAŁE dane-pompy.csv,
    dwa razy. W październiku plik był mały; pod koniec listopada miał 2,4 MB
    i 5500 wierszy po 130 kolumn. Jedno zapytanie trwało ćwierć sekundy, ale
    osiem naraz (karty, telefon, ponowienia przeglądarki) — po 8 sekund każde,
    bo wątki biły się o jeden procesor Pythona. Na wolniejszym komputerze
    przekraczało to cierpliwość przeglądarki, ta ponawiała, wątków przybywało
    i panel już nie wstawał: strona wisiała, choć wszystko inne pracowało.

    Teraz liczy jeden wątek naraz, reszta czeka na gotowy wynik, a wynik
    trzymamy, dopóki plik się nie zmieni (zapis jest co 5 minut) — najdłużej
    10 minut, bo „ostatnia doba" i „od północy" zależą też od zegara."""
    try:
        st = os.stat(plik)
        wersja = (st.st_mtime_ns, st.st_size)
    except OSError:
        wersja = None
    klucz = (funkcja.__name__, plik)
    with _ZAMEK_PAMIECI_PLIKOW:
        wpis = _PAMIEC_PLIKOW.get(klucz)
        if wpis and wpis[0] == wersja and time.time() - wpis[2] < waznosc_s:
            return wpis[1]
        wynik = funkcja(plik)
        _PAMIEC_PLIKOW[klucz] = (wersja, wynik, time.time())
        return wynik


def _historia_z_pliku(plik, godzin=24):
    """Ostatnia doba z zapisu — do wykresu na panelu."""
    if not os.path.exists(plik):
        return []
    with open(plik, encoding='utf-8') as f:
        naglowek = f.readline().rstrip('\n').split(';')
        wiersze = [w.rstrip('\n').split(';') for w in f if w.strip()]
    # Szukamy po fragmencie nazwy, od najkrótszej — żeby „Temperatura zewnętrzna"
    # wygrała z „Temperatura zewnętrzna średnia". Ale fragment musi być pełny:
    # samo „pokojowa" pasuje też do „Nastawa pokojowa", która jest KRÓTSZA —
    # i przez to wykres przez półtora miesiąca rysował nastawę zamiast
    # temperatury w domu. Widać to było dopiero, gdy nastawa zaczęła się ruszać.
    szukaj = lambda fragment: next(
        (i for i, n in sorted(enumerate(naglowek), key=lambda x: len(x[1]))
         if fragment in bez_ogonkow(n)), None)
    i_pok = szukaj('temperatura pokojowa')
    i_zew = szukaj('temperatura zewnetrzna')
    i_nas = szukaj('nastawa pokojowa')
    granica = datetime.now() - timedelta(hours=godzin)
    wynik = []
    for wiersz in wiersze[-4000:]:
        try:
            czas = datetime.strptime(wiersz[0][:19], '%Y-%m-%d %H:%M:%S')
        except ValueError:
            continue
        if czas < granica:
            continue
        odczyt = lambda i: (liczba(wiersz[i]) if i is not None and i < len(wiersz) else None)
        wynik.append({'czas': int(czas.timestamp()),
                      'pokojowa': odczyt(i_pok), 'zewnetrzna': odczyt(i_zew),
                      'nastawa': odczyt(i_nas)})
    return wynik[::max(1, len(wynik) // 200)] if wynik else []


PLIK_KOMINKA = os.path.join(KATALOG, 'kominek.csv')
_ZAMEK_KOMINKA = threading.Lock()
CZAS_CSV = '%Y-%m-%d %H:%M:%S'


def _wczytaj_kominek(plik):
    """Dziennik palenia w kominku: para godzin na wiersz, najstarsze pierwsze.

    Kominek stoi sześć metrów od czujnika pokojowego i przy paleniu podbija go
    o dwa–trzy stopnie. Sterownik bierze to za ciepło w całym domu i wstrzymuje
    pompę. Bez zapisu, kiedy się paliło, taka przerwa w danych wygląda jak
    awaria — a jest skutkiem ognia w salonie."""
    if not os.path.exists(plik):
        return []
    wpisy = []
    with open(plik, encoding='utf-8') as f:
        for numer, linia in enumerate(f):
            pola = linia.rstrip('\n').split(';')
            if not pola or not pola[0].strip():
                continue
            if numer == 0 and pola[0].strip() == 'od':
                continue
            if _chwila(pola[0]) is None:
                continue   # śmieć w pliku nie może udawać wpisu
            koniec = pola[1].strip() if len(pola) > 1 else ''
            wpisy.append({'od': pola[0].strip(),
                          'do': koniec if _chwila(koniec) else None})
    return wpisy


def _zapisz_kominek(plik, wpisy):
    with open(plik, 'w', encoding='utf-8') as f:
        f.write('od;do\n')
        for wpis in wpisy:
            f.write(f"{wpis['od']};{wpis['do'] or ''}\n")


def _chwila(tekst):
    try:
        return datetime.strptime(tekst[:19], CZAS_CSV)
    except (ValueError, TypeError):
        return None


def _stan_kominka(plik, ile=6):
    """Co panel ma pokazać: czy pali się teraz i ostatnie paleniska."""
    wpisy = _wczytaj_kominek(plik)
    otwarty = wpisy[-1] if wpisy and wpisy[-1]['do'] is None else None
    zaczal = _chwila(otwarty['od']) if otwarty else None
    ostatnie = []
    for wpis in wpisy[-ile:][::-1]:
        od, do = _chwila(wpis['od']), _chwila(wpis['do'])
        if od is None:
            continue
        ostatnie.append({
            'od': int(od.timestamp()),
            'do': int(do.timestamp()) if do else None,
            'minut': int((do - od).total_seconds() // 60) if do else None,
        })
    stan = {'pali_sie': otwarty is not None, 'ostatnie': ostatnie}
    if zaczal:
        stan['od'] = int(zaczal.timestamp())
        # Zapomniane „wygasło" potrafi wisieć dobami i psuć każdą późniejszą
        # analizę. Panel ma o tym przypomnieć, ale nic nie zamykać za Jacka —
        # zmyślona godzina byłaby gorsza niż jej brak.
        stan['dlugo'] = (datetime.now() - zaczal) > timedelta(hours=12)
    return stan


def _zapisz_palenie(plik, akcja):
    """Otwiera albo zamyka wpis w dzienniku kominka. Zwraca nowy stan."""
    if akcja not in ('rozpal', 'wygas'):
        raise ValueError(f'Nieznana akcja: {akcja}')
    with _ZAMEK_KOMINKA:
        wpisy = _wczytaj_kominek(plik)
        teraz = datetime.now().strftime(CZAS_CSV)
        pali_sie = bool(wpisy) and wpisy[-1]['do'] is None
        if akcja == 'rozpal' and not pali_sie:
            wpisy.append({'od': teraz, 'do': None})
        elif akcja == 'wygas' and pali_sie:
            wpisy[-1]['do'] = teraz
        _zapisz_kominek(plik, wpisy)
    return _stan_kominka(plik)


def _zuzycie_z_licznika(plik):
    """Ile prądu pompa zjadła dziś i wczoraj — z przyrostu licznika.

    Sam licznik (4506 kWh) nic nie mówi, bo liczy od uruchomienia pompy.
    Znaczenie ma dopiero różnica: stan teraz minus stan o północy. Dlatego
    bierzemy ostatni odczyt sprzed każdej północy jako punkt odniesienia —
    a nie pierwszy odczyt danego dnia, który mógłby wypaść dopiero po
    kilku godzinach i zjeść część zużycia."""
    if not os.path.exists(plik):
        return {}
    with open(plik, encoding='utf-8') as f:
        naglowek = f.readline().rstrip('\n').split(';')
        wiersze = [w.rstrip('\n').split(';') for w in f if w.strip()]
    kolumna = next((i for i, n in enumerate(naglowek) if 'licznik' in bez_ogonkow(n)), None)
    if kolumna is None:
        return {}

    odczyty = []
    for wiersz in wiersze:
        if kolumna >= len(wiersz):
            continue
        wartosc = liczba(wiersz[kolumna])
        try:
            czas = datetime.strptime(wiersz[0][:19], '%Y-%m-%d %H:%M:%S')
        except ValueError:
            continue
        if wartosc is not None:
            odczyty.append((czas, wartosc))
    if not odczyty:
        return {}

    # Odczyt sprzed północy jest punktem odniesienia tylko wtedy, gdy naprawdę
    # jest sprzed północy — a nie sprzed trzech tygodni. Po przerwie w zapisie
    # (pompa nieosiągalna, komputer wyłączony) najbliższy wcześniejszy odczyt
    # bywa sprzed miesiąca i różnica wobec niego nie jest zużyciem dobowym.
    LUKA = timedelta(hours=6)

    polnoc = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    ostatni_przed = lambda chwila: next(
        ((c, w) for c, w in reversed(odczyty) if c < chwila), None)

    wynik = {}
    o_polnocy = ostatni_przed(polnoc)
    if o_polnocy and polnoc - o_polnocy[0] <= LUKA:
        wynik['dzis'] = round(odczyty[-1][1] - o_polnocy[1], 1)
        wczoraj = ostatni_przed(polnoc - timedelta(days=1))
        if wczoraj and (polnoc - timedelta(days=1)) - wczoraj[0] <= LUKA:
            wynik['wczoraj'] = round(o_polnocy[1] - wczoraj[1], 1)
    else:
        # Nie ma czym zmierzyć doby. Mówimy tylko to, co wiemy na pewno:
        # o ile licznik urósł od ostatniego zapisu i z kiedy on pochodzi.
        poczatek = o_polnocy or odczyty[0]
        wynik['od_odczytu'] = round(odczyty[-1][1] - poczatek[1], 1)
        wynik['odczyt_z'] = poczatek[0].strftime('%d.%m %H:%M')
    return wynik


# --- Automat słoneczny ------------------------------------------------------
# Sterownik dobiera grzanie z krzywej i z nastawy pokojowej. Nie wie natomiast,
# czy dziś świeci — a to jest jedyna informacja, która decyduje, czy warto
# wepchnąć ciepło w podłogę w południe, czy lepiej go nie robić wcale.
#
# Panel tę informację ma. Więc w dzień pogodny podnosi nastawę na czas okna
# słonecznego, a poza nim trzyma bazową. Dom magazynuje ciepło zrobione
# z dachu i oddaje je nocą, zamiast dogrzewać się z sieci nad ranem.
#
# Trzy zasady, których ten automat przestrzega:
#   1. Bez pliku ustawień nie robi NIC. Milczące sterowanie cudzym ogrzewaniem
#      byłoby nadużyciem.
#   2. Gdy ktoś ruszy nastawę ręcznie, automat ustępuje do końca okna.
#      Człowiek przy panelu wie więcej niż prognoza.
#   3. Każda zmiana ląduje w slonce.csv. Jeśli rachunek wyjdzie dziwny,
#      ma być czym to sprawdzić.
PLIK_SLONCA = os.path.join(KATALOG, 'slonce.json')
PLIK_DZIENNIKA_SLONCA = os.path.join(KATALOG, 'slonce.csv')
_SLONCE = {'cel': None, 'powod': 'automat nieuruchomiony', 'kiedy': None,
           'pauza_do': None, 'blad': None, 'blad_od': None}
_ZAMEK_SLONCA = threading.Lock()
TOLERANCJA_NASTAWY = 0.15          # mniej niż jeden impuls i pół
# Osobny, znacznie szerszy próg na pytanie "czy ruszył to człowiek". Zapis
# idzie impulsami po 0,1 °C i potrafi przestrzelić o jeden czy dwa — 24.10
# kazaliśmy 22,0, a sterownik stanął na 22,1. Przy jednym progu taki rozjazd
# automat wziąłby za cudzą rękę i zamilkł na resztę dnia. Człowiek przy
# panelu rusza nastawę o stopnie, nie o dziesiąte części.
PROG_RECZNEJ = 0.5


_ES_CONTINUOUS, _ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
WISZACE_ZAPYTANIE_S = 30          # po tylu sekundach zapytanie strony uznajemy za zawieszone


class SerwerPanelu(ThreadingHTTPServer):
    """Serwer, którego drugi egzemplarz nie wejdzie na ten sam port.

    Python ustawia gniazdu SO_REUSEADDR, a na Windowsie to znaczy coś innego
    niż na Linuksie: drugi proces może zająć ZAJĘTY już port i oba słuchają
    naraz. 29.11 tak właśnie chodziły dwa panele — ukryty z Harmonogramu
    i ręczny w czarnym oknie — kłócąc się o jedyną sesję sterownika, a moja
    ochrona „drugi odbije się od portu" na Windowsie nie działała wcale.
    SO_EXCLUSIVEADDRUSE przywraca to, co miało być: drugi dostaje odmowę."""

    def server_bind(self):
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.allow_reuse_address = False
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def nie_usypiaj(trzymaj):
    """Prosi Windowsa, żeby nie usypiał komputera (albo cofa tę prośbę).

    To ten sam mechanizm, którego używa odtwarzacz filmów: dopóki prośba
    trwa, komputer nie zaśnie sam z bezczynności, ale ekran może zgasnąć,
    a ręczne uśpienie nadal działa. Prośba należy do wątku, który ją złożył
    — dlatego woła ją zawsze wątek automatu. Poza Windowsem nic nie robi."""
    try:
        import ctypes                                               # noqa: PLC0415
        ustaw = ctypes.windll.kernel32.SetThreadExecutionState
    except (ImportError, AttributeError, OSError):
        return False
    ustaw(_ES_CONTINUOUS | (_ES_SYSTEM_REQUIRED if trzymaj else 0))
    return True


def wczytaj_slonce(plik=None):
    """Ustawienia automatu. Brak pliku znaczy: nie sterujemy."""
    plik = plik or PLIK_SLONCA
    if not os.path.exists(plik):
        return None
    try:
        with open(plik, encoding='utf-8') as f:
            dane = json.load(f)
    except (ValueError, OSError):
        return None
    if not dane.get('wlaczone'):
        return None
    okno = dane.get('okno') or [10, 16]
    try:
        schody = []
        for od, do, ile in dane.get('schody') or []:
            schody.append((float(od), float(do), float(ile)))
        podbicie = dane.get('podbicie_nad_pokojem')
        noc = dane.get('nastawa_noc')
        return {'okno': (float(okno[0]), float(okno[1])),
                'prog_kwh': float(dane.get('prog_kwh', 1.5)),
                # Próg względem bezchmurnego nieba — zimą próg w kWh/m² jest
                # nieosiągalny nawet w najpogodniejszy dzień. null wyłącza.
                'prog_wzgledny': (None if dane.get('prog_wzgledny', 0.6) is None
                                  else float(dane.get('prog_wzgledny', 0.6))),
                'nastawa_slonce': float(dane['nastawa_slonce']),
                'nastawa_baza': float(dane['nastawa_baza']),
                'schody': schody,
                'podbicie_nad_pokojem': None if podbicie is None else float(podbicie),
                'nastawa_max': float(dane.get('nastawa_max', 23.5)),
                'nastawa_noc': None if noc is None else float(noc),
                'noc_od': float(dane.get('noc_od', 18))}
    except (KeyError, TypeError, ValueError, IndexError):
        return None


def _godzina(ile):
    """8.5 -> '8:30'. Godziny trzymamy ułamkiem, bo południe nie wypada
    równo o pełnej i 13:30 bywa sensowniejszą granicą niż 13:00."""
    minuty = int(round(ile * 60))
    return f'{minuty // 60}:{minuty % 60:02d}'


def _czy_slonecznie(suma, bezchmurnie, ustawienia):
    """Słonecznie, gdy suma przekracza próg w kWh/m² ALBO — zimą — gdy jest
    blisko tego, co dałoby bezchmurne niebo. Latem rozstrzyga pierwszy warunek,
    zimą drugi; żaden dotychczas słoneczny dzień nie staje się pochmurny."""
    if suma is None:
        return False
    if suma >= ustawienia['prog_kwh']:
        return True
    wzgl = ustawienia.get('prog_wzgledny')
    return bool(wzgl and bezchmurnie and suma >= wzgl * bezchmurnie)


def _opis_sumy(suma, bezchmurnie):
    if bezchmurnie:
        return f'{suma:.1f} kWh/m², {round(100 * suma / bezchmurnie)} % bezchmurnego'
    return f'{suma:.1f} kWh/m²'


def cel_nastawy(ustawienia, pogoda, teraz=None, pamiec=None, pokojowa=None):
    """Jaka nastawa ma obowiązywać w tej chwili i dlaczego.

    Czysta decyzja, bez sieci i bez zapisu — żeby dała się sprawdzić testem.
    `pamiec` to słownik, w którym zapamiętujemy werdykt dnia; podaj None, żeby
    liczyć od zera. `pokojowa` to bieżąca temperatura w domu — potrzebna tylko
    wtedy, gdy ustawienia mają `podbicie_nad_pokojem`."""
    teraz = teraz or datetime.now()
    if not ustawienia:
        return None, 'automat wyłączony'
    if not pogoda or pogoda.get('suma_okna') is None:
        # Bez prognozy nie zgadujemy: zostawiamy nastawę tak, jak jest.
        return None, 'brak prognozy — nic nie zmieniam'
    od, do = ustawienia['okno']
    zegar = teraz.hour + teraz.minute / 60.0
    w_oknie = od <= zegar < do
    # „wymuszone" to przycisk „Słonecznie dziś" — Jacek widzi niebo.
    slonecznie = bool(pogoda.get('wymuszone')) or _czy_slonecznie(
        pogoda['suma_okna'], pogoda.get('bezchmurnie_okna'), ustawienia)
    opis = _opis_sumy(pogoda['suma_okna'], pogoda.get('bezchmurnie_okna'))
    if w_oknie and pamiec is not None:
        # Prognoza drga: 24.10 suma okna chodziła między 1,53 a 1,68 przy progu
        # 1,50. Gdyby zeszła na chwilę poniżej, nastawa spadłaby o dwa stopnie
        # w środku dnia i zaraz wróciła — dwa razy po dwadzieścia impulsów
        # i szarpnięcie całą podłogą. Decyzję podejmujemy raz, przy wejściu
        # w okno, i trzymamy się jej do wieczora.
        if pamiec.get('dzien') != teraz.date():
            pamiec.clear()
            pamiec['dzien'] = teraz.date()
            pamiec['slonecznie'] = slonecznie
            # Kominek grzeje powietrze, nie podłogę. 20.10 po pięciu godzinach
            # palenia pokój miał 22,2 °C, a woda w obiegu spadła z 23,6 na 19,1 —
            # jastrych był pusty, choć termometr mówił, że ciepło. Sterownik
            # patrzy tylko na powietrze, więc nazajutrz nie grzeje wcale.
            # Dlatego nastawę odnosimy do temperatury zastanej przy wejściu
            # w okno, a nie do stałej liczby. Odniesienie bierzemy raz, bo
            # inaczej cel goniłby własny ogon.
            pamiec['dodatek'] = 0.0
            podbicie = ustawienia.get('podbicie_nad_pokojem')
            if podbicie is not None and pokojowa is not None:
                pamiec['dodatek'] = max(0.0, (pokojowa + podbicie)
                                        - ustawienia['nastawa_slonce'])
        slonecznie = pamiec['slonecznie']
    if w_oknie and slonecznie:
        # Schody to podbicie w podbiciu: w samo południe, gdy panele dają
        # najwięcej, można pozwolić sobie na stopień więcej niż na brzegach
        # okna. Pierwszy pasujący wygrywa, więc kolejność w pliku ma znaczenie.
        dodatek = (pamiec or {}).get('dodatek') or 0.0
        sufit = ustawienia.get('nastawa_max', 23.5)
        podnies = lambda ile: round(min(ile + dodatek, sufit), 1)   # noqa: E731
        ponad = f' (+{dodatek:.1f} nad zastaną)' if dodatek else ''
        for poczatek, koniec, ile in ustawienia.get('schody') or []:
            if poczatek <= zegar < koniec:
                return (podnies(ile), f"słońce {opis} — "
                        f"szczyt {_godzina(poczatek)}–{_godzina(koniec)}{ponad}")
        return (podnies(ustawienia['nastawa_slonce']),
                f"słońce {opis} — "
                f"grzeję do {_godzina(do)}{ponad}")
    if w_oknie:
        return (ustawienia['nastawa_baza'],
                f"pochmurno ({opis}) — bez podbicia")
    # Poza oknem zwykle trzymamy bazę. Wyjątek: noc przed słonecznym dniem.
    # 26.10 dom zszedł pod nastawę o 4 rano i pompa przepracowała sześć godzin
    # do wschodu — 5 z 12 kilowatogodzin doby poszło, zanim panele ruszyły,
    # przy COP 4,7 zamiast 5,1. A dzień wcześniej dom przeleżał całą dobę bez
    # grzania na ładunku z poprzedniego okna. Skoro jastrych to wytrzymuje,
    # przed słonecznym dniem nie ma po co dogrzewać nocą.
    noc = ustawienia.get('nastawa_noc')
    if noc is not None:
        wieczorem = zegar >= ustawienia.get('noc_od', 18)
        nad_ranem = zegar < od
        # Wieczorem patrzymy na jutro, nad ranem na dziś — to ten sam dzień.
        zapowiedz = pogoda.get('suma_jutra') if wieczorem else pogoda['suma_okna']
        nizej = _czy_slonecznie(zapowiedz, pogoda.get('bezchmurnie_jutra' if wieczorem
                                                      else 'bezchmurnie_okna'), ustawienia)
        if (wieczorem or nad_ranem) and pamiec is not None:
            # Noc też trzeba zatrzasnąć. 27/28.10 prognoza krążyła wokół progu
            # 1,2 i nastawa przeskakiwała sześć razy w trzynaście godzin:
            # 19,5 → 20,0 → 19,5 → 20,0 → 19,5 → 20,0. Każdy skok to pół stopnia
            # i kilka impulsów do sterownika, bez żadnego pożytku.
            # Kluczem jest doba PORANKA, który tę noc kończy — dzięki temu
            # wieczorny werdykt i nadranny dotyczą tego samego klucza.
            klucz = teraz.date() + timedelta(days=1) if wieczorem else teraz.date()
            if pamiec.get('noc') != klucz:
                pamiec['noc'] = klucz
                pamiec['noc_nizej'] = nizej
                pamiec['noc_ile'] = zapowiedz
            nizej = pamiec['noc_nizej']
            zapowiedz = pamiec['noc_ile']
        if (wieczorem or nad_ranem) and nizej:
            ile = f'{zapowiedz:.1f} kWh/m²' if zapowiedz is not None else 'prognoza'
            if wieczorem:
                powod = f'jutro słońce ({ile}) — noc niżej, dogrzeję w oknie'
            else:
                powod = f'dziś słońce ({ile}) — czekam do {_godzina(od)}'
            return noc, powod
    return (ustawienia['nastawa_baza'],
            f'poza oknem {_godzina(od)}–{_godzina(do)}')


def _dopisz_slonce(plik, chwila, cel, przed, po, powod, udalo):
    try:
        nowy = not os.path.exists(plik) or os.path.getsize(plik) == 0
        with open(plik, 'a', encoding='utf-8') as f:
            if nowy:
                f.write('czas;cel;nastawa_przed;nastawa_po;udalo_sie;powod\n')
            f.write(f'{chwila:%Y-%m-%d %H:%M:%S};{cel};{przed};{po};'
                    f'{"tak" if udalo else "nie"};{powod}\n')
    except OSError:
        pass


def _slonce_na_panel():
    with _ZAMEK_SLONCA:
        stan = dict(_SLONCE)
    if stan['kiedy']:
        stan['sprzed'] = int(time.time() - stan['kiedy'])
    # Błąd bez daty wygląda jak błąd sprzed chwili. 29.10 panel pokazywał
    # „nie wiem, w jakiej jestem sieci" długo po tym, jak awaria się skończyła,
    # i nie dało się odróżnić usterki trwającej od takiej, która już minęła.
    # `blad_od` liczy się tylko wtedy, gdy błąd faktycznie trwa.
    if stan.get('blad') and stan.get('blad_od'):
        stan['blad_sprzed'] = int(time.time() - stan['blad_od'])
    stan.pop('kiedy', None)
    stan.pop('blad_od', None)
    return stan


# --- Pogoda z zewnątrz -------------------------------------------------------
# Czujnik zewnętrzny pompy stoi w słońcu: 17.10.2026 pokazał 6,7 °C o 8:08
# i 17,4 °C o 12:15. Sterownik dobiera po nim temperaturę wody, więc trzeba
# widzieć obok odczyt niezależny. Druga rzecz to prognoza nasłonecznienia —
# mówi rano, czy południowe grzanie pójdzie z dachu, czy z sieci.
# Okno musi odpowiadać harmonogramom w sterowniku: od 18.10.2026 to 11:00–16:00
# (wcześniej 10:00, ale o dziesiątej w październiku panele ledwo ruszają).
OKNO_GRZANIA = (11, 16)
ODSTEP_POGODY = 15 * 60
_POGODA = {'dane': None, 'kiedy': 0.0, 'blad': None}
_ZAMEK_POGODY = threading.Lock()
PLIK_POGODY = os.path.join(KATALOG, 'pogoda.csv')
_ZAMEK_PLIKU_POGODY = threading.Lock()


def okno_pogodowe(domyslne=OKNO_GRZANIA):
    """Godziny, dla których liczymy sumę nasłonecznienia.

    Musi to być **to samo okno, w którym grzeje automat** — inaczej próg
    `prog_kwh` porównuje się z sumą z zupełnie innych godzin. 24.10 kafelek
    pokazywał 11–16, podczas gdy automat pracował na 9–15: po zmianie czasu
    rozjazd urósł do dwóch godzin i próg przestał cokolwiek znaczyć.

    Czytamy wprost z pliku, bez względu na `wlaczone` — sumę chcemy widzieć
    na kafelku także wtedy, gdy automat jest wyłączony."""
    try:
        with open(PLIK_SLONCA, encoding='utf-8') as f:
            okno = json.load(f).get('okno')
        return (float(okno[0]), float(okno[1]))
    except (OSError, ValueError, TypeError, IndexError):
        return domyslne


def _odswiez_pogode(okno=OKNO_GRZANIA):
    """Jedno pobranie do pamięci. Zwraca dane albo None."""
    import pogoda as meteo                                          # noqa: PLC0415
    dane = meteo.pogoda(okno=okno)
    with _ZAMEK_POGODY:
        if dane is None:
            _POGODA['blad'] = ('Brak pogoda.json — skopiuj pogoda.przyklad.json '
                               'i wpisz współrzędne domu.')
        else:
            _POGODA['dane'] = dane
            _POGODA['kiedy'] = time.time()
            _POGODA['blad'] = None
    return dane


def _dopisz_pogode(plik, dane, chwila=None):
    """Prognoza do pliku, obok historii pompy.

    Różnicę między czujnikiem a modelem widać w panelu tylko na żywo. Bez tego
    zapisu nie da się jej policzyć wieczorem ani za tydzień — a to jest jedyny
    sposób, żeby zmierzyć, o ile nasłoneczniona obudowa zawyża w ciągu dnia."""
    chwila = chwila or datetime.now()
    pola = ('temperatura', 'zachmurzenie', 'naslonecznienie',
            'suma_okna', 'suma_doby', 'ocena')
    pusto = lambda n: '' if dane.get(n) is None else dane[n]        # noqa: E731
    with _ZAMEK_PLIKU_POGODY:
        nowy = not os.path.exists(plik) or os.path.getsize(plik) == 0
        with open(plik, 'a', encoding='utf-8') as f:
            if nowy:
                f.write('czas;' + ';'.join(pola) + '\n')
            f.write(f'{chwila:%Y-%m-%d %H:%M:%S};'
                    + ';'.join(str(pusto(n)) for n in pola) + '\n')


def _pogoda_na_panel(wiek_max=3 * ODSTEP_POGODY):
    """To, co panel dostaje w /api/stan — nigdy nie sięga do sieci.

    Strona ma się otworzyć także wtedy, gdy Open-Meteo nie odpowiada, więc
    pobiera osobny wątek, a tu leży tylko ostatni udany odczyt z jego wiekiem."""
    with _ZAMEK_POGODY:
        dane, kiedy, blad = _POGODA['dane'], _POGODA['kiedy'], _POGODA['blad']
    if not dane:
        return {'blad': blad} if blad else None
    wynik = dict(dane)
    wynik['sprzed'] = int(time.time() - kiedy)
    wynik['stare'] = wynik['sprzed'] > wiek_max
    return wynik


def pilnuj_pogody(okno=None, odstep=ODSTEP_POGODY):
    """Wątek odświeżający pogodę. Jak każdy tutaj — przeżywa wszystko.

    Okno czytamy w każdym obiegu, a nie raz na starcie: zmiana `slonce.json`
    ma działać bez restartu panelu."""
    ostatni_blad = [None]
    while True:
        try:
            dane = _odswiez_pogode(okno or okno_pogodowe())
            if dane:
                _dopisz_pogode(PLIK_POGODY, dane)
        except Exception as powod:                                   # noqa: BLE001
            podpis = f'{type(powod).__name__}: {powod}'
            # Bez tego panel po prostu gubił kafelek pogody i nie mówił nic.
            # 1.11 wyglądało to tak, jakby pogody nigdy nie było — a naprawdę
            # od wczorajszego wieczora nie dało się dosięgnąć Open-Meteo.
            # Milczenie jest gorsze od komunikatu o błędzie: nie da się
            # odróżnić awarii od tego, że coś nigdy nie zostało włączone.
            with _ZAMEK_POGODY:
                if _POGODA['dane'] is None:
                    _POGODA['blad'] = f'Nie mam prognozy — {podpis}'
            if podpis != ostatni_blad[0]:
                ostatni_blad[0] = podpis
                print(f'{datetime.now():%H:%M:%S}  pogoda niedostępna — {podpis}',
                      flush=True)
        else:
            ostatni_blad[0] = None
        # Dopóki nie mamy ani jednej udanej prognozy, pytamy co minutę zamiast
        # co kwadrans. Autostart uruchamia panel przy logowaniu, często zanim
        # wstanie WiFi — 1.11 panel wystartował o 09:48:30 bez żadnego adresu,
        # sieć wróciła o 09:53, a pogody nie było jeszcze o jedenastej.
        # Kwadrans odstępu przy zimnym starcie to za rzadko; minuta sprawia,
        # że wyścig z kartą sieciową przestaje być widoczny.
        with _ZAMEK_POGODY:
            zimny_start = _POGODA['dane'] is None
        time.sleep(60 if zimny_start else odstep)


def _najblizsze_zadania(ile=3):
    plik = os.path.join(KATALOG, 'przypomnienia.json')
    if not os.path.exists(plik):
        return []
    try:
        with open(plik, encoding='utf-8') as f:
            zadania = json.load(f).get('zadania', [])
    except (ValueError, OSError):
        return []
    dzis = datetime.now().date()

    # Zadania potrafią się powtarzać (`powtarzaj_miesiecy`, `ile_razy`), a panel
    # patrzył wyłącznie na pole `data`. Spisywanie liczników co miesiąc zniknęło
    # z kafelka 1 października i nie wróciło — pierwszy termin minął, a kolejnych
    # sześciu panel nie widział. Rozwijanie powtórzeń umie już `przypomnienia.py`,
    # które robi z tego plik do kalendarza; bierzemy je stamtąd, żeby kafelek
    # i kalendarz nie mogły się rozjechać po raz drugi.
    try:
        import przypomnienia as kalendarzyk                        # noqa: PLC0415
        wszystkie = [(d, t) for d, t, _ in kalendarzyk.zadania(plik)]
    except Exception:                                              # noqa: BLE001
        wszystkie = []
        for z in zadania:
            try:
                wszystkie.append((datetime.strptime(z['data'], '%Y-%m-%d').date(),
                                  z.get('tytul', '')))
            except (KeyError, ValueError):
                continue

    przyszle = [{'data': d.isoformat(), 'tytul': t, 'za_dni': (d - dzis).days}
                for d, t in sorted(wszystkie) if d >= dzis]
    return przyszle[:ile]


def szukaj(argumenty):
    """Znajduje sterownik w sieci i zapamiętuje jego adres."""
    znaleziony = znajdz_sterownik(argumenty.host, argumenty.siec, mow=True)
    zapamietaj_adres(znaleziony)
    print(f'\nZapamiętane w {PLIK_ADRESU} — panel użyje tego adresu sam.')
    print(f'\nSprawdzenie:\n   python3 pompa-acond.py strona {znaleziony}')


def panel(argumenty):
    """Panel pompy na telefon — serwuje stronę w sieci domowej."""
    opisy = wczytaj_opisy_panelu()
    plik_danych = argumenty.plik or os.path.join(KATALOG, 'dane-pompy.csv')
    adres_falownika = argumenty.falownik
    # Panel jest jedyną rzeczą, która chodzi cały czas, więc to on prowadzi
    # zapis historii — inaczej wykres 24 h byłby pusty aż do końca świata.
    odstep_zapisu = max(0, argumenty.co_historia) * 60

    # Sterowanie ograniczamy do jednej wielkości i szukamy jej po opisie, a nie
    # po zaszytym skrócie — skróty są stałe tylko dla tego programu sterownika.
    zmienna_nastawy = next((k for k, v in opisy.items() if v[0] == 'Nastawa pokojowa'), None)
    zmienna_pokojowej = next((k for k, v in opisy.items()
                              if v[0] == 'Temperatura pokojowa'), None)
    steruje = not argumenty.bez_sterowania and zmienna_nastawy is not None

    # Adres sterownika potrafi się zmienić — trzymamy go w jednym miejscu,
    # żeby po odnalezieniu nowego reszta panelu od razu z niego korzystała.
    adres_pompy = [zapamietany_adres() or argumenty.host]
    ostatnie_szukanie = [0.0]
    nieudane = [0]          # ile odczytów z rzędu nie wyszło

    # Liczniki (motogodziny, energia) rosną wolno i siedzą na innych stronach
    # niż bieżące odczyty. Spisujemy je raz na dobę — dzięki temu przyrost za
    # miesiąc jest gotowy sam, bez przepisywania liczb z ekranu sterownika.
    odstep_licznikow = max(0, argumenty.co_liczniki) * 3600
    # Pierwszy spis robimy zaraz po starcie, a nie po dobie od zera. Zegar
    # `monotonic` liczy od włączenia komputera, więc przy komputerze gaszonym
    # na noc warunek „minęła doba" nie spełniał się nigdy i liczniki nie
    # zapisały się ani razu przez półtora miesiąca.
    ostatnie_liczniki = [time.monotonic() - odstep_licznikow]

    # Sterownik wpuszcza jedną sesję naraz. Do 5.11 rozmawiały z nim trzy
    # rzeczy niezależnie od siebie: KAŻDE żądanie /api/stan (a tych jest tyle,
    # ile otwartych kart i telefonów), wątek zapisu historii i automat
    # słoneczny. Wygrywał ostatni, reszcie sterownik odpowiadał „nie przyjąłem
    # logowania" albo 404 — w dzienniku z 2–5.11 widać to co kilkanaście minut.
    # Panel walczył sam ze sobą o jedyną sesję.
    zamek_sterownika = threading.RLock()

    # Przycisk „Słonecznie dziś". Prognoza zgaduje, Jacek widzi niebo — gdy
    # kliknie, dzisiejszy dzień traktujemy jako słoneczny, niezależnie od
    # liczb z Open-Meteo. 20.11 i 29.11 rano było bezchmurnie, a prognoza nie
    # przekraczała progu i automat zostawał na 20 °C. Działa tylko na dziś.
    slonce_reczne = {'dzien': None, 'zmiana': False}
    obudz_automat = threading.Event()

    # Ostatni udany odczyt — dokładnie ta sama konstrukcja, co przy pogodzie.
    # Strona ma się otwierać także wtedy, gdy sterownik milczy.
    odczyt = {'dane': {}, 'kiedy': 0.0, 'blad': None, 'blad_od': None}
    zamek_odczytu = threading.Lock()

    def czytaj_pompe(limit=8):
        """Odczyt ze sterownika — po kolei, nigdy dwa naraz, i do pamięci.

        Kłódka nie jest ostrożnością na zapas: dwa równoległe logowania do
        tego sterownika kończą się tym, że oba dostają 404."""
        with zamek_sterownika:
            try:
                zmienne = _czytaj_ze_sterownika(limit)
            except OSError as powod:
                with zamek_odczytu:
                    if odczyt['blad'] is None:
                        odczyt['blad_od'] = time.time()
                    odczyt['blad'] = str(powod)
                raise
            zapamietaj_odczyt(zmienne)
            return zmienne

    def zapamietaj_odczyt(zmienne):
        """Pełny odczyt strony sterownika do pamięci — skądkolwiek przyszedł."""
        with zamek_odczytu:
            odczyt.update({'dane': zmienne, 'kiedy': time.time(),
                           'blad': None, 'blad_od': None})

    def odswiez_po_zmianie():
        """Po impulsach pamięć ma znać nową nastawę od razu, a nie za pół minuty.

        Inaczej strona i historia pokazywałyby nastawę sprzed zmiany do
        następnego odczytu. Nieudane odświeżenie nie unieważnia zmiany, która
        już się dokonała — dlatego błąd tu połykamy."""
        try:
            czytaj_pompe()
        except OSError:
            pass

    def _pompa_na_panel():
        """To, co panel dostaje w /api/stan — nigdy nie sięga do sieci.

        Do 5.11 /api/stan czytał sterownik na żywo, przy każdym odświeżeniu
        strony. Gdy sterownik się zaciął, żądanie czekało na trzy próby po
        8 sekund, a czasem jeszcze na przeczesanie 254 adresów — strona
        wisiała w nieskończoność i zostawał sam nagłówek. Panel ma pokazywać,
        co wie, natychmiast, a o kłopotach ze sterownikiem mówić słowami."""
        with zamek_odczytu:
            return (dict(odczyt['dane']), odczyt['kiedy'],
                    odczyt['blad'], odczyt['blad_od'])

    def swiezy_odczyt(max_wiek=90):
        """Odczyt z pamięci, gdy jest świeży; ze sterownika tylko wtedy, gdy nie.

        Historia i automat nie potrzebują odczytu sprzed sekundy — wystarczy im
        ten, który wątek odczytu przyniósł przed chwilą. 8.11 każdy z nich pytał
        sterownik sam: automat bez prognozy co 15 sekund, wątek odczytu co 30,
        historia co 5 minut. Sterownik z jedną sesją nie nadążał, a zapis historii
        trafiał akurat w odmowy — dopisał jeden wiersz po starcie i stanął."""
        with zamek_odczytu:
            if odczyt['dane'] and time.time() - odczyt['kiedy'] <= max_wiek:
                return dict(odczyt['dane'])
        return czytaj_pompe()

    def pilnuj_odczytu(odstep=30):
        """Jedyny wątek, który pyta sterownik „bo trzeba pokazać"."""
        while True:
            udane = True
            try:
                czytaj_pompe()
            except OSError:
                udane = False      # powód leży w pamięci odczytu, panel go pokaże
            except Exception as powod:                                # noqa: BLE001
                udane = False
                print(f'{datetime.now():%H:%M:%S}  odczyt pompy — '
                      f'{type(powod).__name__}: {powod}', flush=True)
            # Po nieudanej próbie pytamy rzadziej. Sterownik, który właśnie
            # odmówił sesji, nie polubi nas od częstszego pukania.
            time.sleep(odstep if udane else odstep * 2)

    def _czytaj_ze_sterownika(limit=8):
        """Czyta pompę; gdy nie odpowiada pod znanym adresem, szuka jej w sieci."""
        proby, zapisany = [adres_pompy[0]], zapamietany_adres()
        if argumenty.host not in proby:
            proby.append(argumenty.host)
        if zapisany and zapisany not in proby:
            proby.append(zapisany)

        ostatni_blad = None
        for url in proby:
            try:
                zmienne = pobierz_strone(url, argumenty.uzytkownik, argumenty.haslo,
                                         limit=limit, ciasteczko=argumenty.ciasteczko)
                adres_pompy[0] = url
                nieudane[0] = 0
                return zmienne
            except OSError as powod:
                ostatni_blad = powod

        # Sterownik lubi się raz na jakiś czas zaciąć na kilka sekund i wrócić
        # pod tym samym adresem. 26.10 panel przeczesał z tego powodu sieć
        # dwanaście razy w ciągu doby — 254 połączenia za każdym razem — żeby
        # za każdym razem znaleźć pompę tam, gdzie była. Jedno przeoczenie to
        # za mało, żeby zakładać przeprowadzkę.
        nieudane[0] += 1
        if argumenty.bez_szukania or nieudane[0] < 2 \
                or time.monotonic() - ostatnie_szukanie[0] < 300:
            raise ostatni_blad or OSError('pompa nie odpowiada')
        ostatnie_szukanie[0] = time.monotonic()
        bylo = adres_pompy[0]
        znaleziony = znajdz_sterownik(bylo, argumenty.siec)
        zmienne = pobierz_strone(znaleziony, argumenty.uzytkownik, argumenty.haslo,
                                 limit=limit, ciasteczko=argumenty.ciasteczko)
        adres_pompy[0] = znaleziony
        nieudane[0] = 0
        if znaleziony != bylo:
            zapamietaj_adres(znaleziony)
            print(f'{datetime.now():%H:%M:%S}  sterownik zmienił adres — '
                  f'teraz {znaleziony}', flush=True)
        else:
            # Pisanie "zmienił adres", gdy nic się nie zmieniło, to gotowa pułapka
            # na przyszłego czytelnika dziennika — łatwo z tego wyciągnąć wniosek,
            # że sieć się sypie, i szukać problemu tam, gdzie go nie ma.
            print(f'{datetime.now():%H:%M:%S}  sterownik odpowiedział dopiero po '
                  f'przeszukaniu sieci — adres bez zmian ({znaleziony})', flush=True)
        return zmienne

    # Zapytania strony w toku. 29.11 ukryty panel pracował w tle (automat,
    # zapis), a przeglądarce przestał odpowiadać — pętla serwera żyła, więc
    # strażnik od zawieszenia pętli milczał. Ten patrzy na same zapytania:
    # gdy któreś trwa ponad pół minuty, wypisuje do dziennika stos każdego
    # wątku. Wtedy widać, na czym dokładnie stoi.
    trwajace = {}
    zamek_trwajacych = threading.Lock()

    def pilnuj_zapytan():
        zgloszone = set()
        while True:
            time.sleep(10)
            try:
                teraz = time.monotonic()
                with zamek_trwajacych:
                    stoja = {k: tuple(v) for k, v in trwajace.items()
                             if teraz - v[0] > WISZACE_ZAPYTANIE_S}
                nowe = {k: v for k, v in stoja.items() if k not in zgloszone}
                if nowe:
                    for od, sciezka, etap in nowe.values():
                        print(f'{datetime.now():%H:%M:%S}  zapytanie {sciezka} wisi od '
                              f'{int(teraz - od)} s na etapie „{etap}" — stosy wątków:',
                              flush=True)
                    # Zwykły Python, nie faulthandler: 29.11 na Windowsie z Pythonem
                    # 3.15 faulthandler z wątku wypisał tylko „<freed thread state>".
                    nazwy = {t.ident: t.name for t in threading.enumerate()}
                    for ident, ramka in sys._current_frames().items():
                        print(f'--- wątek {nazwy.get(ident, ident)}\n'
                              + ''.join(traceback.format_stack(ramka)).rstrip(), flush=True)
                zgloszone = set(stoja)
            except Exception:                                         # noqa: BLE001
                pass

    threading.Thread(target=pilnuj_zapytan, daemon=True).start()

    def etap(nazwa):
        """Znacznik dla strażnika: na którym kroku jest bieżące zapytanie."""
        with zamek_trwajacych:
            wpis = trwajace.get(threading.get_ident())
            if wpis:
                wpis[2] = nazwa

    def stan_przycisku_slonca():
        """Czy przycisk jest wciśnięty i czy dziś jeszcze ma sens."""
        ustawienia = wczytaj_slonce()
        teraz = datetime.now()
        if not ustawienia or not steruje:
            return {'mozna': False, 'wlaczone': False}
        koniec = ustawienia['okno'][1]
        return {'mozna': teraz.hour + teraz.minute / 60.0 < koniec,
                'wlaczone': slonce_reczne['dzien'] == teraz.date(),
                'pauza': bool(_SLONCE.get('pauza_do')),
                'do': _godzina(koniec)}

    class Obsluga(BaseHTTPRequestHandler):
        # Połączenie, które nic nie przysyła albo nie odbiera (karta uśpiona
        # w telefonie, przeglądarka zamknięta w pół zapytania), nie może trzymać
        # wątku w nieskończoność.
        timeout = 60

        def log_message(self, *_):
            pass

        def _odpowiedz(self, kod, dane, typ='application/json; charset=utf-8'):
            tresc = dane if isinstance(dane, bytes) else json.dumps(dane, ensure_ascii=False).encode()
            self.send_response(kod)
            self.send_header('Content-Type', typ)
            self.send_header('Content-Length', str(len(tresc)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(tresc)

        def do_GET(self):
            # Cokolwiek się w środku wysypie, przeglądarka ma dostać JSON-a
            # z powodem, a nie pięćsetkę. 2.11 pusta strona panelu wyglądała
            # jak „umarło", a naprawdę był to nieobsłużony wyjątek przy
            # odczycie sterownika — strona nie miała czego narysować i nie
            # miała czym o tym powiedzieć.
            klucz = threading.get_ident()
            with zamek_trwajacych:
                trwajace[klucz] = [time.monotonic(), self.path, 'początek']
            try:
                return self._do_GET()
            except Exception as powod:                               # noqa: BLE001
                podpis = f'{type(powod).__name__}: {powod}'
                print(f'{datetime.now():%H:%M:%S}  panel: {podpis}', flush=True)
                try:
                    return self._odpowiedz(200, {'blad': f'Panel się potknął — {podpis}',
                                                 'pompa': {}, 'zrodlo': ''})
                except OSError:
                    return None
            finally:
                with zamek_trwajacych:
                    trwajace.pop(klucz, None)

        def _do_GET(self):
            if self.path in ('/', '/panel-pompy.html'):
                with open(os.path.join(KATALOG, 'panel-pompy.html'), 'rb') as f:
                    return self._odpowiedz(200, f.read(), 'text/html; charset=utf-8')
            if self.path == '/favicon.ico':
                return self._odpowiedz(204, b'', 'image/x-icon')
            if self.path != '/api/stan':
                return self._odpowiedz(404, {'blad': 'Nie ma takiej ścieżki.'})

            odpowiedz = {'zrodlo': f'pompa {adres_pompy[0]}', 'pompa': {}}
            etap('odczyt pompy z pamięci')
            zmienne, kiedy, blad_odczytu, blad_od = _pompa_na_panel()
            for zmienna, wartosc in zmienne.items():
                if zmienna in opisy and liczba(wartosc) is not None:
                    odpowiedz['pompa'][opisy[zmienna][0]] = liczba(wartosc)
            if not opisy:
                odpowiedz['blad'] = ('Brak opisy-panelu.json — panel nie wie, która zmienna '
                                     'jest którą. Skopiuj opisy-panelu.przyklad.json.')
            elif blad_odczytu:
                odpowiedz['blad'] = f'Pompa nie odpowiada: {blad_odczytu}'
                odpowiedz['blad_sprzed'] = int(time.time() - blad_od) if blad_od else None
            # Wiek liczb na stronie. Bez tego panel pokazujący sprzed godziny
            # wygląda identycznie jak panel pokazujący sprzed minuty.
            odpowiedz['odczyt_sprzed'] = int(time.time() - kiedy) if kiedy else None

            if adres_falownika:
                try:
                    from falownik import odczytaj as odczytaj_falownik   # noqa: PLC0415
                    wynik = odczytaj_falownik(adres_falownika,
                                             argumenty.port_falownika,
                                             argumenty.jednostka)
                    odpowiedz['falownik'] = {n: w for n, (w, _) in wynik.items() if w is not None}
                    odpowiedz['zrodlo'] += f' · falownik {adres_falownika}'
                except Exception as powod:                               # noqa: BLE001
                    odpowiedz['falownik'] = None
                    odpowiedz.setdefault('blad', f'Falownik nie odpowiada: {powod}')

            etap('historia')
            odpowiedz['historia'] = _z_pamieci(_historia_z_pliku, plik_danych)
            etap('zużycie')
            odpowiedz['zuzycie'] = _z_pamieci(_zuzycie_z_licznika, plik_danych)
            etap('zadania')
            odpowiedz['zadania'] = _najblizsze_zadania()
            etap('kominek')
            odpowiedz['kominek'] = _stan_kominka(PLIK_KOMINKA)
            etap('pogoda')
            odpowiedz['pogoda'] = _pogoda_na_panel()
            etap('automat')
            odpowiedz['slonce'] = _slonce_na_panel()
            # Ile minęło od ostatniego dopisku do historii. Panel sam powie,
            # gdy przestanie rosnąć — inaczej wygląda zdrowo, bo dane na żywo
            # czyta inną drogą niż ta, która zapisuje.
            try:
                odpowiedz['zapis_sprzed'] = int(time.time() - os.path.getmtime(plik_danych))
            except OSError:
                odpowiedz['zapis_sprzed'] = None
            odpowiedz['steruje'] = steruje
            etap('przycisk')
            odpowiedz['slonce_reczne'] = stan_przycisku_slonca()
            odpowiedz['zakres'] = [NASTAWA_MIN, NASTAWA_MAX]
            etap('wysyłanie odpowiedzi')
            self._odpowiedz(200, odpowiedz)

        def do_POST(self):
            try:
                return self._do_POST()
            except Exception as powod:                               # noqa: BLE001
                podpis = f'{type(powod).__name__}: {powod}'
                print(f'{datetime.now():%H:%M:%S}  panel: {podpis}', flush=True)
                try:
                    return self._odpowiedz(500, {'blad': f'Panel się potknął — {podpis}'})
                except OSError:
                    return None

        def _do_POST(self):
            """Sterowanie: przyjmujemy nazwę akcji, nigdy nazwę zmiennej.

            Panel jest widoczny w całej sieci domowej, więc gdyby przyjmował
            dowolną zmienną, każdy mógłby przestawić parametry instalacji."""
            if self.path not in ('/api/ustaw', '/api/kominek', '/api/slonce'):
                return self._odpowiedz(404, {'blad': 'Nie ma takiej ścieżki.'})
            try:
                ile = int(self.headers.get('Content-Length') or 0)
                zlecenie = json.loads(self.rfile.read(ile) or b'{}')
            except (ValueError, OSError):
                return self._odpowiedz(400, {'blad': 'Nie rozumiem polecenia.'})

            akcja = zlecenie.get('akcja')

            # Dziennik kominka tylko dopisuje do pliku u nas — nie dotyka
            # sterownika, więc działa także przy --bez-sterowania.
            if self.path == '/api/kominek':
                try:
                    return self._odpowiedz(200, _zapisz_palenie(PLIK_KOMINKA, akcja))
                except (OSError, ValueError) as powod:
                    return self._odpowiedz(400, {'blad': f'Nie zapisałem: {powod}'})

            if not steruje:
                return self._odpowiedz(403, {'blad': 'Sterowanie wyłączone.'})

            if self.path == '/api/slonce':
                stan = stan_przycisku_slonca()
                if akcja == 'slonecznie':
                    if not stan['mozna']:
                        return self._odpowiedz(409, {'blad': 'Automat wyłączony albo okno '
                                                             'słoneczne na dziś już minęło.'})
                    slonce_reczne['dzien'] = datetime.now().date()
                elif akcja == 'odwolaj':
                    slonce_reczne['dzien'] = None
                else:
                    return self._odpowiedz(400, {'blad': f'Nieznana akcja: {akcja}'})
                slonce_reczne['zmiana'] = True
                obudz_automat.set()
                print(f'{datetime.now():%H:%M:%S}  przycisk: '
                      f'{"słonecznie dziś" if akcja == "slonecznie" else "odwołane"}', flush=True)
                return self._odpowiedz(200, stan_przycisku_slonca())
            try:
                if akcja in ('nastawa-w-gore', 'nastawa-w-dol'):
                    with zamek_sterownika:
                        zmienne = impuls(adres_pompy[0], akcja, argumenty.uzytkownik,
                                         argumenty.haslo, ciasteczko=argumenty.ciasteczko)
                    # Sterownik po impulsie oddaje całą stronę — to pełny odczyt.
                    zapamietaj_odczyt(zmienne)
                    return self._odpowiedz(200, {'nastawa': liczba(zmienne.get(zmienna_nastawy))})
                if akcja == 'nastawa-cel':
                    # Dojście do celu to seria impulsów po 0,1 °C. Gdyby w jej
                    # środku ktoś inny zalogował się do sterownika, zostałaby
                    # przerwana w połowie drogi, pod przypadkową wartością.
                    with zamek_sterownika:
                        wynik = ustaw_nastawe(adres_pompy[0], zlecenie.get('wartosc'),
                                              zmienna_nastawy, argumenty.uzytkownik,
                                              argumenty.haslo, ciasteczko=argumenty.ciasteczko)
                        odswiez_po_zmianie()
                    return self._odpowiedz(200, wynik)
            except (OSError, TypeError, ValueError) as powod:
                return self._odpowiedz(502, {'blad': f'Sterownik nie przyjął: {powod}'})
            return self._odpowiedz(400, {'blad': f'Nieznana akcja: {akcja}'})

    def zbieraj():
        """Dopisuje odczyt co ustalony czas, niezależnie od tego, czy ktoś patrzy.

        Historia liczona przy okazji odwiedzin strony byłaby dziurawa dokładnie
        wtedy, gdy najbardziej potrzebna: w nocy, w pracy, przez cały tydzień
        bez zaglądania. Dlatego zbieramy własnym zegarem."""
        milczy_od = None
        ostatni_blad = [None]
        while True:
            try:
                zmienne = swiezy_odczyt()
                if opisy:
                    _dopisz_odczyt(plik_danych, zmienne, opisy)
                if odstep_licznikow and \
                        time.monotonic() - ostatnie_liczniki[0] >= odstep_licznikow:
                    ostatnie_liczniki[0] = time.monotonic()
                    baza = re.sub(r'/PAGE\d+\.XML$', '', adres_pompy[0].rstrip('/'), flags=re.I)
                    with zamek_sterownika:
                        spis = czytaj_liczniki(baza, (115, 121), argumenty.uzytkownik,
                                               argumenty.haslo, argumenty.ciasteczko)
                    if spis:
                        dopisz_liczniki(PLIK_LICZNIKOW, spis)
                        print(f'{datetime.now():%H:%M:%S}  spisałem liczniki '
                              f'({len(spis)} liczb) do {PLIK_LICZNIKOW}', flush=True)
                if milczy_od:
                    print(f'{datetime.now():%H:%M:%S}  pompa znów odpowiada '
                          f'(cisza od {milczy_od:%H:%M})', flush=True)
                    milczy_od = None
            except OSError as powod:
                # Poza domem pompa jest nieosiągalna i to nie jest awaria, tylko
                # stan. Mówimy o nim raz, na wejściu i na wyjściu — inaczej dzień
                # w pracy to trzysta identycznych linijek w logu.
                if milczy_od is None:
                    milczy_od = datetime.now()
                    print(f'{milczy_od:%H:%M:%S}  brak odczytu ({powod}) '
                          f'— milczę, aż wróci', flush=True)
            except Exception as powod:                                   # noqa: BLE001
                # Wątek zbierający musi przeżyć wszystko. Gdy padał po cichu na
                # nieoczekiwanym wyjątku, panel dalej pokazywał dane na żywo,
                # a historia przestawała rosnąć — i nikt tego nie zauważał
                # tygodniami. Lepiej hałaśliwy log niż cicha dziura w danych.
                podpis = f'{type(powod).__name__}: {powod}'
                if podpis != ostatni_blad[0]:
                    ostatni_blad[0] = podpis
                    print(f'{datetime.now():%H:%M:%S}  błąd zbierania — {podpis}',
                          flush=True)
                    traceback.print_exc()
            time.sleep(odstep_zapisu)

    def pilnuj_slonca(odstep=300):
        """Trzyma nastawę pokojową tam, gdzie każe prognoza.

        Ustępuje człowiekowi: gdy odczyt nastawy nie zgadza się ani z celem,
        ani z tym, co sami ostatnio ustawiliśmy, znaczy że ktoś ruszył ją
        ręcznie — i wtedy milczymy do końca bieżącego okna."""
        ostatnio_ustawione = [None]
        pauza_do = [None]
        pamiec_dnia = {}
        ostatni_blad = [None]
        czekam_na_prognoze = [False]
        czekam_na_odczyt = [False]
        ostatnie_ustawienia = [None]
        trzymam_obudzony = [False]
        while True:
            try:
                ustawienia = wczytaj_slonce()
                ostatnie_ustawienia[0] = ustawienia
                prognoza = _pogoda_na_panel()
                if slonce_reczne['zmiana']:
                    # Kliknięcie (albo odwołanie) unieważnia werdykt dnia —
                    # bez tego automat trzymałby się „pochmurno" z 9:00.
                    slonce_reczne['zmiana'] = False
                    pamiec_dnia.pop('dzien', None)
                    # Kliknięcie znaczy „automat, przejmij sterowanie": zdejmujemy
                    # pauzę po ręcznej zmianie i to, co stoi teraz w sterowniku,
                    # traktujemy jak własne. 29.11 ktoś przestawił 21,6 na 19,9
                    # i automat czekał do 15:00 — przycisk nic na to nie mógł.
                    pauza_do[0] = None
                    with _ZAMEK_SLONCA:
                        _SLONCE['pauza_do'] = None
                    if zmienna_nastawy:
                        ostatnio_ustawione[0] = liczba(
                            _pompa_na_panel()[0].get(zmienna_nastawy))
                reczne = slonce_reczne['dzien'] == datetime.now().date()
                if reczne and ustawienia:
                    prognoza = dict(prognoza or {})
                    prognoza['wymuszone'] = True
                    if prognoza.get('suma_okna') is None:
                        prognoza['suma_okna'] = 0.0
                # Wątek pogody startuje równolegle z tym i potrzebuje sekundy
                # na pierwsze pobranie. Bez tego pierwszy obieg trafiał w pustkę,
                # zasypiał na pięć minut i przez ten czas panel nie pokazywał
                # automatu wcale — wyglądało to jak brak slonce.json.
                czekam_na_prognoze[0] = not prognoza or prognoza.get('suma_okna') is None
                # Pompę znamy przed decyzją, bo nastawa może się odnosić do
                # tego, ile w domu jest teraz. Bierzemy ją Z PAMIĘCI, nie ze
                # sterownika: do 8.11 automat logował się sam w każdym obiegu,
                # a bez prognozy obieg trwa 15 sekund — cztery logowania na
                # minutę tylko po to, żeby napisać „nic nie zmieniam". Na żywo
                # czytamy dopiero wtedy, gdy naprawdę mamy coś zmienić.
                # Gdy w pamięci nic nie ma, liczymy bez tego — wtedy obowiązuje
                # sama nastawa z pliku.
                zmienne = _pompa_na_panel()[0] if steruje else {}
                # Po restarcie panelu automat nie pamięta, że to on podbił nastawę.
                # 29.11 panel wstał w środku słonecznego okna przy 21,7 °C; gdyby
                # wtedy zabrakło prognozy, „brak prognozy — nic nie zmieniam"
                # zostawiłoby podbicie na całą noc. Nastawę powyżej bazowej
                # zastaną przy starcie traktujemy więc jak własną.
                if ostatnio_ustawione[0] is None and ustawienia and zmienne:
                    zastana = liczba(zmienne.get(zmienna_nastawy))
                    if zastana is not None and \
                            zastana > ustawienia['nastawa_baza'] + TOLERANCJA_NASTAWY:
                        ostatnio_ustawione[0] = zastana
                # Tuż po starcie pamięć jest pusta, bo wątek odczytu jeszcze nie
                # wrócił ze sterownika. Bez tego automat przespałby pierwszy obieg
                # i ruszył dopiero po pięciu minutach — po każdym restarcie.
                czekam_na_odczyt[0] = steruje and not zmienne
                pokojowa = liczba(zmienne.get(zmienna_pokojowej)) if zmienne else None
                cel, powod = cel_nastawy(ustawienia, prognoza, pamiec=pamiec_dnia,
                                         pokojowa=pokojowa)
                # Bez prognozy automat „nic nie zmienia" — ale jeśli to on sam
                # wcześniej podbił nastawę, „nic" znaczyłoby podbicie na zawsze.
                # Złapał to test przycisku 29.11: odwołanie przy martwej pogodzie
                # zostawiało 21,5 °C. To samo stałoby się, gdyby Open-Meteo
                # padło w środku słonecznego okna.
                if cel is None and ustawienia and ostatnio_ustawione[0] is not None \
                        and ostatnio_ustawione[0] > ustawienia['nastawa_baza'] + TOLERANCJA_NASTAWY:
                    cel, powod = ustawienia['nastawa_baza'], 'brak prognozy — wracam do bazowej'
                if reczne and powod:
                    powod = re.sub(r'^słońce [^—]*?(?= —)', 'słońce potwierdzone przyciskiem',
                                   powod)
                teraz = datetime.now()
                if pauza_do[0] and teraz >= pauza_do[0]:
                    pauza_do[0] = None
                if cel is None or not steruje:
                    with _ZAMEK_SLONCA:
                        _SLONCE.update({'cel': None, 'powod': powod, 'blad': None})
                elif pauza_do[0]:
                    with _ZAMEK_SLONCA:
                        _SLONCE.update({'cel': cel, 'blad': None,
                                        'powod': 'ustąpiłem — nastawę zmieniono ręcznie',
                                        'pauza_do': pauza_do[0].strftime('%H:%M')})
                else:
                    def czy_recznie(nastawa):
                        return (nastawa is not None
                                and ostatnio_ustawione[0] is not None
                                and abs(nastawa - ostatnio_ustawione[0]) > PROG_RECZNEJ
                                and abs(nastawa - cel) > PROG_RECZNEJ)

                    def trzeba_ruszyc(nastawa):
                        return (nastawa is not None and not czy_recznie(nastawa)
                                and abs(nastawa - cel) > TOLERANCJA_NASTAWY)

                    teraz_nastawa = liczba(zmienne.get(zmienna_nastawy))
                    wynik = None
                    if czy_recznie(teraz_nastawa) or trzeba_ruszyc(teraz_nastawa):
                        # Z pamięci wynika, że trzeba coś zrobić: ruszyć nastawę
                        # albo ustąpić człowiekowi. Obie decyzje potwierdzamy na
                        # żywo. Pamięć mogłaby nie znać ręcznej zmiany sprzed
                        # kilkunastu sekund — i odwrotnie: gdy wątek odczytu przez
                        # parę minut nie dostaje odpowiedzi, w pamięci zostaje
                        # nastawa sprzed NASZEJ ostatniej zmiany, i automat wziąłby
                        # własny ruch za ręczny. Odczyt i impulsy pod jedną kłódką:
                        # nic nie wciśnie się między sprawdzenie a zmianę.
                        with zamek_sterownika:
                            teraz_nastawa = liczba(czytaj_pompe().get(zmienna_nastawy))
                            if trzeba_ruszyc(teraz_nastawa):
                                wynik = ustaw_nastawe(adres_pompy[0], cel, zmienna_nastawy,
                                                      argumenty.uzytkownik, argumenty.haslo,
                                                      ciasteczko=argumenty.ciasteczko)
                                odswiez_po_zmianie()
                    recznie = czy_recznie(teraz_nastawa)
                    if recznie:
                        od, do = ustawienia['okno']
                        minuty = int(round(do * 60))
                        koniec = teraz.replace(hour=minuty // 60, minute=minuty % 60,
                                               second=0, microsecond=0)
                        if koniec <= teraz:
                            koniec += timedelta(days=1)
                        pauza_do[0] = koniec
                        print(f'{teraz:%H:%M:%S}  nastawa zmieniona ręcznie na {teraz_nastawa} '
                              f'— automat słoneczny ustępuje do {koniec:%H:%M}', flush=True)
                        with _ZAMEK_SLONCA:
                            _SLONCE.update({'cel': cel, 'blad': None,
                                            'powod': 'ustąpiłem — nastawę zmieniono ręcznie',
                                            'pauza_do': koniec.strftime('%H:%M')})
                    elif wynik is not None:
                        ostatnio_ustawione[0] = wynik.get('nastawa')
                        _dopisz_slonce(PLIK_DZIENNIKA_SLONCA, teraz, cel, teraz_nastawa,
                                       wynik.get('nastawa'), powod, wynik.get('osiagnieto'))
                        print(f'{teraz:%H:%M:%S}  automat słoneczny: {teraz_nastawa} → '
                              f'{wynik.get("nastawa")} °C ({powod})', flush=True)
                        with _ZAMEK_SLONCA:
                            _SLONCE.update({'cel': cel, 'powod': powod, 'blad': None,
                                            'kiedy': time.time(), 'pauza_do': None})
                    else:
                        with _ZAMEK_SLONCA:
                            _SLONCE.update({'cel': cel, 'powod': powod,
                                            'blad': None, 'pauza_do': None})
                ostatni_blad[0] = None
            except Exception as powod_bledu:                          # noqa: BLE001
                podpis = f'{type(powod_bledu).__name__}: {powod_bledu}'
                with _ZAMEK_SLONCA:
                    if not _SLONCE['blad']:
                        _SLONCE['blad_od'] = time.time()
                    _SLONCE['blad'] = podpis
                if podpis != ostatni_blad[0]:
                    ostatni_blad[0] = podpis
                    print(f'{datetime.now():%H:%M:%S}  automat słoneczny — {podpis}',
                          flush=True)
            # Komputer, który zaśnie w trakcie słonecznego podbicia, nie obniży
            # nastawy o 15:00 — pompa grzałaby do 22 °C, dopóki ktoś go nie
            # obudzi. Dlatego dopóki nastawa stoi POWYŻEJ bazowej, prosimy
            # Windowsa, żeby nie usypiał komputera; gdy wróci do bazowej albo
            # zejdzie niżej (noc), prośbę cofamy. Obniżka na noc trzymania nie
            # potrzebuje: uśpiony komputer zostawi wtedy dom na 19,5 zamiast 20.
            try:
                ust = ostatnie_ustawienia[0]
                nastawa_teraz = liczba(_pompa_na_panel()[0].get(zmienna_nastawy)) \
                    if zmienna_nastawy else None
                trzymaj = bool(steruje and ust and nastawa_teraz is not None
                               and nastawa_teraz > ust['nastawa_baza'] + TOLERANCJA_NASTAWY)
                if trzymaj != trzymam_obudzony[0]:
                    trzymam_obudzony[0] = trzymaj
                    nie_usypiaj(trzymaj)
                    if trzymaj:
                        print(f'{datetime.now():%H:%M:%S}  nastawa {nastawa_teraz} °C powyżej '
                              f'bazowej — komputer nie zaśnie, dopóki jej nie obniżę', flush=True)
                    else:
                        print(f'{datetime.now():%H:%M:%S}  nastawa nie jest już podbita '
                              f'— komputer może zasypiać', flush=True)
            except Exception:                                         # noqa: BLE001
                pass
            # Sen w krokach po 5 s: kliknięcie przycisku budzi automat od razu,
            # zamiast kazać czekać do pięciu minut na następny obieg.
            spij = 15 if czekam_na_prognoze[0] or czekam_na_odczyt[0] else odstep
            for _ in range(max(1, int(spij // 5))):
                if obudz_automat.is_set():
                    break
                time.sleep(5)
            obudz_automat.clear()

    # Port zajmujemy PRZED uruchomieniem wątków. Kolejność jest tu całą
    # treścią: drugi panel uruchomiony przez pomyłkę odbija się od zajętego
    # portu i ginie, nie zdążywszy niczego zapisać ani ruszyć nastawy.
    # Odwrotnie — a tak było do 2.11 — zdublowany panel zdąża dopisać wiersz
    # do dane-pompy.csv i wysłać impulsy do sterownika, zanim się zorientuje,
    # że jest zbędny. Dwa panele naraz zdarzyły się już 26.10.
    nasluch = '127.0.0.1' if argumenty.tylko_lokalnie else '0.0.0.0'
    try:
        serwer = SerwerPanelu((nasluch, argumenty.port_panelu), Obsluga)
    except OSError as powod:
        raise SystemExit(f'Port {argumenty.port_panelu} jest zajęty ({powod}).\n'
                         'Najpewniej panel już działa — otwórz '
                         f'http://localhost:{argumenty.port_panelu}\n'
                         'Jeśli to stary, zawieszony proces, zatrzymaj go w Menedżerze '
                         'zadań (python albo pythonw) i uruchom panel jeszcze raz.')

    if odstep_zapisu:
        threading.Thread(target=zbieraj, daemon=True).start()
    threading.Thread(target=pilnuj_odczytu, daemon=True).start()

    def puls(odstep=3600):
        """Raz na godzinę jedna linijka do dziennika: czy wszystko żyje.

        8.11 panel dwa razy przestał odpowiadać, a w panel.log nie było nic —
        nie dało się powiedzieć nawet, KIEDY stanął. Ostatni puls to mówi.
        Liczba wątków mówi, czy coś się piętrzy: każde zawieszone żądanie
        strony to jeden wątek więcej."""
        while True:
            time.sleep(odstep)
            try:
                with zamek_odczytu:
                    kiedy = odczyt['kiedy']
                wiek_odczytu = f'{int(time.time() - kiedy)} s' if kiedy else 'brak'
                try:
                    wiek_zapisu = f'{int(time.time() - os.path.getmtime(plik_danych))} s'
                except OSError:
                    wiek_zapisu = 'brak'
                print(f'{datetime.now():%H:%M:%S}  puls: wątków {threading.active_count()}, '
                      f'odczyt sprzed {wiek_odczytu}, historia sprzed {wiek_zapisu}',
                      flush=True)
            except Exception:                                         # noqa: BLE001
                pass

    threading.Thread(target=puls, daemon=True).start()
    threading.Thread(target=pilnuj_pogody, daemon=True).start()
    if steruje:
        threading.Thread(target=pilnuj_slonca, daemon=True).start()

    print(f'Panel pompy: http://localhost:{argumenty.port_panelu}')
    if not argumenty.tylko_lokalnie:
        moj_adres = _adres_lokalny() or 'ten-komputer'
        print(f'Z telefonu w tej samej sieci: http://{moj_adres}:{argumenty.port_panelu}')
        if steruje:
            print('(panel jest widoczny w sieci domowej i pozwala zmieniać nastawę '
                  'pokojową o 0,1 °C — --bez-sterowania to wyłącza)')
        else:
            print('(panel jest widoczny w sieci domowej — tylko do odczytu, niczego nie ustawia)')
    print('Zatrzymanie: Ctrl+C')

    # Strażnik zawieszenia. 8.11 panel przestał odpowiadać nawet na samą
    # stronę, a nie było jak zajrzeć do środka. faulthandler ma własny wątek
    # w C — działa, nawet gdy Python i serwer WWW stoją. Pętla serwera co pół
    # sekundy woła service_actions(); tam przesuwamy strażnikowi termin.
    # Jeśli pętla przez dwie minuty nie zgłosi się ani razu, strażnik wypisze
    # do dziennika, gdzie w tej chwili stoi KAŻDY wątek. Brak takiego zrzutu
    # przy zawieszonym panelu też coś mówi: wtedy stoi cały proces, nie kod.
    przesuniety = [0.0]

    def przesun_straznika():
        teraz = time.monotonic()
        if teraz - przesuniety[0] >= 30 and sys.stderr is not None:
            przesuniety[0] = teraz
            faulthandler.dump_traceback_later(120, repeat=False, file=sys.stderr)

    serwer.service_actions = przesun_straznika
    try:
        serwer.serve_forever()
    except KeyboardInterrupt:
        print('\nZamykam panel.')
    finally:
        faulthandler.cancel_dump_traceback_later()


PLIK_LICZNIKOW = os.path.join(KATALOG, 'liczniki.csv')


def czytaj_liczniki(baza, numery, uzytkownik=None, haslo=None, ciasteczko=None,
                    limit=8, mow=False):
    """Zbiera wszystkie liczby z podanych stron sterownika.

    Klucz to „numer strony : nazwa zmiennej", bo ta sama nazwa potrafi wystąpić
    na dwóch stronach i znaczyć co innego."""
    zmienne = {}
    for numer in numery:
        try:
            ze_strony = pobierz_strone(f'{baza}/PAGE{numer}.XML', uzytkownik, haslo,
                                       limit=limit, ciasteczko=ciasteczko)
        except OSError as powod:
            if mow:
                print(f'   PAGE{numer}: {powod}')
            continue
        for nazwa, wartosc in ze_strony.items():
            if liczba(wartosc) is not None:
                zmienne[f'{numer}:{nazwa}'] = wartosc
    return zmienne


def _kolumny_licznikow(plik, zmienne):
    """Kolumny pliku liczników — z nagłówka, gdy plik już istnieje."""
    if os.path.exists(plik):
        with open(plik, encoding='utf-8') as f:
            return f.readline().rstrip('\n').split(';')[1:], False
    return sorted(zmienne), True


def dopisz_liczniki(plik, zmienne, chwila=None):
    """Dokłada do pliku jeden komplet odczytów liczników."""
    kolumny, nowy = _kolumny_licznikow(plik, zmienne)
    with open(plik, 'a', encoding='utf-8') as f:
        if nowy:
            f.write(';'.join(['czas'] + kolumny) + '\n')
        f.write(';'.join([(chwila or datetime.now()).strftime('%Y-%m-%d %H:%M:%S')]
                         + [str(zmienne.get(k, '')).strip() for k in kolumny]) + '\n')
    return kolumny


def liczniki(argumenty):
    """Spisuje liczniki pompy i pokazuje, o ile urosły od ostatniego razu.

    Liczniki (energia elektryczna, motogodziny sprężarki, wentylatora, grzałek)
    same z siebie nic nie mówią — liczy się przyrost. Zwłaszcza przyrost
    motogodzin grzałek: to najdroższe ciepło w instalacji."""
    baza = re.sub(r'/PAGE\d+\.XML$', '', argumenty.host.rstrip('/'), flags=re.I)
    numery = [int(x) for x in (argumenty.strony or '115,121').split(',')]
    opisy = wczytaj_opisy_panelu()

    zmienne = czytaj_liczniki(baza, numery, argumenty.uzytkownik, argumenty.haslo,
                              argumenty.ciasteczko, mow=True)
    if not zmienne:
        raise SystemExit('Nie odczytałem żadnej liczby. Sprawdź adres i zalogowanie.')

    plik = argumenty.plik or PLIK_LICZNIKOW
    poprzedni = None
    kolumny, nowy = _kolumny_licznikow(plik, zmienne)
    if not nowy:
        with open(plik, encoding='utf-8') as f:
            f.readline()
            wiersze = [w.rstrip('\n').split(';') for w in f if w.strip()]
        if wiersze:
            poprzedni = (wiersze[-1][0], dict(zip(kolumny, wiersze[-1][1:])))
    else:
        print(f'Zakładam {plik} — pierwszy odczyt, nie ma jeszcze z czym porównywać.\n')

    teraz = datetime.now()
    if not argumenty.tylko_podsumuj:
        kolumny = dopisz_liczniki(plik, zmienne, teraz)

    nazwa_ludzka = lambda klucz: opisy.get(klucz.split(':', 1)[1], [klucz])[0]

    print(f'Odczyt z {teraz:%d.%m.%Y %H:%M}  —  liczb: {len(zmienne)}')
    if not poprzedni:
        print('\nUruchom to samo za miesiąc, a pokażę, co i o ile urosło.')
        print('Najciekawsze będą motogodziny grzałek — jeśli podskoczą, to tam idą pieniądze.')
        return

    czas_poprzedni, wartosci_poprzednie = poprzedni
    try:
        odstep = (teraz - datetime.strptime(czas_poprzedni[:19], '%Y-%m-%d %H:%M:%S')).days
    except ValueError:
        odstep = 0

    print(f'Poprzedni odczyt: {czas_poprzedni[:16]}'
          + (f'  ({odstep} dni temu)' if odstep else ''))

    zmiany = []
    for klucz in kolumny:
        teraz_wartosc = liczba(zmienne.get(klucz))
        wtedy = liczba(wartosci_poprzednie.get(klucz))
        if teraz_wartosc is None or wtedy is None:
            continue
        roznica = teraz_wartosc - wtedy
        if abs(roznica) > 0.001:
            zmiany.append((klucz, wtedy, teraz_wartosc, roznica))

    # licznik to taki, który rośnie i nigdy nie maleje — reszta to bieżące odczyty
    rosnace = [z for z in zmiany if z[3] > 0 and z[1] > 0]
    if not rosnace:
        print('\nŻaden licznik nie drgnął.')
        return

    print(f'\nPRZYROSTY')
    print(f'   {"co":<34}{"było":>10}{"jest":>10}{"przyrost":>12}')
    for klucz, wtedy, teraz_wartosc, roznica in sorted(rosnace, key=lambda z: -z[3]):
        print(f'   {nazwa_ludzka(klucz)[:33]:<34}{wtedy:>10.0f}{teraz_wartosc:>10.0f}{roznica:>+12.0f}')

    if 25 <= odstep <= 35:
        print(f'\n   Przez {odstep} dni — czyli mniej więcej tyle na miesiąc.')
    elif odstep:
        print(f'\n   Przez {odstep} dni. W przeliczeniu na miesiąc: '
              + ', '.join(f'{nazwa_ludzka(k)[:22]} {r * 30 / odstep:+.0f}'
                          for k, _, _, r in sorted(rosnace, key=lambda z: -z[3])[:3]) + '.')
    print('\n   Na co patrzeć: motogodziny biwalencji (grzałek elektrycznych). Grzałka')
    print('   robi kilowatogodzinę ciepła z kilowatogodziny prądu, a pompa z jednej')
    print('   trzeciej — jeśli rosną, to najdroższa pozycja na rachunku.')


def dopasuj_strone(argumenty, panel):
    zmienne = pobierz_strone(argumenty.host, argumenty.uzytkownik, argumenty.haslo,
                             ciasteczko=argumenty.ciasteczko)
    liczbowe = {n: liczba(w) for n, w in zmienne.items() if liczba(w) is not None}
    print(f'Pobrałem {len(zmienne)} zmiennych, w tym {len(liczbowe)} liczbowych.\n')

    surowe = {n: w for n, w in zmienne.items() if liczba(w) is not None}
    rozpoznane, niepewne, przepadle = {}, [], []
    for nazwa, wartosc in panel.items():
        # Wartość podana jako tekst („0.00") musi zgodzić się co do znaku — a że
        # sterownik wyświetla każdą wielkość w swoim formacie, samo to potrafi
        # rozstrzygnąć, która zmienna jest którą.
        if isinstance(wartosc, str):
            kandydaci = [n for n, w in surowe.items() if w.strip() == wartosc.strip()]
            if not kandydaci:
                kandydaci = [n for n, w in liczbowe.items() if w == liczba(wartosc)]
        else:
            kandydaci = [n for n, w in liczbowe.items() if w == float(wartosc)]
        if not kandydaci:
            przepadle.append((nazwa, wartosc))
        elif len(kandydaci) == 1:
            rozpoznane[kandydaci[0]] = nazwa
            print(f'   {nazwa:<32} → {kandydaci[0]}')
        else:
            niepewne.append((nazwa, wartosc, kandydaci))

    for nazwa, wartosc, kandydaci in niepewne:
        print(f'   {nazwa:<32} → {len(kandydaci)} pasujących: {", ".join(kandydaci)}')
    for nazwa, wartosc in przepadle:
        print(f'   {nazwa:<32} → nie znalazłem wartości {wartosc}')

    if niepewne:
        print('\nKilka zmiennych ma tę samą wartość. Rozstrzygniesz je obserwacją:')
        print(f'   python3 pompa-acond.py obserwuj {argumenty.host}')
        print('Temperatury mierzone drgają same, nastawy stoją — to je rozdziela.')
    if przepadle:
        print('\nCzego nie znalazłem, to zwykle znaczy, że odczyt zdążył się zmienić.')
        print('Przepisz wartości jeszcze raz i uruchom od nowa.')

    if rozpoznane:
        plik = os.path.join(KATALOG, 'opisy-panelu.json')
        istniejace = {}
        if os.path.exists(plik):
            with open(plik, encoding='utf-8') as f:
                istniejace = json.load(f).get('zmienne', {})
        for zmienna, nazwa in rozpoznane.items():
            istniejace[zmienna] = [nazwa, jednostka_z_nazwy(nazwa)]
        with open(plik, 'w', encoding='utf-8') as f:
            json.dump({'_zrodlo': argumenty.host, 'zmienne': istniejace}, f, ensure_ascii=False, indent=2)
        print(f'\nZapisałem {plik} — {len(rozpoznane)} zmiennych.')
        print(f'Dalej:  python3 pompa-acond.py yaml {argumenty.host}')


def obserwuj_strone(argumenty):
    print(f'Obserwuję {argumenty.host}. Zmieniaj nastawy na panelu. Ctrl+C kończy.\n')
    poprzednie = None
    try:
        while True:
            zmienne = pobierz_strone(argumenty.host, argumenty.uzytkownik, argumenty.haslo,
                             ciasteczko=argumenty.ciasteczko)
            if poprzednie is None:
                print(f'{time.strftime("%H:%M:%S")}  pierwszy odczyt: {len(zmienne)} zmiennych')
            else:
                for nazwa, wartosc in zmienne.items():
                    stare = poprzednie.get(nazwa)
                    if stare is not None and stare != wartosc:
                        print(f'{time.strftime("%H:%M:%S")}  {nazwa:<30} {stare} → {wartosc}')
            poprzednie = zmienne
            time.sleep(argumenty.co)
    except KeyboardInterrupt:
        print('\nKoniec.')


def wczytaj_logowanie():
    """Login i hasło z pliku logowanie.txt — po jednym w linijce.

    Plik zamiast wiersza poleceń, żeby hasło nie zostawało w historii powłoki
    ani w treści skrótu .bat."""
    plik = os.path.join(KATALOG, 'logowanie.txt')
    if not os.path.exists(plik):
        return None, None
    with open(plik, encoding='utf-8') as f:
        linie = [w.strip() for w in f if w.strip()]
    if len(linie) < 2:
        raise OSError(f'{plik}: potrzebuję dwóch linijek — nazwy użytkownika i hasła')
    return linie[0], linie[1]


def wczytaj_opisy_panelu():
    plik = os.path.join(KATALOG, 'opisy-panelu.json')
    if not os.path.exists(plik):
        return {}
    with open(plik, encoding='utf-8') as f:
        return json.load(f).get('zmienne', {})


def zapisuj(argumenty):
    """Zapisuje odczyty do pliku CSV — materiał do optymalizacji sezonu.

    Dane zbierane przed sezonem grzewczym są warte tyle, co te zbierane w jego
    trakcie: bez nich każda zmiana nastaw jest zgadywaniem."""
    plik = argumenty.plik or os.path.join(KATALOG, 'dane-pompy.csv')
    opisy = wczytaj_opisy_panelu()
    nazwa_kolumny = lambda zmienna: opisy.get(zmienna, [zmienna])[0]

    zmienne = pobierz_strone(argumenty.host, argumenty.uzytkownik, argumenty.haslo,
                             ciasteczko=argumenty.ciasteczko)
    kolumny, nowy = _kolumny_historii(plik, zmienne, opisy)
    if nowy:
        with open(plik, 'w', encoding='utf-8') as f:
            f.write(';'.join(['czas'] + [nazwa_kolumny(n) for n in kolumny]) + '\n')
        print(f'Zakładam {plik} — kolumn: {len(kolumny)}.')
    else:
        print(f'Dopisuję do {plik} ({len(kolumny)} kolumn z poprzedniego zapisu).')

    print(f'Zapisuję co {argumenty.co:.0f} s. Ctrl+C kończy. '
          f'Zostaw to uruchomione — im dłużej, tym więcej wiadomo.')
    zapisanych, bledow = 0, 0
    try:
        while True:
            try:
                zmienne = pobierz_strone(argumenty.host, argumenty.uzytkownik, argumenty.haslo,
                             ciasteczko=argumenty.ciasteczko)
                wiersz = [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
                wiersz += ['' if z is None else str(zmienne.get(z, '')).strip() for z in kolumny]
                with open(plik, 'a', encoding='utf-8') as f:
                    f.write(';'.join(wiersz) + '\n')
                zapisanych += 1
                if zapisanych % 12 == 1:
                    print(f'{datetime.now():%H:%M:%S}  zapisanych odczytów: {zapisanych}'
                          + (f', nieudanych: {bledow}' if bledow else ''))
            except OSError as powod:
                bledow += 1
                print(f'{datetime.now():%H:%M:%S}  nie udało się odczytać ({powod}) — próbuję dalej')
            time.sleep(argumenty.co)
    except KeyboardInterrupt:
        print(f'\nKoniec. Zapisanych odczytów: {zapisanych}, nieudanych: {bledow}.')
        print(f'Podsumowanie:  python3 pompa-acond.py podsumuj --plik {os.path.basename(plik)}')


def podsumuj(argumenty):
    """Dzień po dniu: ile prądu, przy jakiej pogodzie."""
    plik = argumenty.plik or os.path.join(KATALOG, 'dane-pompy.csv')
    if not os.path.exists(plik):
        raise SystemExit(f'Brak {plik} — najpierw uruchom „zapisuj".')
    with open(plik, encoding='utf-8') as f:
        naglowek = f.readline().rstrip('\n').split(';')
        wiersze = [w.rstrip('\n').split(';') for w in f if w.strip()]
    if not wiersze:
        raise SystemExit('Plik jest pusty — zapis jeszcze nic nie zebrał.')

    def kolumna(fragment):
        # przy kilku pasujących bierzemy najkrótszą nazwę: „Temperatura zewnętrzna"
        # a nie „Temperatura zewnętrzna średnia"
        trafienia = [(len(nazwa), i) for i, nazwa in enumerate(naglowek)
                     if fragment in bez_ogonkow(nazwa)]
        return min(trafienia)[1] if trafienia else None

    i_energia = kolumna('licznik energ')
    i_zewn = kolumna('zewnetrzna') 
    i_cwu = kolumna('cwu temper')
    i_moc = kolumna('wydajnosc')

    dni = {}
    for wiersz in wiersze:
        dzien = wiersz[0][:10]
        dni.setdefault(dzien, []).append(wiersz)

    print(f'{"DZIEŃ":<12}{"PRĄD":>10}{"ŚR. NA DWORZE":>16}{"NAJZIMNIEJ":>12}'
          f'{"ŚR. CWU":>10}{"ODCZYTÓW":>10}')
    poprzednia_energia = None
    for dzien, grupa in sorted(dni.items()):
        def wartosci(indeks):
            if indeks is None:
                return []
            return [liczba(w[indeks]) for w in grupa if indeks < len(w) and liczba(w[indeks]) is not None]

        energia = wartosci(i_energia)
        zuzycie = (max(energia) - min(energia)) if len(energia) > 1 else None
        zewn, cwu = wartosci(i_zewn), wartosci(i_cwu)
        print(f'{dzien:<12}'
              f'{(f"{zuzycie:.0f} kWh" if zuzycie is not None else "—"):>10}'
              f'{(f"{sum(zewn)/len(zewn):.1f} °C" if zewn else "—"):>16}'
              f'{(f"{min(zewn):.1f} °C" if zewn else "—"):>12}'
              f'{(f"{sum(cwu)/len(cwu):.1f} °C" if cwu else "—"):>10}'
              f'{len(grupa):>10}')

    sprawnosc(wiersze, kolumna)
    krzywa_grzewcza(wiersze, naglowek, kolumna)

    wszystkie_zewn = [liczba(w[i_zewn]) for w in wiersze
                      if i_zewn is not None and i_zewn < len(w) and liczba(w[i_zewn]) is not None]
    wszystkie_energia = [liczba(w[i_energia]) for w in wiersze
                         if i_energia is not None and i_energia < len(w) and liczba(w[i_energia]) is not None]
    if len(wszystkie_energia) > 1 and wszystkie_zewn:
        razem = max(wszystkie_energia) - min(wszystkie_energia)
        srednia = sum(wszystkie_zewn) / len(wszystkie_zewn)
        # stopniodni: ile stopni brakowało do 20 °C, zsumowane po dniach —
        # dzieli zużycie przez surowość pogody, więc dni da się porównywać
        stopniodni = 0.0
        for dzien, grupa in dni.items():
            temperatury = [liczba(w[i_zewn]) for w in grupa
                           if i_zewn < len(w) and liczba(w[i_zewn]) is not None]
            if temperatury:
                stopniodni += max(0.0, 20 - sum(temperatury) / len(temperatury))
        print(f'\nRazem: {razem:.0f} kWh przy średniej {srednia:.1f} °C na dworze.')
        if stopniodni > 0.5:
            print(f'Na stopniodzień: {razem / stopniodni:.1f} kWh — tej liczby pilnuj '
                  f'przy zmianie nastaw, bo nie zależy od pogody.')
        else:
            print('Za ciepło na liczenie zużycia na stopniodzień — wróć do tego w sezonie.')


def sprawnosc(wiersze, kolumna):
    """Liczy rzeczywisty COP: ile ciepła pompa dała na każdą kilowatogodzinę prądu.

    Panel podaje bieżącą moc grzewczą w kW, a licznik — pobraną energię elektryczną.
    Scałkowanie mocy po czasie daje ciepło; iloraz jest sezonową sprawnością.
    To jedyna liczba, która mówi, czy pompa pracuje dobrze, czy się męczy."""
    i_moc = kolumna('wydajnosc')
    i_energia = kolumna('licznik energ')
    i_zewn = kolumna('zewnetrzna')
    if i_moc is None or i_energia is None:
        return

    dni = {}
    for wiersz in wiersze:
        if max(i_moc, i_energia) >= len(wiersz):
            continue
        try:
            czas = datetime.strptime(wiersz[0][:19], '%Y-%m-%d %H:%M:%S')
        except ValueError:
            continue
        moc, energia = liczba(wiersz[i_moc]), liczba(wiersz[i_energia])
        zewn = liczba(wiersz[i_zewn]) if i_zewn is not None and i_zewn < len(wiersz) else None
        if moc is None or energia is None:
            continue
        dni.setdefault(czas.strftime('%Y-%m-%d'), []).append((czas, moc, energia, zewn))

    linie = []
    cieplo_razem = prad_razem = 0.0
    for dzien, odczyty in sorted(dni.items()):
        odczyty.sort()
        if len(odczyty) < 4:
            continue
        # ciepło = moc scałkowana po czasie; przerwy dłuższe niż 15 minut pomijamy,
        # bo nie wiadomo, co się w nich działo
        cieplo = 0.0
        for (czas_a, moc_a, _, _), (czas_b, _, _, _) in zip(odczyty, odczyty[1:]):
            odstep = (czas_b - czas_a).total_seconds() / 3600
            if 0 < odstep <= 0.25:
                cieplo += moc_a * odstep
        prad = odczyty[-1][2] - odczyty[0][2]
        if prad <= 0.5 or cieplo <= 0.5:
            continue
        temperatury = [t for *_, t in odczyty if t is not None]
        cieplo_razem += cieplo
        prad_razem += prad
        linie.append((dzien, cieplo, prad, cieplo / prad,
                      sum(temperatury) / len(temperatury) if temperatury else None))

    if not linie:
        return

    print(f'\nSPRAWNOŚĆ  (ile ciepła na kilowatogodzinę prądu)')
    print(f'   {"dzień":<12}{"ciepło":>10}{"prąd":>10}{"COP":>8}{"na dworze":>12}')
    for dzien, cieplo, prad, cop, zewn in linie:
        print(f'   {dzien:<12}{cieplo:>7.0f} kWh{prad:>7.0f} kWh{cop:>8.2f}'
              f'{(f"{zewn:.1f} °C" if zewn is not None else "—"):>12}')
    if prad_razem > 0:
        print(f'\n   Średnio: {cieplo_razem / prad_razem:.2f} — czyli z każdej kilowatogodziny')
        print(f'   prądu robi się {cieplo_razem / prad_razem:.2f} kWh ciepła.')
        print('   Tabliczka podaje 4,87 przy +7 °C i wodzie 35 °C; zimą przy mrozie')
        print('   i cieplejszej wodzie wychodzi mniej i tak ma być. Pilnuj trendu,')
        print('   nie samej liczby — spadek przy tej samej pogodzie to sygnał.')


def krzywa_grzewcza(wiersze, naglowek, kolumna):
    """Odtwarza krzywą grzewczą z danych: jaką wodę pompa robi przy jakiej pogodzie.

    Krzywa jest nastawą, ale z zewnątrz widać tylko jej skutek — i to on się liczy.
    Przy ogrzewaniu podłogowym każdy stopień w dół to około 2–2,5 % mniej prądu,
    więc warto wiedzieć, gdzie się stoi."""
    i_zewn = kolumna('zewnetrzna')
    i_woda = kolumna('wyjscie wody') or kolumna('wstep wody')
    if i_zewn is None or i_woda is None:
        return

    kubelki = {}
    for wiersz in wiersze:
        if max(i_zewn, i_woda) >= len(wiersz):
            continue
        zewn, woda = liczba(wiersz[i_zewn]), liczba(wiersz[i_woda])
        if zewn is None or woda is None or woda < 15:
            continue                      # poniżej 15 °C pompa nie grzeje, tylko stoi
        kubelek = int(zewn // 2) * 2      # przedziały co 2 °C
        kubelki.setdefault(kubelek, []).append(woda)

    sensowne = {k: w for k, w in kubelki.items() if len(w) >= 5}
    if len(sensowne) < 2:
        return

    print(f'\nKRZYWA GRZEWCZA  (co pompa robi z wodą przy danej pogodzie)')
    print(f'   {"na dworze":<14}{"woda":>10}{"odczytów":>12}')
    for kubelek in sorted(sensowne):
        wody = sensowne[kubelek]
        print(f'   {kubelek:>3} … {kubelek + 2:<8}{sum(wody) / len(wody):>7.1f} °C{len(wody):>12}')

    najzimniej, najcieplej = min(sensowne), max(sensowne)
    if najcieplej > najzimniej:
        zimna = sum(sensowne[najzimniej]) / len(sensowne[najzimniej])
        ciepla = sum(sensowne[najcieplej]) / len(sensowne[najcieplej])
        nachylenie = (zimna - ciepla) / (najcieplej - najzimniej)
        print(f'\n   Nachylenie: {nachylenie:.2f} °C wody na każdy stopień mrozu.')
        if zimna > 40:
            print(f'   Przy podłogówce woda {zimna:.0f} °C to sporo — jest czego szukać.')
            print('   Obniżaj krzywą po jednym stopniu i patrz na kWh na stopniodzień')
            print('   oraz na to, czy w domu nie robi się chłodno.')
        elif zimna < 33:
            print('   Jak na podłogówkę to już niskie temperatury — dalsze obniżanie')
            print('   niewiele da, szukaj oszczędności gdzie indziej.')


def yaml_strony(argumenty):
    plik_opisow = argumenty.opisy or os.path.join(KATALOG, 'opisy-panelu.json')
    if not os.path.exists(plik_opisow):
        raise SystemExit(f'Brak {plik_opisow} — uruchom najpierw „dopasuj".')
    with open(plik_opisow, encoding='utf-8') as f:
        zmienne = json.load(f).get('zmienne', {})
    if not zmienne:
        raise SystemExit(f'{plik_opisow} nie zawiera żadnych zmiennych.')

    linie = [
        '# Pompa ciepła ACOND — odczyty ze strony sterownika. Do configuration.yaml.',
        '# Home Assistant pobiera stronę tak samo jak przeglądarka i wyciąga z niej',
        '# wartości. Niczego w pompie nie zmienia — to wyłącznie odczyt.',
        '',
        'rest:',
        f'  - resource: {argumenty.host}',
        '    scan_interval: 60',
        '    timeout: 15',
    ]
    linie += ['    headers:', '      X-Tecomat: data']
    if argumenty.ciasteczko:
        linie.append(f'      Cookie: "{argumenty.ciasteczko}"')
    if argumenty.uzytkownik:
        linie += [f'    username: {argumenty.uzytkownik}',
                  '    password: !secret acond_haslo',
                  '    authentication: basic']
    linie.append('    sensor:')

    for zmienna, opis in sorted(zmienne.items(), key=lambda x: x[1][0]):
        nazwa, jednostka = (opis + [''])[:2]
        wzorzec = re.escape(zmienna) + '" VALUE="([^"]*)"'
        linie += [
            f'      - name: "Pompa {nazwa}"',
            f'        unique_id: acond_{identyfikator_ha(nazwa)}',
            '        value_template: >-',
            f"          {{{{ value | regex_findall_index('{wzorzec}') | float }}}}",
        ]
        if jednostka:
            linie.append(f'        unit_of_measurement: "{jednostka}"')
        klasa = {'°C': 'temperature', 'kW': 'power', 'kWh': 'energy', 'bar': 'pressure'}.get(jednostka)
        if klasa:
            linie.append(f'        device_class: {klasa}')
            linie.append('        state_class: ' +
                         ('total_increasing' if jednostka == 'kWh' else 'measurement'))
        linie.append('')

    plik = os.path.join(KATALOG, 'wyniki', 'pompa-acond-strona.yaml')
    os.makedirs(os.path.dirname(plik), exist_ok=True)
    with open(plik, 'w', encoding='utf-8') as f:
        f.write('\n'.join(linie))
    print(f'Zapisano {plik}  (czujników: {len(zmienne)})')
    print('Wklej do configuration.yaml, sprawdź konfigurację i przeładuj Home Assistanta.')


def identyfikator_ha(nazwa):
    return re.sub(r'_+', '_', re.sub(r'[^a-z0-9]+', '_', bez_ogonkow(nazwa).replace('ł', 'l'))).strip('_')


# ─────────────────────────────── polecenia ───────────────────────────────

def sprawdz(argumenty):
    """Sprawdza, co pompa w ogóle wystawia — zanim zacznie się szukać rejestrów."""
    print(f'Sprawdzam {argumenty.host}\n')
    porty = [(argumenty.port, 'Modbus TCP'), (80, 'panel WWW'), (443, 'panel WWW po HTTPS'),
             (502, 'Modbus TCP (domyślny)')]
    otwarte = {}
    for port, opis in dict.fromkeys(porty):
        if port in otwarte:
            continue
        gniazdo = socket.socket()
        gniazdo.settimeout(3)
        wynik = gniazdo.connect_ex((argumenty.host, port))
        gniazdo.close()
        otwarte[port] = wynik == 0
        stan = 'otwarty' if wynik == 0 else ('odrzucony' if wynik in (111,) else 'brak odpowiedzi')
        print(f'   port {port:<5} {opis:<26} {stan}')

    print()
    modbus = otwarte.get(argumenty.port) or otwarte.get(502)
    if not modbus:
        print('Modbus nie odpowiada. Najczęstsze powody:')
        print('  • komunikacja Modbus nie jest jeszcze odblokowana w pompie — włącza ją serwis ACOND-a,')
        print('  • to adres z sieci serwisowej (ETH1), a nie domowej (ETH2),')
        print('  • pompa dostała z DHCP inny adres — sprawdź na ekranie sterownika.')
        if any(otwarte.get(p) for p in (80, 443)):
            print('\nPanel WWW odpowiada, więc adres i sieć są dobre — brakuje samego Modbusa.')
        return

    print('Port Modbusa otwarty — sprawdzam, czy naprawdę mówi Modbusem…')
    for jednostka in (argumenty.jednostka, 1, 0, 2, 3):
        try:
            with Modbus(argumenty.host, argumenty.port, jednostka, limit=3) as m:
                slowa = m.czytaj(0, 4)
            print(f'   odpowiada jako jednostka {jednostka}: {slowa}')
            print(f'\nJest kontakt. Następny krok:')
            print(f'   python3 pompa-acond.py skanuj {argumenty.host}' +
                  (f' --jednostka {jednostka}' if jednostka != 1 else ''))
            return
        except OSError as powod:
            print(f'   jednostka {jednostka}: {powod}')
    print('\nPort jest otwarty, ale nic sensownego nie odpowiada. Spytaj serwisu ACOND-a,')
    print('czy Modbus jest odblokowany i pod jakim adresem jednostki (slave id) nasłuchuje.')


def jednostka_z_nazwy(nazwa):
    """Zgaduje jednostkę po nazwie z panelu — poprawisz ręcznie, jeśli spudłuje."""
    male = nazwa.lower()
    if any(s in male for s in ('wydajn', 'moc', 'kw')):
        return 'kW'
    if any(s in male for s in ('zuzycie', 'energia', 'kwh', 'licznik')):
        return 'kWh'
    if any(s in male for s in ('cisnien', 'bar')):
        return 'bar'
    if any(s in male for s in ('wilgot', 'procent', 'obcia')):
        return '%'
    if any(s in male for s in ('godzin', 'czas', 'motohodz')):
        return 'h'
    return '°C'


def wczytaj_panel(argumenty):
    sciezka = argumenty.panel or os.path.join(KATALOG, 'panel-acond.json')
    if not os.path.exists(sciezka):
        wzor = 'panel-acond.przyklad.json'
        raise SystemExit(f'Brak {sciezka}. Skopiuj wzór i wpisz swoje odczyty:\n'
                         f'   cp {wzor} {os.path.basename(sciezka)}')
    with open(sciezka, encoding='utf-8') as f:
        panel = {k: w for k, w in json.load(f).items() if not k.startswith('_')}
    if not panel:
        raise SystemExit(f'{sciezka} nie zawiera żadnych odczytów.')
    return panel


def dopasuj(argumenty):
    """Szuka rejestrów o wartościach odczytanych z panelu WWW pompy.

    Panel pokazuje „CWU 43,5 °C" — w rejestrze siedzi wtedy zwykle 435. Mając
    kilka takich par, tablicę rejestrów można złożyć bez dokumentacji."""
    panel = wczytaj_panel(argumenty)
    print(f'Czytam rejestry {argumenty.od}–{argumenty.od + argumenty.ile - 1} z {argumenty.host} …')
    surowe = {}
    for poczatek in range(argumenty.od, argumenty.od + argumenty.ile, 100):
        ile = min(100, argumenty.od + argumenty.ile - poczatek)
        try:
            with Modbus(argumenty.host, argumenty.port, argumenty.jednostka) as m:
                for i, slowo in enumerate(m.czytaj(poczatek, ile)):
                    surowe[poczatek + i] = slowo
        except OSError as powod:
            print(f'   {poczatek}–{poczatek + ile - 1}: {powod}')
    if not surowe:
        raise SystemExit('Nie udało się odczytać żadnego rejestru.')
    print(f'   odczytano {len(surowe)} rejestrów\n')

    rozpoznane, niepewne, przepadle = {}, [], []
    for nazwa, wartosc in panel.items():
        kandydaci = []
        for dzielnik in (10, 1, 100):
            szukane = round(float(wartosc) * dzielnik)
            for nr, slowo in surowe.items():
                if ze_znakiem(slowo) == szukane:
                    kandydaci.append((nr, dzielnik))
            if kandydaci:
                break                       # dziesiąte części to najczęstszy zapis
        if not kandydaci:
            przepadle.append((nazwa, wartosc))
        elif len(kandydaci) == 1:
            nr, dzielnik = kandydaci[0]
            rozpoznane[nr] = (nazwa, dzielnik)
            print(f'   {nazwa:<32} → rejestr {nr:<5} (÷{dzielnik})')
        else:
            niepewne.append((nazwa, wartosc, kandydaci))

    for nazwa, wartosc, kandydaci in niepewne:
        lista = ', '.join(f'{nr} (÷{d})' for nr, d in kandydaci[:8])
        print(f'   {nazwa:<32} → kilka pasujących: {lista}')
    for nazwa, wartosc in przepadle:
        print(f'   {nazwa:<32} → nie znalazłem wartości {wartosc}')

    if niepewne:
        print('\nKilka rejestrów ma tę samą wartość — to normalne. Rozstrzygnij je')
        print('poleceniem „obserwuj": zmień tę nastawę na panelu i zobacz, który drgnie.')
    if przepadle:
        print('\nCzego nie znalazłem, tego szukaj w innym zakresie (--od / --ile)')
        print('albo sprawdź, czy odczyt z panelu nie zdążył się zmienić.')

    if rozpoznane:
        plik = os.path.join(KATALOG, 'opisy-pompy.json')
        istniejace = {}
        if os.path.exists(plik):
            with open(plik, encoding='utf-8') as f:
                istniejace = json.load(f).get('sensory', {})
        for nr, (nazwa, dzielnik) in sorted(rozpoznane.items()):
            male = nazwa.lower()
            zapisywalny = any(s in male for s in ('wymagana', 'nastawa', 'zadanie', 'koniec sezonu'))
            istniejace[str(nr)] = [nazwa, jednostka_z_nazwy(nazwa), dzielnik, zapisywalny]
        with open(plik, 'w', encoding='utf-8') as f:
            json.dump({'_jak_uzywac': WZOR_OPISOW['_jak_uzywac'], 'sensory': istniejace},
                      f, ensure_ascii=False, indent=2)
        print(f'\nZapisałem {plik} — {len(rozpoznane)} rejestrów.')
        print('Sprawdź jednostki i to, które są nastawami, potem:')
        print(f'   python3 pompa-acond.py yaml {argumenty.host}')


def skanuj(argumenty):
    """Przechodzi rejestry blokami i pokazuje, gdzie pompa w ogóle odpowiada."""
    print(f'Pompa {argumenty.host}:{argumenty.port}, jednostka {argumenty.jednostka}\n')
    for funkcja, opis in ((CZYTAJ_HOLDING, 'holding (3)'), (CZYTAJ_INPUT, 'input (4)')):
        print(f'── rejestry {opis} ' + '─' * 40)
        znalezione = 0
        for poczatek in range(argumenty.od, argumenty.od + argumenty.ile, 16):
            try:
                with Modbus(argumenty.host, argumenty.port, argumenty.jednostka) as m:
                    slowa = m.czytaj(poczatek, min(16, argumenty.od + argumenty.ile - poczatek), funkcja)
            except OSError as powod:
                if znalezione == 0 and poczatek == argumenty.od:
                    print(f'   {poczatek:>5}: {powod}')
                continue
            for i, slowo in enumerate(slowa):
                if slowo == 0 and not argumenty.pokaz_zera:
                    continue
                znalezione += 1
                print(f'   {poczatek + i:>5}  {slowo:>6}  {podpowiedz(slowo)}')
        if not znalezione:
            print('   (nic albo same zera — spróbuj innego zakresu: --od / --ile)')
        print()
    print('Rejestry z sensownymi wartościami wypisz i porównaj z tym, co pokazuje')
    print('sterownik na ekranie — tak najszybciej rozpoznasz, co jest czym.')


def czytaj(argumenty):
    with Modbus(argumenty.host, argumenty.port, argumenty.jednostka) as m:
        slowa = m.czytaj(argumenty.od, argumenty.ile,
                         CZYTAJ_INPUT if argumenty.input else CZYTAJ_HOLDING)
    for i, slowo in enumerate(slowa):
        print(f'{argumenty.od + i:>5}  {slowo:>6}  {ze_znakiem(slowo):>7}  {podpowiedz(slowo)}')


def obserwuj(argumenty):
    """Pokazuje, które rejestry się zmieniają — najlepszy sposób na rozpoznanie
    nastawy: pokręć pokrętłem na sterowniku i patrz, co drgnie."""
    print(f'Obserwuję rejestry {argumenty.od}–{argumenty.od + argumenty.ile - 1}. '
          f'Zmieniaj nastawy na sterowniku. Ctrl+C kończy.\n')
    poprzednie = None
    funkcja = CZYTAJ_INPUT if argumenty.input else CZYTAJ_HOLDING
    try:
        while True:
            with Modbus(argumenty.host, argumenty.port, argumenty.jednostka) as m:
                slowa = m.czytaj(argumenty.od, argumenty.ile, funkcja)
            if poprzednie is None:
                print(f'{time.strftime("%H:%M:%S")}  pierwszy odczyt: '
                      f'{sum(1 for s in slowa if s)} rejestrów niezerowych')
            else:
                for i, (stare, nowe) in enumerate(zip(poprzednie, slowa)):
                    if stare != nowe:
                        print(f'{time.strftime("%H:%M:%S")}  rejestr {argumenty.od + i:>5}  '
                              f'{stare} → {nowe}   {podpowiedz(nowe)}')
            poprzednie = slowa
            time.sleep(argumenty.co)
    except KeyboardInterrupt:
        print('\nKoniec.')


# Wzór opisów: uzupełniasz nazwami rejestrów rozpoznanymi wyżej.
WZOR_OPISOW = {
    "_jak_uzywac": "rejestr: [nazwa, jednostka, dzielnik, zapisywalny]. "
                   "Jednostki: °C, %, W, kWh, '' dla stanu. Dzielnik 10 = wartość/10.",
    "sensory": {
        "10": ["Temperatura zewnętrzna", "°C", 10, False],
        "11": ["Temperatura wody w zbiorniku", "°C", 10, False],
        "12": ["Temperatura zadana", "°C", 10, True]
    }
}


def yaml_ha(argumenty):
    sciezka = argumenty.opisy or os.path.join(KATALOG, 'opisy-pompy.json')
    if not os.path.exists(sciezka):
        with open(sciezka, 'w', encoding='utf-8') as f:
            json.dump(WZOR_OPISOW, f, ensure_ascii=False, indent=2)
        print(f'Nie było pliku z opisami — założyłem wzór: {sciezka}')
        print('Uzupełnij go rejestrami rozpoznanymi przez „skanuj" i „obserwuj",\n'
              'potem uruchom to polecenie jeszcze raz.')
        return

    with open(sciezka, encoding='utf-8') as f:
        opisy = json.load(f)
    rejestry = [(int(nr), *dane) for nr, dane in opisy.get('sensory', {}).items()]
    rejestry.sort()
    if not rejestry:
        return print(f'W {sciezka} nie ma ani jednego rejestru.')

    linie = [
        '# Pompa ciepła ACOND przez Modbus TCP — do configuration.yaml',
        f'# Wygenerowane z {os.path.basename(sciezka)}. Same odczyty: nic nie ustawia w pompie.',
        '',
        'modbus:',
        '  - name: acond',
        '    type: tcp',
        f'    host: {argumenty.host}',
        f'    port: {argumenty.port}',
        '    delay: 5',
        '    timeout: 5',
        '    sensors:',
    ]
    for nr, nazwa, jednostka, dzielnik, _ in rejestry:
        linie += [
            f'      - name: "{nazwa}"',
            f'        address: {nr}',
            f'        slave: {argumenty.jednostka}',
            '        input_type: holding',
            '        data_type: int16',
            '        scan_interval: 30',
        ]
        if dzielnik and dzielnik != 1:
            linie += [f'        scale: {round(1 / dzielnik, 6)}', '        precision: 1']
        if jednostka:
            linie.append(f'        unit_of_measurement: "{jednostka}"')
        if jednostka == '°C':
            linie += ['        device_class: temperature', '        state_class: measurement']
        elif jednostka == 'W':
            linie += ['        device_class: power', '        state_class: measurement']
        elif jednostka == 'kWh':
            linie += ['        device_class: energy', '        state_class: total_increasing']
        linie.append('')

    # Sterowanie nastawą — świadomie zakomentowane. Zapis przez Modbus przełącza
    # pompę w tryb sterowania z zewnątrz; szczegóły w README.
    nastawa = next((r for r in rejestry if r[4] and r[2] == '°C'), None)
    # do nastawy dobieramy tę temperaturę mierzoną, która leży najbliżej niej
    # w numeracji — zwykle to ta sama sekcja rejestrów. Sprawdź to i popraw.
    mierzone = [r for r in rejestry if not r[4] and r[2] == '°C']
    biezaca = min(mierzone, key=lambda r: abs(r[0] - nastawa[0])) if (nastawa and mierzone) else None
    if nastawa and biezaca:
        linie += [
            '# ─────────────────────────────────────────────────────────────────',
            '# STEROWANIE — odkomentuj dopiero po przeczytaniu README (rozdział',
            '# „Pompa ciepła ACOND"). Zapis do rejestru przełącza pompę w tryb',
            '# sterowania z zewnątrz: jej własna regulacja zostaje wyłączona,',
            '# a gdy Home Assistant zamilknie, pompa wraca do trybu auto.',
            '#',
            '#    Sprawdź, czy „address" to na pewno ta temperatura, którą pompa ma',
            '#    doprowadzić do nastawy — dobrałem najbliższą w numeracji rejestrów.',
            '#',
            '#    climates:',
            f'#      - name: "Pompa ciepła"',
            f'#        address: {biezaca[0]}                  # {biezaca[1]}',
            f'#        target_temp_register: {nastawa[0]}     # {nastawa[1]}',
            f'#        slave: {argumenty.jednostka}',
            '#        input_type: holding',
            '#        data_type: int16',
            f'#        scale: {round(1 / (nastawa[3] or 1), 6)}',
            '#        precision: 1',
            '#        temperature_unit: C',
            '#        min_temp: 20',
            '#        max_temp: 60',
            '#        temp_step: 0.5',
            '',
        ]

    plik = os.path.join(KATALOG, 'wyniki', 'pompa-acond-modbus.yaml')
    os.makedirs(os.path.dirname(plik), exist_ok=True)
    with open(plik, 'w', encoding='utf-8') as f:
        f.write('\n'.join(linie))
    print(f'Zapisano {plik}')
    print(f'  odczytów: {len(rejestry)}' +
          ('  + zakomentowane sterowanie nastawą' if nastawa and biezaca else ''))


def main():
    parser = argparse.ArgumentParser(description='Pompa ciepła ACOND przez Modbus TCP.')
    parser.add_argument('polecenie',
                        choices=['sprawdz', 'strona', 'strony', 'liczniki', 'skanuj',
                                 'dopasuj', 'czytaj', 'obserwuj', 'zapisuj', 'podsumuj', 'panel',
                                 'yaml', 'znajdz'])
    parser.add_argument('host', nargs='?', help='adres pompy (192.168.88.9) albo adres strony '
                                               'sterownika (http://192.168.88.9/PAGE115.XML); '
                                               'polecenie „podsumuj" go nie potrzebuje')
    parser.add_argument('--port', type=int, default=502)
    parser.add_argument('--jednostka', type=int, default=1, help='adres Modbus (slave id)')
    parser.add_argument('--od', type=int, default=0, help='pierwszy rejestr')
    parser.add_argument('--ile', type=int, default=100, help='ile rejestrów')
    parser.add_argument('--co', type=float, default=2.0, help='co ile sekund odczyt przy obserwacji')
    parser.add_argument('--input', action='store_true', help='rejestry input zamiast holding')
    parser.add_argument('--pokaz-zera', action='store_true')
    parser.add_argument('--opisy', help='plik z opisami rejestrów (do polecenia yaml)')
    parser.add_argument('--panel', help='plik z odczytami z panelu WWW (do polecenia dopasuj)')
    parser.add_argument('--plik', help='plik CSV z zapisem (do poleceń zapisuj i podsumuj)')
    parser.add_argument('--do-strony', dest='do_strony', type=int, default=200,
                        help='ostatni numer strony przy przeglądaniu (polecenie strony)')
    parser.add_argument('--szukaj', help='czego szukać w napisach, po przecinku')
    parser.add_argument('--strony', help='numery ekranów do odczytu liczników, np. 115,121')
    parser.add_argument('--falownik', help='adres falownika, żeby panel pokazywał też produkcję')
    parser.add_argument('--port-panelu', dest='port_panelu', type=int, default=8125)
    # Osobno od --port, bo tamten dotyczy Modbusu pompy — falownik to inne urządzenie.
    parser.add_argument('--port-falownika', dest='port_falownika', type=int, default=502,
                        help='port Modbus falownika (domyślnie 502)')
    parser.add_argument('--bez-sterowania', dest='bez_sterowania', action='store_true',
                        help='panel tylko do odczytu, bez przycisków nastawy')
    parser.add_argument('--siec', help='sieć do przeczesania w poszukiwaniu sterownika, '
                                       'np. 192.168.88.0/24 (domyślnie: ta, w której jestem)')
    parser.add_argument('--bez-szukania', dest='bez_szukania', action='store_true',
                        help='nie szukaj sterownika w sieci, gdy nie odpowiada')
    parser.add_argument('--co-liczniki', dest='co_liczniki', type=float, default=24,
                        help='co ile godzin panel spisuje liczniki (0 wyłącza)')
    parser.add_argument('--co-historia', dest='co_historia', type=float, default=5,
                        help='co ile minut panel dopisuje odczyt do historii (0 wyłącza)')
    parser.add_argument('--tylko-lokalnie', action='store_true',
                        help='panel dostępny tylko z tego komputera, nie z telefonu')
    parser.add_argument('--tylko-podsumuj', action='store_true',
                        help='pokaż przyrosty, ale nie dopisuj nowego odczytu')
    parser.add_argument('--szukaj-wszystko', action='store_true',
                        help='wypisz wszystkie napisy ze wszystkich stron')
    parser.add_argument('--uzytkownik', help='login do panelu sterownika, jeśli wymaga')
    parser.add_argument('--haslo', help='hasło do panelu sterownika')
    parser.add_argument('--ciasteczko', help='ciasteczko sesji panelu, np. "SoftPLC=10900268"')
    argumenty = parser.parse_args()

    # Autostart woła po prostu „panel", bez adresu. Panel i tak utrzymuje adres
    # sterownika sam w adres-pompy.txt — gdy router zmieni mu IP, panel je
    # odnajduje i zapisuje. Powtarzanie adresu w skrócie i w zadaniu
    # Harmonogramu robiło z tego trzy miejsca do poprawiania, z czego dwa
    # cicho się rozjeżdżały.
    if argumenty.polecenie == 'panel' and not argumenty.host:
        argumenty.host = zapamietany_adres()
        if not argumenty.host:
            raise SystemExit('Nie wiem, pod jakim adresem jest sterownik — plik '
                             f'{PLIK_ADRESU} jest pusty albo go nie ma.\n'
                             'Uruchom raz z adresem, a panel go zapamięta:\n'
                             '   python pompa-acond.py panel http://192.168.88.23/PAGE115.XML')

    # Adres z „http" znaczy: czytamy stronę sterownika, a nie rejestry Modbusa.
    # „znajdz" z definicji dotyczy strony WWW, nawet gdy podano samą sieć.
    przez_strone = (str(argumenty.host).lower().startswith('http')
                    or argumenty.polecenie == 'znajdz')
    if argumenty.polecenie == 'podsumuj':
        return podsumuj(argumenty)
    if not argumenty.host:
        raise SystemExit(f'Polecenie „{argumenty.polecenie}" potrzebuje adresu, np.\n'
                         '   python3 pompa-acond.py strona http://192.168.88.9/PAGE115.XML')
    if argumenty.polecenie == 'strony' and argumenty.od == 0:
        argumenty.od = 100
    if argumenty.polecenie in ('strona', 'strony', 'liczniki', 'panel') and not przez_strone:
        raise SystemExit('Polecenie „strona" potrzebuje adresu strony, np.\n'
                         '   python3 pompa-acond.py strona http://192.168.88.9/PAGE115.XML')
    if argumenty.polecenie == 'strony' and argumenty.od == 0:
        argumenty.od = 100

    przez_www = {'strona': strona, 'strony': strony, 'liczniki': liczniki,
                 'znajdz': szukaj,
                 'dopasuj': lambda a: dopasuj_strone(a, wczytaj_panel(a)),
                 'obserwuj': obserwuj_strone, 'zapisuj': zapisuj, 'panel': panel,
                 'yaml': yaml_strony}
    przez_modbus = {'sprawdz': sprawdz, 'skanuj': skanuj, 'dopasuj': dopasuj, 'czytaj': czytaj,
                    'obserwuj': obserwuj, 'yaml': yaml_ha}

    try:
        wykonanie = (przez_www if przez_strone else przez_modbus).get(argumenty.polecenie)
        if wykonanie is None:
            raise SystemExit(f'Polecenie „{argumenty.polecenie}" nie działa z tym rodzajem adresu.')
        wykonanie(argumenty)
    except OSError as powod:
        print(f'\nNie udało się: {powod}')
        print('\nCo sprawdzić:')
        # Podpowiedzi muszą pasować do drogi, którą szliśmy — rada o Modbusie
        # przy czytaniu strony WWW tylko myli.
        if not przez_strone:
            print('  • czy Modbus jest odblokowany w pompie — robi to serwis ACOND-a,')
        else:
            print('  • czy ten sam adres otwiera się w przeglądarce na tym komputerze,')
        print('  • czy to właściwy adres (ten z sieci domowej, nie serwisowej),')
        print('  • czy komputer jest w tej samej sieci co pompa.')
        sys.exit(1)


PLIK_LOGU = os.path.join(KATALOG, 'panel.log')


def _dziennik_zamiast_konsoli():
    """Pod `pythonw.exe` nie ma konsoli — bez tego pierwszy `print` zabija panel.

    Windows uruchamia program bez okna właśnie przez `pythonw.exe`, a ten
    ustawia `sys.stdout` na None. Każdy `print` leci wtedy wyjątkiem i panel
    kończy się, zanim cokolwiek pokaże. Przekierowujemy wyjście do pliku —
    przy okazji jest gdzie zajrzeć, gdy coś nie wstanie."""
    if sys.stdout is not None and sys.stderr is not None:
        return
    try:
        dziennik = open(PLIK_LOGU, 'a', encoding='utf-8', errors='replace', buffering=1)
    except OSError:
        dziennik = open(os.devnull, 'w', encoding='utf-8')
    if sys.stdout is None:
        sys.stdout = dziennik
    if sys.stderr is None:
        sys.stderr = dziennik
    print(f'\n=== {datetime.now():%Y-%m-%d %H:%M:%S}  start bez konsoli ===', flush=True)


if __name__ == '__main__':
    _dziennik_zamiast_konsoli()
    try:
        main()
    except KeyboardInterrupt:
        pass
    except BrokenPipeError:                 # np. „| head"
        os._exit(0)
