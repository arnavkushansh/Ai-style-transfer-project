# AI Photo Style Transfer — Windows CPU Setup Guide

## Your System: Windows + Intel UHD (CPU Mode)

---

## STEP 1 — Install Prerequisites

### 1A. Install Python 3.10
1. Go to https://www.python.org/downloads/release/python-31011/
2. Download "Windows installer (64-bit)"
3. ✅ CHECK "Add Python to PATH" during install
4. Open Command Prompt → type: `python --version` → should show 3.10.x

### 1B. Install Node.js
1. Go to https://nodejs.org
2. Download LTS version (20.x)
3. Install with defaults
4. Open Command Prompt → type: `node --version` → should show v20.x

### 1C. Install Git
1. Go to https://git-scm.com/download/win
2. Install with defaults

### 1D. Install Redis (Windows)
1. Download: https://github.com/microsoftarchive/redis/releases/download/win-3.0.504/Redis-x64-3.0.504.msi
2. Install with defaults
3. Redis will run as a Windows service automatically

---

## STEP 2 — Create Project & Virtual Environment

Open Command Prompt (cmd) and run:

```cmd
cd C:\Users\YourName\Desktop
mkdir style-transfer-app
cd style-transfer-app
python -m venv venv
venv\Scripts\activate
```

You should see `(venv)` in your prompt now.

---

## STEP 3 — Install Python Packages (CPU optimized)

```cmd
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install fastapi uvicorn[standard]
pip install python-multipart aiofiles
pip install Pillow numpy scipy
pip install celery redis
pip install python-dotenv
pip install requests
```

⏳ This will take 5-10 minutes. PyTorch CPU is ~200MB.

---

## STEP 4 — Download Pretrained Model Weights

```cmd
mkdir models
curl -L "https://github.com/naoto0804/pytorch-AdaIN/raw/master/models/decoder.pth" -o models/decoder.pth
```

If curl fails, manually download from:
https://github.com/naoto0804/pytorch-AdaIN/blob/master/models/decoder.pth
and save to `models/decoder.pth`

---

## STEP 5 — Setup Frontend

```cmd
cd C:\Users\YourName\Desktop\style-transfer-app
npx create-react-app frontend
cd frontend
npm install axios framer-motion react-dropzone react-compare-slider
cd ..
```

---

## STEP 6 — Copy Project Files

Copy all the files from this project into the correct folders:
- `backend/` folder → copy all backend Python files
- `frontend/src/` folder → copy all React files

---

## STEP 7 — Run the App

Open 2 Command Prompt windows:

**Window 1 — Backend:**
```cmd
cd C:\Users\YourName\Desktop\style-transfer-app
venv\Scripts\activate
cd backend
uvicorn main:app --reload --port 8000
```

**Window 2 — Frontend:**
```cmd
cd C:\Users\YourName\Desktop\style-transfer-app\frontend
npm start
```

Open browser: http://localhost:3000

---

## CPU Performance Tips
- Images are auto-resized to 512px for speed
- CPU inference takes ~5-15 seconds per image (normal!)
- Use smaller images (under 1MB) for faster results
- Intel UHD can still run this fine — just needs patience
