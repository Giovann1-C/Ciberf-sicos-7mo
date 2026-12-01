@echo off
rem Revisa el montaje SIN mover motores.
cd /d "%~dp0firmware	ools"
python diagnostico_solo_lectura.py %*
pause
