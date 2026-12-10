@echo off
rem Compila POAL.exe (app v4) en Windows. Doble clic desde la carpeta del kit.
rem Necesita internet la primera vez (instala uv, Python 3.14 y las librerias de la app).
setlocal
cd /d "%~dp0\.."
set "PATH=%USERPROFILE%\.local\bin;%PATH%"

where uv >nul 2>nul
if errorlevel 1 (
  echo [1/5] Instalando uv...
  powershell -NoProfile -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex" || goto :error
)

echo [2/5] Creando entorno con Python 3.14...
if exist .venv-exe rmdir /s /q .venv-exe
uv venv -q -p 3.14 .venv-exe || goto :error
uv pip install -q -p .venv-exe\Scripts\python.exe streamlit==1.52.0 pandas==2.3.3 plotly==6.5.0 pyarrow==22.0.0 scipy==1.17.0 numpy==2.4.6 pyinstaller==6.22.3 || goto :error

echo [3/5] Compilando con PyInstaller (tarda unos minutos)...
.venv-exe\Scripts\pyinstaller.exe --noconfirm --log-level WARN --distpath dist-exe --workpath build-exe empaquetado\poal_app.spec || goto :error
copy /y empaquetado\LEEME.txt dist-exe\POAL\LEEME.txt >nul

echo [4/5] Comprimiendo POAL_app_v4.zip...
if exist POAL_app_v4.zip del POAL_app_v4.zip
powershell -NoProfile -c "Compress-Archive -Path dist-exe\POAL -DestinationPath POAL_app_v4.zip" || goto :error

echo [5/5] Enviando el zip al PC (si el receptor esta corriendo) y abriendo la app...
curl -s -f -T POAL_app_v4.zip http://192.168.122.1:8765/POAL_app_v4.zip && echo Zip enviado al PC.
start "" dist-exe\POAL\POAL.exe
echo.
echo LISTO. El exe esta en %CD%\dist-exe\POAL\POAL.exe y el zip en %CD%\POAL_app_v4.zip
pause
exit /b 0

:error
echo.
echo ERROR: la compilacion fallo. Copia lo que sale arriba y avisale al equipo.
pause
exit /b 1
