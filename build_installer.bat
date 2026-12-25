@echo off
cd /d "%~dp0"
if exist dist\MultiRoblox\MultiRoblox.exe goto find
echo Building MultiRoblox.exe...
py -m pip install pyinstaller pywebview==6.2.1 certifi cryptography
if errorlevel 1 goto failed
py -m PyInstaller --noconfirm --clean --onedir --noconsole --name MultiRoblox --icon "%~dp0MultiRoblox.ico" --distpath dist --workpath build --specpath build MultiRoblox.pyw
if errorlevel 1 goto failed
:find
for /f "usebackq delims=" %%v in (`py tools.py version`) do set "VER=%%v"
set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if defined ISCC goto compile
echo Inno Setup (free installer builder) not found. Installing it with winget...
winget install -e --id JRSoftware.InnoSetup --accept-package-agreements --accept-source-agreements
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if not defined ISCC goto failed
:compile
"%ISCC%" "/DAppVer=%VER%" MultiRoblox.iss
if errorlevel 1 goto failed
echo.
echo DONE: Output\MultiRoblox_Setup.exe (version %VER%)
if /i not "%~1"=="nopause" pause
exit /b 0
:failed
echo.
echo FAILED. Take a screenshot of this window.
if /i not "%~1"=="nopause" pause
exit /b 1
