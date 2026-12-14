@echo off
setlocal
pushd "%~dp0" || exit /b 1

set "KMS_PYTHON=python"
python --version >nul 2>&1
if errorlevel 1 (
    py -3 --version >nul 2>&1
    if errorlevel 1 (
        echo Python 3 was not found. Install Python 3 or add it to PATH.
        popd
        pause
        exit /b 1
    )
    set "KMS_PYTHON=py -3"
)

%KMS_PYTHON% -X utf8 prototype\server.py %*
set "KMS_EXIT_CODE=%ERRORLEVEL%"
popd
if not "%KMS_EXIT_CODE%"=="0" pause
exit /b %KMS_EXIT_CODE%
