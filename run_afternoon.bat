@echo off
REM A 股模拟交易器 - 午盘交易 (13:00)
cd /d "%~dp0"
python strategy.py afternoon
python journal.py
echo 午盘交易完成 %date% %time%
