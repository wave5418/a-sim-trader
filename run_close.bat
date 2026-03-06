@echo off
REM A 股模拟交易器 - 收盘前交易 (14:50)
cd /d "%~dp0"
python strategy.py close
python journal.py
echo 收盘交易完成 %date% %time%
