@echo off
title Conectar el movil
cd /d "%~dp0"
if not exist mando.py goto sin_extraer

py -3 -c "" >nul 2>nul
if not errorlevel 1 goto con_pyw
python -c "" >nul 2>nul
if not errorlevel 1 goto con_pythonw
goto sin_python

:con_pyw
start "" pyw -3 mando.py --conectar
exit /b

:con_pythonw
start "" pythonw mando.py --conectar
exit /b

:sin_extraer
echo Falta el resto del proyecto.
echo Si has abierto este archivo dentro del ZIP, cierra esta ventana,
echo haz clic derecho en el ZIP, elige "Extraer todo" y abrelo desde la carpeta nueva.
echo.
pause
exit /b

:sin_python
echo Falta Python, que es gratis. Descargalo de https://www.python.org/downloads/
echo Al instalarlo, marca la casilla "Add python.exe to PATH" si aparece.
echo Despues, vuelve a abrir este archivo.
echo.
pause
