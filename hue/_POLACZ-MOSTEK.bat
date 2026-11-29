@echo off
chcp 65001 >nul
title Parowanie mostka Hue
cd /d "%~dp0"

rem  Na wypadek, gdy mostek dostal nowy adres i panel przestal widziec lampy.
where node >nul 2>&1
if errorlevel 1 (
  echo   Brak Node.js - pobierz wersje LTS z https://nodejs.org
  pause
  exit /b 1
)
echo.
echo   Za chwile NACISNIJ OKRAGLY PRZYCISK NA MOSTKU HUE - masz 60 sekund.
echo.
node hue.mjs polacz
echo.
pause
