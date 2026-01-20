@echo off
REM Nocturne Tasks Setup Script for Windows

echo ==========================================
echo Nocturne Tasks - Setup
echo ==========================================

REM Create virtual environment
echo.
echo Creating virtual environment...
python -m venv .venv

REM Activate virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat

REM Upgrade pip
echo.
echo Upgrading pip...
python -m pip install --upgrade pip

REM Install requirements
echo.
echo Installing dependencies...
pip install -r requirements.txt

REM Create .env if it doesn't exist
if not exist .env (
    echo.
    echo Creating .env file...
    (
        echo # Google OAuth
        echo GOOGLE_CLIENT_ID=your_google_client_id
        echo GOOGLE_CLIENT_SECRET=your_google_client_secret
        echo GOOGLE_REDIRECT_URI=http://localhost:8000/api/auth/google/callback
        echo.
        echo # Discord OAuth
        echo DISCORD_CLIENT_ID=your_discord_client_id
        echo DISCORD_CLIENT_SECRET=your_discord_client_secret
        echo DISCORD_REDIRECT_URI=http://localhost:8000/api/auth/discord/callback
        echo.
        echo # JWT
        echo SECRET_KEY=nocturne-secret-key-change-in-prod
    ) > .env
    echo .env file created. Please add your OAuth credentials.
)

echo.
echo ==========================================
echo Setup Complete!
echo ==========================================
echo.
echo Next steps:
echo 1. Add your OAuth credentials to the .env file
echo 2. Run: uvicorn app.main:app --reload --port 8000
echo 3. Visit: http://localhost:8000
echo.
pause
