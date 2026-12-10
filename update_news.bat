@echo off
cd /d "%~dp0"
echo ========================================================
echo Fetching latest Philippine News Digest...
echo ========================================================
python run.py

if %ERRORLEVEL% equ 0 (
    echo.
    echo Digest updated successfully! Opening in browser...
    start "" "%~dp0output\index.html"
) else (
    echo.
    echo An error occurred while fetching news.
    pause
)
