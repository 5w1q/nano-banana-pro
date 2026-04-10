@echo off
chcp 65001 >nul
echo ========================================
echo   Nano Banana PRO - 开机自启动配置
echo ========================================
echo.

set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "VBS_FILE=%~dp0start_silent.vbs"
set "SHORTCUT=%STARTUP_FOLDER%\NanoBananaPRO.lnk"

echo 正在创建开机自启动快捷方式...

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT%'); $s.TargetPath = '%VBS_FILE%'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'Nano Banana PRO Auto Start'; $s.Save()"

if exist "%SHORTCUT%" (
    echo.
    echo ✓ 开机自启动配置成功！
    echo.
    echo 快捷方式位置: %SHORTCUT%
    echo.
    echo 下次开机时，Nano Banana PRO 将自动启动。
) else (
    echo.
    echo ✗ 配置失败，请手动创建快捷方式。
    echo.
    echo 手动操作步骤:
    echo 1. 按 Win+R，输入 shell:startup
    echo 2. 将 start_silent.vbs 的快捷方式放入打开的文件夹
)

echo.
echo ========================================
pause
