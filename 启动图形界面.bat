@echo off
chcp 65001 >nul
title 启动 DDS 无缝贴图处理工具 UI
color 0A

echo 正在启动图形界面，请稍候...
python "%~dp0ui_main.py"
