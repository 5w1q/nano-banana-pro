@echo off
chcp 65001 >nul
title Nano Banana Pro - 添加到开机自启动

echo ========================================
echo    Nano Banana Pro - 添加到开机自启动
echo ========================================
echo.

echo 此脚本会将启动脚本添加到 Windows 启动文件夹
echo 重启电脑后，所有服务将自动启动
echo.

set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SCRIPT_DIR=C:\Users\Administrator\Documents\trae_projects\Claude Code CLI\nano-banana-pro"
set "STARTUP_SCRIPT=%STARTUP_FOLDER%\NanoBananaPro_Start.bat"

echo.
echo 正在创建启动脚本...
echo @echo off > "%STARTUP_SCRIPT%"
echo chcp 65001 ^>nul >> "%STARTUP_SCRIPT%"
echo title Nano Banana Pro - 自动启动 >> "%STARTUP_SCRIPT%"
echo cd /d "%SCRIPT_DIR%" >> "%STARTUP_SCRIPT%"
echo start ""Redis Server" redis-server >> "%STARTUP_SCRIPT%"
echo timeout /t 3 ^>nul >> "%STARTUP_SCRIPT%"
echo start ""Backend API" cmd /k "cd /d %%SCRIPT_DIR%% ^^^&^^^& python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload" >> "%STARTUP_SCRIPT%"
echo timeout /t 3 ^>nul >> "%STARTUP_SCRIPT%"
echo start ""Worker" cmd /k "cd /d %%SCRIPT_DIR%% ^^^&^^^& python -c \"import sys; sys.path.append('.'); from app.worker import Worker; import asyncio; worker = Worker(); asyncio.run(worker.start())\"" >> "%STARTUP_SCRIPT%"
echo timeout /t 3 ^>nul >> "%STARTUP_SCRIPT%"
echo start ""Frontend" cmd /k "cd /d %%SCRIPT_DIR%%\frontend ^^^&^^^& npm run dev" >> "%STARTUP_SCRIPT%"
echo.

echo.
echo 启动脚本已创建：%STARTUP_SCRIPT%
echo.
echo ========================================
echo    已完成！
echo ========================================
echo.
echo 下次重启电脑时，Nano Banana Pro 将自动启动
echo.
echo.
echo 如需取消开机自启动，请删除以下文件：
echo   %STARTUP_SCRIPT%
echo.
pause
