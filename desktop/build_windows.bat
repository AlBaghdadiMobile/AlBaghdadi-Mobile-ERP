@echo off
setlocal EnableExtensions
cd /d "%~dp0\.."
echo ========================================================
echo معرض البغدادي - تجهيز نسخة Windows EXE
echo ========================================================
where py >nul 2>nul
if errorlevel 1 (echo [ERROR] Python Launcher is missing.& exit /b 1)
py -3.12 -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3,12) else 1)"
if errorlevel 1 (echo [ERROR] Python 3.12 is required.& exit /b 1)
powershell -NoProfile -ExecutionPolicy Bypass -File tools\prepare_prerequisites.ps1
if errorlevel 1 exit /b 1
if not exist ".venv-desktop\Scripts\python.exe" py -3.12 -m venv .venv-desktop
call ".venv-desktop\Scripts\activate.bat"
python -m pip install --upgrade pip
python -m pip install -r desktop\requirements-windows.txt
if errorlevel 1 exit /b 1
python -c "import shutil; shutil.make_archive('frontend_bundle','zip','frontend/dist')"
if errorlevel 1 exit /b 1
python -m PyInstaller --clean --noconfirm desktop\BaghdadiMobileERP.spec
if errorlevel 1 exit /b 1
set "BAGHDADI_DESKTOP_SMOKE_TEST=1"
set "BAGHDADI_SMOKE_PORT=18080"
set "BAGHDADI_DATA_DIR=%TEMP%\Baghdadi-Smoke-Test-%RANDOM%"
"dist\BaghdadiMobileERP\BaghdadiMobileERP.exe"
set "SMOKE_EXIT=%ERRORLEVEL%"
set "BAGHDADI_DESKTOP_SMOKE_TEST="
set "BAGHDADI_SMOKE_PORT="
set "BAGHDADI_DATA_DIR="
if not "%SMOKE_EXIT%"=="0" (echo [ERROR] EXE smoke test failed with exit code %SMOKE_EXIT%.& exit /b 1)
if not exist "dist\installer" mkdir "dist\installer"
"%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" installer\BaghdadiSetup.iss
if errorlevel 1 (echo [WARN] Inno Setup not found or installer build failed. EXE folder is already available.& exit /b 2)
echo [OK] EXE and Setup completed.
