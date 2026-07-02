@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==================================================
echo    Aliwanchi Vocal Isolator - Kurulum
echo    made by uritchan
echo ==================================================
echo.

REM --- Python 3.11 bul (py launcher tercih, sonra python) ---
set "PYCMD="
py -3.11 --version >nul 2>&1 && set "PYCMD=py -3.11"
if not defined PYCMD ( python --version >nul 2>&1 && set "PYCMD=python" )

if not defined PYCMD (
    echo [HATA] Python bulunamadi.
    echo        Python 3.11 kurun: https://www.python.org/downloads/release/python-3119/
    echo        Kurarken "Add Python to PATH" kutusunu ISARETLEYIN.
    echo.
    pause
    exit /b 1
)
echo Python bulundu:
%PYCMD% --version
echo.

REM --- Sanal ortam ---
if not exist "venv\Scripts\python.exe" (
    echo [1/3] Sanal ortam olusturuluyor...
    %PYCMD% -m venv venv
    if errorlevel 1 (
        echo [HATA] venv olusturulamadi.
        pause
        exit /b 1
    )
) else (
    echo [1/3] Sanal ortam zaten var, atlaniyor.
)
echo.

REM --- Bagimliliklar (torch bu adimda CPU olarak gelir) ---
echo [2/3] Bagimliliklar kuruluyor... (birkac dakika surebilir)
venv\Scripts\python -m pip install --upgrade pip
venv\Scripts\pip install -r requirements.txt
if errorlevel 1 (
    echo [HATA] Bagimlilik kurulumu basarisiz oldu.
    pause
    exit /b 1
)
echo.

REM --- GPU tespiti: NVIDIA varsa CUDA torch, yoksa CPU ---
echo [3/3] Donanim kontrol ediliyor...
nvidia-smi >nul 2>&1
if not errorlevel 1 (
    echo        NVIDIA GPU bulundu - CUDA torch kuruluyor... (~2.8 GB indirme^)
    venv\Scripts\pip install --force-reinstall torch==2.11.0+cu128 torchaudio==2.11.0+cu128 torchvision==0.26.0+cu128 --index-url https://download.pytorch.org/whl/cu128
    if errorlevel 1 (
        echo        [UYARI] CUDA torch kurulamadi - uygulama CPU modunda calisir.
    )
) else (
    echo        NVIDIA GPU bulunamadi - CPU modunda calisacak (daha yavas^).
    echo        GPU'nuz varsa NVIDIA surucusunu kurup bu scripti tekrar calistirin.
)
echo.

REM --- ffmpeg kontrol (ses okuma icin sart) ---
where ffmpeg >nul 2>&1
if errorlevel 1 (
    echo [UYARI] ffmpeg bulunamadi - ses okuma icin gereklidir.
    echo         Kurulum:  winget install Gyan.FFmpeg
    echo         veya https://ffmpeg.org indirip PATH'e ekleyin.
    echo.
)

echo ==================================================
echo    Kurulum tamamlandi!
echo    Baslatmak icin: "Aliwanchi Vocal Isolator.bat"
echo ==================================================
echo.
pause
