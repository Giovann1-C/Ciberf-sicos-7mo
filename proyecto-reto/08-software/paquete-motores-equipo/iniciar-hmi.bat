@echo off
rem Abre el HMI de las ruedas del AMR (detecta la FRDM sola). El robot debe estar en el aire.
cd /d "%~dp0firmware	ools"
python hmi_ruedas.py %*
if errorlevel 1 pause
