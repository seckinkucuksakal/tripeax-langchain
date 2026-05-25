@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Sanal ortam olusturuluyor...
    python -m venv .venv
    call .venv\Scripts\activate
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate
)

if not exist ".env" (
    copy .env.example .env
    echo .env olusturuldu. Gerekli degerleri duzenleyin.
)

echo.
echo Sunucu: http://localhost:8000
echo Gelistirme arayuzu icin .env icinde DEBUG=true olmali.
echo Durdurmak icin Ctrl+C
echo.
python run.py
