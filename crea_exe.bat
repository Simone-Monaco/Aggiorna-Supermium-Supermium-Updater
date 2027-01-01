@echo off
cd /d "%~dp0"
py -3.8 -m pip install pyinstaller==5.13.2
if errorlevel 1 goto errore
py -3.8 -m PyInstaller --noconfirm --onefile --noconsole ^
  --name AggiornaSupermium ^
  --hidden-import centro ^
  --icon=supermium_hd.ico ^
  --add-data "centro.py;." ^
  --add-data "supermium.png;." ^
  --add-data "supermium.ico;." ^
  --add-data "supermium_hd.ico;." ^
  aggiorna_supermium.pyw
if errorlevel 1 goto errore
echo.
echo Fatto: il programma si trova nella cartella "dist".
pause
exit /b 0
:errore
echo.
echo Qualcosa non ha funzionato: copia il messaggio di errore qui sopra.
pause
exit /b 1