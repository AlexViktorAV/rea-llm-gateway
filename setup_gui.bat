@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"
title ai-gateway Launcher

:main_menu
cls
echo ============================================================
echo   ai-gateway
echo ============================================================
echo.
echo   1. Run all steps (setup -^> auth -^> dry-run -^> start)
echo   2. Advanced settings (fine control)
echo   0. Exit
echo.
set /p "MCHOICE=Pick an option [0-2]: "

if "%MCHOICE%"=="1" goto run_all
if "%MCHOICE%"=="2" goto advanced_menu
if "%MCHOICE%"=="0" exit /b 0
goto main_menu

:advanced_menu
cls
echo ============================================================
echo   ai-gateway - Advanced Settings
echo ============================================================
echo.
echo   1. Check Git ^& Python + create .venv ^& install deps
echo   2. Auth ^& OAuth Dashboard (Claude, DeepSeek, Gemini)
echo   3. Gateway ^& Handoff settings (HANDOFF_EVERY, PUSH, REA_MCP)
echo   4. Dry-run check (validate config without starting server)
echo   5. Start gateway (Normal or --no-check)
echo   6. Plugins ^& Tools (REA plugin, install/repair, doctor)
echo   0. Back
echo.
set /p "CHOICE=Pick an option [0-6]: "

if "%CHOICE%"=="1" goto step_env
if "%CHOICE%"=="2" goto step_auth
if "%CHOICE%"=="3" goto step_settings
if "%CHOICE%"=="4" goto step_dryrun
if "%CHOICE%"=="5" goto step_start
if "%CHOICE%"=="6" goto plugins_menu
if "%CHOICE%"=="0" goto main_menu
goto advanced_menu

:plugins_menu
cls
echo ============================================================
echo   ai-gateway - Plugins ^& Tools
echo ============================================================
echo.
echo   1. Install / repair REA ^& native tools (JDK, Ghidra, JADX)
echo   2. Run rea doctor
echo   3. Toggle REA_MCP in gateway/.env (on/off)
echo   0. Back
echo.
set /p "PCHOICE=Pick an option [0-3]: "

if "%PCHOICE%"=="1" (
  call :ensure_venv
  .venv\Scripts\python scripts\install_tools.py
  echo done> gateway\tools.done
  pause
  goto plugins_menu
)
if "%PCHOICE%"=="2" (
  where rea >nul 2>&1 && (call rea doctor) || (echo REA is not installed. Use option 1 first.)
  pause
  goto plugins_menu
)
if "%PCHOICE%"=="3" (
  call :ensure_venv
  set /p "RM=Set REA_MCP (1=on, 0=off): "
  .venv\Scripts\python -c "import os, pathlib; v=os.environ.get('RM','').strip(); (print('Cancelled.') or exit()) if v not in ('0','1') else None; p=pathlib.Path('gateway/.env'); p.exists() or p.write_text(pathlib.Path('gateway/.env.example').read_text(encoding='utf-8'),encoding='utf-8'); lines=[l for l in p.read_text(encoding='utf-8-sig').splitlines() if not l.lstrip().startswith('REA_MCP=')]; lines.append(f'REA_MCP={v}'); p.write_text('\n'.join(lines)+'\n',encoding='utf-8'); print(f'REA_MCP set to {v}')"
  pause
  goto plugins_menu
)
if "%PCHOICE%"=="0" goto advanced_menu
goto plugins_menu

:run_all
echo.
echo [Run All] Step 1/4: Checking Git, Python, .venv, deps...
call :step_env_inline || (pause & goto main_menu)
echo.
echo [Run All] Step 2/4: Opening Auth ^& OAuth Dashboard...
.venv\Scripts\python gateway\auth_dashboard.py
echo.
echo [Run All] Step 3/4: Dry-run check...
.venv\Scripts\python gateway\gateway.py --dry-run
echo.
set /p "GOSTART=[Run All] Step 4/4: Start gateway now? [Y/n]: "
if /i "%GOSTART%"=="n" goto main_menu
call :step_start_inline
pause
goto main_menu

:step_env
echo.
call :step_env_inline
pause
goto advanced_menu

:step_auth
echo.
call :ensure_venv
.venv\Scripts\python gateway\auth_dashboard.py
goto advanced_menu

:step_settings
echo.
call :ensure_venv
if not exist gateway\.env if exist gateway\.env.example copy /y gateway\.env.example gateway\.env >nul
set /p "HE=HANDOFF_EVERY (default 3, 0=off) [enter to keep]: "
set /p "HP=HANDOFF_PUSH (0 or 1) [enter to keep]: "
set /p "RM=REA_MCP (1 or 0) [enter to keep]: "
.venv\Scripts\python -c "import os, pathlib; p=pathlib.Path('gateway/.env'); lines=p.read_text(encoding='utf-8-sig').splitlines(); updates={'HANDOFF_EVERY':os.environ.get('HE','').strip(),'HANDOFF_PUSH':os.environ.get('HP','').strip(),'REA_MCP':os.environ.get('RM','').strip()}; updates={k:v for k,v in updates.items() if v}; out=[l for l in lines if not any(l.lstrip().startswith(k+'=') for k in updates)]; out+=[f'{k}={v}' for k,v in updates.items()]; p.write_text('\n'.join(out)+'\n',encoding='utf-8'); print('Updated:', ', '.join(updates.keys()) if updates else 'nothing changed')"
pause
goto advanced_menu

:step_dryrun
echo.
call :ensure_venv
.venv\Scripts\python gateway\gateway.py --dry-run
pause
goto advanced_menu

:step_start
echo.
call :ensure_venv
call :step_start_inline
pause
goto advanced_menu

:step_start_inline
set /p "MODE=Start mode: [N]ormal (check models) or [S]kip check (--no-check) [N/S]: "
if /i "%MODE%"=="S" (
  .venv\Scripts\python gateway\gateway.py --no-check
) else (
  .venv\Scripts\python gateway\gateway.py
)
exit /b 0

:step_env_inline
set "PATH=%PATH%;%ProgramFiles%\Git\cmd;%LocalAppData%\Programs\Git\cmd;%ProgramFiles%\nodejs;%APPDATA%\npm"
where git >nul 2>&1 || (echo ERROR: git not found on PATH. & exit /b 1)
call :find_python
if not defined PY (echo ERROR: Python 3.12/3.13 not found on PATH. & exit /b 1)
if not exist .venv\Scripts\python.exe (
  echo Creating .venv...
  %PY% -m venv .venv || (echo ERROR: venv creation failed. & exit /b 1)
)
echo Installing Python requirements (verbose)...
.venv\Scripts\python -m pip install --disable-pip-version-check --timeout 30 --retries 2 -r gateway\requirements.txt || (echo ERROR: pip install failed. & exit /b 1)
if not exist gateway\.env if exist gateway\.env.example copy /y gateway\.env.example gateway\.env >nul
echo Done.
exit /b 0

:ensure_venv
if not exist .venv\Scripts\python.exe call :step_env_inline
exit /b 0

:find_python
set "PY="
py -3.13 -c "" >nul 2>&1 && set "PY=py -3.13" && exit /b 0
py -3.12 -c "" >nul 2>&1 && set "PY=py -3.12" && exit /b 0
python -c "" >nul 2>&1 && set "PY=python" && exit /b 0
exit /b 0