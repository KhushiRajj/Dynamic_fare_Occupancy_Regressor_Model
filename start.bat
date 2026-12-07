@echo off
REM Startup script for Dynamic Fare and Occupancy Regressor
cd /d "%~dp0"

echo.
echo ============================================
echo  DYNAMIC FARE AND OCCUPANCY REGRESSOR
echo ============================================
echo.

REM Check Java
where java >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Java is not installed or not in PATH.
    pause
    exit /b 1
)

REM Check Python 3.11 virtual environment
if not exist ".venv311\Scripts\python.exe" (
    echo [ERROR] Python 3.11 virtual environment not found.
    echo Please create the .venv311 environment first.
    pause
    exit /b 1
)

REM Configure Python for Spark
set "PYSPARK_PYTHON=%CD%\.venv311\Scripts\python.exe"
set "PYSPARK_DRIVER_PYTHON=%CD%\.venv311\Scripts\python.exe"

REM Configure Hadoop
set "HADOOP_HOME=C:\hadoop"
set "PATH=%HADOOP_HOME%\bin;%PATH%"

REM Check dataset
if not exist "archive\data\full\transit_full.csv\processed.csv" (
    echo [INFO] Generating synthetic dataset...
    ".venv311\Scripts\python.exe" scripts\generate_dataset.py
    if errorlevel 1 (
        echo [ERROR] Dataset generation failed.
        pause
        exit /b 1
    )
)

REM Start the application
echo [INFO] Starting application...
echo.
".venv311\Scripts\python.exe" run.py %*

REM Keep window open after application exits
pause