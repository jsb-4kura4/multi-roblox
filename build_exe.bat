@echo off
cd /d "%~dp0"
echo Installing PyInstaller and pywebview...
py -m pip install pyinstaller pywebview==6.2.1 certifi cryptography
if errorlevel 1 goto failed
echo Building MultiRoblox (folder build)...
if exist dist rmdir /s /q dist
py -m PyInstaller --noconfirm --clean --onedir --noconsole --name MultiRoblox --icon "%~dp0MultiRoblox.ico" --distpath dist --workpath build --specpath build MultiRoblox.pyw
if errorlevel 1 goto failed
echo.
echo DONE: the app is in dist\MultiRoblox (MultiRoblox.exe + _internal).
pause
exit /b 0
:failed
echo.
echo BUILD FAILED. Take a screenshot of this window.
pause
exit /b 1
