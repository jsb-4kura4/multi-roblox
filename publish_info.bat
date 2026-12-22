@echo off
cd /d "%~dp0"
echo === Publish the source code and description to GitHub ===
echo Uploaded: the source code, build scripts, icons and the "github" folder.
echo Never uploaded: the data folder (your logins), settings and built exe files.
echo.
set "GH=gh"
where gh >nul 2>nul && goto have_gh
if exist "%ProgramFiles%\GitHub CLI\gh.exe" (set "GH=%ProgramFiles%\GitHub CLI\gh.exe" & goto have_gh)
echo GitHub CLI not found. Run publish_update.bat once first.
goto failed
:have_gh
set "GIT=git"
where git >nul 2>nul && goto have_git
if exist "%ProgramFiles%\Git\cmd\git.exe" (set "GIT=%ProgramFiles%\Git\cmd\git.exe" & goto have_git)
echo Git not found. Install it from https://git-scm.com and try again.
goto failed
:have_git
"%GH%" auth status >nul 2>nul || "%GH%" auth login --web --git-protocol https
"%GH%" auth status >nul 2>nul || goto failed
for /f "usebackq delims=" %%u in (`"%GH%" api user --jq .login`) do set "LOGIN=%%u"
if not defined LOGIN goto failed
for /f "usebackq delims=" %%r in (`py tools.py repo %LOGIN%`) do set "REPO=%%r"
set "WORK=%TEMP%\multi-roblox-info"
if exist "%WORK%" rmdir /s /q "%WORK%"
"%GIT%" clone "https://github.com/%REPO%.git" "%WORK%"
if errorlevel 1 goto failed
xcopy /e /i /y /h "github" "%WORK%" >nul
if exist "%WORK%\LICENSE.md" del "%WORK%\LICENSE.md"
for %%f in (MultiRoblox.pyw MultiRoblox.iss MultiRoblox.ico tools.py build_exe.bat build_installer.bat publish_update.bat publish_info.bat) do copy /y "%%f" "%WORK%\" >nul
xcopy /e /i /y "wizard" "%WORK%\wizard" >nul
cd /d "%WORK%"
"%GIT%" config user.name "%LOGIN%"
"%GIT%" config user.email "%LOGIN%@users.noreply.github.com"
"%GIT%" add -A
"%GIT%" commit -m "Update source and description" >nul
"%GIT%" push
if errorlevel 1 goto failed
cd /d "%~dp0"
rmdir /s /q "%WORK%"
echo.
echo PUBLISHED: https://github.com/%REPO%
pause
exit /b 0
:failed
echo.
echo FAILED. Take a screenshot of this window.
pause
exit /b 1
