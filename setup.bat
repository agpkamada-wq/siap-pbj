@echo off
echo =========================================
echo SETUP GO-KASIR - Auto Venv
echo =========================================

echo [1/3] Hapus venv lama yang rusak...
rmdir /s /q venv 2>nul

echo [2/3] Bikin venv baru pakai Python di laptop ini...
python -m venv venv
if errorlevel 1 (
    echo GAGAL bikin venv! Pastikan Python sudah terinstall dan ada di PATH
    echo Coba jalankan: py -m venv venv
    pause
    exit /b
)

echo [3/3] Install library dari requirements.txt...
call venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt

echo.
echo =========================================
echo SELESAI!
echo =========================================
echo Untuk menjalankan server:
echo   venv\Scripts\activate
echo   python manage.py runserver
echo.
pause
