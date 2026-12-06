@echo off
REM ==========================================================================
REM  Talk that Talk - Sprach-App: lokale Testumgebung einrichten und starten
REM
REM  Einfach doppelklicken. Beim ersten Mal:
REM    1. laedt das kleine Werkzeug "uv" (von github.com/astral-sh/uv)
REM    2. laedt damit ein EIGENES Python 3.12 in den Ordner "_testumgebung"
REM    3. installiert die Bausteine aus requirements.txt
REM    4. prueft kurz alle Bausteine und startet die App
REM  Ab dem zweiten Mal startet die App sofort.
REM
REM  Alles bleibt im Unterordner "_testumgebung". Dein installiertes Python 3.14
REM  wird weder benutzt noch veraendert. Keine Admin-Rechte noetig.
REM  Alles entfernen: einfach den Ordner "_testumgebung" loeschen.
REM ==========================================================================
setlocal EnableExtensions
chcp 65001 >nul
title Talk that Talk - Sprach-App (Testumgebung)
cd /d "%~dp0"

REM --- Pfade: alles im eigenen Unterordner -----------------------------------
set "BASIS=%~dp0_testumgebung"
set "UVDIR=%BASIS%\uv"
set "UV=%UVDIR%\uv.exe"
set "VENV=%BASIS%\venv"
set "PY=%VENV%\Scripts\python.exe"

REM uv soll Python und Zwischenspeicher NUR hier ablegen
set "UV_PYTHON_INSTALL_DIR=%BASIS%\python"
set "UV_CACHE_DIR=%BASIS%\cache"
set "UV_NO_CONFIG=1"

REM Einstellungen eines anderen Pythons duerfen nicht dazwischenfunken
set "PYTHONHOME="
set "PYTHONPATH="
set "VIRTUAL_ENV="
set "PYTHONUTF8=1"

echo.
echo  ===============================================
echo   Talk that Talk - Sprach-App  (lokaler Test)
echo  ===============================================
echo.

if exist "ttt_companion.py" goto schritt1
echo  FEHLER: Diese Datei muss im Ordner "CompanionApp" liegen,
echo  direkt neben "ttt_companion.py". Bitte die ZIP komplett entpacken.
goto ende_fehler

REM --- Schritt 1: Werkzeug uv holen ------------------------------------------
:schritt1
if exist "%UV%" goto schritt2
echo  [1/4] Lade das Hilfswerkzeug "uv" herunter ...
if not exist "%UVDIR%" mkdir "%UVDIR%"
powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-pc-windows-msvc.zip' -OutFile (Join-Path $env:UVDIR 'uv.zip'); Expand-Archive -Force (Join-Path $env:UVDIR 'uv.zip') $env:UVDIR; Remove-Item (Join-Path $env:UVDIR 'uv.zip')"
if errorlevel 1 goto fehler_download
REM Falls uv.exe in einem Unterordner gelandet ist: dorthin kopieren, wo wir sie erwarten
if exist "%UV%" goto schritt2
for /r "%UVDIR%" %%F in (uv.exe) do if exist "%%F" copy /y "%%F" "%UV%" >nul
if not exist "%UV%" goto fehler_download

REM --- Schritt 2: eigenes Python 3.12 + Umgebung -----------------------------
:schritt2
if not exist "%PY%" goto venv_neu
REM Vorhandene Umgebung pruefen: ist es wirklich Python 3.12?
"%PY%" -c "import sys; sys.exit(0 if sys.version_info[:2]==(3,12) else 1)" >nul 2>&1
if not errorlevel 1 goto schritt3
echo  Die vorhandene Testumgebung ist beschaedigt - baue sie neu ...
rmdir /s /q "%VENV%"
if exist "%BASIS%\installiert.txt" del "%BASIS%\installiert.txt"

:venv_neu
echo  [2/4] Richte ein eigenes Python 3.12 ein - beim ersten Mal ca. 1 Minute ...
"%UV%" venv --python 3.12 --python-preference only-managed "%VENV%"
if errorlevel 1 goto fehler_python
if exist "%BASIS%\installiert.txt" del "%BASIS%\installiert.txt"

REM --- Schritt 3: Bausteine installieren (nur wenn noetig) -------------------
:schritt3
fc /b "requirements.txt" "%BASIS%\installiert.txt" >nul 2>&1
if not errorlevel 1 goto schritt4
echo  [3/4] Installiere die Bausteine - beim ersten Mal 1 bis 3 Minuten ...
"%UV%" pip install --python "%PY%" -r requirements.txt
if errorlevel 1 goto fehler_pakete
copy /y "requirements.txt" "%BASIS%\installiert.txt" >nul

REM --- Schritt 4: kurzer Selbsttest, dann starten ----------------------------
:schritt4
echo  [4/4] Pruefe die Bausteine ...
"%PY%" ttt_companion.py --selftest "%BASIS%\selbsttest.txt"
if errorlevel 1 goto selbsttest_warnung
echo        Alles in Ordnung.
goto starten

:selbsttest_warnung
echo.
echo  HINWEIS: Nicht alle Bausteine sind bereit. Die Zeilen mit FAIL zeigen,
echo  was fehlt. Die App startet trotzdem - schick mir diese Zeilen bitte:
echo  ---------------------------------------------------------------
type "%BASIS%\selbsttest.txt"
echo  ---------------------------------------------------------------
echo.

:starten
echo.
echo  Die Sprach-App startet jetzt.
echo  Dieses schwarze Fenster bitte OFFEN lassen - es zeigt Fehlermeldungen
echo  an, falls etwas schiefgeht. Es schliesst sich mit der App.
echo.
"%PY%" ttt_companion.py
if errorlevel 1 goto app_fehler
exit /b 0

REM --- Fehlermeldungen ---------------------------------------------------------
:app_fehler
echo.
echo  Die App wurde mit einem Fehler beendet. Bitte mach einen Screenshot
echo  von diesem Fenster und schick ihn mir.
goto ende_fehler

:fehler_download
echo.
echo  FEHLER: "uv" konnte nicht heruntergeladen werden.
echo  - Besteht eine Internetverbindung?
echo  - Blockiert der Virenscanner den Download? Dann kurz erlauben.
echo  Danach diese Datei einfach nochmal doppelklicken.
goto ende_fehler

:fehler_python
echo.
echo  FEHLER: Python 3.12 konnte nicht eingerichtet werden.
echo  Internetverbindung pruefen und diese Datei nochmal doppelklicken.
echo  Hilft das nicht: Ordner "_testumgebung" loeschen und erneut starten.
goto ende_fehler

:fehler_pakete
echo.
echo  FEHLER: Die Bausteine konnten nicht installiert werden.
echo  Bitte mach einen Screenshot von den roten/letzten Zeilen oben
echo  und schick ihn mir. Erneuter Versuch: diese Datei nochmal starten.
goto ende_fehler

:ende_fehler
echo.
pause
exit /b 1
