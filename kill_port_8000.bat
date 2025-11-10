@echo off
echo Killing any process using port 8000...

for /f "tokens=5" %%a in ('netstat -ano ^| findstr :8000') do (
    echo Found process: %%a
    taskkill /PID %%a /F
)

echo Done!
pause
