@echo off
REM A 股量化策略 - 每日自动更新
REM 每天 08:30 执行（早盘前）

cd /d "%~dp0"

echo ========================================
echo A 股量化策略进化引擎
echo 执行时间：%date% %time%
echo ========================================

REM 运行策略更新
python strategy_evolution.py

REM 生成日报
python journal.py

echo.
echo 更新完成
echo ========================================
