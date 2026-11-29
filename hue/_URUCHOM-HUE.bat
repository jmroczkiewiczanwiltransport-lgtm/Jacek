@echo off
chcp 65001 >nul
title Panel Hue
cd /d "%~dp0"

rem  Jeden dwuklik zamiast wpisywania polecen w czarnym oknie. Okno nie znika
rem  po bledzie - "nie odpala sie" bez komunikatu niczego nie mowi.

where node >nul 2>&1
if errorlevel 1 goto brak_node

rem  Bez sparowania panel wstaje, ale nie widzi zadnej lampy.
if not exist "%USERPROFILE%\.hue-most.json" (
  echo.
  echo   Mostek Hue nie jest jeszcze sparowany z tym komputerem.
  echo   Za chwile NACISNIJ OKRAGLY PRZYCISK NA MOSTKU - masz 60 sekund.
  echo.
  node hue.mjs polacz
  if errorlevel 1 goto blad
)

echo.
echo   Panel Hue - to okno zostaw otwarte. Zamkniecie wylacza panel.
echo   Na komputerze:  http://localhost:8123
echo   Adres dla telefonu pokaze sie ponizej.
echo.
node hue.mjs panel --w-sieci
goto blad

:brak_node
echo.
echo   Na tym komputerze nie ma Node.js - panel Hue go potrzebuje.
echo   Pobierz wersje LTS z  https://nodejs.org  i zainstaluj (Dalej, Dalej...).
echo   Potem uruchom ten plik jeszcze raz.
echo.
pause
exit /b 1

:blad
echo.
echo   Panel Hue sie zatrzymal. Jesli wyzej jest komunikat o bledzie -
echo   zrob zdjecie tego okna i wyslij.
echo.
pause
exit /b 1
