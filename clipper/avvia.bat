@echo off
REM Doppio clic: chiede il link e crea gli Shorts nella cartella "output"
set /p LINK=Incolla il link del video (YouTube o Twitch) e premi Invio: 
set /p NOME=Nome dello streamer (es. Tumblurr): 
python clipper.py "%LINK%" --streamer "%NOME%" --clip 5
pause
