@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv 2>nul || python -m venv .venv
)

call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r requirements-build.txt
if errorlevel 1 (
    echo.
    echo [IDPhoto] Build dependency installation failed. Please check the error above.
    pause
    exit /b 1
)

python -m PyInstaller ^
    --noconfirm ^
    --clean ^
    --onefile ^
    --windowed ^
    --name IDPhoto ^
    --paths "%CD%\src" ^
    --collect-all rembg ^
    --collect-all cv2 ^
    "src\idphoto\app.py"

echo.
echo Build finished: dist\IDPhoto.exe
pause
endlocal
