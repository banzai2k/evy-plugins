@echo off
rem EVY's headers helper on Windows. Claude Code starts "bin\evy-headers" through the Windows command shell, which
rem cannot run a bash script, so this file (found first, through PATHEXT) runs it with Git for Windows' bash.
rem The helper answers {} (no token sent) when this PC has no Git, as it does when it has no token.
setlocal
set "EVYBASH="
for %%G in (git.exe) do set "EVYGIT=%%~$PATH:G"
if defined EVYGIT for %%D in ("%EVYGIT%\..\..") do if exist "%%~fD\bin\bash.exe" set "EVYBASH=%%~fD\bin\bash.exe"
if not defined EVYBASH if exist "%LOCALAPPDATA%\Programs\Git\bin\bash.exe" set "EVYBASH=%LOCALAPPDATA%\Programs\Git\bin\bash.exe"
if not defined EVYBASH if exist "%ProgramFiles%\Git\bin\bash.exe" set "EVYBASH=%ProgramFiles%\Git\bin\bash.exe"
if not defined EVYBASH (
  echo {}
  exit /b 0
)
"%EVYBASH%" "%~dp0evy-headers" %*
