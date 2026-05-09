@echo off
echo =====================================================
echo   AI Style Transfer — First Time Setup (Windows)
echo =====================================================
echo.
echo This will:
echo  1. Create Python virtual environment
echo  2. Install PyTorch CPU + all dependencies
echo  3. Install React frontend packages
echo  4. Download pretrained model weights
echo  5. Initialize style image library
echo.
echo Estimated time: 10-20 minutes (PyTorch is ~200MB)
echo.
pause

REM ── Step 1: Virtual Environment ─────────────
echo.
echo [1/5] Creating Python virtual environment...
python -m venv venv
call venv\Scripts\activate.bat

REM ── Step 2: Install PyTorch CPU ─────────────
echo.
echo [2/5] Installing PyTorch (CPU version)...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu

REM ── Step 3: Install other packages ──────────
echo.
echo [3/5] Installing other Python packages...
pip install fastapi==0.111.0 uvicorn[standard]==0.29.0 python-multipart==0.0.9 aiofiles==23.2.1
pip install Pillow==10.3.0 numpy==1.26.4 scipy==1.13.0
pip install requests==2.31.0 python-dotenv==1.0.1 pydantic==2.7.1

REM ── Step 4: Frontend packages ───────────────
echo.
echo [4/5] Installing React frontend packages...
cd frontend
call npm install
cd ..

REM ── Step 5: Download model weights ──────────
echo.
echo [5/5] Downloading pretrained model weights (~80MB)...
mkdir backend\models 2>nul
curl -L "https://github.com/naoto0804/pytorch-AdaIN/raw/master/models/decoder.pth" -o backend\models\decoder.pth --progress-bar

if %errorlevel% neq 0 (
    echo.
    echo WARNING: Automatic download failed.
    echo Manually download decoder.pth from:
    echo https://github.com/naoto0804/pytorch-AdaIN/blob/master/models/decoder.pth
    echo and save to: backend\models\decoder.pth
)

echo.
echo =====================================================
echo   Setup Complete!
echo   Run START_APP.bat to launch the application
echo =====================================================
pause
