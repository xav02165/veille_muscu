@echo off
setlocal
cd /d "C:\Users\xavdx\veille_muscu"
if not exist "logs" mkdir "logs"

set "LOG=logs\veille_%date:~6,4%-%date:~3,2%-%date:~0,2%.log"
echo === Veille Muscu - %date% %time% ===>> "%LOG%"

call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo Erreur : impossible d'activer .venv >> "%LOG%"
    pause
    exit /b 1
)

python manage.py tester_collecte --jours 30 >> "%LOG%" 2>&1
python manage.py tester_resume --limite 10 >> "%LOG%" 2>&1

echo Termine. Log : %LOG%
timeout /t 8
endlocal