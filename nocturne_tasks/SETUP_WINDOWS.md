# Windows Setup Guide for Nocturne Tasks

## Step 1: Install Python

### Option A: Download from python.org (Recommended)

1. Go to https://www.python.org/downloads/
2. Click **Download Python 3.12** (or latest 3.x version)
3. Run the installer
4. ✅ **IMPORTANT**: Check the box **"Add Python to PATH"**
5. Click **Install Now**
6. Wait for completion, then click **Disable path length limit** (if prompted)

### Option B: Use Microsoft Store

1. Open Microsoft Store
2. Search for "Python 3.12"
3. Click **Install**
4. Wait for completion

### Option C: Use Chocolatey (if installed)

```powershell
choco install python
```

## Step 2: Verify Python Installation

Open PowerShell and run:

```powershell
python --version
pip --version
```

You should see version numbers. If not, **restart PowerShell** or **restart your computer**.

## Step 3: Set Up the Project

Once Python is confirmed working, run:

```powershell
cd "c:\Users\sukan\Desktop\desktop apps\discord\nocturne_tasks"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -r requirements.txt
```

## Step 4: Run the Backend

```powershell
uvicorn app.main:app --reload --port 8000
```

You should see output like:
```
INFO:     Uvicorn running on http://127.0.0.1:8000
```

## Step 5: Open the App

- Go to **http://localhost:8000** in your browser
- Or open `frontend/index.html` directly

## Troubleshooting

**"python: The term 'python' is not recognized"**
- Python not in PATH. Reinstall and check "Add Python to PATH"
- Or restart PowerShell/computer

**"venv command not found"**
- Try: `python -m venv .venv` (with `-m` flag)

**"pip install fails"**
- Try: `pip install --upgrade pip` first
- Then: `pip install -r requirements.txt`

**Port 8000 already in use**
- Use: `uvicorn app.main:app --reload --port 8001`

---

Once Python is installed, come back and run the setup commands above!
