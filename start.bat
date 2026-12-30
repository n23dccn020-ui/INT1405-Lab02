@echo off
setlocal
cd /d "%~dp0" || exit /b 1
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto check
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3,10))" >nul 2>&1
if not errorlevel 1 goto check
echo [ERROR] Cần cài Python 3.10 trở lên.
goto fail
:check
%PY% -c "import server, client; server.create_server().server_close()" 2>nul
if errorlevel 1 (
    echo [ERROR] Không mở được Server. Kiểm tra cổng 8000 và các file Python.
    goto fail
)
start "RPC SERVER" %PY% server.py
if errorlevel 1 goto fail
for /L %%i in (1,1,10) do (
    %PY% -c "import socket,time; time.sleep(0.3); socket.create_connection(('127.0.0.1',8000),0.5).close()" 2>nul
    if not errorlevel 1 goto ready
)
echo [ERROR] Server chưa sẵn sàng tại 127.0.0.1:8000.
goto fail
:ready
start "RPC CLIENT" %PY% client.py
if errorlevel 1 goto fail
exit /b 0
:fail
echo [ERROR] Không thể khởi chạy đầy đủ hai tiến trình.
pause
exit /b 1
