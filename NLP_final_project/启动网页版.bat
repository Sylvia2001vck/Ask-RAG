@echo off
chcp 65001 >nul
title Askπ - 智能问答系统网页版

echo ========================================
echo          Askπ - 智能问答系统网页版
echo ========================================
echo.

REM 检查Python是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到Python
    echo 💡 请先安装Python 3.7或更高版本
    pause
    exit /b 1
)

REM 运行启动脚本
python run_web.py

REM 如果直接运行失败，尝试备用方法
if errorlevel 1 (
    echo.
    echo ⚠️  使用备用启动方式...
    python -m streamlit run app.py --server.port 8501
)

pause

