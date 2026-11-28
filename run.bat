@echo off
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv || goto failed
)
echo Installing packages. The first run can take a few minutes...
"venv\Scripts\python.exe" -m pip install -r requirements.txt || goto failed
set OPEN_BROWSER=1
echo Starting ExpenseAI at http://127.0.0.1:5000/  (close this window to stop)
"venv\Scripts\python.exe" app.py
pause
exit /b
:failed
echo.
echo Setup failed. Copy the error shown above and share it.
pause
