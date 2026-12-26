@echo off
setlocal
if not exist "%~dp0analyze_code_config.bat" (
    echo ERROR: analyze_code_config.bat not found.
    echo Copy analyze_code_config.example.bat to analyze_code_config.bat and set CLI_ANALYZER_PATH and LANGUAGE.
    exit /b 1
)
call "%~dp0analyze_code_config.bat"
if errorlevel 1 (
    echo ERROR: Could not load analyze_code_config.bat. Check its syntax and permissions.
    exit /b 1
)
if not defined CLI_ANALYZER_PATH (
    echo ERROR: CLI_ANALYZER_PATH is not set.
    exit /b 1
)
if not defined LANGUAGE (
    echo ERROR: LANGUAGE is not set.
    exit /b 1
)
if not exist "%CLI_ANALYZER_PATH%\venv\Scripts\python.exe" (
    echo ERROR: Analyzer interpreter not found at "%CLI_ANALYZER_PATH%\venv\Scripts\python.exe".
    echo Install the analyzer's venv or set CLI_ANALYZER_PATH in analyze_code_config.bat.
    exit /b 1
)
if not exist "%CLI_ANALYZER_PATH%\main.py" (
    echo ERROR: Analyzer entry point main.py not found under "%CLI_ANALYZER_PATH%".
    echo Set CLI_ANALYZER_PATH to the analyzer checkout in analyze_code_config.bat.
    exit /b 1
)
cd /d "%~dp0.."
if errorlevel 1 (
    echo ERROR: Could not change to the project root "%~dp0..".
    exit /b 1
)
"%CLI_ANALYZER_PATH%\venv\Scripts\python.exe" "%CLI_ANALYZER_PATH%\main.py" --language "%LANGUAGE%" --path "." --only-changed --verbosity minimal --output "code_analysis_results" --rules "code_analysis_rules.json" --fail-on-warnings
set "ANALYZER_RESULT=%ERRORLEVEL%"
exit /b %ANALYZER_RESULT%
