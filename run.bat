@echo off
setlocal
pushd "%~dp0"

title PDF Q&A CLI

echo ========================================
echo          PDF Q and A CLI
echo ========================================
echo.

if not exist "requirements.txt" (
    echo ERROR: requirements.txt was not found.
    goto :fail
)

if not exist "venv\Scripts\python.exe" (
    echo Setting up the virtual environment...
    where py >nul 2>nul
    if not errorlevel 1 (
        py -3 -m venv venv
    ) else (
        where python >nul 2>nul
        if errorlevel 1 (
            echo ERROR: Python 3 was not found. Install Python 3 and try again.
            goto :fail
        )
        python -m venv venv
    )
    if errorlevel 1 (
        echo ERROR: Could not create the virtual environment.
        goto :fail
    )
)

echo Checking and installing required libraries...
"venv\Scripts\python.exe" -m pip install --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
    echo ERROR: Library installation failed. Check your internet connection and try again.
    goto :fail
)

if not exist ".env" (
    if exist ".env.example" copy /y ".env.example" ".env" >nul
)

"venv\Scripts\python.exe" -c "from dotenv import load_dotenv; import os,sys; load_dotenv(); k=os.getenv('GROQ_API_KEY','').strip(); sys.exit(0 if k and 'your_groq_api_key_here' not in k.lower() else 1)"
if errorlevel 1 (
    echo.
    echo Groq API key is missing or still has the example placeholder.
    echo Add your key to the GROQ_API_KEY line in the .env file.
    echo Get a key from https://console.groq.com/keys
    if exist ".env" (
        choice /c YN /n /m "Open .env in Notepad now? [Y/N] "
        if errorlevel 2 goto :fail
        if errorlevel 1 start "Edit .env" notepad.exe "%CD%\.env"
    )
    goto :fail
)

set "PDF_PATH=%~1"
if not defined PDF_PATH (
    echo.
    set /p "PDF_PATH=Enter the PDF file path (or drag a PDF onto run.bat): "
)
if not defined PDF_PATH (
    echo ERROR: No PDF path was provided.
    goto :fail
)
set "PDF_PATH=%PDF_PATH:"=%"
if not exist "%PDF_PATH%" (
    echo ERROR: PDF file not found: "%PDF_PATH%"
    goto :fail
)

echo.
"venv\Scripts\python.exe" ask_pdf.py "%PDF_PATH%"
if errorlevel 1 goto :fail
goto :done

:fail
echo.
pause
popd
exit /b 1

:done
echo.
pause
popd
exit /b 0
