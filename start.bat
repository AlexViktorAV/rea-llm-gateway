@echo off
setlocal
cd /d "%~dp0"
rem Fresh installs are not on PATH in this window yet, so add their usual folders.
set "PATH=%PATH%;%ProgramFiles%\Git\cmd;%LocalAppData%\Programs\Git\cmd;%ProgramFiles%\nodejs;%APPDATA%\npm"

where git >nul 2>&1 || call :install Git.Git
where git >nul 2>&1 || goto :fail

call :find_python
if not defined PY call :install Python.Python.3.13
if not defined PY call :find_python
if not defined PY goto :fail

if not exist .venv\Scripts\python.exe %PY% -m venv .venv || goto :fail
.venv\Scripts\python -m pip install -q --disable-pip-version-check -r gateway\requirements.txt || goto :fail

if not exist gateway\tools.done if /i not "%~1"=="tools" call :tools
if /i "%~1"=="tools" (
  call :tools
  .venv\Scripts\python scripts\install_tools.py
  pause
  exit /b
)
where rea >nul 2>&1 && if not exist gateway\tools.json .venv\Scripts\python scripts\install_tools.py

if /i "%~1"=="login" (
  .venv\Scripts\python gateway\login.py
  exit /b
)
if not exist gateway\.env .venv\Scripts\python gateway\login.py
.venv\Scripts\python gateway\gateway.py %*
if errorlevel 1 goto :fail
exit /b 0

:find_python
set "PY="
py -3.13 -c "" >nul 2>&1 && set "PY=py -3.13" && exit /b 0
py -3.12 -c "" >nul 2>&1 && set "PY=py -3.12" && exit /b 0
for %%V in (312 313) do if exist "%LocalAppData%\Programs\Python\Python%%V\python.exe" set PY="%LocalAppData%\Programs\Python\Python%%V\python.exe"
if not defined PY for %%V in (312 313) do if exist "%ProgramFiles%\Python%%V\python.exe" set PY="%ProgramFiles%\Python%%V\python.exe"
exit /b 0

:install
where winget >nul 2>&1 || (echo winget is missing. Install "App Installer" from the Microsoft Store, or install %1 by hand. & exit /b 1)
echo Installing %1 ...
winget install -e --id %1 --accept-package-agreements --accept-source-agreements
exit /b

:tools
choice /c YN /m "Install or update Node.js, REA 7.1.0, OpenCode 1.19.6 and Claude Code"
if errorlevel 2 goto :tools_done
where node >nul 2>&1 || call :install OpenJS.NodeJS.LTS
where node >nul 2>&1 || (echo Node.js not found. Will ask again next time. & exit /b 0)
call npm install -g rea-agents@7.1.0 opencode-ai@1.19.6 || (echo Tool install failed. Will ask again next time. & exit /b 0)
where claude >nul 2>&1 || call npm install -g @anthropic-ai/claude-code || (echo Tool install failed. Will ask again next time. & exit /b 0)
:tools_done
echo done> gateway\tools.done
exit /b 0

:fail
echo Failed. See the messages above. If you just installed something, close this window and run start.bat again.
pause
exit /b 1
