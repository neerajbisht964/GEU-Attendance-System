@echo off
setlocal
cd /d "%~dp0"
echo Building AttendIQ for Windows. Python 3.11 or 3.12 must be installed.
where py >nul 2>nul
if errorlevel 1 (
    python -m venv .build-venv
) else (
    py -3 -m venv .build-venv
)
if errorlevel 1 goto failed
call .build-venv\Scripts\activate.bat
python -m pip install -r requirements.txt "pyinstaller>=6,<7"
if errorlevel 1 goto failed
python -m unittest discover -s tests -v
if errorlevel 1 goto failed
python -m PyInstaller --noconfirm --clean --onedir --windowed --name AttendIQ --collect-data cv2 app.py
if errorlevel 1 goto failed
copy /y README.md dist\AttendIQ\README.md >nul
copy /y ATTRIBUTION.md dist\AttendIQ\ATTRIBUTION.md >nul
copy /y WINDOWS_BUILD.md dist\AttendIQ\WINDOWS_BUILD.md >nul
(echo @echo off& echo cd /d "%%~dp0"& echo start "" AttendIQ.exe --demo) > dist\AttendIQ\Start_Demo.bat
echo.
echo Build complete: dist\AttendIQ\AttendIQ.exe
echo Keep the entire dist\AttendIQ folder together, including _internal.
echo Test Start_Demo.bat and the real webcam workflow before distributing.
pause
exit /b 0
:failed
echo.
echo Build failed. Read the error above. No successful build is claimed.
pause
exit /b 1
