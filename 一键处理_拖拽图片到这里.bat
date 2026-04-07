@echo off
chcp 65001 >nul
title DDS 无缝贴图一键处理工具 (Float16)
color 0A

echo =======================================================
echo          DDS 无缝贴图一键处理工具 (Float16专版)
echo =======================================================
echo.
echo 使用说明：
echo 请直接将需要处理的 .dds 文件（支持多个同时拖拽）
echo 拖拽到这个 .bat 文件图标上即可自动处理！
echo.
echo =======================================================
echo.

set /p margin="请输入边缘过渡范围比例 (例如输入 0.1 代表 10%%，直接回车默认 0.1): "
if "%margin%"=="" set margin=0.1

if "%~1"=="" (
    echo [错误] 没有检测到输入文件！
    echo 请不要双击运行，而是将图片拖拽到这个文件上。
    echo.
    pause
    exit /b
)

:loop
if "%~1"=="" goto end
echo -------------------------------------------------------
python "%~dp0make_seamless.py" --margin %margin% "%~1"
shift
goto loop

:end
echo -------------------------------------------------------
echo.
echo 所有文件处理完成！按任意键退出...
pause >nul
