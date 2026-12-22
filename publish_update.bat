@echo off
cd /d "%~dp0"
echo === Publish a Multi Roblox update ===
echo.
set "GH=gh"
where gh >nul 2>nul && goto have_gh
if exist "%ProgramFiles%\GitHub CLI\gh.exe" (set "GH=%ProgramFiles%\GitHub CLI\gh.exe" & goto have_gh)
echo Installing GitHub CLI with winget...
winget install -e --id GitHub.cli --accept-package-agreements --accept-source-agreements
set "GH=%ProgramFiles%\GitHub CLI\gh.exe"
if not exist "%GH%" goto failed
:have_gh
"%GH%" auth status >nul 2>nul || "%GH%" auth login --web --git-protocol https
"%GH%" auth status >nul 2>nul || goto failed
for /f "usebackq delims=" %%u in (`"%GH%" api user --jq .login`) do set "LOGIN=%%u"
if not defined LOGIN goto failed
for /f "usebackq delims=" %%r in (`py tools.py repo %LOGIN%`) do set "REPO=%%r"
"%GH%" repo view %REPO% >nul 2>nul || "%GH%" repo create %REPO% --public --description "Multi Roblox releases"
for /f "usebackq delims=" %%v in (`py tools.py version`) do set "VER=%%v"
"%GH%" release view v%VER% --repo %REPO% >nul 2>nul && for /f "usebackq delims=" %%v in (`py tools.py bump`) do set "VER=%%v"
echo Repository: %REPO%
echo New version: %VER%
echo.
set "NOTES="
set /p "NOTES=What changed (one line, Enter to skip): "
if exist MultiRoblox.exe del MultiRoblox.exe
if exist dist rmdir /s /q dist
if exist build rmdir /s /q build
if exist Output rmdir /s /q Output
call build_installer.bat nopause
if errorlevel 1 goto failed
py tools.py notes "%NOTES%" Output\MultiRoblox_Setup.exe
rem a release needs at least one commit: add a README to an empty repository
"%GH%" api -X PUT repos/%REPO%/contents/README.md -f message="Initial commit" -f content=TXVsdGkgUm9ibG94IHJlbGVhc2VzLgo= >nul 2>nul
"%GH%" release create v%VER% "Output\MultiRoblox_Setup.exe" --repo %REPO% --title "Multi Roblox %VER%" --notes-file notes.md
if errorlevel 1 goto failed
del notes.md
echo.
echo PUBLISHED version %VER%. Everyone with Multi Roblox will see the Update button.
pause
exit /b 0
:failed
echo.
echo FAILED. Take a screenshot of this window.
pause
exit /b 1
