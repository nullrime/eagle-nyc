@echo off
setlocal
cd /d "%~dp0"
if defined BLENDER goto run
for /f "delims=" %%i in ('where blender.exe 2^>nul') do set "BLENDER=%%i"
if defined BLENDER goto run
for /d %%d in ("%ProgramFiles%\Blender Foundation\Blender *") do if exist "%%d\blender.exe" set "BLENDER=%%d\blender.exe"
if not defined BLENDER (
    echo Install Blender or set BLENDER to the full path of blender.exe.
    pause
    exit /b 1
)
:run
if "%~1"=="" (
    "%BLENDER%" --background --factory-startup --python-exit-code 1 --python run.py -- preview
    pause
) else (
    "%BLENDER%" --background --factory-startup --python-exit-code 1 --python run.py -- %*
)
