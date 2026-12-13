@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo.
echo  ===== CUTWAVE - crea clip =====
echo.
set /p LINK=Link del video (Twitch, YouTube o Kick):
set /p NOME=Nome dello streamer:
set /p NUM=Quante clip? (invio = 5):
if "%NUM%"=="" set NUM=5
echo.
echo  Per chi sono le clip?
echo   1 = cliente (nessun logo)
echo   2 = campagna in inglese (Content Rewards)
echo   3 = il mio canale
set /p TIPO=Scegli 1, 2 o 3:
echo.

if "%TIPO%"=="1" python clipper.py "%LINK%" --streamer "%NOME%" --badge "" --clip %NUM%
if "%TIPO%"=="2" python clipper.py "%LINK%" --streamer "%NOME%" --badge "" --lingua en --clip %NUM%
if "%TIPO%"=="3" python clipper.py "%LINK%" --streamer "%NOME%" --badge "CUTWAVE" --clip %NUM%

echo.
echo  Fatto! Le clip sono nella cartella "output".
echo  Controlla facecam-anteprima.jpg: se il riquadro verde e' sbagliato
echo  rilancia a mano con  --faccia x,y,larghezza,altezza
pause
