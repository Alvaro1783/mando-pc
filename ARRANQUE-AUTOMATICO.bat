@echo off
title Arranque del mando
set "DESTINO=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\mando-pc.cmd"
if exist "%DESTINO%" (
  del "%DESTINO%"
  echo Quitado: el mando ya no se abrira solo al encender el PC.
  goto fin
)
where pyw >nul 2>nul
if %errorlevel%==0 (set "PROGRAMA=pyw -3") else (set "PROGRAMA=pythonw")
> "%DESTINO%" echo @start "" %PROGRAMA% "%~dp0mando.py"
call "%DESTINO%"
echo Listo: el mando se abrira solo, sin ventana, al encender el PC.
echo Para quitarlo, vuelve a abrir este archivo.
:fin
echo.
pause
